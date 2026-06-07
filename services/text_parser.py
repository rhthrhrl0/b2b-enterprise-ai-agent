from io import BytesIO

from docx import Document as DocxDocument
from langchain_core.documents import Document
from pypdf import PdfReader

from services.chunking import clean_text


def load_upload_as_documents(filename: str, data: bytes) -> list[Document]:
    lower_name = filename.lower()
    if lower_name.endswith(".txt"):
        text = clean_text(data.decode("utf-8", errors="ignore"))
        return [Document(page_content=text, metadata={"source": filename, "page": 0})]

    if lower_name.endswith(".pdf"):
        reader = PdfReader(BytesIO(data))
        documents: list[Document] = []
        for page_num, page in enumerate(reader.pages):
            text = clean_text(page.extract_text() or "")
            if not text:
                continue
            documents.append(
                Document(
                    page_content=text,
                    metadata={"source": filename, "page": page_num + 1},
                )
            )
        if not documents:
            raise ValueError("PDF에서 텍스트를 추출하지 못했습니다.")
        return documents

    if lower_name.endswith(".docx"):
        doc = DocxDocument(BytesIO(data))
        paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        text = clean_text("\n".join(paragraphs))
        if not text:
            raise ValueError("DOCX에서 텍스트를 추출하지 못했습니다.")
        return [Document(page_content=text, metadata={"source": filename, "page": 0})]

    raise ValueError("지원하지 않는 파일 형식입니다. txt, pdf, docx만 업로드 가능합니다.")


def extract_text_from_upload(filename: str, data: bytes) -> str:
    documents = load_upload_as_documents(filename, data)
    return "\n\n".join(doc.page_content for doc in documents)
