import json

import pandas as pd
import streamlit as st

from services.data_services import (
    create_data_service,
    delete_data_service,
    list_data_services,
    update_data_service,
)
from ui_common import init_session_state, render_user_selector

st.set_page_config(page_title="데이터 서비스 관리", layout="wide")
init_session_state()
render_user_selector()

st.title("🔌 데이터 서비스 관리")
st.caption("등록된 API 명세는 런타임 LangChain Tool로 바인딩됩니다.")

services = list_data_services()
display_rows = []
for svc in services:
    display_rows.append(
        {
            "id": svc["id"],
            "name": svc["name"],
            "description": svc["description"],
            "endpoint_url": svc["endpoint_url"],
            "http_method": svc["http_method"],
            "parameters_schema": json.dumps(svc["parameters_schema"], ensure_ascii=False),
            "is_active": bool(svc["is_active"]),
        }
    )

df = pd.DataFrame(display_rows) if display_rows else pd.DataFrame(
    columns=[
        "id",
        "name",
        "description",
        "endpoint_url",
        "http_method",
        "parameters_schema",
        "is_active",
    ]
)

edited = st.data_editor(
    df,
    num_rows="dynamic",
    use_container_width=True,
    column_config={
        "id": st.column_config.NumberColumn("ID", disabled=True),
        "http_method": st.column_config.SelectboxColumn(
            "HTTP Method", options=["GET", "POST", "PUT", "DELETE"]
        ),
        "is_active": st.column_config.CheckboxColumn("활성"),
    },
    hide_index=True,
)

if st.button("변경사항 저장"):
    original_ids = {s["id"] for s in services}
    edited_ids = set()
    try:
        for _, row in edited.iterrows():
            name = str(row["name"]).strip()
            description = str(row["description"]).strip()
            endpoint_url = str(row["endpoint_url"]).strip()
            http_method = str(row["http_method"]).strip().upper()
            schema_raw = str(row["parameters_schema"]).strip()
            is_active = bool(row.get("is_active", True))

            if not name or not description or not endpoint_url:
                continue

            parameters_schema = json.loads(schema_raw) if schema_raw else {"type": "object", "properties": {}}
            row_id = row.get("id")

            if pd.isna(row_id):
                create_data_service(
                    name, description, endpoint_url, http_method, parameters_schema, is_active
                )
            else:
                row_id = int(row_id)
                edited_ids.add(row_id)
                update_data_service(
                    row_id,
                    name,
                    description,
                    endpoint_url,
                    http_method,
                    parameters_schema,
                    is_active,
                )

        for removed_id in original_ids - edited_ids:
            delete_data_service(removed_id)

        st.success("저장되었습니다.")
        st.rerun()
    except json.JSONDecodeError:
        st.error("parameters_schema JSON 형식이 올바르지 않습니다.")
    except Exception as exc:
        st.error(str(exc))

st.info(
    "PoC용 internal handler: `internal://employee_lookup`, `internal://department_headcount`"
)
