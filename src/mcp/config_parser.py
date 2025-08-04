"""
Parser for MCP configuration files and server discovery.
"""

import json
import os
from pathlib import Path
from typing import Dict, List, Any, Optional
import subprocess


class MCPConfigParser:
    """Parses MCP configuration files and discovers available servers."""
    
    def __init__(self):
        self.config_paths = [
            Path.home() / ".config" / "mcp" / "config.json",
            Path.home() / ".mcp" / "config.json",
            Path("/etc/mcp/config.json"),
            Path("mcp_config.json"),  # Local config
        ]
    
    def find_config_file(self) -> Optional[Path]:
        """Find the MCP configuration file."""
        for config_path in self.config_paths:
            if config_path.exists():
                return config_path
        return None
    
    def parse_config(self, config_path: Optional[str] = None) -> Dict[str, Any]:
        """Parse MCP configuration file."""
        if config_path:
            config_file = Path(config_path)
        else:
            config_file = self.find_config_file()
        
        if not config_file or not config_file.exists():
            return {"mcpServers": {}}
        
        try:
            with open(config_file, 'r') as f:
                config = json.load(f)
            return config
        except (json.JSONDecodeError, IOError) as e:
            print(f"Warning: Could not parse MCP config file {config_file}: {e}")
            return {"mcpServers": {}}
    
    def get_server_configs(self, config_path: Optional[str] = None) -> Dict[str, Dict[str, Any]]:
        """Get all MCP server configurations."""
        config = self.parse_config(config_path)
        return config.get("mcpServers", {})
    
    def get_server_info(self, server_name: str, config_path: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Get configuration for a specific MCP server."""
        servers = self.get_server_configs(config_path)
        return servers.get(server_name)
    
    def discover_server_executable(self, server_config: Dict[str, Any]) -> Optional[str]:
        """Discover the executable path for an MCP server."""
        command = server_config.get("command")
        if not command:
            return None
        
        if isinstance(command, list):
            executable = command[0]
        else:
            executable = command
        
        # Check if it's an absolute path
        if os.path.isabs(executable) and os.path.exists(executable):
            return executable
        
        # Check if it's in PATH
        try:
            result = subprocess.run(["which", executable], capture_output=True, text=True)
            if result.returncode == 0:
                return result.stdout.strip()
        except subprocess.SubprocessError:
            pass
        
        # Check common locations
        common_paths = [
            Path.home() / ".local" / "bin" / executable,
            Path("/usr/local/bin") / executable,
            Path("/usr/bin") / executable,
        ]
        
        for path in common_paths:
            if path.exists():
                return str(path)
        
        return None
    
    def get_server_source_path(self, server_config: Dict[str, Any]) -> Optional[str]:
        """Try to determine the source code path for an MCP server."""
        # Check if there's a source path in config
        if "source_path" in server_config:
            return server_config["source_path"]
        
        # Try to infer from command
        command = server_config.get("command")
        if not command:
            return None
        
        if isinstance(command, list):
            script_path = command[0]
        else:
            script_path = command
        
        # If it's a Python script, return its directory
        if script_path.endswith('.py') and os.path.exists(script_path):
            return os.path.dirname(script_path)
        
        # Try to find source in common MCP server locations
        server_name = server_config.get("name", "")
        common_source_paths = [
            Path.home() / "mcp-servers" / server_name,
            Path.home() / ".local" / "share" / "mcp" / server_name,
            Path("/usr/local/share/mcp") / server_name,
        ]
        
        for path in common_source_paths:
            if path.exists():
                return str(path)
        
        return None
    
    def list_available_servers(self, config_path: Optional[str] = None) -> List[Dict[str, Any]]:
        """List all available MCP servers with their details."""
        servers = self.get_server_configs(config_path)
        server_list = []
        
        for server_name, server_config in servers.items():
            executable = self.discover_server_executable(server_config)
            source_path = self.get_server_source_path(server_config)
            
            server_info = {
                "name": server_name,
                "config": server_config,
                "executable": executable,
                "source_path": source_path,
                "available": executable is not None
            }
            server_list.append(server_info)
        
        return server_list
    
    def validate_server_config(self, server_config: Dict[str, Any]) -> List[str]:
        """Validate an MCP server configuration and return any issues."""
        issues = []
        
        if "command" not in server_config:
            issues.append("Missing 'command' field")
        else:
            executable = self.discover_server_executable(server_config)
            if not executable:
                issues.append(f"Executable not found: {server_config['command']}")
        
        # Check for required fields based on server type
        if "args" in server_config and not isinstance(server_config["args"], list):
            issues.append("'args' field must be a list")
        
        if "env" in server_config and not isinstance(server_config["env"], dict):
            issues.append("'env' field must be a dictionary")
        
        return issues
    
    def get_server_capabilities(self, server_name: str, config_path: Optional[str] = None) -> Dict[str, Any]:
        """Get capabilities information for a server (if available in config)."""
        server_config = self.get_server_info(server_name, config_path)
        if not server_config:
            return {}
        
        # Some servers might include capability information in their config
        capabilities = {
            "tools": server_config.get("tools", []),
            "resources": server_config.get("resources", []),
            "prompts": server_config.get("prompts", [])
        }
        
        return capabilities
