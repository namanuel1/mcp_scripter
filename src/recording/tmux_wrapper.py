"""
VCS Terminal Capture
Captures complete terminal session using /dev/vcs# devices on exit
"""

import os
import subprocess
import tempfile
import re
from pathlib import Path
from datetime import datetime
from typing import Optional

class VCSTerminalCapture:
    """Wrapper that captures terminal session using /dev/vcs# on exit"""
    
    def __init__(self, session_id: str, session_goal: str = "", log_path: str = None):
        self.session_id = session_id
        self.session_goal = session_goal
        self.log_path = Path(log_path) if log_path else Path(f"sessions/{session_id}.log")
        self.start_time = datetime.now()
        
        # Ensure log directory exists
        self.log_path.parent.mkdir(exist_ok=True)
    
    def _is_linux(self) -> bool:
        """Check if we're running on Linux"""
        return os.name == 'posix' and 'linux' in os.uname().sysname.lower()
    
    def _get_current_tty(self) -> Optional[str]:
        """Get the current TTY device"""
        try:
            result = subprocess.run(['tty'], capture_output=True, text=True)
            if result.returncode == 0:
                tty_path = result.stdout.strip()
                return tty_path.split('/dev/')[-1] if '/dev/' in tty_path else None
            return None
        except:
            return None
    
    def _get_vcs_device(self) -> Optional[str]:
        """Get the corresponding /dev/vcs# device for current TTY"""
        current_tty = self._get_current_tty()
        if not current_tty:
            return None
        
        # For ttyN, use /dev/vcsN
        if current_tty.startswith('tty') and current_tty[3:].isdigit():
            vcs_num = current_tty[3:]
            vcs_path = f'/dev/vcs{vcs_num}'
            if os.path.exists(vcs_path) and os.access(vcs_path, os.R_OK):
                return vcs_path
        
        # Fallback: try common VCS devices
        for i in range(1, 13):
            vcs_path = f'/dev/vcs{i}'
            if os.path.exists(vcs_path) and os.access(vcs_path, os.R_OK):
                return vcs_path
        
        return None
    
    def _capture_vcs_content(self, vcs_device: str) -> str:
        """Capture content from /dev/vcs# device"""
        try:
            with open(vcs_device, 'rb') as f:
                raw_content = f.read()
            
            # Convert to text, handling encoding issues
            try:
                content = raw_content.decode('utf-8')
            except UnicodeDecodeError:
                content = raw_content.decode('latin-1', errors='ignore')
            
            return self._clean_terminal_content(content)
            
        except Exception as e:
            print(f"Error reading from {vcs_device}: {e}")
            return ""
    
    def _clean_terminal_content(self, raw_content: str) -> str:
        """Clean raw terminal content"""
        if not raw_content:
            return ""
        
        # Remove null bytes and control characters (except newlines and tabs)
        cleaned = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]', '', raw_content)
        
        # Split into lines and clean each line
        lines = cleaned.split('\n')
        cleaned_lines = []
        
        for line in lines:
            # Strip trailing whitespace but preserve leading spaces for indentation
            line = line.rstrip()
            cleaned_lines.append(line)
        
        # Remove excessive empty lines at the end, but keep some structure
        while len(cleaned_lines) > 1 and not cleaned_lines[-1].strip():
            cleaned_lines.pop()
        
        return '\n'.join(cleaned_lines)
    
    def _create_clean_capture_script(self) -> str:
        """Create a simple script that logs commands cleanly without noise"""
        # Create a temporary script file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.sh', delete=False) as f:
            script_content = f'''#!/bin/bash

# MCP Scripter Clean Command Logger
SESSION_LOG="{self.log_path}"
TEMP_LOG="/tmp/mcp_session_$$.log"

# Initialize log file
{{
    echo "# MCP Scripter Clean Session Log"
    echo "# Session: {self.session_id}"
    echo "# Goal: {self.session_goal}"
    echo "# Started: $(date)"
    echo ""
}} > "$TEMP_LOG"

# Function to save session
save_session() {{
    echo "" >> "$TEMP_LOG"
    echo "# Session ended: $(date)" >> "$TEMP_LOG"
    
    # Copy to final location  
    cp "$TEMP_LOG" "$SESSION_LOG"
    rm -f "$TEMP_LOG"
    
    echo ""
    echo "✅ Clean session log saved to: $SESSION_LOG"
}}

# Set up exit trap
trap save_session EXIT INT TERM

echo "🎬 Clean recording started"
echo "💡 Commands you run will be logged cleanly"
echo "🔧 Type 'exit' when done"
echo ""

# Set custom prompt
export PS1="[{self.session_id[:8]}] $ "

# Simple interactive loop that logs commands
while true; do
    # Read command from user
    read -e -p "$PS1" cmd
    
    # Check for exit
    if [[ "$cmd" == "exit" ]]; then
        break
    fi
    
    # Skip empty commands
    if [[ -z "$cmd" ]]; then
        continue
    fi
    
    # Log the command
    echo "$ $cmd" >> "$TEMP_LOG"
    
    # Execute the command and capture output
    if [[ -n "$cmd" ]]; then
        # For interactive commands, use screen hardcopy to capture terminal content
        if [[ "$cmd" =~ ^claude[[:space:]] ]] || [[ "$cmd" =~ ^(vim|nano|less|more|top|htop) ]]; then
            echo "# Starting interactive command: $cmd" >> "$TEMP_LOG"
            
            echo "# Running interactive command: $cmd" >> "$TEMP_LOG"
            echo "🎥 Running: $cmd"
            
            # Run the command normally
            eval "$cmd"
            exit_code=$?
            
            # IMMEDIATELY after command exits, capture what's displayed on terminal
            if command -v screen >/dev/null 2>&1; then
                HARDCOPY_FILE="/tmp/screen_capture_$$.txt"
                
                echo "📸 Capturing terminal display..."
                
                # Capture current terminal display from the current screen session
                screen -X hardcopy "$HARDCOPY_FILE" 2>/dev/null || \
                screen -S "mcp_record_{self.session_id[:8]}" -X hardcopy "$HARDCOPY_FILE" 2>/dev/null
                
                if [[ -f "$HARDCOPY_FILE" ]] && [[ -s "$HARDCOPY_FILE" ]]; then
                    echo "# Terminal visual capture:" >> "$TEMP_LOG"
                    cat "$HARDCOPY_FILE" >> "$TEMP_LOG"
                    rm -f "$HARDCOPY_FILE"
                    echo "✅ Visual content captured!"
                else
                    echo "# Terminal capture attempted but file empty" >> "$TEMP_LOG"
                fi
            else
                echo "# Screen not available for capture" >> "$TEMP_LOG"
                echo "📦 Install screen: brew install screen (macOS) or apt install screen (Linux)"
            fi
            
            if [[ $exit_code -ne 0 ]]; then
                echo "# Exit code: $exit_code" >> "$TEMP_LOG"
            fi
        else
            # Non-interactive command - capture output
            output=$(eval "$cmd" 2>&1)
            exit_code=$?
            
            # Display output to user AND log it
            if [[ -n "$output" ]]; then
                echo "$output"  # Show to user
                echo "$output" >> "$TEMP_LOG"  # Log to file
            fi
            
            # Show exit code if non-zero
            if [[ $exit_code -ne 0 ]]; then
                echo "# Exit code: $exit_code"
                echo "# Exit code: $exit_code" >> "$TEMP_LOG"
            fi
        fi
        
        # Add spacing
        echo "" >> "$TEMP_LOG"
    fi
done

echo "Session ended"
'''
            f.write(script_content)
            script_path = f.name
        
        # Make script executable
        os.chmod(script_path, 0o755)
        return script_path
    
    def run_interactive_session(self) -> str:
        """Run a VCS-based terminal capture session"""
        
        # Check if we're on Linux
        if not self._is_linux():
            print("⚠️  VCS capture is only supported on Linux systems")
            print("💡 On other systems, consider using 'script' command or tmux")
            
            # Fallback to simple script-based recording
            return self._run_fallback_session()
        
        # Check if we can access VCS devices
        vcs_device = self._get_vcs_device()
        if not vcs_device:
            print("❌ Cannot access /dev/vcs# devices")
            print("💡 You may need to run as root or check permissions")
            print("📝 Falling back to history-based capture...")
            
            return self._run_fallback_session()
        
        print(f"🎯 Using VCS device: {vcs_device}")
        
        # Create and run clean capture script
        script_path = self._create_clean_capture_script()
        if not script_path:
            print("❌ Failed to create capture script")
            return str(self.log_path)
        
        try:
            # Run the capture script
            subprocess.run(['bash', script_path], cwd=os.getcwd())
            
        except KeyboardInterrupt:
            print("\n⚠️  Session interrupted")
            
        finally:
            # Clean up temporary script
            try:
                os.unlink(script_path)
            except:
                pass
        
        return str(self.log_path)
    
    def _run_fallback_session(self) -> str:
        """Run a clean capture session inside a screen session for visual capture"""
        print("🔄 Starting clean terminal capture session...")
        
        # Check if screen is available
        if not subprocess.run(['which', 'screen'], capture_output=True).returncode == 0:
            print("📦 Installing screen for visual capture...")
            # Try to install screen
            if subprocess.run(['which', 'brew'], capture_output=True).returncode == 0:
                subprocess.run(['brew', 'install', 'screen'], capture_output=True)
            else:
                print("❌ Please install screen: brew install screen (macOS) or apt install screen (Linux)")
                return str(self.log_path)
        
        # Create a capture script that logs commands as they're executed
        script_path = self._create_clean_capture_script()
        if not script_path:
            print("❌ Failed to create capture script")
            return str(self.log_path)
        
        try:
            # Automatically start screen session and run our script inside it
            screen_session = f"mcp_record_{self.session_id[:8]}"
            print(f"🎬 Starting screen session: {screen_session}")
            
            # Start screen with our capture script
            subprocess.run(['screen', '-S', screen_session, 'bash', script_path], cwd=os.getcwd())
            
        except KeyboardInterrupt:
            print("\n⚠️  Session interrupted")
            
        finally:
            # Clean up temporary script
            try:
                os.unlink(script_path)
            except:
                pass
        
        return str(self.log_path)


def run_tmux_capture(session_id: str, session_goal: str = "", log_path: str = None) -> str:
    """
    Run a complete terminal capture session using VCS devices
    
    Args:
        session_id: Unique session identifier
        session_goal: Description of what this session aims to accomplish
        log_path: Path where to save the session log
    
    Returns:
        Path to the saved session log
    """
    wrapper = VCSTerminalCapture(session_id, session_goal, log_path)
    return wrapper.run_interactive_session()
