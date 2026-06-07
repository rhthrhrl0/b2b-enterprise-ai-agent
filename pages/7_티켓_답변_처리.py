import streamlit as st

from services.tickets import get_ticket, list_tickets, resolve_ticket
from ui_common import init_session_state, render_user_selector

st.set_page_config(page_title="티켓 답변 처리", layout="wide")
init_session_state()
render_user_selector()

st.title("✅ 티켓 답변 처리")

user_id = st.session_state.get("current_user_id")
open_tickets = list_tickets(assignee_id=user_id) if user_id else list_tickets()
open_tickets = [t for t in open_tickets if t["status"] != "RESOLVED"]

if not open_tickets:
    st.info("처리할 티켓이 없습니다.")
    st.stop()

options = {f"#{t['id']} | {t['title']} [{t['status']}]": t["id"] for t in open_tickets}
selected = st.selectbox("티켓 선택", list(options.keys()))
ticket_id = options[selected]
ticket = get_ticket(ticket_id)

st.subheader("질문")
st.write(ticket["question"])

answer = st.text_area("답변 입력", height=200, placeholder="고객/요청자에게 전달할 답변을 작성하세요.")

if st.button("처리 완료 (RESOLVED)", type="primary"):
    if not answer.strip():
        st.error("답변을 입력하세요.")
    else:
        resolve_ticket(ticket_id, answer.strip())
        st.success(f"티켓 #{ticket_id} 처리가 완료되었습니다.")
        st.rerun()
