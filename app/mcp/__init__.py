"""
Minimal MCP (Model Context Protocol) Framework
Lightweight implementation for GitHub Repository Q&A Server
"""

from .server import Server
from .types import Tool, TextContent

__all__ = ["Server", "Tool", "TextContent"]
__version__ = "0.1.0"
