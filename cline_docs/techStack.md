# Technology Stack

## Core Language
- **Python 3.8+** - Main implementation language for robust text processing, JSON handling, and subprocess management

## Session Recording & Management
- **subprocess** - For launching and managing interactive subshells
- **tempfile** - Secure temporary file handling for session scripts
- **script** command - Unix/macOS terminal session recording
- **JSON** - Structured data storage for session metadata

## MCP Integration
- **JSON Schema** - For parsing MCP configuration files
- **AST (Abstract Syntax Tree)** - Python code analysis for method extraction
- **importlib** - Dynamic module loading for MCP server analysis
- **inspect** - Runtime method signature and source code extraction

## Text Processing & Analysis
- **re (regex)** - Pattern matching for log cleaning and interaction parsing
- **difflib** - Comparing and analyzing code changes
- **tokenize** - Python source code tokenization

## Script Generation
- **Jinja2** - Template engine for generating deterministic scripts
- **black** - Code formatting for generated Python scripts
- **ast** - Code generation and manipulation

## Data Storage
- **sqlite3** - Lightweight database for session history and method cache
- **pickle** - Serialization for complex Python objects
- **pathlib** - Modern path handling

## CLI Interface
- **argparse** - Command-line argument parsing
- **rich** - Enhanced terminal output and progress bars
- **prompt_toolkit** - Interactive command-line interfaces

## Architecture Decisions

### Why Python?
- Excellent text processing capabilities for log parsing
- Strong introspection features for analyzing MCP server code
- Rich ecosystem for CLI tools and code generation
- Native subprocess management for shell interaction

### Why SQLite?
- Lightweight, serverless database perfect for local tool
- Excellent support for structured queries on session data
- No external dependencies or setup required

### Why Jinja2 for Templates?
- Powerful templating with logic support
- Clean separation of template and data
- Widely used and well-documented
