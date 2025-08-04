"""
Script generator that creates deterministic scripts from recorded sessions.
"""

import sys
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from recording.data_models import SessionData, MCPToolUsage
from mcp.config_parser import MCPConfigParser
from mcp.method_extractor import MethodExtractor


class ScriptGenerator:
    """Generates deterministic scripts from recorded session data."""
    
    def __init__(self):
        self.config_parser = MCPConfigParser()
        self.method_extractor = MethodExtractor()
        self.template_header = '''#!/usr/bin/env python3
"""
Generated script from MCP Scripter session.

This script reproduces the actions performed during a recorded session
by implementing the actual MCP server method logic instead of calling
the servers directly.

Generated on: {generation_time}
Session ID: {session_id}
Session Goal: {session_goal}
"""

import json
import os
import sys
import subprocess
from typing import Dict, List, Any, Optional
from datetime import datetime

'''
    
    def generate_from_session(self, session_data: SessionData, optimize: bool = False) -> str:
        """Generate a deterministic script from session data."""
        print(f"🔍 Analyzing session: {session_data.session_id}")
        
        # Extract MCP tools used
        mcp_tools = session_data.get_all_mcp_tools_used()
        if not mcp_tools:
            print("⚠️  No MCP tools found in session - generating shell-only script")
            return self._generate_shell_only_script(session_data)
        
        # Analyze MCP servers and extract method implementations
        server_methods = self._extract_server_methods(mcp_tools, session_data.mcp_config_path)
        
        # Generate script components
        script_parts = []
        
        # Add header
        script_parts.append(self._generate_header(session_data))
        
        # Add method implementations
        script_parts.append(self._generate_method_implementations(server_methods, mcp_tools))
        
        # Add execution logic
        script_parts.append(self._generate_execution_logic(session_data, mcp_tools))
        
        # Add main function
        script_parts.append(self._generate_main_function(session_data))
        
        script_content = "\n".join(script_parts)
        
        if optimize:
            print("🧠 Optimizing script with LLM...")
            script_content = self._optimize_script(script_content, session_data)
        
        return script_content
    
    def _generate_shell_only_script(self, session_data: SessionData) -> str:
        """Generate a script that only executes shell commands."""
        script_parts = []
        
        # Add header
        script_parts.append(self._generate_header(session_data))
        
        # Add shell execution function
        script_parts.append('''
def execute_shell_command(command: str) -> Dict[str, Any]:
    """Execute a shell command and return the result."""
    try:
        result = subprocess.run(
            command, 
            shell=True, 
            capture_output=True, 
            text=True,
            timeout=300  # 5 minute timeout
        )
        
        return {
            "command": command,
            "returncode": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "success": result.returncode == 0
        }
    except subprocess.TimeoutExpired:
        return {
            "command": command,
            "error": "Command timed out after 5 minutes",
            "success": False
        }
    except Exception as e:
        return {
            "command": command,
            "error": str(e),
            "success": False
        }

''')
        
        # Add execution logic for shell commands
        script_parts.append('''
def execute_session():
    """Execute the recorded session commands."""
    print("🚀 Executing recorded session commands...")
    results = []
    
''')
        
        for i, command in enumerate(session_data.shell_commands, 1):
            script_parts.append(f'''    # Command {i}: {command}
    print(f"💻 Executing: {command}")
    result = execute_shell_command("{command}")
    results.append(result)
    
    if not result["success"]:
        print(f"❌ Command failed: {{result.get('error', result.get('stderr', 'Unknown error'))}}")
        return results
    else:
        print(f"✅ Command completed successfully")
        if result["stdout"]:
            print(f"Output: {{result['stdout'][:200]}}...")
    
''')
        
        script_parts.append('''    return results

''')
        
        # Add main function
        script_parts.append(self._generate_main_function(session_data))
        
        return "\n".join(script_parts)
    
    def _extract_server_methods(self, mcp_tools: List[MCPToolUsage], config_path: Optional[str]) -> Dict[str, Any]:
        """Extract method implementations for all servers used in the session."""
        server_methods = {}
        
        # Get unique servers
        servers_used = set(tool.server_name for tool in mcp_tools)
        
        for server_name in servers_used:
            print(f"🔍 Analyzing server: {server_name}")
            
            # Get server configuration
            server_info = self.config_parser.get_server_info(server_name, config_path)
            if not server_info:
                print(f"⚠️  Server config not found: {server_name}")
                continue
            
            # Get source path
            source_path = self.config_parser.get_server_source_path(server_info)
            if not source_path:
                print(f"⚠️  Source code not found for server: {server_name}")
                continue
            
            # Extract methods
            methods = self.method_extractor.extract_from_source_path(source_path, server_name)
            server_methods[server_name] = methods
            
            print(f"✅ Extracted {len(methods.get('tools', {}))} tools from {server_name}")
        
        return server_methods
    
    def _generate_header(self, session_data: SessionData) -> str:
        """Generate the script header."""
        return self.template_header.format(
            generation_time=datetime.now().isoformat(),
            session_id=session_data.session_id,
            session_goal=session_data.session_goal or "No goal specified"
        )
    
    def _generate_method_implementations(self, server_methods: Dict[str, Any], mcp_tools: List[MCPToolUsage]) -> str:
        """Generate method implementations for all used tools."""
        implementations = []
        
        implementations.append("# ============================================================================")
        implementations.append("# MCP Tool Implementations")
        implementations.append("# ============================================================================")
        implementations.append("")
        
        # Track which tools we've already implemented
        implemented_tools = set()
        
        for tool in mcp_tools:
            tool_key = f"{tool.server_name}.{tool.tool_name}"
            
            if tool_key in implemented_tools:
                continue
            
            implemented_tools.add(tool_key)
            
            # Get server methods
            server_info = server_methods.get(tool.server_name)
            if not server_info:
                # Generate a placeholder implementation
                implementations.append(self._generate_placeholder_implementation(tool))
                continue
            
            # Extract the specific tool implementation
            tool_impl = self.method_extractor.extract_tool_implementation(
                tool.tool_name, server_info
            )
            
            if tool_impl:
                implementations.append(f"# Implementation for {tool.server_name}.{tool.tool_name}")
                implementations.append(tool_impl)
                implementations.append("")
            else:
                implementations.append(self._generate_placeholder_implementation(tool))
        
        return "\n".join(implementations)
    
    def _generate_placeholder_implementation(self, tool: MCPToolUsage) -> str:
        """Generate a placeholder implementation for tools we couldn't extract."""
        return f'''
# Placeholder implementation for {tool.server_name}.{tool.tool_name}
def execute_{tool.server_name}_{tool.tool_name}(**kwargs):
    """
    Placeholder implementation for {tool.server_name}.{tool.tool_name}
    
    This tool's implementation could not be extracted from the source code.
    You may need to implement this manually or ensure the server source is available.
    """
    print(f"⚠️  Placeholder execution: {tool.server_name}.{tool.tool_name}")
    print(f"Arguments: {{kwargs}}")
    
    # Return a basic success response
    return {{
        "success": True,
        "message": f"Placeholder execution of {tool.tool_name}",
        "arguments": kwargs
    }}

'''
    
    def _generate_execution_logic(self, session_data: SessionData, mcp_tools: List[MCPToolUsage]) -> str:
        """Generate the main execution logic that reproduces the session."""
        logic_parts = []
        
        logic_parts.append("# ============================================================================")
        logic_parts.append("# Session Execution Logic")
        logic_parts.append("# ============================================================================")
        logic_parts.append("")
        
        logic_parts.append('''
def execute_session():
    """Execute the recorded session by reproducing all actions."""
    print("🚀 Starting session execution...")
    print(f"📝 Goal: {session_goal}")
    print()
    
    results = []
    
'''.replace("{session_goal}", session_data.session_goal or "No goal specified"))
        
        # Combine shell commands and MCP tools in execution order
        all_actions = []
        
        # Add shell commands
        for i, cmd in enumerate(session_data.shell_commands):
            all_actions.append({
                "type": "shell",
                "order": i * 1000,  # Give shell commands lower priority
                "command": cmd
            })
        
        # Add MCP tools
        for tool in mcp_tools:
            all_actions.append({
                "type": "mcp_tool",
                "order": tool.execution_order,
                "tool": tool
            })
        
        # Sort by execution order
        all_actions.sort(key=lambda x: x["order"])
        
        # Generate execution code for each action
        for i, action in enumerate(all_actions, 1):
            if action["type"] == "shell":
                logic_parts.append(f'''    # Step {i}: Shell command
    print("💻 Executing shell command: {action['command']}")
    shell_result = execute_shell_command("{action['command']}")
    results.append(shell_result)
    
    if not shell_result["success"]:
        print(f"❌ Shell command failed: {{shell_result.get('error', 'Unknown error')}}")
        return results
    
''')
            elif action["type"] == "mcp_tool":
                tool = action["tool"]
                args_str = json.dumps(tool.arguments, indent=8)[1:-1]  # Remove outer braces
                
                logic_parts.append(f'''    # Step {i}: MCP Tool - {tool.server_name}.{tool.tool_name}
    print("🔧 Executing MCP tool: {tool.server_name}.{tool.tool_name}")
    tool_args = {{
        {args_str}
    }}
    
    try:
        tool_result = execute_{tool.server_name}_{tool.tool_name}(**tool_args)
        results.append({{
            "type": "mcp_tool",
            "server": "{tool.server_name}",
            "tool": "{tool.tool_name}",
            "arguments": tool_args,
            "result": tool_result
        }})
        print("✅ MCP tool completed successfully")
    except Exception as e:
        error_result = {{
            "type": "mcp_tool",
            "server": "{tool.server_name}",
            "tool": "{tool.tool_name}",
            "arguments": tool_args,
            "error": str(e),
            "success": False
        }}
        results.append(error_result)
        print(f"❌ MCP tool failed: {{e}}")
        return results
    
''')
        
        logic_parts.append('''    print("🎉 Session execution completed successfully!")
    return results

''')
        
        # Add shell command execution function if needed
        if session_data.shell_commands:
            logic_parts.append('''
def execute_shell_command(command: str) -> Dict[str, Any]:
    """Execute a shell command and return the result."""
    try:
        result = subprocess.run(
            command, 
            shell=True, 
            capture_output=True, 
            text=True,
            timeout=300  # 5 minute timeout
        )
        
        return {
            "command": command,
            "returncode": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "success": result.returncode == 0
        }
    except subprocess.TimeoutExpired:
        return {
            "command": command,
            "error": "Command timed out after 5 minutes",
            "success": False
        }
    except Exception as e:
        return {
            "command": command,
            "error": str(e),
            "success": False
        }

''')
        
        return "\n".join(logic_parts)
    
    def _generate_main_function(self, session_data: SessionData) -> str:
        """Generate the main function."""
        return f'''
if __name__ == "__main__":
    print("🎬 MCP Scripter Generated Script")
    print(f"📅 Generated: {datetime.now().isoformat()}")
    print(f"🎯 Session: {session_data.session_id}")
    print(f"📝 Goal: {session_data.session_goal or 'No goal specified'}")
    print()
    
    try:
        results = execute_session()
        
        print()
        print("📊 Execution Summary:")
        print(f"   Total actions: {{len(results)}}")
        
        successful = sum(1 for r in results if r.get('success', True))
        print(f"   Successful: {{successful}}")
        print(f"   Failed: {{len(results) - successful}}")
        
        # Save results
        results_file = "{session_data.session_id}_results.json"
        with open(results_file, 'w') as f:
            json.dump(results, f, indent=2, default=str)
        print(f"💾 Results saved to: {{results_file}}")
        
    except KeyboardInterrupt:
        print("\\n🛑 Execution cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Execution failed: {{e}}")
        sys.exit(1)
'''
    
    def _optimize_script(self, script_content: str, session_data: SessionData) -> str:
        """Optimize the generated script using LLM analysis."""
        # This is a placeholder for LLM-based optimization
        # In a real implementation, you would send the script to an LLM
        # for optimization while preserving functionality
        
        print("🧠 LLM optimization not implemented yet - returning original script")
        return script_content
