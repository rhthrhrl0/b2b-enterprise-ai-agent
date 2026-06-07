USE b2b_agent;

INSERT IGNORE INTO users (username, name, email, department, role) VALUES
('kim.cs', '김철수', 'kim.cs@hanwha.com', 'IT지원팀', 'agent'),
('lee.hr', '이영희', 'lee.hr@hanwha.com', '인사팀', 'agent'),
('park.fin', '박민수', 'park.fin@hanwha.com', '재무팀', 'agent'),
('choi.dev', '최지원', 'choi.dev@hanwha.com', '개발팀', 'employee'),
('jung.admin', '정관리', 'jung.admin@hanwha.com', 'IT지원팀', 'admin');

INSERT IGNORE INTO manual_manual_inputs (title, content, category) VALUES
('경비 결재라인', '5만원 이하: 팀장 승인. 5만원~50만원: 팀장 → 부서장 승인. 50만원 초과: 팀장 → 부서장 → 재무팀 검토 후 승인.', '결재'),
('VPN 접속 방법', '1) 사내 포털 로그인 2) IT서비스 > VPN 신청 3) 승인 후 Cisco AnyConnect 설치 4) vpn.hanwha.com 접속', 'IT'),
('연차 신청 절차', 'HR 포털 > 근태관리 > 연차신청에서 신청. 팀장 승인 후 확정. 긴급 시 전일 17시까지 신청.', '인사');

INSERT IGNORE INTO data_services (name, description, endpoint_url, http_method, parameters_schema) VALUES
('get_employee_info', '사번, 이름, 이메일로 특정 임직원 정보를 조회합니다.', 'internal://employee_lookup', 'GET', '{"type":"object","properties":{"keyword":{"type":"string","description":"사번 또는 이름"}},"required":["keyword"]}'),
('get_department_headcount', '특정 부서/팀 하나의 재직 인원 수를 조회합니다. 예: IT지원팀, 인사팀', 'internal://department_headcount', 'GET', '{"type":"object","properties":{"department":{"type":"string","description":"부서명"}},"required":["department"]}'),
('get_total_headcount', '회사 전체 재직 인원 수(총원)를 조회합니다.', 'internal://total_headcount', 'GET', '{"type":"object","properties":{}}'),
('get_all_department_headcount', '모든 부서별 재직 인원 수 목록을 조회합니다.', 'internal://all_department_headcount', 'GET', '{"type":"object","properties":{}}');

INSERT IGNORE INTO tickets (title, question, assignee_id, status, answer, created_by, rag_synced) VALUES
('VPN 오류 문의', 'VPN 연결 시 인증서 오류가 발생합니다.', 1, 'RESOLVED', 'Cisco AnyConnect 재설치 후 인증서 갱신하면 해결됩니다. IT 포털에서 최신 프로파일을 다운로드하세요.', 4, 0),
('경비 결재 문의', '30만원 회의비 결재라인이 어디까지인가요?', 3, 'RESOLVED', '50만원 미만이므로 팀장 → 부서장 2단계 결재입니다.', 4, 0);
