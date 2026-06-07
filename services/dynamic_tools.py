import json
from typing import Any

import requests
from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field, create_model

from services.data_services import list_data_services
from services.internal_handlers import call_internal_handler


def _build_args_model(name: str, schema: dict) -> type[BaseModel]:
    properties = schema.get("properties", {})
    required = set(schema.get("required", []))
    fields: dict[str, Any] = {}

    for field_name, field_schema in properties.items():
        field_type = str
        description = field_schema.get("description", "")
        default = ... if field_name in required else None
        fields[field_name] = (field_type, Field(default=default, description=description))

    if not fields:
        fields["placeholder"] = (str, Field(default="", description="no parameters"))

    return create_model(f"{name}_Args", **fields)


def _invoke_service(service: dict, **kwargs: Any) -> str:
    params = {k: v for k, v in kwargs.items() if v not in (None, "") and k != "placeholder"}
    endpoint = service["endpoint_url"]
    method = service.get("http_method", "GET").upper()

    if endpoint.startswith("internal://"):
        result = call_internal_handler(endpoint, params)
        return json.dumps(result, ensure_ascii=False)

    if method == "GET":
        response = requests.get(endpoint, params=params, timeout=15)
    elif method == "POST":
        response = requests.post(endpoint, json=params, timeout=15)
    else:
        response = requests.request(method, endpoint, json=params, timeout=15)

    response.raise_for_status()
    try:
        return json.dumps(response.json(), ensure_ascii=False)
    except ValueError:
        return response.text


def build_dynamic_tools() -> list[StructuredTool]:
    tools: list[StructuredTool] = []
    for service in list_data_services(active_only=True):
        schema = service.get("parameters_schema") or {"type": "object", "properties": {}}
        args_model = _build_args_model(service["name"], schema)

        def _make_func(svc: dict):
            def _run(**kwargs: Any) -> str:
                return _invoke_service(svc, **kwargs)

            return _run

        tool = StructuredTool.from_function(
            func=_make_func(service),
            name=service["name"],
            description=service["description"],
            args_schema=args_model,
        )
        tools.append(tool)
    return tools
