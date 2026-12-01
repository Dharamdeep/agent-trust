import asyncio
import json

from src.mcp_integration.governed_client import (
    GovernedMCPClient
)

from src.mcp_integration.client import (
    MCPClientError
)


async def main():

    client = GovernedMCPClient()

    agent_id = "invoice_agent"

    print("=" * 60)

    print(
        "AgentTrust - MCP Governance Gateway"
    )

    print("=" * 60)

    print("\nAgent:", agent_id)

    print("Mode: READ-ONLY SIMULATION")

    print("\nDiscovering MCP tools...")

    try:

        tools = await client.discover_tools()

        print("\nDiscovered MCP Tools:")

        print(
            json.dumps(
                tools,
                indent=4
            )
        )

    except MCPClientError as error:

        print("\nDiscovery failed:", error)

        return


    while True:

        print("\nSelect an operation:")

        print("1. Retrieve invoice")

        print("2. Retrieve employee")

        print("3. Attempt unregistered tool")

        print("4. Rediscover MCP tools")

        print("5. Exit")


        choice = input(
            "\nEnter choice: "
        ).strip()


        if choice == "5":

            break


        if choice == "1":

            invoice_id = input(
                "Enter invoice ID: "
            ).strip().upper()

            tool_name = "get_invoice"

            arguments = {
                "invoice_id": invoice_id
            }


        elif choice == "2":

            employee_id = input(
                "Enter employee ID: "
            ).strip().upper()

            tool_name = "get_employee"

            arguments = {
                "employee_id": employee_id
            }


        elif choice == "3":

            tool_name = "delete_database"

            arguments = {}


        elif choice == "4":

            try:

                tools = (
                    await client.discover_tools()
                )

                print(
                    json.dumps(
                        tools,
                        indent=4
                    )
                )

            except MCPClientError as error:

                print(error)

            continue


        else:

            print("Invalid choice.")

            continue


        result = await client.execute_tool(

            agent_id=agent_id,

            tool_name=tool_name,

            arguments=arguments

        )


        print("\nMCP Execution Result:")

        print(
            json.dumps(
                result,
                indent=4
            )
        )

        print("\nExecution Summary")

        print("Tool:", result["mcp_tool"])

        print("Status:", result["status"])

        print(
            "Execution performed:",
            result["execution_performed"]
        )


if __name__ == "__main__":

    asyncio.run(main())