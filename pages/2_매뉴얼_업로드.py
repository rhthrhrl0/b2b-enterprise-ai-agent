import streamlit as st

from services.text_parser import load_upload_as_documents
from ui_common import init_session_state, render_user_selector
from vector.chroma_client import get_chroma_client

st.set_page_config(page_title="매뉴얼 업로드", layout="wide")
init_session_state()
render_user_selector()

st.title("📄 매뉴얼 업로드")
st.caption(
    "업로드 파일은 500자 청크 / 150 overlap으로 분할되어 "
    "ChromaDB `manual_collection`에 적재됩니다."
)

uploaded = st.file_uploader("매뉴얼 파일 업로드", type=["txt", "pdf", "docx"])
title = st.text_input("문서 제목", placeholder="예: 보안 정책 매뉴얼")
category = st.text_input("분류", value="general")

if uploaded and st.button("ChromaDB에 적재"):
    try:
        documents = load_upload_as_documents(uploaded.name, uploaded.read())
        doc_title = title or uploaded.name
        parent_id = f"upload-{uploaded.name}"
        chroma = get_chroma_client()
        chunk_count = chroma.upsert_manual_from_documents(
            parent_id,
            documents,
            metadata={"title": doc_title, "category": category, "source": uploaded.name},
        )
        preview = "\n\n".join(doc.page_content[:500] for doc in documents[:2])
        st.success(
            f"'{doc_title}' 문서를 {chunk_count}개 청크로 manual_collection에 적재했습니다."
        )
        st.caption(f"Parent ID: `{parent_id}`")
        st.text_area("추출 텍스트 미리보기", preview, height=200)
    except Exception as exc:
        st.error(str(exc))

st.divider()
st.subheader("적재된 문서 목록")
chroma = get_chroma_client()
parents = chroma.list_parent_documents(chroma.manual)
if parents:
    st.dataframe(parents, use_container_width=True, hide_index=True)
else:
    st.info("적재된 문서가 없습니다.")

st.divider()
st.subheader("문서 삭제 (Parent ID 기준)")
doc_id_to_delete = st.text_input("삭제할 Parent ID", placeholder="upload-보안정책.pdf")
if st.button("문서 및 하위 청크 삭제", type="primary"):
    if doc_id_to_delete:
        get_chroma_client().delete_manual(doc_id_to_delete)
        st.success(f"Parent ID '{doc_id_to_delete}'와 하위 청크를 삭제했습니다.")
        st.rerun()

col1, col2 = st.columns(2)
with col1:
    st.metric("Parent 문서 수", len(parents))
with col2:
    st.metric("총 청크 수", chroma.count_manual_chunks())
