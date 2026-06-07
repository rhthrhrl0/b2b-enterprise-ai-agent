import pandas as pd
import streamlit as st

from agents.orchestrator import migrate_ticket_to_rag
from services.tickets import get_ticket, list_tickets
from ui_common import init_session_state, render_user_selector

st.set_page_config(page_title="티켓 이력 보관소", layout="wide")
init_session_state()
render_user_selector()

st.title("📚 티켓 이력 보관소")
st.caption(
    "RESOLVED 티켓을 ticket_history_collection으로 이관합니다. "
    "질문 표현이 달라도 검색되도록 질문 중심으로 인덱싱됩니다."
)

tickets = list_tickets(status="RESOLVED")
if not tickets:
    st.info("RESOLVED 티켓이 없습니다.")
    st.stop()

df = pd.DataFrame(tickets)
st.dataframe(
    df[
        [
            "id",
            "title",
            "question",
            "answer",
            "assignee_name",
            "rag_synced",
            "updated_at",
        ]
    ],
    use_container_width=True,
    hide_index=True,
)

options = {
    f"#{t['id']} | {t['title']} {'(RAG 등록됨)' if t['rag_synced'] else ''}": t["id"]
    for t in tickets
}
selected_label = st.selectbox("티켓 선택", list(options.keys()))
selected_id = options[selected_label]
selected_ticket = get_ticket(selected_id)

col1, col2 = st.columns(2)
with col1:
    if st.button("RAG 추가", type="primary", disabled=bool(selected_ticket.get("rag_synced"))):
        try:
            chunk_count = migrate_ticket_to_rag(selected_id)
            st.success(
                f"티켓 #{selected_id}를 {chunk_count}개 청크로 ticket_history_collection에 등록했습니다."
            )
            st.rerun()
        except Exception as exc:
            st.error(str(exc))

with col2:
    if st.button("RAG 재등록 (인덱스 갱신)", disabled=not selected_ticket.get("rag_synced")):
        try:
            chunk_count = migrate_ticket_to_rag(selected_id, force=True)
            st.success(f"티켓 #{selected_id} RAG 인덱스를 {chunk_count}개 청크로 갱신했습니다.")
            st.rerun()
        except Exception as exc:
            st.error(str(exc))
