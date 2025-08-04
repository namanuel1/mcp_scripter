# MCP Scripter

A powerful tool that records Claude interactions and MCP tool usage, then generates deterministic scripts that implement the actual method logic from MCP servers instead of calling them directly.

## Overview

MCP Scripter solves the problem of recreating complex workflows that involve Claude interactions and MCP (Model Context Protocol) tool usage. Instead of just recording the tool calls, it extracts and embeds the actual implementation logic from MCP servers, creating standalone scripts that can be run without requiring the original MCP server connections.

## Key Features

- 🎬 **Session Recording**: Records interactive shell sessions with Claude interactions and MCP tool usage
- 🔍 **MCP Integration**: Automatically discovers and analyzes MCP server configurations
- 🧠 **Method Extraction**: Extracts actual implementation logic from MCP server source code
- 📝 **Script Generation**: Creates deterministic, standalone Python scripts
- 🔧 **Tool Analysis**: Analyzes available MCP servers and their capabilities
- 💾 **Session Management**: Save, load, and analyze recorded sessions

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd mcp_scripter
```

2. Make the main script executable:
```bash
chmod +x mcp_scripter.py
```

3. Optionally, create a symlink for easier access:
```bash
ln -s $(pwd)/mcp_scripter.py /usr/local/bin/mcp-scripter
```

## Quick Start

### 1. Record a Session

Start a new recording session where you'll perform tasks with Claude and MCP tools:

```bash
python mcp_scripter.py record --goal "Create a web scraper for news articles"
```

This launches an interactive subshell where you can:
- Run shell commands
- Interact with Claude
- Use MCP tools
- Type `chatmind` to exit and save the session

### 2. List Recorded Sessions

View all your recorded sessions:

```bash
python mcp_scripter.py list --detailed
```

### 3. Generate a Script

Create a deterministic script from a recorded session:

```bash
python mcp_scripter.py generate session_20240102_143022_abc123
```

This generates a standalone Python script that reproduces your session by implementing the actual MCP method logic.

### 4. Run the Generated Script

Execute your generated script:

```bash
python session_20240102_143022_abc123_script.py
```

## Commands

### `record` - Start Recording Session

```bash
python mcp_scripter.py record [OPTIONS]
```

**Options:**
- `--goal, -g`: Description of what you want to accomplish
- `--config, -c`: Path to MCP config file

**Example:**
```bash
python mcp_scripter.py record --goal "Analyze GitHub repository and create documentation"
```

### `list` - List Sessions

```bash
python mcp_scripter.py list [OPTIONS]
```

**Options:**
- `--detailed, -d`: Show detailed information for each session

### `generate` - Generate Script

```bash
python mcp_scripter.py generate SESSION_ID [OPTIONS]
```

**Options:**
- `--output, -o`: Output file for generated script
- `--optimize`: Use LLM to optimize the generated script

**Example:**
```bash
python mcp_scripter.py generate session_20240102_143022_abc123 --output my_automation.py
```

### `servers` - Show MCP Servers

```bash
python mcp_scripter.py servers [OPTIONS]
```

**Options:**
- `--config, -c`: Path to MCP config file

### `analyze-server` - Analyze Server Methods

```bash
python mcp_scripter.py analyze-server SERVER_NAME [OPTIONS]
```

**Options:**
- `--config, -c`: Path to MCP config file
- `--save, -s`: Save analysis to file

**Example:**
```bash
python mcp_scripter.py analyze-server github-server --save github_analysis.json
```

### `show` - Show Session Details

```bash
python mcp_scripter.py show SESSION_ID
```

## How It Works

### 1. Session Recording

When you start a recording session, MCP Scripter:
- Launches an enhanced interactive shell
- Monitors all commands and interactions
- Detects Claude prompts and responses
- Captures MCP tool usage with parameters
- Records execution order and timing

### 2. MCP Integration

The tool automatically:
- Discovers MCP configuration files
- Analyzes server configurations
- Locates server source code
- Extracts method implementations using AST parsing

### 3. Script Generation

For each recorded session, the generator:
- Analyzes all MCP tools used
- Extracts the actual implementation logic from server source code
- Creates standalone functions that reproduce the tool behavior
- Generates a complete Python script with proper execution order
- Includes error handling and logging

### 4. Method Logic Implementation

Instead of calling MCP servers, generated scripts:
- Embed the actual method implementations
- Include all necessary dependencies
- Provide standalone execution without server connections
- Maintain the exact same functionality and behavior

## Configuration

### MCP Configuration

MCP Scripter automatically discovers MCP configuration files in these locations:
- `~/.config/mcp/config.json`
- `~/.mcp/config.json`
- `/etc/mcp/config.json`
- `./mcp_config.json` (local)

### Example MCP Config

```json
{
  "mcpServers": {
    "github-server": {
      "command": "python",
      "args": ["/path/to/github-server/main.py"],
      "source_path": "/path/to/github-server"
    },
    "weather-server": {
      "command": "node",
      "args": ["/path/to/weather-server/index.js"],
      "source_path": "/path/to/weather-server"
    }
  }
}
```

## Project Structure

```
mcp_scripter/
├── mcp_scripter.py          # Main entry point
├── src/
│   ├── recording/           # Session recording components
│   │   ├── session_recorder.py
│   │   ├── interaction_parser.py
│   │   └── data_models.py
│   ├── mcp/                 # MCP integration
│   │   ├── config_parser.py
│   │   └── method_extractor.py
│   ├── generation/          # Script generation
│   │   └── script_generator.py
│   └── cli/                 # Command-line interface
│       └── main_cli.py
├── sessions/                # Recorded sessions (created automatically)
├── cline_docs/             # Project documentation
└── README.md
```

## Examples

### Example 1: Web Scraping Automation

```bash
# Record a session where you create a web scraper
python mcp_scripter.py record --goal "Create web scraper for news articles"

# In the recording session:
# - Use Claude to write scraping code
# - Use MCP tools for file operations
# - Test the scraper
# - Type 'chatmind' to exit

# Generate the automation script
python mcp_scripter.py generate session_20240102_143022_abc123

# Run the generated script anytime
python session_20240102_143022_abc123_script.py
```

### Example 2: GitHub Repository Analysis

```bash
# Record analysis workflow
python mcp_scripter.py record --goal "Analyze GitHub repo and create docs"

# Generate script with optimization
python mcp_scripter.py generate session_20240102_150000_def456 --optimize

# The generated script will include actual GitHub API logic
python session_20240102_150000_def456_script.py
```

## Advanced Features

### Method Logic Extraction

MCP Scripter uses Python AST (Abstract Syntax Tree) parsing to:
- Analyze MCP server source code
- Extract function implementations
- Identify dependencies between methods
- Generate standalone implementations

### Session Analysis

Each session captures:
- Claude interaction patterns
- MCP tool usage sequences
- Shell command execution
- Timing and execution order
- Success/failure states

### Generated Script Features

Generated scripts include:
- Complete method implementations from MCP servers
- Proper error handling and logging
- Execution progress tracking
- Results saving in JSON format
- Standalone execution (no MCP server required)

## Troubleshooting

### Common Issues

1. **MCP Config Not Found**
   - Ensure MCP configuration file exists in expected locations
   - Use `--config` flag to specify custom location

2. **Server Source Code Not Found**
   - Verify `source_path` in MCP configuration
   - Ensure server source code is accessible

3. **Method Extraction Fails**
   - Check that server source code is valid Python
   - Verify server uses standard MCP patterns

4. **Generated Script Errors**
   - Review the generated script for missing dependencies
   - Check that all required imports are included

### Debug Mode

For debugging, you can examine:
- Session JSON files in `sessions/` directory
- Cleaned log files (`*_cleaned.log`)
- Generated script source code

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

[Add your license information here]

## Support

For issues and questions:
- Check the troubleshooting section
- Review session logs for debugging
- Open an issue on the repository
