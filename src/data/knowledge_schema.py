"""Response schema for knowledge extraction through LM Studio's compatible API."""

_NULLABLE_STRING = {"type": ["string", "null"]}
_ASSIGNMENT = {
    "type": "object",
    "properties": {
        "variable": {"type": "string", "minLength": 1},
        "value": {"type": ["boolean", "number", "string"]},
    },
    "required": ["variable", "value"],
    "additionalProperties": False,
}

KNOWLEDGE_RESPONSE_FORMAT = {
    "type": "json_schema",
    "json_schema": {
        "name": "extracted_knowledge",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "metadata": {
                    "type": "object",
                    "properties": {
                        key: _NULLABLE_STRING
                        for key in ("domain_name", "domain_description", "author", "document_date")
                    },
                    "required": ["domain_name", "domain_description", "author", "document_date"],
                    "additionalProperties": False,
                },
                "variables": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "id": {"type": "string", "pattern": "^[a-z][a-z0-9_]*$"},
                            "name": {"type": "string", "minLength": 1},
                            "type": {"type": "string", "enum": ["boolean", "number", "string"]},
                            "author": _NULLABLE_STRING,
                        },
                        "required": ["id", "name", "type"],
                        "additionalProperties": False,
                    },
                },
                "facts": {
                    "type": "array",
                    "items": {
                        **_ASSIGNMENT,
                        "properties": {
                            **_ASSIGNMENT["properties"],
                            "author": _NULLABLE_STRING,
                            "context_key": _NULLABLE_STRING,
                            "observed_at": _NULLABLE_STRING,
                        },
                    },
                },
                "rules": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "conditions": {
                                "type": "object",
                                "properties": {
                                    "operator": {"type": "string", "enum": ["and", "or"]},
                                    "items": {"type": "array", "items": _ASSIGNMENT, "minItems": 1},
                                },
                                "required": ["operator", "items"],
                                "additionalProperties": False,
                            },
                            "conclusions": {"type": "array", "items": _ASSIGNMENT, "minItems": 1},
                            "quote": {"type": "string", "minLength": 1},
                            "author": _NULLABLE_STRING,
                            "priority": {"type": ["integer", "null"]},
                        },
                        "required": ["conditions", "conclusions", "quote"],
                        "additionalProperties": False,
                    },
                },
                "unprocessed_fragments": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "quote": {"type": "string", "minLength": 1},
                            "reason": {"type": "string", "minLength": 1},
                        },
                        "required": ["quote", "reason"],
                        "additionalProperties": False,
                    },
                },
            },
            "required": ["metadata", "variables", "facts", "rules", "unprocessed_fragments"],
            "additionalProperties": False,
        },
    },
}
