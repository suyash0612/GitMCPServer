"""
MCP StdIO Server - for command-line interface
"""

import sys
import json
import asyncio
from typing import Any, Callable, Optional
from .core import Server


async def stdio_server(
    server: Server,
    log_to_stderr: bool = False,
    trace: Optional[str] = None
) -> None:
    """
    Run an MCP server over stdio.
    Reads JSON requests from stdin and writes responses to stdout.
    """

    async def handle_request(request_line: str) -> None:
        """Handle a single JSON request"""
        try:
            request = json.loads(request_line)

            # Handle different request types
            if request.get("type") == "initialize":
                response = {
                    "type": "initialize",
                    "status": "success",
                    "serverInfo": {
                        "name": server.name,
                        "version": "0.1.0"
                    },
                    "capabilities": {
                        "tools": [
                            {
                                "name": tool.name,
                                "description": tool.description,
                                "inputSchema": tool.inputSchema
                            }
                            for tool in server.get_tools()
                        ]
                    }
                }
                print(json.dumps(response))
                sys.stdout.flush()

            elif request.get("type") == "tools/call":
                tool_name = request.get("name")
                arguments = request.get("arguments", {})

                success, content = await server.execute_tool(tool_name, arguments)

                response = {
                    "type": "tools/result",
                    "status": "success" if success else "error",
                    "content": [
                        {"type": "text", "text": c.text} if hasattr(c, "text")
                        else {"type": "text", "text": str(c)}
                        for c in content
                    ],
                    "isError": not success
                }
                print(json.dumps(response))
                sys.stdout.flush()

            elif request.get("type") == "ping":
                response = {"type": "pong"}
                print(json.dumps(response))
                sys.stdout.flush()

            else:
                response = {
                    "type": "error",
                    "error": f"Unknown request type: {request.get('type')}"
                }
                print(json.dumps(response), file=sys.stderr)
                sys.stderr.flush()

        except json.JSONDecodeError as e:
            response = {"type": "error", "error": f"Invalid JSON: {str(e)}"}
            print(json.dumps(response), file=sys.stderr)
            sys.stderr.flush()
        except Exception as e:
            response = {"type": "error", "error": str(e)}
            print(json.dumps(response), file=sys.stderr)
            sys.stderr.flush()

    # Main event loop - read from stdin
    loop = asyncio.get_event_loop()
    stdin = sys.stdin

    try:
        while True:
            # Read line from stdin
            line = await loop.run_in_executor(None, stdin.readline)

            if not line:
                # EOF reached
                break

            line = line.strip()
            if line:
                await handle_request(line)

    except KeyboardInterrupt:
        pass
    except Exception as e:
        print(json.dumps({"type": "error", "error": str(e)}), file=sys.stderr)
        sys.stderr.flush()


def run_stdio_server(server: Server, **kwargs) -> None:
    """
    Convenience function to run stdio server
    """
    try:
        asyncio.run(stdio_server(server, **kwargs))
    except KeyboardInterrupt:
        sys.exit(0)
