import pandas as pd
import streamlit as st

from services.tickets import list_tickets, transfer_ticket
from services.users import get_agents
from ui_common import init_session_state, render_user_selector

st.set_page_config(page_title="나의 티켓 수신함", layout="wide")
init_session_state()
render_user_selector()

st.title("📥 나의 티켓 수신함")

user_id = st.session_state.get("current_user_id")
if not user_id:
    st.warning("사이드바에서 로그인 사용자를 선택하세요.")
    st.stop()

my_tickets = list_tickets(assignee_id=user_id)
if not my_tickets:
    st.info("할당된 티켓이 없습니다.")
    st.stop()

df = pd.DataFrame(my_tickets)
st.dataframe(
    df[["id", "title", "question", "status", "creator_name", "created_at"]],
    use_container_width=True,
    hide_index=True,
)

agents = get_agents()
agent_options = {f"{a['name']} ({a['department']})": a["id"] for a in agents if a["id"] != user_id}

ticket_options = {f"#{t['id']} | {t['title']}": t["id"] for t in my_tickets if t["status"] != "RESOLVED"}
if ticket_options and agent_options:
    st.subheader("티켓 이관")
    ticket_label = st.selectbox("이관할 티켓", list(ticket_options.keys()))
    agent_label = st.selectbox("새 담당자", list(agent_options.keys()))

    if st.button("이관하기"):
        transfer_ticket(ticket_options[ticket_label], agent_options[agent_label])
        st.success("티켓이 이관되었습니다.")
        st.rerun()
