import time

from src.llm.tool_calling_schemas import (
    ToolCall
)

from src.runtime.governance_interceptor import (
    GovernanceInterceptor
)

from src.runtime.execution_schemas import (
    ToolExecutionResult,
    ExecutionBatchResult
)

from src.tools.execution_registry import (
    get_tool_handler
)


class ExecutionEngine:

    def __init__(self):

        self._interceptor = GovernanceInterceptor()


    def execute_tool_call(
        self,
        agent_id,
        tool_call: ToolCall
    ):

        batch = self.execute_tool_calls(
            agent_id,
            [tool_call]
        )

        return batch.results[0]


    def execute_tool_calls(
        self,
        agent_id,
        tool_calls: list[ToolCall]
    ):

        # Governance is evaluated internally.
        # Never accept an external authorization
        # result as proof of permission.

        governance_batch = (
            self._interceptor.evaluate_tool_calls(
                agent_id=agent_id,
                tool_calls=tool_calls
            )
        )

        # No tools are executed until governance
        # evaluation of the entire batch returns.

        results = []

        for governed_call in governance_batch.tool_calls:

            execution_result = (
                self._execute_governed_call(
                    governed_call
                )
            )

            results.append(execution_result)

        return ExecutionBatchResult(

            agent_id=agent_id,

            results=results,

            total_calls=len(results),

            executed_calls=sum(
                result.status == "EXECUTED"
                for result in results
            ),

            blocked_calls=sum(
                result.status == "BLOCKED"
                for result in results
            ),

            pending_approval_calls=sum(
                result.status == "PENDING_APPROVAL"
                for result in results
            ),

            failed_calls=sum(
                result.status == "FAILED"
                for result in results
            )

        )


    def _execute_governed_call(
        self,
        governed_call
    ):

        common_fields = {

            "agent_id": governed_call.agent_id,

            "tool_name": governed_call.tool_name,

            "arguments": governed_call.arguments,

            "governance_decision": (
                governed_call.decision
            ),

            "audit_id": governed_call.audit_id,

            "approval_id": governed_call.approval_id

        }

        # Denied tools must never execute.

        if governed_call.decision == "DENY":

            return ToolExecutionResult(

                **common_fields,

                status="BLOCKED",

                execution_performed=False,

                error=governed_call.reason

            )

        # Approval requests must remain pending.

        if governed_call.decision == (
            "APPROVAL_REQUIRED"
        ):

            return ToolExecutionResult(

                **common_fields,

                status="PENDING_APPROVAL",

                execution_performed=False

            )

        # Additional fail-closed consistency check.

        if (
            governed_call.decision != "ALLOW"
            or not governed_call.execution_permitted
        ):

            return ToolExecutionResult(

                **common_fields,

                status="BLOCKED",

                execution_performed=False,

                error="Execution authorization failed"

            )

        # Resolve and execute the registered tool.

        start_time = time.perf_counter()

        execution_started = False

        try:

            handler = get_tool_handler(
                governed_call.tool_name
            )

            execution_started = True

            output = handler(
                **governed_call.arguments
            )

            if not isinstance(output, dict):

                raise TypeError(
                    "Invalid tool output"
                )

            return ToolExecutionResult(

                **common_fields,

                status="EXECUTED",

                execution_performed=True,

                output=output,

                execution_time_seconds=round(
                    time.perf_counter() - start_time,
                    4
                )

            )

        except Exception:

            # Do not expose internal exceptions
            # or sensitive implementation details.

            return ToolExecutionResult(

                **common_fields,

                status="FAILED",

                execution_performed=execution_started,

                error="Simulated tool execution failed",

                execution_time_seconds=round(
                    time.perf_counter() - start_time,
                    4
                )

            )