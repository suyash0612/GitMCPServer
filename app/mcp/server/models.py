"""
MCP Server Models and Request/Response structures
"""

from dataclasses import dataclass
from typing import Any, Optional, Dict, List


@dataclass
class InitializationOptions:
    """Server initialization options"""
    name: Optional[str] = None
    version: Optional[str] = None

    def __init__(self, **kwargs):
        self.options = kwargs
        for key, value in kwargs.items():
            setattr(self, key, value)


@dataclass
class ServerCapabilities:
    """Server capabilities"""
    tools: Dict[str, Any] = None

    def __init__(self):
        self.tools = {}


@dataclass
class RequestMessage:
    """Incoming request message"""
    type: str
    tool: Optional[str] = None
    arguments: Optional[Dict[str, Any]] = None


@dataclass
class ResponseMessage:
    """Outgoing response message"""
    type: str
    status: str
    content: List[Any]
    isError: bool = False
