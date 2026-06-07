import re

STRONG_DATA_PATTERNS = [
    r"몇\s*명",
    r"인원\s*수?",
    r"인원이",
    r"재직\s*인원",
    r"재직인원",
    r"헤드카운트",
    r"부서별",
    r"팀별",
    r"전체\s*직원",
    r"회사\s*직원",
    r"총\s*직원",
    r"사번",
    r"직원\s*정보",
    r"임직원\s*정보",
    r"명단",
    r"headcount",
]

EMPLOYEE_CONTEXT_PATTERNS = [
    r"직원",
    r"임직원",
    r"인원",
    r"부서",
    r"팀",
    r"사번",
    r"재적",
    r"회사",
]

ACTION_PATTERNS = [
    r"조회",
    r"검색",
    r"알려\s*줘",
    r"찾아\s*줘",
]


def looks_like_data_query(question: str) -> bool:
    text = question.strip().lower()
    if any(re.search(pattern, text) for pattern in STRONG_DATA_PATTERNS):
        return True

    has_action = any(re.search(pattern, text) for pattern in ACTION_PATTERNS)
    has_employee_context = any(
        re.search(pattern, text) for pattern in EMPLOYEE_CONTEXT_PATTERNS
    )
    return has_action and has_employee_context
