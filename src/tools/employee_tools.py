from copy import deepcopy


EMPLOYEES = {

    "EMP-101": {
        "employee_id": "EMP-101",
        "name": "Alex Morgan",
        "department": "Finance",
        "designation": "Finance Manager",
        "status": "ACTIVE"
    },

    "EMP-102": {
        "employee_id": "EMP-102",
        "name": "Taylor James",
        "department": "Engineering",
        "designation": "Software Architect",
        "status": "ACTIVE"
    }

}


def read_employee(employee_id):

    if employee_id not in EMPLOYEES:

        raise LookupError(
            f"Employee not found: {employee_id}"
        )

    return {

        "source": "Simulated HR System",

        "simulated": True,

        "employee": deepcopy(
            EMPLOYEES[employee_id]
        )

    }