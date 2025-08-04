"""
Parser for Claude interactions and MCP tool usage from session logs.
"""

import re
import json
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
import uuid

from .data_models import ClaudeInteraction, MCPToolUsage


class InteractionParser:
    """Parses Claude interactions and MCP tool usage from session logs."""
    
    def __init__(self):
        # Patterns for detecting Claude interactions
        self.claude_prompt_pattern = re.compile(r'<task>(.*?)</task>', re.DOTALL)
        self.claude_response_pattern = re.compile(r'I\'ll help you.*?(?=\n\n|\Z)', re.DOTALL)
        
        # Patterns for MCP tool usage
        self.mcp_tool_pattern = re.compile(r'<use_mcp_tool>(.*?)</use_mcp_tool>', re.DOTALL)
        self.server_name_pattern = re.compile(r'<server_name>(.*?)</server_name>')
        self.tool_name_pattern = re.compile(r'<tool_name>(.*?)</tool_name>')
        self.arguments_pattern = re.compile(r'<arguments>(.*?)</arguments>', re.DOTALL)
        
        # Pattern for MCP resource access
        self.mcp_resource_pattern = re.compile(r'<access_mcp_resource>(.*?)</access_mcp_resource>', re.DOTALL)
        self.resource_uri_pattern = re.compile(r'<uri>(.*?)</uri>')
        
        self.execution_counter = 0
    
    def parse_session_log(self, log_content: str) -> List[ClaudeInteraction]:
        """Parse a complete session log and extract Claude interactions."""
        interactions = []
        
        # Split log into potential interaction blocks
        blocks = self._split_into_blocks(log_content)
        
        for block in blocks:
            interaction = self._parse_interaction_block(block)
            if interaction:
                interactions.append(interaction)
        
        return interactions
    
    def _split_into_blocks(self, content: str) -> List[str]:
        """Split log content into interaction blocks."""
        # Simple approach: split on double newlines and filter meaningful blocks
        blocks = content.split('\n\n')
        meaningful_blocks = []
        
        for block in blocks:
            block = block.strip()
            if len(block) > 50 and ('claude' in block.lower() or 'mcp' in block.lower() or '<' in block):
                meaningful_blocks.append(block)
        
        return meaningful_blocks
    
    def _parse_interaction_block(self, block: str) -> Optional[ClaudeInteraction]:
        """Parse a single interaction block."""
        prompt = self._extract_prompt(block)
        response = self._extract_response(block)
        mcp_tools = self._extract_mcp_tools(block)
        
        if prompt or response or mcp_tools:
            return ClaudeInteraction(
                prompt=prompt or "",
                response=response or "",
                mcp_tools_used=mcp_tools,
                timestamp=datetime.now(),
                interaction_id=str(uuid.uuid4())[:8]
            )
        
        return None
    
    def _extract_prompt(self, block: str) -> Optional[str]:
        """Extract Claude prompt from block."""
        match = self.claude_prompt_pattern.search(block)
        if match:
            return match.group(1).strip()
        
        # Look for other prompt indicators
        lines = block.split('\n')
        for line in lines:
            if line.strip().startswith('User:') or line.strip().startswith('Human:'):
                return line.split(':', 1)[1].strip()
        
        return None
    
    def _extract_response(self, block: str) -> Optional[str]:
        """Extract Claude response from block."""
        match = self.claude_response_pattern.search(block)
        if match:
            return match.group(0).strip()
        
        # Look for other response indicators
        lines = block.split('\n')
        for i, line in enumerate(lines):
            if line.strip().startswith('Assistant:') or line.strip().startswith('Claude:'):
                # Collect response lines
                response_lines = [line.split(':', 1)[1].strip()]
                for j in range(i + 1, len(lines)):
                    if lines[j].strip() and not lines[j].startswith(('User:', 'Human:')):
                        response_lines.append(lines[j])
                    else:
                        break
                return '\n'.join(response_lines).strip()
        
        return None
    
    def _extract_mcp_tools(self, block: str) -> List[MCPToolUsage]:
        """Extract MCP tool usage from block."""
        tools = []
        
        # Extract use_mcp_tool instances
        tool_matches = self.mcp_tool_pattern.findall(block)
        for tool_match in tool_matches:
            tool = self._parse_mcp_tool_usage(tool_match)
            if tool:
                tools.append(tool)
        
        # Extract access_mcp_resource instances
        resource_matches = self.mcp_resource_pattern.findall(block)
        for resource_match in resource_matches:
            resource = self._parse_mcp_resource_access(resource_match)
            if resource:
                tools.append(resource)
        
        return tools
    
    def _parse_mcp_tool_usage(self, tool_content: str) -> Optional[MCPToolUsage]:
        """Parse a single MCP tool usage."""
        server_match = self.server_name_pattern.search(tool_content)
        tool_match = self.tool_name_pattern.search(tool_content)
        args_match = self.arguments_pattern.search(tool_content)
        
        if server_match and tool_match:
            server_name = server_match.group(1).strip()
            tool_name = tool_match.group(1).strip()
            
            arguments = {}
            if args_match:
                try:
                    arguments = json.loads(args_match.group(1).strip())
                except json.JSONDecodeError:
                    # If JSON parsing fails, store as string
                    arguments = {"raw_args": args_match.group(1).strip()}
            
            self.execution_counter += 1
            return MCPToolUsage(
                tool_name=tool_name,
                server_name=server_name,
                arguments=arguments,
                timestamp=datetime.now(),
                execution_order=self.execution_counter
            )
        
        return None
    
    def _parse_mcp_resource_access(self, resource_content: str) -> Optional[MCPToolUsage]:
        """Parse MCP resource access as a special tool usage."""
        server_match = self.server_name_pattern.search(resource_content)
        uri_match = self.resource_uri_pattern.search(resource_content)
        
        if server_match and uri_match:
            server_name = server_match.group(1).strip()
            uri = uri_match.group(1).strip()
            
            self.execution_counter += 1
            return MCPToolUsage(
                tool_name="access_resource",
                server_name=server_name,
                arguments={"uri": uri},
                timestamp=datetime.now(),
                execution_order=self.execution_counter
            )
        
        return None
    
    def parse_mcp_tool_response(self, response_text: str, tool_usage: MCPToolUsage) -> None:
        """Parse and attach MCP tool response to tool usage."""
        try:
            # Try to parse as JSON first
            response_data = json.loads(response_text)
            tool_usage.response = response_data
        except json.JSONDecodeError:
            # Store as plain text if not JSON
            tool_usage.response = {"text": response_text}
    
    def extract_shell_commands(self, log_content: str) -> List[str]:
        """Extract shell commands from session log."""
        commands = []
        
        # Pattern for shell prompts and commands
        shell_pattern = re.compile(r'^\$\s+(.+)$', re.MULTILINE)
        matches = shell_pattern.findall(log_content)
        
        for match in matches:
            command = match.strip()
            if command and command != 'chatmind':  # Exclude exit command
                commands.append(command)
        
        return commands
