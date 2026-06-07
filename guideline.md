# 프로젝트 가이드라인: B2B Enterprise AI Agent & Ticket System (Streamlit PoC)

## 1. 프로젝트 개요
본 프로젝트는 사내 문서 및 티켓 이력(ChromaDB Vector RAG), 업무 시스템 연동(Function Calling), 그리고 미해결 질문을 담당자에게 라우팅하는 티켓 시스템(MariaDB)이 통합된 B2B 업무 지원 AI 솔루션의 PoC(개념 검증)입니다. Python 3.10+ 및 Streamlit을 사용하여 단일 언어 풀스택으로 구현합니다.

## 2. 데이터베이스 및 스토리지 아키텍처 (엄격한 이원화)
프로젝트의 데이터 저장소는 역할에 따라 다음과 같이 엄격히 분리하여 운영합니다. RDBMS에 벡터를 저장하는 형태의 우회 구현은 절대 금지합니다.

- **RDBMS (MariaDB):** 구조화된 비즈니스 데이터 및 메타데이터 관리
  - 관리 대상: 임직원 정보(`users`), 수기 가이드(`manual_manual_inputs`), 데이터 서비스 등록 정보(`data_services`), 티켓 데이터(`tickets`).
- **Vector DB (ChromaDB):** 비정형 텍스트 임베딩 및 시맨틱 검색 관리
  - 파이썬 `chromadb` 로컬 인스턴스를 활용하며, 상호 독립된 두 개의 컬렉션(Collection)을 운용합니다.
    1. `manual_collection`: 회사 정형 매뉴얼 문서 및 수기 가이드 텍스트 적재 (분류 A 검색용)
    2. `ticket_history_collection`: 처리 완료된 티켓 중 지식베이스로 이관된 QA 데이터 적재 (분류 C 검색용)

## 3. 핵심 워크플로우 (AI 라우팅 루프 - 4단계 분류)
사용자가 질문을 입력하면 AI 오케스트레이터(LangChain/LangGraph)가 아래 우선순위에 따라 의도(Intent)를 분류하고 컨텍스트를 탐색합니다.

- **분류 A (회사 매뉴얼 RAG):** ChromaDB의 `manual_collection`에서 시맨틱 검색을 수행 후 답변을 생성합니다.
- **분류 B (데이터 조회 서비스):** MariaDB의 `data_services` 테이블 규격을 읽어 LLM의 가용 Tool로 바인딩합니다. 질문에서 필요한 파라미터를 동적 추출하여 API를 호출(Function Calling)한 뒤 결과를 요약하여 답변합니다.
- **분류 C (티켓 처리 이력 RAG):** ChromaDB의 `ticket_history_collection`에서 과거 담당자가 답변을 완료하여 지식베이스로 이관한 '질문-답변 쌍' 기록이 있는지 검색하여 선례 답변을 제공합니다.
- **분류 D (최종 미처리 / 티켓 생성):** 모든 단계에서 유효한 답을 찾을 수 없는 경우, MariaDB의 `tickets` 테이블에 신규 티켓을 생성하고 담당자를 배정합니다.

## 4. 필요 화면 정의 (Streamlit Multipage 또는 Tabs 구성)
1. **[채팅 화면]** `st.chat_input` 및 `st.chat_message`를 활용한 실시간 스트리밍 대화 창 및 출처 표시.
2. **[매뉴얼 업로드 화면]** 파일(`st.file_uploader`)을 받아 텍스트 추출 후 ChromaDB(`manual_collection`)에 적재/삭제하는 화면.
3. **[수기 정보 관리 화면]** 데이터프레임(`st.data_editor`)을 활용하여 매뉴얼 외 결재라인 등 규정을 추가/수정/삭제하고 ChromaDB에 동기화하는 화면.
4. **[데이터 서비스 관리 화면]** API Endpoint, JSON 파라미터 규격, 툴 목적 서술 등을 등록 및 편집하는 CRUD 화면.
5. **[티켓 이력 보관소]** 처리 완료(RESOLVED)된 티켓 목록을 조회하고, 선택하여 'RAG 추가' 버튼 클릭 시 ChromaDB(`ticket_history_collection`)로 등록하는 화면.
6. **[나의 티켓 수신함]** 로그인한 유저에게 할당된 티켓 목록 조회 및 오배정 시 타인에게 이관(`st.selectbox`)하는 화면.
7. **[티켓 답변 처리 화면]** 선택한 티켓에 대해 수기 답변을 입력하고 처리 완료(`status='RESOLVED'`) 시키는 화면.