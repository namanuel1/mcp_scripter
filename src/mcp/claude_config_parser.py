"""
Parser for Claude Code CLI MCP configuration files.
"""

import json
import os
from pathlib import Path
from typing import Dict, List, Any, Optional


class ClaudeConfigParser:
    """Parses Claude Code CLI configuration files."""
    
    def __init__(self):
        self.claude_config_paths = [
            Path.home() / ".claude.json",
            Path.home() / ".config" / "claude" / "config.json",
        ]
    
    def find_claude_config(self) -> Optional[Path]:
        """Find Claude Code CLI configuration file."""
        for config_path in self.claude_config_paths:
            if config_path.exists():
                return config_path
        return None
    
    def parse_claude_config(self, config_path: Optional[str] = None) -> Dict[str, Any]:
        """Parse Claude Code CLI configuration file."""
        if config_path:
            config_file = Path(config_path)
        else:
            config_file = self.find_claude_config()
        
        if not config_file or not config_file.exists():
            return {}
        
        try:
            with open(config_file, 'r') as f:
                config = json.load(f)
            return config
        except (json.JSONDecodeError, IOError) as e:
            print(f"Warning: Could not parse Claude config file {config_file}: {e}")
            return {}
    
    def get_mcp_servers_from_claude(self, config_path: Optional[str] = None) -> Dict[str, Dict[str, Any]]:
        """Extract MCP servers from Claude configuration."""
        config = self.parse_claude_config(config_path)
        
        mcp_servers = {}
        
        # Check global/user level MCP servers (at root level)
        global_servers = config.get('mcpServers', {})
        for server_name, server_config in global_servers.items():
            enhanced_config = server_config.copy()
            enhanced_config['_scope'] = 'user'
            enhanced_config['_source'] = 'claude_cli'
            mcp_servers[f"{server_name}_user"] = enhanced_config
        
        # Check project-specific MCP servers (under each project path)
        for project_path, project_config in config.items():
            if isinstance(project_config, dict) and 'mcpServers' in project_config:
                project_servers = project_config.get('mcpServers', {})
                for server_name, server_config in project_servers.items():
                    enhanced_config = server_config.copy()
                    enhanced_config['_scope'] = 'project'
                    enhanced_config['_source'] = 'claude_cli'
                    enhanced_config['_project_path'] = project_path
                    mcp_servers[f"{server_name}_project_{hash(project_path) % 10000}"] = enhanced_config
        
        return mcp_servers
    
    def convert_to_standard_format(self, claude_servers: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
        """Convert Claude MCP config to standard MCP config format."""
        standard_config = {
            "mcpServers": {}
        }
        
        for server_key, server_config in claude_servers.items():
            # Remove scope suffix for cleaner names
            server_name = server_key.replace('_user', '').replace('_project', '').replace('_local', '')
            
            # Convert Claude format to standard format
            standard_server = {
                "command": server_config.get("command"),
                "args": server_config.get("args", []),
                "env": server_config.get("env", {}),
                "_claude_scope": server_config.get("_scope"),
                "_source": server_config.get("_source")
            }
            
            # Handle stdio vs other transport types
            if server_config.get("transport") == "stdio":
                standard_server["transport"] = "stdio"
            
            standard_config["mcpServers"][server_name] = standard_server
        
        return standard_config
    
    def save_converted_config(self, output_path: str, config_path: Optional[str] = None) -> bool:
        """Save converted Claude config as standard MCP config."""
        try:
            claude_servers = self.get_mcp_servers_from_claude(config_path)
            standard_config = self.convert_to_standard_format(claude_servers)
            
            with open(output_path, 'w') as f:
                json.dump(standard_config, f, indent=2)
            
            return True
        except Exception as e:
            print(f"Error saving converted config: {e}")
            return False
    
    def list_claude_servers(self, config_path: Optional[str] = None) -> List[Dict[str, Any]]:
        """List all MCP servers from Claude configuration."""
        claude_servers = self.get_mcp_servers_from_claude(config_path)
        server_list = []
        
        for server_key, server_config in claude_servers.items():
            server_info = {
                "name": server_key,
                "command": server_config.get("command"),
                "args": server_config.get("args", []),
                "env": server_config.get("env", {}),
                "scope": server_config.get("_scope"),
                "transport": server_config.get("transport", "stdio"),
                "available": self._check_command_available(server_config.get("command"))
            }
            server_list.append(server_info)
        
        return server_list
    
    def _check_command_available(self, command: str) -> bool:
        """Check if a command is available on the system."""
        if not command:
            return False
        
        # Handle docker commands specially
        if command == "docker":
            try:
                import subprocess
                result = subprocess.run(["docker", "--version"], capture_output=True)
                return result.returncode == 0
            except:
                return False
        
        # Check if command exists in PATH
        try:
            import subprocess
            result = subprocess.run(["which", command], capture_output=True)
            return result.returncode == 0
        except:
            return False
    
    def get_server_info(self, server_name: str, config_path: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Get information for a specific server from Claude config."""
        claude_servers = self.get_mcp_servers_from_claude(config_path)
        
        # Try exact match first
        if server_name in claude_servers:
            return claude_servers[server_name]
        
        # Try partial match (without scope suffix)
        for key, config in claude_servers.items():
            if key.startswith(server_name + "_"):
                return config
        
        return None
