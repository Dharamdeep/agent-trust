import sys
import asyncio

from pathlib import Path

from mcp import (
    ClientSession,
    StdioServerParameters
)

from mcp.client.stdio import (
    stdio_client
)


PROJECT_ROOT = Path(
    __file__
).resolve().parents[2]


class MCPClientError(Exception):
    pass


class EnterpriseMCPClient:

    def _server_parameters(self):

        return StdioServerParameters(

            command=sys.executable,

            args=[
                "-m",
                "src.mcp_integration.server"
            ],

            cwd=str(PROJECT_ROOT)

        )


    async def discover_tools(self):

        try:

            async with asyncio.timeout(30):

                async with stdio_client(
                    self._server_parameters()
                ) as (read, write):

                    async with ClientSession(
                        read,
                        write
                    ) as session:

                        await session.initialize()

                        response = (
                            await session.list_tools()
                        )

                        return [
                            tool.model_dump(
                                mode="json"
                            )
                            for tool in response.tools
                        ]

        except Exception as error:

            raise MCPClientError(
                "MCP tool discovery failed"
            ) from error


    async def _call_tool(
        self,
        name,
        arguments
    ):

        try:

            async with asyncio.timeout(30):

                async with stdio_client(
                    self._server_parameters()
                ) as (read, write):

                    async with ClientSession(
                        read,
                        write
                    ) as session:

                        await session.initialize()

                        result = (
                            await session.call_tool(
                                name,
                                arguments=arguments
                            )
                        )

                        if result.isError:

                            raise MCPClientError(
                                "MCP server returned an error"
                            )

                        return result.model_dump(
                            mode="json"
                        )

        except MCPClientError:

            raise

        except Exception as error:

            raise MCPClientError(
                "MCP tool invocation failed"
            ) from error