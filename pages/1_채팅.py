import logging_setup

logging_setup.setup_logging()

import streamlit as st

from agents.orchestrator import Orchestrator
from ui_common import init_session_state, render_user_selector

st.set_page_config(page_title="채팅", layout="wide")
init_session_state()
render_user_selector()

st.title("💬 AI 업무 지원 채팅")
st.caption("데이터 조회 질문은 B 우선, 그 외는 A → B → C → D 순서로 라우팅됩니다.")

if "chat_messages" not in st.session_state:
    st.session_state.chat_messages = []

for msg in st.session_state.chat_messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("route"):
            st.caption(f"분류: {msg['route']}")
        if msg.get("sources"):
            st.info("출처: " + ", ".join(msg["sources"]))
        if msg.get("context"):
            with st.expander("AI가 참고한 원문"):
                st.text(msg["context"])

prompt = st.chat_input("업무 질문을 입력하세요")
if prompt:
    st.session_state.chat_messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("분석 중..."):
            try:
                orchestrator = Orchestrator()
                result = orchestrator.run(prompt, user_id=st.session_state.current_user_id)
                st.markdown(result.answer)
                st.caption(f"분류: {result.route}")
                if result.sources:
                    st.info("출처: " + ", ".join(result.sources))
                if result.ticket_id:
                    st.warning(f"생성된 티켓 ID: #{result.ticket_id}")
                if result.context:
                    with st.expander("AI가 참고한 원문"):
                        st.text(result.context)

                st.session_state.chat_messages.append(
                    {
                        "role": "assistant",
                        "content": result.answer,
                        "route": result.route,
                        "sources": result.sources,
                        "context": result.context,
                    }
                )
            except Exception as exc:
                st.error(f"오류가 발생했습니다: {exc}")

if st.button("대화 초기화"):
    st.session_state.chat_messages = []
    st.rerun()
