from functools import lru_cache

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.embeddings import Embeddings

from config import (
    LLM_PROVIDER,
    OLLAMA_BASE_URL,
    OLLAMA_EMBED_MODEL,
    OLLAMA_MODEL,
    OPENAI_API_KEY,
    OPENAI_MODEL,
)


def get_llm(*, streaming: bool = False, temperature: float = 0.2) -> BaseChatModel:
    if LLM_PROVIDER == "ollama":
        from langchain_community.chat_models import ChatOllama

        return ChatOllama(
            base_url=OLLAMA_BASE_URL,
            model=OLLAMA_MODEL,
            temperature=temperature,
        )

    from langchain_openai import ChatOpenAI

    return ChatOpenAI(
        model=OPENAI_MODEL,
        api_key=OPENAI_API_KEY,
        temperature=temperature,
        streaming=streaming,
    )


@lru_cache(maxsize=1)
def get_embeddings() -> Embeddings:
    if LLM_PROVIDER == "ollama":
        from langchain_community.embeddings import OllamaEmbeddings

        return OllamaEmbeddings(
            base_url=OLLAMA_BASE_URL,
            model=OLLAMA_EMBED_MODEL,
        )

    from langchain_openai import OpenAIEmbeddings

    return OpenAIEmbeddings(api_key=OPENAI_API_KEY)
