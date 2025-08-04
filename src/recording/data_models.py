"""
Data models for storing session information and MCP tool usage.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from datetime import datetime
import json


@dataclass
class MCPToolUsage:
    """Represents a single MCP tool usage during a session."""
    tool_name: str
    server_name: str
    arguments: Dict[str, Any]
    response: Optional[Dict[str, Any]] = None
    timestamp: datetime = field(default_factory=datetime.now)
    execution_order: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'tool_name': self.tool_name,
            'server_name': self.server_name,
            'arguments': self.arguments,
            'response': self.response,
            'timestamp': self.timestamp.isoformat(),
            'execution_order': self.execution_order
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'MCPToolUsage':
        data['timestamp'] = datetime.fromisoformat(data['timestamp'])
        return cls(**data)


@dataclass
class ClaudeInteraction:
    """Represents a Claude prompt-response pair."""
    prompt: str
    response: str
    mcp_tools_used: List[MCPToolUsage] = field(default_factory=list)
    timestamp: datetime = field(default_factory=datetime.now)
    interaction_id: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'prompt': self.prompt,
            'response': self.response,
            'mcp_tools_used': [tool.to_dict() for tool in self.mcp_tools_used],
            'timestamp': self.timestamp.isoformat(),
            'interaction_id': self.interaction_id
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ClaudeInteraction':
        data['timestamp'] = datetime.fromisoformat(data['timestamp'])
        data['mcp_tools_used'] = [MCPToolUsage.from_dict(tool) for tool in data['mcp_tools_used']]
        return cls(**data)


@dataclass
class SessionData:
    """Complete session recording data."""
    session_id: str
    start_time: datetime
    end_time: Optional[datetime] = None
    interactions: List[ClaudeInteraction] = field(default_factory=list)
    shell_commands: List[str] = field(default_factory=list)
    mcp_config_path: Optional[str] = None
    session_goal: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'session_id': self.session_id,
            'start_time': self.start_time.isoformat(),
            'end_time': self.end_time.isoformat() if self.end_time else None,
            'interactions': [interaction.to_dict() for interaction in self.interactions],
            'shell_commands': self.shell_commands,
            'mcp_config_path': self.mcp_config_path,
            'session_goal': self.session_goal
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'SessionData':
        data['start_time'] = datetime.fromisoformat(data['start_time'])
        if data['end_time']:
            data['end_time'] = datetime.fromisoformat(data['end_time'])
        data['interactions'] = [ClaudeInteraction.from_dict(interaction) for interaction in data['interactions']]
        return cls(**data)
    
    def save_to_file(self, filepath: str) -> None:
        """Save session data to JSON file."""
        with open(filepath, 'w') as f:
            json.dump(self.to_dict(), f, indent=2)
    
    @classmethod
    def load_from_file(cls, filepath: str) -> 'SessionData':
        """Load session data from JSON file."""
        with open(filepath, 'r') as f:
            data = json.load(f)
        return cls.from_dict(data)
    
    def add_interaction(self, interaction: ClaudeInteraction) -> None:
        """Add a new Claude interaction to the session."""
        self.interactions.append(interaction)
    
    def get_all_mcp_tools_used(self) -> List[MCPToolUsage]:
        """Get all MCP tools used across all interactions."""
        all_tools = []
        for interaction in self.interactions:
            all_tools.extend(interaction.mcp_tools_used)
        return sorted(all_tools, key=lambda x: x.execution_order)
