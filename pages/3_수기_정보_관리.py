import pandas as pd
import streamlit as st

from agents.orchestrator import sync_manual_inputs_to_chroma
from services.manual import (
    create_manual_input,
    delete_manual_input,
    list_manual_inputs,
    update_manual_input,
)
from ui_common import init_session_state, render_user_selector
from vector.chroma_client import get_chroma_client

st.set_page_config(page_title="수기 정보 관리", layout="wide")
init_session_state()
render_user_selector()

st.title("📝 수기 정보 관리")
st.caption("MariaDB `manual_manual_inputs` 편집 후 ChromaDB와 동기화합니다.")

rows = list_manual_inputs()
df = pd.DataFrame(rows) if rows else pd.DataFrame(
    columns=["id", "title", "content", "category", "chroma_doc_id"]
)

edited = st.data_editor(
    df,
    num_rows="dynamic",
    use_container_width=True,
    column_config={
        "id": st.column_config.NumberColumn("ID", disabled=True),
        "chroma_doc_id": st.column_config.TextColumn("Chroma Doc ID", disabled=True),
        "created_at": st.column_config.DatetimeColumn("생성일", disabled=True),
        "updated_at": st.column_config.DatetimeColumn("수정일", disabled=True),
    },
    hide_index=True,
)

col1, col2 = st.columns(2)
with col1:
    if st.button("변경사항 저장"):
        original_ids = {r["id"] for r in rows}
        edited_ids = set()
        try:
            for _, row in edited.iterrows():
                title = str(row.get("title", "")).strip()
                content = str(row.get("content", "")).strip()
                category = str(row.get("category", "general")).strip() or "general"
                if not title or not content:
                    continue

                row_id = row.get("id")
                if pd.isna(row_id):
                    create_manual_input(title, content, category)
                else:
                    row_id = int(row_id)
                    edited_ids.add(row_id)
                    update_manual_input(
                        row_id,
                        title,
                        content,
                        category,
                        row.get("chroma_doc_id") if not pd.isna(row.get("chroma_doc_id")) else None,
                    )

            for removed_id in original_ids - edited_ids:
                deleted = delete_manual_input(removed_id)
                if deleted and deleted.get("chroma_doc_id"):
                    get_chroma_client().delete_manual(deleted["chroma_doc_id"])

            st.success("저장되었습니다.")
            st.rerun()
        except Exception as exc:
            st.error(str(exc))

with col2:
    if st.button("ChromaDB 전체 동기화"):
        with st.spinner("동기화 중..."):
            doc_count, chunk_count = sync_manual_inputs_to_chroma()
        st.success(f"{doc_count}건 문서 → {chunk_count}개 청크로 동기화 완료")
