import logging_setup

logging_setup.setup_logging()

import streamlit as st

from ui_common import init_session_state, render_user_selector

st.set_page_config(
    page_title="B2B Enterprise AI Agent",
    page_icon="🤖",
    layout="wide",
)

init_session_state()
render_user_selector()

st.title("B2B Enterprise AI Agent & Ticket System")
st.markdown(
    """
    사내 매뉴얼 RAG, 데이터 서비스 Function Calling, 티켓 이력 RAG, 티켓 라우팅이
    통합된 업무 지원 PoC입니다.

    **좌측 사이드바**에서 화면을 선택하고, 상단에서 로그인 사용자를 지정하세요.
    """
)

col1, col2 = st.columns(2)
with col1:
    st.subheader("AI 라우팅 순서")
    st.markdown(
        """
        - **데이터 조회 질문**: B → A → C → D
        - **그 외 질문**: A → B → C → D
        - **RAG 청킹**: 500자 / overlap 150, BM25+벡터 하이브리드 검색
        """
    )
with col2:
    st.subheader("스토리지 분리")
    st.markdown(
        """
        - **MariaDB**: users, manual_manual_inputs, data_services, tickets
        - **ChromaDB**: manual_collection, ticket_history_collection
        """
    )

if st.button("수기 가이드 ChromaDB 동기화"):
    from agents.orchestrator import sync_manual_inputs_to_chroma

    with st.spinner("동기화 중..."):
        doc_count, chunk_count = sync_manual_inputs_to_chroma()
    st.success(
        f"{doc_count}건의 수기 가이드를 {chunk_count}개 청크로 manual_collection에 동기화했습니다."
    )
