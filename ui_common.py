"""Streamlit 공통 UI 유틸."""

from __future__ import annotations

import streamlit as st

from config import USE_HYBRID_RETRIEVAL
from services.retrieval import is_hybrid_retrieval_ready
from services.users import get_all_users


def init_session_state() -> None:
    if "current_user_id" not in st.session_state:
        st.session_state.current_user_id = None
    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = []


def render_user_selector() -> None:
    users = get_all_users()
    if not users:
        st.warning("등록된 사용자가 없습니다. DB 시드를 확인하세요.")
        return

    options = {f"{u['name']} ({u['department']})": u["id"] for u in users}
    labels = list(options.keys())
    current_id = st.session_state.get("current_user_id")

    default_index = 0
    if current_id:
        for idx, label in enumerate(labels):
            if options[label] == current_id:
                default_index = idx
                break

    selected = st.sidebar.selectbox("로그인 사용자", labels, index=default_index)
    st.session_state.current_user_id = options[selected]
    st.sidebar.caption(f"User ID: {st.session_state.current_user_id}")

    if USE_HYBRID_RETRIEVAL and not is_hybrid_retrieval_ready():
        st.sidebar.warning(
            "BM25 하이브리드 검색 비활성: `pip install rank-bm25` 실행 후 앱을 재시작하세요."
        )
