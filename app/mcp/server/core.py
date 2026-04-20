"""
Core MCP Server implementation
"""

import sys
import json
import asyncio
from typing import Callable, Dict, Any, Optional, List
from functools import wraps
from ..types import Tool, TextContent, InitializationOptions


class Server:
    """MCP Server - Handles tool registration and execution"""

    def __init__(self, name: str):
        self.name = name
        self.tools: Dict[str, tuple[Tool, Callable]] = {}
        self.handlers: Dict[str, Callable] = {}
        self._list_tools_handler: Optional[Callable] = None
        self._call_tool_handler: Optional[Callable] = None

    def tool(self, **kwargs) -> Callable:
        """Decorator to register a tool"""
        def decorator(func: Callable) -> Callable:
            tool_name = kwargs.get("name", func.__name__)
            description = kwargs.get("description", func.__doc__ or "")
            input_schema = kwargs.get("inputSchema", {
                "type": "object",
                "properties": {}
            })

            tool = Tool(
                name=tool_name,
                description=description,
                inputSchema=input_schema
            )

            self.tools[tool_name] = (tool, func)
            return func

        return decorator

    def list_tools(self, **kwargs) -> Callable:
        """Decorator for listing available tools"""
        def decorator(func: Callable) -> Callable:
            self._list_tools_handler = func
            return func
        return decorator

    def call_tool(self, **kwargs) -> Callable:
        """Decorator for handling tool calls"""
        def decorator(func: Callable) -> Callable:
            self._call_tool_handler = func
            return func
        return decorator

    def get_tools(self) -> List[Tool]:
        """Get all registered tools"""
        if self._list_tools_handler:
            # Call the list_tools handler if it exists
            import asyncio
            try:
                tools = asyncio.run(self._list_tools_handler())
                return tools
            except:
                pass
        return [tool for tool, _ in self.tools.values()]

    async def execute_tool(self, tool_name: str, arguments: Dict[str, Any]) -> tuple[bool, List[TextContent]]:
        """Execute a registered tool"""
        if tool_name not in self.tools:
            return False, [TextContent(text=f"Tool '{tool_name}' not found")]

        _, tool_func = self.tools[tool_name]

        try:
            # Call the tool function with arguments
            result = tool_func(**arguments)

            # Handle async functions
            if asyncio.iscoroutine(result):
                result = await result

            # Format result as TextContent
            if isinstance(result, str):
                return True, [TextContent(text=result)]
            elif isinstance(result, dict):
                return True, [TextContent(text=json.dumps(result, indent=2))]
            elif isinstance(result, list):
                return True, [TextContent(text=json.dumps(result, indent=2))]
            else:
                return True, [TextContent(text=str(result))]

        except Exception as e:
            error_msg = f"Error executing tool '{tool_name}': {str(e)}"
            return False, [TextContent(text=error_msg)]

    def run(self) -> None:
        """Run the server (main event loop)"""
        # For stdio server, just start listening
        # This is a placeholder for the main server loop
        pass
