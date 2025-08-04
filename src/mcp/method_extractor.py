"""
Extracts method implementations from MCP server source code.
"""

import ast
import inspect
import importlib.util
import sys
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
import json


class MethodExtractor:
    """Extracts and analyzes method implementations from MCP server source code."""
    
    def __init__(self):
        self.extracted_methods = {}
        self.server_modules = {}
    
    def extract_from_source_path(self, source_path: str, server_name: str) -> Dict[str, Any]:
        """Extract methods from MCP server source code directory."""
        source_dir = Path(source_path)
        if not source_dir.exists():
            return {}
        
        methods_info = {
            "server_name": server_name,
            "source_path": source_path,
            "tools": {},
            "resources": {},
            "handlers": {},
            "utilities": {}
        }
        
        # Find Python files in the source directory
        python_files = list(source_dir.rglob("*.py"))
        
        for py_file in python_files:
            file_methods = self._extract_from_file(py_file)
            self._categorize_methods(file_methods, methods_info)
        
        return methods_info
    
    def _extract_from_file(self, file_path: Path) -> Dict[str, Any]:
        """Extract methods from a single Python file."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                source_code = f.read()
            
            tree = ast.parse(source_code)
            methods = {}
            
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    method_info = self._analyze_function(node, source_code, file_path)
                    methods[node.name] = method_info
                elif isinstance(node, ast.AsyncFunctionDef):
                    method_info = self._analyze_function(node, source_code, file_path)
                    methods[node.name] = method_info
                elif isinstance(node, ast.ClassDef):
                    class_methods = self._analyze_class(node, source_code, file_path)
                    methods.update(class_methods)
            
            return methods
            
        except Exception as e:
            print(f"Warning: Could not parse {file_path}: {e}")
            return {}
    
    def _analyze_function(self, node: ast.FunctionDef, source_code: str, file_path: Path) -> Dict[str, Any]:
        """Analyze a function node and extract its information."""
        # Get the source code for this function
        try:
            func_source = ast.get_source_segment(source_code, node)
        except:
            func_source = f"# Could not extract source for {node.name}"
        
        # Extract docstring
        docstring = ast.get_docstring(node)
        
        # Extract arguments
        args_info = self._extract_function_args(node)
        
        # Extract decorators
        decorators = [ast.unparse(dec) for dec in node.decorator_list]
        
        # Determine if it's an MCP tool handler
        is_tool_handler = any('tool' in dec.lower() for dec in decorators)
        is_resource_handler = any('resource' in dec.lower() for dec in decorators)
        
        return {
            "name": node.name,
            "source": func_source,
            "docstring": docstring,
            "arguments": args_info,
            "decorators": decorators,
            "is_async": isinstance(node, ast.AsyncFunctionDef),
            "is_tool_handler": is_tool_handler,
            "is_resource_handler": is_resource_handler,
            "file_path": str(file_path),
            "line_number": node.lineno
        }
    
    def _analyze_class(self, node: ast.ClassDef, source_code: str, file_path: Path) -> Dict[str, Any]:
        """Analyze a class node and extract its methods."""
        class_methods = {}
        
        for item in node.body:
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                method_info = self._analyze_function(item, source_code, file_path)
                method_info["class_name"] = node.name
                class_methods[f"{node.name}.{item.name}"] = method_info
        
        return class_methods
    
    def _extract_function_args(self, node: ast.FunctionDef) -> List[Dict[str, Any]]:
        """Extract function argument information."""
        args_info = []
        
        # Regular arguments
        for arg in node.args.args:
            arg_info = {
                "name": arg.arg,
                "type": ast.unparse(arg.annotation) if arg.annotation else None,
                "kind": "positional"
            }
            args_info.append(arg_info)
        
        # Keyword-only arguments
        for arg in node.args.kwonlyargs:
            arg_info = {
                "name": arg.arg,
                "type": ast.unparse(arg.annotation) if arg.annotation else None,
                "kind": "keyword_only"
            }
            args_info.append(arg_info)
        
        # Defaults
        defaults = node.args.defaults
        if defaults:
            # Apply defaults to the last N arguments
            num_defaults = len(defaults)
            for i, default in enumerate(defaults):
                arg_index = len(args_info) - num_defaults + i
                if arg_index >= 0 and arg_index < len(args_info):
                    args_info[arg_index]["default"] = ast.unparse(default)
        
        return args_info
    
    def _categorize_methods(self, methods: Dict[str, Any], methods_info: Dict[str, Any]) -> None:
        """Categorize extracted methods into tools, resources, handlers, etc."""
        for method_name, method_info in methods.items():
            if method_info["is_tool_handler"]:
                methods_info["tools"][method_name] = method_info
            elif method_info["is_resource_handler"]:
                methods_info["resources"][method_name] = method_info
            elif any(keyword in method_name.lower() for keyword in ["handle", "process", "execute"]):
                methods_info["handlers"][method_name] = method_info
            else:
                methods_info["utilities"][method_name] = method_info
    
    def extract_tool_implementation(self, tool_name: str, server_methods: Dict[str, Any]) -> Optional[str]:
        """Extract the complete implementation for a specific tool."""
        # Look for the tool in different categories
        for category in ["tools", "handlers", "utilities"]:
            for method_name, method_info in server_methods.get(category, {}).items():
                if (tool_name.lower() in method_name.lower() or 
                    method_name.lower() in tool_name.lower()):
                    return self._generate_standalone_implementation(method_info, server_methods)
        
        return None
    
    def _generate_standalone_implementation(self, method_info: Dict[str, Any], server_methods: Dict[str, Any]) -> str:
        """Generate a standalone implementation of a method with its dependencies."""
        implementation_parts = []
        
        # Add necessary imports
        implementation_parts.append("# Generated standalone implementation")
        implementation_parts.append("import json")
        implementation_parts.append("import os")
        implementation_parts.append("import sys")
        implementation_parts.append("from typing import Dict, List, Any, Optional")
        implementation_parts.append("")
        
        # Add utility functions that this method might depend on
        dependencies = self._find_method_dependencies(method_info, server_methods)
        for dep_name, dep_info in dependencies.items():
            implementation_parts.append(f"# Dependency: {dep_name}")
            implementation_parts.append(dep_info["source"])
            implementation_parts.append("")
        
        # Add the main method
        implementation_parts.append(f"# Main method: {method_info['name']}")
        implementation_parts.append(method_info["source"])
        implementation_parts.append("")
        
        # Add a wrapper function to make it callable
        wrapper_code = self._generate_wrapper_function(method_info)
        implementation_parts.append(wrapper_code)
        
        return "\n".join(implementation_parts)
    
    def _find_method_dependencies(self, method_info: Dict[str, Any], server_methods: Dict[str, Any]) -> Dict[str, Any]:
        """Find methods that the given method depends on."""
        dependencies = {}
        method_source = method_info["source"]
        
        # Simple dependency detection - look for function calls in the source
        for category in server_methods:
            for dep_name, dep_info in server_methods[category].items():
                simple_name = dep_name.split('.')[-1]  # Remove class prefix if present
                if (simple_name in method_source and 
                    simple_name != method_info["name"] and
                    dep_name not in dependencies):
                    dependencies[dep_name] = dep_info
        
        return dependencies
    
    def _generate_wrapper_function(self, method_info: Dict[str, Any]) -> str:
        """Generate a wrapper function to make the method easily callable."""
        method_name = method_info["name"]
        args_info = method_info["arguments"]
        
        # Generate parameter list
        params = []
        for arg in args_info:
            if arg["name"] != "self":  # Skip self parameter
                if "default" in arg:
                    params.append(f"{arg['name']}={arg['default']}")
                else:
                    params.append(arg["name"])
        
        params_str = ", ".join(params)
        
        # Generate the wrapper
        wrapper = f"""
def execute_{method_name}({params_str}):
    \"\"\"
    Standalone execution wrapper for {method_name}
    
    Original docstring:
    {method_info.get('docstring', 'No docstring available')}
    \"\"\"
    try:
        {"await " if method_info["is_async"] else ""}{method_name}({params_str})
    except Exception as e:
        return {{"error": str(e), "success": False}}
    
    return {{"success": True}}

if __name__ == "__main__":
    # Example usage
    import sys
    if len(sys.argv) > 1:
        # Parse arguments from command line
        args = json.loads(sys.argv[1])
        result = execute_{method_name}(**args)
        print(json.dumps(result, indent=2))
    else:
        print("Usage: python script.py '{json_args}'")
"""
        
        return wrapper
    
    def save_extracted_methods(self, methods_info: Dict[str, Any], output_path: str) -> None:
        """Save extracted methods information to a JSON file."""
        # Convert to JSON-serializable format
        serializable_info = self._make_json_serializable(methods_info)
        
        with open(output_path, 'w') as f:
            json.dump(serializable_info, f, indent=2)
    
    def _make_json_serializable(self, obj: Any) -> Any:
        """Convert object to JSON-serializable format."""
        if isinstance(obj, dict):
            return {k: self._make_json_serializable(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._make_json_serializable(item) for item in obj]
        elif isinstance(obj, Path):
            return str(obj)
        else:
            return obj
