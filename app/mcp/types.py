"""
MCP Type Definitions
"""

from dataclasses import dataclass, field
from typing import Any, Optional, List, Dict


@dataclass
class TextContent:
    """Text content in a message"""
    type: str = "text"
    text: str = ""


@dataclass
class Tool:
    """MCP Tool definition"""
    name: str
    description: str = ""
    inputSchema: Dict[str, Any] = field(default_factory=dict)

    def __init__(self, name: str, description: str = "", inputSchema: Optional[Dict[str, Any]] = None):
        self.name = name
        self.description = description
        self.inputSchema = inputSchema or {
            "type": "object",
            "properties": {}
        }


@dataclass
class ToolInput:
    """Tool invocation input"""
    name: str
    arguments: Dict[str, Any]


@dataclass
class ToolResult:
    """Tool execution result"""
    content: List[TextContent]
    isError: bool = False


@dataclass
class Message:
    """MCP Message"""
    role: str  # "user" | "assistant"
    content: List[TextContent]


class InitializationOptions:
    """Server initialization options"""
    def __init__(self, **kwargs):
        self.options = kwargs
