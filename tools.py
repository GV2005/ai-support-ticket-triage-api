import json
POLICIES = {
    "duplicate_payment": (
        "Duplicate payments must be reviewed by billing support. "
        "Refund eligibility must be verified before approval."
    ),
    "account_access": (
        "Account access issues must be verified by account support."
    ),
    "technical_issue": (
        "Technical issues must be investigated by technical support."
    )
}

ALLOWED_TEAMS=[
    "technical_support",
    "general_support",
    "billing_support",
    "account_support"
]



def get_policy_detail(issue_type:str):
    return POLICIES.get(issue_type,"No sutiable policies found")

def assign_ticket_team(team):
    if team not in ALLOWED_TEAMS:
        return {"success":False,
                "message":"unable to find proper team"}
    return {"success":True,
            "assigned_team":team}



TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "get_policy_detail",
            "description": "Retrieve the approved company policy for a given ticket issue type.",
            "parameters": {
                "type": "object",
                "properties": {
                    "issue_type": {
                        "type": "string",
                        "description": "The type of issue, such as duplicate_payment, account_access or technical_issue."
                    }
                },
                "required": ["issue_type"],
                "additionalProperties": False
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "assign_ticket_team",
            "description": "Assign a ticket to an approved support team.",
            "parameters": {
                "type": "object",
                "properties": {
                    "team": {
                        "type": "string",
                        "enum": [
                            "technical_support",
                            "general_support",
                            "billing_support",
                            "account_support"
                        ],
                        "description": "The support team that should receive the ticket."
                    }
                },
                "required": ["team"],
                "additionalProperties": False
            }
        }
    }
]


TOOL_FUNCTIONS = {
    "get_policy_detail": get_policy_detail,
    "assign_ticket_team": assign_ticket_team
}


def execute_tool(tool_call):

    function_name = tool_call.function.name

    raw_arguments = tool_call.function.arguments

    # 1. Check whether the requested function is approved
    if function_name not in TOOL_FUNCTIONS:
        return {"error": "Unauthorized tool"}

    # 2. Parse JSON arguments
    try:
        arguments = json.loads(raw_arguments)
    except json.JSONDecodeError:
        return {"error": "Invalid JSON arguments"}

    # 3. Validate argument structure
    if not isinstance(arguments, dict):
        return {"error": "Arguments must be a JSON object"}

    expected_arguments = {
        "get_policy_detail": {"issue_type"},
        "assign_ticket_team": {"team"}
    }

    if set(arguments.keys()) != expected_arguments[function_name]:
        return {"error": "Invalid arguments"}

    if not all(isinstance(v, str) for v in arguments.values()):
        return {"error": "Arguments must contain strings"}

    # 4. Execute the approved Python function
    function = TOOL_FUNCTIONS[function_name]

    return function(**arguments)
