"""
Main CLI interface for the MCP Scripter tool.
"""

import argparse
import sys
from pathlib import Path
from typing import Optional

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from recording.session_recorder import SessionRecorder
from mcp.config_parser import MCPConfigParser
from mcp.claude_config_parser import ClaudeConfigParser
from mcp.method_extractor import MethodExtractor
from generation.script_generator import ScriptGenerator


class MCPScripterCLI:
    """Main CLI interface for MCP Scripter."""
    
    def __init__(self):
        self.recorder = SessionRecorder()
        self.config_parser = MCPConfigParser()
        self.claude_config_parser = ClaudeConfigParser()
        self.method_extractor = MethodExtractor()
        self.script_generator = ScriptGenerator()
    
    def create_parser(self) -> argparse.ArgumentParser:
        """Create the argument parser."""
        parser = argparse.ArgumentParser(
            description="MCP Scripter - Record Claude interactions and generate deterministic scripts",
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog="""
Examples:
  # Start a new recording session
  mcp-scripter record --goal "Create a web scraper"
  
  # List all recorded sessions
  mcp-scripter list
  
  # Generate script from a session
  mcp-scripter generate session_20240102_143022_abc123
  
  # Show MCP server information
  mcp-scripter servers
  
  # Analyze a specific server's methods
  mcp-scripter analyze-server weather-server
            """
        )
        
        subparsers = parser.add_subparsers(dest='command', help='Available commands')
        
        # Record command
        record_parser = subparsers.add_parser('record', help='Start a new recording session')
        record_parser.add_argument('--goal', '-g', help='Description of what you want to accomplish')
        record_parser.add_argument('--config', '-c', help='Path to MCP config file')
        
        # List command
        list_parser = subparsers.add_parser('list', help='List all recorded sessions')
        list_parser.add_argument('--detailed', '-d', action='store_true', 
                               help='Show detailed information for each session')
        
        # Generate command
        generate_parser = subparsers.add_parser('generate', help='Generate script from recorded session')
        generate_parser.add_argument('session_id', help='Session ID to generate script from')
        generate_parser.add_argument('--output', '-o', help='Output file for generated script')
        generate_parser.add_argument('--optimize', action='store_true', 
                                   help='Use LLM to optimize the generated script')
        
        # Servers command
        servers_parser = subparsers.add_parser('servers', help='Show MCP server information')
        servers_parser.add_argument('--config', '-c', help='Path to MCP config file')
        
        # Analyze server command
        analyze_parser = subparsers.add_parser('analyze-server', help='Analyze MCP server methods')
        analyze_parser.add_argument('server_name', help='Name of the server to analyze')
        analyze_parser.add_argument('--config', '-c', help='Path to MCP config file')
        analyze_parser.add_argument('--save', '-s', help='Save analysis to file')
        
        # Show session command
        show_parser = subparsers.add_parser('show', help='Show details of a recorded session')
        show_parser.add_argument('session_id', help='Session ID to show')
        
        # Claude-specific commands
        claude_servers_parser = subparsers.add_parser('claude-servers', help='Show Claude Code CLI MCP servers')
        claude_servers_parser.add_argument('--config', '-c', help='Path to Claude config file')
        
        connect_claude_parser = subparsers.add_parser('connect-claude', help='Connect to Claude Code CLI MCP configuration')
        connect_claude_parser.add_argument('--output', '-o', default='claude_mcp_config.json', 
                                         help='Output file for converted config')
        connect_claude_parser.add_argument('--config', '-c', help='Path to Claude config file')
        
        return parser
    
    def run(self, args: Optional[list] = None) -> int:
        """Run the CLI with given arguments."""
        parser = self.create_parser()
        parsed_args = parser.parse_args(args)
        
        if not parsed_args.command:
            parser.print_help()
            return 1
        
        try:
            if parsed_args.command == 'record':
                return self._handle_record(parsed_args)
            elif parsed_args.command == 'list':
                return self._handle_list(parsed_args)
            elif parsed_args.command == 'generate':
                return self._handle_generate(parsed_args)
            elif parsed_args.command == 'servers':
                return self._handle_servers(parsed_args)
            elif parsed_args.command == 'analyze-server':
                return self._handle_analyze_server(parsed_args)
            elif parsed_args.command == 'show':
                return self._handle_show(parsed_args)
            elif parsed_args.command == 'claude-servers':
                return self._handle_claude_servers(parsed_args)
            elif parsed_args.command == 'connect-claude':
                return self._handle_connect_claude(parsed_args)
            else:
                parser.print_help()
                return 1
                
        except KeyboardInterrupt:
            print("\n🛑 Operation cancelled by user")
            return 1
        except Exception as e:
            print(f"❌ Error: {e}")
            return 1
    
    def _handle_record(self, args) -> int:
        """Handle the record command."""
        print("🎬 Starting MCP Scripter recording session...")
        
        # Find MCP config
        config_path = args.config or self.config_parser.find_config_file()
        if config_path:
            print(f"📋 Using MCP config: {config_path}")
        else:
            print("⚠️  No MCP config found - some features may be limited")
        
        # Start session
        session_id = self.recorder.start_session(
            session_goal=args.goal or "",
            mcp_config_path=str(config_path) if config_path else None
        )
        
        # Record interactive session
        try:
            log_path = self.recorder.record_interactive_session()
            session_data = self.recorder.end_session(log_path)
            
            print(f"\n✅ Recording completed!")
            print(f"📊 Session summary:")
            summary = self.recorder.get_session_summary(session_id)
            for key, value in summary.items():
                if key != 'session_id':
                    print(f"   {key}: {value}")
            
            print(f"\n💡 To generate a script from this session, run:")
            print(f"   mcp-scripter generate {session_id}")
            
            return 0
            
        except Exception as e:
            print(f"❌ Recording failed: {e}")
            return 1
    
    def _handle_list(self, args) -> int:
        """Handle the list command."""
        sessions = self.recorder.list_sessions()
        
        if not sessions:
            print("📭 No recorded sessions found")
            return 0
        
        print(f"📚 Found {len(sessions)} recorded sessions:")
        print()
        
        for session_id in sorted(sessions, reverse=True):
            if args.detailed:
                try:
                    summary = self.recorder.get_session_summary(session_id)
                    print(f"🎬 {session_id}")
                    print(f"   Goal: {summary.get('goal', 'No goal specified')}")
                    print(f"   Duration: {summary.get('duration_minutes', 0):.1f} minutes")
                    print(f"   Interactions: {summary.get('interactions_count', 0)}")
                    print(f"   MCP Tools: {summary.get('mcp_tools_count', 0)}")
                    print(f"   Servers: {', '.join(summary.get('mcp_servers_used', []))}")
                    print()
                except Exception as e:
                    print(f"🎬 {session_id} (error loading details: {e})")
            else:
                print(f"🎬 {session_id}")
        
        return 0
    
    def _handle_generate(self, args) -> int:
        """Handle the generate command."""
        print(f"🔧 Generating script from session: {args.session_id}")
        
        try:
            # Load session data
            session_data = self.recorder.load_session(args.session_id)
            
            # Generate script
            output_path = args.output or f"{args.session_id}_script.py"
            
            print("🔍 Analyzing session data...")
            print("🧠 Extracting MCP method implementations...")
            print("📝 Generating deterministic script...")
            
            script_content = self.script_generator.generate_from_session(
                session_data, 
                optimize=args.optimize
            )
            
            # Save script
            with open(output_path, 'w') as f:
                f.write(script_content)
            
            print(f"✅ Script generated: {output_path}")
            print(f"🚀 To run the script: python {output_path}")
            
            return 0
            
        except FileNotFoundError:
            print(f"❌ Session not found: {args.session_id}")
            return 1
        except Exception as e:
            print(f"❌ Script generation failed: {e}")
            return 1
    
    def _handle_servers(self, args) -> int:
        """Handle the servers command."""
        print("🔍 Discovering MCP servers...")
        
        servers = self.config_parser.list_available_servers(args.config)
        
        if not servers:
            print("📭 No MCP servers found")
            return 0
        
        print(f"🖥️  Found {len(servers)} MCP servers:")
        print()
        
        for server in servers:
            status = "✅" if server["available"] else "❌"
            print(f"{status} {server['name']}")
            print(f"   Command: {server['config'].get('command', 'N/A')}")
            print(f"   Executable: {server['executable'] or 'Not found'}")
            print(f"   Source: {server['source_path'] or 'Unknown'}")
            
            # Validate configuration
            issues = self.config_parser.validate_server_config(server['config'])
            if issues:
                print(f"   ⚠️  Issues: {', '.join(issues)}")
            
            print()
        
        return 0
    
    def _handle_analyze_server(self, args) -> int:
        """Handle the analyze-server command."""
        print(f"🔍 Analyzing server: {args.server_name}")
        
        # Get server info
        server_info = self.config_parser.get_server_info(args.server_name, args.config)
        if not server_info:
            print(f"❌ Server not found: {args.server_name}")
            return 1
        
        # Get source path
        source_path = self.config_parser.get_server_source_path(server_info)
        if not source_path:
            print(f"❌ Could not find source code for server: {args.server_name}")
            return 1
        
        print(f"📂 Source path: {source_path}")
        
        # Extract methods
        methods_info = self.method_extractor.extract_from_source_path(source_path, args.server_name)
        
        # Display results
        print(f"\n📊 Analysis results:")
        print(f"   Tools: {len(methods_info['tools'])}")
        print(f"   Resources: {len(methods_info['resources'])}")
        print(f"   Handlers: {len(methods_info['handlers'])}")
        print(f"   Utilities: {len(methods_info['utilities'])}")
        
        # Show tool details
        if methods_info['tools']:
            print(f"\n🔧 Available tools:")
            for tool_name, tool_info in methods_info['tools'].items():
                print(f"   • {tool_name}")
                if tool_info['docstring']:
                    print(f"     {tool_info['docstring'][:100]}...")
        
        # Save if requested
        if args.save:
            self.method_extractor.save_extracted_methods(methods_info, args.save)
            print(f"💾 Analysis saved to: {args.save}")
        
        return 0
    
    def _handle_show(self, args) -> int:
        """Handle the show command."""
        try:
            session_data = self.recorder.load_session(args.session_id)
            summary = self.recorder.get_session_summary(args.session_id)
            
            print(f"🎬 Session: {args.session_id}")
            print(f"📝 Goal: {session_data.session_goal or 'No goal specified'}")
            print(f"⏰ Start: {session_data.start_time}")
            print(f"⏰ End: {session_data.end_time or 'Not completed'}")
            print(f"⏱️  Duration: {summary.get('duration_minutes', 0):.1f} minutes")
            print()
            
            print(f"📊 Statistics:")
            print(f"   Interactions: {len(session_data.interactions)}")
            print(f"   Shell commands: {len(session_data.shell_commands)}")
            print(f"   MCP tools used: {len(session_data.get_all_mcp_tools_used())}")
            print()
            
            # Show MCP tools used
            mcp_tools = session_data.get_all_mcp_tools_used()
            if mcp_tools:
                print("🔧 MCP Tools used:")
                for tool in mcp_tools:
                    print(f"   {tool.execution_order}. {tool.server_name}.{tool.tool_name}")
                    if tool.arguments:
                        print(f"      Args: {tool.arguments}")
                print()
            
            # Show shell commands
            if session_data.shell_commands:
                print("💻 Shell commands:")
                for i, cmd in enumerate(session_data.shell_commands, 1):
                    print(f"   {i}. {cmd}")
            
            return 0
            
        except FileNotFoundError:
            print(f"❌ Session not found: {args.session_id}")
            return 1
    
    def _handle_claude_servers(self, args) -> int:
        """Handle the claude-servers command."""
        print("🔍 Discovering Claude Code CLI MCP servers...")
        
        # Find Claude config
        claude_config_path = args.config or self.claude_config_parser.find_claude_config()
        if not claude_config_path:
            print("❌ Claude Code CLI configuration not found")
            print("💡 Make sure Claude Code CLI is installed and configured")
            return 1
        
        print(f"📋 Using Claude config: {claude_config_path}")
        
        # List Claude servers
        servers = self.claude_config_parser.list_claude_servers(str(claude_config_path))
        
        if not servers:
            print("📭 No MCP servers found in Claude configuration")
            return 0
        
        print(f"🖥️  Found {len(servers)} MCP servers in Claude configuration:")
        print()
        
        for server in servers:
            status = "✅" if server["available"] else "❌"
            scope_icon = {"user": "👤", "project": "📁", "local": "🏠"}.get(server["scope"], "❓")
            
            print(f"{status} {server['name']} {scope_icon}")
            print(f"   Command: {server['command']}")
            if server['args']:
                print(f"   Args: {' '.join(server['args'])}")
            print(f"   Scope: {server['scope']}")
            print(f"   Transport: {server['transport']}")
            
            if server['env']:
                print(f"   Environment variables: {len(server['env'])} set")
            
            print()
        
        print("💡 Use 'connect-claude' command to convert this configuration for MCP Scripter")
        return 0
    
    def _handle_connect_claude(self, args) -> int:
        """Handle the connect-claude command."""
        print("🔗 Connecting to Claude Code CLI MCP configuration...")
        
        # Find Claude config
        claude_config_path = args.config or self.claude_config_parser.find_claude_config()
        if not claude_config_path:
            print("❌ Claude Code CLI configuration not found")
            print("💡 Make sure Claude Code CLI is installed and configured")
            return 1
        
        print(f"📋 Reading Claude config: {claude_config_path}")
        
        try:
            # Convert Claude config to standard format
            success = self.claude_config_parser.save_converted_config(
                args.output, str(claude_config_path)
            )
            
            if success:
                print(f"✅ Claude MCP configuration converted successfully!")
                print(f"💾 Saved to: {args.output}")
                print()
                
                # Show what was converted
                claude_servers = self.claude_config_parser.get_mcp_servers_from_claude(str(claude_config_path))
                print(f"📊 Converted {len(claude_servers)} MCP servers:")
                
                for server_key in claude_servers.keys():
                    clean_name = server_key.replace('_user', '').replace('_project', '').replace('_local', '')
                    scope = claude_servers[server_key].get('_scope', 'unknown')
                    print(f"   • {clean_name} (from {scope} scope)")
                
                print()
                print(f"💡 You can now use this config with MCP Scripter:")
                print(f"   python mcp_scripter.py record --config {args.output}")
                print(f"   python mcp_scripter.py servers --config {args.output}")
                
                return 0
            else:
                print("❌ Failed to convert Claude configuration")
                return 1
                
        except Exception as e:
            print(f"❌ Error converting Claude configuration: {e}")
            return 1


def main():
    """Main entry point."""
    cli = MCPScripterCLI()
    return cli.run()


if __name__ == "__main__":
    sys.exit(main())
