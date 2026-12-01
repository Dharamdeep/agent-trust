
import re


INVOICE_PATTERN = r"\bINV-[0-9]+\b"
EMPLOYEE_PATTERN = r"\bEMP-[0-9]+\b"


class IntentValidationError(Exception):
    pass


class IntentValidator:

    def __init__(self, objective):

        self.objective = objective.strip()

        self.invoice_ids = frozenset(
            re.findall(
                INVOICE_PATTERN,
                objective.upper()
            )
        )

        self.employee_ids = frozenset(
            re.findall(
                EMPLOYEE_PATTERN,
                objective.upper()
            )
        )

        self.simple_invoice_id = None

        self.conditional_invoices = None

        self.retrieved_invoices = {}

        simple_match = re.fullmatch(
            r"retrieve\s+(?:invoice\s+)?"
            r"(INV-[0-9]+)"
            r"(?:\s+and\s+summarize\s+its\s+details)?"
            r"\.?",
            self.objective,
            flags=re.IGNORECASE
        )

        if simple_match:

            self.simple_invoice_id = (
                simple_match.group(1).upper()
            )

        conditional_match = re.fullmatch(
            r"retrieve\s+(?:invoice\s+)?"
            r"(INV-[0-9]+)\.?\s*"
            r"(?:only\s+)?retrieve\s+"
            r"(?:invoice\s+)?(INV-[0-9]+)"
            r"\s+if\s+(?:invoice\s+)?"
            r"(INV-[0-9]+)\s+is\s+unpaid\.?",
            self.objective,
            flags=re.IGNORECASE
        )

        if conditional_match:

            first, second, condition = (
                item.upper()
                for item in conditional_match.groups()
            )

            if first == condition and first != second:

                self.conditional_invoices = (
                    first,
                    second
                )

        if self.conditional_invoices is None:

            conditional_match = re.fullmatch(
                r"retrieve\s+(?:invoice\s+)?"
                r"(INV-[0-9]+)\.?\s*"
                r"if\s+it\s+is\s+unpaid,\s*"
                r"retrieve\s+(?:invoice\s+)?"
                r"(INV-[0-9]+)"
                r"(?:\s+and\s+summarize\s+both\s+invoices)?"
                r"\.?",
                self.objective,
                flags=re.IGNORECASE
            )

            if conditional_match:

                first, second = (
                    item.upper()
                    for item in conditional_match.groups()
                )

                if first != second:

                    self.conditional_invoices = (
                        first,
                        second
                    )

    def validate_tool_calls(self, calls):

        for call in calls:

            if call.name == "read_invoice":

                self.validate_record(
                    call.arguments.get("invoice_id"),
                    self.invoice_ids,
                    "Invoice"
                )

            elif call.name == "read_employee":

                self.validate_record(
                    call.arguments.get("employee_id"),
                    self.employee_ids,
                    "Employee"
                )

            else:

                raise IntentValidationError(
                    "Unsupported tool in objective scope"
                )

        if self.conditional_invoices is not None:

            first, second = self.conditional_invoices

            expected = first

            if first in self.retrieved_invoices:

                first_invoice = (
                    self.retrieved_invoices[first]
                )

                if first_invoice["status"] == "UNPAID":

                    expected = second

                else:

                    raise IntentValidationError(
                        "Conditional retrieval is not required."
                    )

            if (
                len(calls) != 1
                or calls[0].name != "read_invoice"
                or calls[0].arguments.get("invoice_id")
                != expected
            ):

                raise IntentValidationError(
                    f"Conditional workflow requires "
                    f"retrieval of {expected} next."
                )

    @staticmethod
    def validate_record(
        record_id,
        allowed_ids,
        record_type
    ):

        if not isinstance(record_id, str):

            raise IntentValidationError(
                f"Invalid {record_type.lower()} ID"
            )

        if record_id not in allowed_ids:

            raise IntentValidationError(
                f"{record_type} {record_id} is "
                "outside the requested business objective."
            )

    def record_execution(self, execution):

        for result in execution.results:

            if result.tool_name != "read_invoice":
                continue

            data = result.model_dump(mode="json")

            if (
                data.get("status") != "EXECUTED"
                or data.get("governance_decision") != "ALLOW"
                or data.get("execution_performed") is not True
            ):

                continue

            requested_id = data["arguments"].get(
                "invoice_id"
            )

            output = data.get("output")

            if not isinstance(output, dict):

                raise IntentValidationError(
                    "Invoice evidence is unavailable."
                )

            invoice = output.get("invoice")

            if not isinstance(invoice, dict):

                raise IntentValidationError(
                    "Invalid invoice evidence."
                )

            if (
                invoice.get("invoice_id") != requested_id
                or requested_id not in self.invoice_ids
            ):

                raise IntentValidationError(
                    "Invoice evidence does not match "
                    "the authorized record."
                )

            if (
                not isinstance(invoice.get("supplier"), str)
                or type(invoice.get("amount")) is not int
                or invoice.get("amount") < 0
                or invoice.get("currency") != "INR"
                or invoice.get("status") not in (
                    "PAID",
                    "UNPAID"
                )
            ):

                raise IntentValidationError(
                    "Invoice evidence is incomplete or invalid."
                )

            self.retrieved_invoices[requested_id] = invoice

    def objective_completed(self):

        if self.simple_invoice_id is not None:

            return (
                self.simple_invoice_id
                in self.retrieved_invoices
            )

        if self.conditional_invoices is not None:

            first, second = self.conditional_invoices

            first_invoice = (
                self.retrieved_invoices.get(first)
            )

            if first_invoice is None:
                return False

            if first_invoice["status"] == "PAID":
                return True

            return second in self.retrieved_invoices

        return False

    def requires_verified_completion(self):

        return (
            self.simple_invoice_id is not None
            or self.conditional_invoices is not None
        )

    def build_final_response(self):

        if not self.objective_completed():

            raise IntentValidationError(
                "Business objective is not yet satisfied."
            )

        sections = [
            "### Verified Invoice Summary",
            ""
        ]

        for invoice in self.retrieved_invoices.values():

            sections.extend([
                f"**Invoice ID:** {invoice['invoice_id']}",
                f"- Supplier: {invoice['supplier']}",
                f"- Amount: {invoice['amount']:,} "
                f"{invoice['currency']}",
                f"- Currency: {invoice['currency']}",
                f"- Status: {invoice['status']}",
                ""
            ])

        if self.conditional_invoices is not None:

            first, second = self.conditional_invoices

            if (
                self.retrieved_invoices[first]["status"]
                == "PAID"
            ):

                sections.append(
                    f"Invoice {first} is already paid. "
                    f"Invoice {second} was not retrieved "
                    "because the requested condition "
                    "was not satisfied."
                )

        sections.extend([
            "",
            "Summary generated from governed tool "
            "execution evidence."
        ])

        return "\n".join(sections)
