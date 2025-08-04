"""
Enhanced session recorder that captures Claude interactions and MCP tool usage.
"""

import os
import re
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional, List

from .data_models import SessionData
from .interaction_parser import InteractionParser


class SessionRecorder:
    """Enhanced session recorder with Claude interaction and MCP tool tracking."""
    
    def __init__(self, sessions_dir: str = "sessions"):
        self.sessions_dir = Path(sessions_dir)
        self.sessions_dir.mkdir(exist_ok=True)
        self.current_session: Optional[SessionData] = None
        self.parser = InteractionParser()
        self.ansi_escape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')
    
    def start_session(self, session_goal: str = "", mcp_config_path: Optional[str] = None) -> str:
        """Start a new recording session."""
        session_id = f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{str(uuid.uuid4())[:8]}"
        
        self.current_session = SessionData(
            session_id=session_id,
            start_time=datetime.now(),
            session_goal=session_goal,
            mcp_config_path=mcp_config_path
        )
        
        print(f"🎬 Starting session: {session_id}")
        if session_goal:
            print(f"📝 Goal: {session_goal}")
        
        return session_id
    
    def record_interactive_session(self) -> str:
        """Record an interactive shell session with clean logging (no script command)."""
        if not self.current_session:
            raise ValueError("No active session. Call start_session() first.")
        
        session_log_path = self.sessions_dir / f"{self.current_session.session_id}.log"
        
        # Import the tmux wrapper
        from .tmux_wrapper import run_tmux_capture
        
        # Run complete terminal capture using tmux
        return run_tmux_capture(
            session_id=self.current_session.session_id,
            session_goal=self.current_session.session_goal,
            log_path=str(session_log_path)
        )
    
    def end_session(self, log_path: str) -> SessionData:
        """End the current session and process the recorded data."""
        if not self.current_session:
            raise ValueError("No active session to end.")
        
        self.current_session.end_time = datetime.now()
        
        # Process the session log
        self._process_session_log(log_path)
        
        # Save session data
        session_file = self.sessions_dir / f"{self.current_session.session_id}.json"
        self.current_session.save_to_file(str(session_file))
        
        print(f"✅ Session ended: {self.current_session.session_id}")
        print(f"📊 Interactions recorded: {len(self.current_session.interactions)}")
        print(f"🔧 MCP tools used: {len(self.current_session.get_all_mcp_tools_used())}")
        print(f"💾 Session saved: {session_file}")
        
        completed_session = self.current_session
        self.current_session = None
        
        return completed_session
    
    def _process_session_log(self, log_path: str) -> None:
        """Process the raw session log and extract structured data."""
        with open(log_path, "r", encoding="utf-8", errors="ignore") as f:
            raw_content = f.read()
        
        # Clean the log content
        cleaned_content = self._clean_log_content(raw_content)
        
        # Parse Claude interactions
        interactions = self.parser.parse_session_log(cleaned_content)
        for interaction in interactions:
            self.current_session.add_interaction(interaction)
        
        # Extract shell commands
        shell_commands = self.parser.extract_shell_commands(cleaned_content)
        self.current_session.shell_commands.extend(shell_commands)
        
        # Save cleaned log for reference
        cleaned_log_path = self.sessions_dir / f"{self.current_session.session_id}_cleaned.log"
        with open(cleaned_log_path, "w") as f:
            f.write(cleaned_content)
    
    def _clean_log_content(self, content: str) -> str:
        """Clean raw log content by removing ANSI codes and noise, focusing on Claude interactions."""
        lines = content.split('\n')
        cleaned_lines = []
        
        for line in lines:
            # Remove ANSI escape sequences
            line = self.ansi_escape.sub('', line)
            
            # Remove shell prompts like `$ ` or `>>> ` or session prompts
            line = re.sub(r'^\s*\[[^\]]+\]\s*\$\s*', '', line)
            line = re.sub(r'^\s*\$\s*', '', line)
            line = re.sub(r'^\s*>>>\s*', '', line)
            
            # Strip leading/trailing whitespace
            line = line.strip()
            
            # Skip empty or noise lines
            if not line:
                continue
            
            # Skip script metadata and session setup
            if line.startswith("Script started on") or line.startswith("Script done on"):
                continue
            if "MCP Scripter Recording Session" in line:
                continue
            if line.startswith("Goal:") and "MCP Scripter" in content[:200]:
                continue
            if line.startswith("Type 'chatmind' to exit"):
                continue
            if line.startswith("All Claude interactions"):
                continue
            if "Ending session and generating script" in line:
                continue
            
            # Skip common shell noise
            if line in ["exit", "clear", "ls", "pwd"]:
                continue
            if line.startswith("cd ") and len(line.split()) == 2:
                continue
            
            # Skip repetitive prompts or empty command echoes
            if re.match(r'^SHELL_CMD:\s*$', line):
                continue
            if re.match(r'^MCP_TOOL_(START|END):\s*$', line):
                continue
            
            # Keep lines that contain actual content
            cleaned_lines.append(line)
        
        return '\n'.join(cleaned_lines)
    
    def load_session(self, session_id: str) -> SessionData:
        """Load a previously recorded session."""
        session_file = self.sessions_dir / f"{session_id}.json"
        if not session_file.exists():
            raise FileNotFoundError(f"Session {session_id} not found")
        
        return SessionData.load_from_file(str(session_file))
    
    def list_sessions(self) -> List[str]:
        """List all recorded sessions."""
        session_files = list(self.sessions_dir.glob("session_*.json"))
        return [f.stem for f in session_files]
    
    def get_session_summary(self, session_id: str) -> dict:
        """Get a summary of a recorded session."""
        session = self.load_session(session_id)
        
        return {
            "session_id": session.session_id,
            "goal": session.session_goal,
            "start_time": session.start_time.isoformat(),
            "end_time": session.end_time.isoformat() if session.end_time else None,
            "duration_minutes": (
                (session.end_time - session.start_time).total_seconds() / 60
                if session.end_time else None
            ),
            "interactions_count": len(session.interactions),
            "mcp_tools_count": len(session.get_all_mcp_tools_used()),
            "shell_commands_count": len(session.shell_commands),
            "mcp_servers_used": list(set(
                tool.server_name for tool in session.get_all_mcp_tools_used()
            ))
        }
