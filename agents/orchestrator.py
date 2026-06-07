from dataclasses import dataclass, field

from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage

from config import RETRIEVAL_K, TICKET_HISTORY_RELATIVE_SCORE_RATIO
from llm.factory import get_llm
from services.chunking import build_context_from_hits, extract_sources
from services.dynamic_tools import build_dynamic_tools
from services.intent import looks_like_data_query
from services.rag_utils import filter_relevant_hits
from services.tickets import create_ticket, pick_default_assignee
from vector.chroma_client import get_chroma_client

RAG_SYSTEM_PROMPT = """당신은 사내 업무 매뉴얼 전문가입니다.
반드시 제공된 [Context]만을 바탕으로 [Question]에 답하세요.

답변 규칙:
1. [Context]에 명시된 내용만 사용하고, 추측하지 마세요.
2. 관련 내용이 없으면 '매뉴얼에서 확인되지 않습니다'라고만 답하세요.
3. 참고한 문서 제목·페이지·분류가 있으면 함께 언급하세요.
4. 핵심을 먼저 요약하고, 필요 시 세부 조건을 설명하세요."""

TICKET_HISTORY_SYSTEM_PROMPT = """당신은 사내 티켓 처리 이력 전문가입니다.
[Context]는 사용자 질문과 유사한 과거 티켓이 검색·선별된 결과입니다.

답변 규칙:
1. 사용자 질문 표현이 Context의 '질문'과 달라도, 주제·의도가 같으면 Context의 '답변'을 활용하세요.
2. Context에 답변이 있으면 그 내용을 바탕으로 한국어로 간결히 답하세요.
3. 정말 전혀 관련 없을 때만 '이력에서 확인되지 않습니다'라고 답하세요.
4. 과거 답변과 다른 조치를 임의로 제안하지 마세요."""

DATA_SERVICE_SYSTEM_PROMPT = """당신은 사내 HR/조직 데이터 조회 에이전트입니다.
반드시 제공된 tool 중 하나를 호출해 데이터를 조회하세요.

tool 선택 가이드:
- 회사 전체/총/전체 직원 수 → get_total_headcount
- 부서별/팀별 인원 목록, 재직 인원 breakdown → get_all_department_headcount
- 특정 부서/팀 하나의 인원 (예: IT지원팀) → get_department_headcount
- 특정 사람 이름/사번/이메일 조회 → get_employee_info

매뉴얼·절차·정책 질문이면 tool을 호출하지 마세요."""

import logging
logger = logging.getLogger(__name__)


@dataclass
class AgentResponse:
    answer: str
    route: str
    sources: list[str] = field(default_factory=list)
    ticket_id: int | None = None
    context: str = ""


class Orchestrator:
    def __init__(self) -> None:
        self.chroma = get_chroma_client()
        self.llm = get_llm(temperature=0)

    def run(self, question: str, user_id: int | None = None) -> AgentResponse:
        route_order = self._route_order(question)
        force_data_tool = looks_like_data_query(question)
        logger.info("[MJ] run question=%r route_order=%s force_data_tool=%s", question, route_order, force_data_tool)
        for route in route_order:
            if route == "A":
                response = self._try_manual_rag(question)
            elif route == "B":
                response = self._try_data_service(question, force_tool=force_data_tool)
            elif route == "C":
                response = self._try_ticket_history(question)
            else:
                response = None

            if response:
                return response

        return self._create_ticket(question, user_id)

    def _route_order(self, question: str) -> list[str]:
        if looks_like_data_query(question):
            return ["B", "A", "C"]
        return ["A", "B", "C"]

    def _try_manual_rag(self, question: str) -> AgentResponse | None:
        hits = self.chroma.search_manual(question, n_results=RETRIEVAL_K)
        relevant = filter_relevant_hits(hits)
        if not relevant:
            return None

        context = build_context_from_hits(relevant)
        if not context.strip():
            return None

        answer = self._summarize_with_context(question, context, RAG_SYSTEM_PROMPT)
        if self._is_negative_answer(answer):
            return None

        return AgentResponse(
            answer=answer,
            route="A",
            sources=extract_sources(relevant),
            context=context,
        )

    def _try_data_service(self, question: str, *, force_tool: bool = False) -> AgentResponse | None:
        tools = build_dynamic_tools()
        if not tools:
            return None

        bind_kwargs = {"tool_choice": "required"} if force_tool else {}
        llm_with_tools = self.llm.bind_tools(tools, **bind_kwargs)
        messages = [
            SystemMessage(content=DATA_SERVICE_SYSTEM_PROMPT),
            HumanMessage(content=question),
        ]
        ai_msg = llm_with_tools.invoke(messages)
        logger.info("[MJ] tool_calls=%s", ai_msg.tool_calls)
        if not ai_msg.tool_calls:
            return None

        tool_map = {tool.name: tool for tool in tools}
        tool_messages = []
        used_tools: list[str] = []

        for call in ai_msg.tool_calls:
            tool = tool_map.get(call["name"])
            if not tool:
                continue
            result = tool.invoke(call["args"])
            logger.info("[MJ] tool_call=%s result=%r", call, result)
            used_tools.append(call["name"])
            tool_messages.append(
                ToolMessage(content=str(result), tool_call_id=call["id"])
            )

        if not tool_messages:
            return None

        final = self.llm.invoke(
            [
                SystemMessage(
                    content="tool 실행 결과(JSON)만 근거로 한국어로 간결하고 정확히 답하세요."
                ),
                HumanMessage(content=question),
                ai_msg,
                *tool_messages,
            ]
        )
        return AgentResponse(
            answer=str(final.content),
            route="B",
            sources=[f"data_service:{name}" for name in used_tools],
        )

    def _try_ticket_history(self, question: str) -> AgentResponse | None:
        hits = self.chroma.search_ticket_history(question, n_results=RETRIEVAL_K)
        relevant = filter_relevant_hits(
            hits,
            relative_ratio=TICKET_HISTORY_RELATIVE_SCORE_RATIO,
        )
        if not relevant:
            return None

        context = build_context_from_hits(relevant)
        if not context.strip():
            return None

        answer = self._summarize_with_context(question, context, TICKET_HISTORY_SYSTEM_PROMPT)
        if self._is_negative_answer(answer, negative_phrase="이력에서 확인되지 않"):
            return None

        return AgentResponse(
            answer=answer,
            route="C",
            sources=[f"ticket_history:{h['metadata'].get('parent_id', h['id'])}" for h in relevant],
            context=context,
        )

    def _create_ticket(self, question: str, user_id: int | None) -> AgentResponse:
        assignee_id = pick_default_assignee()
        if not assignee_id:
            return AgentResponse(
                answer="담당자를 찾을 수 없어 티켓을 생성하지 못했습니다.",
                route="D",
            )

        title = question.strip()[:80] or "신규 문의"
        ticket_id = create_ticket(title, question, assignee_id, created_by=user_id)
        return AgentResponse(
            answer=(
                f"적절한 자동 답변을 찾지 못해 티켓 #{ticket_id}을(를) 생성했습니다. "
                f"담당자(ID: {assignee_id})에게 배정되었습니다."
            ),
            route="D",
            sources=[f"ticket:{ticket_id}"],
            ticket_id=ticket_id,
        )

    def _summarize_with_context(self, question: str, context: str, system_prompt: str) -> str:
        response = self.llm.invoke(
            [
                SystemMessage(content=system_prompt),
                HumanMessage(content=f"[Context]\n{context}\n\n[Question]\n{question}"),
            ]
        )
        return str(response.content)

    @staticmethod
    def _is_negative_answer(answer: str, negative_phrase: str = "확인되지 않") -> bool:
        lowered = answer.lower()
        return negative_phrase in answer or "알 수 없" in answer or "확인할 수 없" in lowered


def sync_manual_inputs_to_chroma() -> tuple[int, int]:
    from services.manual import list_manual_inputs, set_chroma_doc_id

    chroma = get_chroma_client()
    doc_count = 0
    chunk_count = 0

    for row in list_manual_inputs():
        parent_id = row.get("chroma_doc_id") or f"manual-{row['id']}"
        text = f"제목: {row['title']}\n분류: {row['category']}\n내용: {row['content']}"
        inserted = chroma.upsert_manual_text(
            parent_id,
            text,
            metadata={
                "manual_id": row["id"],
                "title": row["title"],
                "category": row["category"],
                "source": "manual_manual_inputs",
            },
        )
        if not row.get("chroma_doc_id"):
            set_chroma_doc_id(row["id"], parent_id)
        doc_count += 1
        chunk_count += inserted

    return doc_count, chunk_count


def migrate_ticket_to_rag(ticket_id: int, *, force: bool = False) -> int:
    from db.connection import get_connection
    from services.tickets import get_ticket

    ticket = get_ticket(ticket_id)
    if not ticket:
        raise ValueError("티켓을 찾을 수 없습니다.")
    if ticket["status"] != "RESOLVED":
        raise ValueError("RESOLVED 상태의 티켓만 RAG에 추가할 수 있습니다.")
    if not ticket.get("answer"):
        raise ValueError("답변이 없는 티켓은 RAG에 추가할 수 없습니다.")
    if ticket.get("rag_synced") and not force:
        raise ValueError("이미 RAG에 등록된 티켓입니다. 'RAG 재등록' 버튼을 사용하세요.")

    parent_id = f"ticket-{ticket_id}"
    chroma = get_chroma_client()

    if ticket.get("rag_synced") and force:
        return chroma.upsert_ticket_history(
            parent_id,
            ticket["question"],
            ticket["answer"],
            metadata={"ticket_id": ticket_id, "title": ticket["title"]},
        )

    with get_connection() as conn:
        try:
            chunk_count = chroma.upsert_ticket_history(
                parent_id,
                ticket["question"],
                ticket["answer"],
                metadata={"ticket_id": ticket_id, "title": ticket["title"]},
            )
            with conn.cursor() as cursor:
                cursor.execute(
                    "UPDATE tickets SET rag_synced = 1 WHERE id = %s AND rag_synced = 0",
                    (ticket_id,),
                )
                if cursor.rowcount == 0:
                    chroma.delete_ticket_history(parent_id)
                    raise ValueError("티켓 상태 업데이트에 실패했습니다.")
        except Exception:
            chroma.delete_ticket_history(parent_id)
            raise

    return chunk_count
