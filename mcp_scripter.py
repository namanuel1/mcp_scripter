#!/usr/bin/env python3
"""
MCP Scripter - Main entry point

Records Claude interactions and MCP tool usage, then generates deterministic scripts
that implement the actual method logic from MCP servers.
"""

import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

from cli.main_cli import main

if __name__ == "__main__":
    sys.exit(main())
