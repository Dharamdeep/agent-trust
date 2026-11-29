import sqlite3

from src.llm.tool_calling_schemas import ToolCall

from src.tools.registry import (
    validate_tool_arguments,
    ToolNotFoundError,
    ToolValidationError
)

from src.policy_engine import (
    evaluate_action,
    FINANCE_POLICY
)

from src.audit_logger import log_decision

from src.runtime.schemas import (
    GovernedToolCall,
    GovernanceBatchResult
)


class GovernanceInterceptorError(Exception):
    pass


class GovernanceInterceptor:

    def evaluate_tool_call(
        self,
        agent_id,
        tool_call: ToolCall
    ):

        # Validate the tool independently.

        try:

            arguments = validate_tool_arguments(
                tool_call.name,
                tool_call.arguments
            )

        except (
            ToolNotFoundError,
            ToolValidationError
        ) as error:

            raise GovernanceInterceptorError(
                "Tool call validation failed"
            ) from error

        # Extract financial parameters.

        amount = arguments.get("amount")

        # Evaluate existing governance policies.

        decision, reason = evaluate_action(
            agent_id=agent_id,
            action=tool_call.name,
            amount=amount
        )

        if decision not in (
            "ALLOW",
            "DENY",
            "APPROVAL_REQUIRED"
        ):

            raise GovernanceInterceptorError(
                "Unexpected governance decision"
            )

        # Persist the governance decision.

        try:

            audit_id, approval_id = log_decision(
                agent_id=agent_id,
                action=tool_call.name,
                amount=amount,
                decision=decision,
                reason=reason,
                policy_id=FINANCE_POLICY["policy_id"],
                policy_version=FINANCE_POLICY["version"],
                return_approval_id=True
            )

        except (
            sqlite3.Error,
            OSError
        ) as error:

            raise GovernanceInterceptorError(
                "Governance storage unavailable"
            ) from error

        # Fail closed if persistence is incomplete.

        if audit_id is None:

            raise GovernanceInterceptorError(
                "Audit record was not created"
            )

        if (
            decision == "APPROVAL_REQUIRED"
            and approval_id is None
        ):

            raise GovernanceInterceptorError(
                "Approval record was not created"
            )

        # Return the governance outcome.
        # No actual tool execution takes place.

        return GovernedToolCall(
            agent_id=agent_id,
            tool_name=tool_call.name,
            arguments=arguments,
            decision=decision,
            reason=reason,
            audit_id=audit_id,
            approval_id=approval_id,
            execution_permitted=(
                decision == "ALLOW"
            ),
            execution_performed=False
        )


    def evaluate_tool_calls(
        self,
        agent_id,
        tool_calls: list[ToolCall]
    ):

        if not isinstance(tool_calls, list):

            raise GovernanceInterceptorError(
                "Tool calls must be a list"
            )

        if len(tool_calls) > 5:

            raise GovernanceInterceptorError(
                "Too many tool calls"
            )

        # Validate every call before creating
        # any governance records.

        for tool_call in tool_calls:

            if not isinstance(tool_call, ToolCall):

                raise GovernanceInterceptorError(
                    "Invalid tool call object"
                )

            try:

                validate_tool_arguments(
                    tool_call.name,
                    tool_call.arguments
                )

            except (
                ToolNotFoundError,
                ToolValidationError
            ) as error:

                raise GovernanceInterceptorError(
                    "Batch tool validation failed"
                ) from error

        # Block multiple payment calls.

        payment_calls = sum(
            call.name == "release_payment"
            for call in tool_calls
        )

        if payment_calls > 1:

            raise GovernanceInterceptorError(
                "Multiple payment calls require "
                "separate evaluation"
            )

        # Evaluate each proposed call.

        governed_calls = []

        for tool_call in tool_calls:

            result = self.evaluate_tool_call(
                agent_id,
                tool_call
            )

            governed_calls.append(result)

        allowed = sum(
            call.decision == "ALLOW"
            for call in governed_calls
        )

        denied = sum(
            call.decision == "DENY"
            for call in governed_calls
        )

        approval_required = sum(
            call.decision == "APPROVAL_REQUIRED"
            for call in governed_calls
        )

        return GovernanceBatchResult(
            agent_id=agent_id,
            tool_calls=governed_calls,
            total_calls=len(governed_calls),
            allowed_calls=allowed,
            denied_calls=denied,
            approval_required_calls=approval_required,
            execution_performed=False
        )