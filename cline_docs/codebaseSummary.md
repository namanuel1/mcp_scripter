# Codebase Summary

## Project Overview
MCP Scripter is a tool for recording Claude interactions and generating deterministic scripts that implement actual MCP server method logic.

## Key Components & Relationships

### 1. Session Recording (`src/recording/`)
- **SessionRecorder**: Main session recording functionality with Claude interaction capture
- **InteractionParser**: Parses Claude prompts, responses, and MCP tool usage
- **TmuxWrapper**: Complete terminal capture using /dev/vcs# devices on exit (with fallbacks)
- **DataModels**: Structured representations of session data

### 2. MCP Integration (`src/mcp/`)
- **ConfigParser**: Reads MCP configuration files
- **ServerAnalyzer**: Analyzes MCP server source code
- **MethodExtractor**: Extracts method implementations and signatures
- **ToolMapper**: Maps tool usage to actual method implementations

### 3. Script Generation (`src/generation/`)
- **PatternAnalyzer**: Identifies patterns in recorded sessions
- **ScriptGenerator**: Creates deterministic scripts with embedded method logic
- **TemplateEngine**: Jinja2-based template system for script generation
- **Optimizer**: LLM-based script optimization while preserving functionality

### 4. CLI Interface (`src/cli/`)
- **MainCLI**: Primary command-line interface
- **SubshellManager**: Interactive subshell with recording capabilities
- **SessionManager**: Start, stop, resume session operations
- **ConfigManager**: Tool configuration and settings

## Data Flow Diagram

```
User Input → SubshellManager → SessionRecorder → InteractionParser
                                      ↓
ConfigParser → ServerAnalyzer → MethodExtractor → ToolMapper
                                      ↓
PatternAnalyzer → ScriptGenerator → TemplateEngine → Generated Script
```

## External Dependencies
- MCP configuration files (typically in ~/.config/mcp/ or similar)
- MCP server source code (for method extraction)
- Claude API interactions (recorded during sessions)

## Recent Changes & Impact
- Initial project setup with documentation structure
- Enhanced from basic script recording to comprehensive MCP integration
- Added method logic extraction capability instead of just method calls

## Dev-to-Dev Notes
- See techStack.md for detailed technology choices and justifications
- Current focus is on Session Recording Module (see currentTask.md)
- Method extraction will require careful handling of different MCP server implementations
- Generated scripts should be standalone and not require MCP server connections
