# Chance_Blog Work Log (AI 인수인계 로그)

> **이 파일은 AI가 작업을 시작하기 전에 반드시 최신 항목을 읽어야 하는 인수인계 로그입니다.**  
> 필독 순서(2026-11-15 통일): ① **인수인계/작업내용.md 맨 위 §0-A 30초 카드**(`### 0-2.` 제목 줄 앞까지만 먼저) → ② **이 파일 최신 항목** → ③ 규칙(**AGENTS.md**, 필요할 때 **HANDLER.md**·**AI_COLLAB.md**)

최신 항목이 위에 오도록 **최신순**으로 작성합니다.

---

## [2026-12-30] Pickle – BLOGFAILOFF: `@Blog_Auto_Bot` GitHub 실패 알림 둘 기본 꺼짐 스위치 + 네이버·티스토리 초안 패키지 발행 대기 알림

**작업자**: Pickle
**대상**: `pipeline/notify.py`·`pipeline/inbox.py`·`scripts/ops_inbox.py`, `tests/test_notify_main_check.py`·`tests/test_telegram_failure_alerts.py`(새)·`tests/test_draft_followups.py`·`tests/test_batch2_integration.py`, `.github/editorial/TELEGRAM_SETUP.md`·`docs/OPS_INBOX.md`·`docs/ARCHITECTURE.md`·`docs/ACTIONS_GUIDE.md`·`WORKLOG.md`·`인수인계/작업현황판.md` (워크플로 파일 0줄)
**등급**: T2 — `pipeline/`·`scripts/` 코드 변경. 운영자 요청(총괄(몽실이) `[설계·개발 요청]` 1번 — 운영자 캡처 IMG_5821, 12-20: `@Blog_Auto_Bot` 으로 오는 GitHub 실패 알림 둘 OFF). PR OPEN — 병합은 총괄·운영자 검토 뒤.
**목적**: 운영자 휴대폰의 `@Blog_Auto_Bot` 으로 오던 ① `🚨 main 검사 실패 — … Blogger·네이버 발행이 멈췄을 수 있습니다` ② `📌 확인 필요 모음 — 새로 해야 할 일 1건 • 워크플로 실패 — [공통] 저장소 규칙·테스트 자동 검사` 를 안 오게 한다. 다른 정상 알림(새 글·발행 대기·확인 필요 모음의 다른 항목)과 이슈 본문·코멘트는 그대로 둔다.
**추가 확정(같은 날 00:45 KST, 총괄(몽실이) `#총괄-검토` `ts: 1798559159.485829`)**: 운영자 확인으로 네이버·티스토리 발행(초안 패키지) 알림도 `@Blog_Auto_Bot` 으로 ON. `naver.yml`·`tistory.yml` 은 텔레그램 시크릿을 넘기지 않고 `pipeline/run.py` 의 초안 패키지 경로(`_package_deliver`)도 알림을 부르지 않아, 워크플로 파일을 못 바꾸는 대신(`workflows` 쓰기 권한 없음) 기존 블로그 봇 비밀로 돌는 확인 필요 모음 점검이 새 초안 이슈를 `📝 발행 대기`로 한 건씩 보내게 이었다(아래).

### 변경 사항
- **발송원**(둘 다 `shine88pc/chanceblog`): ① `guardrails.yml` 의 `alert` 잡(111행)·`python -m pipeline.notify main-check-failed`(117행) → `pipeline/notify.py` `run_main_check_failed`(1494행)·`format_main_check_failed`(747행) ② `ops-inbox.yml` → `scripts/ops_inbox.py` `make_alert`(750행) → `pipeline/notify.py` `notify_ops_alert`(595행)·문구 608행, 항목은 `pipeline/inbox.py` `run_items` 의 `run:<슬러그>:failed`(608행, `워크플로 실패 — …`).
- **`pipeline/notify.py`**: 독립 스위치 둘 `TELEGRAM_MAIN_CHECK_ALERT`·`TELEGRAM_OPS_WORKFLOW_FAILURE_ALERT`(63–64행, 기본 false — 값이 1·true·yes·on 일 때만 켜짐: `alert_switch_enabled` 1489행)와 `SKIP_MAIN_CHECK_ALERT_LINE`(92행). `run_main_check_failed` 는 스위치가 꺼져 있으면 시크릿 검사 전에 `텔레그램 알림: 건너뜀(설정 꺼짐 — main 검사 실패 알림)` 한 줄만 남기고 0 으로 끝난다.
- **`pipeline/inbox.py`**: `is_workflow_failure(item)`(567행) — id 가 `run:<슬러그>:failed` 인 action 항목 판별(순수 함수).
- **`scripts/ops_inbox.py`**: `make_alert` 가 기본으로 워크플로 실패 항목을 텔레그램 일반 통에서 빼고, 뺀 게 있으면 `[참고] 텔레그램 알림: 워크플로 실패 N건은 기본 꺼짐이라 보내지 않았습니다(이슈·코멘트에는 그대로 실립니다)`(67행 문구) 한 줄을 남긴다. 남는 항목이 없으면 그 통을 아예 보내지 않는다. 초안 `📝 발행 대기` 와 다른 항목 알림은 그대로.
- **네이버·티스토리 초안 패키지 발행 대기 알림(A안, 워크플로 변경 0줄)**: `pipeline/inbox.py` `draft_waiting_alerts` 가 초안 PR 뿐 아니라 초안 이슈(`draft:<번호>:wait`, 티스토리·네이버 초안 패키지)도 받아 `📝 발행 대기 — 네이버·티스토리: 제목 → GitHub 이슈 #N 를 열어 본문을 복사해 붙여넣고 발행하세요`(버튼 `열기` = 그 이슈) 재료로 돌려준다. `ops_inbox.make_alert` 가 그 항목들을 일반 `📌 확인 필요 모음` 통에서 빼므로 같은 초안이 두 번 가지 않는다(한 점검에 따로 보내는 것은 초안 3건까지, 나머지는 일반 통 줄). 이미 `TELEGRAM_BOT_TOKEN`·`TELEGRAM_CHAT_ID` 로 돌는 `ops-inbox.yml` 이 보내므로 워크플로 수정·운영자 조치 없이 병합 뒤 바로 동작한다. 한계: 예약 점검 주기만큼 최대 약 2시간 지연, 문구는 "발행 완료"가 아니라 "발행 대기(초안 준비)". 나중에 생성 직후 즉시 알림을 원하면 `_package_deliver` 에서 텔레그램을 부르게 하고 `naver.yml`·`tistory.yml` 생성 단계 `env` 에 두 시크릿을 더하는 별도 변경(T3 워크플로 포함)이 필요하다.
- **워크플로 파일은 고치지 않았다**: Pickle GitHub App 에 `workflows` 쓰기 권한이 없어 `.github/workflows/` 변경 push 가 거절된다(`refusing to allow a GitHub App to create or update workflow … without workflows permission`). 그래서 워크플로는 스위치를 넘기지 않고(기본 꺼짐), 나중에 켜려면 `guardrails.yml` alert 단계 `env` 에 `TELEGRAM_MAIN_CHECK_ALERT` 를 저장소 변수(`vars.TELEGRAM_MAIN_CHECK_ALERT`)에 연결, `ops-inbox.yml` 갱신 단계 `env` 에 `TELEGRAM_OPS_WORKFLOW_FAILURE_ALERT` 를 저장소 변수(`vars.TELEGRAM_OPS_WORKFLOW_FAILURE_ALERT`)에 연결하는 T3 워크플로 변경(운영자 또는 workflows 권한 보유자)이 필요하다.

### 검증 증거
- `python3 scripts/validate_repo.py`: 오류 0건·경고 3건(기존과 같음 — WORKLOG 링크·LIQUID 둘).
- 병렬 단위 시험 `python3 scripts/run_unit_parallel.py -j 4 --weights tests/unit_test_weights.json`: 11,274개 통과(건너뜀 15, 빠짐 0).
- 새 시험: `tests/test_notify_main_check.py` `DefaultOffSwitchTest`(6개 — 기본 꺼짐·켜짐 낱말·모르는 값 거짓·두 스위치 독립·워크플로가 스위치를 넘기지 않음), 새 모듈 `tests/test_telegram_failure_alerts.py`(10개 — `is_workflow_failure`·`make_alert` 기본 제외/단독이면 무전송/스위치 켜면 포함/다른 스위치와 독립), `tests/test_draft_followups.py` 이슈 초안 발행 대기·버튼 시험.
- 지문 시험 갱신: `tests/test_draft_followups.py` `INBOX_ALERT_OFF_DIGEST` — '실패한 워크플로' 세계의 텔레그램 통에서 그 줄이 빠지고 안내 한 줄이 붙으며, '초안 이슈' 세계가 일반 `📌` 통 대신 `📝 발행 대기` 한 통으로 가는 의도된 두 변화.
- `tests/test_batch2_integration.py` 의 초안 패키지·문서 연결 시험을 새 동작·문서(`ARCHITECTURE.md` §4-2-1·§4-5, `TELEGRAM_SETUP.md`, `ACTIONS_GUIDE.md`, `OPS_INBOX.md`)에 맞춰 갱신. `actionlint` 해당 없음(워크플로 변경 0줄).

### 남은 이슈 / 다음 AI 주의
- PR 은 OPEN — 병합 전 독립 검증(T2).
- 워크플로 스위치 연결(켜기용)은 위 T3 변경으로 남긴다. 지금은 꺼진 채로 충분하다.
- 네이버·티스토리 초안 패키지 알림은 지금은 `ops-inbox` 정기 점검(최대 약 2시간)에 기댄다 — 즉시 알림이 필요해지면 별도 변경.

---

## [2026-12-20] Pickle – WORKBOARD: 동시 작업 현황판(`인수인계/작업현황판.md`)과 `AGENTS.md` §5 동시 작업 규칙 추가 (문서만)

**작업자**: Pickle (문서만 — 코드·워크플로·`.github/`·광고 표면 0줄)
**대상**: `인수인계/작업현황판.md`(새 문서), `AGENTS.md` §4 한 문장·§5 새 절, `CLAUDE.md`·`GEMINI.md` 각 1줄, `WORKLOG.md`(이 항목)
**등급**: T0 — 문서만. `AGENTS.md`·`CLAUDE.md`·`GEMINI.md` 는 안전 장치 문서 범주라 운영자 병합 전용이다.
**목적**: 여러 AI 가 같은 저장소에서 동시에 일할 때 서로 무엇을 잡고 있는지 한 곳에서 보도록, Crew 의 `인수인계/작업현황판.md` 양식을 chanceblog 실제 현황에 맞게 이식한다.

### 변경 사항
- **`인수인계/작업현황판.md`**(새 문서): §1 지금 진행 중인 작업(2026-12-20 13:40 KST 기준 열린 PR 0건, 마지막 병합 #338), §2 운영자 결정·승인 대기(요청함의 이름이 규칙과 다른 파일 1건 때문에 `main` 검사가 빨강인 것), §3 배포·정기 운영 참고(버전 없음, `PIPELINE_PAUSE`, 워크플로 정기 시각), §4 규칙, §5 최근 병합(`gh pr list --state merged --limit 10` 실제 결과: #338 ~ #269).
- **`AGENTS.md`**: §4 의 '작업 내용은 `인수인계/작업내용.md` 한 파일' 문장 뒤에 현황판 예외 한 문장, 맨 아래 `## 5. 동시 작업(여러 AI 가 같은 저장소에서 일할 때)` 절 추가.
- **`CLAUDE.md`·`GEMINI.md`**: 현황판을 가리키는 1줄씩 추가.
- `.github/copilot-instructions.md` 는 고치지 않았다(`.github/` 금지 + 파일이 이미 3,999자/4,000자).

### 검증 증거
- `python3 scripts/validate_repo.py`: 오류 0건·경고 4건(기존과 같음 — 요청함 파일 1건·`WORKLOG.md:751`·`인수인계/작업요청`·`초안_이슈기반_수정요청` 의 기존 경고).
- `tests/test_agent_docs.py` 33개 통과(4,000자 제한 포함).
- 단위 시험: 기존 `main` 에서 실패하던 3개(`test_notice_requests`·`test_operator_loop_workflows`·`test_operator_loop_docs` 의 실제 저장소 요청함 검사, `인수인계/요청함/A ….txt` 때문) 말고 새 실패 없음.

### 남은 이슈 / 다음 AI 주의
- `인수인계/요청함/A 의 회신을 확인했습니다. 따로 할 일은 없고, 이 건은 A.txt`(2026-12-11 `97f0393` 업로드)는 운영자 몫이라 건드리지 않았다. 이 파일이 있는 한 `main`·모든 PR 의 `guardrails.yml` 단위 시험이 빨강이다.
- 이 현황판은 `AGENTS.md` §5 규칙에 따라 일을 시작할 때 한 줄 추가하고 끝나면 상태를 바꾼다.

---

## [2026-11-26] Claude – DOCCHANCE: 작업 폴더 이름을 chanceblog 에서 Chance 로 — 새 세션 시작 안내(clone 폴더)·에이전트 공통 규칙 사본의 폴더 이름 (문서만)

**작업자**: Claude (총괄이 문서만 직접 고쳤고 구현자 하위 에이전트는 없다. 독립 확인은 총괄과 다른 AI 하나가 안전·시험 겸임으로 했다 — 작은 갈래 겸임 승인: 확인 037 ① d. 병합 가지는 총괄이 만들었다.)
**대상**: `docs/SESSION_START.md`·`인수인계/도구/work/agent_common_rules.md` 두 문서의 세 줄(코드·시험·워크플로·`.github`·광고 표면 0줄). 두 문서는 `pipeline/merge_policy.py` 의 안전 장치 범주라 운영자 병합 전용이다.
**등급**: T0 — 문서만(운영자 채팅 요청 2026-11-26: '작업 폴더 이름을 chance 로 고치고 병합 요청 해줘').
**목적**: 운영자가 2026-11-26 에 작업 폴더를 `KCY\Chance` 로 옮기고 이름을 정했는데 새 세션 시작 안내가 아직 clone 폴더를 `chanceblog` 라고 말해, 새 PC·새 세션이 옛 이름으로 폴더를 만들게 된다. 문서의 폴더 이름을 맞춘다(저장소 이름과 주소는 그대로 `chanceblog`).

### 변경 사항
- **`docs/SESSION_START.md`**: 시작 안내문(15줄)의 clone 폴더 이름을 `Chance` 로 바꾸고 '이 작업 폴더 자체가 이미 그 저장소의 clone 이면 새로 clone 하지 말고 그대로 써줘' 한 문장을 더했다(`Chance\Chance` 중첩 clone 방지). clone 명령(34줄)의 끝 인자를 `Chance` 로 바꾸고 '폴더 이름 `Chance` 는 2026-11-26 부터이고 저장소 이름은 그대로 `chanceblog`' 한 문장을 더했다.
- **`인수인계/도구/work/agent_common_rules.md`**: 전략 요약 경로(24줄)의 `KCY\chanceblog\…` 를 `KCY\Chance\…` 로(이 PC 작업 폴더 사본 `agent_common_rules.md` 와 같게).
- 일부러 안 고친 것: `인수인계/AI_기억/dev-environment-notes.md`(옛 PC 의 '고치지 않는 기록 사본' — `인수인계/AI_기억/README.md` 3·4·6번 규칙, 날짜도 옛 PC 기준이라 독립 확인이 되돌리라고 지적)·지난 기록(`docs/analysis/…`·`HANDLER.md` 의 `KCY/chanceblog`)·앱 설계 문서의 '연결한 chanceblog 폴더'(앱이 사용자가 연결한 블로그 폴더를 가리키는 제품 설정 설명)·저장소 이름과 주소.

### 검증 증거
- 총괄: `scripts/validate_repo.py`(3.10, PyYAML 있음) 오류 0·경고 3(기존과 같음), 문서를 읽는 시험 네 모듈(`test_personal_expressions`·`test_merge_policy`·`test_handoff_tools`·`test_workflow_names`) 573개 통과(건너뜀 1, 3.10).
- 독립 확인(구현 머리 `9b69316` 기준): 1차 fix_required(필수 1·권고 1·참고 3) → 반영(WIP 2) → 같은 확인자의 2차 pass(필수 0·권고 0·참고 2 — 기록 사본 파일이 기준과 바이트 같음·변경은 두 파일 +3/−3·검증기와 두 시험 모듈 재현 통과)
- 합친 나무: main 대비 변경 3개 파일(+27/−3)

### 남은 이슈 / 다음 AI 주의
- 이 PC 의 작업 폴더 사본(`C:/work/ai/agent_common_rules.md`)은 11-26 에 이미 고쳤다.
- 블로그 저장소 이름과 주소(`shine88pc/chanceblog`)는 그대로다 — 세션 화면 우측 상단 환경 칸의 'chanceblog' 라벨은 git 원격 저장소 이름에서 나오며(폴더 이름과 무관) 저장소 이름을 바꾸는 일은 블로그 주소·광고·워크플로가 얽혀 별도 승인 사안이다.
- `인수인계/AI_기억/dev-environment-notes.md` 의 `KCY/chanceblog` 는 옛 PC 기록이라 그대로 두었다 — 이 PC 의 현재 이름은 `docs/SESSION_START.md` 34줄이 말한다.

---

## [2026-11-25] Claude – DOCFIX: 문서의 낡은 문장 열일곱 줄 정정 — Blogger 영문·한글은 레지스트리 mode: draft(운영 경로의 초안 현황 칸은 숫자·0·조회 실패, 발행 정지 변수 단서), 코드 소유자 지정에 목록 파일 줄이 있음, 시크릿 '등록하지 마세요' 모순 (T0 문서만)

**작업자**: Claude (총괄이 문서만 직접 고쳤고 구현자 하위 에이전트는 없다. 독립 확인은 총괄과 다른 AI 하나가 안전·시험 겸임으로 세 번 했다 — 작은 갈래 겸임 승인: 확인 037 ① d. 병합 가지는 총괄이 한 커밋으로 합쳤다)
**대상**: `docs/DEPENDENCY_PINNING.md`·`docs/ARCHITECTURE.md`·`docs/ACTIONS_GUIDE.md`·`docs/OPS_INBOX.md`·`docs/SESSION_START.md` 다섯 문서의 문장(코드·시험·워크플로·`.github`·광고 표면 0줄)
**등급**: T0 — 문서만. 11-25 DOC4 독립 확인(안전·시험)이 '범위 밖의 낡은 문장'으로 남긴 것을 한꺼번에 고친다.
**목적**: 문서가 지금 사실과 어긋난 곳을 바로잡는다 — Blogger 영문·한글은 레지스트리(`pipeline/blogs.json`)에서 둘 다 `mode: draft` 이고, 코드 소유자 지정(`.github/CODEOWNERS`)에는 목록 파일(`/constraints*.txt`) 줄이 이미 있다.

### 변경 사항
- **`docs/DEPENDENCY_PINNING.md`**: 코드 소유자 지정에 요구 파일과 목록 파일 줄이 둘 다 있다(목록 파일 줄은 확인 040 의 승인으로 더함).
- **`docs/ARCHITECTURE.md`**: 한글 Blogger 행(정기 실행은 `mode: draft` 라 글 1편을 초안함에만 올리고 `PIPELINE_PAUSE` 가 켜져 있는 동안은 건너뛰며 인증 점검도 그때는 건너뛴다)·프로필 소개 문장의 모드(draft)·초안 현황 설명(Blogger 칸은 공개 주소에서 아직 보이지 않는 글 수, 확인 없이 센 값만 `N (대략)`)·상태(운영) 행과 한글 Blogger 절 끝의 옛 서술(시크릿 미등록·한 번도 호출한 적 없음)을 현행화.
- **`docs/ACTIONS_GUIDE.md`**: 초안 현황 칸 설명 두 곳(`mode: draft` 인 지금은 숫자·`조회 실패`, `정지` 는 `mode: off` 일 때만)·시크릿 행 둘('등록하지 마세요' → 운영자가 영문·한글 각 4종을 등록했다 — 운영자가 따르면 업로드가 깨질 수 있던 지시)·'하지 말 것' 줄·실제 구글 호출 서술 둘·'등록된 시크릿' 행의 2026-10-25 기록 단서.
- **`docs/OPS_INBOX.md`**: 확인 목록 한 줄(지금은 숫자)·규칙 표의 '앞으로 생길' 표현과 '14일 대략치' 표현.
- **`docs/SESSION_START.md`**: 병합 직후 확인 문장에서 정기 실행이 '대상 0개' 라는 낡은 기대를 정정(`mode: draft` 면 초안함에 올리고 `PIPELINE_PAUSE` 가 켜져 있는 동안은 건너뜀, `mode: off` 였을 때가 '대상 0개').
- 시험이 이 문장들을 못박은 곳은 없다(시험 파일의 문자열 상수 44,316개 중 '고치기 전 문서에는 있고 고친 뒤에는 없는 것' 0건).

### 검증 증거
- 총괄: `scripts/validate_repo.py`(3.10, PyYAML 있음) 오류 0·경고 3(기존과 같음), 문서를 읽는 시험 17개 모듈 1,532개 통과(3.10)·사라진 못박음 후보 0.
- 독립 확인(구현 머리 b34ed7a 기준): 독립 확인 하나(안전·시험 겸임, 구현자와 다른 AI)가 세 번 확인했다 — 1차(머리 0478b37) **fail**(필수 2: 초안 현황 칸 설명 `N (대략)` 이 운영 경로에서 틀림·권고 4·참고 7) → 반영(머리 3814eb1) 2차 **pass**(필수 0·권고 4) → 권고 반영(머리 b34ed7a) 3차 **pass**(필수 0·권고 0·참고 4). 매번 새 문장 전부를 코드·레지스트리·워크플로로 대조(`scripts/ops_inbox.py` 의 `main()` 이 넘기는 인자·`pipeline/run.py` 처리 순서·`pipeline/blogs.json`·`.github/CODEOWNERS`·초안 업로드 이력)하고 줄 끝(LF)·범위(문서 다섯)·금지 규칙·시험이 못박은 글의 사라짐 0(시험 파일 문자열 상수 44,316개)·`validate_repo.py`(3.10) 오류 0·경고 3·관련 시험 모듈(`test_ops_inbox*` 986·`test_dependency_*` 153·`test_blogger_*` 95·`test_guardrails*` 164) 통과를 확인했다. 1차 지적으로 정정된 것: 문서 문장의 '지금 동작'은 함수 기본값이 아니라 운영 경로로 대조해야 한다
- 합친 나무: main 대비 변경 6개 파일(+44/−17) — 구현 가지 머리(b34ed7a)와 이 병합 가지의 차이는 WORKLOG.md 의 이 항목 하나뿐(main 이 움직이지 않았을 때)

### 남은 이슈 / 다음 AI 주의
- **이번 묶음에서 일부러 안 고친 낡은 문장(옛 기록·시점이 박힌 글)**: `HANDLER.md`(현황 절 — CLAUDE.md 가 옛 기록이라고 밝힘)·`docs/REQUEST_BRIEFING.md`(기준일 2026-10-26 브리핑)·`docs/ACTIONS_GUIDE.md` 659행('미확인' 표)·1038행과 `docs/ARCHITECTURE.md` 720행('실제 Unsplash·Blogger 는 한 번도 호출해 보지 못했다')·`docs/ACTIONS_GUIDE.md` 35행(텔레그램 호출)·표 머리 날짜(`ACTIONS_GUIDE` 20행·`ARCHITECTURE` §2 머리). `.github/editorial/BLOGGER_PROMPT_KO_AI.md` 7행('지금은 mode: off')은 `.github` 라 T3 — 다음 T3 묶음에서.
- 새·고친 문장은 시험이 못박지 않는다 — 레지스트리 값이 바뀌면 다시 낡는다. 필요하면 초안 현황 표의 칸 설명을 코드 출력과 맞춰 보는 시험을 후속으로 고려한다.
- `PIPELINE_PAUSE` 의 실제 값은 이 환경에서 읽을 수 없어 문서는 '켜져 있는 동안' 으로만 적었다(인수인계 문서와 이력은 11-09 부터 일시정지가 계속됨을 가리킨다).

---

## [2026-11-25] Claude – VAL1: 확인 040 ① 첫째 묶음 — 검증기(`scripts/validate_repo.py`)가 놓치던 워크플로 모양 막기 일곱 항목(재사용 워크플로·`docker://` 단계·복합 액션 파일·시크릿 허용표 WF-17·WF-4 신뢰 못 할 칸 확장·WF-14 setup-python `with` 제한·DEP-3 색인/주소 옵션 거절)과 `guardrails.yml` 검사 취소 한 줄 (T3)

**작업자**: Claude (구현자 하위 에이전트 한 명이 WIP 커밋 11개로 구현했고, 독립 확인은 구현자와 다른 AI 둘(안전 렌즈 S·시험 렌즈 Q)이 했다. 병합 가지는 총괄이 한 커밋으로 합쳤다)
**대상**: `scripts/validate_repo.py`(+353줄) · `.github/workflows/guardrails.yml`(`cancel-in-progress` 한 줄) · 시험: 새 모듈 셋(`tests/test_validate_wf_shapes.py`·`tests/test_validate_secret_table.py`·`tests/test_dependency_sources.py`)과 강화한 기존 시험 셋(`tests/test_guardrails_precheck.py`·`tests/test_dependency_constraints.py`·`tests/test_operator_loop_workflows.py`)·`tests/unit_test_weights.json` 새 모듈 3행 · 문서: `docs/SECURITY_GUARDRAILS.md`(G-A2·G-A4·G-S2·§6 WF 행들·새 WF-17 행)·`docs/ENGINEERING_GUIDE.md`(W2·확장 작업 행)·`docs/DEPENDENCY_PINNING.md`(§3)·`docs/ACTIONS_GUIDE.md`(§6-9)·`docs/DEFECT_REGISTER.md`(D-490–D-496)
**등급**: T3 — 보안 통제(검증기)와 `.github/workflows/guardrails.yml` 한 줄(운영자 승인: 확인 040 ①, 이슈 #271). **모든 새 규칙은 '더 엄격한 쪽'이고 지금 저장소의 진짜 워크플로·문서를 하나도 새로 거절하지 않는다** — 진짜 저장소에서 검증기 결과는 오류 0·경고 3(기존 세 줄 그대로)이다.
**목적**: 11-24 2차 독립 감사(BA-S2)가 보여 준 — 기존 검증기를 통과하면서 안전 장치를 약하게 만드는 워크플로·설치 줄 모양들을 막는다. 검사 취소 한 줄은 main 에서 병합 직후의 검사가 뒤따르는 푸시로 취소되지 않게 한다.

### 변경 사항
- **항목 1 (D-490, WF-5 확장)**: `jobs.<id>.uses`(재사용 워크플로)가 이 저장소의 `./.github/workflows/` 아래 파일이 아니면 SHA 로 고정돼 있어도 오류. `docker://` 단계(대소문자 무시)도 오류. `@` 가 없는 `uses` 같은 읽지 못하는 모양은 통과가 아니라 오류. 재작업에서 더해진 것: job 의 `container`·`services` 안 이미지는 다이제스트로 고정해도 모두 오류(이미지 안의 코드가 시크릿 env 와 함께 job 의 모든 단계를 돌리므로 `docker://` 와 같은 이유 — 이미지를 쓰려면 검증기를 고치는 운영자 검토 변경이 필요), 단계 `uses` 의 앞뒤 공백·줄바꿈은 읽지 못한 모양 오류(공백이 붙은 SHA 고정 외부 액션이 기준의 오류를 잃지 않도록).
- **항목 2 (D-491)**: 이름이 `action.yml`/`action.yaml`(대소문자 무시, 어느 폴더든, `.github/workflows/` **바로 아래 파일만 제외** — 그 아래 하위 폴더의 복합 액션은 `uses: ./.github/workflows/<폴더>` 로 부를 수 있어 포함)인 파일을 읽어 composite 면 단계마다 WF-4·WF-5 를 적용하고, docker 액션의 `docker://` image 는 오류, 읽지 못하면 WF-0 오류. 지금 저장소에는 복합 액션이 없어 예방 규칙이다.
- **항목 3 (D-492, 새 규칙 WF-17)**: 검증기 상수 `WORKFLOW_SECRET_USE`(워크플로 19행)와 `WORKFLOW_SECRET_INDEX`(naver·tistory 의 동적 색인 한 식씩)가 '워크플로 × 쓸 수 있는 시크릿 이름' 허용표다. 표에 없는 시크릿 이름·`toJSON(secrets)` 류 통째 읽기·표 밖의 동적 색인·`secrets: inherit` 는 오류. 표는 진짜 워크플로가 실제로 쓰는 것을 그대로 적었다. **새 시크릿을 쓰는 워크플로를 더할 때는 허용표를 같이 고친다(운영자 검토).**
- **항목 4 (D-493, WF-4 확장)**: 신뢰 못 할 입력(PR 제목·이슈 글·가지 이름 등)이 직접 보간되는 칸을 `run`·`script` 에서 단계의 `shell`·`working-directory`, `defaults.run` 두 칸, job 의 `runs-on`·`container`·`services`, `actions/checkout` 의 `with.ref`·`with.repository` 로 넓혔다. 직접 보간은 오류, `inputs` 는 경고(설계 그대로), env·단계 출력·job 출력·matrix 를 거친 길은 `run` 과 같은 판정.
- **항목 5 (D-494, WF-14)**: 두 운영자 루프 워크플로의 setup-python `with` 는 키가 `python-version` 하나뿐이어야 한다(다른 키는 오류).
- **항목 6 (D-495, DEP-3 확장)**: `pip install` 줄의 `--index-url`(별칭 `--pypi-url` 포함)·`-i`·`--extra-index-url`·`-f`·`--find-links`·`--trusted-host` 거절(줄임말·붙여 쓴 값·합친 짧은 옵션·`install` 앞 전역 위치·`pip` 자신만 올리는 줄 포함)과 주소·VCS·`이름@주소` 직접 참조·`-e` 오류. 값을 받는 전역 옵션 목록 로직은 건드리지 않고 그 위에 얹었다. 재작업에서 더해진 것: 셸(sh·bash·zsh·dash·ash·ksh·mksh·csh·tcsh·rbash·fish, 경로·`.exe`·sudo·env·timeout·nice·exec·xargs 앞붙임 포함)이 `<<<` 나 파이프 출력을 입력으로 받는 줄은 입력이 무엇이든 '읽지 못한 모양' 오류(진짜 저장소 `run` 에는 이런 줄 0개); 설치 대상이 전부 주소·VCS 인 줄도 같은 줄의 `-c` 오류를 함께 낸다. 이 규칙이 못 막는 모양(코드는 이름·감싸는 명령 목록으로 판정)은 `docs/DEPENDENCY_PINNING.md` §3 (h) 에 한계로 적었다: `| (bash)`·`| { …; bash; }`·`tee >(bash)`·`while read` 루프·목록 밖 감싸는 명령(`flock`·`su -c`·`ssh` 등)·목록 밖 셸(`pwsh` 등)·`$SHELL`·`sh -c "$(curl …)"`·감싸는 명령의 값 낀 옵션·해석기 코드 안의 pip.
- **항목 7 (D-496)**: `guardrails.yml` 의 `cancel-in-progress` 를 `github.ref != 'refs/heads/main'` 식으로 — main 에서는 취소하지 않고 다른 가지·풀 리퀘스트에서는 이전처럼 취소한다. 줄 서 있는 실행은 더 새 실행으로 대체될 수 있는 GitHub 의 알려진 동작이 남는다(한계로 `docs/ACTIONS_GUIDE.md` 에 적음 — 병합 뒤 첫 관측으로 확인). 이 줄을 못박는 `tests/test_guardrails_precheck.py` 의 핀을 새 식으로 강화(식의 뜻을 가지 일곱 개로 계산하는 시험 포함).
- **시험**: 새 모듈 셋(`test_validate_wf_shapes` 68·`test_validate_secret_table` 33·`test_dependency_sources` 47)과 기존 모듈 강화 — 기준 대비 +154개(10,959 → 11,113, 3.12·3.10 같음, 사라진 id 0), 시험은 고치기 전 코드(e39f0e2)에서 빨강이었다(항목별 3–25건). 구현자 변이 142개(1차 81 + 재작업 61) 모두 잡힘(원복 sha256 같음). 진짜 pip 파서 시험은 새 pip 가 별칭을 더해 구조가 달라지면 거짓 빨강 대신 경고 후 건너뛰고, 검증기가 아는 오래된 철자를 놓치면 여전히 빨강(`PipDriftToleranceTest`; pip 22.0.4·23.2.1·26.2.2 에서 통과). 이번 변경의 문서 줄(WF-17·확장 행·D-490–D-496 등)은 한 줄씩 읽는 시험이 지킨다.

### 검증 증거
- 구현자: 영향 모듈을 3.12(PyYAML 있음)·3.10·3.12(PyYAML 없음) 세 모양에서 돌림, 진짜 저장소 검증기 `validate_repo.py` 오류 0·경고 3·3·4(PyYAML 없는 모양은 워크플로 검사 건너뜀 경고 1 추가 — 기존과 같음), 기준 대비 사라진 시험 id 0.
- 독립 확인(구현 머리 c86ab46 기준): 구현 머리 bfdad2b 기준 — 1차(머리 c86ab46): 안전 S **통과**(필수 0·권고 5·참고 10)·시험 Q **통과**(필수 0·권고 5·참고 11) → 권고 반영(재작업: 복합 액션 하위 폴더·container/services 이미지·셸 입력 줄·취소 문서·uses 공백·시험 보강·pip 내성) → 변경분 재확인: 안전 **통과**(필수 0·권고 1·참고 8)·시험 **통과**(필수 0·권고 4·참고 8). 병합 가지에서 `docs/DEPENDENCY_PINNING.md` §3 (h) 에 '셸 입력 줄 판정은 이름·감싸는 명령 목록이라 못 잡는 모양이 있다' 한 문장을 더했다(안전 재확인 권고).
- 합친 나무: 현재 main(2b0d92c, [M130] 포함) 위에 충돌은 결함 대장 한 곳뿐(양쪽 행을 모두 남겨 번호 순서 D-484, D-490–D-496, D-497, D-498); 검증기 `validate_repo.py` 오류 0·경고 3(3.12 PyYAML·3.10); 새 모듈 셋(68·33·47)·`test_guardrails_precheck`·`test_operator_loop_workflows`·`test_dependency_constraints`·`test_batch2_integration`(번호 중복)·`test_run_unit_parallel`(가중치 표)·검증기·자동 PR 워크플로 시험 등이 3.12 에서, 새 모듈 셋과 의존성·번호·가중치 시험이 3.10 에서 통과.

### 남은 이슈 / 다음 AI 주의
- `.github/workflows/guardrails.yml` 이 바뀌고 검증기 규칙이 바뀌므로 병합 부탁 글의 `verify` 칸에 '검사 정의가 바뀐 PR' 표시와 머리 커밋 7자리를 쓴다.
- **다른 갈래와 합친 뒤 검증기를 다시 돌린다**: 새 워크플로나 새 시크릿 사용은 WF-17 이 오류로 알려 주므로 `WORKFLOW_SECRET_USE` 행을 운영자 검토로 같이 고친다. 새 `pip install` 줄에 색인·주소 옵션이나 `-e`·`git+` 가 있으면 DEP-3 이, 다른 저장소의 재사용 워크플로나 `docker://` 단계는 WF-5 가 오류로 알린다.
- 한계(문서에 적음): WF-17 은 파일 단위다(같은 파일 안 어느 단계가 쓰는지는 WF-13–16 과 시험이 지킨다). DEP-3 은 설치 줄의 옵션 낱말만 본다 — 환경 변수 `PIP_*`·pip 설정 파일·`pip config set`·`pip download`/`pip wheel`·`--cert`·`--proxy`·`--install-option` 은 대상이 아니다. 복합 액션은 이름이 `action.yml`/`action.yaml` 인 파일을 어디서든 읽는다(node 액션의 자바스크립트·docker 액션이 짓는 파일은 안 읽음). setup-python `with` 제한은 운영자 루프 두 워크플로에만 걸린다.
- 운영자에게 물을 후속(기본값으로 진행해 둠, 급하지 않음): ① setup-python `with` 제한을 모든 워크플로로 넓힐지(새 워크플로가 `cache: pip` 를 못 쓰게 됨) ② DEP-3 을 환경 변수·설정 파일·`pip download` 까지 넓힐지 ③ 다른 저장소 재사용 워크플로를 SHA 고정이어도 오류로 둔 더 엄격한 선택 확정 ④ naver·tistory 의 동적 색인 한 식 허용을 계속할지 ⑤ 셸이 파이프·here-string 입력을 받는 줄을 pip 가 있든 없든 모두 오류로 둔 것(`curl … | bash` 류도 오류, 지금 저장소 0줄)을 유지할지 ⑥ 진짜 pip 파서 시험이 새 pip 별칭에는 알림 겸 빨강 대신 경고 후 건너뛰는 완화를 확정할지(알던 옵션을 놓치면 빨강; 새 별칭을 놓친 경우의 알림은 경고뿐이라는 약화를 문서에 적을 것).
- 병합 뒤 첫 관측: `guardrails` 실행이 main 푸시에서 취소되지 않는지(연달아 병합 때), 풀 리퀘스트에서는 이전처럼 취소되는지.

---

## [2026-11-25] Claude – RGX1: 확인 040 ① 셋째 묶음 — 한국어 프로필 정규식의 자릿수 상한·점 뒤 경계를 걷어 옛 금지 판정으로 되돌리고(D-497), 면제 취소 패턴 둘의 제곱 시간을 닫는다(D-498) (T3)

**작업자**: Claude (구현자 하위 에이전트가 WIP 커밋 11개로 구현·재작업했고, 독립 확인은 구현자와 다른 AI 둘(1차: 안전 렌즈 S·시험 렌즈 Q, 재작업분: 겸임 한 명)이 했다. 병합 가지는 총괄이 한 커밋으로 합쳤다)
**대상**: `pipeline/profiles/blogger_ai_tools_ko.json`·`naver_life_tips_ko.json`·`blogger_practical_ko.json` 의 정규식 **값**(키·구조 불변, 18줄) · 시험: `tests/test_profile_regex_bounds.py`(큰 보강)·`tests/test_profile_ko_ai.py`(1줄)·`tests/unit_test_weights.json`(`test_profile_regex_bounds` 3.7 → 10.5, 한 줄) · 문서: `docs/DEFECT_REGISTER.md`(D-497·D-498)
**등급**: T3 — 프로필의 금지 판정 정규식 값(운영자 승인: 확인 040 ①, 이슈 #271). 승인 때 정한 방향은 '자릿수 상한을 빼 옛(M116 이전) 금지 판정과 같게, 더 엄격하게' 이고 키·구조·다른 값은 한 글자도 안 바뀐다.
**목적**: M116 이 제곱 시간을 닫으려고 퍼센트·가격·이메일·용량 패턴에 건 자릿수 상한과 점 뒤 경계가 옛 판정이 탈락시키던 글을 통과시키는 틈이었다(2차 독립 감사 BP-S2 권고 R1) — 상한 없이 앞 경계 하나만 두어도 병적 입력이 선형임을 보이고 옛 판정으로 되돌린다. 면제 취소 패턴(`body_safe_veto_patterns`)은 앞이 제한 없는 숫자 반복이라 상담 구절이 든 절에서 숫자 열이 길면 제곱으로 느렸다(D-431 의 '남은 것', 감사 N6) — 앞 경계와 뒤쪽 한글 열 `{2,}` → `{2}` 로 닫는다.

### 변경 사항
- **D-497**: 퍼센트·용량은 옛 패턴 앞에 경계 `(?<!\d)` 하나, 이메일은 앞 경계만 두고 위쪽 길이 상한을 뺐고, 금액은 짧은 열(0–63자)과 긴 열(64자 이상) 두 갈래로 앞선 숫자 열 상한 없이 옛 판정과 같게 했다. 결과: 옛 판정이 잡던 입력은 모두 그대로 잡힌다(약해짐 0) — 글자 여섯 개 이하 모든 조합과 무작위 표본(날것·정규화)으로 확인했고, 병적 입력 6,400자도 선형(밀리초)이다.
- **D-498**: 면제 취소 둘(용량 단위·알 수 단위)의 숫자 시작 앞에 경계를 더하고 알 수 단위 뒤쪽 `(?![가-힣]{2,})` 를 `(?![가-힣]{2})` 로 바꿨다 — 옛 패턴과 판정·첫 맞은 자리가 같고(글자 12개 표 3,257,436개·7개 표 6,725,600개 전수와 무작위 160만 평가에서 차이 0) 한글 수사 열 64,000자도 선형(7.8 ms)이다. 옛 값은 6,400자에서 5.4초·1.75초, 한글 열 64,000자에서 4.4초였다.
- **시험(경계 모듈)**: 프로필의 지금 값을 옛 패턴과 글자까지 견주는 표·옛 값이 놓치던 입력 표·여섯 글자 이하 전수·무작위 표본·감사 재현 입력·병적 입력 시간 상한(세 번 중 최솟값, 시간 시험은 부하에 흔들리지 않도록 '옛 패턴이 한도를 넘는다' 는 절대 하한과 상한으로)·한글 수사 열 선형 시험. 기존 시험은 강화만 했고(한도 불변·단언 삭제 0), 변이 사본 모두 잡힘.

### 검증 증거
- 구현자: 경계 모듈 46개·`test_profile_ko_ai` 53개 3.12·3.10 단독·역순·두 번 연속 통과, CI 모양(`run_unit_parallel.py -j 1`) 영향 모듈 28개 2,037개 통과, 진짜 저장소 검증기 오류 0·경고 3(기존), 변이 이번 재작업 19개 + 이전 62개 모두 잡힘. 시험 id 10,959 → 10,978(+19).
- 독립 확인: 1차(머리 88e305f) 안전 S·시험 Q 둘 다 수정 필요(필수 각 1 — 결함 번호가 VAL1 의 D-490–D-496 과 겹침·시간 시험 부하 흔들림) → 재작업(머리 3fea3d0) → 재작업분 확인: 1차(구현 머리 88e305f) 안전·시험 둘 다 수정 필요(필수 각 1 — 결함 번호가 VAL1 의 D-490–D-496 과 겹침·시간 시험 부하 흔들림) → 재작업(머리 3fea3d0) → 재작업분 확인(안전+시험 겸임) **통과**(필수 0·권고 3·참고 6) → 권고 반영(WIP 12–14: 하한 단언 증명 입력을 키워 여유 늘림·살아남던 변이 D20·D25·D27·T04·T05 를 죽이는 시험) → 재확인 **통과**(필수 0·권고 3·참고 6). 가중치는 재확인자 권고대로 병합 가지에서 10.5 → 18 로 올렸다(이 모듈이 약 5초 더 무거워져 CI 환산 약 16–20초).
- 합친 나무: 현재 main(026abf8, [M125] 포함) 위에 충돌 없이 얹힘(8개 파일 = 갈래 7개 + WORKLOG); 검증기 `validate_repo.py` 오류 0·경고 3(3.12 PyYAML·3.10); 경계 모듈 49·`test_profile_ko_ai` 53·`test_run_unit_parallel` 108·`test_batch2_integration` 21·게이트·프로필·레지스트리·의존성·운영자 루프 문서·분리·보안 설정·에이전트 문서 모듈이 3.12 에서, 앞의 넷이 3.10 에서 통과.

### 남은 이슈 / 다음 AI 주의
- 병합 뒤: 첫 한글 Blogger 정기 실행(초안)과 네이버 패키지 로그에서 `BANNED`·`BODY_TOPIC` 새 오탐이 없는지 공개 REST 로 확인한다(금지 판정이 옛 값으로 돌아가 더 엄격해졌다).
- 시험 시간: 경계 모듈이 약 4.4초 → 10–15초로 늘었다 — 가중치를 10.5 로 올렸고(병렬 실행기 묶음 나누기), 병합 가지의 검사 로그로 다듬을 값이다.
- 한계: 시간 시험은 본질적으로 통계적이다(상한 단언은 극단적 굶김 때만, 하한 단언은 이 PC 보다 4–5배 빠른 기계에서만 빨개질 수 있음). 금액을 되돌리려면 프로필 두 줄만이 아니라 시험의 `price_two_way`·`NEW_PRICE`·`NoWeakeningTest`·`AuditReproTest` 단언과 D-497 행도 같이 바꿔야 한다.
- 알림용: 대장 번호는 D-497·D-498(VAL1 의 D-490–D-496 과 겹치지 않음).

---

## [2026-11-25] Claude – DOC4: 확인 040 ① 넷째 묶음 — 승인 채널 보충에 '접수 코멘트가 고쳐졌으면 승인이 아니다' 한 구절·`blogger-ko.yml` 6행 주석·`requirements-pipeline.txt` 3행 주석·`CODEOWNERS` 의 `/constraints*.txt` 한 줄 (T3)

**작업자**: Claude (구현자 하위 에이전트 한 명이 WIP 커밋 넷으로 구현했고, 독립 확인은 구현자와 다른 AI 둘(안전 렌즈 S·시험 렌즈 Q)이 했다. 병합 가지는 총괄이 한 커밋으로 합쳤다)
**대상**: `AGENTS.md` 36행(승인 채널 보충 끝에 한 구절)·`.github/workflows/blogger-ko.yml` 6행(주석 한 줄)·`requirements-pipeline.txt` 3행(주석 한 줄)·`.github/CODEOWNERS`(`/constraints*.txt` 한 줄), 시험: `tests/test_operator_loop_docs.py`·`tests/test_blogger_split.py`·`tests/test_dependency_constraints.py`·`tests/test_security_settings.py`
**등급**: T3 — `.github/` 두 파일과 `AGENTS.md`(운영자 승인: 확인 040 ①, 이슈 #271). 워크플로의 비주석 줄·요구 파일의 패키지 줄·`AGENTS.md` 8번 줄과 G-S9 행·CODEOWNERS 의 기존 줄은 한 글자도 바뀌지 않았다.
**목적**: 독립 감사가 남긴 문장·주석의 어긋남을 바로잡는다 — 접수 코멘트가 접수 뒤에 고쳐진 경우(`접수대조=ack_edited`, [M121] 로 병합된 읽기 도구의 판정)를 승인 규칙 문단이 말하게 하고, 이미 낡은 두 주석(블로그 정기 실행의 mode 설명·요구 파일의 설치 버전 설명)을 지금의 사실로 고치며, 제약 파일도 CODEOWNERS 검토 대상에 넣는다.

### 변경 사항
- **AGENTS.md 36행**: '승인 채널 보충' 끝의 값 대조 규칙 문장 뒤에 한 구절 — 접수 코멘트가 접수 뒤에 고쳐졌으면(`접수대조=ack_edited`) 값이 같아 보여도 승인이 아니고 번호 있는 확인 요청으로 다시 묻는다. 더 엄격한 쪽의 추가뿐이다(8번 줄·G-S9 행은 해시로 못박은 문장이라 그대로).
- **`blogger-ko.yml` 6행**: 주석 한 줄만 교체 — mode 는 레지스트리(`pipeline/blogs.json`)가 정하고 지금은 draft 라 정기 실행이 글을 만들면 Blogger 초안함에 올린다(공개 게시는 안 함), `mode: off` 로 바꾸면 정기·수동 실행이 '대상 0개'로 끝난다(인증 점검만 실행은 그때도 점검). 비주석 59줄·YAML 파싱 결과·줄 수 71 은 불변(`docs/AI_FLOW.md` 가 `blogger-ko.yml:64` 를 줄 번호로 인용하므로 한 줄로만 교체).
- **`requirements-pipeline.txt` 3행**: 주석 한 줄만 교체 — 범위 안에서 파이썬별로 다른 버전이 풀릴 수 있어 파이썬별 constraints 파일로 설치 버전을 묶는다(`docs/DEPENDENCY_PINNING.md`). 패키지 3줄·범위 불변.
- **`.github/CODEOWNERS`**: `/requirements*.txt` 줄 바로 아래 `/constraints*.txt` 한 줄(같은 소유자) — 제약 파일 둘(`constraints-py310.txt`·`constraints-py312.txt`)이 이 줄에 맞는다. 보호를 늘리는 방향이다.
- **시험(추가만)**: 새 시험 둘(`test_operator_loop_docs` 의 승인 문단 구절·`test_dependency_constraints` 의 머리 주석), `test_blogger_split` 에 단언 3줄, `test_security_settings` 필수 경로 목록에 항목 하나. 기존 시험을 지우거나 약하게 한 곳은 없다.

### 검증 증거
- 구현자: 항목별 영향권 시험(3.12 14·15·5·3 모듈, 3.10 일부)과 최종 합동(3.12 43모듈 + 검증기 시험의 진짜 저장소 12묶음 2,466개 통과·실패 0, 3.10 17개 항목 651개 통과), 진짜 저장소 검증기 `validate_repo.py` 오류 0·경고 3(기존과 같음), 변이 22개 모두 잡힘(원복 sha256 같음). 느린 모듈(`test_guardrails_precheck` 등)은 이 PC 포화로 못 돌렸고 검사(CI)가 돌린다.
- 독립 확인(구현 머리 a426e0d 기준): 안전 렌즈 S **pass**(필수 0·권고 2·참고 6) — 범위 8개 파일(+33/−4)·`AGENTS.md` 8번 줄과 G-S9 행 불변·새 구절은 더 엄격한 쪽의 추가(읽기 도구 `ack_edited` 판정과 같은 말)·`blogger-ko.yml` 비주석 59줄의 sha256 과 YAML 파싱 결과 같음·CODEOWNERS 는 같은 소유자 한 줄이라 보호만 늘림·검증기 `validate_repo.py` 기준·머리 모두 오류 0·경고 3. 시험 렌즈 Q **pass**(필수 0·권고 3·참고 8) — 시험 id 사라진 것 0·바꾼 기존 시험 약화 0·새 변이도 시험이 잡음. 권고는 후속으로 기록한다: 새 구절 시험이 새 예외 문장이 끼어드는 것을 못 막는 점·`blogger-ko.yml` 단언이 글자를 못박을 뿐 레지스트리와 대조하지 않는 점·구현자 보고서의 '저장소 객체가 CRLF' 설명이 틀린 점(저장소 객체는 LF 이고 이 PC 작업 사본만 CRLF — 병합 가지는 LF 그대로).
- 합친 나무: @@STAT@@ — 구현 가지 머리(a426e0d)와 이 병합 가지의 차이는 WORKLOG.md 의 이 항목 하나뿐

### 남은 이슈 / 다음 AI 주의
- `.github/` 두 파일과 `AGENTS.md` 가 바뀌므로 병합 부탁 글의 `verify` 칸에 '검사 정의가 바뀐 PR' 표시와 머리 커밋 7자리를 쓴다.
- 이 묶음 밖에서 낡은 문장이 남아 있다(시험이 못박은 곳 없음): `docs/DEPENDENCY_PINNING.md` 68행('CODEOWNERS 에 목록 파일은 없다' — 이 병합 뒤 낡음)·`docs/ARCHITECTURE.md` 59·906행('지금 mode: off')·`docs/ACTIONS_GUIDE.md` 43행(정지 표기)·29행과 613행(시크릿 등록 모순)·`docs/OPS_INBOX.md` 247행·`docs/SESSION_START.md` 145행·`.github/editorial/BLOGGER_PROMPT_KO_AI.md` 7행(T3). docs 쪽은 다음에 AI 가 정정하고 `.github` 쪽은 다음 T3 묶음에 넣는다.
- `blogger-ko.yml` 6행의 '지금은 draft' 는 레지스트리 값이 바뀌면 낡는다(주석이 '레지스트리가 정본' 이라고 적고 있다). 시험이 레지스트리와 대조하지는 않는다.

---

## [2026-11-24] Claude – CI2: 단위 테스트 병렬 실행기 — 검사(CI)의 단위 테스트 단계를 시험 모듈 네 묶음 병렬로 돌려 칸 시간을 줄이고, 빠뜨림은 시험 id 대조로 막기 (T3, 확인 039 ① 승인, 결함 D-456–D-458·D-476–D-480)

**작업자**: Claude (구현자 하위 에이전트가 시제품을 WIP 커밋 여섯으로 만들었고, 1차 독립 확인(안전 S·시험 Q)의 지적을 새 구현자가 WIP 커밋 다섯(7–11)으로 반영했으며, 2차 독립 확인은 구현자·1차 검증자와 다른 AI 둘이 했다. 병합 가지는 총괄이 한 커밋으로 합쳤다)
**대상**: `.github/workflows/guardrails.yml`(단위 테스트 단계 `run:` 한 줄 — 옛 `python -m unittest discover -s tests -v`, 새 `python scripts/run_unit_parallel.py --weights tests/unit_test_weights.json`)·새 파일 셋 `scripts/run_unit_parallel.py`(표준 라이브러리만)·`tests/unit_test_weights.json`(모듈별 예상 초 표)·`tests/test_run_unit_parallel.py`(실행기 시험 108개)·바꾼 기존 시험 둘 `tests/test_guardrails_precheck.py`(단위 테스트 줄 단언)·`tests/test_publish_paths.py`(쓰기 길 허용 목록에 실행기 한 항목)·문서 `docs/ENGINEERING_GUIDE.md`(명령 표 한 줄)·`docs/AGENT_RUNBOOK.md`(도구 표 한 줄)·`docs/PUBLISH_PATHS.md`(§3 한 행 문장)·`docs/DEFECT_REGISTER.md`(D-456–D-458·D-476–D-480)
**등급**: T3 — `.github/workflows/guardrails.yml` 와 쓰기 길 허용 목록을 건드린다(확인 039 보기 ①, 운영자 이슈 #266, 2026-11-24 21:57 승인 — 구현을 마무리해 독립 확인을 받고 병합 부탁을 보내는 것까지이며 병합은 운영자만). 권한·시크릿·트리거·`timeout-minutes`·`concurrency`·`uses`·칸 이름·다른 단계는 그대로다.
**목적**: 검사(CI)의 단위 테스트는 칸 전체의 중앙 96% 를 차지하고, 같은 코드가 러너 CPU 에 따라 3.10 칸 단위 테스트 304–575초(AMD EPYC 7763 약 530초 대 Intel Xeon 6975P-C 약 340초)로 흔들려 10분(600초) 제한에 늘 아슬아슬하다(11-24 제한에 걸려 취소된 검사 세 건; 측정과 분석은 `docs/analysis/2026-11-24_ci-timing.md`). 캐시·중복 설치는 이득이 5초 안쪽이라, 시험을 하나도 지우거나 건너뛰지 않고 모듈을 네 프로세스로 나눠 돌려 시간을 줄인다.

### 변경 사항
- **실행기**: 처음에 모든 시험 이름을 모아 두었다가 실제로 돈 시험과 정확히 견주어 하나라도 빠지면 시험이 전부 통과했어도 빨강으로 끝난다(자식이 `os._exit(0)` 로 조용히 끝나는 경우처럼 옛 직렬 흐름은 초록이던 곳도 실행기는 빨강). 모듈 건너뜀은 알림에 적고 시험 수·건너뜀 수에 더하며, 알 수 없는 종류는 아무것도 안 돌리고 실패로 끝난다. 모듈은 예상 시간 표로 네 묶음에 나누고(저장소 전체 199 모듈·10,571개, 묶음 무게 140.2 ×4), 러너 CPU 가 둘로 줄면 기본 병렬 수가 자동으로 줄어든다.
- **워크플로 한 줄**: 위 `run:` 한 줄. 되돌릴 곳은 다섯이다 — ① 그 줄을 옛 줄로 ② `tests/test_guardrails_precheck.py` 의 그 줄 단언 ③ `tests/test_publish_paths.py` 의 허용 항목 ④ `docs/PUBLISH_PATHS.md` §3 의 덧붙인 문장 ⑤ `tests/test_run_unit_parallel.py` 의 `ContractTest.test_the_workflow_unit_test_step_calls_this_runner_with_files_that_exist`(줄만 되돌리면 이 시험이 빨개지므로 함께 되돌려야 한다).
- **시험·변이**: 실행기 시험 108개(3.12·3.10 모두 통과), 변이 86개가 모두 빨강(옛 시험으로는 1차 Q 의 14개가 살아남았고 새 시험 31개 중 10개가 옛 실행기에서 빨강). 규칙 시험 19개 모듈을 실행기의 부분 실행으로 돌려 831개 통과. 1차 독립 확인의 필수 둘(문장: 되돌릴 곳 다섯·시간 이득 범위)과 시험 구멍 둘(자식이 모두 통과한 실행의 종료 코드·모으는 범위 기본값)을 모두 닫았다.
- **문서**: 명령 표·도구 표·쓰기 길 문장 한 줄씩과 결함 D-456–D-458·D-476–D-480 — 시간 이득은 '시험 시간 범위' 로 적었다(진짜 CI 시제품 5회: 3.10 칸 단위 테스트 126–256초·3.12 칸 124–235초, 같은 날 직렬 중앙 347초·437초).

### 검증 증거
- 진짜 GitHub 러너(리눅스 4 vCPU, 파이썬 3.10.22·3.12.16): 시제품이 5번 모두 초록(`docs/analysis/2026-11-24_ci-timing.md`). 이 병합 가지의 검사는 병합 부탁 글에 적는다.
- 구현자(재작업 뒤): 실행기 시험 108개가 3.12·3.10 에서 통과, 저장소 전체 `--plan-only` 가 10,571개를 모아 모듈 건너뜀·알 수 없는 시험 없음, 최종 파일로 3.12 전체 3회·3.10 전체 1회 통과, 검증기 오류 0·경고 3.
- 독립 확인: 1차(머리 6895c47) 안전 S fix_required(필수 2 — 문장·권고 4·참고 8)·시험 Q(필수 2 — 시험 구멍·권고 9)를 재작업으로 닫았고, 2차(머리 49c38a4): 2차(머리 49c38a4) 안전 S **pass**(필수 0·권고 3·참고 7)·시험 Q **pass**(필수 0·권고 2·참고 7) — 권고: 실행기에 자체 시간 제한이 없음(칸 제한 600초에 걸리면 조용한 취소 — 알려진 한계로 적음)·합친 나무에서 가중치 표에 없는 시험 모듈 열 개(이 병합 가지에서 여덟 개를 더하고 AI 병합 정책 모듈 둘은 이름 글자를 막는 시험 때문에 중앙값을 받음)·진행 줄의 간격·이름 모양을 지키는 시험 틈(로그 모양일 뿐 안전 속성 아님, 후속)·낡은 문구(실행기 1행 설명·결함 D-456 상태·재측정 자리표시자)는 이 병합 가지에서 정정
- 합친 나무: 제가 [M121] 병합 뒤 새 main 위에서 실행기 시험 108개와 그 밖의 관련 시험(쓰기 길 허용 목록·단위 테스트 줄 단언·실제 저장소 도우미·송신 규칙·문서·의존성 고정·병합 알림·접수 대조) 9개 모듈 653개를 돌려 모두 통과했고(건너뜀 1·접속 시도 0건) 검증기는 오류 0·경고 3이며, 실행기 `--plan-only` 는 모듈 211개·시험 10,959개가 정확히 한 묶음에 한 번씩 들어갔다(가중치 표 밖 모듈 5개는 중앙값). 검사(CI)는 병합 부탁 글에 적는다.

### 남은 이슈 / 다음 AI 주의
- **알려진 차이 둘(안전한 방향, 거짓 경보)**: `setUpClass`/`setUpModule` 에서 `SkipTest` 를 던지는 클래스와 줄바꿈 없는 글이 시험 줄 앞에 붙는 경우는 옛 직렬 흐름은 초록이고 실행기는 빨강이다. 오늘 저장소에는 둘 다 없고 문제 글이 이유를 말한다(`DESIGN` §2-5·§11 에 기록).
- 묶음 출력은 그 묶음이 끝난 뒤 번호 순서로 나오므로 로그는 묶음 단위다(맨 끝 요약과 실패 목록에서 찾는다). 새 시험 일부(`FlushTest`·`PipeHeldOpenTest`·`CleanupTest`·`ExitCodeTest`)는 진짜 파이프·손자 프로세스·신호를 쓰고 리눅스에서 이 병합 가지의 검사가 처음 돌린다. 시간을 재는 시험 24개 모듈이 병렬에서 흔들리는지는 첫 검사들에서 지켜본다.
- 가중치 표(`tests/unit_test_weights.json`)는 이 PC 에서 잰 값에서 어림했다 — 병합 뒤 진짜 로그의 묶음별 시간으로 다듬는 작은 후속이 있다. 병합 뒤 임시 가지 `NO-MERGE-ci2-proto` 와 작업 폴더는 지운다.

---

## [2026-11-24] Claude – BFIX1: 2차 독립 감사 지적 중 AI 가 직접 고칠 수 있는 것 — 운영자 답 접수 코멘트가 고쳐지면 승인으로 읽지 않기(ack_edited)·병합 부탁 알림에 '검사 정의가 바뀐 PR' 표시와 머리 커밋 7자리·닫힌 쪽 워크플로 줄 시험·정지 안내 문서 정정·연습 실행 스위치 켜짐 값 한 집합 (T2, 결함 D-466–D-473)

**작업자**: Claude (구현자 하위 에이전트 한 명이 WIP 커밋 다섯으로 구현했고, 독립 확인은 구현자와 다른 AI 둘(안전 렌즈 S·시험 렌즈 Q)이 했다. 병합 가지는 총괄이 한 커밋으로 합쳤다)
**대상**: `scripts/github_status.py`(읽기 도구의 접수 대조 새 상태 `ack_edited`)·`pipeline/auto_notice.py`(병합 부탁 알림 판정: 변경 파일 읽기·검사 정의 변경 표시·머리 커밋 7자리·글자 수 예산)·`generator.py`·`pipeline/run.py`·`pipeline/draft_flow.py`(연습 실행·이미지 교체 스위치 켜짐 값을 `pipeline/pause.py` 의 `ON_VALUES` 한 집합으로), 시험 새 모듈 셋(`tests/test_fail_closed_workflow_lines.py`·`tests/test_pause_docs_accuracy.py`·`tests/test_dry_run_values.py`)과 바뀐 기존 시험(`tests/test_auto_notice.py`·`tests/test_github_status_ack_check.py` 등 — 강화만), 문서(`docs/SECURITY_GUARDRAILS.md`·`docs/AGENT_RUNBOOK.md`·`docs/ACTIONS_GUIDE.md`·`docs/PUBLISH_PATHS.md`·`docs/ARCHITECTURE.md`·`docs/DEFECT_REGISTER.md`·`인수인계/운영자_요청함_사용법.md`·요청함 README 등)
**등급**: T2 — 제품 코드와 시험·문서. `.github/`·검증기 `scripts/validate_repo.py`·레지스트리 값·`AGENTS.md`·`pipeline/auto_notice.json`·광고 표면·의존성·시크릿은 한 글자도 바꾸지 않았고, 병합 부탁 알림은 켜짐 상태가 꺼짐 그대로라 병합 직후 동작은 같다.
**목적**: 11-24 2차 독립 감사(BA·BP)가 지적한 것 중 운영자 승인 없이 AI 가 고칠 수 있는 항목을 닫는다. 운영자의 승인 답은 접수 코멘트와 대조해 읽는데 그 코멘트가 나중에 고쳐질 수 있는 틈, 병합 부탁 알림이 '검사가 초록' 이라고만 알려 검사 정의 자체를 바꾼 PR 도 같은 초록으로 보이는 틈, 정지·킬 스위치 안내 문서가 코드의 사실과 어긋난 곳을 바로잡는다.

### 변경 사항
- **접수 코멘트 편집 감지(BA R1, D-466)**: 접수 코멘트의 `updated_at` 이 `created_at` 과 다르거나 없거나 글이 아니면 새 상태 `ack_edited`(승인 아님 — 번호 있는 확인 요청으로 다시 묻는다)로 읽는다. 판정 순서는 소유자 아님 → 접수 없음 → `ack_edited` → 읽을 수 없음 → 같음·다름. 기계 줄 `접수대조=ack_edited`·경고 줄·JSON 상태 이름을 더했고 `kst()` 가 범위 밖 시각에도 죽지 않게 했다.
- **병합 부탁 알림의 '검사 정의 변경' 표시와 머리 커밋(BA R2·N6, D-467)**: 병합 부탁 판정이 PR 변경 파일을 읽어(병합완료 확인과 같은 읽기 전용 `GET /pulls/{n}/files`, 100개씩 3쪽, 3쪽이 가득 차면 4쪽을 봐 더 있으면 알리지 않음) `.github/`·`tests/`·`scripts/validate_repo.py`·`AGENTS.md`·`docs/SECURITY_GUARDRAILS.md` 가 있으면 `검사: 초록` 다음 줄에 '검사 정의가 바뀐 PR — 초록은 스스로 증명한 값입니다' 를 싣고, 모든 병합 부탁에 '머리 커밋 7자리 — 병합 전에 PR 화면의 해시와 같은지 보세요' 를 싣는다(이름 바꾼 파일은 옛 이름도 센다). 알림 글자 수 예산(800자)은 새 줄 자리를 고정해 지킨다.
- **닫힌 쪽 워크플로 줄 시험(BP R3, D-468)**: 새 시험이 `watchdog.yml` 의 정지 변수 전달 줄과 `chanceblog.yml`·`chance-shadow.yml` 의 '콘텐츠 출처 확인' 단계의 실패 시 닫힘 모양(`set -euo pipefail`·`||` 없음·`continue-on-error` 없음)을 글자 그대로 못박는다. 워크플로 파일은 안 고쳤다.
- **정지·킬 스위치 안내 정정(BP N1·N2·N3·N5, BA N9, D-469–D-472)**: `mode: off` 는 Blogger·네이버·티스토리에만 맞고 Chance 는 `PIPELINE_PAUSE` 만 멈춤 수단이라는 점, 멈추려면 `true` 이고 `off` 는 재개라는 점, 모르는 최상위 키가 실행도 멈추는 점, 네이버·티스토리 초안 패키지 워크플로의 정지 변수, 정지 알림 이슈를 `true` 로 고쳐도 자동으로 닫히지 않는다는 점을 문서에 바로잡고 코드 사실을 읽는 시험(13개)으로 지킨다.
- **연습 실행 스위치 켜짐 값(BP N4, D-473)**: `generator.py` 의 `DRY_RUN` 읽기·`pipeline/run.py` 의 `_TRUE`·`pipeline/draft_flow.py` 의 `truthy` 가 `pause.ON_VALUES`(1·true·yes·on) 한 집합을 쓴다 — `DRY_RUN=on` 이 연습으로 읽혀 글을 안 올리는 쪽으로만 달라진다. 쓰는 쪽 스위치 `FIX_IMAGES`(기존 글의 이미지를 직접 커밋으로 바꿈)는 옛 켜짐 값(1·true·yes)을 그대로 둔다(독립 안전 검증 S 의 지적으로 `_flag` 에 켜짐 값 집합 인자를 더함) — 쓰기 방향 스위치는 넓히지 않았고 새 게시 길은 열리지 않는다.

### 검증 증거
- 구현자: 손댄 시험 모듈 7개가 3.12(PyYAML)·3.10 에서 305 → 377개, PyYAML 없는 3.12 에서 215 → 283개 통과, 영향 모듈 82개의 시험 4,069개 통과(실패·오류 0), 변이 101개를 모두 시험이 잡음(처음 놓친 둘은 시험을 보강해 잡음, 원복 sha256 같음), 검증기 오류 0·경고 3. 못 끝낸 큰 모듈(`test_validate_repo`·`test_guardrails_precheck`·`test_auto_pr_workflow` 등 열 개)은 이 PC 포화로 못 돌렸고 검사(CI) 와 독립 확인이 맡았다.
- 독립 확인(구현 머리 0fc74fb 기준): 안전 렌즈 S **pass**(필수 0·권고 4·참고 8)·시험 렌즈 Q **pass**(필수 0·권고 2·참고 8; 시험 id 사라진 것은 의도한 이름 바뀜 하나뿐·바꾼 기존 시험에서 약해진 단언 0·새 변이 80개 중 76개 잡힘·문서를 읽는 28개 모듈 통과). 권고는 구현자의 WIP 6(머리 9b22e3d, 15개 파일 +100/−24)으로 반영했다 — 롤백 표 한 줄에 'Chance 는 제외'·`FIX_IMAGES` 는 옛 켜짐 값 유지·'요청 도구가 표기를 자동으로 안 붙인다' 를 운영자 문서에 정직하게·JSON 의 `ack_edited` 에서 ack=None·변경 파일이 0건이면 알림 건너뜀·`test_operator_loop_docs` 의 AGENTS.md 못박기 두 줄 삭제. WIP 6 의 코드 세 곳(`generator.py`·`pipeline/auto_notice.py`·`scripts/github_status.py`)은 총괄이 직접 읽어 요청한 대로임을 확인했다.
- 합친 나무: 제가 [M120] 병합 뒤 새 main 위에서 바뀐 시험 모듈과 문서를 읽는 시험, 방금 병합된 의존성 고정 시험 모듈까지 11개 모듈 769개를 돌려 모두 통과했고(접속 시도 0건) 검증기는 오류 0·경고 3입니다. 검사(CI)는 병합 부탁 글에 적는다.

### 남은 이슈 / 다음 AI 주의
- 병합 부탁 알림 코드는 켜짐 상태가 꺼짐이라 이 병합으로 알림이 달라지지 않는다. 켜는 날의 첫 관측에서 요약의 세 번째 확인 줄과 새 두 줄(검사 정의 변경·머리 커밋)을 볼 것. 접수 코멘트에 이모지 반응이 달리면 `updated_at` 이 바뀌어 정상 승인도 `ack_edited` 로 읽을 수 있는데 안전한 쪽이며 실제 응답으로 첫 관측이 필요하다.
- 이 병합은 `tests/` 와 `docs/SECURITY_GUARDRAILS.md` 를 바꾸므로 새 규칙으로는 '검사 정의가 바뀐 PR' 이다. 병합 요청 글의 `verify` 칸에 그 표시와 머리 커밋 7자리를 쓴다.
- 이 갈래 밖의 T3 제안(검증기 사각·환경 시크릿·`cancel-in-progress` main 제외·`blogger-ko.yml` 머리 주석 등)은 묶어 따로 확인 요청으로 올린다. `[Watchdog]` 이슈를 AI 가 닫는 수단은 정하지 않았다(런북 J2 4번이 이슈 쓰기를 금지).

---

## [2026-11-24] Claude – AP7I: 의존성 설치 버전 묶기 구현(확인 034 ① 승인) — 파이썬별 constraints 파일 둘·설치 줄 10곳의 -c·검증기 새 규칙 DEP-3·시험 105개·문서 (T3, 결함 D-461–D-465·D-481–D-484)

**작업자**: Claude (구현자 하위 에이전트가 WIP 커밋 여섯으로 구현하고, 독립 확인 둘(안전 S·시험 Q)의 권고를 새 구현자가 WIP 커밋 열한 개(7–17)로 반영했다. 독립 확인은 구현자와 다른 AI 둘(안전 렌즈 S·시험 렌즈 Q)이 했고 재작업분(델타)도 같은 두 렌즈가 다시 확인했다. 병합 가지는 총괄이 한 커밋으로 합쳤고 안전 장치 문서 네 곳의 문장은 총괄이 맞췄다)
**대상**: 새 파일 `constraints-py310.txt`(버전 줄 37)·`constraints-py312.txt`(버전 줄 36), 워크플로 열 파일의 설치 줄(`.github/workflows/` 의 `blogger.yml`·`naver.yml`·`tistory.yml`·`issue-edit.yml`·`pr-scope-check.yml`·`sync-issue-form.yml`·`chanceblog.yml`·`chance-fix-images.yml`·`chance-shadow.yml`·`guardrails.yml` — 설치 줄과 guardrails 의 환경 변수 한 칸만), `scripts/validate_repo.py`(새 규칙 DEP-3·DEP-1 따옴표 한 줄), 새 시험 `tests/test_dependency_constraints.py`·바꾼 기존 시험 `tests/test_package_workflows.py`·`tests/test_site_cleanup.py`, 문서 `docs/DEPENDENCY_PINNING.md`(새)·`docs/ENGINEERING_GUIDE.md` R4 한 줄·`docs/DEFECT_REGISTER.md`·`docs/SECURITY_GUARDRAILS.md`·`docs/ARCHITECTURE.md`
**등급**: T3 — `.github/workflows/` 와 검증기를 건드린다(확인 034 보기 ① 승인 범위: 변경안 A 한 건과 병합 전 임시 가지 검증 한 번 — 운영자 이슈 #258, 2026-11-24). 요구 파일 셋(`requirements-dev.txt`·`requirements-edits.txt`·`requirements-pipeline.txt`)은 한 글자도 바꾸지 않았고(blob 해시 같음) 워크플로의 권한·시크릿·트리거·`if`·`uses`·다른 줄도 그대로다.
**목적**: 운영자 11-24 채팅 지시(AP7)에 따라 요구 파일의 범위 지정은 유지하고, 격리 환경에서 범위 그대로 설치해 전체 시험(10,463개)을 통과한 실제 버전만 파이썬별 constraints 파일로 묶는다. 같은 범위 안에서도 예약 실행이 어느 날 갑자기 다른 버전을 받는 일을 막고, 파이썬 3.10 과 3.12 가 이미 서로 다른 google-genai(2.33.0·2.34.0)를 푸는 사실을 코드에 못박는다.

### 변경 사항
- **constraints 파일 둘**: `이름==버전` 줄만(주석 네 줄 + 버전 줄). 버전 줄은 총괄이 11-24 격리 설치로 얻고 GitHub 리눅스 러너(파이썬 3.10.22·3.12.16)에서 같은 버전으로 설치됨을 임시 가지에서 확인한 목록과 순서까지 같다. 쓰는 법은 `pip install -c constraints-py312.txt -r requirements-….txt`.
- **설치 줄 열 곳**: 요구 파일을 설치하는 줄과 인라인 `google-genai` 설치 줄에 그 파이썬용 `-c` 만 더했다(3.12: blogger·naver·tistory·issue-edit·pr-scope-check·sync-issue-form, 3.10: chanceblog·chance-fix-images·chance-shadow, 3.10·3.12 매트릭스: guardrails 는 단계 환경 변수 `CONSTRAINTS` 의 식으로 번호를 고르고 `run:` 안에는 식을 끼우지 않는다). 새 `-c` 조각만 되돌리면 YAML 이 기준과 같다는 것을 구현자가 확인했다.
- **검증기 새 규칙 DEP-3(오류)**: 워크플로의 모든 `pip install` 줄이 요구 파일·패키지를 설치하면서 그 단계의 파이썬 번호에 맞는 `-c` 를 갖는지, constraints 파일이 `이름==버전` 한 줄씩이고 이름이 중복되지 않는지, 요구 파일의 모든 직접 요구가 목록에 있고 버전이 요구 범위(PEP 440 비교를 직접 구현) 안인지 본다. 읽지 못하는 모양은 통과가 아니라 오류다. DEP-1(경고)은 따옴표 친 `"$CONSTRAINTS"` 를 범위 없는 패키지로 읽어 경고가 3 → 4 가 되는 것을 막으려 바깥 따옴표를 벗기고 읽는 한 줄만 고쳤다(따옴표 친 진짜 패키지 이름은 여전히 경고).
- **시험**: 새 모듈 `tests/test_dependency_constraints.py` 105개(구현자 104개 + 병합 가지에서 총괄이 더한 안전 장치 문서 문장 시험 1개: 데이터·실제 저장소·워크플로 설치 줄·DEP-3 변이·DEP-1 따옴표·갱신 절차 문서). 기존 시험 둘은 강화만: `test_package_workflows`(네이버·티스토리 설치 단계 단언을 부분 글에서 새 줄 전체로), `test_site_cleanup`(맨 위 파일 분류 시험이 새 파일 둘을 '일부러 그대로 여는 정적 파일'로 받도록 허용 목록에 이름 두 개 — 단언은 한 줄도 안 바뀜).
- **문서**: `docs/DEPENDENCY_PINNING.md`(새 — 만드는 법·갱신 절차(월 1회와 보안 공지 때, 외부 접속은 번호 있는 확인 뒤)·검증 방법), `docs/ENGINEERING_GUIDE.md` R4 한 줄, 결함 D-461–D-465 다섯 행. 총괄이 병합 가지에서 맞춘 곳: `docs/SECURITY_GUARDRAILS.md` G-A5 행과 6장 규칙 매핑표의 DEP-3 행, `docs/DEFECT_REGISTER.md` D-10 행(요구 파일 정확 버전은 constraints 로 묶음 — 상태 '해결'), `docs/ARCHITECTURE.md` 의 정적 공개 예외 문장.

### 검증 증거
- 구현자(1차): 새 모듈 77개 3.12(PyYAML)·3.10 통과, 건드린 파일을 글자 그대로 읽는 117개 모듈을 3.12(PyYAML)에서 돌려 시험 6,375개 중 1건이 빨강이었고(병합 정책 모듈의 이름을 정책 파일 밖에서 부르지 못하게 지키는 기존 시험 — 새 시험 한 개를 빼서 고침) 고친 뒤 통과, 핵심 24개 모듈 3.10 통과(1,071개), 검증기 오류 0·경고 3(PyYAML 없는 이 PC 시스템 3.12 는 수정 전과 같은 4). 새 시험은 고치기 전 사본에서 모두 빨강. 코드 변이 29개·데이터 변이 29개가 모두 잡히고, 무작위 입력 6만 개(셸 줄 조각·따옴표·백슬래시·NUL·BOM 등)에서 예외 0.
- 독립 확인 1차(병합 가지 f2f9174 기준): 안전 렌즈 S pass(필수 0·권고 4·참고 8)·시험 렌즈 Q pass(필수 0·권고 4·참고 14). 권고는 재작업(WIP 7–17)으로 모두 닫았다 — pip 하위 명령 읽기의 틈(값을 받는 전역 옵션의 값이 하위 명령 낱말이면 `-c` 없는 설치를 놓침·붙여 쓴 `-mpip`·옵션 줄임말, D-481)·숨은 설치 읽기와 앞머리 대입 건너뛰기를 제곱 시간에서 선형 시간으로(D-482)·한계 문단(D-483)·시험 공백 여덟(D-484)·D-461 정정. 재작업 뒤 새 모듈 104개가 3.12(PyYAML)·3.10·PyYAML 없는 3.12 에서 통과(PyYAML 없는 쪽은 워크플로를 읽는 36개 건너뜀)하고, 변이 121개 중 118개가 잡혔다(남은 둘은 동치와 의도된 정상 갱신). 새 규칙은 더하지 않았다(색인 옵션 거절은 승인 밖이라 후속 T3 제안). **재작업분의 독립 확인(구현 머리 4133d81 기준 델타)**: 안전 S pass(필수 0·권고 2·참고 8) — 권고 W1(pip 의 `--log` 별칭 `--log-file`·`--local-log` 를 값 옵션으로 못 읽어 `-c` 없는 설치가 통과)은 WIP 17 로 닫았고(진짜 pip 파서에서 값 옵션을 읽어 견주는 시험 추가), 권고 W2(낱말 하나가 아주 긴 줄에서 표준 shlex 가 제곱 시간 — 이번 델타가 만든 것이 아님, 96만 자에 CPU 17–22초라 10분 제한 안)는 알려 둔 한계다 — 시험 Q pass(필수 0·권고 3·참고 6) — 시험 틈 셋(겹치는 줄임말 판정·숨은 설치 오류 문구의 `_shown`·`pip3.12 install`·`python -m pip3`·`pip download` 모양)은 후속 작은 시험 보강으로 둔다.
- 리눅스 러너(총괄, 임시 가지 한 번 — 점검 뒤 가지 삭제): 같은 줄로 파이썬 3.10.22·3.12.16 에서 요구 파일 셋과 인라인 설치가 모두 설치되고 설치 버전이 목록과 같으며 `pip check` 통과, 접속 없는 SDK 호출 모양 점검 통과(`audit6/improve/ap7/linux_check_result.md`). 이 병합 가지의 검사(CI)가 새 설치 줄과 `actionlint` 를 처음으로 실제 러너에서 돌린다.
- 독립 확인과 합친 나무 확인 결과는 이 병합의 병합 요청 글에 적는다.

### 남은 이슈 / 다음 AI 주의
- **새 루트 파일 둘이 사이트에 정적 파일로 공개된다**(공개 저장소에 이미 있는 패키지 이름·버전뿐). `_config.yml` 은 광고 표면이라 이 변경에서 만지지 않고 `tests/test_site_cleanup.py` 의 허용 목록에 적었다. 사이트에서 빼려면 별도 T3 가 필요하다(`_config.yml` exclude 와 병합 정책의 SITE_INTERNAL_ENTRIES 와 시험 상수 이동). `.github/CODEOWNERS` 에도 `/requirements*.txt` 만 있고 constraints 는 없다(한 줄, 별도 T3).
- `requirements-pipeline.txt` 3행 주석('파이썬 3.10/3.12 모두에서 같은 버전으로 풀리는 것을 확인함')은 이번 실측(3.10 은 google-genai 2.33.0, 3.12 는 2.34.0)과 어긋난 옛 문장이다 — 요구 파일 불변 지시라 고치지 않았다(병합 뒤 별도 변경).
- `actionlint-py==1.7.12.25` 와 `pip install --upgrade pip` 는 이번 묶음 밖이다(확인 032 #9 와 함께 다룬다). pip 는 요구·제약 파일을 시스템 인코딩으로 읽으므로 한글 윈도에서 로컬로 `-c` 를 쓸 때는 `PYTHONUTF8=1` 을 둔다(리눅스 러너는 영향 없음).
- 다른 갈래가 요구 파일에 패키지를 더하거나 워크플로에 `pip install` 을 더하면 DEP-3 이 오류를 낸다 — 두 constraints 목록에도 더하고 `-c` 를 붙인다(`docs/DEPENDENCY_PINNING.md`). `pr-scope-check.yml`·`issue-edit.yml` 은 기본 가지를 체크아웃해 설치하므로 constraints 파일이 main 에 들어간 뒤에야 맞는다(이 병합이 들어가는 순간부터).

---

## [2026-11-24] Claude – AP11 보고: 검사(CI) 속도 측정 6회 기록과 병렬 시험 실행기 변경안의 근거, 확인 035 ③('프로그램 완성' = 앱 v1.0 까지) 문서 반영 (T0 — 문서만)

**작업자**: Claude (총괄이 직접 — 문서만이라 구현 하위 에이전트 없음)
**대상**: `docs/analysis/2026-11-24_ci-timing.md`(새 — 측정 보고)·`docs/AGENT_RUNBOOK.md`(8-2 3번 문장과 8-3 표의 '완료' 행)·`인수인계/작업내용.md`(§0 목록 247행·56번 행·새 57번 행·45번 행의 AP11 문장)
**등급**: T0 — 문서만. `.github/`·검증기·시험·제품 코드·레지스트리 값·광고 표면·의존성은 0줄이다.
**목적**: 운영자가 11-24 채팅으로 승인한 측정 6회(확인 015 AP11)를 끝내고 칸별 기록과 분석을 저장소에 남긴다(파이썬 버전·의존성 설치 시간·캐시 적중·시험 시간·전체 시간·제한 여부·러너 지연·제한까지 남은 여유). 아울러 확인 035(운영자 이슈 #263, 11-24 18:17)에서 정한 '프로그램 완성 = 앱 v1.0 까지(정식 설치 파일 포함)' 를 규칙 문서와 작업내용에 옮긴다.

### 변경 사항
- **새 문서 `docs/analysis/2026-11-24_ci-timing.md`**: 직렬 측정 20칸 표(변경 없는 가지 12칸·진단 가지 8칸)와 파이썬별 요약(진단 포함 단위 테스트 3.10 칸 304·413·567초, 3.12 칸 253·449.5·511초 — 최소·중앙·최대, 칸 시간의 중앙 96%), 러너 CPU 에 따른 차이(AMD EPYC 7763 약 530초 대 Intel Xeon 6975P-C 약 340초), 제한(600초)과 오늘 취소된 검사 세 건, 캐시·중복 설치는 이득 5초 안쪽, 병렬 시험 실행기 시제품의 진짜 검사 5회(3.10 칸 126–256초·3.12 칸 124–235초), 후보 비교(병렬 실행기·job 분리·제한 15분·캐시·느린 시험 분리)와 권고.
- **확인 035 ③ 반영**: `docs/AGENT_RUNBOOK.md` 8-2 3번과 8-3 표의 '완료' 행을 '정함(확인 035 ③)' 으로, `인수인계/작업내용.md` 의 '프로그램 완성' 판정 문장(247행·56번 행)을 정정하고 새 57번 행에 결정·범위를 적었다. 작업내용 45번 행의 AP11 문장은 '여섯 번 모두 마침 + 보고서 위치 + 확인 039' 로 갱신.

### 검증 증거
- 검증기(`python scripts/validate_repo.py`) 오류 0건·경고 3건 통과(경고 셋은 시작점 main 과 같음: DOC-1 WORKLOG 517행 깨진 링크 표기·LIQUID-1 인수인계 문서 둘). 규칙·문서를 읽는 시험 21개 모듈(`test_auto_pr_workflow` 는 문서를 읽는 `DocumentedBehaviorTest` 만 — 나머지 클래스는 셸 단계를 도는 느린 시험이라 합친 나무의 검사(CI)에 맡김)를 접속 차단 러너에서 돌려 1,215개 중 통과 1,214·건너뜀 1·실패 0·접속 시도 0건(합친 나무의 변경은 `WORKLOG.md` 한 항목뿐이라 같은 결과로 봄). 합친 가지에서 검증기를 한 번 더 돌려 오류 0건 통과

### 남은 이슈 / 다음 AI 주의
- 병렬 시험 실행기(확인 039, R-506)는 운영자 답을 기다린다. 승인되면 구현자 재작업(독립 검증 지적 반영)을 끝내고 안전·시험 검증을 다시 받은 뒤 병합 부탁(T3)을 낸다.
- 임시 측정 가지(`NO-MERGE-ci-measure-1…6`·`NO-MERGE-ci-probe`·`NO-MERGE-ci2-proto`·`NO-MERGE-ap7i-ci`)와 작업 폴더는 이 보고서가 병합된 뒤에 지운다(운영자 지시: 측정 완료와 보고서 작성 뒤 정리).
- 앱 v1.0 프로그램의 승인·결정 기록은 확인 036–038(R-501·R-503·R-504)에 있다.

---

## [2026-11-24] Claude – CI1: 검사(CI) 단위 테스트 시간 줄이기 — 시험마다 되풀이하던 같은 계산 여섯 곳을 한 번만 하게(시험 코드·시험 도우미만, 시험 수·단언·무작위 표본 수·시드 그대로) (T1, 결함 D-446)

**작업자**: Claude (구현자 하위 에이전트 한 명이 WIP 커밋 다섯으로 구현했고, 독립 확인은 구현자와 다른 AI 둘(안전 렌즈 S·시험 렌즈 Q)이 했다. 독립 확인이 지적한 권고를 반영한 후속 커밋(WIP 5)은 총괄이 바뀐 일곱 파일을 직접 읽고 합친 나무에서 다시 돌려 확인했다. 병합 가지는 총괄이 한 커밋으로 합쳤다)
**대상**: `tests/` 의 시험 코드·시험 도우미 14개와 문서 둘 — 새 도우미 `tests/real_repo_helpers.py`(진짜 저장소 검증기 결과 나눠 쓰기)·새 시험 `tests/test_real_repo_helpers.py`·`tests/test_shared_loads.py`, 바꾼 `tests/ai_flow_scan.py`·`tests/blogger_workflow_helpers.py`·`tests/test_ai_flow.py`·`tests/test_ai_flow_docs.py`·`tests/test_package_registry.py`·`tests/test_space_gate.py`·`tests/test_telegram_inbox_workflow.py`·`tests/test_validate_repo.py`·`tests/test_validate_repo_wf_hardening.py`·`tests/test_workflow_names.py`·`tests/test_workflow_run_rule.py`, 문서는 `docs/ENGINEERING_GUIDE.md` 한 문단과 `docs/DEFECT_REGISTER.md` D-446 한 행
**등급**: T1 — 시험 코드와 문서만. 제품 코드(`pipeline/`·`scripts/`·`generator.py` 등)·검증기·`.github/`·레지스트리 값·광고 표면·의존성은 0줄이다.
**목적**: 검사(CI)의 파이썬 단위 테스트가 job 제한(10분)에 늘 아슬아슬했다(진짜 CI 3.10 칸 시험 본문 합계 약 556초, [M114] 첫 검사는 3.10 칸이 제한에 걸려 취소됐다). 시험을 지우거나 조용히 건너뛰지 않고(운영자 11-24 채팅 방향), 같은 입력의 같은 계산을 시험마다 되풀이하던 곳을 한 번만 하게 해 시간을 줄인다.

### 변경 사항
- **진짜 저장소에 검증기 전체를 돌리는 시험 넷**(`test_package_registry`·`test_telegram_inbox_workflow`·`test_validate_repo`·`test_validate_repo_wf_hardening`): 같은 트리·같은 인자로 각자 돌리던 검증기를 `run_checks_once` 가 프로세스 안에서 한 번만 계산해 나눈다. 열쇠는 (경로, 기준 커밋, 검증기 상태, 트리 지문)이고 트리 지문은 검증기가 보는 파일 약 700개의 **내용 해시**다(크기·수정 시각만 보면 같은 시각 눈금 안의 제자리 수정을 놓칠 수 있어 독립 확인 권고로 바꿨다). 실제 기준 커밋을 주는 호출은 나누지 않고 매번 계산한다. 받는 쪽이 고쳐도 새지 않도록 Finding 의 새 복사본을 준다.
- **AI 흐름 스캐너 시험**(`ai_flow_scan`·`test_ai_flow`): 호출 풀이 `_resolve` 가 분석 시간의 65% 였다 — 모듈 집합을 분석마다 한 번만 세고 같은 호출 글은 한 번만 푼다(읽기 전용 메모), 같은 소스는 분석을 한 번만 만들어 나눠 쓰고(`analysis_for`, 열쇠는 소스 전체 내용), 구문 트리를 캐시에 쥐고 있어 쓰레기 수거가 시험마다 수백 개를 훑던 것을 버렸다. 다른 소스로 만든 분석을 넘기면 `ValueError` 로 거절한다.
- **변이 목록 시험**(`test_workflow_run_rule`·`test_merge_notice_workflows`): 같은 변이를 되풀이해 YAML 로 다시 쓰던 `dump`(호출 1,566번 가운데 서로 다른 구조는 519개)와 같은 진짜 파일을 69번 읽던 `real_data` 를 한 번만 하게 했다. 나눠 쓴 글이 새로 쓴 글과 같은지는 표본(20개마다 하나)에서 **변이 목록 전수**(두 워크플로 파일 × 목록 + 원본 = 430개)로 바꿔 대조한다.
- **Blogger 워크플로 읽기**(`blogger_workflow_helpers`·`test_workflow_names` 의 `load_shared`)와 **가상 글 조립**(`test_space_gate`): 꺼내 보기만 하는 계산 도우미가 조합마다(수백 번) 워크플로 파일을 다시 읽어 파싱하던 것, 같은 고정 시드의 글을 두 시험 모듈이 각자 조립하던 것을 한 번만 하게 했다.
- **문서**: `docs/ENGINEERING_GUIDE.md` 시험 작성 규칙에 7번(느린 시험을 만들지 않는다 — 같은 계산을 되풀이하지 말고 나눠 쓴다: 열쇠는 입력 내용 전체·받는 쪽이 고쳐도 새지 않게 복사본·임시 사본에는 쓰지 않음) 한 문단, `docs/DEFECT_REGISTER.md` 결함 D-446(정보) 한 행 — 원인 다섯 곳과 방법·못 줄인 부분·제품 쪽 제안.
- 시험 수 그대로: 시험 id 10,463개 → 10,491개, **사라지거나 이름이 바뀐 id 0**, 더해진 28개는 모두 새 도우미·열쇠 시험이다. 건너뜀 표시를 더한 곳은 새 모듈 `test_shared_loads` 의 PyYAML 없음 가드 하나뿐이다(CI 에는 PyYAML 이 항상 있어 실행된다). 단언·무작위 표본 수·시드·허용 범위는 줄이지 않았다.

### 검증 증거
- 구현자: 바뀐 모듈 열 묶음 3.12(PyYAML 있음) 229개 통과·3.12(PyYAML 없음) 153개(통과 79·건너뜀 74 = 새 모듈 6 + 기존 68)·3.10 229개 통과, 접속 시도 0건, 검증기 오류 0·경고 3(시작점과 같음). 같은 PC 에서 같은 시험을 전·후로 돌린 CPU 합 156.5초 → 93.5초(−40%), 진짜 CI 환산 절약 약 47초(3.10 칸 시험 본문 556초의 약 8.4%, 목표 25%에는 못 미침).
- 독립 확인(구현자와 다른 AI 둘, 머리 3e0c439): 안전 S **pass**(필수 0·권고 4·참고 7) — 지워진 시험 정의 0, 삭제된 39줄은 모두 '같은 단언을 나눠 쓰는 값으로 부르기', 나눠 쓰는 값이 새로 계산한 값과 같고 순서를 바꿔도 새지 않음. 시험 Q **pass**(필수 0·권고 3·참고 6) — id 목록 비교에서 사라진 id 0, 구현자가 못 돌린 변이 다섯을 기준 사본과 머리 양쪽에 넣어 빨개진 시험 집합이 다섯 쌍 모두 같음, 도우미를 망가뜨리는 변이 8개 중 6개를 새 시험이 잡고 2개(분석 메모 열쇠·검증기 결과 열쇠의 수정 시각)는 못 잡아 권고로 올림.
- 후속 WIP 5(권고 반영): 트리 지문 내용 해시·분석 열쇠 단언·메모 전수 대조·변이 목록 전수 비교·PyYAML 가드 좁힘·D-446 숫자 정정. 구현자가 새 변이 H8–H14 를 샌드박스에서 넣어 모두 빨강임을 확인했고, 총괄이 바뀐 일곱 파일(148줄 추가·28줄 삭제)을 직접 읽어 약해진 곳이 없음을 확인했다(시험을 더 강하게 한 변경뿐).
- 합친 나무(총괄): 바뀐 시험 모듈을 세 가지 파이썬 모양에서 다시 돌린 결과와 검증기 결과는 이 병합의 병합 요청 글에 적는다.

### 남은 이슈 / 다음 AI 주의
- 목표 25%에는 못 미친다. 남은 시간의 대부분은 제품 코드가 바닥이다(퍼징·Fact 검토·조립 시험이 `pipeline/fact_topics.py` 의 `blocked_in` 을 수십만 번 부름) — 같은 글에 같은 답을 주는 순수 함수라 메모를 씌우면 크게 준다(제품 코드 변경 T2 제안, 이 병합에는 없음).
- job 제한 상향이나 단위 테스트를 둘로 나누는 변경은 `.github/` 라 운영자 승인(T3)이며 이 병합이 아니라 측정 보고서와 함께 올리는 별도 변경안에서 다룬다(병렬 시험 실행기 시제품은 같은 코드에서 진짜 CI 3.10 칸 256초·3.12 칸 235초로 직렬(300–575초)보다 짧았다).
- 나눠 쓰는 값을 늘릴 때는 열쇠가 입력 내용 전체인지, 돌려주는 값이 복사본이거나 바뀌지 않는 값인지, 변이 사본·임시 사본에는 쓰지 않는지(`docs/ENGINEERING_GUIDE.md` 5장)를 지킨다.

---

## [2026-11-24] Claude – DOC3: 확인 015 미완료 AP10(텔레그램 수신 예약 시각)·AP7(요구 파일 정확 버전)의 운영자 결정(11-24 채팅)을 문서로 — 예약 지연을 알려진 운영 한계로 기록하고 급함별 경로를 구분, 요구 파일 방침 기록, M113 항목의 자리표시자 정정 (T0/T1 — 문서만)

**작업자**: Claude (구현자 하위 에이전트 한 명이 WIP 커밋 셋으로 구현했고, 독립 확인은 구현자와 다른 AI 한 명(사실 확인·안전·문서 시험 겸임)이 했다. 병합 가지는 총괄이 한 커밋으로 합쳤다)
**대상**: `docs/TELEGRAM_INBOX.md`(새 13장 '알려진 운영 한계 — 예약 지연(실측)')·`docs/ACTIONS_GUIDE.md`(105행·971행 '미관측'에 실측 덧붙임)·`인수인계/운영자_요청함_사용법.md`(운영자용 한 문단)·`docs/DEFECT_REGISTER.md`(D-453 행·D-10 상태 칸에 운영자 결정 덧붙임)·`docs/SECURITY_GUARDRAILS.md`(G-A5 행에 괄호 덧붙임)·`인수인계/작업내용.md`(확인 015 결정 표 행 끝 덧붙임), 그리고 총괄이 병합 가지에서 `WORKLOG.md` 의 M113 항목 검증 문구 자리표시자를 정정
**등급**: T0/T1 — 문서만. `.github/`·검증기·시험·제품 코드·레지스트리 값·광고 표면은 0줄. (`docs/SECURITY_GUARDRAILS.md`·`docs/ACTIONS_GUIDE.md` 는 병합 정책상 안전 장치 문서라 운영자 직접 병합 대상이다.)
**목적**: 운영자가 11-24 채팅으로 정한 확인 015 미완료 두 건을 문서에 남긴다 — AP10: 예약 시각을 바꾸는 실험은 하지 않고 측정 결과를 **알려진 운영 한계**로 기록하며 **긴급 알림은 이슈 직접 등록 경로, 정기 현황은 지연될 수 있는 예약 워크플로**로 구분한다. AP7: 요구 파일의 범위 지정은 유지하고 임의 최신 버전 고정을 하지 않으며, 격리 환경에서 범위 그대로 설치한 실제 버전 중 전체 시험을 통과한 것만 constraints 로 고정하는 별도 변경안을 제안(외부 조회는 별도 승인).

### 변경 사항
- **알려진 운영 한계(TELEGRAM_INBOX 13장)**: 텔레그램 수신 예약은 10분 식(`*/10 * * * *`)이지만 실측 간격은 중앙값 446.5분·평균 428분·최소 227분·최대 596분·90분위 544분(2026-11-15 08:07 UTC–11-21 21:05 UTC, 예약 실행 간격 22개) — GitHub 가 예약 실행을 대부분 건너뛰거나 늦춘다. **경로 구분표**: 긴급(승인·중단·바로 봐야 하는 말)은 GitHub 이슈 양식 직접 등록(이벤트로 즉시 접수·폰 알림)·정기 현황은 예약 워크플로(지연될 수 있고 접수일 뿐 승인이 아님 G-S10). 표의 워크플로 이름·트리거는 `.github/workflows` 의 실제 `on:` 로 대조했다.
- **ACTIONS_GUIDE·사용법**: '미관측' 두 곳에 실측값과 새 장 위치를 덧붙이고, 운영자용 안내 한 문단('급한 일은 GitHub 이슈 양식으로 직접')을 3-2 끝에 더했다.
- **결함 대장·가드레일 문서·작업내용**: D-453(정보) 한 행·D-10 상태 칸 끝과 G-A5 행에 AP7 운영자 결정(범위 유지·임의 고정 금지·격리 환경 실측·외부 조회는 별도 승인) 덧붙임, 작업내용 확인 015 행 끝에 AP10 종결·AP7 방침·AP11 진행 상태.
- **정정(총괄)**: `WORKLOG.md` M113 항목의 검증 문구 자리표시자(11-24 병합 가지를 만들 때 채우지 못한 칸)를 사실대로 — '시험이 멈추는 틈 하나를 지적받아 고친 뒤 pass(필수 0)'.

### 검증 증거
- 구현자: 검증기 오류 0·경고 3(3.12·3.10), 문서를 읽는 시험 모듈 12개 3.12 에서 통과(3.10 핵심 3개 통과).
- 독립 확인(구현자와 다른 AI): **pass**(필수 0·권고 3·참고 10) — 숫자(간격 22개·중앙값 446.5분 등)가 기준선 파일과 글자 그대로 같고, 경로 구분표의 워크플로 이름·트리거·주기를 실제 파일로 하나하나 대조해 오류 0, 운영자 결정 두 건을 그대로 옮겼으며 승인 규칙·잠금을 약하게 한 곳·개인 값·웹 주소 0. 권고 셋(문장 정밀도 — '글을 잃지는 않았지만' 단정·'고칠 수 없고' 단정·Chance 숫자의 기대 기준)은 같은 날 반영했고 D-453 의 같은 숫자 기준도 맞췄다.

### 남은 이슈 / 다음 AI 주의
- 작업내용 확인 015 행의 AP11 칸은 진행 상태(슬롯 3·4 끝, 5·6 은 20:00·21:30)이고 마지막 실행 뒤 총괄이 보고서와 별도 T3 변경안으로 갱신한다.
- 병합 가지는 다른 병합과 겹친 문서(DEFECT_REGISTER 표 끝·ACTIONS_GUIDE·SECURITY_GUARDRAILS·사용법)를 합쳤고 결함 번호 순서를 맞췄다(D-453 은 D-445 아래).

---

## [2026-11-24] Claude – BP3: 발행 안전 넷 — 잠금 규칙 L9·L10(재개 조건 3·4를 코드로)·쓰지 않는 Unsplash 키 거르기·한국어 프로필 정규식 값 묶기·오타로 걸린 발행 정지도 워치독이 알림 — 확인 032 ① 승인 #1–#4 (T3 — `.github/workflows` 두 파일·`pipeline/publish_lock.py`·프로필 JSON 값 셋·`scripts/watchdog.py` 와 시험·문서)

**작업자**: Claude (구현자 하위 에이전트 한 명이 WIP 커밋 일곱 개로 구현했고, 독립 확인은 구현자와 다른 AI 둘(안전 S·시험 Q)이 했다. 푸시·PR·병합 가지는 총괄이 한 커밋으로 합쳤다)
**대상**: `pipeline/publish_lock.py`(규칙 L9·L10)·`pipeline/registry.py`(주석 한 줄 — 잠금 규칙 범위가 L1–L10)·`.github/workflows/chanceblog.yml`·`chance-shadow.yml`(`UNSPLASH_ACCESS_KEY` 줄 한 줄씩)·`pipeline/profiles/blogger_ai_tools_ko.json`·`blogger_practical_ko.json`·`naver_life_tips_ko.json`(숫자 단위·이메일 정규식 값)·`scripts/watchdog.py`(알 수 없는 `PIPELINE_PAUSE` 값 알림 `PAUSE_UNKNOWN`), 새 시험 파일 넷(99개)과 바뀐 기존 시험 열세 파일, 문서 여섯, 결함 D-429–D-432
**등급**: T3 — `.github/workflows` 두 파일·잠금 규칙·프로필 값(운영자 승인 병합). 광고 표면·`ads.txt`·레지스트리 값(`pipeline/blogs.json`)·시크릿·권한·의존성은 바꾸지 않았다.
**목적**: 운영자 확인 032 ①(이슈 #254)이 승인한 '진행' 항목 중 1–4번 — ① 발행 정지를 풀 때 '품질 관문은 보류형·글감 방식은 사실 기반·국문 단독'을 코드가 지키게(재개 조건 3·4) ② 사실 기반 실행에 쓰지 않는 사진 키가 실려 가지 않게 ③ 프로필 정규식의 제곱 시간 틈(길이 한도의 두 배 미만 글에서도 6,400자에 5초대) 닫기 ④ 오타로 걸린 정지도 워치독이 알리게.

### 변경 사항
- **L9·L10(D-429)**: 켜는 순간 현재 레지스트리(quality_gate hold·content_source facts·languages ko)는 오류 0 — 값이 바뀌면 잠금이 막는다.
- **Unsplash 키(D-430)**: 두 워크플로의 키 줄이 글감 방식이 `feed` 일 때만 키를 싣고 아니면 빈 글(`GEMINI_API_KEY` 줄과 같은 식). `chance-fix-images.yml` 은 키를 쓰므로 그대로.
- **프로필 정규식(D-431)**: 이메일(로컬파트 64·도메인 63 상한과 앞 경계)·퍼센트(정수부 9)·가격(앞선 숫자 열 20)의 앞 경계를 정밀화해 같은 숫자 열 한가운데에서 다시 시작하는 제곱 시간을 닫았다(병적 입력 6,399자 0.02초 안, 점검 한 번 5.4초→0.02초). **승인안에서 달라진 한 곳**: 용량 패턴(`mg`·`mcg`·`μg`·`iu`)은 정수부 상한 9 를 두지 않고 앞 경계만 둔다 — 상한이 기존 `tests/test_quality_shadow.py` 시험 셋(숫자 열을 줄여도 안 줄여도 같은 규칙이 걸림)과 맞지 않았고, 앞 경계가 속도를 이미 지킨다(상한 없음은 옛 패턴과 같아지는 쪽이라 검사가 더 엄격하다). 그 시험 파일은 기준과 글자 그대로 같다.
- **워치독(D-432)**: 알 수 없는 `PIPELINE_PAUSE` 값은 점검을 이어 가며 공통 알림 `PAUSE_UNKNOWN`(심각) 한 건을 더한다 — 고정 문장(받은 값을 싣지 않음), 같은 제목의 이슈가 열려 있는 동안은 새로 만들지 않고 48시간에 한 번 이하. 알려진 켜짐 값(`1`·`true`·`yes`·`on`)은 그대로 조용하다.

### 검증 증거
- 구현자: 새 시험 99개(새 파일 넷)·고치기 전 코드에서 항목마다 빨강·변이 82개 모두 걸러짐(원복 sha256 같음)·세 환경(3.12+PyYAML·3.10·PyYAML 없음) 통과·검증기 오류 0·경고 3(시작점과 같음).
- 독립 확인 S(안전): pass(필수 0·권고 1·참고 12) — L9·L10 을 변칙 값 26·34가지로 직접 불러 모두 거절 확인, 키 표현식 진리표(14가지 출력×6가지 이벤트×비밀 유무) 중 키가 실리는 것은 feed 뿐, 프로필 정규식을 저장소 텍스트 672개·경계 합성표 28,584건·무작위 12만 문장×4패턴으로 옛 패턴과 대조해 설명 안 되는 차이 0(용량 패턴은 상한 없어도 선형: 길이 열 배에 10.4배), 워치독을 값 22가지로 직접 돌려 알 수 없음은 PAUSE_UNKNOWN 한 건뿐·값이 로그·요약·이슈 어디에도 없음, test_quality_shadow 는 기준과 diff 0. 권고(면제 취소 패턴 둘이 여전히 제곱)는 D-431 에 한정 문장으로 반영
- 독립 확인 Q(시험): pass(필수 0·권고 2·참고 6) — 새 시험 99개가 기준 코드에서 항목마다 빨강, 변이 80개 중 77개 잡음(놓친 3개는 워치독 보조 출력 — WIP 8 에서 시험에 못박아 모두 빨강), 시간 시험 3번 되풀이 안정, 세 파이썬 모양 통과, 바뀐 기존 시험 13개 assert 수 같거나 늘음
- 바꾼 기존 시험 13개는 약화·삭제 0 — 의미가 뒤집힌 넷(해제 점검표 문서 시험 둘·워치독 '정지로 읽음' 표시·확인 필요 모음 문서 낱말)은 새 동작을 따라갔고, 잠금 규칙·키 줄이 글자를 새로 담게 되어 허용 집합이 넓어진 둘(`test_generator_quality_gate`·`test_fact_structure`)은 연결 없음을 구문 트리로 못박는 단언을 더해 강화했다.

### 남은 이슈 / 다음 AI 주의
- **병합 전 운영자 확인**: 저장소 변수 `PIPELINE_PAUSE` 의 현재 값이 `true`·`1`·`yes`·`on` 이거나 비어 있는가(그 밖의 말이면 병합 뒤 첫 워치독이 오타 알림을 한 번 보낸다 — 오타를 잡은 것이다). AI 는 변수를 읽을 수 없다.
- **의미가 달라지는 입력**: 숫자 단위 패턴은 승인된 자릿수 상한(퍼센트 9·가격 20)을 넘는 숫자와 소수부 한가운데에서 다시 시작하는 꼴을 더는 잡지 않는다(저장소 글·문서·시험 입력 159개 파일에서는 옛·새 패턴의 매치가 한 곳도 다르지 않았다). 이메일은 로컬파트 65자 이상을 더는 잡지 않는다.
- **알려 둔 한계**: `body_safe_veto_patterns` 둘의 느린 패턴은 승인 밖이라 묶지 않았다(상담 구절이 든 긴 숫자 절에서만 닿는 낮은 위험 — 후속 T3 제안). 사람이 `PAUSE_UNKNOWN` 이슈를 닫아도 변수 값이 그대로면 다음 점검에 새로 만들어져 한 번 더 알린다.
- **절차 사고(공개함, 진행 현황 P116)**: 구현자의 시험 한 번이 접속 차단 러너 도입 전에 돌아 글감 사실 수집 경로(NOAA 공개 자료 읽기)로 가려다 중단됐다 — 실제 접속 여부는 기록이 없고 영향은 공개 자료 읽기 시도뿐(비밀·사진·쓰기 없음). 이후 모든 시험은 루프백만 허용하는 러너로 돌렸다.
- 결함 번호 D-429–D-432(BA3 는 D-437·D-438, PV1 은 D-445, DOC3 D-453, CI1 D-446).

---

## [2026-11-24] Claude – BA3: 운영자 답 이슈가 접수 뒤 고쳐지면 폰 알림 한 통(operator-reply.yml 의 edited 트리거)·범위 검사 수동 입력 pr_number 형식 검사를 첫 단계로(pr-scope-check.yml) — 확인 032 ① 승인 #7·#8 (T3 — `.github/workflows` 두 파일과 접수 코드·검증기·시험·문서)

**작업자**: Claude (구현자 하위 에이전트 한 명이 WIP 커밋 다섯 개로 구현했고, 독립 확인은 구현자와 다른 AI 둘(안전 S·시험 Q)이 했다. 푸시·PR·병합 가지는 총괄이 한 커밋으로 합쳤다)
**대상**: `.github/workflows/operator-reply.yml`(`issues` 트리거에 `edited`)·`.github/workflows/pr-scope-check.yml`(수동 입력 `pr_number` 형식 검사 첫 단계), `pipeline/operator_loop.py`(`run_ack` 의 `edited` 경로 `run_edited`)·`pipeline/notify.py`(알림 글 `format_issue_edited`)·`scripts/validate_repo.py`(WF-14 트리거 비교)·`scripts/github_status.py`(낡은 한계 문장 주석 두 곳), 새 시험 `tests/test_operator_reply_edited.py`(52)·`tests/test_pr_scope_number_check.py`(17), 바뀐 기존 시험 여섯 파일, 문서 열한 개, 결함 D-437·D-438
**등급**: T3 — `.github/workflows` 두 파일(운영자 승인 병합). 광고 표면·`ads.txt`·시크릿·권한·다른 트리거·의존성·레지스트리 값·발행 정지 변수는 바꾸지 않았다.
**목적**: 운영자 확인 032 ①(이슈 #254)이 승인한 '진행' 항목 중 7번(운영자 답 이슈가 접수 뒤 고쳐질 때도 알림 — 지금은 접수 뒤 본문이 고쳐져도 알림이 없다)과 8번(`pr-scope-check.yml` 수동 입력 `pr_number` 형식 검사 — 다른 워크플로는 하는데 이것만 안 했다).

### 변경 사항
- **답 이슈 수정 알림(D-437)**: `operator-reply.yml` 의 `issues` 트리거가 `[opened]` 에서 `[opened, edited]` 가 된다(권한·job `if`·단계·env·동시 실행 그룹은 그대로). `run_ack` 는 `edited` 이면 접수·승인 흐름으로 보내지 않고 `run_edited` 로 보낸다: 접수와 같은 신뢰 판정(이슈 작성자 login 이 저장소 소유자이고 `OWNER`, 제목이 양식)을 통과한 이슈에만, 제목·본문이 실제로 달라진 편집에만(이벤트 `changes` 가 없거나 모양이 이상하면 한 번 더 알리는 쪽으로) 폰 알림 한 통 — 이슈 번호와 고정 문장뿐이고 GitHub 에는 읽기도 쓰기도 없으며 `GITHUB_TOKEN` 도 쓰지 않는다. 고친 계정(이벤트 sender)이 소유자가 아니거나 알 수 없으면 문장만 달리해 더 분명히 알린다. 검증기 WF-14 는 `issues` 가 정확히 `[opened, edited]` 일 때만 통과로 본다(다른 종류·순서 바꿈·`edited` 빼기·칸 없음은 오류).
- **수동 입력 `pr_number` 형식 검사(D-438)**: `pr-scope-check.yml` 의 첫 단계(체크아웃 앞)가 `^[1-9][0-9]{0,8}$` 로 검사한다(`issue-edit.yml` 첫 단계·러너와 글자 그대로 같은 식). 맞지 않으면 고정 문구(값을 되풀이하지 않음)로 그 단계에서 실패하고 이후 단계는 돌지 않는다. 자동 실행(PR 이벤트)의 번호는 늘 통과한다.
- **문서·시험**: 문서 열한 개의 한계 문장 정정(승인 채널·한계·표), 결함 행 둘과 관측 체크리스트 행, 새 시험 69개(고치기 전 코드에서 52개 중 40개·17개 중 12개 빨강)와 바뀐 기존 시험 여섯(약화·삭제 0).

### 검증 증거
- 구현자: 새 시험 69개·변이 29개 모두 걸러짐(변이마다 원복 뒤 sha256 같음)·건드린 모듈 8개 3.12(PyYAML 있음)·3.10 모두 376개 통과·영향 모듈 135개(3.12) 7301개 중 실패 0·검증기 오류 0·경고 3(시작점과 같음).
- 독립 확인 S(안전): **pass**(필수 0·권고 2·참고 7) — 가짜 이벤트 83가지를 소켓 차단으로 직접 실행해 GitHub 호출 0·폰·로그·요약 새는 것 0, `pr_number` 검사를 진짜 bash 로 58개 값에 돌려 통과 8·실패 50(모두 종료 1·고정 문구·명령 조각 미실행), 변이 워크플로 16개를 검증기가 모두 오류로 거절, 동시 실행 그룹 키·`cancel-in-progress: false` 불변.
- 독립 확인 Q(시험): **pass**(필수 0·권고 1·참고 8) — 기준 사본에서 새 시험이 항목 1 은 52개 중 40개·항목 2 는 17개 중 12개 빨강(나머지는 '새 길을 열지 않는다' 지킴이), 변이 51개 중 48개 죽음(지시서가 열거한 변이는 전부 — 살아남은 셋은 영향 없는 경계), PyYAML 없는 3.12 에서 새 시험 둘이 오류 없이 불러와져 46개 통과·23개 건너뜀, 세 가지 파이썬 모양에서 관련 모듈 통과. 권고 1(`strip()` 변이가 살아남음)은 WIP 6 에서 시험 단언을 보강해 반영했고 총괄이 같은 변이로 다시 확인해 죽음.
- 시험 개수: 3.12·3.10 10441 → 10510(+69), CI 모양(PyYAML 없음) 8293 → 8362. 지워진 시험 0.

### 남은 이슈 / 다음 AI 주의
- **GitHub 실제 동작을 한 번도 못 봤다**(가짜 이벤트·가짜 서버만): 병합 뒤 첫 관측 — ① `on.issues.types` 의 `edited` 로 시작 실패(`startup_failure`)가 나지 않는지 ② 이슈 양식으로 새 이슈를 올릴 때 `edited` 실행이 따로 생기지 않는지(생기면 올릴 때마다 가짜 알림 한 통) ③ 실제 `changes` 모양 ④ 짧은 간격으로 두 번 고쳤을 때 `opened` 접수 실행이 취소되지 않는지 — `docs/DEFECT_REGISTER.md` 관측 체크리스트 행에 남겼다.
- **알림 중복**: 실행 사이 상태를 남길 수 없어(쓰기 금지 범위) 시간을 두고 여러 번 고치면 그때마다 한 통이고, 짧은 간격 연속 편집은 최대 두 통이다. 이것을 한 통으로 줄이는 안(동시 실행 그룹 분리·디바운스)은 WF-14 의 '취소 안 함' 규칙과 충돌해 택하지 않았다 — 원하면 후속 T3. 이벤트 도착 순서가 뒤바뀌는 이론상의 경쟁(대기 중인 접수 실행이 다음 편집에 밀려 취소)도 같은 후속에서 다룬다(안전 쪽 실패 — 승인으로 읽히지 않는다).
- **새 T3 제안(이 묶음이 하지 않은 것)**: `.github/editorial/TELEGRAM_SETUP.md` 의 폰 알림 표에 '답변 고쳐짐' 행 추가, `operator-reply.yml` 의 단계 이름·`run-name` 이 열림·고침을 구별하지 않는 것(WF-14·시험과 함께 한 번에).
- **정정 없이 둔 것**: 소유자 이름으로 된 토큰이 고치면 sender 로 구별되지 않는다('소유자 계정이 고쳤습니다' 로 나감 — 승인 판독은 접수 대조 G-S9a 가 맡는다). 닫힌 이슈·양식이 아닌 제목이 양식 제목으로 고쳐진 경우에도 알림이 간다(안전 쪽).
- actionlint 를 이 PC 에서 돌리지 못했다 — CI 의 actionlint 가 확인한다. 결함 번호는 D-437·D-438(BP3 는 D-429–D-436 구간, PV1 은 D-445).

---

## [2026-11-24] Claude – PV1: 도구 사본 셋의 고정 작성자 이름·메일을 commit_as_author.py 한 곳에서 읽게 — 확인 032 ① 의 승인 #13 중 도구 쪽 (T2 — 도구 사본·시험·결함 기록, 공개 사이트 연락처는 따로)

**작업자**: Claude (총괄이 직접 구현 — 변경이 작아 구현 에이전트 없이 총괄이 WIP 커밋 둘을 했고, 독립 확인은 구현자와 다른 AI 한 명(안전·개인정보·시험 렌즈 겸임)이 했다. 푸시·PR·병합 가지는 총괄이 한 커밋으로 합쳤다)
**대상**: `인수인계/도구/work/mk_merge_branch.py`·`인수인계/도구/work/scratch/mk_lane_merge.py`·`인수인계/도구/work/scratch/mk_lane_merge_desktop.py`(작성자 값을 `commit_as_author.py` 의 상수에서 읽음), `tests/test_personal_expressions.py`(면제 목록에서 세 줄 제거), `tests/test_handoff_tools.py`(새 시험 둘), `docs/DEFECT_REGISTER.md` D-445
**등급**: T2 — 도구 사본·시험·문서. `.github/`·광고 표면·`ads.txt`·공개 글·레지스트리 값·의존성·기능 코드는 바꾸지 않았다. 공개 사이트 연락처(`_config.yml` 의 `email:`)는 이번 갈래에서 하지 않았다.
**목적**: 운영자 확인 032 ①(이슈 #254)이 승인한 '추적 파일에 하드코딩된 개인 값 정리' 중 도구 쪽 — 작성자 이름·메일이 도구마다 상수로 흩어져 개인 표현 시험의 면제 목록(`EXEMPT_UNTIL_AP18`)에 올라 있던 것을 한 곳(`commit_as_author.py`)으로 모은다(D-392 의 남은 곳).

### 변경 사항
- 세 도구가 작성자 이름·메일을 직접 두지 않고 같은 폴더(`scratch/` 의 것은 한 칸 위)의 `commit_as_author.py` 에서 정규식 한 줄로 읽는다 — 이미 그렇게 읽는 새 사본 셋(`build_blog_merge.py`·`combine_lanes_desktop.py`·`squash_onto.py`)과 같은 방식. 작성자 파일이 곁에 없으면 커밋 전에 불러오는 곳에서 바로 실패하고(`FileNotFoundError`), 상수 줄이 바뀌면 `AttributeError` 로 멈춘다 — 조용히 다른 신원으로 커밋하는 길이 없다.
- 개인 표현 시험의 면제 목록에서 세 줄을 뺐다(값이 다시 들어오면 빨강). 남은 면제는 상수 원본·시험 한 곳·공개 사이트 연락처뿐이다.
- 새 시험 둘(`MigrationCopiesTest`): 세 도구에 값이 없고 상수에서 읽으며 읽은 값이 도구의 환경 값이 됨(+ `commit_as_author.py` 에 상수 줄이 정확히 하나), 작성자 파일이 곁에 없으면 세 도구 모두 `FileNotFoundError`. 결함 D-445 한 행.

### 검증 증거
- 구현자(총괄): `test_handoff_tools` 178개·`test_personal_expressions` 23개·`test_agent_docs`·`test_merge_notice_docs` 통과(3.12), 검증기 오류 0·경고 3(시작점과 같음). 세 도구를 각각 옛 상수판으로 되돌리면 새 시험이 빨강임을 확인.
- 독립 확인(구현자와 다른 AI 한 명): **pass**(필수 0·권고 3·참고 5) — 변이 19개(옛 상수판·파일 이름 오타·경로 오타·정규식 키 오타·이름·메일 뒤바뀜 등) 모두 빨강, 3.12·3.10 에서 `test_handoff_tools` 178개 통과. 권고 셋(작성자 파일 없을 때 실패를 세 도구 모두에 시험·상수 줄이 정확히 하나인지 확인·D-445 의 '승인 밖' 표현 정정)은 같은 날 반영했다.

### 남은 이슈 / 다음 AI 주의
- **공개 사이트 연락처(`_config.yml` 의 `email:`)**: 확인 032 의 같은 항목에 적혀 있으나 공개 사이트가 보여 주는 값(광고 표면과 맞닿음)이라 '어떤 주소를 보여 줄지' 운영자의 값과 사이트 전후 비교가 필요하다 — 별도 질문으로 올린다.
- 이 PC 의 작업 폴더 W 원본 도구는 그대로라, 다음 도구 사본 새로 고침(`tools_stage.py`) 때 스테이징본이 저장소 판을 덮어쓰면 개인 표현 시험이 빨개진다 — 저장소 판을 지키고 W 원본을 같은 방식으로 고친다.
- 결함 번호는 D-445 를 썼다(다른 갈래 BP3 는 D-429–D-436, BA3 는 D-437–D-444 구간).

---

## [2026-11-24] Claude – MIG1: 새 PC(개인 PC) 이어받기 보강 — 입구 문서 읽는 순서와 §0-A 카드·개인 PC 운영 계약(RUNBOOK §8)·이관 절차(SESSION_START §8)·도구 사본(작업 폴더 W 의 현행 도구 33개)·기억 사본(운영자 상시 지시 10개) (T2 — 문서·도구 사본, 기능 코드 0줄)

**작업자**: Claude (구현 에이전트 — 총괄 지시서에 따라 이 PC 의 작업 폴더·가지 `ai/claude/NO-MERGE-mig1-wip` 에서 WIP 커밋 여덟 개(11-23)를 했고, 총괄이 11-24 아침 두 개(감시기 사본 자기 종료·기억 사본 갱신, 낡은 '병합 전' 문장 정정)를 더했다. 구현자는 푸시·PR·병합 가지를 만들지 않았고 병합 가지는 총괄이 한 커밋으로 합쳤다)
**대상**: 입구(`CLAUDE.md`·`AGENTS.md`), `인수인계/작업내용.md`(§0-A 카드·현행화·§3 55·56번·§4 19번·맨 위 11-24 덧붙임), `docs/AGENT_RUNBOOK.md`(§8 신설), `docs/SESSION_START.md`(§8 신설·옛 기록 표시), `docs/SOURCE_POLICY.md`, `인수인계/도구/`(README·`setup_workspace.py`·`work/` 아래 도구·규칙 문서 사본 33개), `인수인계/AI_기억/`(기억 사본 10개와 README), `pipeline/egress.py`(운영 도구 사본을 접속 등록 장부에 14곳 등록), `인수인계/요청함/README.md`, `tests/test_handoff_tools.py`
**등급**: T2 — 문서·도구 사본·외부 접속 등록 장부 한 파일. `.github/`·광고 표면·`ads.txt`·공개 글·레지스트리 값·의존성·기능 코드는 바꾸지 않았다. `pipeline/egress.py` 의 14곳은 모두 사람이나 AI 세션이 직접 실행하는 운영 도구 사본의 예외 등록이고(워크플로·예약이 부르지 않음) 접속 대상은 자기 저장소의 GitHub 공개 REST 와 로컬 git 뿐이다.
**목적**: 운영자가 PC 를 옮길 때(개인 PC·무료 AI 한도) 이 PC 의 로컬 파일 없이도 새 세션이 첫 보고·병합 부탁·병합 확인·CI 확인·감시를 이어받도록 필요한 도구·규칙·기억을 저장소로 올린다(운영자 이슈 #198 의 이관 준비).

### 변경 사항
- **입구(P1)**: `CLAUDE.md`·`AGENTS.md` 읽는 순서에 '최신 한 장'(요청 가지의 마지막 `진행 현황 P###` 알림) 단계를 더하고 `인수인계/작업내용.md` §0-A 30초 카드를 5,985 → 약 5,000바이트로 줄여 불변 규칙·승인 목록을 현행으로 고쳤다. 작업내용을 한 곳씩 정확 치환으로 현행화(21곳 — 병합 M104–M107·확인 031·개인 PC 운영 계약)하고 진행 중 갈래는 '병합 전' 으로만 적었다.
- **운영 계약(P2)**: `docs/AGENT_RUNBOOK.md` 끝에 §8(왜·이미 정해진 것·미정·켜는 법·AI 가 꺼진 동안). 미정 항목은 지어내지 않고 '미정' 으로 표시했다.
- **이관 절차(P3)**: `docs/SESSION_START.md` §8(옛 PC 5단계·새 PC 7단계)과 옛 기록 표시 5곳. 번들 가지의 `state/*.json` 이 11-15 이관의 마지막 값이라 이번 이관의 신호로 오해될 수 있다는 점을 적었다.
- **도구 사본(P4)**: W 의 현행 도구·규칙 문서 33개를 `인수인계/도구/work/` 에 일반형으로(윈도 계정 이름·고정 작업 폴더·개인 메일·키 없음). 스테이징 도구 `tools_stage.py`·`memcopy_stage.py` 는 경로·낱말을 인자·환경 변수로 받게 고쳐 넣었다. Qt 윈도 러너 도구 셋(`push_qtci.py` 등)은 '도구는 push 를 하지 않는다' 시험과 승인 근거 문제로 일부러 뺐다(도구 README 9-4).
- **기억 사본(P5)**: 운영자 상시 지시·정책·운영 교훈 10개를 개인 값을 가려 `인수인계/AI_기억/` 에(README A-2 표). 11-24 에 `lane-lessons-2026-11-23.md` 를 더하고 `operator-merges-on-pr-open.md`·`pc-shared-moderate-performance.md` 를 새로 고쳤다.
- **감시기 사본 자기 종료(11-24)**: `watch_issues.py` 사본에 `LIFETIME = 1750` 초 자기 종료를 더했다 — Monitor 를 다시 걸 때마다 이 프로세스가 고아로 남아 9시간 동안 19개가 비인증 GitHub 조회 한도(시간당 60회)를 소진시킨 사고를 새 PC 로 옮기지 않으려는 것. 안내와 시험(새 둘)을 맞췄다.
- **낡은 문장 정정(11-24)**: 작업내용 맨 위·'진행 중(병합 전)'·'큰 흐름'과 RUNBOOK §8 한 문장에 날짜 붙은 덧붙임(밤사이 병합 M108·M109·M111·앱 M110, 알림 워크플로 시작 실패 수정 M112 — 결함 D-428)을 더했다. 옛 문장은 지우지 않았다.
- **시험**: `tests/test_handoff_tools.py` 156 → 약 176개(새 시험 14 + 11-24 둘 등). 바뀐 기존 시험은 전부 보고서에 나열(완화 둘은 목록에 실제로 든 파일에만·강화 나머지).

### 검증 증거
- 구현자: 관련 모듈 낮은 우선순위·한 번에 하나로 통과, 변이 9건 모두 시험이 잡음, 검증기 오류 0·경고 3(시작점과 같음).
- 독립 검증(구현자와 다른 AI — 안전·개인정보·시험 렌즈 겸임 V): 1차 **fix_required**(필수 1·권고 8) → 반영 후 변경분 재확인 **pass**(필수 0·권고 1) → 총괄이 11-24 아침 더한 변경분(감시기 사본·기억 사본 셋·낡은 문장 정정)을 별도 독립 확인: 시험이 멈추는 틈 하나를 지적받아 고친 뒤 **pass**(필수 0)
- 직접 확인(총괄): 병합 가지의 검사(CI)가 모두 초록일 때만 병합 부탁을 보낸다(최신 main 위 미리 검사).

### 남은 이슈 / 다음 AI 주의
- 이 이관 절차는 한 PC 라 **실제로 해 볼 수 없었다**(문서에도 적음). 첫 실제 이관 때 어긋난 곳을 도구 README·SESSION_START §8 에 고친다.
- **미정(운영자 확인 필요)**: 개인 PC 에서 AI 상주 여부·정기 현황 크론과 감시기를 켤지·탄력 운영 값·'프로그램 완성' 의 기준과 선언 방법·새 알림 워크플로를 켜는 단계(off → dry → on, 별도 T3)·Qt 러너 도구를 저장소에 넣을지.
- 앱 문서는 '개인 PC 이전 준비', 이 이관 번들 커밋 제목은 '빈 공용 PC' 라고 적어 어긋나 있다 — 다음 PC 가 어느 쪽인지 운영자 확인이 필요하다(확인 요청 묶음에 포함).

---

## [2026-11-24] Claude – AN2: 병합 알림 워크플로 둘의 시작 실패 수정 — `workflow_run.workflows` 를 이름이 아니라 GitHub 필터 패턴(`*` 앞붙이)으로·검증기 WF-16 패턴 규칙 (T3 — `.github/workflows/` 두 파일의 트리거 한 줄씩, 꺼진 채)

**작업자**: Claude (총괄이 직접 구현 — 같은 날 아침 발견한 결함이라 구현 에이전트 없이 총괄이 WIP 커밋 넷(1차 구현 + 안전·시험 검증 지적 반영 셋)을 했고, 독립 검증은 구현자와 다른 AI 둘(안전 S·시험 렌즈 Q)이 했다. 푸시·PR·병합 가지는 총괄이 한 커밋으로 합쳤다)
**대상**: `.github/workflows/merge-confirm-notice.yml`·`.github/workflows/merge-ready-notice.yml`(트리거 `workflows:` 한 줄 + 설명 주석 두 줄씩), 검증기 `scripts/validate_repo.py`(WF-16 — `workflow_name_pattern_problem`·`workflow_name_matches`·`_workflow_name_map`, 허용 표 `WORKFLOW_RUN_ALLOWED` 의 `workflows` 값과 `target` 칸), 시험 `tests/test_merge_notice_workflows.py`(새 `WorkflowNamePatternTest` 7개·SPECS 의 `pattern`)·`tests/test_workflow_run_rule.py`(옛 가정 네 곳 정정), 문서(`docs/SECURITY_GUARDRAILS.md` G-A13·WF-16 행·`docs/ARCHITECTURE.md` §4-6-4 한계 한 구절·`docs/ACTIONS_GUIDE.md` 두 줄·`docs/DEFECT_REGISTER.md` D-428)
**등급**: T3 — `.github/workflows/` 변경이지만 운영자 확인 031(보기 2)이 승인한 두 워크플로의 **트리거 한 줄 정정**뿐이다. 권한·시크릿·외부 액션·job 구조·`branches` 필터·켬 상태 파일(`pipeline/auto_notice.json` = off)·광고 표면·레지스트리·공개 글·의존성은 바꾸지 않았다.
**목적**: M108 로 병합된 두 워크플로가 GitHub 에서 시작 단계에서 거절돼(startup_failure) 병합 뒤 워크플로가 끝날 때마다 빨간 실행이 쌓이는 것을 멈춘다.

### 무슨 일이었나
- M108(11-23 22:11 병합) 뒤 블로그 Actions 의 `merge-confirm-notice.yml` 쪽 실행 11–26번 16건이 모두 `startup_failure` — 오류 문구 `Encountered an issue parsing workflow trigger(s) "[공통] 저장소 규칙·테스트 자동 검사" in a workflow ".github/workflows/merge-confirm-notice.yml"`. 켬 상태가 `off` 라 알림 기능 손실은 없었지만 빨간 실행(실패 알림 메일 가능성)이 남았다. `merge-ready-notice.yml` 도 같은 모양(`"[공통] 병합 부탁 PR 자동 만들기"`)이라 같은 위험이었다.
- 원인(공식 문서 '필터 패턴 요약'): 경로·가지·태그·**워크플로 이름** 필터가 같은 문법이고 `[]` 는 영문·숫자만 든 글자 묶음이다. 트리거의 `workflows:` 에 이름을 그대로 적었는데 `[공통]` 이 한글 묶음이라 GitHub 가 못 읽었다. 시험·검증기는 이름 문자열을 PyYAML 로 대조할 뿐이라 이 해석을 몰라 못 잡았다.
- 확인 실험(앱 저장소 임시 가지, 삭제함): 같은 필터 문법을 `on.push.branches` 에 넣어 시험 — `[공통] 저장소 규칙·테스트 자동 검사` → 실패한 실행이 생김, `*저장소 규칙·테스트 자동 검사`·`\[공통\] 저장소 규칙·테스트 자동 검사` → 오류 없음, 대조군 → 실행됨.

### 변경 사항
- **워크플로 둘**: `workflows` 를 `*병합 부탁 PR 자동 만들기`·`*저장소 규칙·테스트 자동 검사`(`*` 앞붙이 — 문서에 있는 문법)로 바꾸고 이유 주석 두 줄을 달았다. 진짜 이름·`branches` 필터·권한·job·시크릿 위치·켬 상태는 그대로다.
- **검증기 WF-16**: ① 항목 모양 — 글자 그대로의 글자와 `*` 한 개뿐(`[`·`]`·`?`·`+`·`\`·`!` 와 `*` 둘 이상은 오류, 모든 `workflow_run` 워크플로에 같다) ② 허용 표의 `target`(따라 도는 워크플로 파일)에 대해 패턴이 저장소 안에서 **정확히 그 하나에만** 맞는지(너무 넓거나 안 맞으면 오류 — target 이 이름 지도에 없는 임시 저장소에서는 건너뜀).
- **시험**: 새 `WorkflowNamePatternTest` 9개(저장소의 진짜 워크플로 이름 읽기·옛 글자 그대로의 꼴은 검증기 오류·모양 허용/거절 표·매처의 `*` 규칙과 정규식 특수 글자·너무 넓거나 안 맞는 패턴·진짜 파일은 WF-16 통과·결함 기록 확인)와 `PatternWiringTest` 6개(진짜 워크플로 사본 위에서 두 입구 `check_workflows`·`check_workflow_run_workflows` 가 패턴 대조를 실제로 하는지 — 대상 이름 변경·이름이 겹치는 둘째 워크플로·여섯 초과 요약·이름 지도 전수), 옛 가정 네 곳 정정(허용 표 값·호출 모양·이름 대조 시험을 패턴 대조로·고정물의 이름) — 단언은 약해지지 않았다. 영향 모듈 8개 시험은 399개에서 414개로(삭제 0).

### 검증 증거
- 구현자(총괄): 영향 모듈 22개(`test_merge_notice_workflows`·`test_workflow_run_rule`·`test_validate_repo*`·`test_auto_pr_workflow`·`test_operator_loop_*`·`test_publish_*`·`test_telegram_inbox_workflow`·`test_workflow_names` 등)를 PyYAML 있는 3.12 에서 통과, 검증기 출력은 시작점과 같음(오류 0·경고 3).
- 독립 검증(구현자와 다른 AI 둘): 안전(적대적) 1차 **pass**(필수 0·권고 3·참고 10 — 이름은 보안 경계가 아니고 판정 코드가 트리거 워크플로의 이름·경로를 읽지 않아 시크릿 job 을 낯선 쪽에 열지 않음·같은 종류의 버그가 저장소에 더 없음) → 지적(양성 대조·실패 신호와 퇴각 계획·조임·문서)을 반영한 뒤 변경분 재확인 **pass**(필수 0·권고 2 — 신규 1(한계 문장)은 같은 날 반영·병합 부탁 글의 T3 표기는 병합 부탁 때). 시험 렌즈 1차 **fix_required**(필수 1 — 패턴 대조가 진짜 입구로 이어지는지 지키는 시험이 없어 변이 6건 생존·권고 2) → 진짜 입구 배선 시험 등을 더한 뒤 재확인 **pass**(필수 0·권고 0, 변이 18개 중 17개 잡힘 — 남은 하나(맞은 파일 여섯 초과 요약)는 시험을 더해 닫음, 영향 모듈 8개 3.12·3.10 통과).
- 총괄 직접: 앱 저장소의 임시 가지(삭제함)로 필터 문법을 두 번 시험했다 — `branches` 필터로 대괄호 패턴만 실패하는 것을, `paths` 필터로 `*` 앞붙이(와 이스케이프)가 대괄호·공백·한글·가운뎃점이 든 이름에 **실제로 맞는** 것(양성 대조)을 확인했다. 병합 가지의 검사(CI)가 모두 초록일 때만 병합 부탁을 보낸다.

### 남은 이슈 / 다음 AI 주의
- **열림 — 병합 뒤 확인**: GitHub 가 `*` 앞붙이를 한글 이름에 실제로 맞추는지는 이 PC 에서 돌려 볼 수 없다(`workflow_run` 은 기본 가지의 파일만 평가한다). 병합 뒤 첫 워크플로 완료(예: main 검사)에서 시작 실패가 사라지고 알림 워크플로의 `decide` job 이 `off` 로 곧바로 끝나는지 본다. 맞지 않으면 알림 워크플로가 안 깨어날 뿐 꺼진 상태라 영향은 없다.
- **실패 신호**: 병합 직후 main 검사가 끝났는데 `merge-confirm-notice` 실행이 **아예 없거나**(패턴이 안 맞음 — 조용하다) 또 `startup_failure` 면 실패로 읽는다. 퇴각은 방치(꺼진 채)이거나 다른 문법(이스케이프 — 양성 대조에서 통과)으로 바꾸는 T3 변경이다.
- 이 워크플로 둘은 `dry` → `on` 으로 켜기 전에 이 확인이 필요하다(켜기는 별도 T3 병합 부탁). 선택 후속: 첫 `dry` 관측 뒤 판정 단계에서 `workflow_run.path` 를 기대 파일과 대조하는 방어 겹침(T3).
- 결함 번호는 D-428 을 썼다(블로그 결함 번호는 D-427 까지 밴드가 소진됐다).

---

## [2026-11-23] Claude – BP2: 독립 감사 BP-S1 처리 — 발행 정지 변수의 알 수 없는 값을 정지로 읽기·재개 조건 값 못박는 시험과 해제 점검표·긴 글 검사 속도·토큰 리다이렉트 방어·허용 경로 완전 일치 (T2 — 코드·시험·문서, 정지가 풀리는 길 0)

**작업자**: Claude (구현 에이전트 — 총괄 지시서에 따라 이 PC 의 작업 폴더·가지 `ai/claude/NO-MERGE-bp2-wip` 에서 WIP 커밋 열여섯 개(1차 10 + 시험 렌즈·안전 검증 지적 반영 2차 5 + 라벨 조기 탈락 3차 1)를 했고 총괄이 시험 두 곳(WIP 17)을 더했다. 구현자는 푸시·PR·병합 가지를 만들지 않았고 병합 가지는 총괄이 한 커밋으로 합쳤다)
**대상**: 새 모듈 `pipeline/pause.py`, 정지 변수를 읽는 일곱 곳(`generator.py`·`pipeline/run.py`·`pipeline/draft_flow.py`·`pipeline/shadow_run.py`·`pipeline/edits/runner.py`·`scripts/watchdog.py`·`scripts/ops_inbox.py`)·`pipeline/inbox.py`(확인 필요 모음의 `pause:unknown` 항목), `pipeline/gates.py`(긴 글 조기 탈락), `pipeline/egress.py`(OPS_RULES)·`pipeline/source_registry.py`(`path_matches`), 토큰 머리글 여섯 곳(`pipeline/drafts.py`·`operator_loop.py`·`publishers/issue_package.py`·`scripts/github_status.py`·`ops_inbox.py`·`watchdog.py`), 새 시험 8파일·기존 시험 8곳, 문서(`docs/OPS_INBOX.md` §10-11 끝 해제 점검표 본체·`SECURITY_GUARDRAILS.md` G-O9·`PUBLISH_PATHS.md`·`SOURCE_POLICY.md`·`ARCHITECTURE.md`·`DEFECT_REGISTER.md` D-412–D-425)
**등급**: T2 — 발행 정지를 **더 막는** 방향의 보강이다. `.github/`·레지스트리 값(`blogs.json`)·프로필 JSON 값·`pipeline/publish_lock.py` 규칙·광고 표면·`ads.txt`·공개 글·의존성은 바꾸지 않았다. 잠금 규칙 추가(L9·L10)·워크플로 변경은 운영자 승인이 필요한 제안으로만 남겼다.
**목적**: 독립 감사 BP-S1(블로그 main 518c2c4 — 글을 만들어 공개하는 파이프라인 안쪽, pass·필수 0·권고 5·참고 8)이 '발행 정지를 풀기 전에 닫기를 권한' 것과 값싸게 닫히는 것을 처리한다.

### 변경 사항
- **발행 정지 변수 fail-closed(D-412 등, 해제 전 권고)**: `PIPELINE_PAUSE` 를 읽는 곳이 일곱(감사가 센 넷보다 셋 많음)이었고 모두 `{1,true,yes,on}` 만 정지로 읽어 `enabled`·`paused`·`ture` 같은 값은 '정지 아님' 이었다. `pipeline/pause.py` 한 함수로 모아 켜짐 `{1,true,yes,on}`·꺼짐 `{0,false,no,off}`·비어 있음/없음은 옛 동작 그대로, **그 밖의 값은 정지로 읽고 `::error::` 한 줄**(받은 값은 싣지 않는다). 지금 정지가 걸리는 값은 하나도 풀리지 않는다(옛 읽기와 94만 문자열 대조·값 101종 × 읽는 곳 일곱 모두 같은 판정). 알 수 없는 값일 때만 확인 필요 모음에 `pause:unknown` 항목 하나가 붙는다(알림 개수·정지 방향 불변).
- **재개 조건 3·4 못박는 시험과 해제 점검표(D-413 등)**: 레지스트리의 chance 블로그 현재 값(품질 관문·글감 방식·AI 미사용·국문 단독)을 한 곳에서 단언하는 시험을 더하고, 결함 D-390 이 '아직 없다' 던 **발행 정지 해제 점검표 본체**를 `docs/OPS_INBOX.md` §10-11 끝에 만들었다(해제는 운영자만 한다는 문장 그대로). 잠금 규칙 L9·L10 은 더하지 않고 T3 제안으로만.
- **프로필 정규식의 제곱 시간(가용성)**: 본문·제목·라벨이 길이 한도의 두 배를 넘으면 정규식 없이 길이 사유 한 줄만 쌓고 탈락한다(숫자 2만 자 48–54초 → 1초 안). 프로필 JSON 의 정규식 값은 그대로.
- **토큰 리다이렉트 방어·허용 표(참고)**: GitHub 토큰 `Authorization` 을 리다이렉트 때 다른 호스트로 복사하지 않게 여섯 곳을 `add_unredirected_header` 로, `OPS_RULES` 의 `api.github.com` 규칙을 코드가 실제로 부르는 경로로 좁히고 병합·변수·시크릿 쓰기를 거부하는 시험 줄을 더했다, `path_matches` 는 확장자가 있는 파일 경로 접두어를 완전 일치로, `slots_kst`(코드가 안 읽는 죽은 설정)는 표시용 대조 시험으로.
- **시험**: 새 시험 +126(영향 76모듈 4,260 → 4,386, 삭제 0, 바뀐 기존 시험은 강화 또는 새 동작에 맞춘 이동 — 알 수 없는 정지 값을 '정지 아님' 으로 못박던 `test_draft_upload`·`test_manual_run_defaults` 는 의도된 동작 반전, `test_guardrails` 한 곳은 입력만 조정). 변이 90개 안팎 모두 시험이 잡았다.

### 검증 증거
- 구현자: 건드린 모듈 세 환경(3.12 PyYAML 있음·3.10·CI 모양)에서 통과, `validate_repo.py` 출력은 시작점과 같음(오류 0·경고 3), 금지어 점검 0.
- 독립 검증(구현자와 다른 AI 둘 — 안전(적대적) S·시험 렌즈 Q): 안전 1차 **pass**(필수 0·권고 2·참고 5 — 정지 읽는 곳 일곱이 전부·워크플로 YAML 에 정지 해석 없음·정지가 풀리는 길 0) → 2·3차 반영 후 변경분 재확인 **pass**(필수 0·권고 0·참고 4). 시험 렌즈 1차 **fix_required**(필수 2·권고 1 — 변이 생존 시험 틈 셋) → 2·3차 반영 후 **pass**(필수 0·권고 2·참고 6) — 총괄이 남은 권고 둘(근거 예시 정정·라벨 한도 기본값 20 못박기)을 시험 두 곳으로 닫음.
- 직접 확인(총괄): 병합 가지의 검사(CI)가 모두 초록일 때만 병합 부탁을 보낸다(최신 main 위 미리 검사).

### 남은 이슈 / 다음 AI 주의
- **병합 전 확인(운영자)**: 저장소 변수 `PIPELINE_PAUSE` 의 현재 값이 `true`·`1`·`yes`·`on` 이거나 비어 있어야 한다. 그 밖의 말(예: `enabled`)이면 병합 뒤 실행부터 정지로 읽힌다(의도한 동작).
- **열림**: NOAA 반복 읽기 증폭(같은 날 거절이 이어지면 예약 실행마다 다시 읽음 — 한 실행 4번·30번에 120번 대 자체 상한 하루 8)은 실행 사이의 영구 상태(새 파일·워크플로)가 필요해 구현하지 않고 크기를 문서·시험으로 못박았다. 두 배 한도의 정규화 전 길이·`dispatches` 의 워크플로 이름 미구분·파일 판정의 열리는 쪽 오차는 한계로 적었다.
- **T3 제안 5건과 질문 6건**(보고서 `audit6/improve/bp2/report.txt` ⑤·⑦): 잠금 규칙 L9(품질 관문은 hold)·L10(글감 방식은 facts·국문 단독)·워크플로에서 쓰지 않는 Unsplash 키 거르기·프로필 정규식 값 묶기·NOAA 증폭 닫는 길·`slots_kst` 정리 — 병합 뒤 번호 있는 확인 요청으로 묶어 올린다.
- 결함 번호는 D-412–D-425 를 썼다(밴드 D-427 까지 중 사용).

---

## [2026-11-23] Claude – BA1: 독립 감사 BA-S1 지적 처리 — 위험 마크업 검사의 kramdown 속성 목록 틈·병합 정책 운영자 전용 목록·이슈 편집 접수 대조·워크플로 검증기의 사각·레지스트리 시크릿 이름·언스플래시 키 가리기 (T2 — 검사·정책·읽기 도구 코드, 약화 0)

**작업자**: Claude (구현 에이전트 — 총괄 지시서에 따라 이 PC 의 작업 폴더·가지 `ai/claude/NO-MERGE-ba1-wip` 에서 WIP 커밋 열 개(1차 6 + 안전 검증 지적 반영 2차 3 + 시험 렌즈·안전 재확인 지적 반영 3차 1)를 했고 총괄이 참고 하나(X1)를 같은 가지에 더했다. 구현자는 푸시·PR·병합 가지를 만들지 않았고 병합 가지는 총괄이 한 커밋으로 합쳤다)
**대상**: `pipeline/edits/checks.py`(AI 수정·문구 교체의 위험 마크업 검사), `pipeline/merge_policy.py`(꺼진 모듈 — AI 병합 정책의 운영자 전용 목록), `scripts/github_status.py`(읽기 전용 상태 도구 — 이슈 접수 대조), `scripts/validate_repo.py`(워크플로 검증기 WF-1·WF-3·WF-4), `pipeline/registry.py`(레지스트리 시크릿 이름 규칙), `generator.py`(`_scrub`), 새 시험 5모듈(`tests/test_edits_kramdown_attrs.py`·`test_github_status_ack_check.py`·`test_validate_repo_wf_hardening.py`·`test_registry_secret_names.py`·`test_generator_unsplash_secret.py`)·기존 시험 4곳(+ 통합 정정 한 곳 `tests/test_merge_notice_docs.py`), 문서(`AGENTS.md`·`docs/AGENT_RUNBOOK.md`·`AI_MERGE_POLICY.md`·`DEFECT_REGISTER.md` D-406–D-411·`ENGINEERING_GUIDE.md`·`ISSUE_EDITS.md`·`SECURITY_GUARDRAILS.md`·`인수인계/요청함/README.md`)
**등급**: T2 — 검사를 약하게 만들거나 오탐을 늘리지 않는 것이 최우선인 보강. `.github/`·레지스트리 값·시크릿·설정 값·광고 표면·`ads.txt`·공개 글·의존성은 바꾸지 않았다.
**목적**: 독립 감사 BA-S1(워크플로·비밀·운영자 응답 접수·AI 수정 흐름 — 보고서 `audit6/improve/ocr_audit/ba_s1/report.txt`)이 낸 필수 3·권고 4·참고 7 가운데 `.github/` 밖에서 닫을 수 있는 것을 처리한다.

### 변경 사항
- **위험 마크업 검사의 kramdown 속성 목록 틈(D-406, 필수)**: 이벤트 핸들러 `on…=` 검사가 속성 목록 `글{:onclick="…"}` 의 공백 없는 꼴을 통과시켰다. 규칙을 **셋**으로 두고 각각 따로 개수를 비교한다 — ① 옛 규칙(시작점 그대로, 지우거나 합치지 않음) ② 새 규칙(속성 이름의 일부가 아닌 모든 글자 뒤의 `on…=`) ③ 속성 목록 `{:` … `}` 안만 따로 세는 규칙(정의형 `{:이름:핸들러}` 의 이름 부분은 건너뛰고 읽는다). 앞글의 질의 문자열(`?online=1`)을 지우며 핸들러를 넣는 바꿔 쓰기를 항목별 비교로 막는다(검증이 찾은 약화 후보를 3차·4차에서 닫음). kramdown 렌더 출력은 이 PC 에 Ruby 가 없어 못 봤고 규칙은 소스 기억에 기댄 보수적 규칙이다.
- **병합 정책 운영자 전용 목록(D-407, 필수)**: 꺼진 모듈(어디서도 import 되지 않음) `pipeline/merge_policy.py` 의 목록에 안전 장치·수정 흐름·읽기 도구·`인수인계/AI_기억·도구·요청함` 폴더·`unsplash_credit.py`·`provenance.py`·시험 접두사 20개를 더했다(더 막는 쪽뿐 — 추적 경로 659개에서 약해진 것 0). 경로 정규화는 윈도 별칭(끝 점·`:스트림`·8.3 짧은 이름)을 입력 오류로 본다.
- **이슈 편집 경로의 접수 대조(D-408, 필수)**: `scripts/github_status.py` 가 이슈의 갱신 시각과 `[답변]`·`[요청]` 이슈의 접수 코멘트(봇)가 되풀이한 값 대 지금 본문의 대조(같음·다름 ⚠·접수 코멘트 없음·읽지 못함·소유자 아님)를 보여 준다. 본문·코멘트 줄에는 `| ` 표지를 붙이고 본문 앞에 기계가 읽는 `접수대조=…` 한 줄을 낸다(본문에 심은 가짜 줄 방지). 문서(G-S9a·AGENTS 승인 채널·RUNBOOK J2 7번)에 한계와 보완 통제를 적었다. `edited` 트리거는 `.github/` 이므로 제안(T3)만.
- **워크플로 검증기의 사각(D-409, 권고)**: WF-4 가 `run`·`github-script` 의 식 치환에서 `env`(단계→job→워크플로)·단계·job 출력·matrix·맵 통째 읽기(`toJSON`·`join`)·`inputs` 를 거쳐 온 신뢰할 수 없는 값을 오류/경고로 잡고, WF-3 허용 목록이 `issue_comment`·`pull_request_review*`·`discussion*` 트리거를, WF-1 쓰기 권한 허용 표(파일 16곳)가 job 수준 `write-all` 을 막는다. 깨진 워크플로(jobs 가 객체가 아님·matrix `include` 가 숫자)에서도 검증기가 죽지 않고 WF-0 으로 보고한다. 지역 복합 액션·2단 job 사슬·이벤트 파일을 읽는 단계는 한계로 적었다.
- **레지스트리 package 채널 시크릿 이름(D-410, 권고)**: `llm_api_key` 이름은 이름에 `GEMINI` 가 든 대문자 이름이거나 `shared_secrets` 의 이름이어야 한다(레지스트리 값은 그대로 — T3).
- **언스플래시 키 가리기(D-411, 참고)**: `generator.py` `_scrub` 의 정확값 목록에 `UNSPLASH_KEY` 를 더하고 `Unsplash 호출 실패` 두 줄이 `_scrub` 을 거치게 했다.
- **통합 정정(AN1 시험 한 곳)**: 직전 병합(M108, AN1)의 `tests/test_merge_notice_docs.py` 결함 번호 구간 단언은 'D-398 이상 행은 D-405 를 넘지 않는다' 라고 보았는데 이 묶음의 D-406–D-411 이 들어오면 깨진다 — 구간 안 여덟 행(D-398–D-405)이 빠짐없이 있고 형식이 맞는지만 보게 고쳤다(구간 안 단언은 그대로, 구간 밖 번호는 다른 묶음의 몫). 검증기(`scripts/validate_repo.py`)는 AN1 의 엄격한 YAML 읽기·WF-16 호출과 이 묶음의 WF-3·WF-4 확장·`_trigger_findings` 호출을 둘 다 남겨 합쳤다.
- **시험**: 새 시험 약 197개(9,829개에서 10,026개, 삭제 0) — 구현자의 새 시험은 고치기 전 코드에서 항목마다 빨강이고 변이(1차 103·2차·3차 합 150개 안팎)는 모두 시험이 잡았다. 바뀐 기존 시험은 강화·갱신뿐이고 모델 시험 한 곳은 3차에서 '통과'를 '거절'로 **의도해서 뒤집었다**(속성 목록 바꿔 쓰기를 못 막던 것을 정답으로 못박고 있었음).

### 검증 증거
- 구현자: 영향 모듈 3.12(PyYAML 있음)·3.10 통과, 새 변이 모두 죽음·원복 sha256 같음, `validate_repo.py` 오류 0·경고 3(시작점과 같음), 금지어 점검 0.
- 독립 검증(구현자와 다른 AI 둘 — 안전(적대적) S·시험 렌즈 Q): 안전 1차 **fix_required(필수 1)**(새 규칙이 옛 규칙을 대체해 개수 비교로 약화) → 2차 반영 후 pass(권고 1·W1 속성 목록 쪽 같은 바꿔 쓰기) → 3차 반영 후 **pass(필수 0·권고 0·참고 3)** → 총괄이 참고 X1(정의형 이름이 400자를 넘는 꼴)을 규칙 ③ 한 그룹과 시험 하나로 닫고 짧은 확인 **pass(필수 0·권고 0·참고 2)**. 시험 렌즈 1차 **fix_required(필수 2 — W1 과 같은 지적·변이 7개 생존 중 의미 있는 둘)** → 3차 반영 후 **pass(필수 0·권고 1·참고 2)**: 새·바뀐 10개 모듈을 3.12·3.10·CI 모양에서 통과, 시작점에서 빨강, 구현자 변이 39개와 검증자 변이 다수가 죽음.
- 직접 확인(총괄): 병합 가지의 검사(CI)가 모두 초록일 때만 병합 부탁을 보낸다(최신 main 위 미리 검사).

### 남은 이슈 / 다음 AI 주의
- 속성 목록 안에 이미 질의 문자열 꼴이 있을 때(예: `title="…?online=1"`) 그것을 지우며 핸들러를 넣는 바꿔 쓰기는 개수 비교의 구조상 통과한다(저장소에는 0곳 — 시작점도 같음). 같은 구조의 약점이 없는 규칙으로 바꾸려면 알려진 이벤트 핸들러 이름 목록이 필요하다.
- T3 제안 13건(보고서 `audit6/improve/ba1/report.txt` ④절 — `operator-reply.yml` 의 `edited` 트리거·워크플로 pip 정확 고정·job 분리·`pr-scope-check` 의 `pr_number` 형식 검사·낡은 워크플로 주석·`shared_secrets` 역할별 분리·광고 표면 승인 정책 등)은 이 병합 뒤 번호 있는 확인 요청으로 묶어 올린다.
- 레지스트리 시험은 규칙을 통과하는지만 보고 현재 값 목록을 못박지 않는다 — 위험한 이름을 `shared_secrets` 에 더하는 길을 막는 것은 운영자 병합(T3)뿐이다(D-410).
- 결함 번호는 D-406–D-411 을 썼다(밴드 소진 — AN1 의 D-398–D-405 다음, 파이프라인 감사 처리(BP2)는 D-412 부터).

---

## [2026-11-23] Claude – AN1: 병합 알림 자동화 — 병합 부탁 자동·병합완료 확인 자동 워크플로 둘 (T3 — 운영자 승인 확인 031 보기 2, 새 워크플로 파일 둘, **병합돼도 꺼진 채**)

**작업자**: Claude (구현 에이전트 — 총괄 지시서에 따라 이 PC 의 작업 폴더·가지 `ai/claude/NO-MERGE-an1-wip` 에서 WIP 커밋 열한 개(1차 5 + 안전 검증 권고 반영 2차 6)를 했다. 구현자는 푸시·PR·병합 가지를 만들지 않았고 병합 가지는 총괄이 한 커밋으로 합쳤다)
**대상**: `.github/workflows/merge-ready-notice.yml`·`merge-confirm-notice.yml`(새 파일 둘, `workflow_run` 트리거), `pipeline/auto_notice.py`·`pipeline/secret_patterns.py`·켬 상태 `pipeline/auto_notice.json`(`{"mode": "off"}`), 검증기 `scripts/validate_repo.py`(WF-16 규칙·엄격한 YAML 읽기), 새 시험 5모듈(`tests/test_auto_notice.py`·`test_merge_notice_workflows.py`·`test_workflow_run_rule.py`·`test_merge_notice_docs.py`·`test_validator_loader.py`, 273개)·기존 시험 6곳의 표 확장, 문서(`docs/ACTIONS_GUIDE.md`·`AGENT_RUNBOOK.md`·`ARCHITECTURE.md`·`DEFECT_REGISTER.md`(D-398–D-405)·`ENGINEERING_GUIDE.md`·`PUBLISH_PATHS.md`·`REQUEST_BRIEFING.md`·`SECURITY_GUARDRAILS.md`(G-A13·G-A14)·`인수인계/운영자_요청함_사용법.md`).
**등급**: T3 — `.github/workflows` 새 파일 둘은 운영자 승인(확인 031 보기 2, 운영자 채팅 2026-11-23 13시대 '추천: 위 워크플로 둘 추가')을 받은 것이다. 두 워크플로는 **병합돼도 꺼진 채**다(켬 상태 파일 `off` — 켜기는 `dry` → `on` 단계의 별도 병합 부탁, 그것도 T3). 앱 저장소용은 텔레그램 시크릿이 없어 만들지 않았다. 광고 표면·`ads.txt`·공개 글·레지스트리 값·기존 워크플로·의존성은 바꾸지 않았다.
**목적**: 운영자님이 개인 PC·무료 AI 한도로 옮겨도 병합 알림이 끊기지 않게, AI 가 상주해 보내던 두 알림(`[M###] 병합 부탁`·`병합완료 확인`)을 GitHub 가 자동으로 보낼 수 있는 길을 만든다. 쓰기 권한 없이 기존 텔레그램 알림 길만 쓰고, 가지·PR 의 글(사람·AI 가 쓴 글)은 데이터로만 다룬다.

### 변경 사항
- **워크플로 둘**: `merge-ready-notice`(병합 가지의 검사가 모두 초록이고 auto-pr 가 PR 을 만든 뒤 병합 부탁 알림 문장을 만든다)·`merge-confirm-notice`(PR 이 main 에 병합되고 main 검사가 끝난 뒤 병합 커밋의 부모 수·트리·변경 파일 집합을 PR 과 대조해 '병합완료 확인 - 정상/이상' 문장을 만든다). 둘 다 트리거는 `workflow_run`(completed) 하나뿐, 권한은 읽기 셋, 체크아웃은 기본 가지의 믿을 수 있는 코드만(`ref` 명시·`persist-credentials: false` — `head_sha`·`head_branch`·PR 머리를 체크아웃하거나 실행하는 길 0), 이벤트의 글을 `run:`·`script:` 안의 식 치환으로 끼우지 않고 `env` 로만 받는다. **job 둘로 분리(2차)**: `decide`(읽기 권한만·시크릿 없음·판정)와 `send`(시크릿은 여기 마지막 단계 env 에만) — `off`·`dry` 에서는 판정 단계가 출력을 안 써 발송 job 이 시작도 하지 않아 시크릿이 어떤 러너에도 내려가지 않는다. 문장은 base64 한 줄 출력으로만 전달된다(영문·숫자·`+/=` 뿐이라 줄바꿈·`::` 명령·식 치환 머리가 끼어들 수 없고, 발송 job 이 길이·글자 모양·UTF-8 을 다시 검사한다).
- **`pipeline/auto_notice.py`**: 읽기 전용 GitHub 클라이언트(GET 만·호출 수 상한), 가지 이름·SHA·PR 제목·본문 거르기(비밀 모양·주소·멘션·마크다운·제어 문자·방향 글자 — 점 모양 글자·단축 주소·새 도메인까지 구조로 거름, 요점 줄은 거른 뒤 자르고 다시 거름), 문장 만들기와 발송 직전 재검사, 켬 상태 읽기(엄격: `off`·`dry`·`on` 정확히 아닌 값·없음·깨짐·중복 키·큰 파일·**심볼릭 링크·폴더·장치 → 모두 off**), 병합완료 판정(부모 수·트리·변경 파일 집합·blob 내용 비교·main 검사 결론, 거짓 정상 방지).
- **검증기(`scripts/validate_repo.py`)**: 새 규칙 WF-16 — `workflow_run` 워크플로는 허용 목록(이 두 파일뿐)에서만, 쓰기 권한 0·기본 가지 체크아웃·시크릿은 마지막 단계만·외부 액션 고정 등을 강제한다. 엄격한 YAML 읽기(중복 키 오류)를 더했고(2차), 외부 접속 스캐너와 어긋나지 않게 `yaml.load` 호출을 같은 일을 하는 로더 인스턴스 호출로 바꿨다(전체 시험이 잡은 것 — 값·오류 같음).
- **켜는 법(운영자)**: `pipeline/auto_notice.json` 의 `mode` 가 기본 `off`. `dry`(판정은 하되 발송 안 함 — 첫 관측) → `on` 순으로 각각 별도 병합 부탁(T3)으로 올린다. 이 병합만으로는 알림 동작이 바뀌지 않는다.
- **시험**: 새 5모듈 273개(1차 192 → 2차 273, 삭제 0)·기존 6곳의 워크플로 열거 표를 새 파일 둘에 맞춰 늘림(강화뿐). 구현자 변이(절 단위 33 + 자동 `auto_notice.py` 527·검증기 291 + 1차 55·이음매 8)는 동등 변이 외 모두 죽었고, 퍼징 씨앗 777·1·2 × 2만 회 위반 0.

### 검증 증거
- 구현자: 1차 전체 시험 10,021개(기준선 9,829 + 새 시험 192, 지운 시험 0) 통과·2차 머리 `ddbf62b` 전체 시험 10,100개 중 3개 실패(검증기 `yaml.load` 를 외부 접속 스캐너가 표시) → WIP 11 이 고침, 건드린 모듈(스캐너 시험 일곱 모듈 포함 913개)·`validate_repo.py`(오류 0·경고 3) 통과, 파이썬 3.10 에서 새 5모듈 273개 통과, 이웃 포함 576개 무작위 순서 세 번 실패 0.
- 독립 검증(구현자와 다른 AI 둘): 안전(적대적) S 1차 pass(필수 0·권고 7·참고 9)의 권고를 2차에서 반영한 뒤 변경분 재확인 **pass**(필수 0·권고 2·참고 5). 시험 렌즈 **pass**(필수 0·권고 2·참고 7 — 새 시험 273개를 3.12·3.10 에서 실패 0·건너뜀 0 으로 직접 통과, 시작점에서 새 모듈 셋은 불러오기 실패·나머지는 빨강, 지운 시험·약해진 단언 0, 구현자 변이 83개 전부와 검증자가 새로 정한 85개·자동 표본 34개 중 생존은 동등 변이·낡은 도구·스캐너 사각지대 탐침뿐).
- 직접 확인(총괄): 병합 가지의 검사(CI)가 모두 초록일 때만 병합 부탁을 보낸다(최신 main 위 미리 검사).

### 남은 이슈 / 다음 AI 주의
- 워크플로 둘은 켜지지 않은 채다 — 켜는 변경(`dry` → `on`)은 별도 번호가 붙는 병합 부탁(T3)이고, 첫 관측은 `dry` 로 한다. 알림이 실제로 어떻게 나가는지는 `on` 전에 관측해야 한다(가짜 GitHub 응답 시험·이음매 시험 6개가 지키지만 실제 `workflow_run` 이벤트 모양은 병합 뒤 `dry` 에서 처음 만난다).
- 알려진 한계와 후속(작은 묶음으로 닫을 것 — 이번 병합을 막지 않는 권고·참고): ① 검증기 WF-16 이 YAML `on` 키의 변형 표기(`'on'` 문자열 키와 불리언 `on` 을 함께 쓰는 꼴·`oN:`)를 `workflow_run` 으로 읽지 못해 피할 수 있다(안전 재확인 권고 1) ② 알림의 '검사: 초록' 을 가지 쪽이 꾸밀 수 있다·알림에 봇 명령·전화번호 모양이 실릴 수 있다·새 시험 3모듈이 PyYAML 없이는 불러오기 오류·actionlint 를 못 돌렸다는 사실이 문서에 아직 없다(권고 2) ③ 주소 거르기의 남은 구멍(비영문 도메인 꼬리·`.md`·`.py` 도메인에 경로·포트가 붙는 꼴·`evil.com_x` 같은 경계 변형) ④ 외부 접속 스캐너가 `yaml.load` 의 로더 인스턴스 호출 모양과 `getattr(yaml, 'load')` 를 못 본다(시험 렌즈 Q-1 — 사각지대 표에 없음) ⑤ 병합 부탁의 검사 상태 판정(`runs_state`)이 실행 항목의 `head_sha`·`event` 를 교차 확인하지 않는다(Q-2 — GitHub 쿼리 필터를 믿는 가정을 시험이 못 지킴). 이 다섯은 켜기(`dry` → `on`) 전에 닫는다.
- 결함 번호는 D-398–D-405 를 모두 썼다(밴드 소진). 이어지는 갈래(BA1)는 D-406 부터이고 파이프라인 감사 처리(BP2)는 D-412 부터다.
- 이 묶음은 'AI 상주 없이 알림 유지' 방향(확인 031)의 일부이고, 경제 모드(AI 쪽 변경)의 시작은 운영자가 '프로그램 완성' 을 선언한 뒤다(`docs/AGENT_RUNBOOK.md` §8 — 병합 대기).

---

## [2026-11-23] Claude – L6c: 링크 검사의 열림 닫기 — 꺾쇠 없는 참조식 정의 줄의 영문 글머리 오탐·빈 정의 뒤 통과·CR 줄바꿈·url 따옴표 안 앞 공백·꺾쇠 뒤 공백 (T2 — 검사 코드, 약화 0)

**작업자**: Claude (구현 에이전트 — 총괄 지시서에 따라 이 PC 의 작업 폴더·가지 `ai/claude/NO-MERGE-l6c-wip` 에서 WIP 커밋 셋을 했고 검증 지적 반영 커밋 둘(문서·시험만)은 총괄이 같은 가지에 더했다. 구현자는 푸시·PR·병합 가지를 만들지 않았고 병합 가지는 총괄이 한 커밋으로 합쳤다)
**대상**: Chance 블로그 — `pipeline/edits/checks.py`(AI 수정이 새 외부 링크를 넣는 것을 막는 검사), 새 시험 `tests/test_edits_definition_lines.py`·기존 시험 `tests/test_edits_link_gaps.py` 정정, 문서 2개(`docs/DEFECT_REGISTER.md` D-393–D-397·`docs/ISSUE_EDITS.md`)
**등급**: T2 — 검사를 약하게 만들거나 오탐을 늘리지 않는 것이 최우선인 보강. `.github/`·광고 표면·`ads.txt`·공개 글·레지스트리·의존성은 바꾸지 않았다.
**목적**: 앞서 병합된 L6b(M103)가 결함 D-369 에 '열림' 으로 남긴 것을 닫는다 — ⑧ 꺾쇠 없는 참조식 정의 줄(`[1]: News: BBC 2020`·`[Update]: Line: 12`)을 앱 스킴 `news:`·`line:` 으로 읽어 새 외부 링크로 거절하던 **오탐 면** ⑨ 빈 `[a]:` 줄 뒤의 다음 정의 `[r]: //evil.example/a` 가 통과하던 틈 ① CR 단독 줄바꿈이 참조식 정의를 숨기던 틈 ② `url(' //host')` 처럼 따옴표 안 앞 공백이 프로토콜 상대 주소를 숨기던 틈. 병합 전 독립 안전 검증이 남긴 권고(L6c-R1·R2)도 같은 가지에서 반영했다.

### 변경 사항
- **오탐 면 닫기(D-393)**: 꺾쇠 없는 같은 줄 정의 `[이름]: 스킴: 값` 은 **값이 주소 모양일 때만** 외부 링크로 읽는다. 주소 모양 = 값(공백 뒤 첫 토큰)에 `/ ? = @ % & # :`·`+`·역슬래시가 있거나, 글자로 시작하는 점이 든 호스트 꼴(`evil.example`)이거나, 숫자 7개 이상이거나, IPv4 꼴이거나, ASCII 영숫자 16개 이상일 때다. `BBC`·`12`·`2026-11-22`·`120.0.6099.71` 같은 평범한 낱말·짧은 숫자·날짜·버전은 글이다. 영문 글머리 표본(검증자 12개와 정상 수정 흉내 9,028건)에서 새 거절은 0 이다.
- **빈 정의 뒤 통과(D-394)**: `]:` 뒤 줄바꿈을 건너 다음 줄 대상을 읽되, 줄 끝 스킴 뒤에 오는 **다음 정의의 머리**는 값으로 읽지 않는다 — 빈 정의 다음의 `[r]: //evil.example/a` 가 막힌다.
- **CR 줄바꿈(D-395)**: CR·CRLF 를 LF 로 통일한 뒤 정의를 읽는다(CR 단독 줄바꿈이 참조식 정의를 숨기던 시작점부터의 틈).
- **url 따옴표 안 앞 공백(D-396)**: `url(' //host')`·`url(" //host")` 처럼 따옴표 안 앞 공백·탭을 건너 프로토콜 상대 주소를 읽는다.
- **꺾쇠 뒤 공백(D-397)**: 꺾쇠 정의 `[r]: < //evil.example/a>` 의 `<` 바로 뒤 공백·탭·줄바꿈을 건너 읽는다(정규식 `(?:<\s*)?`, 시작점부터 있던 틈 — 정상 상대 경로 `[1]: < /about/>` 는 그대로 통과).
- **일부러 안 한 것**: 값이 평범한 낱말인 `tg: resolve`·`slack: open`·`ms-settings: network` 꼴은 처리기에 넘길 내용이 거의 없다고 보아 글로 둔다 — 시작점(M103)보다 약해진 입력은 이 부류뿐이다(검증자 정의 이웃 6만 1천 건에서 약해진 입력 12,096 → 4,536건, 전부 낱말 값). 렌더러가 이 줄을 링크 정의로 읽는지는 이 PC 에 렌더러가 없어 확인하지 못했다(문서에 '렌더러 확인 전 잠정'). 안 닫힌 따옴표 `url(' //host` 와 콜론 뒤 보이지 않는 글자는 D-369 열림(⑩·⑪)에 적었다.
- 구현 중 찾아 고친 둘(어느 커밋에도 없음): 같은 줄 읽기 구분을 ASCII 공백으로 좁혔다가 M103 이 막던 NBSP·VT·유니코드 공백 꼴이 풀리던 것을 줄바꿈만 뺀 모든 공백 글자로 되돌림, 주소 모양 호스트 꼴 정규식이 긴 낱말에서 제곱 시간이던 것(4만→8만 자에 1.0→4.1초)을 선형으로 고침.
- 새 시험 35개(9,794개에서 9,829개, 삭제 0 — 구현자가 센 9,826개는 3.12·3.10 목록이 같았고, 검증 뒤 총괄이 시험 3개를 더했다). 바뀐 기존 시험은 `tests/test_edits_link_gaps.py` 하나뿐이고 단언 하나가 총괄 결정 (B)에 따라 의도적으로 바뀌었다(`[{낱말}]: {낱말}: Some note` 가 '읽힘' 에서 '글' 로 — 새 시험이 같은 입력을 글로 못박는다).

### 검증 증거
- 구현자: 새 시험 32개 중 20개가 옛 코드(M103)에서 빨강(하위 시험 9,621칸)·변이 33개가 모두 죽음(생존 0·원복 sha256 일치)·고친 파일에 닿는 모듈 66개 3,259개와 문서를 읽는 39모듈 1,786개 통과·3.10 에서 edits 링크 모듈 116개 통과·`validate_repo.py` 출력은 시작점과 같음(오류 0·경고 3). 저장소 글 269편에서 옛·새가 읽는 외부 주소 같음(823개)·정상 수정 흉내 9,028건에서 새 거절 0·구조 차분 3만 건에서 oracle 불일치 0·시작점 대비 덜 읽음 0.
- 독립 검증(구현자와 다른 AI 둘 — 안전(적대적) S·시험 렌즈 Q): 1차 안전 pass(필수 0·권고 2 — 꺾쇠 없는 정의의 같은 줄 주소 모양 값 다시 막기·꺾쇠 뒤 공백)를 같은 가지에서 반영한 뒤, 변경분 안전 재확인 **pass(필수 0·권고 1)** — 문서가 약해진 부류를 실제보다 좁게 적었다는 권고를 고쳤다(WIP 4, 문서만). 시험 렌즈 **pass(필수 0·권고 1·참고 3)**: 전체 시험 9,826개를 한 번에 하나씩 모두 통과(3.12)·3.10 의 edits 485개 통과·구현자 변이 33개를 검증자 사본에서도 모두 죽임(원복 sha256 일치)·새 시험 20개가 옛 코드(M103)에서 빨강, 권고(같은 줄 정의의 스킴 대소문자 접기를 못박는 시험이 없음 — `.lower()` 를 빼도 초록)는 시험 3개를 더해 닫았고 그 변이가 5칸 빨강으로 죽음을 확인했다(WIP 5, 시험만). 지적 반영 뒤 총괄이 문서를 읽는 시험 41개 모듈과 `validate_repo.py`(오류 0·경고 3)·새 시험 모듈 35개를 다시 돌려 통과를 확인했다.
- 직접 확인(총괄): 병합 가지의 검사(CI)가 모두 초록일 때만 병합 부탁을 보낸다(최신 main 위 미리 검사).

### 남은 이슈 / 다음 AI 주의
- 열림(렌더러 확인 필요): 값이 낱말인 `[r]: tg: resolve?domain=evil` 한 줄이 실제 렌더러에서 링크 정의인지는 운영자 쪽에서 렌더링해 보아야 확정된다. 판정은 값의 첫 토큰만 보므로 낱말을 앞세운 `tg: go resolve?domain=evil` 은 글로 통과한다(처리기가 못 알아볼 가능성이 크다고 보지만 추측).
- 나머지 열림은 D-369 ①–⑪ 에 있다. 앞선 M103 항목의 '열림 둘 더 ⑧·⑨' 는 이 묶음으로 닫혔다(D-393·D-394).
- 결함 번호는 D-393–D-397 이다(지시서의 'D-370 부터' 는 D-370–D-392 가 이미 쓰여 최댓값 다음으로 정했다).

---

## [2026-11-23] Claude – DOC: 인수인계/작업내용.md 현행화 14차(WORKLOG14) — 11-14 이후 병합 M071–M103 표·11-22 대규모 진행(병합 18건)·확인 017–030 의 답·11-23 공용 PC 탄력 운영(이슈 #246)·남은 일 (T1 — 문서 한 개)

**작업자**: Claude (구현 에이전트 — 총괄 지시서에 따라 이 PC 의 작업 폴더·가지 `ai/claude/NO-MERGE-doc1-wip` 에서 WIP 커밋 셋을 했고, 독립 검증 지적의 반영 커밋 둘은 총괄이 같은 가지에 더했다. 구현자는 푸시·PR·병합 가지를 만들지 않았고 병합 가지는 총괄이 한 커밋으로 합쳤다). 기준은 블로그 main 480d072([M103] 11-23 02:56 병합)·앱 main 5ab7d64.
**대상**: Chance 블로그 — `인수인계/작업내용.md` 와 이 항목(`WORKLOG.md`). 코드·시험·설정·`.github`·광고 표면·`ads.txt`·레지스트리·글 파일·정지 변수·의존성은 바꾸지 않았다.
**등급**: T1 — 문서.
**목적**: 작업내용.md 의 진행 표·상태 표·승인 표는 11-13 20시(WORKLOG12·13) 무렵에 마지막으로 현행화됐고, 그 뒤 M071–M103 병합과 11-14–11-21 이관·5일 공백, 11-22 대규모 진행(블로그·앱 병합 18건), 11-23 운영 방침 변경(공용 PC 탄력 운영)이 있었는데 문서는 낡은 채였다. 새 AI 세션이 이 문서만 읽고도 지금 상태를 바로 알 수 있게, 낡은 곳만 바로잡고 11-14 이후를 한 곳에 모은다.

### 변경 사항
- **인수인계/작업내용.md**(+132/−25, 이 파일 한 개): 기존 줄은 낡은 값 뒤에 `(11-23 갱신: …)` 를 덧붙이거나 이름표만 바꿨고(25줄) 재배치·삭제는 0 이며 새 줄은 약 105줄이다.
  - 머리 '마지막 갱신' 줄에 새 구간 `2026-11-23 10시대(KST) — WORKLOG14` 와 기준(블로그 main·앱 main)을 맨 앞에 더하고 옛 구간·옛 기준은 이름표만 '이전' 으로 바꿨다.
  - §0-2 새 20–22번(확인 요청 줄이기·채팅 대신 메시지로 보고·공용 PC 탄력 운영 — 이슈 #246 의 안전판 CPU 85%·여유 메모리 3GB·22:30 마무리).
  - §0-3 맨 위 새 행 '11-23 현재' 와 낡은 행 10곳의 `(11-23 갱신: …)`. §0-5 새 번호 현황 줄. §0-6 새 함정 포인터 한 문단.
  - **§0-8 신설**(80줄): 지금 상태 / **병합 번호별 표(M071–M103 33행 — 번호·저장소·병합 시각·내용·PR 번호)** / 11-14–11-21 날짜별 흐름 / 11-22 대규모 진행(병합 18건 = 블로그 9 + 앱 9·글자 읽기 3단계 병합·검증 방식·검증이 잡은 것·교훈 8가지) / 11-23 운영 방침 / 남은 일(운영자 몫·AI 몫·열림 항목·이번에 못 읽은 것).
  - §1 새 첫 항목 '큰 흐름'. §2 낡은 행 4곳 주석. §3 새 47–54번(확인 017–030 의 답과 근거 이슈 번호, 54번 지금 열려 있는 것). §4 새 19번. §5 새 날짜 절 '2026-11-14 – 2026-11-23'. §6 머리 안내. §7 새 8번(긴 문서 읽는 법·§0-8 갱신 규칙).
  - §0-A 30초 카드는 4번 줄 끝에 한 문장만 덧붙였다 — 승인 목록이 2026-11-15 기준이니 확인 017–030 의 답과 현재 승인 범위의 정본은 §3 47–54번·§4 19번이라는 안내. 다른 줄·번호는 그대로.
- 모르는 것은 사실처럼 적지 않고 '확인 필요' 로 표시했다: 공개 주소의 사이트맵·피드·광고 줄 수, 저장소 변수 `PIPELINE_PAUSE` 의 현재 값, 루트 저장소 main, 그림자 실행 3회차, 해제 점검표, 앱 전체 시험 수, 옛 PC 마무리 여부, 개인 PC 의 앱 빌드 버전.
- **WORKLOG.md**: 이 항목 추가(그 밖의 줄은 바꾸지 않음).

### 검증 증거
- 구현자: 사실은 git(블로그 병합 14건·앱 병합 18건 = M072–M103 번호가 빠짐없이 한 번씩)·블로그 `WORKLOG.md` 위쪽 항목·요청 가지 알림 파일 이름(병합 번호 포함)과 진행 현황 P057–P106·확인 요청 파일·총괄 상태 노트에서 읽었다. 결함 번호 행 최댓값 D-392(블로그)·결정 번호 최댓값 D-574(앱)·블로그 전체 시험 9,794개를 직접 확인했다. `scripts/validate_repo.py` 출력이 시작점과 글자까지 같고(오류 0·경고 3), 문서를 읽는 시험 15개 모듈이 모두 통과했다. 편집 안전 점검: ASCII 물결표 134→134·웹 주소 글자 4→4·표 열 수 불일치 0·새 줄의 짝 불일치 0·편집 35곳 모두 '옛 글이 정확히 한 번' 을 확인하고 적용.
- 독립 사실 대조(구현자와 다른 읽기 전용 에이전트가 원자료를 직접 대조): 첫 판은 fix_required(필수 1 — 번호 현황·마지막 알림이 P107(R-457, 09:58) 이전 값·권고 2 — 진행 중 두 건의 09:59 이후 상태와 확인 025 소요 범위·참고 9)였다. 병합 번호별 표 33행(번호·저장소·병합 시각·PR 번호·시험 개수·결정 번호 범위를 git 제목과 기계 대조해 33/33 일치)·확인 017–030 의 답(요청 파일·상태 노트·메모리 사본)·11-22 요약 숫자(병합 18건 = 블로그 9 + 앱 9·글자 읽기 3단계 시각·앱 D-574·블로그 D-392·시험 9,794개)·재배치·삭제 없음(삭제로 잡힌 25줄 중 24줄은 순수 덧붙임, 1줄은 이름표 문구만)·금지 내용 0·문서를 읽는 시험 16개 모듈과 `validate_repo.py`(오류 0·경고 3)는 모두 사실과 맞았다. 지적은 같은 가지에서 모두 고쳤고(WIP 4, 17줄) 변경분 재확인에서 새로 쓴 문장의 시작 시각 한 토큰만 틀렸다(필수 1·참고 4) — 검증자가 '그 한 구절만 고치면 재검증 없이 통과' 로 판정해 고친 뒤(WIP 5, 한 줄) 총괄이 변경이 그 한 줄뿐인 것을 직접 확인했다(검증자의 새 보고서는 없음).
- 직접 확인(총괄): 병합 가지의 검사(CI)가 모두 초록일 때만 병합 부탁을 보낸다(최신 main 위 미리 검사). 푸시 전에 문서를 읽는 시험 모듈과 `validate_repo.py` 를 병합 가지 나무에서 한 번 더 돌린다.

### 남은 이슈 / 다음 AI 주의
- 이 문서는 11-23 10시대 스냅샷이다. 이후 상태는 §0-8 의 '지금 상태'·표 끝에 덧붙이고(§7 8번의 갱신 규칙), 시험이 못박은 낱말을 지우지 않도록 고치기 전에 `grep -rn 작업내용 tests` 로 확인한다.
- 문서의 '다음 번호'(M104·R-457 이상)는 쓴 때의 값이다. 이 묶음이 병합되면 그 번호가 쓰인다 — 새 번호는 도구(`make_request.py`·`make_merged_notice.py`)가 정한다.
- 11-23 17–18시 이후 계획된 앱·블로그 main 통합 사후 감사와 글자 읽기 켜기(운영자 확인 4가지 뒤 별도 번호 요청)는 이 묶음에 없다.

---

## [2026-11-22] Claude – L6b: 검사 규칙의 남은 틈 닫기 — 슬래시 없는 앱 스킴 링크·워크플로 식 공백 우회·image-set 제곱 시간·각주 라벨 우회 (T2 — 검사 코드, 약화 0)

**작업자**: Claude (구현 에이전트 — 총괄 지시서에 따라 이 PC 의 작업 폴더·가지 `ai/claude/NO-MERGE-l6b-wip` 에서 WIP 커밋만 했다. 구현자는 푸시·PR·병합 가지를 만들지 않았고 병합 가지는 총괄이 한 커밋으로 합쳤다)
**대상**: Chance 블로그 — `pipeline/edits/checks.py`(AI 수정이 새 외부 링크를 넣는 것을 막는 검사)·`scripts/validate_repo.py`(워크플로 규칙 WF-4), 새 시험 `tests/test_edits_link_gaps.py`·기존 시험 `tests/test_secret_scan_copy.py`·`tests/test_validate_untrusted_expr.py` 보강, 문서 3개(`docs/DEFECT_REGISTER.md` D-365–D-369·`docs/ISSUE_EDITS.md`·`docs/SECURITY_GUARDRAILS.md`)
**등급**: T2 — 검사를 약하게 만들거나 오탐을 늘리지 않는 것이 최우선인 보강. `.github/`·광고 표면·`ads.txt`·공개 글·레지스트리·의존성은 바꾸지 않았다.
**목적**: 앞서 병합된 L6(M095)의 독립 검증이 남긴 권고를 마무리한다 — ① `bitcoin:`·`tg:`·`ms-*:` 같은 슬래시 없는 앱 스킴 링크가 통과하던 것 ② 워크플로 식에서 `(`·`[` 앞 공백을 끼우면 WF-4 를 피하던 것 ③ image-set 따옴표 안 `)` 와 닫는 괄호 없는 `image-set(` 반복의 제곱 시간 ④ 2차 검증이 찾은 각주 라벨 우회(`[^]`·`[^.]`·`[^a b]` 등)와 콜론 뒤 공백 꼴.

### 변경 사항
- 앱 스킴(D-365): 앱 스킴 80개와 접두사 `ms-`·`web+` 를 눌리는 링크 자리(링크 대상·꺾쇠 대상·참조식 정의)에서 주소로 읽는다. 각주 정의 본문과 `cite` 에서는 읽지 않는다(영문 글머리 오탐 방지). 콜론 뒤 공백·줄바꿈이 오는 꼴도 눌리는 자리에서는 막는다. 각주 예외는 라벨이 kramdown 각주 ID 꼴(`[^` 뒤 ASCII 낱말)일 때만 적용한다 — `[^]`·`[^.]`·`[^a b]`·`[^각주]` 는 일반 참조식 정의로 읽어 `//` 주소와 앱 스킴을 모두 거절한다(시작점이 막던 `[^]: //host` 도 다시 막는다).
- 워크플로 식 공백(D-366): `scripts/validate_repo.py` 의 WF-4 가 `(`·`[` 앞 공백(탭·줄바꿈·유니코드 공백 포함)을 지운 이름으로 읽는다. 저장소 워크플로 전부에서 새 오류 0.
- image-set(D-367): 따옴표 안 `)` 를 읽고, 글을 한 번만 훑는 선형 방식으로 바꿔 8만 자 악성 입력이 3.5초에서 0.02초로 줄었다.
- SP-15·SP-16(D-368): 글 속 주소 끝 `_`·`~` 떼기는 하지 않았다(`_주소_` 정상 수정은 기존 호스트 검사가 이미 거절한다는 근거를 코드 주석·D-368 에 적음). 시험 경계 틈(조각 1글자·srcset 이름 경계·목록 밖 스킴 자동 링크)은 시험으로 못박았다.
- 열림 둘 더(D-369 ⑧·⑨, 안전 검증자의 권고 — 병합을 막지 않는다고 판정): ⑧ **이 묶음이 만든 오탐 면** — 꺾쇠 없는 참조식 정의 줄(`[1]: News: BBC 2020`·`[Update]: Line: 12`)을 앱 스킴 `news:`·`line:` 으로 읽어 새 외부 링크로 거절한다(막는 쪽이라 안전하지만 드문 정상 수정이 거절될 수 있다; 정의의 콜론 뒤 공백 읽기를 꺾쇠가 있을 때만으로 좁히면 닫힌다) ⑨ 시작점과 같은 틈 — 빈 `[a]:` 줄 뒤의 다음 정의 `[r]: //evil.example/a` 가 통과한다(`]:` 뒤 줄바꿈을 한 번까지만 허용하면 빈 줄 꼴이 닫힌다).
- 열림(범위 밖, D-369): 시작점부터 있던 틈 — CR 단독 줄바꿈이 참조식 정의를 숨김·`url(' //host')`·`url('ht[탭]tps://…')`·image-set 안 CSS 주석 속 `)`·목록 밖 앱 스킴(한국 서비스 처리기 포함) 등은 '열림' 으로 적었다.
- 새 시험 31개(9763개에서 9794개, 삭제 0, 3.12·3.10 같음).

### 검증 증거
- 구현자: 새 시험이 고치기 전 코드에서 빨강(1차 링크 시험 22개 중 13개·식 시험 14개, 2차 새 시험 3개·하위 시험 992개)·변이 42개가 최종 트리에서 모두 죽음(생존 0·무효 0·원복 sha256 일치)·전체 시험 3.12 21조각 9,782개 통과 + 닿는 65모듈 3,227개 통과·`validate_repo.py` 출력은 시작점과 같음(오류 0·경고 3)·저장소 글 269편과 정상 수정 수천 건에서 새 거절 0.
- 독립 검증(구현자와 다른 AI 둘, L6 검증자 겸임 SQ + 새 적대적 S): 1차 SQ pass(필수 0·권고 1), S fix_required(필수 1 — 라벨 `^` 하나뿐인 참조식 정의가 시작점보다 약해진 회귀·권고 2) → 같은 가지에서 모두 고친 뒤 변경분 재확인 **SQ pass(필수 0·권고 0), S pass**.
- 직접 확인(총괄): 병합 가지의 검사(CI)가 모두 초록(최신 main 위 미리 검사).

### 남은 이슈 / 다음 AI 주의
- 열림(범위 밖) 항목은 D-369 ①–⑥ 에 있다. 특히 CR 단독 줄바꿈이 참조식 정의를 숨기는 틈(시작점부터)은 AI 병합을 켜기 전에 닫기를 권한다(한 줄 수정).
- 목록 방식(앱 스킴 80개 + `ms-`·`web+`)을 모든 스킴을 외부로 보는 방식으로 바꿀지는 운영자 판단 사항이다(두 검증자 모두 지금은 목록 방식 유지 권고 — 바꾸면 기존 시험 두 곳의 기대값이 바뀐다).
- kramdown 이 `[^.]:` 를 참조식 정의로 읽는다는 판단과 Actions 의 비공백 보이지 않는 글자 처리는 이 PC 에 렌더러·러너가 없어 추측으로 표시했다(막는 쪽으로 가정).

---

## [2026-11-22] Claude – L7: 운영 알림이 조용히 사라지지 않게 — 약관 점검 기한 임박 경고·열린 이슈 100건 한계 쪽 넘기기·전송 재시도 보강 (T3 — 알림·워치독 코드)

**작업자**: Claude (구현 에이전트 — 총괄 지시서에 따라 이 PC 의 작업 폴더·가지 `ai/claude/NO-MERGE-l7-wip` 에서 WIP 커밋만 했다. 구현자는 푸시·PR·병합 가지를 만들지 않았고 병합 가지는 총괄이 한 커밋으로 합쳤다)
**대상**: Chance 블로그 — `pipeline/notify.py`(전송 재시도 규칙)·`pipeline/inbox.py`(모음의 약관 항목·워치독 이슈 숨김)·새 `pipeline/terms_deadline.py`(약관 점검 기한 규칙)·`scripts/ops_inbox.py`(열린 이슈 쪽 넘기기)·`scripts/watchdog.py`(목록 쪽 넘기기·약관 이슈), 새 시험 `tests/test_alert_resilience.py`(118개)·기존 시험 `tests/test_notify.py` 5곳(강화)·문서 5개(`docs/ACTIONS_GUIDE.md`·`ARCHITECTURE.md`·`OPS_INBOX.md`·`TELEGRAM_INBOX.md`·`DEFECT_REGISTER.md` D-360–D-364)
**등급**: T3(알림·워치독 코드) — 운영자 방침(세부는 추천안으로 진행하고 알리기만 함). 워크플로 파일·정책 파일·광고 표면·레지스트리는 바꾸지 않았다. 운영자 판단이 필요한 둘(약관 기한 7일 전 텔레그램 푸시·`TELEGRAM_SETUP.md` 문장 갱신)은 두 독립 검증 모두 '지금 동작 유지' 권고라 코드·설정을 바꾸지 않았다.
**목적**: 운영 알림이 조용히 사라지는 길 셋을 막는다 — ① 켜진 제공처의 약관 점검 기한이 다가와도 아무 데도 안 뜨던 것 ② 확인 필요 모음·워치독이 열린 이슈·PR 목록을 한 쪽만 읽어 100건(워치독은 50건)을 넘으면 조용히 빠지던 것 ③ 일시 오류가 연달아 두 번 나면 그 통이 영영 사라지던 것.

### 변경 사항
- 약관 점검 기한(항목 1): 켜진 제공처만, 기한 14일 전부터 확인 필요 모음의 확인 항목(알림 없음)으로, 지난 날부터는 해야 할 일로 올라 텔레그램이 간다(`pipeline/terms_deadline.py` 새 규칙, 기한 당일은 유효). 기한을 갱신하면 낡은 워치독 이슈가 새 알림으로 되살아나지 않게 모음이 허용 목록을 읽었으면 `SOURCE_TERMS_*` 워치독 이슈를 숨긴다.
- 쪽 넘기기(항목 2): 모음의 열린 이슈 조회(`fetch_issues`)와 워치독의 이슈·PR 목록 조회가 가득 차면 다음 쪽까지 읽고, 둘째 쪽 이후 오류는 올라가거나 조회 실패 항목이 된다(부분 목록으로 조용히 넘기지 않음).
- 전송 재시도(항목 3): 확실히 안 간 실패(연결 단계 오류·429)는 한 통에 최대 3번, 받았을 수 있는 실패(응답을 읽다 끊김·5xx)는 1번만(같은 통이 두 번 가는 일을 예전보다 늘리지 않음), 통마다 첫 재시도는 한 실행 상한과 별개로 보장하고 상한은 둘째·셋째 재시도에만(`extra_retries_for`: 5통 4번·3통 이하 6번·8통 0번) — 한도 1~8통에서 최악 시간이 270초 안이다(9통 이상은 별도 설계 필요 — 결정 D-362).
- 새 시험 118개(`tests/test_alert_resilience.py` 한 파일), 문서 5개와 결함 기록 D-360–D-364.

### 검증 증거
- 구현자: 새 시험이 고치기 전 제품 코드에서 23개 방법 빨강(재시도 18·SP-4 2·문서 대조 3)·변이 98개(항목 1 30·항목 2 11·항목 3 20·2차 33)가 최종 트리에서 모두 죽음·영향 모듈 3.12 묶음 A 2452개·B 2697개·3.10 1531개 통과·`validate_repo.py` 오류 0.
- 독립 검증(구현자와 다른 AI 둘, S 안전·Q 시험): **S pass(필수 0·권고 1·참고 5), Q pass(필수 0·권고 1·참고 3)** — 시험 쪽 1차 판정의 필수 1건(한 실행 재시도 상한 시험의 틈 QP-1)을 고친 뒤 변경분 재확인 둘 다 통과(마무리로 시간 상한 문구를 '8통까지'로 정정)
- 직접 확인(총괄): 병합 가지의 검사(CI)가 모두 초록(최신 main 위 미리 검사 15:09).

### 남은 이슈 / 다음 AI 주의
- **운영자 판단 대기 둘(코드·설정은 그대로)**: ① 약관 점검 기한 '다가옴'을 7일 전부터 텔레그램으로도 보낼지(추천: 지금은 유지 — 켜려면 `terms_items` 의 수준을 올리는 작은 변경이고 승인 뒤에 하는 것이 낫다; 기한은 2027-02-08 이라 2027-01-25–02-08 동안은 AI 세션이 모음을 읽고 요청으로 알리는 것을 전제로 하고, 재판독(T3) 일정을 2027-01-25 전에 잡기를 권한다) ② `.github/editorial/TELEGRAM_SETUP.md` 의 '한 번 다시 시도합니다' 문장(T3 — 이번에 안 고침, 제안 문장은 보고서 7절).
- 워치독 실행 경고 줄이 약관 경고 동안(최대 14일) 모음에 terms 항목과 따로 보인다(확인 수준·알림 없음, 시험이 못박음). 5xx 를 텔레그램이 처리한 뒤에도 주는지는 확인하지 못해 안전한 쪽(1번)으로 가정했다. 시간 상한은 가짜 시계 시뮬레이션이다(서식·버튼 대체 전송이 끼면 8통 272–280초 — 참고).
- 읽기 쪽(`getUpdates`) 재시도·GitHub 쓰기 재시도·라벨 없는 모음 이슈 보조 조회의 쪽 넘기기는 D-363 한계로 남겼다.

---

## [2026-11-22] Claude – L6: 검사 규칙 구멍 네 가지 막기 — 광고 표면 검사의 이름 바꿈·한글 이름 우회, 워크플로 run 주입 검사의 낱말 목록, 쪼갠 키의 AI 앞 점검 우회, AI 수정의 새 외부 링크 (T3 — 검증기·AI 앞 점검 = 안전 장치 코드)

**작업자**: Claude (구현 에이전트 — 총괄 지시서에 따라 이 PC 의 작업 폴더·가지 `ai/claude/NO-MERGE-l6-wip` 에서 WIP 커밋만 했다. 구현자는 푸시·PR·병합 가지를 만들지 않았고 병합 가지는 총괄이 한 커밋으로 합쳤다. 이 묶음은 문서를 안 건드려 결함 기록 네 줄은 총괄이 보고서 8절 초안대로 더했다)
**대상**: Chance 블로그 — `scripts/validate_repo.py`(AD-1 변경 파일 읽기·WF-4 위험 낱말·SEC-2 쪼갠 키 사본)·`pipeline/secret_patterns.py`(`scan_copy`·`find_secrets`)·`pipeline/edits/safety.py`(`_fold`·`_number_copies`)·`pipeline/edits/checks.py`(`external_links`), 새 시험 4파일 112개, 기존 시험 `tests/test_guardrails_precheck.py` 4줄, 결함 기록 D-350–D-353
**등급**: T3(안전 장치 코드) — 운영자 방침(세부는 추천안으로 진행하고 알리기만 함). 모든 변경이 '더하기만, 완화 금지' 방향이다. 워크플로 파일·정책 파일·광고 표면·레지스트리·기존 거절 길의 문구는 바꾸지 않았다.
**목적**: 검증기와 AI 앞 점검이 놓치던 우회 네 가지를 막는다 — ① 보호 파일을 이름만 바꿔 옮기거나 한글 이름으로 넣어도 광고 표면 검사(AD-1)에 안 걸리던 것(D-350) ② 워크플로 `run:` 주입 검사(WF-4)의 위험 낱말 목록이 좁던 것(D-351) ③ 제로폭·전각·결합 글자로 쪼갠 키·토큰이 외부 AI·이미지 검색 앞 점검과 AI 변경의 새 비밀 검사·검증기 SEC-2 를 지나가던 것(D-352) ④ AI 수정이 원문에 없던 외부 링크를 프로토콜 상대 주소·같은 호스트의 새 경로 등으로 넣던 것(D-353).

### 변경 사항
- D-350: 검증기가 변경 파일을 `--no-renames`·`-z`·`core.quotepath=false` 로 읽는다(이름 바꿈으로 치운 보호 파일과 비 ASCII 보호 경로도 걸림).
- D-351: WF-4 위험 낱말에 브랜치·태그·라벨·릴리스 이름(`github.ref_name`·`head_ref`·`event.label`·`release`·`client_payload` 등)을 더하고 대소문자·대괄호·`format()`·논리합·`toJSON`·객체 필터·동적 색인 표기도 식 안 어디서든 찾는다(저장소 워크플로 20개에는 `run:` 안 식이 없어 새 오류 0).
- D-352: 검사용 사본 `scan_copy`(원문은 그대로, 보이지 않는 글자·전각·결합 글자 제거, 한글은 NFC 재결합으로 길이 조건 오탐 없음)를 AI 앞 점검·AI 변경의 새 비밀 검사·검증기 SEC-2 에 같이 건다(저장소 모든 파일에서 새 오류 0).
- D-353: `checks.external_links` — 링크 대상을 모아 정규화한 주소를 원문과 견준다(프로토콜 상대·같은 호스트의 새 경로·`host:80@evil`·참조식 정의·srcset·탭으로 쪼갠 스킴 등 거절, 링크는 두고 글만 고친 변경은 통과).
- 새 시험 112개(`tests/test_secret_scan_copy.py`·`test_edits_new_external_links.py`·`test_validate_untrusted_expr.py`·`test_validate_ad_surface_paths.py`), 결함 기록 D-350–D-353.

### 검증 증거
- 구현자: 새 시험이 고치기 전 코드에서 빨강(scan 시험 91건 실패·외부 링크 시험 47건·식 시험 17건)·변이 118개 모두 잡힘·영향 모듈 3.12 43개 2409개와 검증기 두 모듈 195개 통과·3.10 핵심 21개 734개 통과·`validate_repo.py` 오류 0·경고 2(기존).
- 독립 검증(구현자와 다른 AI 둘, S 안전·Q 시험): **S pass(필수 0·권고 3·참고 2), Q pass(필수 0·권고 1·참고 3)** — 1차 판정의 필수 1건씩(안전: 속성·스킴 표 시험의 틈 SP-1, 시험: 한글 client_secret 오탐 QP-1 — NFC 재결합)을 고친 뒤 변경분 재확인 둘 다 통과
- 직접 확인(총괄): 병합 가지의 검사(CI)가 모두 초록(최신 main 위 미리 검사 15:08).

### 남은 이슈 / 다음 AI 주의
- 같은 `git diff --name-only` 읽기를 쓰는 AI 병합 보조 도구(`merge_guard.py`·`mk_lane_merge*.py`)와 `edits/runner.py` 의 `verify_staged` 는 이번 범위 밖이라 그대로다 — AI 병합을 켜기 전에 `-z --no-renames` 로 고치는 작은 T1 묶음이 필요하다.
- WF-4 는 `run:` 만 싱크로 보고 낱말 목록 방식이라 목록 밖 칸(`github.event.pusher` 등)은 지나간다 — `github.event` 아래를 '안전 목록 밖은 전부 오류' 로 뒤집는 후속이 근본 해결이다(저장소 워크플로는 run 안에 식이 없어 급하지 않음).
- 쪼갠 키 점검은 모양만 닮은 다른 문자·base64·거꾸로 쓴 키를 못 막고, `llm.mask`·텔레그램·요청함·`inbox` 앞 점검은 아직 원문 그대로다(후속 묶음).
- `mailto:`·`tel:` 은 외부 링크로 안 봐 AI 수정이 연락처 주소를 바꾸는 것은 이번에도 못 막는다(옛 동작 유지 — 막으려면 `_NOT_EXTERNAL_SCHEMES` 에서 빼고 `_OPEN_SCHEMES` 에 더하고 표 시험을 함께 고친다).
- 문서(`docs/SECURITY_GUARDRAILS.md` G-A2·G-C6 행, `docs/ISSUE_EDITS.md` 52행·§7)에 새 동작을 덧붙이는 일은 이번 병합에 넣지 않았다(후속 T1 문서 묶음).

---

## [2026-11-22] Claude – AP1: 공개 화면 파일 손보기 네 가지 — 글 표·글 사진·홈 제목 글자·홈 자동 갱신 주기 (T3 — 광고 표면 경로, 확인 015 의 항목 1)

**작업자**: Claude (구현 에이전트 — 총괄 지시서에 따라 이 PC 의 작업 폴더·가지 `ai/claude/NO-MERGE-ap1-wip` 에서 WIP 커밋만 했다. 구현자는 푸시·PR·병합 가지를 만들지 않았고 병합 가지는 총괄이 한 커밋으로 합쳤다 — 광고 표면 PR 은 커밋 한 개)
**대상**: Chance 블로그 — `_layouts/post.html`(글 표 규칙 네 줄·본문 사진 loading lazy)·`index.html`(홈 제목 글자 이스케이프·자동 갱신 주기 10분), 새 시험 `tests/test_post_layout.py`(29개)·`tests/test_home_script.py`(32개), 결함 기록 D-380–D-384
**등급**: T3(광고 표면 경로) — 승인 근거는 운영자의 확인 015(2026-11-13, 이슈 #195) 항목 1이다. 광고 줄(`index.html` 7–8행)·`<head>`·`_includes`·`_config.yml`·`ads.txt`·다른 레이아웃·`assets`·`posts.json`·`.github` 는 한 글자도 바꾸지 않았다(실제 빌드 전후 비교로 확인).
**목적**: 공개 화면 파일 네 가지를 손본다 — ① 글 안의 표가 어두운 글 카드 위에서 줄마다 안 보이던 것(F103) ② 글 본문 사진에 loading lazy(F099) ③ 홈 글 카드·추천 글·모달이 글에서 온 글자를 HTML 에 넣기 전에 이스케이프(F097) ④ 홈 자동 갱신 주기 1분 → 10분(F098).

### 변경 사항
- 글 표(F103, `_layouts/post.html`): 글 본문 안으로 한정한 표 규칙 네 줄 — 글자 #e2e8f0·머리 칸 #1e293b/#f8fafc·짝수 줄 #162033(모든 칸의 글자·바탕 대비 5.75 이상), 표는 block + overflow-x auto 로 휴대폰에서 자기 안에서만 가로 스크롤.
- 글 사진(F099, `_layouts/post.html`): 본문 출력이 `post_body`(본문의 img 에 loading lazy 를 붙인 값)를 거친다. 공개 페이지의 공백은 한 글자도 늘지 않는다.
- 홈 제목 글자(F097, `index.html`): 글 카드·추천 글·모달 태그가 글에서 온 글자(제목·분야·태그·주소·사진 주소·언어·날짜)를 HTML 에 넣기 전에 `escapeHtml()` 로 바꾼다(14줄 21곳). `previewText` 는 이미 엔티티라 바꾸지 않는다.
- 홈 자동 갱신(F098, `index.html`): 보이는 탭이 1분마다 받던 큰 글 목록을 10분마다(`setInterval` 600000)로, 화면 문구 두 곳도 10분으로. 수동 새로고침 단추와 탭 복귀 즉시 갱신은 그대로.
- 새 시험 61개 + 결함 기록 D-380–D-384.

### 검증 증거
- 구현자: 새 시험이 고치기 전 코드에서 28개 빨강(33개 초록은 바뀌면 안 되는 것의 지킴이·도우미 자체 점검)·변이 77개(처음 31개 + 독립 검증이 찾은 틈·더한 시험을 겨눈 46개) 중 74개를 잡음(남은 셋은 칸 사이 테두리·여백·테두리 색 같은 외형 속성이라 일부러 안 막음)·Node 가 없는 환경에서도 홈 변이 42개 중 39개 잡음·핵심 4모듈 103개 3.12·3.10 통과·결함 기록을 읽는 문서 시험 15모듈 454개 통과·`validate_repo.py` 오류 0·광고 줄 소스 비교 OK.
- 독립 검증(구현자와 다른 AI, S 안전·Q 시험 두 명): **둘 다 pass(필수 0)** — S 권고 4·참고 8, Q 권고 5·참고 8. 권고(Liquid 블록에 갇힌 assign·더 센 선택자나 흰 바탕이 표 글자색을 덮는 경우·모달 innerHTML 직접 대입·Node 없는 환경의 틈·갱신 계기 추가 등)는 모두 시험으로 막았다(시험 38→61개, 변경분 재확인).
- **실제 Jekyll 빌드 전후 비교**(총괄, 병합하지 않는 임시 가지에서 main 과 이 갈래 머리를 공식 빌드 액션으로 각각 빌드): 파일 56→56개·사이트맵 주소 45→45개(같은 목록 — `lastmod` 두 줄만 두 체크아웃 시각 차이)·글 페이지 38→38개. 달라진 파일은 홈 1개와 글 페이지 38개뿐이고 about·privacy·contact·categories·posts.json·feed.xml·robots.txt 는 바이트까지 같다. 홈 `<head>` 앞 해시 같음·adsbygoogle 개수 1→1·모든 페이지의 광고 줄 전부 같음. 글 페이지에서 달라진 줄은 표 규칙 네 줄(38편 모두)과 일부 본문 사진의 loading lazy 뿐, 홈에서 달라진 줄은 갱신 문구 1분→10분과 `escapeHtml` 정의·템플릿 적용뿐이다.

### 남은 이슈 / 다음 AI 주의
- 테마(minima)의 실제 표 CSS 렌더·실제 사진 지연 로딩 동작은 병합 뒤 눈으로 확인한다(빌드 비교는 HTML 차이까지).
- F098 은 큰 목록을 통째로 받는 방식 자체는 그대로다(가벼운 목록 파일·조건부 요청은 별도 묶음) — 신선도가 최대 10분 늦다. 표를 block 으로 바꾼 데 따른 알려진 접근성 제약이 있다(D-384 한계).
- 비교 도우미는 보고서 폴더 `tools/compare_built_sites.py` 에만 있고 저장소 `scripts/` 에는 더하지 않았다(깊이 1 복제에서는 `fetch-depth: 0` 이나 `--base-source` 안내를 한다).

---

## [2026-11-22] Claude – AP17: 개인 정보 표현 정리 — 문서·기억 사본·옛 지시서의 이름·메일을 역할 말로 바꾸고 다시 들어오지 않게 지키는 시험 (T1 + 승인 표시 — 확인 015 의 AP17 F127·F129)

**작업자**: Claude (구현 에이전트 — 총괄 지시서에 따라 이 PC 의 작업 폴더·가지 `ai/claude/NO-MERGE-ap17-wip` 에서 WIP 커밋만 했다. 구현자는 푸시·PR·병합 가지를 만들지 않았고 병합 가지는 총괄이 한 커밋으로 합쳤다)
**대상**: Chance 블로그 — 기억 사본 3개·`docs/SESSION_START.md`·도구 안내와 옛 지시서·보고 8개의 이름·메일 줄, `tests/test_validate_repo.py` 한 줄(시험 값), 새 시험 `tests/test_personal_expressions.py`(23개), `인수인계/AI_기억/README.md` 규칙 한 줄, `docs/DEFECT_REGISTER.md` D-392
**등급**: T1 + 승인 표시(일반 표시 — 광고 표면 아님) — 승인 근거는 운영자의 확인 015(2026-11-13, 이슈 #195)에서 추천대로 승인한 열두 가지 중 12번(AP17 F127·F129)이다. 코드·정책 파일·`.github`·레지스트리·광고 표면 변경 0. 이 기록·커밋 메시지·시험·보고서 어디에도 운영자의 이름·메일 값을 쓰지 않았다(종류와 위치만).
**목적**: 저장소의 문서·기억 사본·옛 지시서에 사람 이름·개인 메일이 값으로 들어 있던 곳(조사 표 1–8)을 역할 말('운영자'·'저장소 소유자'·'운영자 계정')로 바꾸고, 같은 값이 다시 들어오면 시험이 빨개지게 한다.

### 변경 사항
- 이름·메일이 든 줄(13개 파일 14줄)을 역할 말로 바꿈 — 기억 사본 3개(`user-profile.md`·`dev-environment-notes.md`·`desktop-repo-chanceblog-desktop.md`)·`docs/SESSION_START.md`(작성자 예시를 자리표시 '이름 <메일>' 모양으로, 명령은 그대로)·`인수인계/도구/README.md`·`인수인계/도구/work/` 의 옛 지시서·보고 7개·`tests/test_validate_repo.py` 한 줄(시험 값 → 일반 값 `Human Author` / `human@example.com`, 같은 튜플의 단언은 그대로).
- `인수인계/AI_기억/README.md` '쓰는 법' 6번 한 줄: 사람 이름·메일은 쓰지 않고 역할 말로 쓴다(고치지 않는 기록 사본 규칙의 유일한 예외로 적음).
- `docs/DEFECT_REGISTER.md` D-392 한 행(낮음, 해결 — 한계 포함).
- 새 시험 `tests/test_personal_expressions.py` 23개: 공개 설정의 연락처 메일·도구의 고정 작성자(이름·메일)가 문서·기억 사본·옛 지시서·시험 값에 다시 나오면 빨강 / 문서의 메일 모양은 허용 목록(example.com·noreply·기관 대표 메일 하나)에서만 통과 / 면제 목록은 값이 실제로 든 경로와 허용하는 값의 종류로만 / 훑는 범위는 사람이 쓰는 폴더의 이진이 아닌 모든 파일. 값은 프로그램이 저장소의 도구 파일과 공개 설정에서 읽어 비교에만 쓰고 실패 메시지에도 경로·종류만 싣는다.

### 검증 증거
- 구현자: 새 시험이 고치기 전 코드에서 빨강(12개 시점 8개)·변이 35개(1차 15개 모두 빨강, 2차 새 20개 중 15개 빨강, 검증자의 생존 11개 중 10개 빨강 — 남은 하나는 이름 뒷글자만 쓰는 우회라 모양으로 못 막는 설계 한계로 D-392 에 적음)·관련 묶음 98개 3.12·3.10 통과·`validate_repo.py` 오류 0·바뀐 파일·메시지·보고서의 값 검색 0건.
- 독립 검증(구현자와 다른 AI 한 명, 안전·시험 겸임): **pass(필수 0·권고 3 = 시험 틈 SP-1·SP-2·SP-3, 값 유출 0)** — 반영: noreply 허용을 좁혀(지역 부분이 정확히 noreply 류이거나 GitHub 가림 도메인일 때만) 편지함 별칭을 빨강으로, 훑는 파일을 확장자 목록에서 이진 파일만 빼고 모두로 넓혀 `.sh`·확장자 없는 파일·점 파일도, 면제를 경로와 허용하는 값의 종류로 좁힘(공개 설정은 `email` 키 줄에만, 도구 시험 파일은 이름만).
- 직접 확인: `.github`·정책 파일·레지스트리·광고 표면·`_posts` 공개 글 변경 0, 새 외부 접속 코드 0.

### 남은 이슈 / 다음 AI 주의
- **공개 이력의 과거분은 안 지워진다**(이미 푸시된 커밋·병합 가지·PR 본문에 값이 남음) — 이 변경의 효과는 앞으로의 파일에만 있다.
- 도구 코드의 고정 작성자(AP18)·`tests/test_handoff_tools.py` 의 기대 작성자·'회사 PC' 서술·공개 설정 `_config.yml` 의 연락처 메일(F078 후보)은 그대로다 — 새 시험의 면제 목록에 경로와 값의 종류로 적혀 있고, 그 값이 없어지면 시험이 빨개져 목록에서 빼게 한다.
- 새 최상위 폴더가 생기는 변경과 합쳐지면 시험의 `TREES`·`SKIP_DIRS` 에 이름을 적어야 초록이다.
- 문서에 허용 밖 메일 모양(개인 메일)이나 이 두 값이 새로 들어오면 시험이 빨개진다 — 의도한 동작이지만 병합 순서에서 놀랄 수 있다(예시 메일은 example.com 으로).

---

## [2026-11-22] Claude – AP16: 발행 정지를 풀 때의 절차 한 줄 — 운영 확인 문서(OPS_INBOX §10-3)에 새 문단 하나 (T1 성격 — 문서+시험, 확인 015 의 AP16 F047 한 항목)

**작업자**: Claude (구현 에이전트 — 총괄 지시서에 따라 이 PC 의 작업 폴더·가지 `ai/claude/NO-MERGE-ap16-wip` 에서 WIP 커밋만 했다. 구현자는 푸시·PR·병합 가지를 만들지 않았고 병합 가지는 총괄이 한 커밋으로 합쳤다)
**대상**: Chance 블로그 — `docs/OPS_INBOX.md` §10-3 새 문단 하나, 새 시험 `tests/test_resume_step_docs.py`(26개), 문서 `docs/DEFECT_REGISTER.md` D-390 한 행
**등급**: T1 성격(문서+시험) — 승인 근거는 운영자의 확인 015(2026-11-13, 이슈 #195)에서 추천대로 승인한 열두 가지 중 AP16 의 F047 한 항목이다. 코드·정책 파일·`.github`·레지스트리·광고 표면·기존 시험 변경 0.
**목적**: 발행 정지(`PIPELINE_PAUSE`)를 풀 때 순서(변수는 운영자만 지움 → 정책 선언 끄기는 AI 가 미리 준비하고 운영자가 병합 → 워치독은 따로 움직임)와 그 사이에 확인 필요 모음에 보이는 항목을 한 문단으로 미리 적어 둔다.

### 변경 사항
- `docs/OPS_INBOX.md` §10-3 '해제 점검표의 위치' 문단 바로 아래에 새 문단 하나(표 줄이 아니고 기존 문장은 한 글자도 안 바꿈): ① 변수 `PIPELINE_PAUSE` 는 운영자만 지운다 ② 변수를 지우는 날에 맞춰 정책 파일의 `planned_pause.active` 를 끄는 한 줄 변경을 AI 가 미리 준비하고 운영자가 병합한다(AI 는 병합하지 않는다) ③ 선언은 확인 필요 모음만 읽고 워치독은 읽지 않는다 — 한쪽만 하면 모음에 `pause:unset`(확인 항목, 알림 없음) 또는 `pause`(해야 할 일, 알림 가능) 항목이 남고 둘 다 마치면 사라진다(알림을 줄이려면 변수를 먼저 지우고 이어서 병합) ④ 해제 직후 첫 워치독 점검에서 마지막 글이 오래됐으면(Chance 36시간, 제한 재개 잠금을 켠 뒤엔 204시간) STALE(심각)이 새로 열려 그 실행이 빨갛게 끝날 수 있고 새 글이 나오면 자동으로 닫힌다.
- `docs/DEFECT_REGISTER.md`: D-390 한 행(낮음, 해결) — '해결 계획' 칸에 해제 점검표 본체('16항목 증거 한 장')가 아직 없다는 열린 일과 STALE 한계를 정직하게 적음.
- 새 시험 26개: 문단의 위치·모양(한 번·§10-3 안·표 줄 아님·§10-11 표는 6줄 그대로), 규칙(운영자만 지움·AI 는 변수를 만지지 않음·허용 문구 밖의 AI 언급 금지·정책 파일이 운영자 전용 병합 목록임), 코드 사실(항목 id·알림 수준·읽는 코드는 확인 필요 모음 둘뿐·STALE 기준 36/204시간·워치독 빨간 실행)을 문서와 코드에 묶음.

### 검증 증거
- 구현자: 새 시험이 문단이 없는 문서에서 16개 중 13개 빨강(초록 3은 사전 조건)·변이 21개 모두 빨강·영향 모듈 34개 묶음(2263개) 통과(첫 실행의 빨강 1개는 새 시험이 병합 정책 모듈을 불러 생긴 것 → 고침)·3.12 와 3.10 모두 통과·`validate_repo.py` 오류 0.
- 독립 검증(구현자와 다른 AI 한 명이 안전·시험 겸임): **pass(필수 0·권고 2·참고 8)** — 권고 둘(규칙 위반 문장 검사를 '허용 문구 밖의 모든 AI 언급 금지'로 넓힘·끝 절 '새 글이 나오면 자동으로 닫힙니다' 를 가이드 3-9 와 같은 말로 못박고 가짜 클라이언트로 동작까지 묶음)과 참고 일부를 반영해 시험 16개 → 26개로 늘리고 변경분을 다시 확인했다(델타 시험 통과).
- 직접 확인: `.github`·정책 파일·레지스트리·광고 표면·기존 시험·골든 변경 0, 새 외부 접속 코드 0.

### 남은 이슈 / 다음 AI 주의
- **이 절차(정책 선언 끄기)는 해제 직후 첫 워치독의 STALE 알림·빨간 실행을 막지 않는다** — 확인 015 11번이 이유로 든 효과는 워치독 쪽 별도 설계(예: 해제 직후 일정 시간 STALE 유예 — 코드 변경, 새 승인 필요)가 있어야 얻어진다. 문단과 D-390 은 선언 끄기와 STALE 을 따로 움직인다고 정직하게 적었다. 필요하면 운영자 결정.
- 정책 파일을 실제로 끄는 변경(해제하는 날의 미리 준비한 변경)은 만들지 않았다(문서만). 해제 점검표 본체('16항목 증거 한 장')도 아직 없다(D-390 에 열린 일로 적음).
- `pipeline/ops_inbox_policy.json` 은 AI 병합이 켜져도 운영자가 직접 병합하는 목록이다(AI_MERGE_POLICY 7-2절 4·5번).

---

## [2026-11-22] Claude – AP4: 계산 글 출처 목록에 '원자료 파일' 안내 한 줄 — 출처 주소가 `.json` 일 때만 (T3 — 공개 글 틀 문구, 확인 015 의 AP4 F106 한 항목)

**작업자**: Claude (구현 에이전트 — 총괄 지시서에 따라 이 PC 의 작업 폴더·가지 `ai/claude/NO-MERGE-ap4-wip` 에서 WIP 커밋만 했다. 구현자는 푸시·PR·병합 가지를 만들지 않았고 병합 가지는 총괄이 한 커밋으로 합쳤다)
**대상**: Chance 블로그 — `pipeline/recipes.py`(안내 문구 상수·`.json` 접미사·`is_data_file_url`), `pipeline/fact_assembler.py`(출처 목록 조립에 조건부 한 줄), 새 시험 `tests/test_source_file_note.py`(16개), 문서(`docs/FACT_PATH.md` 179줄 한 문장·`docs/DEFECT_REGISTER.md` D-385–D-387)
**등급**: T3(공개 글 틀 = 글 문구) — 승인 근거는 운영자의 확인 015(2026-11-13, 이슈 #195)에서 추천대로 승인한 열두 가지 중 AP4 의 F106 한 항목이다. `.github`·레지스트리·광고 표면·공개 글·기존 시험·골든 변경 0.
**목적**: 계산 글의 '## 출처' 절의 링크가 사람이 읽는 화면이 아니라 제공처의 원자료 파일(`.json`)을 가리킨다는 것을 독자에게 미리 알린다.

### 변경 사항
- `pipeline/recipes.py`: 안내 문구 `SOURCE_FILE_NOTE`·`SOURCE_FILE_SUFFIXES = (".json",)`·`is_data_file_url(url)`(쿼리·조각·대문자·빈 값·None 을 다루는 작은 함수). `pipeline/fact_assembler.py`: 출처 목록 조립에서 주소가 `.json` 일 때만 링크 줄 바로 아래에 안내 줄을 더한다. 결과: 출처 절이 '링크 줄 / 원자료 안내 줄 / 이용 조건 줄'(NOAA 제품 주소일 때). 골든 9편(`example.invalid` 꼴 주소)은 바이트 그대로.
- 시험 16개: NOAA 제품 여섯 주소로 조립한 글에 안내 정확히 한 번·위치(링크 바로 다음·이용 조건 앞)·확장자 없는 주소에는 없음·안내 문구가 규칙(숫자·영문·금지어·60자 이하·`split_story` 가 목록 안에 둠)을 지킴·`is_data_file_url` 경계.
- 문서: `docs/FACT_PATH.md` 179줄 글 뼈대 설명에 새 안내 줄 한 문장, `docs/DEFECT_REGISTER.md` D-385(해결)·D-386(숫자·영문이 섞이면 기존 시험이 못 잡던 결함 서술)·D-387(알려 둔 한계 ① – ⑥).

### 검증 증거
- 구현자: 새 시험이 고치기 전 코드에서 빨강(13개)·변이 15개 모두 빨강·영향 모듈 3.12 435개·3.10 435개 통과(레지스터를 읽는 시험 3.12 1012개·3.10 345개)·`validate_repo.py` 오류 0.
- 독립 검증(구현자와 다른 AI 한 명이 안전·시험 두 관점): **pass(필수 0·권고 2·참고 4)** — 변경이 4개 파일 219줄 추가·삭제 0임을 직접 확인, 시작점과 머리에서 540건을 조립해 `.json` 주소 252건만 안내 한 줄이 달랐고 288건은 모든 칸이 같음, 품질 Gate·얇음 측정·본문 첫 문단 링크 전후 같음, 구현자 변이 13개 전부 죽음(검증자 변이 17개 중 14개 죽음·3개 생존이 권고 근거), 3.12 영향 모듈 약 1,960개·3.10 이웃 7개 모듈 272개 통과. 권고 두 가지를 반영한 뒤 변경분을 다시 확인(시험 16개·`test_fact_assembler` 65개 통과).
- 직접 확인: `.github`·레지스트리·광고 표면·공개 글·기존 시험·골든 변경 0, 새 외부 접속 코드 0.

### 남은 이슈 / 다음 AI 주의
- 공개된 계산 글이 아직 없다(발행 정지) — 영향은 발행을 다시 켠 뒤 첫 글부터다.
- D-387 한계: 호스트가 `.json` 으로 끝나는 경로 없는 주소는 참으로 판정되지만 품질 Gate 가 그런 주소를 `QG5-COMPANY` 로 보류해 실제 글에서는 나오지 않는다. 본문 첫 소개 문단의 `[공식 자료](주소)` 링크와 `.json` 밖의 확장자는 승인 범위 밖이라 안 바꿨다.
- 저장소의 AI 병합 분류기(현재 꺼져 있음)가 이 PR 을 `ai_ok` 로 읽는다 — 공개 글 문구가 든 모듈(`pipeline/recipes.py`·`fact_assembler.py`)을 운영자 전용으로 둘지 AI 병합을 켜기 전에 정해야 한다.

---

## [2026-11-22] Claude – AP5: '계산이 값을 더하는 글' 판정 기준 문서(`docs/FACT_PATH.md` §16-8) + 가드 시험 — 코드 0줄 (T1 성격, 확인 015 의 AP5 F104 한 항목)

**작업자**: Claude (구현 에이전트 — 총괄 지시서에 따라 이 PC 의 작업 폴더·가지 `ai/claude/NO-MERGE-ap5-wip` 에서 WIP 커밋만 했다. 구현자는 푸시·PR·병합 가지를 만들지 않았고 병합 가지는 총괄이 한 커밋으로 합쳤다)
**대상**: Chance 블로그 — `docs/FACT_PATH.md`(끝 줄 바로 앞 `### 16-8.` 한 절), `docs/DEFECT_REGISTER.md`(D-388·D-389), 새 시험 `tests/test_s2c_value_rule.py`(22개)
**등급**: T1 성격(문서 + 시험) — 승인 근거는 운영자의 확인 015(2026-11-13, 이슈 #195)에서 추천대로 승인한 열두 가지 중 AP5 의 F104 한 항목이다. 제품 코드(`pipeline/`)·`docs/S2C_PLAN.md`·`.github`·광고 표면·레지스트리·기존 시험 변경 0.
**목적**: 계산 글이 '값을 더하는 글'인지(표를 훑어도 얻는 값뿐인 글을 후보에서 빼는 기준)를 문서로 정하고, 그 기준이 코드의 측정(`c_units`)·후보 제외 목록(`HELD_SPEC_IDS`)과 어긋나지 않게 시험으로 지킨다. 발행 재개 조건 넷째('계산이 값을 더하는 글만')의 판정 기준이다.

### 변경 사항
- `docs/FACT_PATH.md` §16-8: 더하는 것(큰 단위로 모으기·표에 없는 앞 기간·작년 같은 때와 견주기·정해 둔 기준과 견준 개수·순위·마지막으로 낮았던 때 같은 위치 계산)과 더하지 않는 것(표에 이미 보이는 서너 값의 최댓값·최솟값·평균·차이뿐)을 가르고 글감별 판정 표를 둔다. 경계 글감(일별 Kp·일별 흑점수)은 막지 않으며 `c_units` 0 거절 코드 게이트는 범위 밖임을 밝힌다.
- 시험 22개: 골든 6편의 `c_units`(일별 Kp 0·일별 흑점수 0·월별 흑점수 4·Kp 폭풍 5·플레어 4·등급 현황 0)·`HELD_SPEC_IDS`·`C_FORMULAS` 와 문서 표의 일치, 판정 기준 문장의 순서와 뜻(머리말·항목·'경계' 근거) 고정, 문서 규칙 준수.
- 결함 기록 D-388(문서 기준)·D-389(시험이 못 보는 한계).

### 검증 증거
- 구현자: 새 시험이 고치기 전 코드에서 빨강(13개)·변이 19개 모두 빨강·영향 시험(문서 시험 9개 모듈 201개·레지스터를 읽는 시험 1141개 3.12, 3.10 201개와 367개) 통과·`validate_repo.py` 오류 0.
- 독립 검증(구현자와 다른 AI 한 명이 안전·시험 두 관점): **pass(필수 0·권고 4·참고 6)** — 변경이 문서 2개와 새 시험 1개뿐임을 직접 확인, 글감별 측정값·`HELD_SPEC_IDS`·`C_FORMULAS`·`MIN_DISTINCT_FORMULAS`·재개 조건 넷째를 독립 도구로 다시 재서 문서와 한 글자도 안 어긋남, 구현자 변이 17개 전부 죽음, 안 겨눈 곳 변이 9개는 모두 생존이어서(낱말 존재만 보는 시험의 틈) 권고 반영. 권고 네 가지를 모두 반영한 뒤 변경분 재확인.
- 직접 확인: `test_s2c0_docs`·`test_s2c1_docs`(끝 줄 '설계 요약'·'## 16.' 이 마지막 '## ' 절·`S2C_PLAN.md` 크기)가 그대로 통과.

### 남은 이슈 / 다음 AI 주의
- 경계·해당 판정(사람이 정한 것)이 맞는지는 시험이 못 본다 — 시험은 판정 표를 못박고 측정값·후보 제외 목록과의 일관성만 기계로 지킨다. 판정을 바꾸려면 문서 §16-8 과 시험을 함께 고친다.
- `c_units` 가 0 이면 후보에서 거절하는 코드 게이트는 이번 범위 밖이다(후보를 조용히 줄이므로 운영자 판단이 필요 — 어느 글감이 멈추는지 표로 알려야 한다: 일별 Kp·일별 흑점수·등급 현황 셋).
- 등급 현황(`scales_weekly`)은 표만 옮기는 글감이라 이미 후보에서 빠져 있다. 풀려면 등급 틀(R06)에 `C_FORMULAS` 의 식(F03·F04·F11·F14·F16·F17·F18)을 쓰는 문장이 생겨 `c_units` 가 1 이상이 되는 것을 확인한 뒤 `HELD_SPEC_IDS` 에서 빼는 별도 T2 변경이 필요하다.

---

## [2026-11-22] Claude – AP6b: 사이트 게시 가지 가드 — `pages.yml` 게시(deploy) 잡에 `if: github.ref_name == github.event.repository.default_branch` 한 줄 (T3 — `.github` 워크플로 한 줄, 확인 015 의 AP6 F113 한 항목)

**작업자**: Claude (구현 에이전트 — 총괄 지시서에 따라 이 PC 의 작업 폴더·가지 `ai/claude/NO-MERGE-ap6b-wip` 에서 WIP 커밋만 했다. 구현자는 푸시·PR·병합 가지를 만들지 않았고 병합 가지는 총괄이 한 커밋으로 합쳤다)
**대상**: Chance 블로그 — `.github/workflows/pages.yml`(게시 잡 `if:` 한 줄), 새 시험 `tests/test_pages_branch_guard.py`, 기존 시험 `tests/test_chance_draft_workflow.py` 한 곳(단언 더하기), 문서 3곳(`docs/AGENT_RUNBOOK.md` pages.yml 행·`docs/DEFECT_REGISTER.md` D-375·D-376)
**등급**: T3 — 승인 근거는 운영자의 확인 015(2026-11-13, 이슈 #195)에서 추천대로 승인한 열두 가지 중 AP6 의 F113 한 항목이다. 빌드 잡·권한·트리거·동시성·시크릿·액션 고정값·다른 워크플로·저장소 설정 변경 0.
**목적**: `pages.yml` 은 push 트리거만 `main` 으로 제한돼 있어서 수동 실행(`workflow_dispatch`)과 Chance 두 워크플로의 배포 요청(`gh workflow run pages.yml --ref`)은 어느 가지에서든 빌드하고 공개 사이트에 게시할 수 있었다 — 기본 가지가 아니면 게시하지 않게 한다.

### 변경 사항
- `pages.yml`: 게시(deploy) 잡에 `if: github.ref_name == github.event.repository.default_branch` 한 줄. 기본 가지가 아닌 가지의 수동 실행은 빌드만 돌고 게시·반영 확인은 건너뛴다. main push 의 정상 배포는 그대로.
- 시험: 새 `test_pages_branch_guard.py` 16개(워크플로를 읽어 가드 존재·식이 기본 가지 비교·평가기로 여러 입력 확인·문서 문장 고정), 기존 `test_pages_deploy_is_untouched` 에 단언 10개를 더함(약화 0).
- 문서: 절차서 pages.yml 행에 '기본 가지가 아닌 가지의 수동 실행은 빌드만(D-375)'과 병합 뒤 점검 방법, `docs/DEFECT_REGISTER.md` D-375(해결)·D-376(열림 — 다른 가지의 수동 실행이 진행 중인 main 게시를 `concurrency` 로 취소할 수 있음).

### 검증 증거
- 구현자: 새 시험 고치기 전 코드에서 빨강(첫 판 23개 중 17개)·변이 32개 중 31개 빨강(생존 1은 같은 뜻의 변형)·3.10 7개 모듈 362개·3.12 8개 모듈 681개 통과·`validate_repo.py` 오류 0.
- 독립 검증(구현자와 다른 AI 한 명이 안전·시험 두 관점): **pass(필수 0·권고 4·참고 10)** — 변경이 `if:` 한 줄과 새 시험·문서뿐임을 직접 확인, 거짓 건너뜀(false skip) 위험은 낮음(push 경로는 `auto-pr.yml` 이 같은 `default_branch` 속성으로 PR #148 을 실제로 만든 기록이 근거, `workflow_dispatch` 경로만 저장소 안 관측 증거가 없음), 구현자 변이 29개와 강화 시험 단독 변이 12개 전부 죽음. 권고 네 가지(병합 뒤 dispatch 경로 관측·건너뜀 때 되돌리는 방법·문서 시험의 뜻 뒤집기 틈·강화 시험 틈)를 모두 반영한 뒤 변경분을 다시 확인(문서 시험 16개·`test_agent_docs` 33개 통과).
- 직접 확인: `.github/` 변경은 `pages.yml` 한 줄뿐, 다른 워크플로·권한·시크릿·액션 고정값 변경 0, 새 외부 접속 코드 0.

### 남은 이슈 / 다음 AI 주의
- **병합 뒤 반드시 확인**: 첫 main push 의 세 잡(빌드·게시·반영 확인)이 모두 초록이고 건너뜀이 아닌지, 그리고 main 에서 수동 실행(`Run workflow`)을 한 번 눌러 `사이트 게시` 가 건너뜀이 아닌지(`python scripts/github_status.py jobs <실행 번호>` — `main` 모드는 실행 결론만 세서 건너뜀을 못 알아챈다). 가드가 main 에서 거짓이면 게시가 조용히 멈추고 워치독도 못 본다 — 그때의 복구 길은 이 병합을 되돌리는 PR 하나뿐이다.
- D-376(열림): `pages.yml` 의 `concurrency`(그룹 `github-pages`, `cancel-in-progress: true`)는 가지를 가리지 않아 다른 가지의 수동 실행이 진행 중인 main 게시를 취소할 수 있다 — 승인 밖이라 이번에 안 고쳤다.
- `main` 글자가 흩어져 있는 다른 곳(`scripts/watchdog.py:45`·`guardrails.yml`·`sync-issue-form.yml`)은 바꾸지 않았다.

---

## [2026-11-22] Claude – AP6a: Unsplash 키 읽기 정리 — `generator.py` 의 `UNSPLASH_ACCESS_KEY` 를 `clean_secret` 으로 읽어 줄바꿈·보이지 않는 글자가 낀 키가 오류 로그에 실리는 길 막기 (T3 — 시크릿 처리, 확인 015 의 AP6 F072 한 항목)

**작업자**: Claude (구현 에이전트 — 총괄 지시서에 따라 이 PC 의 작업 폴더·가지 `ai/claude/NO-MERGE-ap6a-wip` 에서 WIP 커밋만 했다. 구현자는 푸시·PR·병합 가지를 만들지 않았고 병합 가지는 총괄이 한 커밋으로 합쳤다)
**대상**: Chance 블로그 — `generator.py`(2줄), 새 시험 `tests/test_generator_unsplash_key.py`, 문서 2곳(`docs/ARCHITECTURE.md` 새 문단·`docs/DEFECT_REGISTER.md` D-370–D-372)
**등급**: T3 — 승인 근거는 운영자의 확인 015(2026-11-13, 이슈 #195)에서 추천대로 승인한 열두 가지 중 AP6 의 F072 한 항목이다. `.github/`·레지스트리·광고 표면·의존성·기존 시험 변경 0.
**목적**: 사진 서비스 접근 키가 환경 변수에서 줄바꿈이나 보이지 않는 글자와 함께 들어오면 요청 머리글 오류 문구에 키가 그대로 실려 로그에 남는 길을 막는다.

### 변경 사항
- `generator.py`: `from pipeline.console import clean_secret` 를 더하고 `UNSPLASH_KEY = clean_secret(os.environ.get("UNSPLASH_ACCESS_KEY"))` 로 읽는다(같은 저장소의 `pipeline/registry.py`·`notify.py` 가 이미 쓰는 같은 함수). 깨끗한 키는 바이트 그대로. 달라지는 것 셋: 줄바꿈이 낀 키는 정리돼 오류 문구에 실리지 않고, 공백·보이지 않는 글자뿐인 값은 요청이 아니라 스텁이 되며, 없는 변수는 `None` 이 아니라 `''` 이 된다(코드 안에 `is None` 비교 없음).
- 문서: `docs/ARCHITECTURE.md` 6절 '범위 밖(열린 문제)' 아래 새 문단, `docs/DEFECT_REGISTER.md` D-370(해결)·D-371(열림 — Gemini 키 읽기 같은 구멍)·D-372(열림 — 생성기 `_scrub` 가 Gemini 키만 가리는 안전망 제안).

### 검증 증거
- 구현자: 새 시험 11개가 고치기 전 코드에서 3.12·3.10 모두 22건 빨강·고친 뒤 모두 초록, 변이 16개 전부 빨강(원복 sha256 일치), 영향 모듈 3.10 781개·3.12 669개 통과, `validate_repo.py` 오류 0. 검사(CI) 블로그 2칸 초록(머리 9077b43).
- 독립 검증(구현자와 다른 AI 한 명이 S·Q 두 관점): **pass(필수 0·권고 3·참고 6)** — 변경 4개 파일뿐(코드 2줄·새 시험·문서)·동작 변화 3가지의 모든 사용처를 `git grep` 으로 확인·구현자 변이 16개는 사본에서 전부 죽음(검증자 자신의 변이 15개 중 7개 생존이 권고 3개의 근거)·3.12 정적 스캔 184개와 영향 10개 모듈 549개가 3.10·3.12 모두 통과.
- 직접 확인: `.github/`·레지스트리·광고 표면·`vendor/`·의존성 변경 0, 새 외부 접속·하위 프로세스 코드 0, 비밀 모양 0(시험의 가짜 키는 `CANARY_` 조립 문자열).

### 남은 이슈 / 다음 AI 주의
- 독립 검증 권고 3개(병합을 막지 않는 **시험 보강** 후보): ① '로그에 키 없음' 검사가 HTTP 401·403·429 오류 분기를 안 거친다 ② 소켓 차단 장치 자체를 확인하는 시험이 없다(가짜 연결 처리기가 따로 막아 지금 외부 접속 위험은 없다) ③ 로그 검사가 키 전체 문자열만 본다(일부·쪼갠 노출은 머리글 오류 낱말 검사가 대신 잡는다). 제품 코드 변경은 필요 없다.
- D-371(Gemini 키 읽기 `API_KEY`·`pipeline/edits/runner.py` `.strip()`)·D-372(`_scrub` 안전망)는 열려 있다 — 별도 승인이 필요한 별건이다(승인은 Unsplash 에만 있었다).
- 이 변경은 발행이 멈춘 동안(PIPELINE_PAUSE) 아무 글에도 영향이 없고, 발행을 다시 켠 뒤 첫 사진 요청부터 정리된 키를 쓴다.

---

## [2026-11-16] Claude – FORM1: 옛 'R 번호용' 이슈 답변 양식 삭제(확인 021) + 새 양식의 대상번호를 `19` 로 써도 `019` 로 읽기(확인 022) (T3 — 이슈 양식·접수 코드, 운영자 승인 두 건의 목록 안에서만)

**작업자**: Claude (구현 에이전트 — 총괄 지시서에 따라 이 PC 의 작업 폴더·가지 `ai/claude/NO-MERGE-form-wip` 에서 체크포인트 커밋만 했다 — 구현자는 푸시·PR·병합 가지를 만들지 않았고 병합 가지는 총괄이 한 커밋으로 합쳤다)
**대상**: Chance 블로그 — `.github/ISSUE_TEMPLATE/ai-reply.yml`(삭제)·`ai-answer.yml`·`ai-task.yml`, `pipeline/operator_loop.py`(`parse_target`·접수 답글)·`pipeline/notify.py`(폰 문구·옛 모양 알림 안내), `scripts/validate_repo.py`(FORM-1), 문서 14곳(AGENTS.md·HANDLER.md·docs/·인수인계/ 안내), 시험 열 파일
**등급**: T3 — 승인 근거는 운영자의 확인 021(이슈 #217, 새 양식 대상번호 021·선택 ②)과 확인 022(이슈 #218, 대상번호 022·선택 ②)이고, 승인은 그 요청 파일(R-370·R-372)에 적힌 항목에만 쓴다. **승인 목록에 없는 두 곳은 일부러 고치지 않았다**: `.github/workflows/operator-reply.yml` 머리 주석(옛 메뉴 이름)과 `pipeline/telegram_inbox.py` 의 안내 문장 한 구절 — `.github/workflows/` 는 한 글자도 바뀌지 않았다.
**목적**: 확인 019·020 의 이슈 답이 옛 양식에 올라가 자동 접수가 거절한 일(P080) 같은 혼동이 없게 옛 양식을 없애고(021), 운영자가 대상번호를 앞의 0 없이 써도 같은 번호로 읽게 한다(022). **승인 규칙(소유자 login + `OWNER` + 번호 일치 + 승인 보기 직접 선택 + 요청 파일에 적힌 항목에 한해서)은 바꾸지 않았다.**

### 변경 사항
- **양식**: 옛 `ai-reply.yml` 삭제. `ai-answer.yml` 은 대상번호 예시·설명을 `019` 로 바꾸고 '`19` 만 써도 `019` 로 읽습니다' 를 넣었다. `ai-task.yml` 은 옛 양식 안내만 뺐다. 입력 칸·선택 칸·승인 보기는 그대로.
- **접수 코드**(`pipeline/operator_loop.py`): `parse_target` 이 **ASCII 숫자만** 읽고(길이를 먼저 거른 뒤에만 정수로 바꿈) 1~3자리는 앞을 0 으로 채워 세 자리로(`19`→`019`·`1`→`001`·`01`→`001`), 1000~9999 는 그대로 읽는다. `0`·`00`·`000`(새 거절 사유 zero)·앞에 0 이 더 붙은 `0019`·다섯 자리 이상·전각/다른 문자 체계의 숫자·부호·소수점·16진수·글자가 낀 `19번`·번호 둘·`P`/`M` 번호·빈 값은 거절. 접수 답글에 짧게 쓴 번호면 '입력한 대상번호를 019 로 읽었습니다(앞의 0 은 자리 채움입니다)' 줄이 붙고 폰 알림에는 읽은 번호가 보인다. 앞선 답을 같은 번호로 묶는 판정은 정규화한 번호로 한다(`19`·`019` 는 같은 번호, `119`·`0019`·`190` 은 다른 번호). 텔레그램 수신의 세 줄 글(`대상번호: 19`)도 같은 함수를 부른다.
- **알림 문구**(`pipeline/notify.py`): 옛 R 번호 요청에 대한 폰 안내('옛 R 번호용 양식은 없어졌습니다 — AI 가 새 번호로 다시 묻습니다')와 앞머리 칸이 틀린 요청 파일의 옛 모양 알림 안내를 새 현실로 고쳤다(골든 데이터 `tests/merged_golden_data.py` 의 그 알림 종류 지문 둘과 글 둘만 갱신).
- **검증기**(`scripts/validate_repo.py`): FORM-1 이 새 양식만 남은 것·새 양식의 `19` 문장·옛 `ai-reply.yml` 이 다시 생기면 오류(되살림 방지)를 본다.
- **문서**: 양식 이름·안내 문장·번호 읽기 설명·옛 양식 삭제 사실만 고쳤다. `docs/SECURITY_GUARDRAILS.md` G-S9 행은 번호 읽기 서술과 괄호 설명 한 구절('앞의 0 은 세 자리를 채우는 자리 채움일 뿐이라 정규화한 번호는 하나로 정해진다')만 바뀌었고 규칙의 한 문장(모든 지침 파일에 같은 문장)과 `AGENTS.md` 8번 줄 해시는 바이트 그대로다 — `G_S9_ROW_SHA256` 은 의도한 개정에 맞춰 갱신. 운영자 사용법에는 '한 글자를 빠뜨리면(122→22) 다른 번호 022 로 읽혀 접수될 수 있으니 접수 답글의 읽은 번호가 쓰신 번호와 같은지 봐 달라' 를 적었다.
- **시험**: 번호 읽기 표 61행·1~9999 전수·손으로 쓴 기준 구현과 문자 40만여 개 조합 비교·접수 답글·폰 문장·대체 판정·옛 양식 부재와 되살림 오류·AI 읽기 문서(README 'AI 읽기' 3번·RUNBOOK J2) 문장 못박기 등. 대상이 사라진 옛 양식 시험(삭제 2개·변이 28개)은 새 양식 쪽에 같은 보호가 이미 있어 삭제했다.

### 검증 증거
- 구현자 변이 시험: 번호 읽기·접수 답글·대체 판정·검증기 30개 + 수정 1 시험 21개를 복사본에서 하나씩 망가뜨려 모두 빨강(생존 0, 동등 변이 안전망은 짝으로 제거). 시험: 21개 모듈 1,394개가 3.12·3.10 모두 초록, `validate_repo.py` 오류 0·경고 2(기준선과 같음). 저장소 검사(블로그 저장소 CI 3건)도 초록.
- 독립 검증(구현자와 다른 AI 두 명, 서로 다른 관점): **A(번호 읽기·승인 안전, 적대적 시도)** 1차 통과(필수 0·권고 2·참고 8) — 새 `parse_target` 을 독립 오라클·기준선과 약 2,793만(3.12)/2,615만(3.10) 입력으로 견주어 어긋남 0·기준선이 받던 입력의 읽기 변화 0·예외 0, 새로 받는 입력은 앞뒤 공백을 뗀 ASCII 숫자 1~3자리(값 1 이상)뿐, 규칙의 한 문장은 11개 파일 14곳이 바이트 동일, 접수 162번 실행에서 원문 누출 0. **B(양식·문서·시험)** 1차 통과(필수 0·권고 2·참고 6) — 양식 4개 GitHub 공개 스키마 통과, 가짜 이슈 34건과 진짜 입구 3건 왕복 정상, 진짜 이슈 #213~#218 에 낸 봇 코멘트를 기준선 코드가 글자까지 재현하고 새 코드는 옛 양식 거절 안내만 새 문구로 바뀜, 시험 변경 약화 0. 두 검증자의 권고(용어집 낡은 문장·옛 모양 알림 안내·G-S9 행 괄호·시험 틈)를 모두 반영한 뒤 델타 재검증: A·B 모두 2차(델타)에서도 통과(필수 0·권고 0, 새 참고 각 3) — 1차의 권고(용어집 낡은 문장·옛 모양 알림 안내·AI 읽기 문서와 대체 판정의 시험 틈)와 참고(G-S9 행 괄호·시험 사각 둘)는 모두 닫혔고(검증자가 다시 건 변이 25개 중 23개를 시험이 잡았고 살아남은 둘은 승인과 무관한 문구 틈), 델타가 만든 새 문제는 없었다. 알림 종류별 글을 기준선·1차·2차 세 트리에서 전체 출력으로 견주니 번호 있는 알림 2,100개·단추 150개·요청 판정 5,600개는 변경 0이고 옛 모양 알림 445건의 '답하는 법' 한 줄만 달라졌다. 새 참고(훑은 파일 수 단언 없음·사용법 3장 4번 불릿이 길다·폴백 알림 안내가 사용법과 조금 겹침)는 병합을 막지 않는다
- 직접 확인: 승인 목록 밖 `.github/workflows/`·`pipeline/telegram_inbox.py`·`vendor/`·의존성 변경 0, 새 외부 접속·하위 프로세스 코드 0, 비밀 모양 0.

### 남은 이슈 / 다음 AI 주의
- **오타 위험(A-4, 승인된 설계의 대가)**: 숫자 하나를 빠뜨리면(122→22) 실제 있는 다른 요청 번호 022 로 읽혀 접수된다. 승인이 되려면 선택도 그 요청의 승인 보기와 같아야 하고 접수 코멘트가 '읽었습니다' 로 읽은 번호를 알려 주지만, **AI 는 승인을 읽을 때 정규화한 번호가 자기가 보낸 요청과 맞는지 그리고 운영자가 쓴 번호가 짧게 쓴 꼴이었는지(접수 코멘트의 읽은 번호)를 함께 본다.**
- `01`·`03` 처럼 앞에 0 이 하나 붙은 두 자리도 `001`·`003` 으로 받는다('앞을 0 으로 채워 세 자리로' 를 그대로 읽은 결과).
- 옛 양식으로 이미 올라온 이슈를 읽는 접수 코드·전용 상수 몇 개는 지우지 않았다(이슈 #213·#214 같은 옛 형식 이슈를 읽어 '새 양식으로 다시 올려 주세요' 로 답해야 한다). 정리는 다음 정비. 과거 기록(WORKLOG 지난 항목·결함 기록·요청함 옛 파일)은 그대로.
- **GitHub 이 새 양식을 실제로 보여 주는 모습과 병합 뒤 접수 워크플로 동작은 이 PC 에서 확인할 수 없다**(양식 파일 문법·항목 규칙은 시험과 두 검증자가 공개 스키마로 확인). 병합 뒤 첫 확인 요청에 새 양식으로 답할 때 확인한다.
- 승인 목록 밖이라 일부러 안 고친 두 곳이 낡은 말을 남긴다: `.github/workflows/operator-reply.yml` 4행 주석('AI 요청에 답하기(결정·확인)')과 `pipeline/telegram_inbox.py` 의 `USAGE_TEXT` 한 구절('옛 요청은 r001 같은 번호') — 시험이 그 두 곳만 정확히 예외로 못박는다. 고칠지는 운영자 확인 요청으로 묻는다.

---

## [2026-11-15] Claude – HANDOFF2: AI 작업 도구와 새 PC 시작 안내의 정본을 저장소(`인수인계/도구/work/`)로 이관 + 새 시험 + 상태 문서 낡은 문장 고침 (T2 — 새 외부 접속 등록 13건 포함, 파이프라인은 이 도구를 부르지 않음)

**작업자**: Claude (구현 에이전트 — 총괄 지시서 HANDOFF2 에 따라 이 PC 의 작업 폴더·가지 `ai/claude/NO-MERGE-handoff2-wip` 에서 체크포인트 커밋만 했다 — 구현자는 푸시·PR·병합 가지를 만들지 않았고, 병합 가지 `ai/claude/M076-handoff2`(한 커밋)는 총괄이 만들었다). 기준은 블로그 main 592c298([M075] 'AI 병합' 규칙을 설명 문서와 판정 코드·자동 시험으로 저장소에 넣음).
**대상**: Chance 블로그 — `인수인계/도구/`(README·`setup_workspace.py`·정기 현황 알림 프롬프트 v3·본보기) 와 `인수인계/도구/work/`(요청 파일·병합 부탁·병합완료 확인·병합 가지 합성·검사 읽기·감시 도구와 양식 — 새 파일 18개·수정 11개 — 합쳐 29개 파일), 새 시험 `tests/test_handoff_tools.py`(156개), `pipeline/egress.py`(외부 접속 지점 장부에 새 도구 13건 등록 + 문구 정확화), `docs/SOURCE_POLICY.md` 숫자 줄과 한 낱말, 상태 문서 4곳(`인수인계/작업내용.md`·`docs/SESSION_START.md`·`인수인계/요청함/README.md`·`docs/AGENT_RUNBOOK.md`)의 낡은 문장 고침.
**등급**: T2(새 외부 접속 등록 13건 때문에 T3 에 가까움 — 병합 부탁에서 숨기지 않고 밝혔다). 이 도구들은 사람이나 AI 세션이 직접 실행하고 저장소의 워크플로·예약이 부르지 않는다.
**목적**: 11-15 새 PC 로 옮길 때 도구 사본이 최신이 아니어서 일부를 처음부터 다시 만들어야 했던 일(새 세션 모의 시험 '일부만 가능'의 원인 중 하나)이 없게, 도구의 정본을 저장소로 옮기고 새 PC 에서 처음 시작하는 순서(`setup_workspace.py` + 도구 README 8절)를 정리한다.

### 변경 사항
- **인수인계/도구/work/**: `make_request.py`·`notice_tools.py` 최신 판(요청 파일 물결표 거절·루트 홈 저장소의 검사 관문 면제 포함), 새 `make_merged_notice.py`(병합완료 확인), `scratch/` 의 검사·감시·병합 가지 합성 도구(`check_notify`·`memfree`·`merge_guard`·`mk_lane_merge(_desktop)`·`resume_check`·`run_times`·`shadow_check_1115`·`shadow_table`·`verify_live_counts`·`watch_heads2.sh`·`watch_issues.py`·`web_runs` 등)와 양식 둘(`양식/merge_request_template_v2.md`·`progress_draft_template.md`). 정기 현황 알림 프롬프트 v3 와 본보기.
- **인수인계/도구/setup_workspace.py·README**: 새 PC 에서 작업 폴더를 만드는 순서. 이미 만든 작업 폴더에서 다시 돌려도 푸시 전 요청 파일·커밋이 사라지지 않게 고쳤다(검증자가 찾은 필수 지적 — 이미 있으면 가지를 바꾸지 않고, 현재 가지를 읽기 전용으로 알리며 요청 가지가 아니면 직접 옮기는 한 줄 명령을 안내한다). README 에 PowerShell 병기·`-X utf8`·함정(`tar` 한글 파일명·zip 대안)을 더했다.
- **tests/test_handoff_tools.py**(새 시험 156개): 새 도구의 동작(순수 함수·가짜 코드 폴더·진짜 임시 git 저장소)과 README 의 명령·문장을 못박는다.
- **pipeline/egress.py**: 새 도구가 GitHub 의 공개 주소를 읽거나 `git ls-remote` 를 부르는 13곳(도구 11개)을 '사람이나 AI 세션이 직접 실행하는 도구'로 등록(등록 항목 62→75, 호출 지점 72→85곳·37→48개 파일·도구 `urlopen` 9→15곳)하고 이유 문장을 사실대로 고쳤다. `docs/SOURCE_POLICY.md` 7절의 숫자 줄을 같은 값으로 맞췄다.
- **상태 문서 고침(총괄, 병합 가지)**: '도구는 저장소 사본이 최신이 아니고 이 PC 에만 있다'·'요청 가지 이름 desktop-bootstrap-merge 는 옛 이름'·'크론 지시문은 W 에만 있다' 같은 낡은 문장 13곳을 지금 사실로 고쳤다(`인수인계/작업내용.md` 26·34·36·70·118·127·139 줄, `docs/SESSION_START.md` 62 줄, `인수인계/요청함/README.md` 184 줄, `docs/AGENT_RUNBOOK.md` 128 줄). 과거 기록(WORKLOG 이전 항목·작업내용 §5)은 고치지 않았다.

### 검증 증거
- 시험: 새 시험 파일 156개(3.12·3.10), 영향 18개 모듈 3.10 에서 합계 1,163개 초록(3.12 는 PyYAML 이 없어 같은 4개 모듈이 환경 때문에 실패 — 시작점에서도 같음), `scripts/validate_repo.py` 오류 0, 병합 가지의 저장소 검사(3.10·3.12)는 푸시 뒤 초록을 확인하고 병합 부탁을 보낸다.
- 변이 시험: 구현자의 변이 63개(+이전 라운드 73개)와 검증자가 직접 만든 64개를 모두 시험이 잡았다(생존 0 — 검증자의 마지막 지적 B6·B7 은 시험 두 줄 보강으로 닫음).
- 독립 검증(구현자와 다른 AI): 1차 fix_required(필수 2 — 작업 폴더 설정 도구가 다시 돌릴 때 푸시 전 커밋을 지울 수 있음·새 외부 접속 등록 13건을 숨기지 않고 알림)에서 시작해 2차·3차·4차 델타까지 확인해 최종 통과(필수 0).
- 직접 확인: 도구 전체에 `shell=True`·`os.system`·`Popen`·푸시·`gh`·`curl`·HTTP 쓰기·자격증명 0, 범위 밖 파일 변경 0, 외부 접속 장부의 개수·숫자 줄(85곳·48개 파일·75개·도구 15곳)이 문서와 일치.

### 남은 이슈 / 다음 AI 주의
- **새 외부 접속 등록 13건은 `pipeline/egress.py` 한 파일만 되돌릴 수 없다**(도구·시험·숫자 줄이 함께 묶임). 병합 부탁에 이 말을 그대로 적었다.
- 검사 관문 면제는 자동 검사가 없는 루트 홈 저장소 한 곳뿐(실행 목록이 없거나 읽기가 실패해도 통과 — 증거는 요청 본문에 사람이 적는다)이고 블로그·앱 저장소는 면제되지 않는다는 것을 시험이 지킨다. `W/root_repo` 는 어느 도구도 만들지 않으므로 그 저장소 복제본은 직접 받아 둔다.
- `merge_guard.py` 는 병합 가지가 AI 병합 후보 등급인지 **판정만** 하는 검사 전용 도구이고 보호 경로 8곳(`privacy.md`·`categories.md`·`robots.txt`·`posts.json`·`pipeline/ai_processor_policy.json`·`pipeline/ops_inbox_policy.json`·`pipeline/egress.py`·`scripts/validate_repo.py`)을 아직 C 등급으로 보지 않는다 — AI 병합을 켜는 변경 전에 정책 문서(`docs/AI_MERGE_POLICY.md`)와 맞춘다(시험이 이 한계를 묶고 있어 목록이 바뀌면 시험이 알려 준다).
- 장부(`egress.py`)의 기존 항목 5개(`runs_by_sha`·`run_annotations`·`run_steps_times`·`wait_ci_multi`·`ci_web`)는 저장소를 인자로 받는데 이유 글이 아직 '자기 저장소'이고 `egress.py:126` 의 옛 주석도 '사람이 실행하는' 이다(main 에 있던 줄이라 이번엔 안 건드림).
- 이 PC 의 CRLF 작업 폴더에서 변이 도구가 'SPEC INVALID' 로 나오는 함정과 `tar.exe` 의 한글 파일명 실패는 도구 README 6절에 적었다(zip 대안 포함).

---

## [2026-11-15] Claude – MERGEPOL1: 조건부 승인형 AI 병합 정책의 규칙 문서·판정 코드·시험(꺼진 채, 어디서도 호출 안 됨) + 상태 문서 낡은 문장 고침 (T2 — 코드는 새로 들어가지만 켜는 변경은 따로)

**작업자**: Claude (구현 에이전트들 — 총괄 지시서 MERGEPOL1 에 따라 이 PC 의 작업 폴더·가지 `ai/claude/NO-MERGE-mergepol1-wip` 에서 체크포인트 커밋만 했다 — 구현자는 푸시·PR·병합 가지를 만들지 않았고, 9차 체크포인트의 시험 한 곳은 총괄이 직접 고쳤다. 병합 가지 `ai/claude/M075-mergepol1`(한 커밋)은 총괄이 만들었다). 기준은 블로그 main d8043d0([M072] 새 세션 이어받기 안내 정비).
**대상**: Chance 블로그 — 새 파일 넷(`docs/AI_MERGE_POLICY.md` 490줄·`pipeline/merge_policy.py` 1,377줄·`tests/test_merge_policy.py`·`tests/test_merge_policy_docs.py`), 기존 시험 한 곳 조정(`tests/test_generator_quality_gate.py`), 결함 대장 두 줄(`docs/DEFECT_REGISTER.md` D-346·D-347), 상태 문서 세 곳의 낡은 문장 고침(`AGENTS.md`·`인수인계/작업내용.md`·`WORKLOG.md`).
**등급**: T2 — 새 코드와 시험이 들어가지만 `pipeline/merge_policy.py` 는 어디서도 불러 쓰지 않는다(시험이 지킨다). AI 병합을 켜는 변경은 별도 병합 요청이고 운영자가 직접 병합한다.
**목적**: 운영자가 확인 016(R-332)에 11-15 아침 `016/3` 으로 정한 '조건부 승인형 AI 병합'(운영자가 병합 번호를 적어 `M### 승인` 한 PR 한 건만 AI 가 병합, 운영자 전용 12항목은 승인해도 운영자 직접 병합)을 켜기 전에 규칙을 글과 시험 가능한 코드로 못박는다. 이 묶음은 기능을 켜지 않는다.

### 변경 사항
- **docs/AI_MERGE_POLICY.md**(새 문서 490줄): 상태와 한눈에(§1 — '켜기 전에 운영자께 여쭐 것' 요약 5줄 포함)·운영자 결정 요지·흐름 7단계·쉬운 병합 설명 양식 6항목·승인 문장 읽는 법(허용 정확한 형태·불허 문구 5개·모호하면 거절·그 PR 한 건에만 유효)·병합 직전 재확인 8조건·범위(AI 가 병합할 수 있는 7가지, 승인해도 운영자만 병합하는 12항목, 점검표로 선언하는 항목, 앱 저장소 규칙, 12항목 밖의 보수적 표시, '이 규칙이 모르는 것', 블로그 기본 거부)·병합 방식 제한·사후 처리·첫 운영 3건 시험과 즉시 중지·켜는 방법(**§11-3 '켜기 전 필수 결정' — 운영자와 정할 목록**)·문서 바꾸는 법.
- **pipeline/merge_policy.py**(새 코드 1,377줄, 표준 라이브러리만): 변경 경로·바뀐 줄을 12항목과 보수적 표시(`safety_guard`·`external_connection`·`policy_self`·`packaging_release`·`invalid_input`)로 분류하는 순수 함수, 승인 문장 판독, 재확인 8조건 점검, 쉬운 설명 양식 생성·점검. **어디서도 불러 쓰지 않는다.**
- **tests/test_merge_policy.py**(새 시험)·**tests/test_merge_policy_docs.py**(새 시험): 코드 동작과 문서 문장(PIN 181개)을 못박는다. 문서가 말한 빈틈이 코드의 지금 동작과 같은지 보는 `DocumentedBlindSpotsTest`, 정책 모듈이 어디서도 불려 쓰이지 않음을 구문 트리로 지키는 NotWiredTest(같은 이름 파일 0 포함)가 있다.
- **tests/test_generator_quality_gate.py**(기존 시험 한 곳 — 총괄이 LANE_RULES §0 '강화만'의 예외로 승인): '품질 Gate 를 이름으로 언급해도 되는 파일' 허용 목록에 `merge_policy.py` 한 건을 더했다(**완화**) + 정책 모듈이 Gate 이름을 글자로만 적고 가져오기·이름·속성에 쓰지 않음을 구문 트리로 지키는 시험과 상대 경로 단언을 더했다(**보강**).
- **docs/DEFECT_REGISTER.md**: D-346(정책이 문서와 시험 가능한 코드로 없었다)·D-347(보수적 해석 7가지가 운영자 판단 대기).
- **상태 문서 고침(총괄, 병합 가지)**: `AGENTS.md` §2-1 의 2번(`docs/AI_MERGE_POLICY.md` 는 다음 묶음이 추가 → 들어왔고 꺼진 상태)·`인수인계/작업내용.md` §0-A 카드 2·4번·§0-2 19번 ⑥·§0-3 맨 위 행 ①②·§3 46번의 '다음 묶음이 추가'·'정책 문서화·시험 중' 표현. HANDOFF1 항목(이 파일 아래)에 적힌 '다음 AI 주의' 가 시킨 일이다. 과거 기록(HANDOFF1 항목·작업내용 11-13 기록)은 고치지 않았다.

### 검증 증거
- 시험: 정책 두 시험 모듈 398개(문서 83·정책 315 — 3.12·3.10 모두 초록), 게이트 시험 모듈 30개(3.12·3.10), 줄 단위 점검 960/960, 문서를 읽는 15개 모듈 3.10 에서 876개 초록(3.12 는 PyYAML 이 없어 같은 7개 모듈이 환경 때문에 실패 — 옛 머리에서도 같음), `scripts/validate_repo.py` 오류 0, 병합 가지의 저장소 검사(3.10·3.12)는 푸시 뒤 초록을 확인하고 병합 부탁을 보낸다. 병합 가지 조립본(main d8043d0 위)에서 전체 시험 9,144개를 3.10 으로 돌려 통과했다(WIP 10 머리 기준 조립본).
- 변이 시험(규칙을 일부러 하나씩 망가뜨려 시험이 빨개지는지): 명세 614개를 LF 작업 폴더에서 작업자 4개로 전체 다시 돌려 614개 모두 빨강·원복 동일(살아남은 것 0). 중간(WIP 12)에 전체 재실행에서 살아남은 1개(Z98 — §11-3 문장이 두 곳에 있어 PIN 하나가 가림)는 PIN 을 자리별 둘로 나눠 닫았고 PIN 181개를 같은 겹침 검사로 훑어 다른 곳이 없음을 확인했다. 이 PC 의 CRLF 작업 폴더에서는 명세 62개가 'SPEC INVALID' 로 나오는 도구 함정이 있어 LF 사본으로 돌렸다.
- 독립 검증(구현자와 다른 AI): 정책 우회 관점(P)은 중간에 나온 필수 지적(예외 한 파일의 '어디서도 불러 쓰지 않음' 점검이 같은 줄 우회에 뚫림)을 구문 트리 점검으로 고친 뒤 최종 **통과(필수 0·권고 0)**, 시험 범위·변이 관점(T)도 최종 **통과(필수 0·권고 0)**. 권고들(오류 문구 한 줄, 접히는 글자·전각 글자 빈틈의 문서화, 경계 시험 보강, 문서 표·숫자 PIN, 요약 5줄 줄 전체 PIN 등)은 모두 반영했고 정책 모듈은 오류 문구 한 줄 말고는 바뀌지 않았다.
- 직접 확인: 병합 가지가 WIP 가지 머리와 바뀐 경로 6개 모두 같음, D-346·D-347 이 main 과 겹치지 않음, 새 파일에 비밀·링크·낡은 표현·물결표 없음.

### 남은 이슈 / 다음 AI 주의
- **켜기 전 필수 결정(문서 §1 요약과 §11-3 — 켜는 변경의 요청에 이 목록을 그대로 넣는다 — P 검증자 조건)**: ① 첫 3건의 범위를 코드·문서·시험 변경으로 한정하는 것으로 읽은 것이 맞는지 ② 파일을 열 때 저절로 실행되는 시작 파일(`pipeline/__init__.py`·`tests/_bootstrap.py` 등)과 하위 폴더의 AI 규칙 문서를 운영자 전용으로 둘지 ③ 안전 장치를 지키는 일부 시험 파일을 운영자 전용으로 둘지 ④ 초안 승인 흐름(`pipeline/drafts.py`)·그림자 실행(`pipeline/shadow_run.py`) 파일을 운영자 전용으로 둘지 ⑤ 영문 글자를 모양만 다른 글자(전각 글자·위첨자·긴 s·로마 숫자 등 두 구간 밖 162–166자 포함)로 바꿔 규칙을 비켜 가는 코드를 어떻게 막을지(글을 NFKC 로 접은 뒤 규칙을 적용하는 (가) 권장 — (나)로 구간만 막으면 구간 밖 사례 5개가 계속 통과하므로 켜는 변경의 지시서에 '구간 밖 사례도 `operator_only` 가 되어야 한다'를 적는다). 막을지는 운영자가, 어떻게 막을지는 AI 가 정한다.
- 구문 트리 점검은 실수와 무심한 변경을 잡는 장치이지 작정한 우회를 막는 장치가 아니다(글자 이음·f-string 변환·내장 이름 글자 찾기·`sys.modules` 조회·다른 파일의 쪼갠 글자·전각 글자는 놓침 — 문서 §7-7 에 정확히 적음). 진짜 경계는 AI 가 병합 자격 증명을 갖지 않는 것과 운영자 승인이다.
- AI 가 보수적으로 정해 두고 운영자 확인을 기다리는 규칙(안전 장치 파일·새 외부 접속 코드를 운영자 전용으로 보는 것, 문서 변경에는 키·토큰 낱말 규칙을 적용하지 않는 것, 블로그 저장소의 새 파일을 공개 파일로 보는 것 등)은 문서 §7-5–§7-7 과 결함 대장 D-347 에 있고 켜는 것을 막지 않는다.
- 결함 번호 D-346·D-347 이 문서·모듈 주석·시험 상수에 글자로 박혀 있다 — 병합 때 다른 묶음과 번호가 겹쳐 바꿔야 하면 문서 §7-7 의 안내를 따른다(이번엔 겹치지 않음).
- 켜는 변경이 병합된 뒤에는 AGENTS §2-1 의 2번·'지금은 운영자만' 문구와 작업내용 §0-2 19번을 다시 사실대로 고쳐야 한다.

---

## [2026-11-15] Claude – DOC: 새 세션 이어받기 안내 정비(HANDOFF1) — 작업내용 맨 위 30초 카드(§0-A)·입구 문서 읽는 순서 통일·불변 규칙 5개·승인 채널 문구 정정·확인 016 결정(조건부 승인형 병합 — 결정됨, 아직 꺼짐) 반영·이슈 #198 접수 기록 (T1 — 문서 열 개)

**작업자**: Claude (구현 에이전트 — 총괄 지시서 HANDOFF1 에 따라 이 PC 의 새 작업 폴더·가지 `ai/claude/NO-MERGE-handoff1-wip` 에서 체크포인트 커밋만 했다 — 구현자는 푸시·PR·병합 가지를 만들지 않았고 병합 가지 `ai/claude/M072-handoff1`(한 커밋)은 총괄이 만들었다). 기준은 블로그 main 4b22239([M070] 11-14 02:16 병합 — 작업을 시작할 때와 끝낼 때 `git ls-remote` 로 읽어도 같았다).
**대상**: Chance 블로그 — 문서 열 개: `인수인계/작업내용.md`·`WORKLOG.md`(이 항목과 맨 위 필독 순서 한 줄)·`AGENTS.md`·`CLAUDE.md`·`GEMINI.md`·`AI_COLLAB.md`·`HANDLER.md`·`docs/SESSION_START.md`·`docs/AGENT_RUNBOOK.md`와, 둘째 체크포인트에서 총괄이 허락한 한 줄 `인수인계/AI_기억/README.md`(모두 `_config.yml` 제외 목록 안 — 공개 사이트에 안 나감). `README.md`(공개 서비스 파일)·`_config.yml`·`.github/`·광고 표면·`pipeline/`·`tests/`·`scripts/`·`인수인계/도구/`·레지스트리와 설정 값·글·고정 페이지·의존성은 바꾸지 않았다.
**등급**: T1 — 문서.
**목적**: 운영자가 이슈 #198(11-14)로 '새 세션이 별도의 복잡한 요청 설명 없이 간단한 한 문장으로 이어받을 수 있게 작업 방법을 상세히 남겨 달라'고 요청했다(진행 범위 '논의·준비까지만'). 11-15 아침 이 저장소 복제본만 가진 별도 읽기 전용 AI 에게 한 문장만 주고 시험했더니 '일부만 가능'(막힘 10가지)이었다 — 입구 문서마다 읽는 순서가 달라 작업내용으로 가지 않고, 승인 방식 문구가 문서마다 어긋나며(채팅 승인 대 이슈 답), 불변 규칙(발행 정지·병합·수동 실행·예약 작업·가지 이름)이 입구 문서에 없고, 스냅샷이 낡았는지 알 길이 없고, 낡은 입구 절이 현행처럼 읽히고, 크기·알림 주기 값이 낡았다. 그중 문서로 고칠 수 있는 것을 고친다(도구 이관과 `README.md` 는 이 묶음 밖). **정책을 바꾸지 않는다** — 작업내용 §0-2 에 이미 있는 규칙을 입구 문서에도 적었고, 작업 중에 총괄이 알려 준 두 가지를 반영했다: ① M070(현행화 13차)의 병합 경위는 '운영자가 마지막 안내(진행 현황 P057, R-330)의 병합 안내 문구를 보고 열린 PR #197 을 11-14 02:16 에 병합, 병합 부탁 알림은 재부팅으로 나가지 못함, 내용은 독립 검증을 통과한 최종판과 같아 되돌릴 것 없음'(진행 현황 P059, R-333 의 정정) ② 확인 016 에 운영자가 11-15 아침 채팅에 직접 '016/3 — 조건부 승인형 병합으로 진행'이라 답했다(접수는 진행 현황 P060, R-334) — **결정과 '아직 꺼져 있음'(지금 병합은 운영자만, main 직접 push 는 어떤 경우에도 금지)만 옮겼고** AI 가 병합할 수 있다고 현재 사실처럼 쓴 곳은 없다(AI 병합을 말하는 문장은 모두 '결정됨·꺼짐' 틀 안에 있다).

### 변경 사항
- **인수인계/작업내용.md**(+48/−29 — 이 항목의 줄 수는 기준 main 4b22239 대비 병합될 실제 diff 기준: 두 체크포인트와 총괄의 셋째·넷째 반영 합계): ① 맨 위 소절 '0-A. 30초 카드'(§0 머리말 뒤·§0-1 앞에 끼움 — 14줄·5,497바이트(둘째 체크포인트에서 5,922 에서 5,479 로 줄였고 셋째 반영에서 18바이트 늘었다), 기존 줄 재배치 없음: 한 문장 요청과 위치·지금 상태 읽는 법·불변 규칙 5개·소통·승인/결정됨/아닌 것·다음 3단계·도구와 권한) ② §0-2: 새 19번(조건부 승인형 AI 병합 — 확인 016 답의 ①–⑥, 결정됨·아직 꺼짐), 3번 끝에 병합 안내 규칙, 4번의 '채팅 승인' 정정, 17번 ④ 의 '이슈 답으로만' 에 '운영자가 직접 채팅에 쓴 승인 문장도 유효' 보충 ③ §3: 서두 첫 문장·저녁 괄호·끝 괄호의 승인 채널 정정, 새 46번(이슈 #198 세 가지 — 확인 016 답 반영) ④ §5 2026-11-13 맨 아래 '마지막 갱신 이후 추가' 줄 끝에 11-15 사건(재개·M070 확인·#198·확인 016·모의 시험) ⑤ M070 병합 경위와 어긋난 앞날 서술 일곱 곳(§0-3 둘·§0-5·§1·§2 둘·§5 번호 현황)에 11-15 정정 표시 ⑥ 읽기 시작점 안내 네 곳(머리 안내의 한 문장 예·0-7 표 둘·§4 18번)을 '30초 카드부터' 로, 이슈 감시 주기 90초→5분 네 곳, 머리줄·§0 제목·§0-3 제목에 읽는 방법 한 구절, §0 머리말 첫 단락의 '가장 먼저 읽을 것' 머리말을 카드와 겹치지 않게 '소통 방식 전환 요약' 으로 ⑦ (총괄의 셋째·넷째·다섯째 반영) §0-3 의 '일시정지와 제한 재개 순서'·'그림자 실행 2·3회차'·확인 요청 현황 행, 그림자 실행을 가리키는 §2 '지금 진행 중인 작업' 표 한 행·§3 43번·§4 18번 ① 에 그림자 실행 2회차 결과(11-15 08:39 실행 — 후보 4건 통과·보류 0)와 '3회차만 남음' 을 적고 머리줄에 정정 구절 한 곳을 더했다. §0-3 맨 위 '지금 진행 중인 일' 행은 세 묶음의 상태와 기준 시각을 사실에 맞췄다.
- **AGENTS.md**(+15/−3): 읽는 순서(1번)·새 세션 안내(4번)·막히면 요청함의 '채팅에 없으면' 정정, 새 소절 '2-1 불변 규칙 5개'(규칙 5개와 근거와 '승인 채널 보충'). 규칙 8번 줄은 건드리지 않았다 — 승인 규칙 문구라 `tests/test_telegram_inbox_docs.py` 가 줄 해시로 지킨다.
- **CLAUDE.md**(+4/−4)·**GEMINI.md**(+3/−3): 읽는 순서 통일, '승인:' 줄의 채팅 승인 문구 정정(G-S9 승인 조건 문장은 글자 그대로), '핵심:' 줄 끝에 불변 규칙 5개 안내.
- **AI_COLLAB.md**(+4/−1): 맨 위 필수 읽기 목록을 ① 작업내용 카드 ② WORKLOG ③ 이 문서 순으로, §5 체크리스트 앞에 안내 한 줄.
- **HANDLER.md**(+9/−1): 맨 위 '현행 시작점' 안내와 §0·§8·§10 머리의 '역사 기록' 표시(§10 은 5번 Blogger 인증·시크릿 발급 절차가 지금도 참고용임을 밝혔다 — 워치독과 확인 필요 모음이 이 절을 가리킨다).
- **docs/SESSION_START.md**(+14/−12): 시작 문구의 읽는 순서·다음 작업 순서·승인 질문, 사용자 3번, §2-4 읽기 순서와 낡은 크론 파일 표시, §3 4번에 main 직접 push 금지 보충, §5 머리 '역사 기록' 표시, §6 승인 채널.
- **docs/AGENT_RUNBOOK.md**(+5/−5): J1 2번 읽는 순서와 문서 크기 값('약 120 KB·470 KB' 를 '수백 KB 라 통째로 읽지 않는다' 로)·J1 8번에 푸시 권한이 없을 때의 행동, J4 1번의 '채팅 승인' 정정.
- **둘째 체크포인트(독립 검증 세 렌즈 반영 — `[WIP][handoff1 2]`)**: M1 AGENTS 근거 문단의 '재개한다' 풀이를 '`PIPELINE_PAUSE` 를 지우는 일이므로 AI 가 따라 하지 않고 운영자에게 요청 파일로 알린다' 로(SECURITY_GUARDRAILS §4 B·D 와 ACTIONS_GUIDE 3-9 원문과 맞춤) · M2 작업내용 §0-2 19번 첫 문장('①–④ 와 ⑤ 의 흐름은 켜진 뒤의 방식, ⑤ 의 main 직접 push 금지는 지금도 늘 적용 — §0-2 7번') · S3 `workflow_dispatch` 규칙(AGENTS 3번·카드)을 'AI 는 하지 않는다 — 수동 실행은 운영자 몫이고 AI 는 순서를 요청 파일로 보낸다' 로, 근거 목록에 7번·§0-7 추가 · S4 §0-2 17번 ②·④ 와 §0-6 ① 의 채팅 승인 서술 충돌 정리 · S5 §0-1 3번 행에 옛 요청 가지 이름(`desktop-bootstrap-merge`) 경고 · S6 '§0 →' 읽기 순서 세 곳(AGENT_RUNBOOK §6 5번·SESSION_START 둘) · S7 AGENT_RUNBOOK 알림 주기를 현행(110분 이상·직전과 같아도 보냄)으로 · S8 SESSION_START 마감 체크리스트, 작업내용 §7 일곱째 항목, '앞 40줄' 표현을 모두 '`### 0-2.` 제목 줄 앞까지' 로 · S9 19번 충실도(쉬운 말·'영구' 삭제·승인 문구 정확한 형태·승인 전달 채널은 17번) · S10 §0-2 3번 병합 안내 규칙에 열린 PR 줄·waiting 칸·고정 문장·새 알림으로 정정 · S11 HANDLER 맨 위 안내에 §3 P1 추가와 §10 5번 승인 구절 · B1 카드를 5,922 에서 5,479바이트로 줄이고 `scripts/github_status.py` 한 구절·REST 한도 '2026-11-15 실측'·'AI 세션' 주어 · C1 '지금 정본은 작업내용 §0-2 19번' 표현 · C2 §0-3 표 맨 위 '지금 진행 중인 일' 행 · info(M070 병합 규칙 주어 보강, 아홉 문서 밖의 `인수인계/AI_기억/README.md` 병합 부탁 제목 형식 `[R-nnn]` → `[M###]` — 시험이 못박지 않음을 확인) · 고친 줄 안의 기존 물결표 둘(SESSION_START·AGENT_RUNBOOK)은 en dash 로.
- **인수인계/AI_기억/README.md**(+2/−2): 병합 부탁 요청 파일 형식 행에 '[M###] 제목' 과 '연결 파일 본문은 11-02 판이라 옛 `[R-nnn]` 표기, 현행은 작업내용 §0-2 3번' 을, 마지막 문단의 '현재 상태는 작업내용 §0' 을 '§0-A 카드와 §0-1' 로.
- **WORKLOG.md**: 맨 위 필독 순서 한 줄 정정과 이 항목.

### 검증 증거
- 사실 확인(쓰는 시점 11-15 07:3x–08:1x 에 직접 읽음): `git ls-remote` 로 세 저장소 main 을 읽어(블로그 4b22239·앱 41ce292·루트 2f699ba) 카드의 명령 패턴이 실제로 도는 것을 확인했고, 카드의 '가장 큰 R 번호'·`git log -3` 명령을 요청 가지에서 돌려 마지막 알림(작업 중 R-334 까지 늘었다)과 시각이 나오는 것을 확인했다. M070 경위는 `git` 기록(4b22239 의 시각 11-14 02:16:55·부모 10e9e09·변경 문서 두 개 +47/−23·제목 끝 #197)과 요청 가지의 R-330·R-331·R-333·R-334 원문으로 맞췄다. 카드가 가리키는 파일·절·규칙(`인수인계/도구/README.md` 의 `setup_workspace.py`·AGENT_RUNBOOK J1 8번·§0-1·§0-2 17번과 19번·§3 45번·AGENTS §2-1)은 저장소에서 다시 찾아 있는 것을 확인했다.
- 카드: 14줄·5,497바이트(40줄·6 KB 이하이고 둘째 체크포인트의 목표 5,500바이트 이하 — 셋째 반영의 가지 이름 복원·J1 7번 지목으로 늘어난 만큼 소제목의 '(읽기 전용)' 을 지웠다), `### 0-2.` 제목 줄 앞까지(약 20 KB)가 카드와 §0-1 을 모두 담아 한 번에 읽는다(재부팅·재개 안내 §0-7 로 가는 길도 그 안의 §0-1 끝 문단에 있다). 변하는 값(머리 해시·R/M/P 번호·시각)은 카드에 적지 않았고 날짜가 붙은 값은 승인 요약 한 줄(2026-11-15 기준)과 결정 날짜뿐이다. 불변 규칙 5개의 핵심 문장이 카드와 AGENTS §2-1 에서 같은 것을 프로그램으로 대조했다(② 의 결정 풀이와 ③·④ 의 괄호 설명은 카드에서 줄였다).
- 새로 들어간 줄 점검(도우미): ASCII 물결표·웹 주소(카드의 `git ls-remote` 한 줄만 허용)·역슬래시·Liquid 구문·광고 번호 모양·비밀 모양·실제 블로그 이름·이 PC 경로·자리표·표 칸 수·줄 끝 CRLF 섞임 — 오류 0건(참고로 AGENTS 의 기존 `R-001` 한 줄이 걸렸다). 변경 파일 열 개가 모두 CRLF 로 유지됐고 `git diff` 가 의도한 줄만 바꿨다.
- `scripts/validate_repo.py` 오류 0건·경고 2건(기존 인수인계 문서의 Liquid 경고 둘).
- 시험(3.12, 모듈 하나씩, 시작 전 `memfree.py`): 문서를 읽는 시험 15개 모듈 876개와, 아홉 문서를 읽는 시험을 `grep -rln` 으로 더 찾아 돌린 16개 모듈 1,040개를 모두 통과했다(합계 31개 모듈 1,916개, 시험 파일은 바꾸지 않았다 — **바뀐 기존 시험 0개**). 첫 체크포인트의 마지막 문구 수정 뒤에 한 번, 독립 검증 반영을 마친 둘째 체크포인트의 최종 판에서 한 번 더 같은 31개 모듈을 돌려 두 번 모두 같은 개수로 통과했다. 병합 가지(셋째·넷째 반영 판)에서도 같은 31개 모듈을 한 번 더 돌려 같은 1,916개가 통과했다(실패 0).
- 낡은 문구 점검: '채팅 승인'·'채팅으로 먼저 물어봐'·'SESSION_START §5'·'120 KB'·'470 KB'·'채팅 메시지로만'·'§0 부터'·'운영자가 채팅에 없으면' 을 아홉 문서에서 찾았다. 남은 곳: `AGENTS.md` 규칙 8번 줄(줄 해시 시험이 지킴 — 2-1 '승인 채널 보충' 이 지금 뜻을 적음), 작업내용 §5·§0-3·§3 의 과거 기록(11-13 아침 채팅 승인 012–014 등 — 지난 사실), 따옴표로 일부러 인용한 정정 문구, HANDLER 의 역사 절 둘(§3 P1 재개 절차·§10 5번), `docs/SESSION_START.md` 의 PR 사전 한 줄(역사). 둘째 체크포인트 뒤에는 '영구'(작업내용 19번 ⑤)·'운영자 요청이 있는 것만'(AGENTS 규칙 3·카드)·'앞 40줄'(입구 문서 일곱 곳)·'작업내용 §0 →' 읽기 순서(AGENT_RUNBOOK §6 5번·SESSION_START 둘)가 열 문서에서 0건이다(이 항목 안의 인용은 제외).
- 스스로 모의(저장소 안내를 따라가며 짚어 본 것 — 이 구현자는 지시서와 모의 시험 보고서를 먼저 읽어 완전히 새 눈은 아니고 독립 모의 시험은 총괄이 따로 한다): CLAUDE.md 에서 시작하면 두 번 읽기(CLAUDE.md → 작업내용 `### 0-2.` 제목 줄 앞까지)로, README 에서 시작해도 HANDLER 맨 위 안내를 거쳐 세 번 읽기로 '지금 상태 읽는 법·불변 규칙·다음 3단계·푸시 권한이 없을 때'에 닿는다. AGENTS.md 한 파일에서도 불변 규칙 5개와 읽는 순서에 닿는다. 카드의 명령 두 가지는 실제로 돌려 값이 나오는 것까지 확인했다.
- 독립 검증 1차(세 렌즈 — A 사실·정합 fix_required, B 시험·범위 pass, C 새 세션 모의 2차 일부만 가능)를 받아 지적을 둘째 체크포인트에서 반영했다(위 '둘째 체크포인트' 항목). 둘째 체크포인트의 재검증(A 사실·정합 pass — 필수 0·권고 3·정보 4(새 지적 기준), B 시험·범위 pass — 필수 0·권고 0·정보 10)을 받아 권고 3건(카드 첫 항목 `git log -3` 에 가지 이름 복원·CLAUDE/GEMINI '핵심:' 줄에 'AI 세션의' 주어·§0-3 새 행의 MERGEPOL1·APP15 상태)과 값싼 정보(카드의 J1 7번 지목·AI_기억 README 두 곳·AGENT_RUNBOOK 알림 번호 시점·병합 안내 규칙 끝의 '탓하는 표현 없이 직전 안내 문구 점검'·이 항목의 MERGEPOL1 정정 문장)를 병합 가지에서 총괄이 고쳤다(셋째 반영). 셋째 반영분은 A 가 다시 대조해 pass(필수 0·권고 5·정보 4 — 새 지적 기준)였고 그 권고(시간 표기·낡은 칸과 정정 표시·WORKLOG 숫자·'재검증 두 건' 표현)도 고쳤다(넷째 손질). 넷째 손질분의 재대조(A pass — 필수 0·권고 2·정보 4 — 새 지적 기준)에서 나온 손질(2회차 시각 표기·이 ⑦ 문장·시제·§0-3 상태 표기·표시 없던 그림자 줄·크기 값·확인 번호 구절)도 마쳤다(다섯째 손질). 11-15 09:3x 에 도착한 그림자 실행 2회차 결과(운영자 채팅 한 줄과 압축 파일)는 AI 가 읽어 숫자 20가지를 원본과 대조한 뒤 §0-3 두 행에 적었다.

### 남은 이슈 / 다음 AI 주의
- **`README.md`**(공개 사이트로 서비스되는 파일)는 운영자 승인(T3)이 필요해 고치지 않았다 — 읽는 순서(HANDLER → AI_COLLAB → WORKLOG → AGENTS)를 '작업내용 §0-A → WORKLOG → AGENTS' 로 바꾸는 변경은 별도 승인 항목이다. 지금은 HANDLER 와 AI_COLLAB 맨 위가 작업내용 §0-A 로 보내 길이가 이어진다. `.github/copilot-instructions.md` 의 읽는 순서(L22·L38)도 `.github` 라 이 묶음 밖이다.
- **도구 이관**(저장소 `인수인계/도구/work/` 의 `make_request.py`·`notice_tools.py` 최신화, `make_merged_notice.py` 이관, `setup_workspace.py`·도구 README 의 요청 가지 이름 정정, 정기 현황 알림 프롬프트의 4시간 시절 서술 — 시험이 낱말을 못박고 있어 시험과 함께)은 후속 묶음이다. 카드가 '저장소 사본은 최신이 아닐 수 있다' 고 밝혀 두었다.
- **승인 규칙 옛 문구**: `AGENTS.md` 규칙 8번 줄(`tests/test_telegram_inbox_docs.py` 의 줄 해시로 고정)은 그대로라 옛 '채팅 메시지' 문구가 남아 있다. 줄을 바꾸려면 운영자 승인과 시험의 해시 갱신이 따로 필요하다. 같은 옛 문구가 이 묶음 밖의 `docs/CHARTER.md`(승인 규칙)·`docs/ACTIONS_GUIDE.md` 일부 줄(3-12·3-17 등)·`docs/SECURITY_GUARDRAILS.md` 의 main 보호 규칙 서술(L157 부근 — AI 의 main 직접 push 금지 보충)에 남아 있다.
- **MERGEPOL1**(다음 묶음)이 `docs/AI_MERGE_POLICY.md` 를 추가하면 AGENTS §2-1 의 2번·작업내용 §0-2 19번 ⑥·§3 46번의 '(다음 묶음이 추가)'·'정책 문서화·시험 중' 표현과 카드 2번·4번의 '지금 정본은 §0-2 19번'·'결정됨·꺼짐' 을 사실대로 고쳐야 한다. 이 묶음은 그 문서를 링크가 아니라 코드 글씨로만 가리킨다(아직 없는 파일). 켜는 변경이 병합된 뒤에는 불변 규칙 ② 와 '지금은 운영자만' 문구도 바꿔야 한다.
- 병합 가지를 만들 때 총괄이 카드 4번(승인·결정됨·아닌 것)·§0-2 19번·§3 46번이 그 시점 사실과 맞는지 다시 대조한다(상태 문장은 쓰는 도중에도 낡는다 — 이 묶음을 쓰는 한 시간 사이에도 M070 병합 경위 정정 하나와 확인 016 결정 하나가 들어왔다).
- 병합된 M070 항목(WORKLOG13)의 '이 문서의 병합 부탁은 … 따라간다' 는 앞날 서술이었고 실제 병합 경위와 다르지만 과거 기록이라 고치지 않았다 — 사실은 작업내용 §5 2026-11-13 맨 아래 줄과 위 정정 표시에 있다. 다음 시각 이후의 일은 요청 가지의 R-334 이후 파일과 세 저장소의 git 기록으로 확인한다.

---

## [2026-11-13] Claude – DOC: 인수인계/작업내용.md 현행화 13차(WORKLOG13) — 확인 015(개선 승인 질문 12가지) 추천대로 전부 승인(이슈 #195)·저녁 병합 M067–M069·S2c-1b 병합(M071 22:35)·번호 현황 정정 (T1 — 문서 두 개)

**작업자**: Claude (총괄 — 이 PC 의 새 작업 폴더·가지 `ai/claude/M070-worklog13`). 기준은 블로그 main 10e9e09([M071] 11-13 22:35 병합 — 이 문서를 고치기 시작한 때의 main 은 ca51d49 였고 커밋 때 10e9e09 위로 옮겼다).
**대상**: Chance 블로그 — `인수인계/작업내용.md` 와 이 항목(`WORKLOG.md`). 코드·시험·설정·워크플로·광고 표면·`pipeline/blogs.json`·`pipeline/source_registry.json`·글 파일·정지 변수는 바꾸지 않았다.
**등급**: T1 — 문서.
**목적**: 현행화 12차(M069)는 20:03 기준이라 확인 015(개선하다 찾은 승인 질문 12가지)를 '오늘 밤 22시 30분 무렵 보낼 계획·아직 안 보냄'이라고 적었고 L1·S2c-1·12차 자신을 '병합 가지 검사 중·독립 검증 중·점검 중'이라고 적었다. 그 뒤 L1(M067 20:10)·S2c-1(M068 21:27)·12차(M069 21:39)가 병합됐고 015 가 R-326 으로 21:41 에 나가 운영자가 이슈 #195(21:47)로 '추천대로 전부 승인'했으며 S2c-1b 는 독립 검증을 통과해 M071(부탁 R-328 22:23)로 22:35 에 병합됐다. 그렇게 적은 줄을 사실(승인 기록·병합 시각)로 바로잡고, 번호 현황과 '마지막 갱신 이후 추가' 줄에 저녁 사건을 시각 순으로 덧붙인다.

### 변경 사항
- **인수인계/작업내용.md**(23줄 — 새로 쓴 문장은 모두 같은 줄 안에서 바꿨고 줄 추가·삭제는 없다): 머리 '마지막 갱신' 줄에 괄호 한 구절 / §0-3(제목 괄호·블로그 상태 행 둘(S2c)·개선 자체 진행 행·확인 요청 현황 행·WORKLOG12 행) / §0-5(저녁 번호 현황 머리와 '다음 값') / §0-6 ②(확인 번호 한 구절) / §0-7(확인 요청 경계 한 구절) / §1(저녁 큰 흐름 첫 항목의 병합 목록·S2c·열린 것) / §2(개선 자체 진행 행·S2c 행·문서 현행화 행) / §3(서두 괄호·38번 머리·상태 칸·⑨·44번 행·45번 행 전체 — '아직 안 보낸' 을 '승인된' 확인 015 로, R-326 번호와 AP 의 대응·아직 안 물은 것 추가) / §4 18번 ⑤ / §5 2026-11-13(백로그 설명 한 문장·번호 줄·'마지막 갱신 이후 추가' 줄) / §6 Chance 행(S2c 상태 한 구절). 머리의 '마지막 갱신'(20:03) 자체는 그대로 두었다.
- **WORKLOG.md**: 이 항목 추가(그 밖의 줄은 바꾸지 않음).

### 검증 증거
- 사실은 쓰는 시점(11-13 22:0x–22:3x)에 직접 읽었다: 요청 가지 R-320–R-328 의 발송 시각(요청 커밋 시각 R-323 21:36·R-324 21:37·R-325 21:38·R-326 21:41·R-327 21:48·R-328 22:23)과 머리 0a3aa78, 병합 M067 20:10·M068 21:27·M069 21:39(PR 194 의 병합 시각 21:39:36 — 문서의 병합 시각은 앞선 값과 같이 분 단위로 버림), 운영자 이슈 #195(소유자 계정·라벨 운영자응답·21:47·선택 ①), R-326 의 12가지와 백로그의 AP 대응, S2c-1b(체크포인트 b42d854·병합 가지 M071 bf0517e·PR 196·7파일 +321/−6·22:35 병합 — 블로그 main 10e9e09 는 한 커밋 부모 ca51d49·트리 042cda9f03 = 가지 트리·라이브 글 38/사이트맵 45/피드 38/광고 줄 1), 번호 도구(다음 P057·M072·확인 016).
- 독립 사실 점검(구현자와 다른 읽기 전용 에이전트가 원자료를 직접 대조)의 첫 판이 fix_required(필수 3·권고 7·정보 6)를 냈고 모두 반영했다 — 필수: M069 병합 시각 21:40→21:39·'부탁 뒤 2분'→1분 안(42초)·§0-6 ② 의 옛 확인 번호 015→016, 권고: 20:03 값이 섞인 56·129·158 줄(L1 M067·S2c-1 M068·12차 M069 병합과 S2c-1b 상태)·38번 머리와 상태 칸·AP11(측정만)·AP15(문장 색만) 범위 표시와 '아직 안 물은 것' 누락 셋·R-326 번호와 AP 의 대응·66·297번 줄 문구·번호 현황과 '마지막 갱신 이후 추가' 줄의 시각 순서. 재점검(같은 점검자): 필수 1(점검 도중 22:35 에 S2c-1b 가 병합돼 '병합 부탁 중' 서술이 낡음)·권고 3(20:01 값으로 남은 S2c 상태 줄 넷·'R-329 는 이 문서의 부탁' 단정·반영 위치 목록)·정보 4 — 모두 반영해 3차판을 만들었다(M071 병합 반영·S2c 상태 줄 갱신·다음 요청 번호는 'R-329 이상'·반영 위치 정정·§0-3 제목 표시·확인 요청 경계). 3차판에서 바뀐 줄의 재확인(같은 점검자): pass(필수 0·권고 3·정보 5) — 권고(§2 문서 현행화 행 한 줄·'마지막 갱신 이후 추가' 줄의 반영 위치 목록에 §0-7·§6·WORKLOG 증거의 줄 수와 범위)와 정보(§0-3 제목 표시·재확인 문구)도 반영했다.
- 바뀐 줄 47개(작업내용.md 23줄 수정·WORKLOG.md 24줄 추가)에서 물결표·웹 주소·역슬래시·Liquid 구문·광고 번호·비밀 모양·이 PC 경로·이메일·남은 자리표시자 0건, 수정한 표 행의 칸 수 불일치 0건(§0-3 3칸·§3 4칸), 작업내용.md 에서 옛 문구('아직 안 보냄'·'22시 30분'·'21:40'·'부탁 뒤 2분'·옛 `015`·'S2c-1 구현·시험 중/독립 검증 중'·'병합 부탁 중') 0건(WORKLOG 새 항목은 이 낱말들을 일부러 인용하고, 머리 20:03 줄의 옛 상태 서술은 그대로 두고 괄호로 후속 위치를 가리킴), 줄 끝은 작업 폴더 사본 CRLF(저장소 안은 LF).
- 문서를 읽는 시험 15개 모듈 876개를 3.12 에서 모듈 하나씩 통과했고(시험 파일은 바꾸지 않았다 — 고치기 전과 같은 개수) `scripts/validate_repo.py` 오류 0건·경고 2건(기존 인수인계 문서)이다. 전체 시험은 병합 가지 검사(CI)가 돌린다.

### 남은 이슈 / 다음 AI 주의
- 승인된 12가지는 아직 하나도 구현하지 않았다(23:00 재부팅 뒤 앱이 다시 열려 AI 가 이어진 뒤에 시작). 구현 전에 코드로 다시 확인하고 병합이 필요한 항목마다 병합 부탁을 따로 올린다 — §3 45번의 시작 순서를 따른다. 승인은 R-326 의 12가지에만 유효하다(아직 안 물은 것과 발행 정지 해제·광고·AdSense·새 공개 페이지·차트는 승인이 아니다). 7번(검사 속도)은 측정만이고 값을 붙여 다시 묻는다.
- S2c-1b(M071)는 22:35 에 병합돼(블로그 main 10e9e09 — 한 커밋·트리 일치·7파일·라이브 값 그대로를 직접 확인) 병합완료 확인이 main 검사 뒤 따로 나가고, 이 문서의 병합 부탁은 알림 번호 M070 을 손으로 적어 따라간다(M071 이 먼저 검사를 마쳐 먼저 나갔다 — 도구의 다음 병합 번호는 M072). 이 문서가 병합되면 직접 확인하고 병합완료 확인을 따로 보낸 뒤 '마지막 갱신 이후 추가' 줄에 덧붙인다.
- 이 문서는 11-13 밤 스냅샷이다. 이후 상태는 '마지막 갱신 이후 추가' 줄에 덧붙인다. 시험이 못박은 낱말을 지우지 않도록 고치기 전에 `grep -rn 작업내용 tests` 로 확인한다.

---

## [2026-11-13] Claude – DOC: 인수인계/작업내용.md 현행화 12차(WORKLOG12) — 11-13 오후·저녁: 소통 방식 전환(텔레그램·이슈)·자체 개선 허락의 범위와 한계·병합 M063–M066·개인 PC 시험 0–6단계 통과·S2c 설계와 확인 014·개선 백로그 요약·혼자 이어 가는 길 (T1 — 문서 두 개)

**작업자**: Claude (구현 에이전트 — 총괄 지시서 WORKLOG12 에 따라 이 PC 의 새 작업 폴더·가지 `ai/claude/NO-MERGE-worklog12-wip` 에서 체크포인트 커밋만 했다 — 푸시·PR·병합 가지 없음). 기준은 블로그 main d503c1b([M065] 11-13 17:25 병합).
**대상**: Chance 블로그 — `인수인계/작업내용.md` 와 이 항목(`WORKLOG.md`). 코드·시험·설정·워크플로·광고 표면·`pipeline/blogs.json`·`pipeline/source_registry.json`·글 파일·정지 변수는 바꾸지 않았다.
**등급**: T1 — 문서.
**목적**: WORKLOG11(M063)이 11-13 09:08 까지 반영한 단일 현황 문서를 11-13 저녁 기준으로 고친다 — 운영자의 마지막 채팅 지시로 소통이 텔레그램 알림(AI→운영자)과 GitHub 이슈(운영자→AI)로만 바뀐 것과 프로그램 성능 개선의 자체 진행 허락(범위 T0–T2, 병합은 운영자만·T3·발행 정지 변수·광고 표면은 확인 요청과 이슈 답 뒤에만), 병합 M063(10:10)·M064(앱 83722d6 13:01)·M065(17:25)·M066(앱 창 한 개 SINGLEWIN, 앱 main bbe5bb7 19:41), 운영자가 Package 를 다시 만들어 성공하고 개인 PC 시험 0–6단계 통과를 보고한 일(이슈 #190), 텔레그램 확인 012·013·014(S2c 5가지 결정 '기본값 전부' — 이슈 #191)와 채팅 승인 012–014 와의 번호 이름 겹침, 개선 발굴 백로그(고유 125건·묶음 L1–L8·질문 AP1–AP18·후보 W1–W16), 구현을 마친 묶음(L1 은 병합 가지 M067 이 앱 검사 중, S2c-1 은 독립 검증 중), 이 PC 의 23:00 재부팅 뒤 혼자 이어 가는 길을 반영한다.

### 변경 사항
- **인수인계/작업내용.md**: 머리 '마지막 갱신'·기준 / §0 머리말 안내·§0-1 덧붙임·§0-2(15번 정정, 17·18번 추가)·§0-3(진행 중인 일 표 다시 씀)·§0-4(시험 데이터 한 문장)·§0-5(저녁 번호 현황)·§0-6(새 함정 여섯)·새 §0-7(혼자 이어 가는 길) / §1(저녁 큰 흐름 첫 항목) / §2(첫 표 다시 씀) / §3(제목·서두·38·40·41번 정정, 42–45번 추가) / §4(18번 추가) / §5(2026-11-13 절에 병합 7건 표·오후 사건·백로그 요약 표·알림 R-301–R-319 목록·'마지막 갱신 이후 추가' 줄 — 마감 뒤 사건(R-320 병합 부탁·M067 병합·병합완료 확인 R-321)을 그 줄에 적음) / §6(서두·Chance 줄). 기존 줄은 재배치하지 않았고 옛 행 일부(§0-3·§2 표)는 글자 그대로 재사용했다.
- **WORKLOG.md**: 이 항목 추가(그 밖의 줄은 바꾸지 않음).

### 검증 증거
- 사실은 쓰는 시점(11-13 18:56–20:03)에 직접 읽었다: 블로그 main d503c1b·앱 main bbe5bb7·루트 main 2f699ba(`git ls-remote`), 병합 M060–M066 의 병합 시각과 PR 번호(공개 REST)와 병합 트리 = 가지 트리·부모 한 커밋(git 으로 일곱 건 모두 대조), 세 저장소 열린 PR 0건, 공개 글 38·사이트맵 45·피드 38·광고 스크립트 1줄(공개 주소 직접 읽기), 앱 Package 워크플로 실행 목록(11-13 07:48 실패·13:20 무렵 성공)과 그림자 실행 목록(1회차 하나), 운영자 이슈 #190·#191(소유자 계정·라벨 운영자응답·열림 상태), 요청 가지 R-301–R-319 앞머리와 푸시 시각, 번호 도구(다음 P056·M067·확인 015), 백로그 요약은 읽기 전용 합성 결과와 대조.
- 새로 들어간·바뀐 줄 178개(작업내용.md 154·WORKLOG.md 24)에서 물결표·웹 주소·역슬래시·Liquid 구문·실제 블로그 ID·광고 번호·비밀 모양·이 PC 경로·옛 영문 워크플로 이름 0건, 표 칸 수 불일치 0건, 줄 끝 전부 CRLF(작업 폴더 사본 — 저장소 안은 LF).
- 문서를 읽는 시험 15개 모듈(작업내용.md 를 읽는 8개·WORKLOG 를 언급하는 6개·`test_validate_repo`, 모두 876개)을 3.12 에서 모듈 하나씩 통과하고(고치기 전 기준 d503c1b 에서도 같은 876개 통과 — 시험 파일은 바꾸지 않았다) 그중 11개 모듈 423개는 3.10 에서도 통과, `scripts/validate_repo.py` 오류 0건·경고 2건(기존 인수인계 문서), 블로그 전체 시험(`unittest discover -s tests`, 3.12 시스템 파이썬) 한 번 8,668개 통과(건너뜀 2·실패 0·19분 43초, 흔들림 관찰 없음)했다 — 전체 시험은 마감 20:03 문서 상태로 돌렸고 그 뒤 편집(문구 정정과 마감 뒤 사건 한 줄)은 편집 뒤마다 위 15개 모듈(편집 9 뒤)과 11개 모듈 423개(편집 10 뒤)·사실 점검·새 줄 점검·검사기를 다시 돌려 확인했다. 문서 사실 점검 도구(병합 표·알림 목록·번호·머리 해시를 git·요청 가지·번호 도구와 기계 대조 — 저장소 밖 보고서 폴더)는 152 항목 통과(고치기 전 문서에서는 12개 빨강 뒤 중단)·새 줄 점검 0건·변이 시험 26개(항목마다 7·9·10개) 모두 적발(원복 sha256 같음).

### 남은 이슈 / 다음 AI 주의
- 이 문서는 11-13 저녁 스냅샷이다. 상태가 달라지면 §5 2026-11-13 맨 아래 '마지막 갱신 이후 추가' 줄에 덧붙이고(총괄) §0-3 의 해당 행만 고친다. 번호(§0-5)는 스냅샷이라 실제 다음 번호는 `next_notice_no.py` 가 정한다. 진행 중 묶음(L1·S2c-1)의 상태는 작성 시점 값이다 — L1 은 독립 검증을 마쳐 병합 가지 M067(머리 8c21b29)이 앱 검사 중이고 S2c-1 은 독립 검증 중이었으며(진행 현황 P055 이후) SINGLEWIN 은 M066 으로 병합됐다(병합완료 확인 '정상' R-319 19:58).
- **확인 필요(읽을 수 없거나 근거가 없어 채우지 않음)**: 발행 정지 변수 `PIPELINE_PAUSE` 의 현재 값(운영자 쪽 사실 — 공개 기록으로는 11-09 이후 새 글 커밋이 없음)·개인 PC 시험 7단계 표의 나머지 칸과 화면 배율 125·150%·한글 입력기·실제 붙여넣기(보고받지 않음)·운영자 채팅 보고 원문(저장소에 올리지 않음 — 요약만)·자동 이어받기(예약 작업·시작 앱)를 따로 묻는 확인 요청(R-321 까지 없음 — 기억 기록은 '물었다'고 적혀 어긋나 총괄 확인 필요)·오늘 밤 22시 30분 무렵 보낼 계획인 확인 015 와 마지막 안내의 실제 발송 여부(요청 가지 R-322 이후 파일로 확인)·이 PC 의 23:00 재부팅 뒤 앱이 다시 열렸는지.
- 안내 문서 `AGENTS.md`·`CLAUDE.md`·`docs/SESSION_START.md` 는 '승인은 채팅 메시지로만 유효(예외: 이슈 양식)'라고 적혀 있어 11-13 오후의 소통 방식 전환(채팅을 못 읽음)을 아직 반영하지 않았다 — 한두 줄 정정 후보(이번 묶음 범위 밖 — 이슈 양식 예외가 이미 있어 동작은 충돌하지 않음).
- 시험이 못박은 낱말을 지우지 않도록 이 문서를 고치기 전에 `grep -rn 작업내용 tests` 로 확인한다.

---

## [2026-11-12] Claude – DOC: 인수인계/작업내용.md 현행화(11-10 12시 40분 이후 사흘치) — 병합 M040–M059 20건·확인 요청 009–011·진행 현황 2시간 주기·병합완료 확인 새 방식 반영, 독립 점검 지적 반영(11-13) (T1 — 문서 한 파일)

**작업자**: Claude (구현 에이전트 — 총괄 지시서에 따라 새 작업 폴더 `wt_worklog`, 가지 `ai/claude/NO-MERGE-worklog-wip` 에서 체크포인트 커밋만 했다). 독립 점검(검증자)은 11-12 21:14 무렵 **조건부 통과**(낮음 5·정보 8)였고 11-13 아침 수정 라운드에서 13건을 모두 고쳤다.
**대상**: Chance 블로그 — `인수인계/작업내용.md` 와 이 항목(`WORKLOG.md`). 코드·시험·설정·워크플로·광고 표면·`pipeline/blogs.json`·`pipeline/source_registry.json`·글 파일·정지 변수는 바꾸지 않았다.
**등급**: T1 — 문서.
**목적**: 마지막 갱신이 11-10 12시 40분(M039)이었던 단일 현황 문서를 11-13 아침 기준으로 고친다 — 그 사이 병합 M040–M059(블로그 12건·데스크톱 8건)·운영자 결정(확인 요청 009 결정·010 승인·011 보류, 개인 PC 제한 사용·보안 결정 9항목, 확인 필요 모음 규칙 7가지, 진행 현황 2시간 주기, 병합완료 확인 새 방식)·11-12 23:00 재부팅과 11-13 07:04 재개·켜는 변경 3종 승인(운영자 채팅 11-13 07:2x — 확인 012·013·014 모두)과 첫째·둘째 변경의 병합(M060 07:39·M061 08:09 — 둘째로 값 여섯 개가 켜지고 소개 페이지 문구가 바뀜, 일시정지 중이라 새 글 0)·셋째의 병합(M062 08:27 — 최소 품질 관문·제한 재개 잠금이 켜져 켜는 변경 세 가지 모두 병합·확인 끝, 병합완료 확인 R-294·R-297·R-299)·그림자 실행 1회차(11-13 08:3x 운영자 직접 — 채팅 보고 후보 4건 중 4건 통과, AI 가 결과 파일을 읽어 숫자 일치 확인)와 남은 2회(11-14·11-15 예정, 서로 다른 날)·확인 011 에 붙은 시험용 빌드 실행 로그(이슈 #186, 07:53)와 앱 빌드 수정 시작(R-296)을 반영한다.

### 변경 사항
- **인수인계/작업내용.md**: 머리 '마지막 갱신'·기준 / §0-1(5·6번 줄)·§0-2(2·3번 고침, 15·16번 추가)·§0-3(진행 중인 일 표 전체 다시 씀)·§0-4(표 한 행·문단 한 곳)·§0-5(번호 현황·병합완료 확인과 보내는 법)·§0-6(새 함정 12가지) / §1(11-13 큰 흐름 첫 항목·사용자가 할 일) / §2(첫 표를 다시 쓰고 11-10 스냅샷 행은 2-2 로 이력 보존) / §3(37번 결정됨·38번 갱신·39–41번 추가) / §4(17번 다시 씀) / §5(2026-11-13·11-12·11-11 절 새로, 11-10 절에 12:41 이후 이어 붙임, 병합 표 20행) / §6(Chance 줄).
- **수정 라운드(11-13)**: 독립 점검 지적 13건을 모두 고쳤다 — §6 머리 문장·켜는 변경 준비 상태(11-12 22:47 새 판의 숫자)·'재개 뒤' 추정 표시·함정 ⑥ 원인 문장·병합완료 확인 도구 안내·줄 끝 표현·저장소 밖 도구 표시·고정 문장 비율 65–85%·병합 번호 범위 표기·확인 번호 010 의 두 뜻·운영자 답 시각·이력 속 '당시 §0-3' 표시·시점 있는 숫자(열린 PR·확인 필요 모음)를 11-13 07:13 에 다시 읽어 적음. 새 사실(재부팅·재개·진행 현황 P043–P045)도 더했고, 총괄 정정에 따라 켜는 변경 상태 문장을 '승인됨(채팅 11-13 07:2x)·한 번에 하나씩 병합·세 가지 모두 병합 끝(M060 07:39·M061 08:09·M062 08:27)'으로 썼고 값이 켜진 서술('꺼진 채')도 ② ③ 병합 기준으로 고쳤으며 확인 011 의 '보류' 서술에는 07:53 의 빌드 로그 접수를 덧붙였다('승인 질문 발송 준비' 문장은 없앰, 문서 작성 시점 값 표시).
- **WORKLOG.md**: 이 항목 추가(그 밖의 줄은 바꾸지 않음).

### 검증 증거
- 병합 표 20행(M040–M059)의 번호·요청 R·저장소·PR·병합 시각(KST)·main 머리 7자를 두 저장소의 first-parent git 기록과 요청 가지의 요청 파일 앞머리에 기계 대조: 불일치 0(독립 점검도 같은 결과).
- 현재 사실은 쓰는 시점(11-13 07:11–09:10)에 직접 읽었다: 블로그 main 6c39942(07:11, 검사·배포 초록) → 07:39 에 켜는 변경 ① 이 병합돼 4888ac3(07:47 — 한 커밋 앞섬·병합 트리가 가지 트리와 같음·검사 둘과 사이트 빌드·게시·반영 확인 다섯 건 성공, 실패 알림만 건너뜀) → 08:09 에 ② 가 병합돼 f5a6534(08:14 — 한 커밋 앞섬·병합 트리가 가지 트리와 같음·사이트 빌드·게시·반영 확인과 검사 3.12 성공, 검사 3.10 은 그때 진행 중) → 08:27 에 ③ 이 병합돼 eba86e1(08:28 — 한 커밋 앞섬·병합 트리가 가지 트리와 같음·사이트 빌드·게시·반영 확인 성공, 검사 3.10·3.12 는 그때 진행 중, 병합완료 확인 R-299 08:35)·데스크톱 main 270c7cc·루트 main 2f699ba(두 곳은 변화 없음)·열린 PR(07:13 세 곳 0건 → 07:39 블로그 1건 PR 185 → 07:47 블로그 0건 → 08:05 블로그 1건 PR 187 → 08:15 블로그 0건 → 08:26 PR 188 → 08:28 블로그 0건, 08:07 데스크톱·루트 0건)·공개 글 38·사이트맵 45·피드 38·광고 스크립트 1줄·확인 필요 모음 이슈 '지금 해야 할 일 0건'(이슈 갱신 11-13 03:36)·요청 가지 R-300(진행 현황 P047, 08:59)·R-299(M062 병합완료 확인 '정상' 08:35)·R-298(켜는 변경 ③ 병합 부탁 M062, 08:26)·R-297(M061 병합완료 확인 '정상' 08:18)·R-296(확인 011 답 접수 — 진행 현황 P046, 08:01)·R-295(켜는 변경 ② 병합 부탁 M061, 08:06 — R-296 보다 늦게 나감)·R-294(M060 병합완료 확인 '정상' 07:47)·R-293(① 병합 부탁 07:33)·운영자 이슈 마지막 #186(07:53, 확인 011 에 붙인 빌드 실행 로그).
- 새로 들어간 줄 163개에서 물결표·웹 주소·역슬래시·Liquid 구문·실제 블로그 ID·광고 번호·비밀 모양·옛 영문 워크플로 이름 0건, 표 18개의 칸 수 일치, 줄 끝 전부 CRLF(작업 폴더 사본 — 저장소 안은 LF), 백틱·굵게·괄호 짝 점검 걸림 0.
- 문서를 읽는 시험 8개 모듈(`test_agent_docs` 33·`test_chance_credit` 67·`test_chance_credit_fix` 53·`test_glossary_docs` 10·`test_main_image_run` 39·`test_notice_requests` 56·`test_ops_inbox_cleanup_docs` 32·`test_telegram_inbox_docs` 22)과 WORKLOG 를 언급하는 6개 모듈(`test_guardrails` 119·`test_operator_loop_docs` 54·`test_publish_paths` 78·`test_run` 76·`test_site_cleanup` 20·`test_workflow_names` 37)·`test_validate_repo` 180 을 3.12 에서 모듈 하나씩 통과, `scripts/validate_repo.py` 오류 0.

### 남은 이슈 / 다음 AI 주의
- 이 문서는 11-13 아침 스냅샷이다. 병합이 하나 끝날 때마다 §0-3·§2 의 해당 줄만 고친다(전체를 다시 쓰지 않는다). 번호 현황(§0-5)은 스냅샷 값이고 실제 다음 번호는 `next_notice_no.py` 가 정한다.
- **켜는 변경 상태 문장은 병합이 진행되는 동안 계속 낡는다(모두 문서 작성 시점 값)**: 지금은 '승인됨(운영자 채팅 11-13 07:2x, 확인 012–014)·한 번에 하나씩 병합·세 건 모두 병합·확인 끝(M060 07:39·병합완료 확인 R-294 정상, M061 08:09·R-297 정상, M062 08:27·R-299 정상)·그림자 실행 1회차 끝(채팅 보고 4/4 통과, AI 가 결과 파일 읽어 점검)·2·3회차 11-14·11-15 예정'으로 적혀 있다(문서 안 위치: 머리·§0-3 둘째 문단과 표 행(일시정지와 제한 재개 순서·켜는 변경 3종·Fact 경로 행·NOAA 행)·확인 요청 현황 행·§0-5 번호 현황·§1 첫 항목 ④·⑦·사용자가 할 일·§2 첫 행·§3 38번 ②와 41번·§4 17번·§5 2026-11-13 절과 2026-11-12 켜는 변경 준비 줄·§6 Chance 줄). 확인 011 후속(빌드 수정 병합 뒤 Run workflow 를 한 번 더 눌러 달라는 안내)은 §0-3 앱 행·확인 요청 현황 행·§1 ⑤·사용자가 할 일·§2 개인 PC 행·§3 40번·§4 17번·§5 2026-11-13 에 적혀 있다. 세 건 모두 병합됐다(M060–M062). §5 2026-11-13 절에 세 항목으로 적었고 병합 표(M040–M059)는 11-12 까지라 다음 갱신 때 표에 더한다. 번호(§0-5)는 스냅샷이라 실제는 `next_notice_no.py` 가 정한다(확인 012–014 는 채팅으로 답해 요청 파일이 없어 텔레그램 확인 번호 012 는 아직 안 쓰였다 — 총괄 판단 11-13 08:36).
- **저장소 문서의 낡은 알림 주기 서술**: `인수인계/도구/정기_현황_알림_프롬프트.txt`·`인수인계/도구/README.md` 는 4시간 시절(230분) 판이고 시험(`test_notice_tools`)이 그 낱말을 못박고 있다 — 2시간 규칙(110분)에 맞추려면 시험과 함께 고치는 작은 묶음이 필요하다. `docs/AGENT_RUNBOOK.md`·`docs/ARCHITECTURE.md`·`인수인계/요청함/README.md` 에도 같은 서술이 있다. 최신 규칙의 정본은 이 문서 §0-2 2번이다.
- `docs/ACTIONS_GUIDE.md` 의 '정기 실행 28번' 은 '슬롯 28번(하루 두 슬롯×14일)'이 정확한 표현이다(정보급 문서 후속 — 총괄 11-13 08:36).
- `docs/REQUEST_BRIEFING.md` §8 은 2026-10-27 밤 기준이라 많이 낡았다(총괄이 따로 갱신하는 문서 — 이번 묶음에서 건드리지 않음).
- 시험이 못박은 낱말을 지우지 않도록 이 문서를 고치기 전에 `grep -rn 작업내용 tests` 로 확인한다.

---

## [2026-11-10] Claude – WDWEEK: 워치독 주 단위 보완 — 제한 재개 잠금이 켜진 Chance 만 마지막 글 허용 시간 +7일·'어제 새 글 없음' 알림 없음, 그 밖은 바이트까지 같음 (결함 D-169 해소, 결정 D-220–D-224) (T2 — 병합 전·독립 검증 전, 켜는 변경은 따로)

**작업자**: Claude (WDWEEK 구현자). 총괄 지시서 `audit6/WDWEEK_BRIEF.md` 를 그대로 따랐다 — 운영자 승인 008(2026-11-10)의 재개 조건 '주 1–2편'에서는 글이 며칠 없는 것이 정상인데 워치독의 `STALE`(Chance 36시간)·`NO_POSTS_DAY` 는 하루 한 편에 가깝던 때의 기준이라 켠 직후부터 거짓 경보가 쌓인다(결함 D-169). 켜기 전에 이것을 고치는 묶음이다. 블로그 `origin/main` `b6b5ea7`(M043 병합 직후)에서 시작해 새 작업 폴더 `wt_wdweek`(가지 `ai/claude/NO-MERGE-wdweek-wip`)에서만 일했고, 작업 도중 main 이 `0752fda`(M044 병합 직후)로 앞서가 총괄 지시로 그 위로 옮겼다(rebase — 충돌은 `docs/DEFECT_REGISTER.md` 표 끝 한 곳뿐이었고 M044 의 D-210–D-219 뒤에 D-220–D-224 를 번호순으로 이었다. 코드·시험·그 밖의 문서는 충돌이 없었다). 로컬 커밋 둘까지만 만들었다(push·병합 가지·PR 은 만들지 않았다 — 최종 병합 가지는 총괄이 한 커밋으로 만든다). 네트워크 접속은 하지 않았다(로컬 origin/main 이 이미 `0752fda` 라 `git fetch` 를 하지 않았다).
**대상**: `pipeline/health.py`·`scripts/watchdog.py`·`tests/test_health_weekly.py`(새)·`tests/test_watchdog_weekly.py`(새)·`tests/test_watchdog_weekly_docs.py`(새)·`tests/test_publish_paths.py`(두 곳)·문서(`docs/PUBLISH_PATHS.md`·`ARCHITECTURE.md`·`ACTIONS_GUIDE.md`·`DEFECT_REGISTER.md` 의 D-169 해결·D-220–D-224).
**등급**: T2 — 코드·시험·문서. **켜는 변경은 하지 않았다** — `pipeline/blogs.json` 값(`health.max_gap_hours` 포함)·`.github/`·광고 표면·정지 변수·Blogger 코드·글 파일은 그대로다.

### 변경 사항

- **`evaluate(..., *, weekly_cap=None)`**(`pipeline/health.py`): 키워드 전용·기본 `None` = 이전과 같음. 1 이상 정수(참/거짓 제외 — 그 밖의 값은 모두 이전 동작, 경보가 더 울리는 쪽)가 오면 주 단위 모드: ① `STALE` 허용 시간 = 설정값 + `WEEK_WINDOW_DAYS`(잠금 모듈의 7일) × 24시간(Chance 36 → 204시간), 문구에 '주 단위 기준(상한 N편): 설정값 36시간에 7일을 더했습니다' ② `NO_POSTS_DAY` 는 울리지 않는다. 나머지 검사(`FAIL_STREAK`·`RUN_FAIL_STREAK`·`REJECT_STREAK`·`UNPUBLISHED`·`PAGES_*`·`NO_ACTIVITY`)와 승인 흐름의 `DRAFT_WAITING` 변환(새 허용 시간 기준으로 `STALE` 이 울릴 때만 일어남 — 72시간 규칙 그대로)은 그대로고, 새 `Finding` 은 없다(상한에 닿아 쉬는 동안 정보 이슈를 만들지 않는다). 순수 함수 그대로(I/O·시각·무작위·네트워크 추가 없음, 임포트는 상수 하나).
- **`chance_weekly_cap(reg)`·`collect` 배선**(`scripts/watchdog.py`): 제한 재개 잠금이 켜져 있고(`lock_active`) 잠금 키가 잘못 적혀 있지 않고(`lock_key_problems` 없음) 규칙을 어기지 않고(`lock_errors` 없음) `weekly_posts_limit` 가 1 이상 정수일 때만 그 값을 주고, `collect` 는 **Chance 에만** `weekly_cap` 을 넘긴다(잠금 가드가 읽는 함수를 그대로 가져다 썼다). 그 밖(잠금 꺼짐·상한 없음·키 오타·규칙 위반·레지스트리를 읽지 못함·Chance 아닌 블로그)은 키워드를 넘기지 않아 `evaluate` 호출의 모양과 출력이 이전과 바이트까지 같다. 주 단위로 점검할 때만 로그에 `[참고] chance: 주 단위 기준으로 점검합니다…` 한 줄. **지시서보다 한 가지 더 엄격하다**: `lock_errors`(규칙 L0–L8 위반)도 본다 — 어기면 생성기 가드가 글을 만들지 않고 멈추므로 그 상태에서 경보를 늦추지 않으려는 것이다(워치독 `main` 은 레지스트리 검증이 실패하면 점검 전에 종료 1 이라 `collect` 를 직접 부를 때만 차이가 난다).
- **문서**: `PUBLISH_PATHS.md`(쉬운 설명 표 한 줄·§7-22 다시 씀 — 고른 이유·고르지 않은 대안 (가) 설정값만 204 로 올림 / (나) 경보를 그대로 두고 무시·한계를 한 줄씩·§8 L-20·§9 문단), `DEFECT_REGISTER.md`(D-169 해결·D-220 구현·D-221 허용 시간 결정·D-222 `NO_POSTS_DAY` 결정·D-223 이전 기준으로 두는 경우·D-224 한계), `ARCHITECTURE.md`(§4-2 문단·표 두 행·health 행), `ACTIONS_GUIDE.md`(3-22 표 한 줄·한계 문장, 6-5 표 두 행, 3-2 한 줄, 4-1 점검 루틴 두 줄).

### 기존 시험을 바꾼 곳(전수 — 지우거나 느슨하게 한 단언은 없다)

1. `tests/test_publish_paths.py` `test_section_7_keeps_its_numbering_and_has_the_new_limits`: §7 항목 22 의 제목을 못박던 문장 '…그리고 워치독이 주간 상한을 모른다' 를 새 제목 '…그리고 워치독은 주 단위 기준으로 바뀐다' 로 바꿨다(옛 문장은 이제 사실이 아니다). `STALE`·`NO_POSTS_DAY`·`D-169` 낱말 단언은 그대로다.
2. `tests/test_publish_paths.py` `test_the_operator_guide_lists_the_five_values_the_new_code_and_the_new_rule_range`: 운영자 안내 3-22 의 문장 '워치독의 … 기준은 아직 그것을 모릅니다' 를 '워치독은 켠 뒤 Chance 만 주 단위 기준으로 점검합니다' 로 바꿨다. `D-169` 단언은 그대로다. 옛 문장이 문서에 더는 없다는 것은 새 모듈(`test_watchdog_weekly_docs`)이 못박는다.

### 검증 증거

- **새 시험**: `test_health_weekly` 56개(꺼진 상태 격자 지문 6만 6천 칸·허용 시간 경계 정확히·1분 전·1분 뒤·격자 전체를 '허용 시간만 늘린 이전 판정'과 견주는 대조·승인 흐름·이력 날짜 이상·얕은 복제·두 달 치 흉내), `test_watchdog_weekly` 34개(잠금 규칙 위반·키 오타 전부·배선·호출 모양·`collect` 꺼진 상태 지문 35건), `test_watchdog_weekly_docs` 18개(문서가 코드와 같은 말을 한다). 새 시험 합계 108개 — 이 PC 에서 합쳐 약 15초.
- **시험 개수**(`run_discover_shard.py --count-only`): 3.12 7759 → 7867개(모듈 137 → 140), 3.10 7759 → 7867개.
- **전체 시험**(머리 `b493547`, 한 프로세스씩 모듈 이름 순서로 세 조각 — 이 PC 에서 한 번에 도는 `discover` 는 10분이 넘는다): 3.12 7867개 모두 `OK`(건너뜀 2), 3.10 7867개 모두 `OK`(건너뜀 8).
- **줄 끝 LF 사본(리눅스 CI 흉내)**: git archive(core.autocrlf=false)로 줄 끝 LF 로 내보낸 사본(CR 문자 0개)에서 3.12 로 새 모듈 셋과 관련 모듈 열두 개를 한 모듈씩 돌렸다: 전부 통과 ( test_health_weekly(56 tests) test_watchdog_weekly(34 tests) test_watchdog_weekly_docs(18 tests) test_publish_paths(78 tests) test_health(13 tests) test_health_daily(35 tests) test_draft_waiting(27 tests) test_draft_followups(117 tests) test_package_stats(31 tests) test_plan_and_watchdog(15 tests) test_watchdog_integration(25 tests) test_watchdog_upgrade(65 tests) )
- **변이 점검**(사본에서 코드·문서를 일부러 틀리게 고침 — 도구와 결과는 `audit6/wdweek/mut/`): 51개 중 새 시험이 51개를 잡았고 기존 시험만으로는 7개만 잡혔다(꺼진 상태를 바꾸는 코드 변이와 `test_publish_paths` 가 이미 못박던 문서 변이). 자기 모듈 하나만으로 잡았는지는 51/51개.
- **무작위 대조**(일회용 점검, 고정 씨앗): 무작위 30000건(3.12·3.10 둘 다, 0752fda 위로 옮긴 뒤 합친 트리에서 다시): 어긋남 0건, 꺼진/켜진 결과가 다른 칸 17669건
- **켜는 날 리허설**(진짜 저장소 이력으로 `watchdog.main()` dry-run, 토큰·네트워크 없음, 합친 트리에서 다시 돌림 — 시간은 돌린 시각의 경과 시간이다): 잠금 꺼짐(지금)에서는 Chance `STALE`(마지막 글 57시간, 허용 36시간)이 심각으로 나오고, 켜는 값 다섯을 적은 사본에서는 Chance `STALE` 이 사라지고 `[참고] chance: 주 단위 기준으로 점검합니다` 한 줄이 나오며 Blogger 쪽 `STALE`(`blogger_macat` 62시간 경과(허용 50시간)·`blogger_kcyoon` 61시간 경과(허용 50시간))은 그대로다.
- `validate_repo` 오류 0·경고 2(기존 LIQUID-1 — 인수인계 문서의 이중 중괄호).

### 남은 이슈 / 다음 AI 주의

- **켜는 변경(T3)에서 할 일은 없다**: 레지스트리 값 다섯을 적으면 코드가 잠금·상한에서 스스로 파생해 워치독이 주 단위로 바뀐다(`PUBLISH_PATHS.md` §9). 새 시험은 진짜 레지스트리 값에 묶이지 않아(사본·고정값) 켜는 변경이 깨뜨리지 않는다 — §9 의 표에 더할 것이 없다. 켠 뒤 첫 워치독 실행의 요약·로그에서 `[참고] chance: 주 단위 기준으로 점검합니다` 줄과 `STALE` 이슈 본문의 '주 단위 기준(상한 N편)' 을 확인한다(미관측).
- **한계**(D-224): `STALE` 은 마지막 활동 뒤 204시간(8.5일)에야 울린다 — 빨갛게 실패하면 `FAIL_STREAK`·`RUN_FAIL_STREAK` 이 먼저 울리지만 초록으로 조용히 건너뛰는 중단은 이전 기준보다 7일 늦게 드러난다. 승인이 평소보다 밀려 마지막 병합 뒤 204시간을 넘기면 `DRAFT_WAITING`(경고)이 울린다(의도한 승인 대기 신호). Chance 밖의 블로그는 그대로다(주간 상한이 없다 — D-168).
- **다른 문서**: `docs/SOURCE_POLICY.md` 의 '마지막 글로부터 36시간 뒤 STALE' 은 잠금이 꺼진 상태 기준이다(시험 `test_source_policy_docs` 가 못박아 이 일은 건드리지 않았다) — 켠 뒤 Chance 는 204시간이라 허용 목록을 켜는 변경이 만날 때 같이 고친다.
- **병합 충돌 예상 자리**: `DEFECT_REGISTER.md` 표 끝(D-220–D-224 — M044 의 D-210–D-219 와는 옮길 때 한 번 이었다, 다른 가지가 D-225 이후를 더하면 다시 난다)·`PUBLISH_PATHS.md` §7 끝(22)·§8 끝(L-20)·`ACTIONS_GUIDE.md` 3-22·이 파일의 맨 위. 결정 번호 대역 D-220–D-229 중 D-225 이후는 비어 있다.
- 실제 GitHub·실제 리눅스 CI 에서는 돌려 보지 못했다(윈도우의 3.12·3.10, 그리고 줄 끝을 LF 로 내보낸 사본에서만).

---

## [2026-11-10] Claude – DOC: 인수인계/작업내용.md 현행화(11-07 이후 사흘치)와 작업 요청서 7(영상 분석문 교차 검증) 결과 기록 (T1 — 문서 한 파일)

**작업자**: Claude (총괄). 문서 초안은 다른 에이전트가 쓰고 총괄이 검토·보정했다. 새 작업 폴더 `wt_m039`(가지 `ai/claude/M039-worklog-task7`)에서 일했다.
**대상**: Chance_Blog — `인수인계/작업내용.md` 와 이 항목(`WORKLOG.md`). 코드·설정·워크플로·공개 글·광고 표면·`pipeline/blogs.json` 값·정지 변수는 바꾸지 않았다.
**등급**: T1 — 문서.
**목적**: 마지막 갱신이 11-07 02시였던 단일 현황 문서를 11-10 기준으로 고치고(병합 M012–M038·운영자 결정 확인 요청 005–008·작업 요청서 6·7·진행 중 묶음), 운영자가 작업 요청서 7(영상 분석문 교차 검증)에서 정한 대로 결과를 §2·§3·§5 에 기록한다(새 현황 문서는 만들지 않는다).

### 변경 사항
- **현행화**: 맨 위 '마지막 갱신'·§0-2(상시 지시 12–14번)·§0-3(11-10 스냅샷 묶음 표로 교체)·§0-4·§0-5·§0-6(새 함정)·§1·§2(현재 표, 옛 표는 이력으로 보존)·§3(33–38번: 005–008 결정됨, 009 질문, 열린 결정)·§4·§5(11-10·11-09·11-08 블록과 M012–M037 병합 표)·§6.
- **작업 요청서 7 결과(§5 2026-11-10 소절)**: 표 1(분석문 주장 27줄 — 맞음 10·틀림 15·미확인 2, 근거 수준 6단계 칸 포함)·표 2(영상 기능·아이디어·후보 16줄 분류)·표 3(방향 검토 8항목, 추천 모두 A 채택하지 않음)·새 항목 후보 3개·중복 제거 결과·못 찾은 것. 영상 링크와 제목만 적었고 영상·자막·분석문 전문은 올리지 않았다. 영상은 열지 않아 영상 쪽 주장은 모두 미확인.
- **M038 독립 검증이 지적한 문서 보정**: M037(Gate) 병합으로 낡은 문장 다섯 곳(`docs/PUBLISH_PATHS.md` 네 곳·`docs/ACTIONS_GUIDE.md` 한 곳)을 지금 사실로 고치고, 용어집(`docs/GLOSSARY.md`)의 제한 재개 잠금 항목에 주간 상한을 더하고, 이 파일의 M038 항목에 적힌 '새 시험 합계 224 → 356' 의 기준을 현재 main 기준 195 → 356 으로 바로잡았다. M038 은 운영자가 병합 부탁을 보내기 전에 열려 있던 초록 PR 로 11-10 11:24 에 직접 병합했고(독립 검증은 같은 날 통과), 그 PR 에는 이 문서 보정이 들어 있지 않아 이 묶음에서 한다.
- 확인 요청 009(방향 검토 8항목)는 질문이며 승인이 아니다. 이 문서에 적힌 어떤 '승인·결정' 문구도 운영자가 채팅·확인 요청 답으로 직접 쓰기 전에는 승인이 아니다.

### 검증 증거
- 표 1 의 27줄 판정·근거 수준·번호를 조사 원본과 기계 대조: 불일치 0.
- 병합 표의 번호·저장소·PR·병합 시각을 세 저장소의 git 기록과 기계 대조: 블로그 14건·데스크톱 21건·루트 1건 일치(M001 은 가지 이름에 번호가 붙기 전의 옛 행이라 기계 대조에서 빠짐).
- 새로 쓴 줄 236개에서 시크릿 모양·광고 계정 번호·수익·방문 수치·물결표 0건, 웹 주소는 영상 링크 1개뿐.
- M038 문서 보정: 문서를 읽는 시험 `test_publish_paths` 78·`test_publish_lock_weekly` 118·`test_publish_lock` 151·`test_glossary_docs` 10·`test_agent_docs` 33·`test_notice_requests` 56 통과.
- 시험이 못박은 낱말(`Unsplash 사진 출처·ixid(U3`·`수정분 재검증`·`알림 번호(TG-STD`·`텔레그램 수신 '예약 읽기'` 등)를 지키는 시험 7개 모듈 280개와 `test_validate_repo`·`test_site_cleanup`·`test_operator_loop_docs` 254개 통과, `scripts/validate_repo.py` 오류 0.

### 남은 이슈 / 다음 AI 주의
- **병합 가지 규칙(새로 안 것)**: 열려 있는 초록 `[M###]` PR 은 병합 부탁 전에도 운영자가 바로 병합할 수 있다(M038 이 그랬다). 병합 가지는 독립 검증이 끝난 뒤에만 `ai/claude/M###-…` 이름으로 올리고, 미리 검사만 돌릴 때는 이름에 `NO-MERGE` 를 붙인다.
- 이 문서는 11-10 스냅샷이다. 병합이 하나 끝날 때마다 §0-3·§2 의 해당 줄만 고친다(전체를 다시 쓰지 않는다).
- 확인 요청 009 가 나가고 답이 오면 §3 37번과 §5 의 표 3 줄에 결과를 적는다. 답이 없으면 8개 모두 A(채택하지 않음)다.
- 시험이 못박은 낱말을 지우지 않도록 이 문서를 고치기 전에 `grep -rn 작업내용 tests` 로 확인한다.

---

## [2026-11-10] Claude – LOCK 후속 3(lock 4): 제한 재개 잠금에 주간 상한 — 굴러가는 7일에 최대 2편(규칙 L8, 운영자 조건 '재개 시 주 1–2편') (T2 — 병합 전·독립 검증 전, 켜는 변경은 따로)

**작업자**: Claude (LOCK 구현자). 총괄 지시서 `audit6/LOCKFIX3_BRIEF.md` 를 그대로 따랐다 — 운영자가 확인 요청 007 에 답한(2026-11-09 20:33) 조건 '재개 시 편수 제한(주 1–2편)과 사람 승인 필수'를 코드로 못박는 묶음이다. lock 3 머리(`1bcbeda`) 위에 새 작업 폴더 `wt_lockfix3`(가지 `ai/claude/NO-MERGE-lockfix3-wip`)에서만 일했고 로컬 커밋까지만 만들었다(push·병합 가지·PR 은 만들지 않았다 — 최종 병합 가지는 총괄이 한 커밋으로 만든다).
**대상**: `pipeline/publish_lock.py`·`pipeline/registry.py`·`tests/lock_helpers.py`·`tests/test_publish_lock_weekly.py`(새)·`tests/test_publish_lock.py`·`tests/test_publish_lock_git.py`·`tests/test_publish_paths.py`·문서(`docs/PUBLISH_PATHS.md`·`ARCHITECTURE.md`·`SECURITY_GUARDRAILS.md`·`ACTIONS_GUIDE.md`·`DEFECT_REGISTER.md` 의 D-166–D-169).
**등급**: T2 — 코드·시험·문서. **켜는 변경은 하지 않았다** — `pipeline/blogs.json` 값·`.github/`·광고 표면·정지 변수·Blogger 코드·글 파일은 그대로다. 규칙 L0–L7·K1·K2 의 내용을 약하게 한 것은 없다.

### 변경 사항

- **규칙 L8**(`publish_lock.RULES`): `chance.limits.max_posts_per_week` 가 **있어야** 하고(잠금이 켜져 있는데 없으면 오류 — fail closed) 1 이상 2 이하 정수(`MAX_POSTS_PER_WEEK` = 2, 불리언 아님). `defaults.limits` 에서 물려받은 값도 같다. 잠금이 꺼져 있으면 값이 적혀 있을 때만 모양(1 이상 정수)을 본다(L5 `max_open_drafts` 와 같은 방식). **Chance 밖의 블로그에는 주간 상한을 강제하지 않는다**(운영자가 직접 게시하는 초안 흐름이고 하루 1편 상한 L7 이 그대로 있다 — 근거를 문서에 적었다).
- **가드의 주간 상한**(`guard_start` → `_check_weekly_cap`): 잠금이 켜져 있으면 굴러가는 7일(오늘 포함, 한국 날짜 — 오늘과 그 6일 전까지)에 Chance 가 만든 글이 레지스트리 값에 닿으면 정기·수동 모두 정상 건너뜀한다(코드 `LOCK_WEEKLY_CAP`, 종료 0, 로그 줄 `since=·until=·week=·cap=`, 쉬운 한국어 요약 한 줄, 수동이면 `::notice::`). 상한을 보는 순서는 **하루 → (원격 목록을 못 읽으면 멈춤) → 열린 초안 → 주간**이라 이미 있던 결과는 바뀌지 않고 새 코드는 예전에 통과하던 경우에만 나온다. 연습·그림자·이미지 교체 연습은 세지 않는다.
- **세는 방법**(`weekly_posts`): 창 안의 **이력 항목 + 이력에 아직 없는 원격 초안 브랜치**를 **초안 브랜치 이름**(`ai/draft/YYYY-MM-DD-sN`·`-mHHMMSS`)으로 중복 없이 센다 — 이력은 공개·승인 대기·닫은 초안·병합된 글을 모두 담는다(`draft_flow.deliver` 가 생성 때 이력 항목을 main 에 따로 올린다). **날짜를 믿을 수 없는 항목(사전 항목의 날짜 없음·`YYYY-MM-DD` 가 아님·시각대 표기·오늘보다 뒤)이나 이력에 없는 미래 날짜 브랜치가 있으면 읽을 수 있는 것만 세고 지나가지 않고 멈춘다**(종료 1, `reason=HISTORY_DATE_UNREADABLE|HISTORY_DATE_FUTURE|DRAFT_BRANCH_DATE_FUTURE`). 초안 목록을 모르면 `OPEN_DRAFTS_UNKNOWN` 으로 멈춘다. 사전이 아닌 항목(실제 `history.json` 맨 앞의 옛 형식 제목 문자열 5개)은 세지도 멈추지도 않는다 — 멈추면 켜는 순간 영영 못 돈다. 설계 선택 표는 `PUBLISH_PATHS.md` §4-4.
- **레지스트리 검증기**(`registry.py`): `limits.max_posts_per_week` 를 모든 블로그 항목과 `defaults.limits` 에서 1–14 정수(불리언 거절)로 받는다. `defaults` 는 따로 한 번 본다(블로그마다 되풀이하지 않고, 블로그 목록이 잘못돼도 걸린다). 값이 없으면 이전과 같다.
- **문서**: `PUBLISH_PATHS.md`(쉬운 설명·L8 행·§4-4 세는 방법 표와 예·§6 켜는 값 다섯·§7 한계 17–22·§8 L-19·§9), `ARCHITECTURE.md`(limits 표·§4-9 규칙 범위·주간 상한 문단·코드 표), `SECURITY_GUARDRAILS.md`(T3 목록에 주간 상한을 늘리거나 켜는 값 다섯을 바꾸는 것·G-C14·REG-1 행), `ACTIONS_GUIDE.md` 3-22(켜는 값 다섯·`LOCK_WEEKLY_CAP`·한계), `DEFECT_REGISTER.md` D-166(주간 상한 없음, 해결)·D-167(기존 시험 다섯 곳의 입력 조정)·D-168(한계)·D-169(워치독이 주 1–2편을 모름 — 열림, 켜기 전 결정).

### 기존 시험을 바꾼 곳(전수 — 지우거나 느슨하게 한 단언은 없다)

1. `tests/lock_helpers.py` `lock_ready()`: 켠 값 목록에 `max_posts_per_week: 2`(다섯째 값) — L8 이 켠 레지스트리에 값을 요구하므로. `VIOLATIONS` 에 L8 추가(값 없음·3·14 — 잠금이 켜졌을 때만 위반인 모양).
2. `test_publish_lock.py` `test_the_lock_ready_registry_only_differs_in_the_values_the_t3_change_would_set`: 기대하는 limits 사전에 같은 값 하나.
3. `test_publish_lock.py` `test_yesterdays_and_foreign_entries_do_not_count`: 입력에서 날짜 없는 사전 항목·미래 날짜 사전 항목을 뺐다(기대 `(None, [])` 는 그대로). 주간 상한이 켜진 뒤로 그런 항목은 '조용히 무시'가 아니라 멈춤이라서 `WeeklyOddDateTest` 가 그 멈춤을 확인한다.
4. `test_publish_lock.py` `test_two_leave_room_for_one_more`·`test_merged_branches_do_not_count_even_before_the_branch_is_cleaned_up`: 가드를 부를 때 지금을 11일 뒤로 잡았다(`now=NOW + 11일`) — 두 시험은 열린 초안 상한만 보는 것이라 일주일 안의 초안 둘·병합된 글 셋이 주간 상한에 걸리지 않게. 같은 입력이 일주일 안이면 막히는 것은 `WeeklyOpenDraftsTest` 가 확인한다.
5. `test_publish_lock_git.py` 실제 git 이야기: 오래된 브랜치(10 월 20 일)·11-04 틱을 쓰도록 날짜를 옮기고 '병합 뒤 10-30 틱은 주간 상한으로 건너뜀'(실제 `git ls-remote`) 한 단계를 더했다. 병합된 초안은 열린 것으로 세지 않는다는 단언은 11-04 틱으로 그대로 있다.
6. `test_publish_paths.py` `test_the_decision_rows_for_the_deep_scan…`: 결정 행 번호 시험 `1–18` 고정 → '1부터 이어지고 19개 이상'(L-19 까지 — 뒤에 다른 결정이 더해져도 깨지지 않게 일반화). §9 의 SRC 칸 표 줄(클래스별 개수)을 고친 것에 맞춰 그 줄을 못박은 시험의 문장도 맞췄다.
7. 새 시험의 못박음 일반화(코디네이터 요청 — 최신 main 에 Gate 의 D-185 가 들어와 D-번호 최댓값 시험이 깨졌다): 문서 시험의 `D-169` 최댓값 단언을 `D-170` 이상 행에 이 묶음의 낱말이 없음을 보는 것으로, 한계 항목 번호(1–22 고정)·켠 레지스트리 한도 목록·규칙 목록·최상위 키 허용 목록·키 규칙 목록의 전체 일치를 앞부분·부분 집합 일치로 바꿨고, 실제 `history.json` 에 옛 형식 문자열 항목이 남아 있어야 한다고 요구하던 두 줄을 지웠다(이력은 마지막 200개만 남아 언젠가 저절로 깨질 시험).

### 검증 증거

- **새 시험 132개**: `test_publish_lock_weekly`(새 모듈) 118개 — 규칙 L8·읽기·레지스트리 검증·세기(창 경계·이상한 날짜·중복 제거)·가드·열린 초안과의 관계·이상한 날짜 멈춤·생성기 main 의 하루하루·두 달 치 흉내·명령줄과 워크플로 입구·Blogger 러너·K1·K2 불변, `test_publish_paths` 65 → 78(문서 시험 13), `test_publish_lock_git` 8 → 9(실제 git 이야기 한 단계), `test_publish_lock` 151 그대로(기존 시험 네 곳은 입력·기대값만 조정). 잠금 관련 시험 합계는 현재 main(ed3fea1) 기준 195개 → 356개(+161: 새 모듈 118·`test_publish_lock` 132 → 151·`test_publish_paths` 55 → 78·`test_publish_lock_git` 8 → 9 — 처음 적었던 '224'는 아직 병합 전이던 잠금 후속 머리가 기준이었다).
- **전체 시험** 3.12: 109개 모듈 6,558개 모두 `OK`(작업 폴더 체크포인트 3 머리 `35d545f`, 모듈을 한 번에 하나씩 — 이 PC 메모리가 빠듯하다. 건너뜀 2 는 기존의 조건부 건너뜀). 그 뒤 더한 시험 8개와 띄어쓰기 한 곳은 해당 모듈을 다시 돌려 통과(weekly 118·paths 78·lock 151) → 합계 6,566. 진짜 3.10.11: 시험 모듈 56개 3,404개 모두 `OK`(이전 55개 3,272개 — 늘어난 132개가 위 새 시험과 같다. 건너뜀 3 은 기존 조건부). 켠 사본(이 머리 + `flip.patch`) 3.12 전체: 109개 모듈 6,566개 모두 `OK`(내보낸 사본이 git 저장소가 아니라 `git ls-files` 를 쓰는 두 모듈은 사본에 `git init` 뒤 통과).
- **변이 점검**(내보낸 사본에서만, 원복 뒤 sha256 비교): 구현자 변이 **55개**(상수 2→3·2→1, 창 7→8·7→6·시작을 6일 전에서 7일 전·5일 전으로, 경계 `>=` 를 `>`(이력·브랜치·상한 비교), 이력 합산·이력에 없는 브랜치 합산·중복 제거 뺌, 이어주기에서 flow 무시, 날짜 문제를 멈추지 않음·미래 날짜를 창 안으로 셈·읽을 수 없는 날짜를 조용히 건너뜀·비사전 항목을 읽을 수 없음으로 셈·날짜 모양 느슨(`match`)·유니코드 숫자 허용·초안 목록을 모르면 빈 목록으로, 우선순위 뒤집기(주간이 하루·열린 초안보다 먼저)·수동 안내 뺌·건너뜀 코드·종료 코드·로그 줄 날짜 오기·꺼져도 센다·레지스트리 값 대신 상수, L8 천장 없앰·값 없음 허용·꺼짐의 모양 검사 뺌·켜짐의 검사 뺌·불리언 허용(규칙·읽기)·defaults 무시, 레지스트리 상한 14→15·14→13·불리언·0 허용·defaults 검사 뺌·항목 검사 뺌·합친 값을 블로그마다 검사, 문서 12줄) **모두 잡힘·살아남음 0**·원복 뒤 기준 통과·sha256 불일치 0 — 코드 변이 43개는 새 시험 모듈이, 문서 변이 12개는 문서 시험이 먼저 잡았다(체크포인트 2 머리 `d289be4` 에서 한 번, 체크포인트 5 머리 `e782ec1` 에서 한 번 돌렸고 둘 다 같은 결과).
- **꺼진 상태는 이전과 바이트까지 같다**: 검증자의 56시나리오(생성기 32·Blogger 러너 13·명령줄 11)를 별도 프로세스로 돌려 반환값·출력·요약·모델에 보낸 글·이력·만든 파일을 견줬다 — 기준 `0f8b0db`(잠금 병합 직전 main) 대비 49 같음·7 다름(C11·G30–G35 — lock 3 와 같은 일곱, 의도된 변화), 그 밖에 달라진 것 0. lock 3 머리 `1bcbeda` 대비 52 같음·4 다름: G30–G33(모르는 `resume_lock` 값이 켜진 것으로 읽혀 `rules=…,L8` 과 L8 오류 한 줄만 더해진다 — 의도). 켜짐 단언 49개(켠 사본): 통과 39·실패 10 — 옛 4(LG19–LG22)는 그대로이고 새 6 은 모두 설명된다: LG01·LG04·LG11 은 실제 이력의 최근 7일 글(11-03–11-08 의 7건, 시나리오의 지금이 11-09)이 주간 상한 창에 들어서이고(이력을 30일 당겨 다시 돌리면 통과), LG06 은 일주일 안의 원격 초안 둘이 주간 상한 2 에 닿아서(의도), LG12·LG13 은 미래·시각 포함 날짜의 이력 항목이 이제 멈춤(종료 1)이라서(의도 — 지시서의 '알 수 없으면 멈춤').
- **다른 가지의 켠 합성 시험 12개**: 이 머리 + GATE(`2aa8486`) + SRC(`04bddce`) 합성에 `flip.patch` 를 적용하면 SRC `test_generator_source_policy` 11개(AllowlistNoCallTest 6·AllowlistFetchTest 1·LegacyByteTest 하위 시험 4)·GATE `test_shadow_run` 1개가 깨지고 두 모듈에 모듈 수준 `guard_off()` 를 달면 36개·82개가 모두 통과한다 — 주간 상한 때문에 개수·목록이 늘거나 바뀌지 않았다(문서의 SRC 칸 클래스 이름만 바로잡았다).
- **병합 충돌**(`git merge-tree`): origin/main 0 · GATE 2(`generator.py` 한 곳은 lock 3 때부터, `DEFECT_REGISTER.md` 표 끝 인접 추가) · SRC 1·Fact 후속 1(`DEFECT_REGISTER.md` 표 끝) — lock 3 머리와 같다(이 일이 더한 충돌 없음: `registry.py` 상수를 GATE 가 손대는 묶음에서 떨어뜨렸다). D-번호 겹침 없음(D-166–D-169).
- `flip.patch`: 4개 파일·77줄(켜는 값 다섯), `git apply --check` 통과(main `1fb895f`·lock 3 머리 `1bcbeda`·새 머리 트리에 엄격하게, 작업 폴더에는 줄 끝을 무시하고) — 적용은 하지 않았다.
- pyflakes 새 경고 0(기존 경고는 그대로)·vermin 최소 3.7·3.12 전용 f-string 0·`validate_repo` 오류 0·경고 2(기존 LIQUID-1).

### 남은 이슈 / 다음 AI 주의

- **켜는 것은 아직 안 했다**: 켜는 변경(T3)은 **GATE 병합 뒤에만** 한다. 켜는 값은 **다섯**이다(`resume_lock`·`chance.publish_flow`·`max_posts_per_day`·`max_open_drafts`·`max_posts_per_week`) — `flip.patch`(audit6/lockfix3) 를 쓰되 GATE·SRC 가 든 합성에서 전체 시험을 먼저 돌리고, SRC `test_generator_source_policy` 11개·GATE `test_shadow_run` 1개에 모듈 수준 `setUpModule()` 로 `guard_off()` 를 같이 단다(§9 목록은 주간 상한 때문에 늘거나 바뀌지 않았다).
- **켜기 전에 정할 것 — 워치독(D-169)**: 주 1–2편이라 며칠 글이 없는 것이 정상인데 워치독의 `STALE`(Chance `max_gap_hours` 36)·`NO_POSTS_DAY` 는 그것을 모른다. 열린 초안 PR 이 없으면 알림이 울린다. 이 일은 워치독을 바꾸지 않았다.
- **켠 직후 일주일**: 켜기 전에 직접 게시한 최근 7일 글도 건수에 든다(켜기 전 마지막 글로부터 7일이 지나기 전에 켜면 그만큼 늦게 나온다).
- **한계**(`PUBLISH_PATHS.md` §7-17–22): 굴러가는 7일은 달력 주와 다르다(토·일에 두 편이면 다음 토요일까지 쉼)·창 안에서 닫은 초안도 센다(GitHub API 가 필요한 닫힘/대기 구분을 하지 않는다)·이력 날짜를 손으로 잘못 고치면 가드가 멈춘다(빨강)·Chance 밖에는 강제하지 않는다·꺼진 잠금에서는 세지 않는다.
- 실제 GitHub·실제 리눅스 CI 에서는 이번에도 돌려 보지 못했다(윈도우의 3.12·3.10 에서만 — 시험에 윈도우 전용 가정은 넣지 않았다).

---

## [2026-11-09] Claude – LOCK 후속 2(lock 3): 켜기 전 조건 — 잠금 키 검사의 깊이·오타 판정·출력 상한, 시험 틈 셋, 문서, 새 flip.patch (T2 — 병합 전·독립 검증 전, 켜는 변경은 따로)

**작업자**: Claude (LOCK 구현자). 총괄 지시서 `audit6/LOCKFIX2_BRIEF.md` 를 그대로 따랐다 — 독립 재검증(`audit6/lockv2/verification.md`, 조건부 통과)이 **켜기 전에 고치라고 한 낮은 지적 D1–D8** 을 병합된 main(`1fb895f`, M034) 위에서 고치는 작은 묶음이다. 새 작업 폴더 `wt_lockfix2`(가지 `ai/claude/NO-MERGE-lockfix2-wip`, 기준 origin/main)에서만 일했고 로컬 커밋 하나까지만 만들었다(push·병합 가지·PR 은 총괄이 한다). **켜는 변경은 하지 않았다** — 레지스트리 값·정지 변수·광고 표면·워크플로·Blogger 코드·글 파일은 그대로다.
**대상**: `pipeline/publish_lock.py`(K1·K2 부분만)·`tests/lock_helpers.py`·`tests/test_publish_lock.py`·`tests/test_publish_paths.py`·문서(`docs/PUBLISH_PATHS.md`·`ACTIONS_GUIDE.md`·`ARCHITECTURE.md`·`SECURITY_GUARDRAILS.md`·`DEFECT_REGISTER.md` 의 D-160–D-165).
**등급**: T2 — 코드·시험·문서. 규칙 L0–L7·K1·K2 의 내용을 약하게 한 것은 없다(K2 는 넓어졌고, K1 의 '오타로 보임' 안내와 실행 시 멈춤만 좁혔다 — D2).

### 변경 사항
- **D1(켜기 전 조건, 낮음) K2 가 한 단계 깊이만 봤다** → 레지스트리 전체를 큐 반복문으로 사전·목록마다 한 번씩 훑어 `resume_lock`(과 오타 모양)이 최상위 밖 **어디에 있든** 오류다(`MAX_KEY_SCAN_DEPTH` 16 — 정상 레지스트리는 4, 넘으면 '구조가 너무 깊다' 오류로 멈춤, 순환·같은 하위 구조도 한 번씩만 봐서 입력 크기에 비례). 검증자 재현(켠 사본에서 `resume_lock` 을 최상위에서 빼 `chance.limits`·`defaults.limits` 안에 두면 생성기가 하루 상한 없이 둘째 글을 만듦 — 종료 0·글 파일 2)이 이제 종료 1·글 0 으로 막힌다(검증자 도구 `equiv_deep.py` 로 전후 확인). 검증자의 233변형 행렬에서 조용히 통과하던 56개가 0개가 됐다.
- **D2(낮음) K1 '오타로 보임' 판정이 넓었다** → 줄인 이름(전각·호환 글자를 풀고 소문자로 바꾼 뒤 `_`·`-`·공백 제거)이 `resumelock` 을 품거나 편집 거리 2 이내일 때만 오타로 안내하고 실행도 멈춘다. `block`·`clock`·`unlock`·`resume_after` 같은 평범한 모르는 키는 검증기가 '알 수 없는 최상위 키' 로 거절하되(알려진 키만 허용하는 K1 은 그대로) 실행은 멈추지 않는다. 반대로 `resumlok`·`rsumelck` 처럼 두 낱말이 망가진 오타(예전엔 병합 전 검사만 잡음)는 이제 실행 시에도 잡는다. 좁히면서 전각 이름이 빠지지 않게 NFKC 풀기를 더했다.
- **D4(정보) 출력 상한** → K1·K2 오류 문장은 앞 20개와 '… 외 N개' 한 줄이다(키 2만 개: 4,128,890자 → 4,164자).
- **D5(낮음) 시험 틈** → 변이 W05(잠금 꺼짐+모르는 `SHADOW_RUN` 값+열린 초안 상한 값+pr 흐름에서 열린 초안을 센다)·W08·W09(K2 가 오타·대소문자·하이픈 이름까지 본다)를 잡는 시험을 더했고, 같은 변이를 다시 만들어 모두 잡힘을 확인했다.
- **D3·D8(문서)** → `SECURITY_GUARDRAILS.md` T3 목록에 K1·K2(`KEY_RULES`)·`KNOWN_TOP_LEVEL_KEYS`·`SHADOW_ON_VALUES`·`SHADOW_OFF_VALUES`·키 검사 범위 상수의 변경을 적었다. PUBLISH_PATHS·ACTIONS_GUIDE·ARCHITECTURE 의 '병합 순서 GATE → LOCK → SHADOW → R2 → SRC → FACT' 문장은 실제 순서(잠금이 GATE 보다 먼저 병합됨 → 켜는 것은 GATE 병합 뒤에만)로 고쳤고 그 문장을 못박았던 시험도 같이 고쳤다(옛 문장이 되살아나면 빨강). 잠금 키 검사가 잡는 범위의 단서(이름이 전혀 다른 모르는 키는 병합 전 검사만)를 쉬운 설명·§1·§7-16 에 적었다. 옛 WORKLOG 항목의 계획 순서 문장에는 '그때의 계획' 표시만 덧붙였다(기록은 지우지 않음).
- **D6(정보)** → `PUBLISH_PATHS.md` §6 에 '켜기 전 조건: Gate 병합 뒤에만 켠다' 한 줄과 ACTIONS_GUIDE 3-22 에 같은 뜻의 쉬운 문장.
- **D7(켜는 변경 때 처리)** → `PUBLISH_PATHS.md` §9 에 다른 가지의 새 시험 12개(SRC `test_generator_source_policy` 11·GATE `test_shadow_run` 1)와 고치는 법(모듈 수준 `setUpModule()` 로 `guard_off()`)을 적었다. `flip.patch`(4파일 — 레지스트리 값 4개와 표지판 시험 셋)는 현재 main 기준으로 다시 만들어 `git apply --check` 통과를 확인했다(적용하지 않음). `DEFECT_REGISTER.md` 에 D-160–D-165.

### 검증 증거
- **새 시험 29개**: `test_publish_lock` 132 → 151(`DeepKeyTest`·`KeyOutputCapTest`·D2·D5 시험), `test_publish_paths` 55 → 65(문서 시험 10), `test_publish_lock_git` 8 그대로 — 모두 3.12 와 진짜 3.10.11 에서 `OK`(앞 둘에 각각 1개는 기존의 조건부 건너뜀).
- **전체 시험** 3.12: 108개 모듈 6,434개 모두 `OK`(모듈을 한 번에 하나씩 돌렸다 — 이 PC 메모리가 빠듯하다. 건너뜀 2 는 앞의 두 모듈의 기존 조건부 건너뜀). 진짜 3.10.11: 손댄·문서를 읽는 55개 모듈 3,272개 모두 `OK`(손댄 모듈과 문서·잠금 코드를 읽는 모듈 전부).
- **변이 점검**(내보낸 사본에서만, 원복 뒤 sha256 비교): 134개(이전 45 + 수정 1 의 키 규칙·상태 줄·그림자 계열 27 + 이번 D1 13·D2 14·D4 8·W05/W08/W09 3·새 문서 문장 23 + 새 워크플로 1)를 하나씩 망가뜨려 보니 134개를 모두 시험이 잡았다(살아남음 0, 원복 뒤 기준 시험 통과, sha256 불일치 0).
- **꺼진 상태는 이전과 바이트까지 같다**: 기준 `0f8b0db`(잠금 병합 직전 main)와 이 머리를 검증자의 56시나리오(생성기 32·Blogger 러너 13·명령줄 11)로 돌려 반환값·출력·요약·모델에 보낸 글·이력·만든 파일을 비교 — 49 같음, 7 다름은 모두 의도된 변화(G30–G33 `resume_lock` 의 모르는 값을 켜진 것으로 읽음·G34 키 오타·G35 `defaults` 안의 위치·C11 꺼짐에서 잘못된 `max_open_drafts` 값), 그 밖에 달라진 것 0.
- **켠 상태**: 켠 사본(이 머리 + 새 flip.patch)의 시나리오 49개: 45 통과·4 실패 — 검증자가 본 4개와 같다(LG19·LG20 그림자 값에 오늘 이미 1건: GATE 없는 main 에서 글 둘 = D6 의 조건, LG21 chance.mode draft: 기존 DraftFlowError 로 끝남, LG22 키 오타: 종료 1·글 0 으로 닫혀 옛 단언만 낡음). 켠 사본에서 `chance.limits`·`defaults.limits` 안의 `resume_lock` 은 이제 종료 1·글 0 이다.
- 검증자 재현·행렬·출력 크기: D1 재현 전 종료 0·글 2 → 후 종료 1·글 0, 233변형 중 조용히 통과 56 → 0, 모르는 키 2만 개의 출력 4,128,890자 → 4,164자. 무작위 점검 3000회(순환·전각·짝 없는 서로게이트 키 포함, 3.12·3.10): 예외 0·최대 0.09초. `scripts/validate_repo.py --root .` 오류 0·경고 2(기존 LIQUID-1 둘). 새 코드·시험·문서에 물결표·웹 주소 링크 없음.
- `flip.patch`: 4개 파일·77줄, `git apply --check` 통과(main `1fb895f` 트리에 엄격하게, 작업 폴더에는 줄 끝을 무시하고) — 적용은 하지 않았다. 켠 사본(이 머리 + flip.patch)에 전체 3.12 시험을 돌린 결과: 108개 모듈 6,434개 모두 `OK` — 켜는 값(레지스트리 넷)과 표지판 시험 셋만으로 지금 main 상태의 모든 시험이 통과한다(이 가지에는 SRC·GATE 가 없어 D7 의 12개는 해당 없음, 그것들은 켜는 변경이 합쳐질 때 고친다).

### 남은 이슈 / 다음 AI 주의
- **켜는 것은 아직 안 했다**: 켜는 변경(T3)은 **GATE 병합 뒤에만** 한다. 그 변경은 `flip.patch`(audit6/lockfix2) 를 쓰되 GATE·SRC 가 든 합성에서 전체 시험을 먼저 돌리고, 그때 SRC `test_generator_source_policy` 11개·GATE `test_shadow_run` 1개에 모듈 수준 `setUpModule()` 로 `guard_off()` 를 단다(`PUBLISH_PATHS.md` §9).
- 이름이 `resumelock` 과 편집 거리 2 를 넘게 다른 오타(두 낱말이 모두 망가진 것)는 병합 전 검사(검증기 REG-1)만 잡고 실행 시에는 막지 않는다(§7-16). JSON 에서 같은 키가 두 번 나오면 마지막 값이 이기는 것도 같은 부류이고 표지판 시험(켠 뒤)만 막는다.
- 선택 개선(하지 않음): 가드의 그림자 값 예외를 `pipeline/shadow_run.py` 가 있을 때만으로 좁히기(D6).
- 실제 GitHub 에서는 이번에도 아무것도 돌려 보지 않았다(워크플로는 건드리지 않았다).

---

## [2026-11-09] Claude – LOCK: 사람 승인 없는 공개 경로 0개 보장(제한 재개 잠금 `resume_lock`)·공개 경로 전수조사·그림자 실행 워크플로·하루 상한 (T2 코드 + T3 성격 워크플로 둘 — 켜는 변경은 따로, 병합 전·독립 검증 전)

**작업자**: Claude (LOCK 구현자). 독립 검증은 다른 에이전트가 따로 한다. 로컬 커밋 하나까지만 만들었고 push·병합 가지·PR 은 만들지 않았다(총괄이 한다). 새 작업 폴더 `wt_lock`(가지 `ai/claude/NO-MERGE-lock-wip`, 기준 origin/main)에서만 일했다.
**대상**: Chance_Blog — `pipeline/publish_lock.py`(새)·`pipeline/registry.py`·`pipeline/drafts.py`·`pipeline/run.py`·`pipeline/__init__.py`·`generator.py`(main() 앞 두 줄)·`.github/workflows/chance-fix-images.yml`(첫 단계 하나)·`.github/workflows/chance-shadow.yml`(새)·`tests/test_publish_lock.py`·`tests/test_publish_lock_git.py`·`tests/test_publish_paths.py`·`tests/lock_helpers.py`(모두 새)·기존 시험 몇 곳의 작은 보강·문서(`docs/PUBLISH_PATHS.md` 새 + ARCHITECTURE·ACTIONS_GUIDE·SECURITY_GUARDRAILS·AGENT_RUNBOOK·REQUEST_BRIEFING·GLOSSARY·DEFECT_REGISTER)·이 항목. **`pipeline/blogs.json`(레지스트리 값)·정지 변수 `PIPELINE_PAUSE`·광고 표면·시크릿·`_config.yml`·글·`chanceblog.yml` 은 그대로다.**
**등급**: T2 — `pipeline/`·`generator.py` 로직. 워크플로 둘(`chance-fix-images.yml` 한 단계 추가, `chance-shadow.yml` 신설)은 T3 성격이라 이유를 파일마다 주석으로 적었다. 잠금을 **켜는 것**(레지스트리 값 넷)은 별도 T3 병합이다.
**목적**: 운영자 결정(2026-11-09) — 발행 정지를 풀기 전에 Chance 는 승인 흐름(`publish_flow: pr`), Blogger 는 초안 전용, 자동·직접 게시는 꺼짐, 하루 최대 1편, 사람 승인 없는 공개 경로 0개가 성립해야 하고, 코드와 시험으로 보장하지 못하면 정지를 유지한다. 그 보장을 레지스트리 스위치 하나(기본 꺼짐)로 만든다.

### 변경 사항
- **전수조사**(`docs/PUBLISH_PATHS.md`): 워크플로 20개를 쓰기 신호(권한·`git push`·`gh`·파이썬 진입점·외부 액션)로 읽어 공개 경로를 P1(Chance 직접 게시)·P2(기존 글 이미지 교체)·P3(Blogger 자동)·P4(Blogger 수동 즉시 게시)·P5(워크플로 밖 직접 push)·P6(Pages 배포는 수단)로 정리했다. 지금 열려 있는 것은 P1·P2·P4(P3 은 두 블로그가 `draft` 라 닫힘)이고 모두 `PIPELINE_PAUSE` 로만 멈춰 있다. P5 는 막지 못한다(남은 위험).
- **잠금 규칙과 가드**(`pipeline/publish_lock.py`): 레지스트리 최상위 `resume_lock`(없거나 false 면 아무것도 안 함, 모르는 값은 켜진 것으로 읽음). 켜면 규칙 L0–L7(값은 true·false 만 / chance 는 `pr` / Chance 밖 mode 는 off·draft·package / auto 는 pr 와 함께 / chance 하루 1편 / 열린 초안 상한 1–3 / languages / 다른 블로그 하루 1편)을 검증기(`pipeline.registry`)·`drafts.chance_flow()`(워크플로의 '발행 흐름 확인'·`draft_flow deliver`·생성기)·Blogger 러너(`pipeline/run.py`, 수동 `publish` 즉시 게시도 거절)가 같은 함수로 읽는다. 생성기는 `main()` 정지 검사 직후 `publish_lock.guard_start(...)` 한 줄만 부른다(규칙 위반 → `::error::`+종료 1, 하루 상한(정기·수동 모두) → 정상 건너뜀, 열린 초안 상한 → 건너뜀, 이력이 깨져 세지 못하면 멈춤, 기존 글 이미지 교체는 거절). 연습 실행·그림자 실행(`SHADOW_RUN`)은 상한을 세지 않는다. 결함 D-54(수동 실행이 하루 상한을 따지지 않음)를 잠금 아래에서 코드로 닫는다.
- **워크플로**: `chance-fix-images.yml` 첫 단계 `python -m pipeline.publish_lock check-direct`(잠금이 켜져 있거나 레지스트리를 못 읽으면 종료 1 — 직접 커밋 길). `chance-shadow.yml` 신설: 수동 전용·`contents: read` 만·`persist-credentials: false`·`GITHUB_TOKEN` 을 어느 단계에도 안 넘김·정지 변수는 값만 넘김·측정 도구가 있을 때만 별도 프로세스로 측정·실행 요약은 숫자만·아티팩트 보관 14일(`SHADOW_RUN`·`SHADOW_OUT`·`SHADOW_COUNT` 인터페이스 — 생성기 쪽은 GATE 묶음이 구현). `chanceblog.yml` 은 단계 목록을 시험이 못박고 있어 손대지 않았다(발행 흐름 확인 단계가 `chance_flow()` 로 실패하면 뒤 단계가 돌지 않는다는 것을 시험이 단계 조건으로 계산해 보인다).
- **시험**: 새 시험 147개 — `tests/test_publish_lock.py` 103(규칙 행렬·가드·`main()`·Blogger 러너 감시자·워크플로 단계 시뮬레이션·명령줄·'가드를 거친 실행 = 건너뛴 실행'), `tests/test_publish_paths.py` 36(워크플로 20개 전체의 쓰기 신호 표와 문서 일치·새 쓰기 길이 생기면 빨강·그림자 읽기 전용·기록 파일이 Jekyll 공개 경로가 아님), `tests/test_publish_lock_git.py` 8(실제 git·임시 bare origin·실제 생성기로 하루하루 따라감). 기존 시험은 새 워크플로·단계 때문에 개수·이름 표만 고쳤고(`test_workflow_names`·`test_operator_loop_workflows`·`test_blogger_split`) 약하게 만든 것은 없다.
- **기존 시험의 켜는 변경 대비 보강**: `generator.main` 을 임시 폴더에서 돌리는 기존 시험(`test_generator_drafts` 의 `run_tick`·`test_generator_slots` `MainPolicyTest`·`test_manual_run_defaults` 둘·`test_gemini_call_log` 하나)은 잠금 가드를 `guard_off()`(tests/lock_helpers.py)로 건너뛰고 흐름만 본다 — `draft_flow_on` 을 시험 쪽에서 고정해 온 것과 같은 방식이다. `test_run.make_root` 는 실제 레지스트리를 복사한 임시 저장소에서 `resume_lock` 키를 뺀다. 내 시험은 '꺼짐' 기준으로 진짜 레지스트리 대신 `today_registry()` 를 쓰고, 진짜 값에 묶인 것은 `LockStateTest.test_the_real_registry_has_the_lock_off_today` 한 시험뿐이다. 켜는 변경이 깨뜨리는 나머지 기존 시험의 고정값은 `docs/PUBLISH_PATHS.md` §9 에 목록으로 있다.

### 검증 증거
- **새 시험 147개**: `tests/test_publish_lock.py` 103·`tests/test_publish_paths.py` 36·`tests/test_publish_lock_git.py` 8 — 파이썬 3.12 와 진짜 3.10.11 모두 `OK`(3.10 은 새 시험 셋과 손댄 기존 시험을 합친 15개 모듈 1,119개).
- **전체 시험(꺼짐 = 이 가지 그대로)** 3.12: 98개 모듈 5,675개 모두 `OK`(모듈을 한 번에 하나씩 돌렸다 — 이 PC 메모리가 빠듯하다). 그 뒤에 손댄 시험(`test_drafts`·`test_plan_and_watchdog`·`test_manual_run_defaults`)과 문서를 읽는 `test_publish_paths`·`test_publish_lock` 은 다시 돌려 `OK`. 이 항목을 더한 뒤 WORKLOG·문서·저장소 전체를 읽는 모듈(`test_main_image_run`·`test_notice_requests`·`test_operator_loop_docs`·`test_secret_invisible`·`test_guardrails`·`test_security_settings`·`test_site_cleanup`·`test_agent_docs`·`test_glossary_docs`·`test_request_number_notation`·`test_notice_numbers`·`test_publish_paths`·`test_validate_repo`)도 다시 돌려 `OK`.
- **꺼짐 = 이전과 같다**: ① 기준 브랜치(origin/main)와 이 브랜치를 같은 입력 시나리오 30개로 돌려 반환값·출력·요약·모델에 보낸 글·이력을 비교 — 30/30 같음(시험 도구가 넣는 지금 시각과 임시 폴더 이름만 가렸다. 프로그램 코드는 그 뒤 바뀌지 않았다) ② 가드를 건 채 기존 시험 모듈(워크플로·문서·레지스트리·생성기·초안)을 그대로 돌려 통과(시험 보강 전) ③ `GeneratorMainTest` 의 `…the_guard_changes_nothing…` 시험이 가드를 거친 실행과 건너뛴 실행을 6개 시나리오로 비교 ④ `git diff` 로 `pipeline/blogs.json`·`chanceblog.yml`·`_config.yml`·`index.html`·`_includes`·`_layouts`·글·이력 변경 0.
- **켜는 값 복사본 시험**(저장소 밖): 레지스트리 파일에 값 넷을 글자 그대로 넣은 복사본에 전체 시험을 돌렸더니 8개 모듈이 흔들렸다(`test_drafts`·`test_generator_drafts`·`test_manual_run_defaults`·`test_plan_and_watchdog`·`test_registry`·`test_ops_inbox_drafts`·`test_batch2_integration`·`test_publish_lock`) — 원인은 ① 켜는 변경이 일부러 깨뜨리는 표지판 시험 ② 레지스트리를 복사해 쓰는 임시 저장소·사본이 잠금 키를 물려받는 것과 가드가 임시 폴더에서 멈추는 것(이번에 시험 쪽만 보강). 보강한 뒤 표지판 3곳(`REAL_PUBLISH_FLOW` 한 줄·`test_registry` 한 줄·`test_publish_lock` 한 시험, 목록은 `docs/PUBLISH_PATHS.md` §9)만 고친 복사본은 전체 98개 모듈 5,675개 `OK`, `scripts/validate_repo.py --root .` 오류 0건, `python -m pipeline.publish_lock check` 켜짐·`pipeline.draft_flow flow` `pr`. 그 복사본과의 차이를 `git apply --ignore-whitespace` 로 적용하는 패치(77줄)로 남겨 총괄 보고서에 적었다.
- **변이 점검**(작업 폴더 사본에서만, 복원 뒤 원본과 sha256 비교): 규칙 L0–L7 각각·가드(하루 상한·열린 초안 상한·이미지 교체 거절·깨진 이력 멈춤·원격 못 읽음)·`chance_flow` 잠금 검사·검증기의 규칙 호출·Blogger 러너 두 곳·생성기의 가드 호출·워크플로 단계(`chance-fix-images.yml` 잠금 단계·`chanceblog.yml` 커밋 단계 조건)·그림자 워크플로의 읽기 전용 신호 다섯·다른 워크플로의 새 쓰기 길 셋·`_config.yml` 의 이력 제외 삭제·문서의 켜는 값 이름 삭제 등 46곳을 하나씩 망가뜨려 보니 46곳을 모두 시험이 잡았다(살아남은 것 0). 원복 뒤 기준 시험 통과·sha256 불일치 0. 시험을 보강하기 전과 마지막 시험 상태에서 두 번 돌렸고 결과가 같다.
- 워크플로: actionlint 1.7.12 + shellcheck 0.11.0 으로 바뀐 워크플로 둘 오류 0. 새 코드에 `msvcrt`·`ctypes`·역슬래시 경로·물결표 없음. `scripts/validate_repo.py --root .` 오류 0건(경고 2건은 기존 LIQUID-1 둘).

### 남은 이슈 / 다음 AI 주의
- **켜는 것은 아직 안 했다**: `pipeline/blogs.json` 에 `resume_lock: true`·`chance.publish_flow: "pr"`·`chance.limits.max_posts_per_day: 1`·`chance.limits.max_open_drafts: 3` 네 값을 함께 넣는 변경이 별도 T3 병합이다(하나라도 빠지면 검증이 빨강이라 병합 전에 걸린다). 같은 변경에서 `docs/PUBLISH_PATHS.md` §9 의 시험 고정값을 고친다. `PIPELINE_PAUSE` 해제는 그 뒤 운영자가 한다.
- **그림자 병합 지점 둘**: ① `generator.py` `main()` 정지 검사 근처를 GATE 묶음도 고친다 — 충돌하면 정지 검사 → (그림자 모드 분기) → 가드 호출 순서를 지킨다. ② SHADOW 묶음의 `NotConnectedTest` 는 워크플로가 `quality_shadow` 를 언급하면 실패하고, `chance-shadow.yml` 은 측정 도구가 있을 때만 그것을 부른다 — 병합 때 그 시험이 `chance-shadow.yml` 을 허용해야 한다. 생성기의 그림자 모드(정지 우회·쓰기 차단)는 GATE 쪽 코드가 맡는다.
- 새 시험에서 `generator.main` 을 돌리면 가드를 `guard_off()` 로 건너뛰고(`run_tick` 은 기본이 건너뜀), 잠금 자체를 보는 시험만 `guarded=True` 로 돌린다.
- 실제 GitHub 에서는 아무것도 돌려 보지 않았다(워크플로는 actionlint+shellcheck 와 단계 조건 시뮬레이션만). `actions/checkout@v6`·`actions/setup-python@v6` 는 이 저장소의 다른 워크플로와 같은 버전이고, `actions/upload-artifact@v6` 는 이 저장소에서 처음 쓰는 액션이라(GitHub 공식 액션, 버전 6 이 있다는 것은 공개 릴리스 목록으로 확인) 그림자 워크플로의 첫 실제 실행에서 확인한다. 닫은 초안은 브랜치가 정리되는 7일까지 열린 초안으로 센다(새 초안이 쉬는 쪽의 오차).

### 수정 1 (2026-11-09, 독립 검증 지적 1–8 반영 — 같은 가지 위의 새 WIP 커밋)

독립 검증 판정은 '조건부 통과'였다(꺼진 상태는 이전과 바이트까지 같고, 켜면 P1–P4 가 실제로 닫힌다 — 단 켜기 전에 문제 1 을 막고 병합 순서·합성 충돌을 정리해야 한다). 지시서 `audit6/LOCKFIX_BRIEF.md` 를 그대로 따랐다. 레지스트리 값·정지 변수·광고 표면·`chanceblog.yml`·`gates.py`·Blogger 코드는 바꾸지 않았다.
- **문제 1(키 오타·위치 오류가 잠금을 꺼진 채 통과시킴)**: 레지스트리 검증기가 **알려진 최상위 키만** 허용한다(K1 — `publish_lock.KNOWN_TOP_LEVEL_KEYS` 여섯 개, 현재 `blogs.json` 의 최상위 키를 세어 못박았고 시험이 그 목록을 못박는다). 모르는 키가 resume_lock 오타로 보이면(줄인 이름에 `resume`·`lock`) 'resume_lock 오타로 보입니다' 라고 알려 주고, `defaults`·블로그 항목 안의 `resume_lock` 은 오류다(K2). 오타로 보이는 키·잘못된 위치는 **실행 시에도** 가드·`chance_flow`·Blogger 러너·`check`·`check-direct` 가 멈춘다. 잠금 키가 없는 현재 레지스트리는 그대로 통과한다. 가드는 잠금이 켜져 있을 때만 로그에 `[잠금] 제한 재개 잠금: 켜짐` 한 줄을 남기고(꺼져 있으면 — 키가 없든 `false` 든 — 출력이 이전과 바이트까지 같아야 해서 남기지 않는다. '키가 있을 때만'(꺼짐 줄 포함)은 `false` 시나리오 둘이 달라져 이쪽을 골랐다), `check`·`check-direct` 는 늘 로그와(`GITHUB_STEP_SUMMARY` 가 있으면) 실행 요약에 남긴다. L0 은 값 오타만 막는다고 코드 주석·문서를 고쳤고 §9 에 표지판 시험은 고치되 지우지 않는다고 적었다.
- **문제 2(병합 순서·합성 충돌)**: 병합 순서 GATE → LOCK → SHADOW → R2 → SRC → FACT(그때의 계획이다 — 실제 순서는 달라졌다, 맨 위 lock 3 항목). `main()` 순서는 A(정지 검사 → 그림자 분기 → 잠금 가드)로 확정해 코드 주석과 문서(§4-2·§7)에 적었고 가드의 그림자 예외는 방어선으로 주석했다. GATE 의 `languages` 검증은 잠금과 무관하게 항상 켜져 있어 `RegistryRuleTest` 의 '모든 규칙을 깨는 레지스트리' 시험에서 languages 항목을 뺐다(이유 주석 — GATE 가 있든 없든 통과). `chance-shadow.yml` 은 체크아웃 바로 뒤 첫 단계가 `pipeline/shadow_run.py` 가 없으면 '이 저장소에는 그림자 실행 코드가 없어 중단합니다' 로 실패하고, 맨 위 주석·`PUBLISH_PATHS.md`·`ACTIONS_GUIDE.md` 가 병합 순서 의존을 적는다.
- **문제 3(`SHADOW_RUN=on` 판정 불일치)**: 켜짐 `1·true·yes·on·enabled`, 꺼짐 비움·`0·false·no·off·disabled`(대소문자·앞뒤 공백 무시)로 맞추고, 그 밖의 값은 **잠금이 켜져 있을 때** 가드가 거절한다(종료 2). 꺼져 있으면 가드가 값을 보지 않는다(출력이 이전과 같다). GATE 병합 뒤 생성기의 판정과 같은 집합인지 견주는 시험을 두었다(이 가지에서는 건너뜀).
- **문제 4(변이 생존 6개)**: ① 두 잠금 워크플로의 `run:` 본문에 이중 중괄호 식이 없음(입력은 env 로만) ② `chanceblog.yml` 발행 흐름 확인 단계의 `continue-on-error`·`|| true`·`set +e` 부재(마지막 알림 단계만 일부러 `continue-on-error`) ③ 워크플로별 쓰기 명령 **개수**를 `COUNTS` 로 못박음 ④ 허용 언어를 정확히 `{ko, en}` 으로(`ja` 변형 추가). V26(`set -euo pipefail` 삭제)은 동치 변이다 — Actions 의 기본 셸이 `bash -e` 이고 그 단계들에는 파이프·미설정 변수 읽기가 없어 동작이 같다.
- **문제 5(문서 불일치)**: 'LOCK_DAILY_CAP 수동 노란 안내' → '실행 요약의 안내 줄'(코드는 `::notice::`), 그림자 '정지 중에도 돈다·읽기 전용'은 GATE 병합 뒤에만 참임을 ACTIONS_GUIDE 쉬운 설명에도, `chanceblog.yml` 수동 입력 설명 '(수동 게시는 … 하루 상한을 따지지 않습니다)' 는 켠 뒤 틀리므로 §9 의 켠 뒤 문구 목록에 추가(워크플로 파일은 이 가지에서 바꾸지 않음), `docs/QUALITY_GATE.md` 는 GATE 병합 전에는 없다는 주석.
- **문제 6(이미지 교체 워크플로 연습 실행)**: 입력 `dry_run` 은 boolean(커밋 단계가 이미 같은 식을 쓴다)이라 첫 단계에 조건 `!inputs.dry_run` 을 달았다 — 연습 실행(저장 안 함)은 막지 않고 실제 교체만 멈춘다. 규칙 위반이면 생성기 가드가 연습도 멈춘다.
- **문제 7·8(문서)**: `PUBLISH_PATHS.md` §7 에 원격 초안 목록을 못 읽으면 초록으로 조용히 건너뛴다(워치독 36시간 알림으로만 드러남)·닫은 초안 7일·하루 '1편' 은 한·영 한 쌍·L6 이 GATE 보다 느슨함을 적었다(코드 변경 없음).
- **검증(수정 1)**: 새 시험 147 → 195개(`test_publish_lock` 103→132·`test_publish_paths` 36→55·`test_publish_lock_git` 8; 앞 둘에 각각 1개는 조건부 건너뜀 — GATE 병합 뒤에만 견주는 시험·리눅스에서만 도는 셸 시험). 전체 3.12: 98개 모듈 5,675 → 5,723개 모두 `OK`. 진짜 3.10.11: 손댄 15개 모듈 1,167개 `OK`. 변이 점검(작업 폴더의 내보낸 사본에서만): 이전 46개 중 낡은 둘을 고치고 새 27개(키 규칙·상태 줄·그림자 값·그림자 첫 단계·연습 실행 조건, 검증자가 살린 V08·V17·V27·V28·V32)를 더한 73개를 모두 잡았다(살아남음 0, 원복 뒤 기준 통과, sha256 불일치 0). 꺼진 상태 바이트 비교(검증자 시나리오 56개를 기준선 origin/main 과 이 가지로 별도 프로세스에서 견줌): 49개 같음, 7개 다름 — 이상한 값 네 개·`max_open_drafts` 잘못된 값 하나는 설계상, 오타 키·`defaults` 안 위치 둘은 이번에 막은 구멍이다(`resume_lock: false` 시나리오는 같다). 켜는 변경 복사본(새 `flip.patch`, 77줄·4파일): 전체 5,723개 `OK`, 잠금 켬 시나리오 49개 중 45 통과(키 오타 LB208·LC07·LC08 통과, LG22 는 종료 1·글 0)·4개는 알려진 것(그림자 값 LG19·LG20 은 GATE 가 없는 이 가지만의 틈, LG21 은 기존 동작). `scripts/validate_repo.py --root .` 오류 0건(경고 2건은 기존), actionlint 1.7.12 + shellcheck 0.11.0 오류 0.

---

## [2026-11-07] Claude – 문서·도구 사본 갱신: 작업 내용 현행화·자동 PR 첫 관측 기록·AI 도구 사본 동기화 (T1 – 문서·AI 도구 사본·시험만, 병합 전)

**작업자**: Claude (구현자). 병합은 운영자가. T1 이라 독립 검증은 필수가 아니다(코드·워크플로·광고 표면·`mode`·시크릿·정책 변경 0).
**대상**: 공통 – `인수인계/작업내용.md`·`docs/ARCHITECTURE.md` §4-6-3·`docs/DEFECT_REGISTER.md`(관측 행)·`docs/AGENT_RUNBOOK.md` J3 5·`docs/ACTIONS_GUIDE.md` 6-18·`인수인계/PR_병합_방법.md`·`인수인계/운영자_요청함_사용법.md`·`WORKLOG.md`(이 항목)·`인수인계/도구/README.md`·`인수인계/도구/work/make_request.py`·`인수인계/도구/work/scratch/wait_ci.py`·`tests/test_auto_pr_workflow.py`(문서 문구 시험)·`tests/test_wait_ci_gate.py`(새).
**등급**: T1 – `.github/`·`pipeline/`·`index.html`·`_config.yml`·글·`mode`·광고 표면·`docs/CHARTER.md` 의 정책 변경이 없다.
**목적**: ① 저장소가 진실이어야 하는데 단일 현황 문서가 2026-11-06 15:47 이후 갱신되지 않아, 새 세션이 저장소만 읽고는 하루 사이의 큰 일(병합 M001~M011·자동 PR 첫 관측·재부팅·번호 체계)을 알 수 없었다 ② 자동 PR 워크플로 문서가 '첫 관측으로 확인한다'고 적어 둔 곳을 관측한 사실로 고친다 ③ AI 도구 사본이 작업 사본보다 낡았다.

### 변경 사항
- `작업내용.md`(최소 갱신, 구조 그대로): 맨 위 '마지막 갱신'(2026-11-07 02시)·§0-2(3번 병합 부탁 현행, 11번 상시 위임 새로)·§0-3(스냅샷 교체)·§0-5(낡은 예약 번호 정리)·§0-6(23:00 재부팅 뒤 이어가기)·§1(맨 위 항목과 낡은 문장 셋)·§2(새 행 4개, 낡은 행 3개 표시)·§3 32번(R-119 병합 사실)·§5(2026-11-07 새로, 11-06 보강, 11-05 새로 – 병합 알림 번호 ↔ 요청 ↔ 저장소 PR ↔ 병합 시각 표 포함)·§6(① 비고·④·⑤). 시험이 못박은 낱말은 그대로 두었다(`grep -rn 작업내용 tests` 로 먼저 확인).
- **자동 PR 첫 관측**(2026-11-07, 블로그 M010 가지 `ai/claude/M010-auto-pr-blog-1` 의 첫 push 와 PR #148 – 공개 REST·git 으로 직접 확인): ① 가지 push(01:26:22) 뒤 새 워크플로가 2분 45초 만에 초록, 가드레일 검사가 끝난 13초 뒤 봇이 PR #148 을 01:29:03 에 만들었다(제목·본문 = 커밋 그대로, 1커밋·14파일). 저장소 설정 'Allow GitHub Actions to create and approve pull requests' 는 이미 켜져 있었다(공개 주석에는 러너 이미지 공지 한 줄뿐, 권한 경고 없음). ② PR 이 만들어진 5초 뒤 `[공통] PR 변경 범위 검사` 의 `pull_request` 실행이 job 없이 `action_required` 로 생겼다(예상대로 – 옛 문서의 '시작시키지 않는다(예상)' 가 틀렸음이 확인됨). 병합 12초 전(01:58:35) 운영자 계정이 그 실행을 한 번 더 돌려 두 번째 시도가 건너뜀(job `이슈 요청 범위 확인` 건너뜀)으로 끝났고 병합 뒤 저장소의 `action_required` 실행은 0건이다. ③ 병합(운영자 Squash and merge, 01:58:47)의 병합 커밋 `23a3f89` 는 작성자 = PR 작성자인 `github-actions[bot]`, 커미터 = GitHub, 트리 = 가지 트리. ④ 요청 전용 가지(`NO-MERGE-…`)에 요청 파일을 올린 01:54 의 push 에는 이 워크플로가 돌지 않았다. ⑤ 데스크톱 저장소는 운영자가 PR #34 를 02:04 에 먼저 만들어(봇이 만든 것이 아님) 봇이 PR 을 만든 사례가 아직 없다(그 저장소의 첫 자동 PR 실행은 02:19 초록, 공개 주석은 러너 이미지 공지 한 줄뿐).
  **미관측으로 남긴 것**: 승인 없이 병합했을 때 승인 대기 실행이 사라지는지·남는지(PR #148 은 운영자가 병합 직전에 그 실행을 다시 돌렸다) / 확인 필요 모음의 '승인 대기' 항목·텔레그램 알림이 생기는지(모음의 정기 실행이 PR 이 열려 있던 동안 돌지 않았다 – 마지막 정기 실행 11-06 21:29) / 실제 403 문구(블로그 저장소는 설정이 켜져 있어 볼 수 없다) / 러너 로캘 / 실행 요약의 문장(로그인 없이 읽을 수 없다) / 운영자가 누른 것이 승인 단추인지 재실행인지(공개 기록으로 구분되지 않는다). `mergeable_state` 가 병합 전 `unstable`(병합 가능 표시)이었다는 것은 구현 세션이 병합 전에 읽은 값을 옮겼다.
  기록한 곳: `docs/ARCHITECTURE.md` §4-6-3(④ 승인 대기·⑤ 설정·⑥ 병합 커밋 작성자·⑧ 첫 실행·⑬ 403·⑭ 로캘)·`docs/DEFECT_REGISTER.md` 관측 체크리스트의 G-A12 행(D-87 행처럼 '관측 결과' 를 이어 붙임)·`docs/AGENT_RUNBOOK.md` J3 5·`인수인계/PR_병합_방법.md`·`인수인계/운영자_요청함_사용법.md`·`docs/ACTIONS_GUIDE.md` 6-18(지시서 목록 밖이지만 같은 '첫 관측으로 확인합니다' 문장이라 함께 맞춤). **위 [2026-11-06] 항목(병합 부탁 PR 자동 만들기 워크플로 준비)은 남의 항목이라 고치지 않았다**(J5) – 그 항목의 '지금도 켜져 있는지는 확인하지 못했다'·'관측하지 못했다' 는 이 항목으로 대체된다.
- 시험 `tests/test_auto_pr_workflow.py`: 기존 needle 은 하나도 약화·삭제하지 않았다 – '사라질 것으로 본다/봅니다' 는 승인 없이 병합한 경우가 미관측이라 그대로다. '관측은 봇 PR #13 이 닫힐 때의 failure 뿐' 이라는 시험 주석 두 줄을 사실에 맞게 고치고, 새 시험 1개(관측한 사실이 문서마다 적혀 있고 옛 '관측 대기' 문장이 되살아나지 않았는지)를 더했다. 옛 문서(origin/main)로는 새 시험이 실패한다.
- AI 도구 사본 동기화: `인수인계/도구/work/make_request.py`(관문의 `bad = [...]` 줄이 `wait_ci.run_ok` 를 쓴다)·`scratch/wait_ci.py`(`APPROVAL_PENDING_OK`·`run_ok()`·HTML 대체 읽기 `_runs_for_html` 과 `action required` 상태 매핑·`main()` 이 `run_ok` 사용)를 작업 사본과 맞췄다(줄 끝은 작업 폴더의 CRLF 유지, 커밋은 LF). **작업 사본 `wait_ci.py` 112행에 편집 도구가 정규식의 단어 경계 표시(역슬래시 b)를 진짜 백스페이스 글자(U+0008)로 바꿔 넣은 곳이 있어**(숨은 글자 검사가 잡았다) 저장소 사본에서는 단어 경계로 되돌렸다 – 그대로 두면 HTML 대체 읽기의 '걸린 시간' 칸이 조용히 비었다. 새 시험 `tests/test_wait_ci_gate.py`: `run_ok` 가 성공·건너뜀·중립과 알려진 이름의 `action_required` 만 참으로 세고(다른 이름의 승인 대기·실패·취소·진행 중은 거짓) 알려진 이름이 실제 워크플로 이름과 같으며(`pr-scope-check.yml`) 그 검사가 AI 가지 PR 을 건너뛰는 조건이 있는지, 관문(`default_gate`)이 그 승인 대기가 낀 가짜 목록은 통과시키고 다른 `action_required`·진짜 실패·취소·진행 중·빈 목록은 막는지, `wait_ci.main` 이 같은 규칙인지, HTML 읽기의 상태 매핑과 읽는 순서, 두 파일에 숨은 제어 글자가 없는지를 못박는다. 도구 README 에 한 줄.

### 증거
- **시험(이 PC, 부하를 보며 모듈 하나씩)**: 3.12 – `tests/test_*.py` 전체 95개 모듈을 하나씩 돌려(14분 24초) **5,528개 통과·실패 모듈 0**(새 시험 27개 포함). 3.10.11(개발 도구 폴더의 3.10 가상환경) – 지시서의 최소 목록 13개 모듈(`test_agent_docs`·`test_notice_requests`·`test_glossary_docs`·`test_telegram_inbox_docs`·`test_notice_tools`·`test_auto_pr_workflow`·`test_workflow_names`·`test_pr_ready_workflows`·`test_operator_loop_docs`·`test_request_number_notation`·`test_security_settings`·`test_guardrails`·새 `test_wait_ci_gate`) 619개 통과(2분 50초). 새 도구 시험 `test_wait_ci_gate` 26개는 3.12·3.10 모두 통과한다.
- **변이 점검**: 새 도구 시험은 도구 코드를 한 곳씩 일부러 틀리게 고친 사본 14개(관문이 옛 '초록' 집합만 봄·`run_ok` 가 모든 `action_required` 를 초록으로 셈·알려진 이름이면 결론을 무시·예외 이름이 하나 늘어남·`main` 이 옛 집합을 씀·읽는 순서에서 HTML 을 건너뜀·HTML 읽기에서 `action required` 매핑이 빠짐·실패를 성공으로 매핑·다른 커밋 행도 받음·다른 가지 행도 받음·정규식에 백스페이스 글자·관문의 '완료 아님' 검사 빠짐·실패 이유 목록에 모든 실행을 적음·빈 목록 통과)를 **14/14 모두 잡았다**(처음 점검에서 한 곳이 살아남아 시험 입력을 하나 더했다). 새 문서 시험은 옛 문서(`origin/main` 의 파일)로 돌리면 실패한다.
- `python -X utf8 scripts/validate_repo.py --root .` 오류 0건·경고 2건(기존 LIQUID-1, `--base origin/main` 도 같음). `pyflakes` 지적 0건(변경한 파이썬 4개)·`vermin --target=3.10-` 최소 3.8·3.10 컴파일 통과. 숨은 글자 검사(`_scan_invisible.py`)는 변경한 파일 모두 0건 – 단 **작업 사본 `wait_ci.py` 에서는 1건**(112행 U+0008)을 찾아 저장소 사본에서 고쳤다. 변경은 문서·도구 사본·시험뿐이고 `.github/`·`pipeline/` 은 한 줄도 바꾸지 않았다.
- 이 증거 줄을 채운 뒤에는 문서만 바뀌었으므로 검증기와 문서를 읽는 시험 모듈(`test_notice_requests`·`test_main_image_run`·`test_workflow_names`·`test_auto_pr_workflow` 등)만 다시 돌렸다(전체는 위 실행에서 통과). 독립 검증은 없다(T1). 확인하지 못한 것은 위 '미관측으로 남긴 것'.

### 다음 AI 주의
- 위 '미관측으로 남긴 것' 은 **다음에 같은 일이 생겼을 때 사실로 고친다** – 특히 데스크톱 저장소에서 봇이 PR 을 처음 만들 때(설정이 꺼져 있으면 권한 오류(403) 경고 문구가 첫 관측이 된다)와, 운영자가 승인 대기 줄을 건드리지 않고 병합했을 때 그 실행이 어떻게 되는지.
- `.github/workflows/auto-pr.yml` 머리 주석에 '병합하면 사라질 것으로 본다(… 첫 관측으로 확인한다)' 가 그대로 남아 있다(워크플로 파일이라 T1 인 이 묶음에서 못 고쳤다). 다음 워크플로 변경(T3)에서 같이 고치되, `tests/test_auto_pr_workflow.py` 의 머리 주석 needle '사라질 것으로 본다' 는 그 문장이 남는 동안 유지한다.
- 작업 폴더 W 의 `scratch/wait_ci.py` 에는 112행에 백스페이스 글자가 아직 있다(이 저장소의 사본이 고친 쪽) – `setup_workspace.py` 로 새로 복사하면 고쳐진 사본이 간다. 정규식을 편집 도구로 고칠 때는 단어 경계 표시 같은 역슬래시 글자를 `chr(92)` 로 넣고, 쓴 뒤 숨은 글자 검사(`_scan_invisible.py`)를 돌린다.
- 이번 범위 밖이라 **그대로 둔 낡은 곳**: `docs/REQUEST_BRIEFING.md` §8(2026-10-27 밤 기준 진행 현황)·`작업내용.md` §3 25번(네이버 '병합 대기')·§4·§2 의 옛 행들·`인수인계/도구/README.md` 흐름 A 의 요청 푸시 대상이 옛 요청 가지 이름 `ai/claude/desktop-bootstrap-merge` 로 적힌 곳(지금 요청 전용 가지는 `ai/claude/NO-MERGE-operator-requests`). 다음 현황 정리에서 고친다.
- 문서 숫자(병합 시각·PR 번호)는 02:30 에 공개 REST·git 으로 읽은 값이다. 봇이 올리는 글 커밋의 시각은 UTC(+0000)로 찍힌다 – 한국 시각은 +9시간.

---

## [2026-11-06] Claude – 병합 부탁 PR 자동 만들기 워크플로(`auto-pr.yml`) 준비 (T3 — 병합 전·독립 검증 전, 켜는 것은 병합 부탁으로 따로)

**작업자**: Claude (구현자). 병합은 운영자가. 독립 검증은 구현자와 다른 주체가 새 clone 에서 따로 한다(워크플로·보안 영역이라 필수).
**대상**: 공통 — `.github/workflows/auto-pr.yml`(새)·`tests/test_auto_pr_workflow.py`(새)·`tests/test_workflow_names.py`(이름 표)·`tests/test_operator_loop_workflows.py`(워크플로 개수 18→19)·`tests/test_blogger_split.py`(확인 필요 모음이 실행을 읽는 워크플로 파일 개수 18→19)·문서(`docs/ARCHITECTURE.md` 표·§4-6-3·§9, `docs/AGENT_RUNBOOK.md` §5·J3 5, `docs/SECURITY_GUARDRAILS.md` G-A12·§3·§5·§6, `docs/ACTIONS_GUIDE.md` 6-18, `docs/REQUEST_BRIEFING.md`, `docs/DEFECT_REGISTER.md` 관측 한 줄, `인수인계/PR_병합_방법.md`, `인수인계/운영자_요청함_사용법.md`). 데스크톱 저장소에도 같은 기능의 워크플로를 따로 준비했다(그쪽 기록은 데스크톱 `docs/DECISIONS.md`).
**등급**: T3 취급(워크플로는 `docs/CHARTER.md` §5 표에서는 T2 인데 PR 만들기 권한과 저장소 설정 한 줄에 닿는 보안 영역이라 운영자 승인 병합 + 독립 검증 — 2026-11-07 독립 검증의 지적으로 인용을 표와 맞게 고침).
**목적**: 운영자의 병합 절차(폰 → GitHub PC 버전 → 노란 배너 → Create pull request → 병합)에서 'PR 만들기' 단계를 없애 병합 한 번만 누르게 한다(운영자 확인 003 에서 ② 'PR 만들기만 자동화'를 고름, 2026-11-06 20:18). **병합은 하지 않는다.**

### 변경 사항
- `auto-pr.yml`(`[공통] 병합 부탁 PR 자동 만들기`): 트리거는 `push` 하나·가지 `ai/claude/M###-*`·`ai/claude/M####-*` 뿐(요청 가지 `NO-MERGE-…` 에는 안 돎). 권한 `contents: read`·`pull-requests: write`·`actions: read`. `uses:`·시크릿·체크아웃 없이 러너의 `gh` 로 API 여섯 가지만 부른다(커밋 메시지·기존 PR 목록·가지 끝·검사 실행·main 과의 거리·PR 만들기 한 번). 가지 이름·커밋 제목이 같은 번호이고 가지의 PR 이 없고 가지 끝이 아직 이 커밋이고 `guardrails.yml` 이 성공이고 main 위 한 커밋(`ahead_by` 1)일 때만, 30초 간격·최대 40분 기다린 뒤 PR 을 만든다. PR 을 만들지 않는 모든 경우(검사 실패·취소·가지 끝 변경·이미 PR 있음·시간 초과·GitHub 응답 연속 5회 못 읽음·저장소 설정 꺼짐 403)는 **실패가 아니라 경고와 함께 성공**으로 끝난다 — 운영자가 PR 화면의 빨간 표시를 검사 실패로 오해하지 않게. 값은 모두 `env:` 로만 넘기고 `run:` 에 표현식이 없으며 쓰기 전에 정규식으로 거른다. 로그·요약에는 고정 문장과 PR 번호만 쓴다.
- 시험 `tests/test_auto_pr_workflow.py`: ① 모양(트리거·권한·`uses:`·시크릿·병합 호출·`gh` 주소 순서까지) + **일부러 망가뜨린 사본 19개가 모두 걸리는지** ② 가지 필터(글로브)와 스크립트 정규식이 같은 가지를 가리는 표 23줄 ③ 진짜 bash 로 `run:` 을 돌리는 동작 시험 25개(가짜 `gh` 는 셸 함수 — 정상·제목 번호 불일치·길이 경계 200/201·제어 문자·가지 이름 규칙 밖·이미 PR 있음·검사 실패/취소/시간 초과·가지 끝 변경·ahead 2→1·검사 진행 중→성공·기다림 시간 초과·연속 5회 읽기 실패·기다리는 사이 직접 만든 PR·권한 오류·제목·본문의 셸 문자·CRLF) ④ 문서 문구.
- 기존 시험 세 곳을 의도적으로 갱신: `test_workflow_names.py` 의 이름 표 2곳(새 워크플로의 이름과 접두사 없던 시절의 이름), `test_operator_loop_workflows.py` 의 워크플로 개수 18→19, `test_blogger_split.py` 의 '확인 필요 모음이 실행을 읽는 워크플로 파일 개수' 18→19(첫 전체 실행에서 이 한 줄만 빨갰다 — 모음은 main 의 실행만 읽고 이 워크플로는 main 에서 돌지 않아 항목이 생기지 않으며 호출만 한 번 는다, 한도 150 안).

### 증거
- **전체 시험**: `python -X utf8 -m unittest discover -s tests` — **5,491개 통과**(이 PC 24분, 워크플로·시험·문서를 확정한 뒤의 두 번째 전체 실행). 첫 전체 실행(5,490개)에서는 `test_blogger_split` 의 워크플로 파일 개수 한 줄만 빨갛게 나와 위 '기존 시험 세 곳' 으로 고쳤다. 그 뒤 워크플로 머리 주석·문서 문장·이 증거 줄만 바뀌어 문서를 읽는 시험 모듈과 새 시험의 정적·문서 부분은 다시 돌려 통과했다. 새 시험 `test_auto_pr_workflow` 40개(모양 8·변이 1(사본 19개)·가지 표 3·동작 25·문서 3)는 3.12 와 3.10 에서 모두 통과한다. 검증기 `python scripts/validate_repo.py --root .` 오류 0건·경고 2건(기존 LIQUID-1). 스크립트 논리를 한 곳씩 일부러 틀리게 고친 사본 18개(ahead 비교·가지 끝 비교·제목 검사·길이 한도·제어 문자·연속 실패 횟수·403 분류·본문 전달·기존 PR 수·`--state all`·기다림 한도·두 번째 PR 확인·따옴표·검사 상태 식·compare 기준 등) 중 17개를 동작 시험이 잡았다 — 못 잡은 1개(CR 제거 `tr -d '\r'`)는 이 PC 의 Git Bash 가 명령 치환·awk 에서 CR 을 스스로 지우기 때문이며 리눅스에서는 잡힐 것으로 본다(미관측).
- 이 PC 에서 actionlint 1.7.12(`-shellcheck=` 로 셸 연동을 끈 채)와 shellcheck 0.11.0(actionlint 와 같은 제외 목록·`--shell=bash`, 꺼낸 스크립트에 직접)을 따로 돌려 둘 다 지적 0건 — **actionlint 가 shellcheck 연동으로 4096바이트가 넘는 스크립트를 파이프로 넘기면 이 PC(윈도)에서 멈춘다**(스크립트 내용과 무관, 크기 4097바이트에서 재현; 리눅스 CI 에서는 해당 없는 것으로 본다 — 미관측). 두 도구는 `C:\ccgui\tools` 에 공식 배포본(actionlint 는 게시된 체크섬 대조)으로 격리 설치했다.
- 읽기 호출 세 가지의 실제 응답 모양은 공개 REST 로 읽어 확인했다(2026-11-06, 인증 없이: `git/ref/heads/<`/` 가 든 가지>` 200·`.object.sha`, `…/guardrails.yml/runs?head_sha=…&event=push&per_page=5` 200·실행 1개 `completed`·`success`, `compare/main...<sha>` 200·`ahead_by` 정수). 쓰기(`POST …/pulls`)·`gh pr list`(GraphQL)·`[0-9]` 가지 필터는 관측하지 못했다(가짜 `gh`·actionlint 로만). 첫 실제 병합 가지 push 에서 볼 것은 `docs/DEFECT_REGISTER.md` 관측 체크리스트의 맨 끝 줄에 있다.

### 다음 AI 주의
- 병합 가지의 **커밋 제목은 `[M번호] `(가지 이름의 번호와 같게)로 시작**해야 PR 이 만들어진다. 앞선 병합 전의 커밋을 품은 가지(쌓은 가지)는 `ahead_by` 가 1 이 되지 않아 PR 을 안 만든다.
- **자동으로 만든 PR 은 `pull_request` 워크플로를 '승인 대기'로 만든다**(GitHub 공식 문서 'When GITHUB_TOKEN triggers workflow runs' + 이 저장소 봇 PR #13 의 기록: PR 을 만든 3초 뒤 `PR Scope Check`·`Guardrails` 실행이 만들어졌고 job 이 0개였으며 PR 을 닫자 failure 로 끝났다). 그래서 이 저장소 문서 곳곳의 '`GITHUB_TOKEN` 으로 연 PR 은 `pull_request` 워크플로를 시작시키지 않는다(예상)'(`docs/ARCHITECTURE.md` §4-4 의 초안 PR 표·`docs/OPS_INBOX.md`·`docs/ACTIONS_GUIDE.md` 의 봇 PR 설명·`docs/SECURITY_GUARDRAILS.md` G-A10)는 틀렸다 — 이 변경에서는 고치지 않고 새 절 §4-6-3 에만 바로잡아 적었다. 자동 만들기의 PR 은 병합 상자에 `[공통] PR 변경 범위 검사` 승인 대기가 보이고 확인 필요 모음이 '승인 대기'로 올릴 수 있다(승인은 필요 없다). 모음이 `ai/claude/M…` 의 승인 대기를 무시하게 고칠지는 따로 정한다.
- 켜려면 저장소 설정 'Allow GitHub Actions to create and approve pull requests'(Settings → Actions → General → Workflow permissions)가 필요하다 — 이슈 수정 워크플로가 같은 설정을 쓰고 2026-10-25 에 그 설정으로 봇 PR #13 이 만들어졌으므로 그때는 켜져 있었다(지금도 켜져 있는지는 확인하지 못했다). 데스크톱 저장소는 봇이 만든 PR 이 하나도 없어(PR 29개 모두 운영자 작성) 꺼져 있을 가능성이 크다. 꺼져 있어도 경고만 남고 노란 배너로 진행한다. 이 설정은 워크플로의 PR '승인'도 허용하므로 워크플로에 승인 호출을 넣는 변경은 받지 않는다(시험이 막는다).
- push 로 도는 워크플로는 push 한 커밋의 파일 그대로 돈다(`ai-request.yml` 과 같은 신뢰 경계). 이 파일을 바꾸는 변경은 T3 로 다루고, 시험의 `static_problems`·변이 19개를 함께 고친다.

### 수정 1 (2026-11-07, 독립 검증 두 렌즈 반영 — 같은 가지 위의 새 WIP 커밋)
- **로캘**: 제목 길이 검사 `${#title}` 가 로캘에 따라 글자·바이트로 달라 129자·293바이트 한국어 제목이 기본 로캘에서 '200자 초과'로 거절됐다 → 스크립트 첫머리에 `export LC_ALL=C.UTF-8`. 시험은 비윈도에서 `LC_ALL=C.UTF-8` 을 직접 줘 이 가정을 가렸으므로 일부러 `LC_ALL=C`(`POSIX`·로캘 변수 없음 포함)로 돌리고 129자 제목·한국어 200/201자 경계를 시험한다.
- **시험 틈 메움**: 검사 결론 `skipped`·`neutral`·`action_required`·`stale`·`startup_failure`·결론 없음·실행 0개를 거절·기다림으로 시험, 쉬는 줄 `sleep "$poll"`·기본값(30초·2400초)을 가짜 sleep(시계를 앞으로 돌림)으로 시험, 가지·SHA 정규식 앵커·`ahead_by` 숫자 확인·본문 6만 바이트 한도(경계 60000/60001·바이트 기준)·CR 제거 줄·엄격 모드(`set -euo pipefail` 첫 줄)·deny-list(`perl`·`set +e`·`|| true`·`trap`)를 못박고 추가 변이 22개가 모두 걸리는지 시험한다.
- **문서**: 커밋 제목·본문이 PR 로 그대로 공개된다는 문장·포크 PR 에서 안 도는 이유·PR 제목은 첫 push 때의 커밋 제목으로 고정된다는 문장·'병합하면 사라집니다' → '사라질 것으로 봅니다(첫 관측으로 확인)'·'T3' 의 근거를 CHARTER 표(워크플로는 T2)와 맞게·옛 가정이 남은 두 곳(`ops-inbox.yml` 주석·`pipeline/inbox.py` 주석)·알려진 한계 한 줄씩을 §4-6-3 에 적었다. 확인 필요 모음의 '승인 대기' 안내문(눌러서 시작)이 운영자 안내(누르지 말 것)와 반대인 것은 후속 T2 묶음 `DEFERRED`(코드는 이번에 바꾸지 않음).

---

## [2026-11-06] Claude – TG-STD 텔레그램 알림 표준화: 알림 번호 P001·M001·001, 표준 메시지 3종, 새 답변 양식(대상번호) (T3 — 운영자 승인 계획 R-165, 병합 전·독립 검증 전)

**작업자**: Claude (구현자). 병합은 운영자가. 독립 검증은 구현자와 다른 AI 가 따로 한다(`pipeline/` 코어·검증기·승인 채널이라 T2 필수).
**대상**: 공통 — `pipeline/notify.py`·`pipeline/operator_loop.py`·`pipeline/telegram_inbox.py`·`scripts/validate_repo.py`(REQ-1·FORM-1)·`.github/ISSUE_TEMPLATE/ai-answer.yml`(새)·`ai-reply.yml`(이름)·`ai-task.yml`(안내 한 문장)·`인수인계/도구/`(`next_notice_no.py`·`notice_tools.py`·`make_request.py`)·문서·시험. **워크플로·허용 주소·시크릿·수신 채팅·자동 알림은 바꾸지 않았다**(S0).
**등급**: T3(운영자 답 접수의 양식·해석·승인 효력 문구 — 운영자 승인 범위 S1~S5) + `pipeline/` 코어·검증기 T2.
**목적**: 운영자가 정한 알림 표준(2026-11-06 07:40, 이슈 #139)을 구현한다 — 번호는 유형별(진행 현황 `P001`·병합 요청 `M001`·확인 요청 숫자만 `001`, 요청 번호 `R-nnn` 은 작업 식별자로 그대로), 메시지 3종(진행 현황 5항목·병합 요청 5항목에 **PR 제목 글자 그대로**·확인 요청), 모바일 3칸 답변 양식(대상번호만 필수·대상번호만 올리면 '확인함'이고 **승인 아님**).

### 변경 사항
- `notify.py`: `NOTICE_NO_RE`·`notice_type`·`notice_no_text`·`pr_title_problem`·`format_progress`/`format_merge_request`/`format_ask`/`format_notice`·`format_answer_received`/`format_answer_error`·`Notifier.notify_notice`(PR 제목에 비밀 모양·보이지 않는 글자가 있으면 보내지 않음 — `REFUSED`).
- `operator_loop.py`: `REQUEST_KEYS` 에 알림 번호 칸 17개, `notice_problem`(유형·kind 일치·필수 칸·상한·`default`≠`approve`), `Request` 확장(옛 파일은 기본값), 런타임은 새 칸이 틀려도 옛 모양으로 보내고 로그·경고, `request_buttons`(확인 요청은 새 양식 직접 열기·다른 저장소 PR 버튼 없음), 새 양식 읽기(`answer_form_kind`·`parse_target`·`parse_choice`·`answer_comment`·`earlier_answer` '대체')·새 양식 오류도 폰으로 회신.
- `validate_repo.py`: REQ-1(알림 번호 중복·유형·PR 제목 안전, 요청 번호가 상수 `NOTICE_NO_REQUIRED_FROM_R` 이상이면 `no` 필요)·FORM-1(양식 셋·새 양식 `선택 안 함` 미리 선택·메뉴 이름). `telegram_inbox.py`: 세 줄 글을 '답변 후보(참고용)' 한 줄로만 인식(승인 아님).
- 이슈 양식: `ai-answer.yml`(새)·`ai-reply.yml` 이름 `(이전 R 번호용)`. 도구: `next_notice_no.py`(유형별 최댓값+1, 모든 원격 가지)·`notice_tools.py`·`make_request.py`(`@NO@`·`@PR_TITLE@` 자리표시자). 문서: G-S9 한 문장(10개 파일)·G-S10·REQ-1·FORM-1·요청함 README·사용법 2~3장·ARCHITECTURE §4-6-2(설계 결정 TS-1~25)·AGENT_RUNBOOK J2·J3·J4·GLOSSARY·PR 병합 방법·작업내용 §0-5·크론 프롬프트 사본·본보기.

### 증거
- 새 시험 4모듈(3.12·3.10 통과): `test_notice_numbers` 48·`test_notice_requests` 54(요청 전용 가지의 옛 파일 전부 REQ-1 통과 포함)·`test_answer_form` 73·`test_notice_tools` 81. 옛 시험은 의도적 갱신 7곳(양식 이름·템플릿 목록·G-S9 문장·해시 둘·G-S10 낱말·사유 집합) 외 한 줄도 약화·삭제하지 않았고 영향 모듈(`test_operator_loop_*`·`test_notify*`·`test_telegram_inbox*`·`test_validate_repo`·문서 시험 등)이 통과.
- 변이 점검(임시 사본에서 소스를 한 군데씩 망가뜨려 시험이 실패하는지 봄) 155곳 중 154곳을 시험이 잡았고 살아남은 변이는 동등 변이 하나(보고서 11장). 옛 요청 파일 143개(검증 시점의 요청 전용 가지 옛 모양 전부)를 변경 전·후 코드에 넣은 결과 차이 0건, 옛 코드가 새 모양 파일을 읽어도 제목·요약이 전달됨. S0 함수 81개 AST 변경 0.
- 독립 검증 V1(승인 채널·메시지 무결성)은 '병합 가능'·V2(호환·번호·문서·S0·이행)는 '조건부 통과'(높음 0)였고 아래 '수정 1차' 로 중간 지적을 고쳤다. 실제 폰 확인은 아직 없다(폰 확인은 첫 확인 요청 `001` 로).

### 수정 1차(독립 검증 V1·V2 반영 — 새 커밋 하나, 설계 결정 TS-21~TS-25)
- **번호는 표준 표기만(TS-21)**: `P0012`·`0003` 처럼 앞에 0 을 더 붙인 네 자리는 번호가 아니다(`NOTICE_NO_RE`·`notice_type`·`parse_target`·REQ-1·`parse_request` 가 같은 함수). 접수 `parse_target('0003')` 는 쉬운 '번호 모양' 안내. 도구 `parse_no` 는 읽을 때만 넓게 세고 만들 때는 늘 표준 표기.
- **도구의 PR 제목 점검(TS-22)**: `notice_tools.pr_title_problem` 이 런타임·검증기와 같은 비밀 모양 판정(`llm.mask` 사본 — 시험이 원본과 비교)과 비어 보이는 글자 8개(U+034F·115F·1160·17B4·17B5·2800·3164·FFA0, PR 제목에서만)를 거절. 비밀 모양 제목은 화면에도 되풀이하지 않는다.
- **`make_request.py`(TS-24)**: 손으로 쓴 `no`·`pr_title` 을 만들기 전에 검사, `pr_title` 자동 채움은 커밋 메시지 첫 줄만.
- **문서**: 옛 현황 알림 규칙('50분·매시간')을 새 규칙(230분·같은 내용 건너뜀·12시간 '변화 없음' 한 줄)으로 대체 표시(작업내용 §0-2·AGENT_RUNBOOK §2·AI_기억 사본), 옛 양식 이름만 안내한 지침·문서 8곳에 새 양식 안내, 상수 `NOTICE_NO_REQUIRED_FROM_R` 숫자는 코드 한 곳에만(TS-23), 요청 파일이 든 가지는 강제 푸시·되돌림도 하지 않는다(TS-25), 요청함 README 의 앞머리 닫는 줄 설명을 41번째 줄까지로 정정, FORM-1 의 '양식 파일이 없으면 건너뜀' 명시.
- **시험**: `test_notice_numbers`(1..9999×3유형 표기 하나·앞 0 거절)·`test_answer_form`·`test_notice_tools`(도구·런타임·검증기 판정 일치 6천 표본·손으로 쓴 값)·`test_notice_requests`(옛 가지 시험은 가지가 없거나 적으면 건너뜀·문서에 낡은 숫자 없음).

### 다음 AI 주의
- **병합 직후에도 폰 모양은 그대로다.** 요청 전용 가지가 낡은 코드를 쓰므로 병합 뒤 main 에서 새로 만들고(옛 가지 보존) 상수 `NOTICE_NO_REQUIRED_FROM_R`(`pipeline/operator_loop.py` 한 줄 — 문서는 숫자를 적지 않는다)를 '모든 원격 가지의 옛 모양 최대 요청 번호 + 1' 이상으로 맞춘 뒤 크론 프롬프트(사본: 230분·5항목)를 갱신한다.
- 알림 번호는 `인수인계/도구/work/next_notice_no.py` 로 정하고 `작업내용.md` §0-5 에 적는다. 확인 번호는 재사용 금지. 새 양식의 옛 R 번호(`r149`)는 접수만(승인은 옛 양식).
- G-S9 한 문장·`G_S9_ROW_SHA256`·`AGENTS_RULE_8_SHA256` 이 개정됐다(시험이 고정) — 다시 바꾸려면 새 승인이 필요하다.

---

## [2026-11-04] Claude – PC 이전 준비 'handoff': 도구 모음·AI 기억 사본·이어가기 절 (T0 — 문서·보조 스크립트만)

**작업자**: Claude (총괄). 병합은 운영자가.
**대상**: 공통 — `인수인계/도구/`(신설: README·`setup_workspace.py`·정기 현황 알림 프롬프트와 본보기·`work/` 도구 13개와 지시서·보고서·병합 부탁 초안)·`인수인계/AI_기억/`(신설: 옛 PC 기억 사본과 README)·`인수인계/작업내용.md` §0·`docs/SESSION_START.md`(이어받기 문구·§2-4)·`docs/AGENT_RUNBOOK.md`(§6·§7)·`CLAUDE.md`·`tests/test_generator_front_matter.py`(시험 한 건의 입력).
**등급**: T0~T1 — 코드·워크플로·광고 표면·시크릿 변경 없음(보조 스크립트는 파이프라인이 부르지 않는다), 시험 한 건의 입력만 고침.
**목적**: 운영자가 작업 PC 를 바꾸고 이전 PC 의 로컬 파일을 모두 지우기로 했다(텔레그램 이슈 #133·채팅 2026-11-04 20:30·20:44, 접수 확인 R-136). 이전 PC 의 AI 임시 작업 폴더·메모리에만 있던 것을 저장소로 올려, 새 PC 의 새 세션이 저장소만으로 이어받게 한다.

### 변경 사항
- `인수인계/도구/`: 요청 파일 만들기·한 커밋 병합 가지·커밋 작성자 고정·안전 설치·검사 읽기·감시 스크립트 13개(표준 라이브러리만)와 사용 설명(README: 작업 폴더 구성·도구 표·늘 하는 흐름 A~D·정기 크론·함정), 작업 폴더를 만드는 `setup_workspace.py`, 정기 현황 알림 크론의 새 PC 용 프롬프트(원문과 달라진 점 표시)·알림 본보기(R-133 초안), `work/` 에 이전 PC 의 지시서(P0b 구현·P1/N1/P0 독립 검증)·구현 지시서 본보기 3개·단계 보고서·조사 보고서 3개·R-131 초안과 운영자 답 기록·R-134/R-135 병합 부탁 초안과 채우개(내 PC 경로는 W 로, 세션 번호는 지움).
- `인수인계/AI_기억/`: 옛 PC 메모리 중 상시 지시·정책·요구서 요약 34개와 README(A 표 = 먼저 읽을 것, B 표 = 일이 닿을 때). 정본이 아닌 기록 사본이며 저장소 문서·실제 상태가 이긴다고 README 맨 위에 적었다. 요구서 **원문은 올리지 않았다**(운영자 지시).
- `작업내용.md` §0(이어가기): 새 세션 첫 30분 순서·운영자 상시 지시 요약 10개·진행 중인 일 표(N1·P0·P0b·P1·블로그·후속, 가지·커밋·다음 행동)·이전 PC 에만 있던 원문 목록과 요약 위치·예약 번호·함정. 맨 위 '마지막 갱신' 줄 갱신.
- `SESSION_START.md`: 이어받기 문구('이어서 진행해줘')와 §2-4(설치·작업 폴더·읽기 순서·크론/감시·개발 도구 위치와 설치 규칙·첫 보고). `AGENT_RUNBOOK.md` §6 에 5번(PC·세션이 통째로 바뀔 때)·§7 도구 표에 한 줄. `CLAUDE.md` 에 이어받기 안내 한 줄.
- **빨간 시험 한 건 고침(`tests/test_generator_front_matter.py`)**: 오늘 20:36 Chance 새 글(`2026-11-04-EN-203644`, 사진 출처 줄 `*Photo by …*` 이 든 첫 실제 글 — R-094)이 main 에 들어가자 `LegacyIdentityTest`(실제 글을 모델 응답으로 되먹여 옛 출력과 같은지 보는 시험)가 처음 빨강이 됐고, 그래서 **모든 가지의 가드레일 검사가 빨강**이었다(이 PR 의 첫 가지도 같은 원인). 출처 줄은 글이 만들어진 뒤 이미지 단계가 붙이는 줄이라 모델 응답에는 없고 새 코드는 그런 줄을 지우거나 다시 넣는다(`tests/test_unsplash_credit.py` 가 지킨다) — 옛 코드는 본문으로 둔다. 시험이 읽는 글에서 우리 모양 출처 줄을 `unsplash_credit.strip_credit_lines` 로 뺀 채 견주게 했다(본문·머리말이 같은지는 그대로 본다). R-094 병합 때는 실제 글에 출처 줄이 하나도 없어 드러나지 않았다.

### 증거
- 문서 관련 시험 12개 모듈 통과(3.12): `test_agent_docs` 33·`test_chance_credit` 67·`test_chance_credit_fix` 53·`test_glossary_docs` 10·`test_main_image_run` 39·`test_telegram_inbox_docs` 22·`test_request_number_notation` 57·`test_pr_ready_workflows` 15·`test_notify_main_check` 20·`test_operator_loop_docs` 54·`test_package_docs` 13·`test_workflow_names` 37. 로컬 전체 시험은 5,111개 중 실패 1건(위에서 고친 시험)이었고 고친 뒤 그 시험은 통과했다 — 전체는 push 검사(가드레일)가 다시 돈다.
- `python scripts/validate_repo.py` 오류 0건·경고 2건(기존 LIQUID-1)·`py_compile`·`pyflakes` 0건·`vermin` 최소 3.7(3.10 호환)·보이지 않는 글자·BOM 0건(옛 PC 기억 사본의 BEL 문자 2개를 찾아 고침)·내 PC 경로·세션 번호·비밀 낱말 점검 0건(설명 낱말 'scratchpad'·'Desktop' 제외). 독립 검증은 없다(T0 — 문서와 보조 스크립트뿐). 새 폴더(깨끗한 clone)에서 `setup_workspace.py` 와 도구가 도는지는 push 한 가지에서 시험하고 결과를 병합 부탁 요청(R-137)에 적는다.

### 다음 AI 주의
- **원문 첨부 목록**(작업내용 §0-4)은 이전 PC 의 `KCY` 폴더에만 있던 파일이다. 그 일이 닿으면 운영자께 다시 첨부를 부탁한다 — 그 전에는 `AI_기억/`·`work/` 의 요약·지시서로 진행한다.
- `work/` 의 지시서는 W 가 `setup_workspace.py` 가 만든 작업 폴더라고 가정한다(`W/cd_repo`·`W/wt_r30`·`W/scratch`). 개발 도구는 `C:\ccgui\...` 위치를 적고 있으니 SESSION_START §2-4 의 표대로 만들면 그대로 쓸 수 있다.
- 병합 사이의 속보는 요청 가지 `ai/claude/desktop-bootstrap-merge` 의 `인수인계/이어가기_최신.md` 에 있다(정본은 `작업내용.md`). 요청 가지는 지우지 않는다.
- 이 PR 은 `AI_기억/` 사본을 고치지 않는 기록으로 두었다 — 새로 알게 된 규칙은 `AGENT_RUNBOOK.md`·`작업내용.md` 에 쓴다.

---

## [2026-11-04] Claude – wf 후속 문서 'docs-2a': 서버 관측 결과 기록·시험 설명 문장 고침 (T1 — 문서·시험 문장만)

**작업자**: Claude (총괄). 병합은 운영자가.
**대상**: 공통 — `docs/DEFECT_REGISTER.md`(D-87 상태·관측 행)·`tests/test_pr_ready_workflows.py`(필요 문구 '관측 완료')·`tests/test_auth_check.py`(설명 문장 첫 낱말)·`인수인계/PR_병합_방법.md`·`인수인계/작업내용.md`.
**등급**: T1 — 코드·워크플로 변경 없음.
**목적**: R-130(wf) 병합(2026-11-04 19:18, PR #131) 뒤 서버 관측을 문서에 닫는다(첫 실제 실행·PR 화면·시험 병합(앞선 main·충돌)·가지 삭제·가지 생성). 그리고 모든 검사 실행에 '오류' 주석이 한 줄 생기던 원인 — 시험 하나의 설명 문장이 `::error::` 로 시작해 verbose 출력 줄이 러너 명령으로 읽힘(결과는 초록, 기존 현상) — 을 고친다.

### 변경 사항
- D-87 상태를 '첫 실제 실행 관측 완료' 로, 관측 체크리스트 행 끝에 서버 관측 결과 ①~⑥ 을 적었다. `test_pr_ready_workflows` 가 그 행에서 보는 문구도 같이 바꿨다.
- `test_auth_check` 설명 문장의 첫 낱말만 바꿨다(시험 내용은 그대로).
- `PR_병합_방법.md` 에 'Create branch' 를 누르면 빈 브랜치가 생기고 검사가 한 번 돈다는 안내 한 문장(운영자 계정이 PR 번호 이름의 브랜치를 만든 일이 있었다 — 해는 없음).
- `인수인계/작업내용.md`: wf 행 '병합 완료'·t1 행의 예약 실행 관측·새 행 '5채널 주제 선정 전략'(R-131 운영자 답 요약).

### 증거
- 〔서버 관측〕 push 실행 run 41812335035(첫 실제 실행, 2분 36초)·PR #131 실행 목록·점검 가지 둘(앞선 main 에서 초록, 충돌 가지는 1초 만에 의도한 문구로 빨강)·가지 삭제 뒤 68초 새 실행 없음 — 모두 공개 REST 로 읽었다. 점검 가지 둘은 지웠다.
- 〔시험〕 문서 못박기 12개 모듈과 검증기(오류 0)를 로컬에서 돌렸다(결과는 병합 부탁 요청문).

### 다음 AI 주의
- 후속 별건: R3(광고 표면 검사 `--no-renames`)·R4(검증기 `_UNTRUSTED_EXPR` 에 `github.ref_name` 등)는 검증기 코드 변경이라 T2(독립 검증)로 따로.
- 새 가드레일은 가지를 만들 때도 한 번 돈다(2분 36초, 알림 없음). 가지 삭제는 실행을 만들지 않는다.
## [2026-11-04] Claude – wf: 블로그 PR 화면에 '이미 끝난 초록'만 보이게 — 가드레일 검사를 push 때 시험 병합으로 돌리고 PR 의 새 실행·건너뜀 줄을 없앤다 (T3 — 워크플로 변경, 독립 검증 대상)

**작업자**: Claude (wf 구현자). 로컬 WIP 커밋만(push·병합 가지·PR 없음) — 병합은 운영자가, 독립 검증 뒤.
**대상**: 공통 — `.github/workflows/guardrails.yml`·`pr-scope-check.yml`·`ops-inbox.yml`, 시험(`test_guardrails_precheck` 전면 재작성·`test_notify_main_check`·`test_ops_inbox_drafts`·`test_agent_docs` 수정, `test_pr_ready_workflows`·`workflow_expr_helpers` 새로), 문서. `ai-request.yml`·`operator-reply.yml`·`pages.yml`·`chanceblog.yml`·`scripts/validate_repo.py`·생성기·`pipeline/`·`_posts/` 는 그대로다.
**등급**: T3 — 워크플로(검사 설정) 변경. 검사 강도는 낮추지 않았다(같은 검증·단위 테스트·actionlint 를 같은 병합 결과 트리에서 돈다).
**목적**: 운영자(2026-11-04 15:17)가 'CI 테스트가 일부 진행 누락되는 경우가 있어 병합만 바로 할 수 있게 점검해 달라'고 했다. 점검(공개 REST): 빠진 검사는 없었고(최근 PR 10건 모두 끝까지 성공, 건너뜀은 의도된 것) PR 을 만들 때 같은 커밋에 새 실행 셋(가드레일 PR 실행 110~145초·범위 검사 17초·확인 필요 모음 건너뜀)이 시작돼 '도는 중'·'건너뜀'으로 보인 것이 '일부 검사가 안 돈다'로 읽힌 것이었다(운영자는 PR 을 만들고 병합까지 4~13분, 데스크톱 저장소는 `ci.yml` 이 push 전용이라 10초).

### 변경 사항
- `guardrails.yml`: 트리거를 `push`(**브랜치 필터 없음** — 어느 브랜치든)·`workflow_dispatch` 로 하고 `pull_request` 를 뺐다. main 이 아닌 브랜치 push 는 검증 전에 이 실행 안에서 `git fetch` → 임시 신원(`git config user.name/email`, 이 폴더의 로컬 설정만) → `git merge --no-edit origin/main` 으로 **시험 병합**(러너 안에서만, 올리지 않는다)하고 합쳐진 트리에서 같은 검증·시험·actionlint 를 돈다. 충돌·이어지지 않음은 `::error::` 와 함께 실패, 가져오기 실패·기준을 못 구함·병합 결과가 main 끝을 담지 않음도 실패(건너뛴 초록 없음). 광고 표면 `--base` 는 시험 병합 직전의 `origin/main` 끝(sha) — merge-base 를 쓰던 것을 이 뜻으로 바꿨고 주석에 근거(main 이 앞서 간 만큼 오탐되지 않음)를 적었다. notice 주석 문구는 `시험 병합 직전의 main 끝 <해시>`. main push·수동·`alert`·`concurrency`·행렬·`actionlint`·권한은 그대로(옛 `PR_BASE` 환경변수만 뺐다).
- `pr-scope-check.yml`: job `if` 에 `!startsWith(github.head_ref, 'ai/claude/')` 를 더해 AI 브랜치 PR 은 건너뛴다(수동 실행·포크 확인은 그대로, 건너뜀 한 줄은 남지만 곧바로 끝난다).
- `ops-inbox.yml`: `pull_request` 의 `types` 에서 `opened`·`reopened` 를 뺐다(`closed`·`labeled`·`unlabeled` 만, `issues` 는 그대로). 주석에 이유를 적었다.
- 시험: `test_guardrails_precheck.py` 를 진짜 git 의 임시 '원격'(bare)과 그 작업 사본에서 단계의 셸을 bash 로 그대로 돌리는 시나리오 시험으로 다시 썼다(앞서 간 main 과 합쳐짐·같은 파일을 둘 다 고쳐 충돌하면 실패·이미 최신이면 그대로·봇 글 커밋이 쌓인 main·가져오기 실패/원격에 main 없음·기준 해시를 못 읽음·병합이 아무것도 안 함·이름이 이상한 브랜치·main push/수동은 가져오기·병합 없이 옛 그대로 + 병합 결과 트리에 진짜 `check_ad_surface` 를 건 시험). 한 파일이 이 PC 에서 10분을 넘어 시나리오를 클래스에서 한 번만 돌려 읽는 방식으로 줄였다(약 280초). `test_pr_ready_workflows.py`(모든 워크플로의 `on`·job `if` 를 이벤트별로 계산해 'AI 브랜치 PR 을 열거나 갱신해도 도는 job 0개·시작하는 워크플로는 pr-scope-check 하나·ops-inbox 는 닫힘·라벨만'을 고정, 범위 검사 `if` 의 진리표, 문서에서 옛 문장 부재), `workflow_expr_helpers.py`(`test_ops_inbox_drafts` 의 식 해석기를 옮기고 `startsWith`·`endsWith` 추가) 새로. `test_notify_main_check`·`test_ops_inbox_drafts`·`test_agent_docs` 는 새 트리거 모양·문구에 맞췄다.
- 문서(옛 'PR 을 만들면 검사가 한 번 더 돈다'·'초록이 될 때까지 기다린다'를 새 동작으로): `ACTIONS_GUIDE`(표·6-7·6-9·6-10)·`AGENT_RUNBOOK`(J4 8·표 둘)·`ARCHITECTURE`·`SECURITY_GUARDRAILS`(새 G-A11·G-O8)·`ENGINEERING_GUIDE`(새 W12)·`OPS_INBOX`·`REQUEST_BRIEFING`·`HANDLER`·`COPILOT_GUIDE`·`ISSUE_EDITS`·`TELEGRAM_SETUP`·운영자용 `PR_병합_방법`·`운영자_요청함_사용법`·`요청함/README`·`DEFECT_REGISTER`(D-87 + 관측 체크리스트 한 줄).

### 증거
- 〔시험〕 3.12·3.10.11 의 시험 줄과 변이 결과는 이 브랜치의 보고(총괄에게 준 최종 응답)에 있다. 저장소 검증기 오류 0, actionlint 1.7.12 지적 0.
- 〔첫 실제 실행〕 아직 없다 — 이 변경을 실은 브랜치를 push 하면 새 `guardrails.yml` 이 처음 실제 러너에서 `git fetch`·`git merge` 를 돈다(DEFECT_REGISTER 관측 체크리스트 D-87 행).

### 다음 AI 주의
- 이 변경을 push 하는 순간 새 워크플로가 도는 첫 실행이므로 병합 브랜치 push 뒤 검사 결과를 먼저 본다(충돌이면 새 main 위에서 브랜치를 다시 만든다).
- PR 화면의 건너뜀 줄 둘(`실패 알림`·`이슈 요청 범위 확인`)은 남는다(job `if` 라 줄이 생긴다 — 없애려면 새 워크플로가 필요해 하지 않았다). 포크 PR 은 push 가 없어 검사가 돌지 않는다. Copilot PR(D-15)에서 push 로 도는 검사도 승인이 필요한지는 관측 전이다.
- `인수인계/작업내용.md` 는 이 브랜치에서 건드리지 않았다(총괄이 병합 때 갱신).

## [2026-11-04] Claude – Chance 생성기 막힘 해소 묶음(gfix: F 탈락 사유 공개 주석 + A 분야 이어가기·시드 시각 구간 + B 얇은 근거 뒤로 + C 요약 상한 + E 응답 형식·호출 시간 상한) (T2 — 코드·시험·문서)

**작업자**: Claude (gfix 구현자). 독립 검증 완료(조건부 병합 가능, 2026-11-04 — 지적 반영 후 병합). 로컬 커밋 하나까지만 만들었고 push·병합 가지·PR 은 만들지 않았다(총괄이 한다).
**대상**: Chance_Blog — `generator.py`·`tests/test_generator_unblock.py`(새)·`tests/test_generator_slots.py`(시험 1개를 한 줄 감쌈)·`docs/ARCHITECTURE.md`·`docs/ACTIONS_GUIDE.md`·`docs/DEFECT_REGISTER.md`·이 항목. `.github/workflows/`(cron 포함)·시크릿·광고 표면·`_posts`·`pipeline/blogs.json`·`pipeline/operator_loop.py`·`pipeline/notify.py`·`pipeline/llm.py` 는 그대로다.
**등급**: T2 — `generator.py` 로직(독립 검증 필요). 병합 승인은 병합 부탁 때 따로 받는다.
**목적**: 2026-11-04 원인 조사(후보가 있는데 글이 안 나온다)가 짚은 막힘을 푼다 — 첫 후보 분야에서 멈춤·같은 슬롯의 되풀이·탈락 사유 비공개·모델 입력 근거 300자·호출 시간 상한 없음. 글 품질 검사(분량 한글 1,000자·영어 1,500자·원문 링크 인용·제목 유사도 0.7·머리말)는 낮추지 않았다. 프롬프트 최소 분량(D)·기사 나이 상한(J)·소스 변경(K)·자동 재실행(M)·슬롯 규칙(N)은 하지 않았다(운영자 결정 대기).

### 변경 사항
- **F 탈락 사유 공개 주석**: 후보가 탈락할 때마다 기록(`report["rejects"]` — 분야·제목 앞 40자·종류·사유 앞 80자; 종류는 모델 skip·응답 형식 오류·제목 유사(유사도 값)·본문 검증 탈락(글자 수 문구))을 남기고, 모두 탈락(`ALL_REJECTED`)이면 `::warning::후보 N건이 모두 탈락했습니다(분야·후보·Gemini 호출 수·종류별 개수) — [분야] 제목 → 종류: 사유 …` 한 줄을, 탈락 뒤에 글을 만들었으면 같은 모양의 `::notice::` 한 줄을 낸다(수동 실행은 이어서 예외). 실행 요약에 '후보별 탈락 사유' 목록(예외로 끝나는 실행은 그 블록만 따로). 소독은 기존 `_one_line`·`_scrub`·`_md_cell` 을 그대로 쓰고(새 소독 함수 없음, URL 의 `?`·`#` 뒤를 떼는 정규식 하나만 더함) 가린 뒤에 자르며 한 줄은 3,500자 안이다.
- **A(a) 분야 이어가기**: `iter_candidate_lanes`(제너레이터)가 후보가 나온 분야를 하나씩 내보내고 `generate_blog_posts` 가 그 분야 후보를 다 쓴 뒤에야 다음 분야를 읽는다. 후보 시도는 **분야를 합쳐 `MAX_ATTEMPTS`(3)건**, 상한에 닿으면 다음 분야를 읽지도 않고 `LANE_SEARCH_BUDGET_SECONDS`(480초)는 수집 시작부터 센다(모델 호출 시간 포함). `collect_candidates` 는 그 첫 항목을 돌려주는 껍데기로 남겨 기존 시험·호출이 그대로다. 안내 `::notice::'기술·미래' 분야의 후보가 모두 탈락해 '과학·환경' 분야를 이어서 시도합니다.` 새로 더했고 '후보가 없어 대체' 안내는 그대로. 정기·수동·승인 흐름이 같은 반복을 쓰고 끝맺음(정기는 `None`+경고, 수동은 `RuntimeError`)·주제 지정 실행은 그대로다.
- **A(b) 같은 슬롯 창의 재시도**: `editorial_lane_order(slot, history, now=None)` 시드에 실행 시각 구간(`LANE_ORDER_BUCKET_MINUTES`=10분, 0 이면 옛 시드)을 더했다. 분야 가중치(직전 ×0.25·그 전 ×0.6·최근 12편 횟수)는 이력만 보므로 균형은 그대로다(시험이 864번 뽑아 비율을 고정).
- **B 얇은 근거는 뒤로**: `pick_topic_candidates` 가 `evidence_chars`(요약에서 사이트 틀 문구 'Anonymous (not verified) 날짜'·'Main link 주소'·'Related topics …' 꼬리와 주소를 뺀 글자 수)가 `THIN_EVIDENCE_CHARS`(150) 미만인 후보를 안정 정렬로 뒤로 보낸다(탈락 아님, 요약 자체 불변, `SHORT_SUMMARY` 와 겹치지 않음). 진단 표본 'Web Summit 2026'(원래 403자)은 틀 문구를 빼면 118자.
- **C 요약 상한**: `SUMMARY_MAX_CHARS`=1,800(예전 300), `parse_feed(data, summary_limit=None)`, 소스별 `summary_max_chars`(지금 쓰는 소스 없음). 약관은 `NEWS_SOURCES` 의 `terms` 기록 기준으로 점검했고(사이트 원문은 다시 읽지 않음) 읽는 소스 모두 입력 분량 제한이 기록에 없어 소스별 고정을 두지 않았다. 프롬프트는 호출당 최대 +1,500자(실측 11,984 → 13,484자).
- **E 응답 형식·호출 시간 상한**: `_generate` 가 `config={"response_mime_type": "application/json"}`(SDK 가 `config` 를 받을 때만, 모델이 형식 지정을 거절하는 400 이면 지정 없이 한 번 더 — 호출 수·기록에 센다)와 `pipeline/llm.py` 의 `_run_with_timeout`(120초, `GEMINI_CALL_TIMEOUT_SECONDS`)을 건다. 넘으면 그 모델 실패 → 다음 모델 → 모두 실패면 `RuntimeError`. 기존 시험의 가짜 SDK(`generate_content(model, contents)`)가 많아 시그니처로 확인해 `config` 를 받는 SDK 에만 건다.
- 문서: `docs/DEFECT_REGISTER.md` D-34(낮음→높음·해결)·D-36·D-66(열림→해결)·D-83 갱신, `docs/ARCHITECTURE.md`(§4-1 표 한 칸·분야 폴백 뒤 새 문단 6개: 분야 이어가기와 시도 상한·같은 슬롯 창의 재시도·얇은 근거 뒤로·근거 늘리기(프롬프트 길이 계산 포함)·탈락 사유 공개 주석·응답 형식과 호출 시간 상한), `docs/ACTIONS_GUIDE.md`(6-1 표·읽는 법 2줄).

### 검증 증거
- 새 시험 `tests/test_generator_unblock.py` 89개: 파이썬 3.12 와 진짜 3.10.11 모두 `Ran 89 tests … OK`(약 2초). 기존 시험은 `tests/test_generator_slots.py` 의 `test_first_lane_is_unchanged_from_the_old_draw` 한 개만 시드의 시각 구간을 끈(0) 상태로 돌리게 감쌌고 기대값(옛 추첨과 같은 첫 분야)은 그대로다 — 시각 구간이 켜지면 첫 분야가 달라지는 것이 이 변경의 목적이라 옛 계산과의 일치를 켠 상태로 요구할 수 없다. 나머지 기존 시험은 고치지 않았다.
- 관련 시험(생성기·호출 기록·문서·결함 표를 읽는 43개 모듈) 3.12: `Ran 2584 tests in 733.994s … OK`. 진짜 3.10.11: `Ran 2584 tests in 1026.349s … OK`(같은 43개 모듈, 새 시험 89개 포함). 전체 시험은 이 PC 에서 너무 느려 돌리지 않았다(푸시한 브랜치의 가드레일 검사가 돌린다). `scripts/validate_repo.py --root .` 오류 0건(경고 2건은 기존). pyflakes 새 경고 0건, vermin 최소 3.7(옛 코드와 같음), 바뀐 파일 6개에서 보이지 않는 문자·방향 제어 문자·단독 CR 새로 0개.
- 변이 점검 80곳(분야 이어가기 조건·시도 상한 둘·예산 검사·시드 시각 항목 넷·가중치·증거량 비교 방향과 경계·틀 문구 처리·`SUMMARY_MAX_CHARS` 경계·소스별 상한·주입 소독 셋·URL 질의·글자 수 상한·JSON 형식 설정·시간 상한 장치·형식 거절 안전망 여섯 …): 새 시험이 78곳을 잡았고 기존 시험만 잡은 것이 2곳(`collect_candidates` 껍데기가 첫 분야를 돌려주는 것·`fallback=False` 처리 — 기존 `CollectCandidatesTest` 가 잡음), 살아남은 것은 0곳이다. 처음 돌렸을 때 살아남은 2곳(URL 의 `#` 조각, 설정을 못 받은 SDK 의 불필요한 재시도)과 새 시험이 못 잡던 1곳(직전 분야 가중치)은 시험을 보강했다. 변이는 작업 폴더를 복사한 곳에서만 돌렸다.
- 실제 SDK 확인: 격리 venv(3.12)에 `google-genai` 2.34.0 을 설치해 `generate_content(model, contents, config)` 시그니처와 `GenerateContentConfig.response_mime_type` 을 확인하고, 127.0.0.1 의 가짜 서버로 `_generate` 가 보낸 요청 본문에 `generationConfig.responseMimeType: application/json` 이 실리는 것을 확인했다(진짜 Gemini 는 부르지 않음). 운영 워크플로(`chanceblog.yml`)는 Python 3.10 이라 2.x 중 3.10 호환 판이 깔리는데 3.10 venv 는 회사 PC 의 인증서 오류로 설치하지 못해 거기서는 확인하지 못했다(`config` 인자는 2.x 전체에 있다고 문서가 말한다 — 시험이 `requirements*.txt` 의 `google-genai>=2,<3` 범위를 고정해 넓어지면 알려 준다).
- 드라이런(오프라인, 진단 표본): 기술·미래 소스에 'Web Summit 2026' 한 건(요약은 진단 주석의 앞 300자), 과학·환경(NASA)에 후보 3건을 두고 `generate_blog_posts` 를 끝까지 돌렸다 — Web Summit 은 모델 skip, 같은 실행에서 과학·환경 첫 후보로 이어 글을 만들었고(`PUBLISHED`, 후보 시도 2건) `::notice::'기술·미래' 분야의 후보가 모두 탈락해 '과학·환경' 분야를 이어서 시도합니다.` 와 `::notice::앞선 후보 1건이 탈락한 뒤 2번째 후보로 글을 만들었습니다(…)` 가 남았다. 이 드라이런에서 '분야 N곳' 문구가 글이 나온 분야를 빼먹는 결함을 찾아 고쳤다.

### 남은 이슈 / 다음 AI 주의
- 실제 Gemini·Actions·피드는 한 번도 부르지 않았다(시험은 가짜). 병합 뒤 첫 슬롯들에서 확인: ① `Annotations` 의 `후보 N건이 모두 탈락했습니다(…)` 줄로 skip·분량 미달·형식 오류 중 주된 탈락 이유가 가려지는지 ② JSON 응답 형식이 실제 모델에서 400 없이 통하는지(거절돼도 안전망이 한 번 더 부른다) ③ 120초 상한이 정상 응답을 자르지 않는지(공개 job 기록의 '생성' 단계 길이) ④ 요약 1,800자로 늘린 뒤 글이 원문 문장을 길게 옮기지 않는지(글과 원문의 겹침을 재는 검사는 아직 없다 — 품질 개선안 5단계 후보. 품질 개선안 문서는 입력 보강을 T3 로 분류했으므로 병합 부탁에 이 점을 적어 운영자 확인을 받을 것).
- 호출 수: 상한은 실행당 후보 3건 그대로. 첫 분야 후보가 적어 일찍 막히던 실행이 다음 분야 후보까지 쓰므로 막히던 슬롯에서 +1~2회(어림). 후보 풀 자체가 마르면(경제·일·일상·마음 0건) 막힘만 풀리고 글감은 늘지 않는다(K·M·N 은 운영자 결정 대기).
- 틀 문구 목록(`_FRAME_HEAD`·`_FRAME_TAIL`)은 EU Digital Strategy 한 표본에서 읽은 모양이다. 다른 소스의 틀 문구는 모른다. 얇음 기준 150자와 시각 구간 10분은 근거(표본 1건·정기 실행 간격 15분 이상)로 정한 값이라 관측 뒤 조정할 수 있다.

## [2026-11-04] Claude – U3 수정 라운드: 1차 독립 검증 지적 반영 (T2 — 코드·시험·문서)

**작업자**: Claude (U3-fix 구현자). 수정분 재검증 전(다른 새 검증자가 이 수정분만 다시 확인한다).
**대상**: 공통 — `generator.py`·`pipeline/edits/scope_check.py`·시험·문서. `pipeline/unsplash_credit.py`·`checks.verify_image_change`(거절 기준)는 바꾸지 않았다. 광고 표면(`index.html`·`_layouts/`·`_includes/`·`_config.yml`·`privacy.md`·`about.md`·`contact.md`·`robots.txt`)·워크플로·`pipeline/blogs.json`·`_posts/` 기존 글·`history.json` 구조·`pipeline/publishers/issue_package.py`·데스크톱 저장소도 그대로이고 어디에도 push 하지 않았다(로컬 커밋).
**등급**: T2 — 외부 응답을 글에 넣는 생성 엔진 수정(독립 검증 필요). 기준 b2a1ebe 와 e4dd829 를 비교한 1차 독립 검증이 '조건부 병합 가능'(높음 0·중간 5·낮음 8)으로 돌려준 지적을 고쳤다. 병합 승인은 병합 부탁 때 따로 받는다.
**목적**: 중간 ①~④ 는 코드로 고치고 ⑤ 는 문서에만 정직하게 적고, 변이로 드러난 시험 공백 15곳을 시험으로 막는다.

### 변경 사항
- ① `scope_check.check_pull` 이미지 갈래: `verify_image_change` 가 거절하지 않아도 우리 출처 줄(`credit_lines`)이 이전 글과 달라졌으면(바뀜·생김·사라짐) ✅ 대신 **⚠️ 확인 필요(WARN)** — 한 문장과 이전 → 이후 줄(`checks.unified_diff`, 코멘트의 틸드 펜스 코드 블록)을 싣는다. 줄이 그대로이거나 둘 다 없으면 PASS(줄이 그대로 있으면 ℹ️ 로 '그 줄이 새 사진의 작가인지는 검사가 모른다'를 덧붙인다). `verify_image_change` 는 그대로다(거절 기준을 좁히지 않았다).
- ② `generator.py`: 검색·고정 목록 조회·사용 알림이 모두 `_api_request` 로 요청을 만들고 키는 `add_unredirected_header` 로만 싣는다(전에는 검색과 사용 알림이 일반 머리글이라 리다이렉트를 따라갔다). `_record_photo` 는 `links.download_location` 을 `safe_download_url` 로 검사해 값이 있는데 어긋나면 그 사진을 쓰지 않고(기록·낡은 값 모두 지움, 고정 문구 한 줄) 값이 없으면 사진은 쓰되 알림 호출만 없다. `trigger_download` 는 부르기 직전 한 번 더 검사한다. 걸린 사진 수는 반복문이 모아 로그 한 줄로 묶어 내고, `_record_photo` 를 집계 없이 직접 부르면 걸린 자리에서 같은 줄을 낸다. 새 코드의 변수·칸 이름은 `ping` 이다(`test_batch2_integration` 이 생성기에 'notify' 낱말이 없는지 본다).
- ③ `_record_photo`: 다시 만든 사진 주소를 `photo_url_ok` 로 검사한다(어긋나면 쓰지 않고 개수만 로그 한 줄). 검사 차례는 주소 만들기 → 주소 → 알림 주소 → 작가 → 기록. `fetch_pool_photo` 의 같은 검사는 `_record_photo` 하나로 합쳤다(동작 같음).
- ④ `POOL_LOOKUP_MAX_TOTAL = 6`: 한 `pick_images` 호출에서 고정 목록 조회를 부른 총 횟수(성공·실패·이미지 확인 실패·이미 쓴 사진 포함, 이미 쓴 고정 주소를 조회 없이 건너뛴 것은 제외)에 상한. 닿으면 경고 한 줄. 연속 실패 3회 규칙은 그대로. 검증자 재현 H6 은 32번 → 6번.
- ⑤ 문서만: 키가 막히면 새 글이 멈추고 그 슬롯이 열려 있는 동안 매시 17·47분 정기 실행마다 뉴스 수집·Gemini 호출 뒤 사진에서 멈추는 일이 되풀이된다(하루 최대 약 30번 헛호출, 요약에는 사진 문제라는 말이 없음). 코드·워크플로·요약은 바꾸지 않았다(T3) — '사진 실패 때 재시도 간격을 늘릴지'는 운영자가 정할 일.
- 시험: 새 파일 `tests/test_unsplash_credit_fix.py`(15)·`tests/test_chance_credit_fix.py`(53)·`tests/test_edits_credit_fix.py`(26 — 실제 git·명령줄 시나리오 3개 포함), `tests/test_chance_credit.py` 에 처음부터 끝까지 흐름 2개. 기존 시험은 기대값·준비 단계만 고쳤다(약하게 만든 단정 없음): `test_edits_credit` 의 PR 범위 검사 시험은 '정상 교체 → PASS' 를 'WARN + 이전·이후 줄이 코멘트에 보인다'로 바꿨고(독립 검증 ① 그대로의 기대값 변경), `test_edits_logging`·`test_gemini_call_log` 의 가짜 Unsplash 응답은 사용 알림 주소를 실제 모양(`/photos/<id>/download` 의 id 5자 이상)으로 고쳤으며(전의 `photos/x/download`·`/d` 는 새 검사에 걸려 그 사진을 못 쓴다 — 뒤의 것은 전체 시험을 돌려 보고서야 알았다), 도우미 `chance_credit_helpers.FakeApi` 는 요청 객체와 기록 순서(단정이 터지기 전에 기록)를 더했다.
- 문서: `docs/ARCHITECTURE.md` §4-8(검사 차례·키가 가는 길·조회 총 상한·이름 칸 평문·틱마다 재시도·남은 한계)·`docs/SECURITY_GUARDRAILS.md` G-C7·`docs/ISSUE_EDITS.md`·`docs/ACTIONS_GUIDE.md`·`HANDLER.md`·`인수인계/작업내용.md`·이 항목. 문서 시험(`DocsFixTest`)이 새 문장을 지킨다.

### 검증 증거
- 검증자가 남긴 재현 스크립트를 같은 방법으로 다시 돌렸다: `inj_integ.py` H3(urls.raw 악성 18건: 'HEAD 가 무엇이나 통과' 가정에서도 오염 0 — 16건 막힘·2건은 깨끗한 정규형으로 통과)·H4(download_location 악성 6건 모두 막힘)·H6(조회 32 → 6), `redirect_old_paths.py`(검색·사용 알림·조회 세 곳 모두 낯선 호스트로 키가 안 따라감), `verify_table.py` V05·V06·V07·V09·V31 은 모두 WARN(V08 은 다른 검사가 FAIL)이고 ✅ 는 0.
- 변이 점검(최종 코드 a436a2a): 고친 코드(생성기 51·PR 범위 검사 18·공용 모듈 20·이슈 수정 5)의 94곳 모두 시험이 깨졌고, 동등한 대조 3곳은 살아남아 하니스가 '모두 잡힘'으로 오판하지 않음을 확인했다(변이는 새 검사 한 줄 삭제·상수 완화·차례 바꿈·키를 주소나 로그에 싣기 등). 검증자가 찾은 시험 공백 15곳(M006·M008·M019·M020·M025·M072·M083·M107·M112·M116·M119·M126·M128·M129·M130)은 같은 변이로 모두 시험이 깨진다. 변이 도구는 작업 폴더를 복사한 폴더에서만 돌렸고 핵심 시험 10개 모듈로 판정했다.
- 새 시험이 옛 코드를 잡는다: 새 3개 파일 94개 가운데 41개는 e4dd829 의 생성기·PR 검사 코드에서 실패하고(지적 ①~④·키 길), 나머지 53개는 옛 코드도 맞았던 곳(시험 공백 15곳·공용 모듈 경계)을 지킨다.
- coverage(파이썬 3.12, branch): e4dd829 대비 바뀐 실행문(생성기 51·PR 범위 검사 19)이 모두 실행됐고 안 가 본 가지는 0.
- 시험·검증기 결과: 바뀐 모듈 시험 15개 파일 3.10 `Ran 1018 tests … OK`·3.12 `Ran 1018 tests … OK`. 전체 시험(3.10 가상환경, 모듈 81개 4그룹, 커밋 a436a2a): 1090+1177+1132+1352 = 4751개 전부 통과(skip 5) — Bash 도구로 돌려 bash 가 있어 `test_manual_run_defaults` 5개도 통과했다(bash 가 없는 환경에서는 그 5개가 실패한다). 처음 전체 시험(0419665)은 바뀐 모듈 시험에 없던 실패 둘을 잡아 고쳤다(생성기에 'notify' 낱말이 들어가면 안 되는 `test_batch2_integration`, 가짜 알림 주소 모양의 `test_gemini_call_log`). 환경 변주(해시 씨드 2종·`PYTHONIOENCODING=ascii`·`-X utf8` 없음·`-W error`, 3.10·3.12)에서 새 시험이 통과한다. `python scripts/validate_repo.py --root . --base origin/main` 오류 0건·경고 2건(기존 문서의 이중 중괄호). 이 줄을 채우느라 바뀐 것은 이 항목뿐이다.

### 다음 AI에게 남기는 주의사항
- 작가 이름 칸은 외부 글이다. 이스케이프·길이 제한은 링크·코드 주입을 막을 뿐 '이름이 진짜'라는 증명이 아니므로, 출처 줄이 달라진 이미지 PR 은 사람이 읽는다(⚠️). 이 검사를 ✅ 로 되돌리지 않는다.
- 키(`UNSPLASH_ACCESS_KEY`)가 가는 Unsplash 요청을 새로 만들 때는 `generator._api_request` 를 쓰고(리다이렉트가 키를 복사하지 않는다), 응답이 알려 준 주소는 호스트·경로 검사를 통과한 것만 부른다.
- 주소만 바꾸고 옛 출처 줄을 그대로 둔 PR 은 ✅ 이다(줄이 새 사진의 것인지는 검사가 모른다 — ℹ️ 한 줄만 붙는다).

### 남은 이슈 / 확인할 점
- 키가 막혔을 때 새 글의 재시도 간격을 늘릴지(운영자 결정, 위 ⑤).
- 검증자가 '낮음'으로 적은 것은 코드를 바꾸지 않고 `docs/ARCHITECTURE.md` §4-8 '남은 한계'에 적었다: 코드 펜스 안 이미지 줄 뒤의 출처 줄·정확히 같지 않은 흉내 줄·`ixid` 허용 문자 밖의 값·작가 이름의 `$$` 수식·파이썬 3.10/3.12 유니코드 표 차이·조회 응답 리다이렉트와 느린 응답.
- 실제 Unsplash·실제 Jekyll 빌드·GitHub Actions 는 여전히 한 번도 돌려 보지 못했다(위 U3 항목의 '실행하지 못한 것' 그대로).

## [2026-11-04] Claude – Unsplash 사진 주소의 ixid 유지와 Chance 글의 작가·Unsplash 출처 줄 (U3, T2 — 코드·시험·문서)

**작업자**: Claude (U3 구현자). 이 항목을 쓴 시점은 독립 검증 전이고, 1차 검증과 수정 라운드는 바로 위 항목이다.
**대상**: 공통 — `generator.py`·`pipeline/unsplash_credit.py`(새)·`pipeline/main_image.py`·`pipeline/edits/{ops,checks,runner}.py`·시험·문서. 광고 표면(`index.html`·`_layouts/`·`_includes/`·`_config.yml`·`privacy.md`·`about.md`·`contact.md`·`robots.txt`)·워크플로·`pipeline/blogs.json`·시크릿·`_posts/` 기존 글·`history.json` 구조·`pipeline/publishers/issue_package.py` 는 바꾸지 않았다.
**등급**: T2 — 외부 응답을 글에 넣는 생성 엔진 수정(독립 검증 필요). 운영자가 2026-11-03 R-085 에서 U3 '수정안을 만든다'를 승인했다(병합 승인은 병합 부탁 때 따로).
**목적**: Unsplash API 지침(2026-11-03 원문 확인)의 ① 사진 주소의 `ixid` 유지 ② 작가·Unsplash 출처 표시(utm 링크)를 Chance 에 적용하고 Blogger 의 `ixid` 도 고친다.

### 변경 사항
- `pipeline/unsplash_credit.py`(새, 표준 라이브러리만·입출력 없음): `ixid` 검사(영숫자·`_-=` 1~200자·정확히 하나 — 틀리면 빼고 계속)·`with_ixid`, 작가 이름 정리(보이지 않는 문자·제어 문자·Liquid 중괄호 제거, 80자)·프로필 주소 검사(https·정확히 `unsplash.com`·`/@사용자`)·출처 줄(`credit_markdown`, 마크다운 특수문자 이스케이프)·우리 줄 알아보기·지우기·넣기(`is_credit_line` 은 이름 칸을 풀어 `credit_markdown` 으로 다시 쓴 줄과 글자까지 같은 줄만 '우리 줄'로 본다 — 틀만 닮고 이름에 이스케이프되지 않은 마크다운·HTML·보이지 않는 문자가 든 줄은 우리 줄이 아니라 사후 검증도 통과하지 못한다. `CREDIT_MARKER` 꼬리, 멱등, 모델이 흉내 낸 우리 줄은 지움)·`Credited`(주소+출처 줄을 함께 돌려주는 문자열).
- `generator.py`: `build_image_url` 이 `ixid` 를 남기고, `search_unsplash` 가 작가 출처를 기록부 `_credits` 에 적으며(`_record_photo`), `pick_images` 는 출처를 모르는 사진을 쓰지 않는다. 고정 목록(`IMAGE_POOL`) 대체는 `fetch_pool_photo`(사진 조회 `GET /photos/photo-<번호>`, 연달아 3번 실패하면 중단)로 `ixid`·작가·사용 알림 주소를 받아야 쓴다. `validate_post_data` 가 이미지 줄 바로 다음 줄에 출처 줄을 넣고, `apply_image`(이미지 교체)가 옛 줄을 새 줄로 바꾸며, `_description_from_markdown` 이 출처 줄을 설명에서 뺀다.
- `pipeline/edits`: `ops.apply_image(…, credit)`·`op_image`(선택기가 돌려준 `Credited` 의 출처 줄 사용)·`runner.default_image_picker`(주소와 함께 출처 줄)·`checks.verify_image_change`(**허용 범위를 넓힘**: 우리 모양의 출처 줄 교체만 비교에서 빼고, 새 글에 그런 줄이 있다면 하나뿐이고 새 이미지 줄 바로 다음이어야 한다). 허용 주소 형식(`checks.image_url_problem`)은 고치지 않았다 — 실제 `ixid` 값(`?ixid=…&auto=format…`·`%3D`)을 받는 것을 시험으로 확인.
- `pipeline/main_image.py`: `normalize_image_url` 이 같은 규칙으로 `ixid` 를 남긴다(`build_block`·출처 줄·`download_location` 호출은 그대로).
- 시험: 새 파일 `tests/test_unsplash_credit.py`·`test_chance_credit.py`·`test_edits_credit.py`·`chance_credit_helpers.py`. 기존 시험은 기대값만 맞췄다(Blogger `ixid` 기대값 3건, 이슈 수정 로그 시험의 가짜 응답에 작가 칸 추가, 키 없는 실제 실행 시험 2곳(`test_generator_drafts.run_tick`·`test_generator_front_matter.GateAndGuardTest`)의 준비 단계에 가짜 고정 목록 조회 추가) — 단정은 약하게 하지 않았다.
- 문서: `docs/ARCHITECTURE.md`(§4-7 `ixid` 유지·§4-8 새 절)·`docs/SECURITY_GUARDRAILS.md` G-C7 행·`docs/ACTIONS_GUIDE.md`(키가 막힐 때 달라진 점 등 4곳)·`HANDLER.md` 한 행·`인수인계/작업내용.md` §2 행·§5 항목.

### 검증 증거
- 바뀐 모듈의 시험 10개 파일(새 3개 + 기존 7개): 3.10 `Ran 685 tests … OK`, 3.12 `Ran 685 tests … OK`(새 3개 파일만 178개). `python scripts/validate_repo.py --root . --base origin/main` 오류 0건(경고 2건은 기존 문서의 이중 중괄호).
- 전체 시험(3.10 가상환경, 78개 모듈 4그룹, 코드·시험이 확정된 커밋 2109214 에서): 합계 4655개 중 실패 5 — 모두 `test_manual_run_defaults.WorkflowStepScriptTest`(이 PC 에 bash 가 없어 기준 main b2a1ebe 에서도 같은 5개가 실패한다, CI 에선 통과). 그룹별 1294·1344·984·1033개. 이 증거 줄을 적느라 바뀐 것은 이 항목뿐이다.
- 변이 점검 96곳(새 모듈 62·생성기 26·이슈 수정 7·Blogger 1) 중 94곳을 잡았고, 생존 2곳은 모두 동등하다(이중 방어: 우리 줄 꼬리 사전 필터·이슈 수정 선택기 출처 줄 모양 이중 확인). 첫 점검에서 시험 공백 1곳(키 없음일 때 조회 안 함)이 드러나 시험을 보강했고, 자체 재검토에서 우리 줄 판별이 틀만 보던 구멍(이름에 이스케이프되지 않은 HTML 이 든 줄을 사후 검증이 '출처 줄 교체'로 통과시킬 수 있었다)을 찾아 엄격하게 고쳤다(시험 6개 추가).
- `python scripts/validate_repo.py --root . --base origin/main`: 오류 0건.
- 실행하지 못한 것: 실제 Unsplash 호출(고정 목록 조회 `GET /photos/photo-<번호>` 가 되는지 포함)·실제 Jekyll 빌드(출처 줄이 이미지 아래 한 줄로 보이는지)·GitHub Actions.

### 다음 AI에게 남기는 주의사항
- 출처 줄의 '우리 모양'은 `unsplash_credit.is_credit_line` 하나가 정한다. 모양을 바꾸면 `verify_image_change`(PR 범위 검사)와 이미 올라간 글의 옛 줄 지우기가 함께 어긋나므로 모양을 바꾸는 변경은 두 곳과 시험을 같이 고친다.
- Chance 는 이제 작가 출처를 아는 사진만 쓴다. `UNSPLASH_ACCESS_KEY` 가 막히거나 한도를 넘으면 새 글이 멈추고(빨강) 예비 사진으로 대체되지 않는다(`docs/ACTIONS_GUIDE.md` 4-2 표).
- 기존 글 52편(`_posts/`, 2026-11-04 기준)은 머리말 `image:` 에 `ixid` 가 없고 출처 줄도 없다 — 되돌려 채우는 일은 작가 조회 API 호출이 필요해 운영자 결정 항목이다.

### 남은 이슈 / 확인할 점
- 홈페이지 `index.html` 의 기본 썸네일 4장(595~598행)·글 카드·모달의 대표 이미지에는 출처 표시가 없다(광고 표면 — 이번에 손대지 않음). 운영자 결정: 기본 썸네일을 Unsplash 가 아닌 단색 틀로 바꾸기 / 출처 문구 달기 / 그대로 두기.
- 첫 실제 실행에서 확인: 응답의 `ixid` 모양·고정 목록 조회 응답·글 화면의 출처 줄.

## [2026-10-30] Claude – 다른 AI 확인표(전송·수정)와 위임 시험 보완, 데스크톱 프로그램 요구서 정합·무료 AI 감시·설치/자동 업데이트 분석 문서 (T0~T1 문서)

**작업자**: Claude (구현 세션). 위임 시험은 새 AI 세션 둘(문서만 읽고 시작)이 직접 했다. 이 항목은 문서와 문서 시험만 바꾸고 코드·워크플로·광고 표면·시크릿은 바꾸지 않았다.
**대상**: 공통 — `docs/AGENT_DELEGATION.md`(§10-2 확인표·§5(나))·`docs/AGENT_RUNBOOK.md`(J1·J3·J4·J8)·`docs/SESSION_START.md` 2-1·`tests/test_agent_docs.py`(시험 2개)·새 분석 문서 3건(`docs/analysis/2026-10-30_*`).
**등급**: T0~T1 — 문서와 문서 시험. T3 승인 항목 없음.
**브랜치**: `ai/claude/delegation-and-desktop-docs`(기준 main 318afb4), 커밋 한 개 — 보관해 둔 두 브랜치(`ai/claude/ai-delegation-check`(621fed5)·`ai/claude/desktop-plan`(59c7bd6))를 새 main 위로 합쳐 낸 것(내용은 같고 기록 문서만 더했다).

### 한 일
- **다른 AI 확인표**(운영자 질문 2026-10-30: 다른 AI 가 메시지를 보낼 수 있는지·실제 요청에 대한 수정도 되는지): `docs/AGENT_DELEGATION.md` §10-2 — 주체별 되는 일 표, 시작할 때 1분 점검(`git push --dry-run` — 자격 증명이 있으면 종료 0, 없으면 128, 원격에는 아무것도 생기지 않음), 시험 B(실제 요청 수정)·A(요청 전송) 방법과 판정, 결과(B: 새 AI 가 D-86 수정을 구현해 독립 검증 통과 — 병합됨 PR #85 / A: 새 AI 가 R-027 을 직접 push, 알림 실행 success), 두 시험의 한계. §5(나) 붙여 넣기 문구에 push 점검과 `ai/claude/` 요청 브랜치 규칙을 더했다.
- **절차서 보완**(`AGENT_RUNBOOK.md`): J1(작업내용 읽는 범위·push 점검·좁은 일의 범위), J3(요청만 올리는 커밋은 문서 갱신 불필요, 성공 뒤 jobs 주석 확인), J4(upstream 설정, 문서만 바뀐 뒤 부분 재실행, 작성자 이름), J8(결함 번호 겹침 확인 명령, 같은 뜻의 목록을 여러 파일에 따로 적지 않기). `SESSION_START.md` 2-1: 작성자 설정은 '사람이 만든' 커밋 기준. 시험 2개(점검 명령·요청 브랜치 규칙·결함 번호 확인 명령이 문서에서 빠지면 실패, 변이 8개로 확인).
- **데스크톱 프로그램 요구서(`blog_publisher_claude_handoff_v0.2.0.md`, 개요 문서) 정합 분석 3건**: `desktop-publisher-reconciliation`(요구서 문장 ↔ 저장소 실제, 보안 확인 — 전체 이력 585 커밋에서 키 모양 문자열 0건, 결정 12건과 운영자 답변, 2026-10-30 오후 '무료 AI 적용 방향과 개발 범위' 정리 반영), `free-ai-monitoring`(저장소 감시에 무료 AI 를 쓸 수 있나 — 감시·알림은 AI 없이 유지, 무료 AI 는 선택 보조, GitHub Models 2026-07-30 종료), `desktop-release-update`(설치 파일·자동 업데이트 조사 — PyInstaller + Velopack + GitHub Releases 초안, 무서명 시작·서명 매니페스트). 요구서 원문은 공개 저장소에 올리지 않았다.
- **새 저장소 `chanceblog-desktop`**(운영자가 2026-10-30 직접 생성)의 병합 3건(PR #1~#3: 뼈대·오류 코드 안내·핵심 코드 가져오기, 요청 R-030·R-033·R-034)을 직접 확인했다(병합 트리가 올린 브랜치와 같고 main 푸시 검사 초록). 규칙·구조·결정의 정본은 그 저장소의 `AGENTS.md`·`docs/`이고, 이 저장소에는 작업내용 §2 행과 §5 항목으로만 기록한다.
**증거**: 전체 시험 4338개 통과(Python 3.12, 490초 — 기준 main 318afb4 의 4336개에 문서 시험 2개가 더해진 값), 검증기 오류 0건(경고 2건은 기존 LIQUID-1), actionlint 0건·pyflakes 새 경고 없음·vermin 3.10 이하·3.12 전용 f-string 0건 — `scripts/final_checks.py --base origin/main`. 독립 검증은 하지 않았다(문서·문서 시험 T0~T1 — 위임 시험 두 건은 별도 AI 가 직접 수행한 결과를 문서에 남긴 것).
**다음 AI 주의**: ① 새 저장소(`chanceblog-desktop`)의 일은 거기서 `AGENTS.md` → `docs/ARCHITECTURE.md` → `docs/DECISIONS.md` 순으로 읽고 한다. 운영자 호출·승인 요청은 이 저장소의 요청 채널(`ai/claude/**` 요청 파일)로 보낸다. ② 분석 문서는 2026-10-30 시점이다 — 새 저장소의 정본과 다르면 새 저장소가 맞다. ③ 무료 AI 조사 표의 수치는 요약 도구를 거친 것이라 인용·시행 전에 원문과 대조한다. ④ 병합 부탁은 한 번에 하나씩(같은 저장소 안에서) 보낸다.

## [2026-10-30] Claude(위임 시험 AI) – 초안 패키지 이력이 현황·감시에서 '글이 없는 블로그'로 읽히던 것 수정, 열린 초안 적체 뒤 STALE 확인 (D-86, T2)

**작업자**: Claude — 이 저장소를 처음 보는 AI 가 운영자 문구(`AGENTS.md` → 절차서 → 작업내용 순서로 읽고 `[맡길 일]` 수행)만 받고 한 **위임 시험**. 구현자라서 독립 검증은 하지 않았고, **별도 주체가 새 clone 에서 독립 검증을 했다**(통과 — 아래 증거). 이 항목은 그 수정을 병합된 새 main 위로 옮겨 다시 낸 것이다.
**대상**: 공통 — `pipeline/inbox.py`(확인 필요 모음의 블로그별 현황)·`scripts/watchdog.py`(워치독 실행 요약 표)·`pipeline/health.py`(STALE 문구)·새 시험 `tests/test_package_stats.py`·문서. 글 생성·프롬프트·게이트·레지스트리·워크플로·광고 표면·시크릿·`mode` 는 바꾸지 않았다.
**등급**: T2 — `pipeline/` 코어와 가드레일 스크립트(`scripts/watchdog.py`)의 표시·문구 변경(감시 판정 규칙·심각도는 그대로). T3 승인 항목 없음.
**요청**(`[요청]` 이슈 양식과 같은 형식의 위임 시험 과제 — 운영자의 '다른 AI 가 실제 요청에 대한 수정도 할 수 있는지 확인' 지시(2026-10-30)에 따라 AI 가 고른 것, 진행 범위 '구현·시험까지(T1·T2)'): 글을 공개하지 않고 GitHub 이슈 초안만 만드는 블로그(`mode: package`, 이력 `package_issued`)가 확인 필요 모음의 '블로그별 현황'과 워치독 실행 요약에서 마지막 글 '없음'으로 읽히는 것을 고치고, 열린 초안 이슈가 3개 이상이면 새 초안을 건너뛴 뒤 며칠 지나 감시가 '멈춤'처럼 경고하는 것이 맞는 동작인지 확인한다. 끝난 기준: (1) `package_issued` 만 있는 블로그의 현황·요약이 실제 초안 시각을 보인다 (2) 기존 Blogger·Chance 동작은 그대로 (3) 시험이 성공·실패 경로를 모두 가진다 (4) 같은 변경에서 문서(작업내용·WORKLOG)를 갱신한다.
**브랜치**: `ai/claude/d86-package-stats`(기준 main c1612f6), 커밋 한 개 — 위임 시험 AI 가 만든 `ai/trial/d86-package-stats`(39c389c, 시험 규칙으로 요청 파일·PR 없이 push)를 새 main 위로 옮겨 낸 것(기능·시험은 같고 기록 문서만 합쳤다).

### 한 일
- **원인**: '글이 나온 상태'라는 같은 집합을 세 곳에 따로 적다가 어긋났다. 감시 판정(`pipeline/health.py` `REAL_POST_STATUSES`)은 `package_issued` 를 이미 '글이 나온 날'로 셌는데, 워치독 실행 요약의 `_history_post_stats` 는 `("posted", "draft_uploaded")` 를 따로 적었고 확인 필요 모음의 `_post_kind` 는 `package_issued` 를 몰랐다. 그래서 초안 이슈가 쌓여도 현황에 '마지막 글 없음', 워치독 표에 '없음·0·정상'이 떴다(변경 전 코드에 가짜 이력 1건을 넣어 재현 — 같은 출력 안에서 감시 판정은 '정상'인데 표는 '없음'이었다).
- **현황(`pipeline/inbox.py`)**: `package_issued` 는 글이 아니라 초안·미게시라 `초안·미게시 N건` 에 세고, 공개된 글이 하나도 없는데 초안 패키지가 있으면 제목이 `<블로그>: 마지막 초안 2026-10-30 14:25 KST` 가 된다. '마지막 글'은 계속 공개된 글만 뜻한다 — 글이 하나라도 있으면 예전과 같고, Blogger 의 `draft`·`draft_uploaded` 같은 다른 초안 상태도 예전 그대로다(요청 범위 (2)).
- **워치독 표(`scripts/watchdog.py`)**: 하드코딩 집합을 `health.REAL_POST_STATUSES` 로 바꿔 한 곳을 쓴다. `mode: package` 줄의 마지막 글·최근 7일 글 수 칸에는 `(초안 이슈)` 를 붙인다(공개된 글이 아니라 초안 이슈를 만든 시각·건수). 표 머리글과 다른 줄은 그대로.
- **'열린 초안 3건 이상 → 건너뜀 → 며칠 뒤 감시가 멈춤처럼 경고' 확인 결과**: 러너(`pipeline/run.py` `_package_precheck`)는 같은 채널에 열린 `초안` 이슈(라벨 `폐기` 제외)가 3건 이상이면 Gemini 를 부르기 전에 `[SKIP] code=PACKAGE_BACKLOG` 로 종료 0 하고 **이력·초안 사본·커밋을 남기지 않는다**(`tests/test_package_run.py` BacklogTest 가 못박음). 감시(`health.evaluate`)는 이력의 마지막 `package_issued`(또는 초안 폴더의 마지막 커밋)만 보므로 `max_gap_hours`(레지스트리 기본 48, 켜는 항목은 50)가 지나면 `STALE`(심각)을 낸다 → `[Watchdog]` 이슈·확인 필요 모음 action(텔레그램)·새 심각 건이라 감시 실행 빨강. 새 `tests/test_package_stats.py` `RealRunnerTest` 가 진짜 러너로 첫날 초안을 만들고 이튿날·사흗날 적체로 건너뛴 뒤 47시간엔 조용하고 49시간에 `STALE` 이 되는 것을 확인한다. **판단**: 경고가 울리는 것 자체는 맞다(새 초안이 안 나오고 운영자 손이 필요한 것은 사실). 그러나 이름·문구('발행 중단')는 원인(운영자의 발행·정리 대기, 파이프라인은 정상)과 어긋난다 — 같은 상황의 승인 흐름(`publish_flow: pr`)은 `DRAFT_WAITING`(경고)로 바꾸는데 package 에는 그 구분이 없다. **고친 것**: `STALE` 문구에만 원인 후보와 푸는 법을 덧붙였다(`PACKAGE_STALE_HINT` — 확인 필요 모음 항목의 220자 안에 들어간다). **고치지 않은 것**: 분류·심각도. 적체를 알림 없는 경고로 낮출지(조용함) 즉시 알릴지(행동 유도)는 운영자 알림 정책이고, 구현하려면 워치독이 열린 `초안` 이슈 수를 읽어야 해(`IssuePackagePublisher.count_open_drafts` 재사용 가능) 범위가 커진다. D-86 ② '완화'로 남겼다.
- 시험 `tests/test_package_stats.py` 31개: 현황(성공: 시각·건수·정렬 무관·날짜만 기록, 실패: 실패·건너뜀·깨진 항목만이면 여전히 '없음', 글이 있으면 불변, 다른 초안 상태 불변), 워치독 표·집계(집합이 `REAL_POST_STATUSES` 와 같은지 모든 알려진 상태로 확인, 기존 줄 불변), `collect()` 통과, STALE 문구(두 채널만·정확히 옛 문구 유지·개수가 러너 상한과 같음·다른 코드에는 안 붙음), **진짜 러너가 쓴 이력으로 두 화면 확인**(생산자-소비자 계약)과 적체→STALE→해소 시간표.
- 문서: 결함 대장 D-86·관측 체크리스트 한 줄, ARCHITECTURE §4-2·§7-B-2·이력 상태 줄, ACTIONS_GUIDE 6-5·6-12·3-19, OPS_INBOX 현황 행, 절차서 J6 3, 작업내용(§2 행·§5)·이 항목.
**증거**: 전체 시험 4336개 통과(504초(약 8분), Python 3.12 — 기준 main c1612f6 의 4305개에 새 시험 `tests/test_package_stats.py` 31개가 더해진 값), 검증기 오류 0건(경고 2건은 이번 변경과 무관한 기존 LIQUID-1), actionlint 0건·pyflakes 새 경고 없음·vermin 3.10 이하·3.12 전용 f-string 0건 — 모두 `scripts/final_checks.py --base origin/main` 한 번에 돌린 결과(통과, 종료 코드 0). 작성자 변이 20개(현황 분류·집합 복원·표시 위치·STALE 문구 대상·개수·심각도·정지 블로그 등)를 일부러 만들어 새 시험이 모두 실패로 잡음(독립 검증이 아니라 작성자 자체 확인). 기존 블로그 동작 불변: 같은 가짜 이력 3,000건(상태 10종·시각 6모양·깨진 항목 포함)을 변경 전 main 코드와 바뀐 코드에 넣어 Chance·Blogger 영문·한글의 현황 제목·세부, 워치독 `(건수, 마지막 글)`·표 줄, 감시 판정(코드·심각도·문구) 약 2,200건의 차이가 0건이고(`package_issued` 가 없는 입력), 이 저장소의 실제 이력 파일 3개로 `watchdog.collect`·현황을 돌린 출력도 바이트 단위로 같다. 달라진 것은 `mode: package` 줄(표시 칸·STALE 문구)과 `package_issued` 가 든 입력뿐이다. 독립 검증(별도 주체·새 clone, 절차서 J4 5)은 원래 브랜치 `ai/trial/d86-package-stats`(39c389c) 기준으로 통과했다 — 이 항목은 그 수정을 병합된 main 위로 옮겨 낸 것이라 코드·시험은 같다.
**다음 AI 주의**: ① 독립 검증은 끝났다(위 증거). 코드 위치(`pipeline/inbox.py` `_post_kind`·`blog_stats`·`stats_items`, `scripts/watchdog.py` `_history_post_stats`·`render_summary`, `pipeline/health.py` `PACKAGE_STALE_HINT`). ② R-025(티스토리 포함, 병합하지 않음)의 D-86 행은 이 변경의 한 행으로 합쳐졌다(보관 브랜치 `ai/claude/tistory-naver` 에는 옛 행이 남아 있다). ③ 확인 필요 모음은 Blogger `draft_uploaded` 를 아직 '마지막 글 없음'으로 보이는데 워치독 표는 같은 항목을 글로 센다 — 두 화면의 기준이 다르다(요청 범위 밖이라 안 바꿈. 이 저장소의 실제 이력으로 `Blogger (kcyoon): 마지막 글 없음` 을 확인). ④ 네이버 첫 정기 실행(병합 뒤 15:20 KST 쯤)에서 두 화면 표시를 읽는다(관측 체크리스트 마지막 줄).

## [2026-10-30] Claude – 네이버 초안 패키지 연결(티스토리는 제외·격리): 프로필·프롬프트·레지스트리 항목·exclude (T3, 운영자 승인 R-024·이슈 #82, 결정 1)

**작업자**: Claude (구현 세션; 독립 검증은 별도 주체)
**대상**: 공통 — 프로필 1·프롬프트 1·레지스트리 항목 1(`pipeline/blogs.json`)·빈 이력 파일 1·`_config.yml` `exclude` 1줄(광고 표면 — `Ad-Surface-Approved`)·시험·문서. 블로그 글 생성 코드·워크플로의 동작·시크릿은 바꾸지 않았다.
**등급**: T3 — 새 블로그(레지스트리 항목과 mode)·주제·어조(정책/톤)·광고 표면 파일 `_config.yml`. 운영자가 요청 R-024 의 번호 있는 6개 항목에 이슈 #82 로 `승인`(제안대로)과 주소 두 개를 줬고(2026-10-29), **2026-10-30 채팅에서 티스토리를 제외·격리하기로 결정**해(요구서 정합 결정 1) 이 변경은 승인 항목 중 네이버 분(주소·프로필·켜기·`_config.yml` exclude 중 네이버 이력 파일 한 줄)만 담는다.
**브랜치**: `ai/claude/naver-connect`(기준 main a5af962), 커밋 한 개(광고 표면 PR 이라 한 커밋 + 제목에 승인 표시) — PR #84 로 2026-10-30 11:35 KST 병합(main c1612f6, 병합 트리가 브랜치 머리 fa6c639 와 같음). 티스토리까지 담았던 첫 구현은 보관 브랜치 `ai/claude/tistory-naver`(be0b9b5, R-025)에 그대로 남긴다(병합하지 않음, 삭제하지 않음).

### 한 일
- 보관 브랜치의 변경에서 **티스토리 부분만 빼** 만들었다: 티스토리 프로필·프롬프트·이력 파일·레지스트리 항목·`_config.yml` exclude 줄·시험(`tests/test_profiles_tistory_naver.py` → 네이버만 남겨 `tests/test_profiles_naver.py`)을 빼고, 실제 레지스트리의 키 목록·mode 를 못 박은 시험·문서 표를 네이버 하나 기준으로 고쳤다(단언을 줄이지 않고 값만 맞췄다). main 에 있던 시험 이름 `test_the_real_registry_has_no_package_blog_yet` 는 사실에 맞게 `test_the_real_registry_has_exactly_the_naver_package_blog` 로 바꾸고 이를 가리키는 문서(ARCHITECTURE §7-B-2 3-1 행)와 `tests/test_package_docs.py` 를 함께 고쳤다. 새로 시험이 실제 레지스트리에 티스토리가 없고 티스토리 매트릭스가 0개임을 못 박는다.
- 프로필·프롬프트·레지스트리 항목·이력 파일은 보관 브랜치에서 이미 독립 검증을 받은 것과 같다(`naver_life_tips_ko` 는 `_doc` 한 문장에서 티스토리 언급만 뺐고, 프롬프트는 다른 블로그 비교표에서 티스토리 칸과 한 문장의 티스토리 언급만 뺐다). 시드 36개·가드레일은 기준 프로필(`blogger_ai_tools_ko`)과 한 글자도 다르지 않다.
- 티스토리 쪽 일반 코드(`platform: tistory` 검증, 이슈 라벨 `채널:티스토리`)와 워크플로 `tistory.yml` 은 쓰지 않는 채로 남겼다(레지스트리에 블로그가 없어 정기 실행이 '대상 0개'로 초록). 되살릴 때는 보관 브랜치에서 가져온다.
- 문서: `docs/ARCHITECTURE.md`(§1·§7-B-2)·`docs/ACTIONS_GUIDE.md`(네이버 줄)·`HANDLER.md`·`docs/REQUEST_BRIEFING.md`(블로그 표 ④·티스토리 제외·검증기 BRIEF-1)·`docs/DEFECT_REGISTER.md`(관측 체크리스트 한 행)·워크플로 주석의 '레지스트리에 항목이 없다' 문장과 작업내용.md.
- 연습 실행(`python -m pipeline.run --blog naver_life_tips --dry-run`, 스텁 모델)은 보관 브랜치에서 이미 확인했고(시드 선정 → 게이트 통과 → 이슈 제목·라벨·본문 크기, 저장·GitHub 호출 없음) 이 변경의 네이버 파일은 같다.
- 감시: 켜진 package 채널도 워치독 대상이라 병합 직후~첫 정기 실행 전에는 NO_ACTIVITY(경고) 이슈가 생길 수 있다 — 확인 필요 모음의 '확인'(check) 등급이라 텔레그램 '해야 할 일'로 가지 않고 첫 초안 뒤 자동으로 닫힌다. 확인 필요 모음의 '블로그 현황'이 `package_issued` 를 몰라 '마지막 글 없음'으로 보이는 표시 문제는 새 AI 가 고친 별도 브랜치(`ai/trial/d86-package-stats`, 독립 검증 통과)로 다음 병합 부탁이 된다.
**증거**: 전체 시험 4305개 통과(Python 3.12, 511초 — 기준 main 의 4272개에 새 시험 33개가 더해진 값), 검증기 오류 0건(경고 2건은 기존 LIQUID-1), actionlint 0건·pyflakes 새 경고 없음·vermin 3.10 이하(최소 3.8)·3.12 전용 f-string 0건(`scripts/final_checks.py --base origin/main` 한 번, 통과·종료 코드 0) — `scripts/final_checks.py --base origin/main`. 독립 검증: 별도 검증자(새 clone·읽기 전용)가 전체 시험·`final_checks.py`·변이 39개·연습 실행(네트워크 차단)·보안 스캔을 했고 판정은 '조건부 병합 가능'(높음 0·중간 3·낮음 다수)이었다. 지적은 모두 반영했다: 병합되면 틀려지는 문서 3곳(ACTIONS_GUIDE 3-19·REQUEST_BRIEFING 8-3 표·ARCHITECTURE 켜기 전에 연결할 것)과 '2026-10-29 부터' 날짜 표현·낡은 문장을 고쳤고, 변이로 드러난 시험 구멍(이력 파일이 배열인지·문서의 한국 시각)을 시험으로 막았으며, 승인 주제와 구현 주제의 차이를 R-029 에 밝혔다.
**다음 AI 주의**: ① 병합 뒤 첫 15:20 KST 정기 실행(GitHub 가 늦출 수 있음)에서 `[초안][네이버]` 이슈가 만들어졌는지, 이슈의 복사 상자·표·체크리스트가 보이는지, `naver_history.json` 에 `package_issued` 가 쌓이는지 본다. ② 운영자의 비공개 시험 글 결과(태그·붙여넣기 서식·이미지 업로드)를 받으면 프롬프트·체크리스트를 고친다. ③ 로그인·세션·쿠키 자동화와 계정 정보 저장은 만들지 않는다(승인 D4·G-S7, 이슈 #83 판단 R-026). ④ 티스토리를 되살리거나 네이버 블로그 B 를 더하는 PR 은 `tests/test_run.py::make_root` 와 실제 레지스트리를 못 박은 시험들(`tests/test_package_registry.py` 의 `REAL_PACKAGE_BLOGS` 등)을 같이 고친다. ⑤ 병합 부탁 순서: 이 PR(R-029) → 현황 표시 수정(D-86, `ai/trial/d86-package-stats`) → 문서 묶음.

---

## [2026-10-29] Claude – 일 위임 설계 병합 확인과 '새 AI 읽기 전용 시험' 지적 반영 (T0~T1, 문서·도구 설명·시험)

**작업자**: Claude (구현·확인 세션; 시험은 이 저장소를 모르는 별도 에이전트가 수행)
**대상**: 공통 — 문서(절차서·위임 설계·`HANDLER.md`·`AGENTS.md` 규칙 5 표기·요청함 README)와 `scripts/github_status.py` 설명 줄·시험 5개. 광고 표면·`mode`·워크플로·시크릿·모델·글 생성은 바꾸지 않았다.
**등급**: T0~T1(문서·도구 설명·시험). 규칙 자체는 바꾸지 않았다 — `AGENTS.md` 규칙 5 의 괄호는 같은 문서 §4 에 이미 있는 운영자 지시(2026-10-28 '임시 브랜치·임시 PR 은 AI 가 정리')를 가리키기만 한다.
**브랜치**: `ai/claude/delegation-followup`(기준 main 22c6777)

### 한 일
- **병합 확인(PR #77, 2026-10-29 17:19)**: 병합 커밋 main 22c6777 의 트리가 브랜치 머리 12c5097 과 같고(`git diff` 0줄) main 푸시 검사 3종(`[공통] 사이트 자동 배포`·`[공통] 이슈 양식 페이지 목록 갱신`·`[공통] 저장소 규칙·테스트 자동 검사`)이 모두 성공했다. 운영자는 16:40 에 R-021 에 `승인`·선택 A 로 답했다(이슈 #78, 메모 비움 → D1 '안 보임'·D2 '없음'·진행 보고 A 가 기본값으로 적용).
- **새 AI 읽기 전용 시험**: 별도 에이전트에게 '다른 AI 인 척, 이 저장소를 모르고 `AGENTS.md` 를 읽고 시작하라는 한 줄 지시만 받았다'고 가정하게 하고, 깨끗한 읽기 전용 복제본(push 주소를 막음)에서 J1·J6·J7 과 J3 의 번호 계산(전송 없이), 12가지 일의 위임 가능성 판단을 시켰다. 규칙: 쓰기·전송·로그인 금지, 공개 REST 12회 이내, 도구 호출 약 30회. 결과: **막힘 0건**(J1·J6·J7·번호 계산 모두 수행), 도구 호출 27회, 읽기 한도 12회. 걸린 곳 12가지는 결함 대장 D-85 에 정리하고 아래처럼 고쳤다. 시험이 말한 사실은 소스·데이터로 대조해 맞는 것만 반영했다(호출 수·칸 이름·상한 값).
- 절차서: Windows 한글 깨짐(`-X utf8`)·명령별 호출 수 표(§7)·접수 기록 위치와 봇이 만든 이슈 조회(J1)·PowerShell 번호 조회와 push 직전 재확인(J3)·Chance 이력 칸 이름과 `git show origin/main:` 로 읽기(J6)·판정표 아래 읽는 법(8초 미만 단계는 숨김, `◀ 긴 단계` 의 뜻, 모든 job 의 Node.js·ubuntu 공지 주석 무시, Chance 는 17초 안팎이 정상, 정기 실행 지연)·하루 상한 위치(J7)·J10 방법과 한계·§2 의 5 삭제 규칙의 예외 범위·§3 '읽기 전용인 일'.
- 위임 설계: 다른 AI 시작 문구를 PR 대신 push 만 하도록 고침, push 자격 증명이 없는 AI 가 맡을 수 있는 일, §8·§9 의 운영자 답 반영, §10 의 첫 확인 결과. `HANDLER.md` §0 의 낡은 ⏳(Blogger 실게시 미완료·텔레그램·요청함 한 번도 못 함)를 실제 상태로 고치고 '현황의 기준은 작업내용.md' 를 적었다. 요청함 README 의 번호 조회는 `ai/*` 전체로.
- 도구: `github_status.py` 설명에 명령별 호출 수(`status` 4·`main`/`pr`/`issue` 2·`runs`/`issues` 1·`jobs` 1+job 수·`limit` 0)와 `--creator` 의 `[bot]` 허용 안내. 시험 5개(`RequestCountTest`)가 설명·절차서의 숫자가 실제 요청 수와 같은지 못박는다(옵션 형태 `runs --workflow`·`issues --creator` 의 호출 수, docstring 줄마다 자기 숫자, 절차서의 다른 숫자 문장까지).
- 시험 중 알게 된 것(기록): 공개 REST 의 담당자 후보는 소유자 한 명(Copilot 이 안 보임 — 비로그인 조회라 약한 근거), 원격에 `backup/issue-template-$TS`(2026-10-18 운영자 커밋 51defed, 변수 미확장 이름)가 있다(삭제는 승인 사항이라 그대로), 영문 정기 11:00 틱은 6시간 14분 늦게 시작해 하루 상한으로 건너뛰었고 한글 12:30 틱은 17시 40분에도 시작하지 않았다(GitHub 예약 지연 — D-59 와 같은 종류, 내일도 늦을 수 있다). 이슈 #65 는 R-008 이 이미 답한 것으로 확인했다(요청 파일 제목에 `이슈 #65`).
- **병합 확인(PR #79, 2026-10-29 19:19)**: 병합 커밋 main 19434bb 의 트리가 브랜치 머리 10b4adf 와 같고(`git diff` 0줄) main 푸시 검사 3종(사이트 자동 배포·이슈 양식 목록 갱신·저장소 규칙·테스트 검사)이 모두 성공했다. 이어 운영자가 이슈 #80('현재 진행상황 보고해줘', 긴급도 급함)을 올려 R-023(info)으로 답했다. 관측: 20:25 현재 Chance 정기 실행이 17:31 이후 시작하지 않아 오늘 18시 글이 없다(GitHub 예약 지연).
**증거**: 전체 시험 4272개 통과(약 8분 — 기준 main 22c6777 의 4267개에 호출 수 시험 5개가 더해진 값, Python 3.12), 검증기 오류 0건(경고 2건은 기존 LIQUID-1), actionlint 0건·pyflakes 새 경고 없음·vermin 3.10 이하(최소 3.7)·3.12 전용 f-string 0건 — 모두 독립 검토 반영까지 끝난 최종 작업 트리에서 `scripts/final_checks.py` 한 번(통과, 종료 코드 0). 시험 보강의 변이 확인: 호출 수를 틀리게 적거나(docstring 숫자 바꿈·절차서 숫자 바꿈) 코드가 요청을 하나 더 하게 바꾼 변이 11개를 만들어 모두 시험이 잡았고(원본만 통과), 독립 검토 때 살아남았던 것 — 옵션 형태 `runs --workflow`·`issues --creator` 에 요청 추가, docstring 줄 간 숫자 맞바꿈, 절차서의 다른 숫자 문장 — 이 이제 잡힌다. 시험으로 못박지 않은 것: 자유 서술 문구(utf8 안내·PowerShell 블록·`[bot]` 안내·하루 상한 값). 독립 검토(별도 에이전트가 깨끗한 복제본에서 커밋 4090181 을 읽기 전용으로 — 도구 54회·약 27분): **조건부 병합 가능**. 거짓이거나 위험한 문장(높음)은 없었고 호출 수·칸 이름·상한 값·병합 시각·D-85 의 12가지가 실제와 맞았으며, 권한 면에서 새 문구는 `AGENTS.md` §4 의 운영자 지시보다 좁았다. 지적 11건(중간 5·낮음 6)은 모두 같은 커밋에 반영했다 — 읽기 전용 문단의 모순(결과 기록은 쓰기라 push 되는 세션 몫, `git pull` 대신 fetch 를 써도 되는 범위)·J3 번호 조회가 `main` 을 안 훑던 구멍(병합한 브랜치를 지우면 번호가 겹침)과 PowerShell 의 fetch 누락·push 문법·삭제 예외 문구가 넓게 읽히던 곳(병합 대기 PR 의 브랜치 제외, main 에 아직 없는 요청 파일을 올린 브랜치만 보존)·`RequestCountTest` 가 변이 26개 중 11개를 놓친 것(옵션 형태 호출 수·docstring 줄별 숫자·절차서의 다른 숫자 문장까지 못박도록 시험 보강)·접수 기록 찾는 법(`grep -n '#번호'`)·HANDLER 의 승인 날짜·R 번호·낡은 Pages ⏳·'8초' 설명·J10 임시 워크플로 권한 제한·'S 가 PR 을 만든다' 문장·R-022 의 한글 정기 실행 문구. **반영분은 별도 재검증 없이 시험·검증기·`final_checks` 로만 확인했다**(작성자 자체 확인 — 정직하게 구분)
**다음 AI 주의**: ① 새 AI 시험은 '읽기'만 본 것이다 — 쓰기 일(push·요청 전송·검증 위임)은 push 자격 증명이 있는 세션형 AI 가 해야 하고, Copilot 길은 D1 이 '있음'이 되기 전에는 전제하지 않는다. ② J10(사이트 변경 검증)의 임시 워크플로는 저장소에 없어 쓸 때마다 다시 만든다(`scripts/` 로 보존하는 것이 후속 후보). ③ 내일(2026-10-30) 정기 실행 점검: 영문 11:00·한글 12:30 틱이 늦게 시작할 수 있다 — '생성 → 검증 → 게시/초안' 단계가 약 21초, 이력 `model` 이 `gemini-3.8-flash` 인지(D-83 효과), 글 맨 위 사진(`image`)을 본다.

---

## [2026-10-29] Claude – 일 위임 설계: Copilot·다른 AI·GitHub 봇이 같은 일을 하게 하기 (T2)

**작업자**: Claude (구현 세션, 독립 검증은 별도 에이전트 — 1차 '조건부 병합 가능', 지적을 반영한 뒤 재확인)
**대상**: 공통 — 문서(절차서·설계)·Copilot 지침·읽기 도구 2개·검증기 AD-1 보강과 AD-2. 광고 표면·`mode`·워크플로·시크릿·모델 목록·글 생성은 바꾸지 않았다.
**등급**: T2 — 가드레일(`scripts/validate_repo.py`·`docs/SECURITY_GUARDRAILS.md`) 강화와 Copilot 지침 확장. 검사를 **엄격하게** 하는 쪽이라 T2 다(D-82 가 'T3' 로 본 것은 squash 병합 승인을 인정해 검사를 느슨하게 하는 후보였다). 새 플랫폼·시크릿·알림 경로는 만들지 않았다 — 이번 변경에 T3 승인이 필요한 항목이 없다.
**근거(운영자 지시 2026-10-29, 채팅)**: "알람없이 조용히세션 진행해줘" · "깃허브 자체 봇이나 코파일럿으로도 업무처리가 가능하도록 설계해줘" · "지금 너가 하는 모든 작업을 다른 봇이나 깃허브 자체 코파일럿에게도 위임해서 업무처리가 가능하도록 해야돼 확인해야될 사항이 있으면 메세지 보내줘". 같은 날 이슈 #76(`[요청]`, 논의·준비까지만, 14:58): "작업 진행사항 메세지로 보내줘" → R-021 의 '진행 상황' 절과 확인 D3 으로 답했다.
**브랜치**: `ai/claude/agent-delegation`(기준 main 69a77aa), 커밋 한 개

### 한 일
- 저장소에는 이미 `AGENTS.md`(AI 공통 규칙)·`CHARTER`(등급·여러 AI 협업)·`COPILOT_GUIDE`·페이지 수정용 Copilot 지침이 있었고, `[공통] 확인 필요 모음` 은 새 할 일을 텔레그램으로도 보낸다. 빠진 것은 **일 단위 절차**(세션 기억과 내 스크립트에만 있던 것)와 **개발·운영 일을 맡길 수 있는 Copilot 지침**(기존 지침은 `pipeline/`·`scripts/`·워크플로를 금지 영역으로 둠)이었다.
- `docs/AGENT_RUNBOOK.md`: 일 12가지(J1 시작·현황 읽기 ~ J12 하루 마감)의 주체·등급·절차·끝난 증거, 판정표(생성 단계 길이 등), 워크플로 17개 표, 교대 규칙, 도구 표. `docs/AGENT_DELEGATION.md`: 목표·한계·**GitHub 도구 사실표(공식 문서 2026-10-29 확인, 출처 링크)**·일×주체 표·위임 방법(Copilot·다른 AI·봇·사람)·안전 설계(검사 장치의 한계 포함)·알림 다리(N0 적용·N1 이미 있음·N2 후속 T2·N3 T3)·단계별 도입·운영자 확인(D1·D2, 기본값)·점검표·되돌리기.
- `.github/copilot-instructions.md`(3,5xx자, 코드 리뷰 한도 4,000자 이내): 수정 요청(A) 모드는 원래 규칙을 보존(광고 표면은 소유자가 양식으로 명시 요청한 경우만·승인 표시 금지)하고 '위임 작업(B)' 모드를 더했다 — 소유자가 `[요청]` 이슈에 직접 지정했을 때만, T0~T2, **고치지 않는 곳**(`.github/` 전체·`scripts/validate_repo.py`·`pipeline/blogs.json` 어느 필드든·규칙 문서·`requirements*.txt`·광고 표면·비밀), `Ad-Surface-Approved:` 금지, 자동 commit/push·예약 작업 금지, 검증·기록·'운영자 확인 필요' 규칙. 경로별 지침 `code`·`handover-docs`, 기존 `pages.instructions.md`·`COPILOT_GUIDE.md` 에 광고 표면을 Copilot 이 고칠 때의 규칙 한 줄씩.
- `scripts/github_status.py`(공개 REST 읽기: status·runs·jobs·pr·main·issues·issue·limit; 표준 라이브러리만, 외부 글은 숨은 문자를 지우고 `one_line` 으로 접어 명령 흉내 차단, 요청 주소에 들어가는 값은 fullmatch·점 구간 거부, 토큰은 선택·출력 안 함)와 `scripts/final_checks.py`(시험·검증기·actionlint·pyflakes·vermin·3.12 전용 f-string 한 번에, 건너뛴 단계는 '불완전'=종료 코드 3, 기준 커밋 없이는 검증기 단계도 '건너뜀').
- 검증기: **AD-2**(작성자나 커미터에 `Copilot` 낱말이 든 커밋의 `Ad-Surface-Approved:` 불인정, 커밋 기록은 NUL 구분 + 개수 확인) · **AD-1 보강**(D-84: 보호 경로를 기준 레지스트리와 합쳐 보고 목록에서 뺀 것도 승인 대상).
- 시험: `test_github_status.py`·`test_final_checks.py`·`test_agent_docs.py`(표류 방지: 워크플로·스크립트·Actions 이름·cron·일 번호·지침 4,000자·광고 표면 경로·A/B 규칙·알림 사실이 코드와 같은지)·`test_validate_repo.py` 의 AD 시험 12개.
- **독립 검증 1차**(별도 에이전트, 도구 102회·약 41분): 조건부 병합 가능. (2차 재검증은 아래 '2차' 줄.) 높음 3 — ① 설계·요청이 '새 알림 경로(T3)'를 전제했으나 확인 필요 모음이 이미 텔레그램으로 알림(+ 승인 대기 포함)이라 사실 오류 → N1/D2/T3 를 걷어냄 ② 절차서의 요청 번호 조회 명령이 `ai/claude/<주제>` 를 못 찾아 빈 결과(번호 겹침) → 접두사 패턴 ③ T3 우회 길: 같은 변경에서 보호 목록을 줄이면 AD-1 0건·B 모드가 `mode` 만 금지·승인 클릭이 diff 확인보다 앞섬 → AD-1 보강, B 모드 금지 목록 확대, 순서를 S 가 diff 먼저로. 중간: 검증기 파서 구분자 위조(→NUL)·수정 요청(A) 모드 약화(→복원)·`final_checks` fail-open(→불완전·건너뜀·비정상 종료 처리·f-string 미탐 보강)·PyYAML 필요(→지침에 설치 단계)·비-Claude 세션형 AI 의 알림(→`ai/claude/<도구>-<주제>`)·시험 구멍(변이 154개 중 살아남은 것 → 악성 문구 시험·작성자/커미터·문서 규칙 시험 추가). 낮음: 입력 검증·예외 종류·숨은 문자·문서 표현 다수. 모두 반영.
- **독립 검증 2차**(같은 에이전트, 범위 한정, 도구 52회·약 30분): 조건부 병합 가능 — 1차 높음 3건이 실행으로 닫혔고(번호 조회 명령이 R-021 까지, AD-1 우회 실험이 이제 오류, 위조 재시도 전부 오류, 커밋 1,001개에서도 1초) 남은 것은 ① 광고 표면 안내 모순(A6·`pages.instructions.md` 는 수정을 허용하면서 검증기는 막음 → **Copilot 은 광고 표면을 고치지 않는다**로 통일) ② `SECURITY_GUARDRAILS` AD-2 행이 코드와 다름(작성자나 커미터·NUL·개수) ③ 승인 클릭 직전 머리 커밋 재확인 + 검사 대상 `.github/` 전체 ④ B 모드 금지 목록에 `pipeline/edits/`(자동 수정 범위, `NEVER_ALLOW` 를 줄이면 T3) ⑤ 낮음: 낡은 가지의 오탐(→ 기준 레지스트리를 merge-base 시점으로), 모양이 틀린 기준 레지스트리(→ 건너뜀), 숨은 문자 범위(U+206A~206F·U+E0100~E01EF)와 `--json` 출력, 시험 구멍(이름 경계·콜론 없는 표시·`safe` 순서·429·병합 안 된 PR 상태·문서 pin) — 모두 반영하고 시험을 더했다. 3차 검증은 하지 않았다(위 증거 줄 참고).
- 개발 중 잡은 실수: 처음 `final_checks.py` 는 vermin 을 `python -m vermin` 으로 불렀는데 패키지에 `__main__` 이 없어 실행이 안 되고도 출력이 비어 '지적 없음'(가짜 통과)이 됐다 → 실행 파일로 부르고 **버전 줄을 못 읽으면 실패**로 고쳤다. `github_status.py` 의 악성 문구 시험은 job 결론·이슈 상태 같은 날것 출력 두 곳을 더 찾았다.
**증거**: 전체 시험 4267개 통과(약 7.5분, 신규 121개: `tests/test_github_status.py` 42·`tests/test_final_checks.py` 34·`tests/test_agent_docs.py` 30·`tests/test_validate_repo.py` AD 시험 15), 검증기 오류 0건(경고 2건은 이번 변경과 무관한 기존 LIQUID-1), actionlint 0건·pyflakes 새 경고 없음·vermin 3.10 이하(최소 3.7)·3.12 전용 f-string 0건 — 모두 이 변경이 만든 `scripts/final_checks.py` 로 한 번에 돌린 결과(통과, 종료 코드 0). **병합 전 자동 검사(CI)에서 Python 3.10 한 곳만 '단위 테스트'가 실패**했다(3.12 는 통과) — 원인은 `tests/test_final_checks.py` 의 `MainAndRenderTest` 2개: '모든 단계 통과 → 종료 코드 0' 을 기대했는데 f-string 단계는 3.12 미만에서 '건너뜀'(종료 코드 3)이라 3.10 에서만 어긋났다. 시험에서 그 단계를 통과로 고정하고 3.12 미만의 실제 동작(건너뜀·불완전)을 직접 못박는 시험 1개를 더했다(도구·검증기 코드는 그대로, 위 시험 개수는 이 수정 뒤 값). 이 PC 에는 3.10 이 없어 `sys.version_info` 를 3.10 으로 바꿔 흉내 낸 실행(새 시험 모듈 3개 106개 통과·5개 건너뜀, `test_validate_repo.py`·`test_operator_loop_docs.py` 통과)과 3.12 실제 실행으로 확인했고, 진짜 3.10 확인은 자동 검사에 맡긴다. 독립 검증: 별도 에이전트가 두 번 새로 검증 — **1차**(도구 102회·약 41분) 조건부 병합 가능, 높음 3·중간 6·낮음 다수(변이 154개 실험 포함); **2차**(범위 한정 재검증, 도구 52회·약 30분) 조건부 병합 가능 — 1차 높음 3건과 중간 대부분이 실제 실행으로 닫혔다고 확인(알림 사실·번호 조회 명령·AD-1 우회 실험 재현 차단·파서 위조 재시도 전부 오류·`final_checks` 불완전/건너뜀/비정상 종료·f-string 오탐 0건·악성 문구 시험이 `safe` 제거 변이 포착)하고, 남은 4가지(광고 표면 안내의 모순·AD-2 행의 규범 문서 불일치·승인 클릭 직전 머리 커밋 확인·증거 칸)와 낮음 항목(낡은 가지 오탐·모양 틀린 기준 레지스트리·숨은 문자 범위·시험 구멍·`pipeline/edits/` 금지)을 짚었다. 모두 반영했고 **2차 지적을 고친 부분(merge-base 기준 레지스트리·JSON 숨은 문자 제거·문구)은 별도 3차 검증 없이 시험으로만 확인**했다(작성자 자체 확인 — 정직하게 구분).
**다음 AI 주의**: ① Copilot 사용 가능 여부(D1)가 확인되기 전에는 Copilot 길이 '있다'고 전제하지 않는다 — 실제 흐름(지정·초안 PR·diff 확인·승인 클릭·독립 검증)은 아직 한 번도 돌려 보지 못했다. 첫 시험 일은 T0 하나로, `docs/AGENT_DELEGATION.md` §10 점검표로 본다. ② 지침 파일을 늘릴 때 4,000자(코드 리뷰 한도)를 넘기지 않는다 — 시험이 지킨다. ③ AD-2 는 작성자·커미터의 이름·이메일에 `Copilot` 낱말이 든 커밋만 에이전트로 본다 — 다른 에이전트 계정이 생기면 `_AGENT_IDENTITY_RX` 에 더한다(T2). ④ 검증기는 PR 이 가져온 파일로 돈다 — 같은 변경이 검증기·워크플로·지침을 고치면 힘을 잃으므로 위임받은 주체에게는 그 파일을 금지하고, **승인 클릭 전에 세션형 AI 가 diff 를 먼저 읽는다**. ⑤ `github_status.py` 는 Copilot 의 방화벽 안에서는 막힐 수 있다 — 그때는 내장 GitHub 도구를 쓰고 '읽지 못한 것'을 적는다. ⑥ 알림: 확인 필요 모음이 이미 텔레그램을 보낸다(승인 대기 포함, 몇 시간 늦음). 남은 공백은 초안 PR 이 '병합 안내'에서 빠지는 것(`pipeline/inbox.py` `pull_items`)과 `copilot/` 브랜치의 요청 파일 미알림 — 후속 N2(T2). ⑦ `final_checks.py` 종료 코드 3 은 '불완전'이다 — 통과로 보고하지 않는다. ⑧ 운영자가 '조용히' 를 거듭 지시했다(2026-10-26·10-29) — 선택 사항·진행 보고용 요청은 보내지 않았다. 내일 11:00·12:30 정기 실행은 그대로 읽는다.

---

## [2026-10-29] Claude – Gemini 호출 시간 상한(D-83): 한글 Blogger 수동 실행이 15분 제한으로 취소된 일의 수정 (T2)

**작업자**: Claude (구현 세션, 독립 검증은 별도 세션)
**대상**: 블로그 파이프라인의 LLM 호출(`pipeline/llm.py`) — Blogger 영문·한글, 티스토리·네이버 초안 패키지, 이슈 수정
**등급**: T2 — 호출 동작 변경(시간 상한·멈춘 모델 건너뛰기). 모델 목록·프롬프트·게이트·시크릿·워크플로·광고 표면은 바꾸지 않았다. **G-L5(비용 상한: 모델 폴백 순서 고정·재시도 횟수 상한)와의 관계**: 모델 목록·재시도 횟수·일일 상한은 그대로이고, 같은 목록 안에서 시간 상한을 넘긴 모델을 뒤로 미룰 뿐 목록 밖 모델은 쓰지 않는다. 요청 수는 대개 같거나 줄지만(멈춘 모델을 같은 실행에서 다시 부르지 않는다) 120초를 넘겨서라도 성공하던 호출은 모델을 하나 더 부르게 되어 늘 수 있다 — 하루 글 수가 적어 무료 한도에 견주면 무시할 수준이라 T3('사용량이 늘면')가 아닌 T2 로 보았고, 독립 검증도 같은 판단이다.
**근거(관측)**: 2026-10-29 12:04~12:06 운영자가 영문(#40810027173)·한글(#40810119002) Blogger 를 수동 실행했다. 영문은 약 10분 걸려 성공했고(이력의 모델이 첫 모델 `gemini-3.8-flash` 가 아니라 `gemini-3.6-flash` — 첫 모델이 붙잡혔다가 폴백한 것으로 보인다), 한글은 `The job has exceeded the maximum execution time of 15m0s`·`The operation was canceled` 로 취소돼 글도 이력도 남지 않았다. 공개 job 기록(REST `actions/runs/<번호>/jobs`)으로 읽은 작업 단계 '생성 → 검증 → 게시/초안' 길이: 정상 실행은 영문(40793530408)·한글(40793750433) 모두 21초, 문제 실행은 영문(40810027173) 636초에 성공·한글(40810119002) 902초에서 job 15분 상한으로 취소 — 호출 하나가 10분 안팎 붙잡힌 정황이고(영문 636초 ≈ 붙잡힘 약 600초 + 정상 작업 30여 초) 한글은 같은 모델에 두 번 걸렸을 가능성이 크다. 어느 호출이 멈췄는지는 단계 로그가 로그인이 없어 읽지 못하므로 **추정**이다(이력의 `generated_at` 은 실행 시작 시각이라 첫 영문 초안은 09:21:59 시작 → 09:22:20 기록 커밋으로도 같은 21초가 보인다): 호출에 시간 제한이 없어(D-66 과 같은 원인) 응답 없이 붙잡힌 호출을 끊길 때까지 기다린 것이다. 대표 사진 기능(PR #74)이 글당 LLM 호출을 1회 늘려(영어 검색어 만들기) 붙잡힘을 두 번 만날 수 있게 되자 드러났다.
**브랜치**: `ai/claude/llm-call-timeout`(기준 main 86ba048), 커밋 한 개

### 한 일
- `pipeline/llm.py`: 호출 하나마다 `CALL_TIMEOUT_SECONDS = 120` 초 상한(`_run_with_timeout`: 데몬 스레드에서 호출하고 시간 안에 안 끝나면 `CallTimeout`, 스레드는 버린다 — SDK 버전·단위에 기대지 않고 프로세스 종료를 막지 않는다). 넘으면 같은 모델을 다시 부르지 않고 바로 다음 모델로 넘어가며(일시 오류 재시도는 그대로) 멈춘 모델은 그 호출 객체의 다음 호출에서 맨 뒤로 보낸다(같은 실행의 두 번째 호출이 또 멈추지 않게). `make_gemini_llm(…, call_timeout=…)` 인자로 바꿀 수 있고 `None` 이면 예전 동작.
- 시험 `tests/test_llm_timeout.py` 15개(상한·예외 그대로 전달(`SystemExit`·`KeyboardInterrupt` 포함)·데몬 스레드·재시도 없음·멈춘 모델 뒤로 보내기·전부 멈춤·일시 오류 재시도 불변·호출 기록 반영·운영 기본값 고정·기다리는 시간이 상한 그대로). 작성자의 변이 7개는 모두 포착(M1 '같은 모델 재시도' 는 처음 생존 → 시험 추가), 독립 검증자의 변이 34개는 처음 27개 포착·7개 생존이었다 — 기본값 `None`·`1`, 대기 인자 2배·+0.5초, `Exception` 만 잡기는 시험을 더해 막았고 `model=model` 묶기 제거·중복 방지 제거는 동치라 둔다(다시 돌려 32개 포착·동치 2개만 생존). 기존 `test_gemini_call_log.py` 171개(옛 구현과 동치 대조 포함)는 그대로 통과.
- 문서: 결함 대장 D-83(해결)·D-66(Chance 엔진 쪽은 열림), ARCHITECTURE 호출 기록 절 한 줄, 작업내용(대표 사진 병합 완료·첫 실제 사진 결과·이 수정).
**증거**: 전체 시험 4146개 통과(약 8분, 깨끗한 복제본), 새 시험 `tests/test_llm_timeout.py` 15개, 변이: 작성자 7개와 독립 검증자 34개를 동치 2개(M20·M21)만 빼고 모두 시험으로 막음, 기존 `tests/test_gemini_call_log.py`(옛 구현과 동치 대조 포함) 171개 그대로 통과, 검증기 오류 0건(경고 2건은 이번 변경과 무관한 기존 LIQUID-1), actionlint 0줄·vermin(3.10 이하)·3.12 전용 f-string 검사 0건, pyflakes 새 종류의 경고 없음(시험 파일의 `_bootstrap` 미사용 한 줄은 저장소 관행). 독립 검증: 별도 에이전트가 새로 검증(도구 85회·약 35분) — **조건부 병합 가능**: 코드 결함 없음(작업 스레드 예외 전달·늦게 끝나는 스레드·섞인 실패·실제 소켓 무응답 실험으로 확인, 문서의 이력 시각·모델·PR 시각·cron·범위·보안도 저장소 기록과 일치), 지적 7건(운영 기본값을 고정하는 시험 없음·대기 인자 시험 느슨·`BaseException` 전달 시험 없음·낡은 문장·안내 문구·R-020 의 이슈 수정 누락·시간 단언 흔들림 등)은 모두 반영.
**다음 AI 주의**: ① 120초가 정상 응답을 자르지 않는지 첫 주에 본다 — 로그인 없이 읽히는 공개 job 기록(REST `actions/runs/<번호>/jobs`)의 '생성 → 검증 → 게시/초안' 단계 길이가 정상(약 21초)에서 크게 늘었는지(120초를 넘으면 호출 하나가 상한에 걸린 것), 이력의 `model` 이 첫 모델 `gemini-3.8-flash` 에서 폴백 모델로 바뀌었는지, 실행 요약의 `Gemini 호출: N회(실패 K회)` 를 본다(`CallTimeout` 문구는 단계 로그의 `[GEMINI] … detail=CallTimeout` 줄과 모든 모델이 멈췄을 때의 이력 `reasons` 에만 남고, 단계 로그는 로그인이 있어야 읽힌다). 글 생성이 상한에 자주 걸리면 상수를 키운다(한 곳). ② 이 수정은 `pipeline/` 경로뿐이다. Chance(`generator.py`)의 `get_client()` 는 여전히 시간 제한이 없다(D-66, 열림). ③ 같은 모델이 계속 붙잡히면 폴백 모델로 글은 나오지만 느려진다 — Gemini 쪽 상태를 의심한다. ④ 한글 사진 첫 확인은 이 수정 뒤 정기 실행이나 수동 실행에서 한다(한글 수동 실행은 취소됐다).

---

## [2026-10-29] Claude – PR #72(Blogger 한글·영문 켜기) 병합 확인과 첫 글 2편(수동 실행) 결과

**작업자**: Claude
**대상**: Blogger 영문(`blogger_macat`)·한글(`blogger_kcyoon`) — 운영 관측(코드·설정 변경 없음, 문서만)
**병합**: 운영자가 이슈 #73(`[요청]` "블로거 첫글 발행 먼저 확인 해볼수 있도록 진행해주고 두번째 글부터는 기존 발행 예정 시간대로", 진행 범위 '논의·준비까지만')보다 먼저, R-014 의 안내대로 저장소 첫 화면 배너로 PR #72 를 만들어 **27초 만에** squash 병합했다(2026-10-29 08:21:40 KST, main c26d0ea, 제목 `feat: Blogger 초안함 켜기 Ad-Surface-Approved: 이슈 #70·#71 [대상: Blogger] (#72)`). 병합 직후 main 푸시의 `[공통] 저장소 규칙·테스트 자동 검사`·`[공통] 사이트 자동 배포`·`[공통] 이슈 양식 페이지 목록 갱신`이 모두 초록이었다 — **승인 표시가 squash 제목에 남아 AD-1 이 통과**했다(D-82 대책이 실제로 통했다). `mode` 는 두 Blogger 모두 `draft`, 한글 이력 파일 `blogger_ko_history.json` 등은 사이트에서 404 였다.
**운영자 요청 #73 에 대한 답**: AI 는 Actions 의 Run workflow 버튼을 누를 수 없어 R-016(`run`)으로 수동 실행 순서(연습 실행 체크 해제·글을 어디까지=`draft` 그대로·주제 비움)를 보냈고, 운영자가 두 워크플로를 실행했다. 하루 1편 상한(`DAILY_CAP`)이 오늘 정기 실행을 건너뛰게 하고 내일부터 평소 시각(영문 11:00·한글 12:30 KST)에 두 번째 글이 올라간다.
**첫 글 결과**: 영문 — 실행 #40793530408(수동, 09:21 KST, 성공): 이력 `draft_uploaded`, 제목 `How to Build a Grocery List Without Overthinking`(주제 시드 'How to build a simple grocery list without overthinking'), 라벨 3개, 소제목 4개·목록 1개·질문으로 끝맺음·AI 고지문 붙음. 한글 — 실행 #40793750433(수동, 09:23 KST, 성공): 이력 `draft_uploaded`, 모델 gemini-3.8-flash, 제목 `캘린더 알림을 정리해 일정이 겹치지 않게 돕는 설정 순서 4가지`, 소제목 4개·'오늘 해 볼 것' 목록·질문 하나·AI 고지문 붙음. 두 본문을 AI 가 읽었다: 의료·치료 주장·지어낸 개인 경험·수치·후기·링크·이미지 없음, 정책 위반 없음(한글은 가격·메뉴 위치 단정 없이 '앱마다 다를 수 있으니 도움말 확인' 안내). 공개 여부는 운영자가 Blogger 초안함에서 읽고 정한다(AI 는 공개하지 않는다).
**관측한 것**: 두 글 모두 사진이 없다 — 이것이 운영자의 채팅 요청("게시글 메인에 사진도 첨부하고 싶은데")으로 이어졌고 아래 항목의 대표 사진 기능으로 구현했다. 이미 올라간 첫 글 2편에는 사진이 붙지 않는다(운영자가 Blogger 편집기에서 직접 넣거나 그대로 둔다).
**다음 AI 주의**: ① 내일 첫 정기 실행(영문 02:00 UTC·한글 03:30 UTC)에서 두 번째 글이 올라오는지 읽는다(성공 시 이력 항목 2개, `DAILY_CAP` 건너뜀이 아님). ② 12:30 점검(워치독)에서 알림이 없어야 정상이다 — 첫 글로 이력이 갱신됐다. ③ 운영자가 공개한 글이 생기면 Blogger 쪽 노출(AdSense 미연동·광고 `off`)은 그대로임을 기억한다.

---

## [2026-10-29] Claude – Blogger 글 맨 위 대표 사진(Unsplash) 자동 첨부 — 초안함 업로드·즉시 게시 경로만 (운영자 요청 "게시글 메인에 사진도 첨부", T2 + 워크플로 시크릿 전달 추가)

**작업자**: Claude (구현 세션, 독립 검증은 별도 세션)
**대상**: Blogger 영문(`blogger_macat`)·한글(`blogger_kcyoon`) — 새 모듈 `pipeline/main_image.py`, `pipeline/run.py`, 레지스트리, 워크플로 3개
**등급**: T2 로 시작했으나 독립 검증이 짚은 대로 `docs/CHARTER.md` 의 T3 정의(시크릿 경로·비용 증가 — 워크플로 시크릿 전달 추가, 글당 Gemini 호출 +1회)에 걸릴 수 있어 **T3 에 준해 처리한다**: 소유자의 채팅 요청이 기능 승인이고, 아래 '구현 측 결정'을 병합 부탁 R-017 에 적어 병합(=확인)을 받는다. 새 기능(코드·시험·문서). 광고 표면·`_config.yml`·프로필 규칙·프롬프트 본문·글 게이트는 바꾸지 않았다. 다만 **워크플로 시크릿 전달이 추가**됐다(`blogger.yml`에 선택 시크릿 정의 + 러너 단계 env 한 줄, 래퍼 둘의 `secrets:` 한 줄씩). 새 시크릿은 없다 — Chance가 이미 쓰는 `UNSPLASH_ACCESS_KEY`를 같이 쓰므로 운영자가 새로 등록할 것은 없지만, 워크플로·시크릿 경로가 바뀌므로 독립 검증이 WF-13·REG-6을 눈으로 확인한다.
**근거**: 운영자의 채팅 요청 "게시글 메인에 사진도 첨부하고 싶은데 적용가능하도록 수정해줘". 구현 측 결정(소유자 요청에는 '사진을 달아 달라'뿐이라 아래는 AI 가 정한 것이고 R-017 로 알린다): 출처는 Unsplash 검색 API, 영어 검색어 3개를 같은 LLM에게 받음, 같은 블로그의 최근 30개 항목에서 사진 중복 금지, 쓰기로 한 사진의 `download_location` 한 번 호출, 출처 표기(utm), 어떤 실패도 사진 없이 올림, 고정 풀(`IMAGE_POOL`)로 대신하지 않음, 연습 실행·초안 패키지는 Unsplash를 부르지 않음.
**브랜치**: `ai/claude/blogger-main-photo`(기준 main 2575ff7), 커밋 한 개

### 한 일
- `pipeline/main_image.py`(신규, 표준 라이브러리 + `pipeline` 모듈만 — `generator.py`는 가져오지 않는다): LLM 검색어 요청(`{"image_queries": [...]}`, 코드 펜스 허용, 영어 글자만·60자 이하만 받음, 실패하면 영문 제목·라벨로 대체)·`/search/photos` 호출(가로·`content_filter=high`·10건, 머리글 `Authorization: Client-ID`·`Accept-Version: v1`, 키는 리다이렉트를 따라가지 않는 머리글로)·결과 검사(사진 주소는 https·호스트 정확히 `images.unsplash.com`·`/photo-<id>`, 작가 링크는 정확히 `unsplash.com/@사용자`, 아니면 그 사진을 버림, 이름·설명은 보이지 않는 문자 제거·80·150자 제한)·`download_location`(호스트가 정확히 `api.unsplash.com`일 때만) 한 번 호출·HTML 블록 만들기(전부 `html.escape`). 주입 가능한 opener로 시험은 네트워크 없이 돈다. 실패는 고정 코드 15개(`REASONS`)로만 알리고 예외를 올리지 않는다.
- `pipeline/run.py`: 게이트 통과 직후·`gates.append_disclosure` 앞에서 `final_html = 사진 블록 + "\n" + (모델 글 + 면책 문구)`(`platform: blogger`·전달 `draft`·`publish`·연습 실행 아님·레지스트리 `secrets`에 `unsplash_key` 역할 있음일 때만). 이력 항목에 `image`(사진을 붙인 실행에만), 로그 `[<key>] 대표 사진: <ID> (Photo by <작가>)`·`[IMAGE] 건너뜀: <코드>`, 실행 요약 `대표 사진: 있음/없음(<코드>)`·`Unsplash 남은 호출: N회(시간당 한도 M회)`, 연습 실행은 `[DRY_RUN] 대표 사진 단계는 건너뜁니다(외부 호출 없음)` 한 줄. `run()`에 시험용 `image_opener` 인자. 저장소 파일에만 저장·초안 패키지는 출력까지 예전과 같다(시험이 바이트로 대조).
- 레지스트리: `PLATFORMS["blogger"]["optional_secrets"] = ["unsplash_key"]`, `blogs.json`의 `shared_secrets`에 `UNSPLASH_ACCESS_KEY`, 두 Blogger 블로그 `secrets.unsplash_key`. 선택 역할이라 게시용 시크릿 점검·`missing_secret_roles`에 걸리지 않고 `_secret_values`(redact 대상)에는 들어간다. `plan.py` 매트릭스는 그대로.
- 워크플로: `blogger.yml`에 선택 시크릿 `PIPELINE_SECRET_UNSPLASH_KEY` 정의와 러너 단계 env, `blogger-en.yml`·`blogger-ko.yml`의 `secrets:`에 `PIPELINE_SECRET_UNSPLASH_KEY` 항목(`secrets.UNSPLASH_ACCESS_KEY` 표현식, `secrets: inherit` 아님). 검증기 REG-6은 레지스트리의 역할을 래퍼와 대조하므로 코드 변경 없이 새 역할을 요구한다(래퍼가 빠뜨리거나 다른 이름을 넘기면 오류).
- 시험: `tests/test_main_image.py`(단위 76개: 검색어·주소 검사·블록·HTTP·download·이력·진입점)·`tests/test_main_image_run.py`(러너 통합: 영문·한글·즉시 게시·키 없음·연습·파일만·역할 없음·초안 패키지 바이트 대조·실패 동등성·이력 중복·키 비노출·호출 기록·문서)·`tests/main_image_helpers.py`. 옛 시크릿 목록을 못박은 시험(`test_blogger_split`·`test_run`·`test_validate_repo`·`test_draft_upload`·`test_profile_en`·`test_blogger_ko` 등)은 새 역할을 반영하도록 고쳤다(단언을 약하게 만들지 않았다).
- 문서: `docs/ARCHITECTURE.md` §4-7(새 절)·§4 Publish 행·§5 이력 스키마·§6·§2-1 표, `docs/ACTIONS_GUIDE.md` 6-3(사진 설명·고정 코드표)·7-1 한 행, `docs/SECURITY_GUARDRAILS.md` G-C7, `HANDLER.md` 한 행, 프롬프트 문서 3개·프로필 `_doc` 3개에 '모델은 여전히 이미지·링크를 쓰지 않고 파이프라인이 게이트 뒤에 붙인다'는 안내만(모델에게 가는 글·규칙은 그대로 — 시험이 확인), `인수인계/작업내용.md` §1·§2 한 줄씩.
**증거**: 4131개 통과(Python 3.12, 474초 — 기준 main 의 4011개에 대표 사진 시험 120개가 더해진 값: 단위 77·러너 통합 39·REG-6 4 등), `validate_repo.py --base origin/main` 오류 0·경고 2(LIQUID-1 둘 — main 과 같음), `actionlint` 워크플로 17개 출력 0줄, `pyflakes` 16건 = main 과 같은 집합(새 경고 0), `vermin --target=3.10-` 최소 3.10, 3.12 전용 f-string 검사 0건. 구현 에이전트가 새 코드에 변이 33건(전부 포착)을, 독립 검증이 58건(53 포착·구멍 3건은 F3 로 메움)을 시도했다 · **조건부 병합 가능**(별도 세션, 막는 결함 0 — 키 유출·HTML/URL 주입·종료 코드 변화를 모두 시도했지만 실패, 적대 응답 20,000건 fuzz 에서 예외 0·키 노출 0, 러너 13개 시나리오는 사진 줄 외 base 와 차이 없음, 새 시험 변이 58건 중 53건 포착. 권고 F1(짝 없는 서로게이트가 업로드 뒤 크래시)·F3(시험 구멍 3)·F4(AI 가 사유를 읽을 길 — `::notice::` 주석)·F2(T3 해당·구현 측 결정 기록 — R-017 에 7가지를 알림)·F9(문서 정정)는 같은 커밋에서 반영했고, F6(사진 단계에 총 시간 상한 없음)은 위험이 낮아 한계로 문서에 적었다. 확인하지 못한 것: 실제 Unsplash 응답·Blogger 초안 렌더링·Python 3.10 실행)
**다음 AI 주의**: ① 실제 Unsplash·Blogger를 한 번도 호출하지 못했다 — 병합 뒤 첫 정기 실행(영문 11:00·한글 12:30 KST)에서 실행의 Annotations(`::notice::` 한 줄 — 단계 로그는 로그인이 없어 못 읽으니 공개 check-runs 주석 API 로 읽는다. 키가 없을 때 `NO_KEY` 는 주석이 없다: 사진도 `대표 사진` 주석도 없으면 키 없음)와 저장소 초안 사본(`_blogger_drafts/`·`_blogger_ko_drafts/` 최신 `.md` 맨 위에 `images.unsplash.com` 이 있는지)·이력의 `image` 칸을 읽는다. Blogger 초안함의 모양은 운영자가 본다. 응답 모양이 가정과 다르면 사진 없이 올라가고 코드(`UNSAFE_URL`·`BAD_RESPONSE`)만 남는다. ② 사진 쪽 실패는 실행을 빨갛게 하지 않아 워치독이 보지 않는다 — 계속 안 붙으면 로그를 읽는다. ③ Gemini 호출이 글당 1회 늘었다(첫 주에는 요약의 `Gemini 호출`·`용도별 호출`을 본다). ④ Unsplash 호출 한도(앱이 데모 상태면 시간당 50회)는 Chance와 나눠 쓴다(앱 상태는 운영자가 확인 — 미확인). ⑤ 사진 주소의 추적 매개변수(`ixid`·`ixlib`)는 Chance의 `build_image_url`처럼 버린다 — Unsplash 지침에 맞는지 원문을 읽어 확인하지 못했다(미확인). ⑥ 끄려면 그 블로그 `secrets`의 `unsplash_key`와 래퍼의 `PIPELINE_SECRET_UNSPLASH_KEY` 줄을 함께 뺀다(ARCHITECTURE §4-7). ⑦ 사진 단계 전체에는 시간 상한이 없다: HTTP 는 호출마다 시간 제한만 있고(천천히 흘려 보내는 응답은 총 시간을 못 막는다), 새로 늘어난 LLM 호출에도 클라이언트 시간 제한이 없다(D-66 의 283초 멈춤 전례) — 마지막 방어는 job 15분 제한이다(독립 검증 F6, 위험이 낮아 이번에는 고치지 않았다). ⑧ 요약의 '대표 사진: 있음'은 사진을 골랐다는 뜻이고 업로드가 실패해도 찍힌다(상태는 이력의 `status` 로 본다).

---

## [2026-10-29] Claude – Blogger 한글·영문 켜기: `mode: off` → `draft` + `_config.yml` exclude 한 줄 (운영자 승인 R-011 선택 A·R-015 선택 A, 이슈 #70·#71, T3)

**작업자**: Claude (구현 세션, 독립 검증은 별도 세션)
**대상**: Blogger 한글(`blogger_kcyoon`)·Blogger 영문(`blogger_macat`) + Chance 사이트 설정(`_config.yml`)
**등급**: T3 — 새 블로그 켜기(정책·톤)와 광고 표면 파일 `_config.yml`(`AGENTS.md` 2, G-C6). 운영자가 두 번 승인했다: ① 한글 — 이슈 #70(`[답변]` R-011·승인·선택 A, 2026-10-28 밤; 앞서 이슈 #68 은 양식 기본값 `보류` 였고 같은 날 #70 에서 승인으로 바뀌었다) ② 영문 — 이슈 #71(`[답변]` R-015·승인·선택 A, 2026-10-29 05:33 KST; 요청 번호를 소문자 `r-015` 로 써도 D-81 로 접수됐다). 승인 범위는 각 요청 파일의 '승인 범위': ① `pipeline/blogs.json` 의 `blogger_kcyoon.mode`·`blogger_macat.mode` off→draft ② `_config.yml` `exclude` 에 `blogger_ko_history.json` 한 줄(한글만 필요 — 영문 이력 파일은 이미 제외돼 있다) ③ 주제·톤·금지 범위·AI 고지 **수정 없이**(한글 36개·영문 34개). `auto`·광고(`ads`)·프로필·프롬프트·워크플로·시크릿은 바꾸지 않았다.
**근거**: 한글 인증 점검이 2026-10-28 22:01 에 통과했다(실행 #40692682754), 영문 인증 점검은 같은 날 시크릿 덮어쓰기(R-009 → 이슈 #69) 뒤 통과했다(실행 #40698028320) — 둘 다 토큰 갱신·블로그 조회·블로그 주소 일치, 쓰기 없음.
**브랜치**: `ai/claude/blogger-draft-on`(기준 main b00261e), 커밋 한 개(제목에 `Ad-Surface-Approved:` — D-82)

### 한 일
- `pipeline/blogs.json`: `blogger_kcyoon.mode` 와 `blogger_macat.mode` 를 `off` → `draft`(Chance 는 `auto` 그대로, 두 Blogger 의 `ads` 는 `off` 그대로).
- `_config.yml`: `exclude` 에 `blogger_ko_history.json`(영문 이력 파일 줄 바로 다음). `tests/test_blogger_ko.py` 의 이력 파일 공개 순서 시험(`mode` 가 off 밖이면 exclude 에 이름이 있어야 함)이 이 변경으로 만족된다.
- 빈 이력 파일 `blogger_ko_history.json`(`[]`) 추가: `tests/test_site_cleanup.py` 가 "exclude 항목이 실제 파일을 가리키는지"(오타로 아무것도 제외하지 못하는 일을 막음) 보기 때문이다. 첫 실행 때 봇이 채운다.
- 시험: 옛 값(`off`)을 못박은 시험을 새 사실에 맞게 고쳤다 — `test_auth_check_only`·`test_batch2_integration`·`test_blogger_ko`·`test_blogger_split`·`test_ops_inbox_drafts`·`test_package_registry`(주석만)·`test_profile_en`·`test_registry`·`test_run` 9개 파일(추가 68줄·삭제 32줄 안팎, 삭제된 단언 없음·단언 2개 추가: exclude 에 한글 이력 파일이 있고 그 파일이 실제로 있다). 정지 상태의 계획을 보는 시험은 한글·영문을 off 로 맞춘 사본(임시 저장소·`registry_with`)을 쓰게 해 의도를 지켰고, 실제 레지스트리 계약을 못박은 시험은 draft 로 고쳤다.
- 문서: `docs/ACTIONS_GUIDE.md`·`docs/ARCHITECTURE.md`·`HANDLER.md`·`docs/OPS_INBOX.md`·`docs/REQUEST_BRIEFING.md`·`docs/SESSION_START.md`·`.github/editorial/BLOGGER_API_SETUP.md` 의 '정지' 설명을 현재 상태로, `인수인계/작업내용.md` §1·§2·§3 22·26·29번·§4 10번·§5·§6 갱신. 결함 D-82 를 `docs/DEFECT_REGISTER.md`·`docs/SECURITY_GUARDRAILS.md` G-C6·`인수인계/PR_병합_방법.md` 에 기록.
- **D-82(발견·운영 규칙)**: PR #66(홈페이지 정리)을 운영자가 squash 병합하자 main 푸시의 `[공통] 저장소 규칙·테스트 자동 검사` 가 AD-1 로 빨강이 됐다(실행 40696616860 — `저장소 가드레일 검증` 단계; 로컬에서 `validate_repo.py --base 3652d95` 로 재현: `[AD-1] … index.html`). squash 병합은 PR 의 개별 커밋 메시지를 버리고 PR 제목만 남기는데 그 제목(R-007 요청 파일 커밋의 제목)에 `Ad-Surface-Approved:` 가 없었다. PR 단계 검사는 통과했고(PR 범위의 커밋에는 표시가 있었다) 사이트 배포·홈페이지는 정상이며 이후 봇 커밋은 광고 표면을 건드리지 않아 영향이 없다. 승인 기록은 이슈 #64·이 로그의 해당 항목에 남아 있다. 이 PR 은 **커밋 한 개**로 올리고 **제목 앞쪽 70자 안에** `Ad-Surface-Approved: …` 를 넣어 같은 일이 되풀이되지 않게 했다(운영자가 배너로 만든 PR 의 제목은 커밋 제목이 되는데 GitHub 은 긴 제목을 70자 근처에서 잘라 나머지를 PR 본문으로 보내고 — PR #55·#66·#67 이 그랬다 — squash 커밋은 잘린 제목만 쓴다). 근본 해결(GitHub 이 서명한 squash 커밋이면 PR 번호로 PR 의 커밋 메시지를 읽어 대조)은 가드레일 변경이라 승인이 필요해 보류했다.
**증거**(깨끗한 clone, Python 3.12): 전체 시험 4011개 통과(Python 3.12, 470초, 머리 de80d68 — 영문 켜기 전 실행의 4010개에 '실제 영문 블로그는 더 이상 정지로 건너뛰지 않는다' 시험 1개가 더해진 값), `validate_repo.py --base origin/main` 오류 0·경고 2(LIQUID-1 둘 — main 과 같음), `pyflakes` 16건 = main 과 같은 집합(새 경고 0). 중간 실행 한 번은 같은 PC 에서 다른 작업과 겹쳐 임시 저장소 얕은 복제 시험 2건이 일시 오류였고(`git clone --depth` 종료 128) 두 모듈 단독 재실행은 통과했다. 실제 Jekyll 빌드(임시 브랜치, 지움): 제외 한 줄이 있는 빌드(`_site`)에는 `blogger_ko_history.json`·`blogger_history.json`·`history.json`·`pages.json` 이 모두 없고, 그 한 줄만 뺀 대조 빌드(`_site_control`)에는 `blogger_ko_history.json` 이 나타났다(점검이 의미 있음). 두 빌드의 파일 목록 차이는 그 한 파일뿐이고 내용이 다른 파일은 0개, 사이트맵에 이력 파일·`_blogger_ko_drafts` 가 없다. 홈·`/about/`·`/privacy/`·`/contact/`·`/categories/`·`/posts.json`·`/robots.txt`·`/feed.xml` 은 공개 사이트와 바이트까지 같았다(`/sitemap.xml` 만 빌드 시각 차이로 다름). 독립 검증: **병합 가능**(별도 세션, 막는 결함 0 — 범위 감사(운영 영향 변경은 두 `mode` 줄·exclude 한 줄·빈 이력 파일뿐), `draft` 모드가 정기·기본 수동 실행에서 초안함에만 올리고 공개 경로는 `publish` 를 직접 고를 때뿐임을 실제 `pipeline.run.run()` 모의로 확인, 변이 시험 i~vii·추가 7개 모두 포착, AD-1 squash 모의 통과(제목이 70자로 잘려도 표시가 남음), 전체 시험 4011개 통과. 권고 R1(남은 '정지' 문서 7곳)·R2(영문 STALE 치명 알림·마지막 활동 날짜 10/25)·R3(날짜)와 참고 N1(한도 관리 장치 없음 정정)·N2(낡은 시험 문구·이름)·N3(제목 70자)·N4(시크릿 삭제 주의)는 같은 커밋에서 반영, N5(실제 Gemini 글·Blogger 업로드·새 래퍼 구조의 정기 실행·Python 3.10 시험은 병합 뒤 첫 실행과 CI 에서 확인).
**다음 AI 주의**: ① 병합 뒤 첫 정기 실행 — 영문 02:00 UTC(KST 11:00), 한글 03:30 UTC(KST 12:30) — 이나 운영자의 수동 실행으로 두 블로그가 처음 글을 만든다. 결과를 읽는다(초안 업로드 성공 여부, 후보 탈락 사유, 한글 `blogger_ko_history.json` 이 사이트에 공개되지 않는지: 공개 주소 404 여야 함). 실제 모델 글은 두 블로그 모두 이번이 처음이라 가드레일·길이·형식에서 탈락할 수 있다 — 프롬프트·프로필은 **고치지 말고** 원인을 보고(수정은 T3 가능성)한다. ② 켠 뒤 첫 성공 실행 전까지 알림이 보일 수 있다 — 한글은 'NO_ACTIVITY'(기록 없음, 경고·이슈), 영문은 이력의 마지막 활동이 2026-10-25 10:36 KST 라 워치독이 'STALE'(마지막 활동 이후 50시간 초과)을 **치명**으로 올린다(이슈가 열리고 워치독 실행이 빨강이 되며 `확인 필요 모음`에 해야 할 일 한 건과 텔레그램이 갈 수 있다). 둘 다 첫 성공 실행 뒤 다음 워치독(03:30·15:30 UTC)에 저절로 닫히는 것이 정상이고, 실행이 실패했는데도 남으면 진짜 문제다. ③ 첫 초안은 운영자가 Blogger 초안함에서 읽고 공개를 정한다 — AI 는 공개하지 않는다. ④ `auto` 는 별도 승인이다(광고는 계속 `off`). ⑤ 광고 표면을 바꾸는 PR 은 커밋 한 개로 올리고 제목 앞쪽 70자 안에 승인 표시를 넣는다(D-82). ⑥ 한도 관리 장치는 아직 없다(`pipeline/llm.py` 의 호출 기록은 측정 전용 — 하루 장부·예비 한도는 후속 작업). 블로그당 하루 1편·재시도 3·모델 3개로 호출이 제한되어 보통 1~3회, 최악 한 실행에 약 11회다. 첫 주에는 실행 요약의 `Gemini 호출: N회` 줄을 확인한다. ⑦ 시크릿 4종이 모두 없으면 `mode: draft` 는 exit 0(초록)으로 저장소 파일에만 저장하고(`run.py:635-639`) 워치독도 못 잡는다 — 시크릿을 건드릴 때 주의한다.

---

## [2026-10-28] Claude – 홈페이지 정리: 스와이프 글 목록을 추천 글 바로 아래로 옮기고 '상상의 동물이 묻습니다' 배너 제거 (운영자 승인 R-006 선택 A, 이슈 #63·#64, T3)

**작업자**: Claude (구현 세션, 독립 검증은 별도 세션)
**대상**: Chance(홈페이지 `index.html`)
**등급**: T3 — `index.html` 은 광고 표면 파일이다(`AGENTS.md` 2, G-C6). 운영자가 이슈 #64(`[답변]` R-006·승인·선택 A, 2026-10-28)로 승인했고 커밋 메시지에 `Ad-Surface-Approved:` 표시를 달았다(검증기 AD-1 통과). 광고 스크립트·메타·`<noscript>`·자바스크립트·`mode`·시크릿·프롬프트·소스·워크플로는 바꾸지 않았다(머리의 `<style>` 에서 배너 전용 CSS 3줄만 지웠다).
**승인 근거**: 운영자의 새 일 요청 이슈 #63(`[요청]`, 진행 범위 '논의·준비까지만' — "메인글 밑에 스와이프 가능한 글들을 보여줄 수 있도록 배치하고, 동물이 묻습니다는 목적 없이 생성된 것 같으니 다른 버전으로 전환하거나 어려우면 없애 달라")를 조사해 결정 요청 R-006(선택지 A~D, 추천 A)을 보냈고, 운영자가 이슈 #64 로 선택 A 를 승인했다. 승인은 R-006 의 A 항목 — 목록을 추천 글 바로 아래로 옮기고 배너를 없앤다(그림 파일은 지우지 않는다)에 한한다.
**브랜치**: `ai/claude/home-layout`(기준: `ai/claude/followups-2` 위 — 같은 PR 한 번으로 소문자 요청 번호 허용 개선도 병합되게 함)

### 한 일
- 조사: 스와이프 글 목록(`#post-carousel-controls`·`#post-grid`)은 이미 있었고 소개 판 세 개(배너·소개 세 칸·발행 현황) 뒤 맨 아래에 있었다. '동물이 묻습니다'는 2026-10-20 커밋 09ee0ba("AI 동물 인터뷰 시리즈 콘셉트")가 넣은 안내 판으로 `index.html` 한 곳과 그림 `assets/shorts-animal-interview.svg` 뿐이고 이어지는 글·영상·페이지가 없다.
- `index.html`: 로딩·빈 목록 표시와 스와이프 목록 블록(44줄)을 추천 글·'N개의 글' 줄 바로 아래로 옮겼다. 소개 판 '확인에서 시작해…'와 '오늘의 발행 현황'은 그 아래로 내려간다. 목록 아래에 소개 판과 같은 간격(`mb-9`)을 줬다. 배너 블록 21줄과 그 전용 CSS 3줄(`.shorts-panel`·`.shorts-art`·`shorts-float`)을 지웠다. **그림 파일은 그대로 둔다**(되돌리기 쉬움). 자바스크립트는 주로 id 로 요소를 찾고(필터 단추의 클래스와 목록 안 카드는 목록 안에서만 찾는다) 순서에 기대는 곳은 목록 안의 `firstElementChild` 뿐이라 바꾸지 않았다.
- 시험(`tests/test_site_cleanup.py`): 글 목록 구간의 끝을 `</main>` 에서 '소개 판 시작'으로 바꾸고(목록이 더 이상 `<main>` 의 끝이 아니다), 새 시험 2개 — 블록 순서(추천 글 → 글 수 줄 → 로딩·빈 목록 → 스와이프 목록 → 소개 판 → 발행 현황, 사이에 다른 판이 끼지 않음)와 배너 글자 제거·그림 파일 유지. 변이 6개(판 끼우기·배너 글자 되살리기·옛 순서·id 중복·발행 현황을 앞으로·그림 파일 삭제)를 모두 잡는다.
- **실제 Jekyll 빌드 비교**(임시 브랜치에서 `actions/jekyll-build-pages` 로 만든 사이트를 공개 사이트와 견줌, 브랜치는 지움): 주요 id 순서가 '… reset-filters > editorial-principles > daily-publishing-monitor > loading-indicator > empty-state > post-carousel-controls > post-grid' 에서 '… reset-filters > loading-indicator > empty-state > post-carousel-controls > post-grid > editorial-principles > daily-publishing-monitor' 로 바뀌었다. 사라진 id 는 `shorts-title` 하나뿐이고 새로 생긴 id 는 없다. 배너 글자(`동물이 묻`·`shorts-*`·`가상 여우`)는 모두 0번이 됐고 광고 스크립트(`adsbygoogle`)·목록 id·소개 판 글자는 1번 그대로다. 서버가 그린 글 카드는 20장으로 같고(`</main>` 까지 센 값), `</main>` 뒷부분(모달·푸터·스크립트)은 같으며, `<main>` 앞부분에서 사라진 것은 배너 CSS 3줄뿐이다. 홈페이지 밖의 쪽(`/about/`·`/privacy/`·`/contact/`·`/categories/`·`/posts.json`·`/robots.txt`)은 공개 사이트와 바이트까지 같다.
**증거**(깨끗한 clone, Python 3.12): 전체 시험 4010개 통과(409초; main 553f059 의 4003개에 소문자 요청 번호 허용 시험 3개와 홈페이지 시험 4개가 더해진 값, 머리 b67fe51), `validate_repo.py --base origin/main` 오류 0·경고 2(LIQUID-1 둘 — main 과 같음), `actionlint` 워크플로 17개 0건, `pyflakes` 16건 = main 과 같은 집합(새 경고 0), `vermin --target=3.10-` 최소 3.10, 3.12 전용 f-string 검사 0건. 독립 검증: **병합 가능**(별도 세션, 막는 결함 0 — DOM 동등성을 바이트까지 증명, 권고 R1~R7 중 R1(id 참조 시험)·R2(간격 시험)·R3~R5(문서 문구)는 같은 PR 에서 반영, R6(문서 숫자)은 이 채움으로 반영, R7(서버 카드와 JS 카드 모양 차이로 첫 화면에서 한 번 보일 수 있는 교체·푸터 위 여백 약 16px 증가)은 병합 뒤 육안 확인).
**다음 AI 주의**: ① 병합 뒤 공개 홈페이지에서 순서(추천 글 바로 아래에 스와이프 목록)와 배너가 사라졌는지, 글 목록·필터·언어 전환·화살표가 그대로 동작하는지 눈으로 한 번 확인한다. ② 배너를 '다른 내용'(선택 C)으로 바꾸고 싶다는 요청이 오면 그림 파일 `assets/shorts-animal-interview.svg` 와 배너를 넣은 커밋 `09ee0ba`(2026-10-20)를 참고한다. 이 PR 은 squash 병합이라 `a09af60` 은 main 에 남지 않으므로, 홈페이지만 되돌릴 때는 `index.html` 을 파일 단위로 되돌린다(D-81 과 한 PR). ③ 이 PR 에는 소문자 요청 번호 허용(D-81, `ai/claude/followups-2`)도 들어 있다. ④ **PR 번호·제목 주의**: 운영자가 R-007 요청 파일 브랜치(`ai/claude/r007-merge-home-layout`)로 PR #66 을 만들어서, 그 브랜치에 이 브랜치(`ai/claude/home-layout`)를 합쳐 한 번의 병합으로 끝나게 했다. 그래서 PR #66 의 제목(·squash 커밋 제목)은 R-007 요청 파일 커밋의 것('docs: 운영자 요청 R-007 …')이지만 내용은 홈페이지 정리 + D-81 + R-007 요청 파일이다. main 에서 `git log` 로 이 변경을 찾을 때는 제목이 아니라 이 항목과 `Ad-Surface-Approved:` 표시를 본다. ⑤ 운영자가 R-010 브랜치로 만든 PR #67(R-010 요청 파일 한 장뿐)이 먼저 병합됐다(main 3652d95, 조치 불필요). PR #66 은 그대로 열려 있어(충돌 없음·검사 초록) 요청 R-012 를 **이 PR 브랜치의 맨 위 커밋**으로 얹어 다시 안내했다 — 요청 브랜치를 따로 푸시하면 저장소 첫 화면 'Compare & pull request' 배너가 그쪽을 가리켜 요청 파일만 든 PR 이 또 만들어지기 때문이다(R-007→#66, R-010→#67 이 그랬다). 앞으로 병합 부탁은 요청 파일을 PR 브랜치에 얹어 한 브랜치만 푸시한다.

---

## [2026-10-28] Claude – 운영자 응답 접수기: 소문자 요청 번호(`r-002`)도 `R-002` 로 읽기 (D-81, T2)

**작업자**: Claude (구현·검증 같은 세션 — 독립 검증은 별도 세션에 맡김)
**대상**: 공통(운영자 요청함의 응답 접수 코어 `pipeline/operator_loop.py`)
**등급**: T2 — 접수기의 요청 번호 읽기(작성자·권한 신뢰 판정과 승인 규칙은 건드리지 않음), 시험, 문서. `mode`·시크릿·광고 표면·워크플로·이슈 양식은 그대로.
**승인 근거**: 운영자의 첫 `[답변]`(이슈 #61, 2026-10-28 저녁)이 요청 번호를 소문자(`r-002`)로 써서 "양식 모양이 달라 처리하지 못했습니다"로 거절됐다. 안전한 쪽 실패였지만 응답이 처리되지 않아 다시 올려야 했다(D-81). 운영자는 텔레그램 요청 외의 GitHub 화면을 보지 않기로 했으므로(`인수인계/작업내용.md` §1) 접수기가 사람의 흔한 입력 습관을 받아 주는 것이 맞다.
**브랜치**: `ai/claude/followups-2`(기준 main 553f059)

### 한 일
- `normalize_request_id`(새): 맨 앞 소문자 `r-` 만 `R-` 꼴로 맞춘다(앞뒤 공백은 양식 읽기 단계가 이미 지우므로 함수 안의 `strip` 은 방어용 중복이다). 전각 `ｒ`·`ı`·`ſ`·다른 하이픈·자리 수 틀림은 그대로 두어 `REQUEST_ID_RE` 가 거절한다(`.upper()` 로 풀어 쓰면 다른 글자가 ASCII 로 접혀 들어오므로 쓰지 않음). 정규화는 작성자 login·`author_association` 신뢰 판정 **뒤**, 양식 본문의 '요청 번호' 값에만 일어나고 결과는 비교·표시에만 쓰인다.
- 시험: 기존 거절 목록에서 `r-001` 을 빼고(1개 수정), 새로 3개 — 소문자·공백 허용과 나머지 틀린 모양 거절(소유자 아님·권한 아님은 여전히 거절), 정규화 함수 단독(`ı`·`ſ`·전각이 그대로임), 접수 끝에서 끝(`r-001` 응답 → 코멘트·텔레그램에 `R-001` 만 나감). 변이 7개(정규화 끔·공백 제거 뺌·`r` 한 글자만 보고 고침·항상 대문자화·파서 호출 제거·결과 버림·`r-`/`R-` 대소문자 무시) 중 6개를 잡고 1개(`R-` 도 소문자 경로로 보내 같은 결과를 내는 변이)는 동등이다.
- 문서: `docs/DEFECT_REGISTER.md` D-81 행, `인수인계/운영자_요청함_사용법.md`(요청 번호 안내), `인수인계/작업내용.md`(병합 확인·18시 글 확인·첫 실사용 기록).

**증거**(깨끗한 clone, Python 3.12, 머리 619c3dc): 전체 시험 4006개 통과(449초; main 553f059 만의 4003개에 새 시험 3개 더함), `validate_repo.py --base origin/main` 오류 0·경고 2(LIQUID-1 둘 — main 과 같음), `actionlint` 워크플로 17개 0건, `pyflakes` 16건 = main 과 같은 집합(새 경고 0), `vermin --target=3.10-` 최소 3.10, 3.12 전용 f-string 검사 0건. 이후 문서 한 줄 커밋(ARCHITECTURE)은 검증기·문서 시험으로 확인했다. 이 항목의 코드 변경은 `pipeline/operator_loop.py` 한 곳(+약 10줄)이다.
**다음 AI 주의**: ① 병합 전까지는 운영자에게 요청 번호를 대문자 `R-005` 처럼 쓰라고 안내했다. 병합 뒤에는 소문자도 받는다. ② 이슈 양식 `ai-reply.yml` 의 안내문은 그대로(`R-001` 같은 번호)이며 바꾸지 않았다. ③ 이 PR 에 다른 개선(G1 후속 N6·날 TAB 등)은 넣지 않았다.

---

## [2026-10-28] Claude – 글 머리말(front matter) 방어: 생성기가 모델이 쓴 머리말을 믿지 않게 하고 깨진 공개 글 세 편의 머리말 복구 (작업 G1, D-80, 사용자 이슈 #59, T2 + 공개 글 메타데이터 복구 T1)

**작업자**: Claude (구현 세션, 독립 검증은 별도 세션)
**대상**: Chance(글 생성기·공개 글 세 편·새 글 알림 문구)
**등급**: T2 — `generator.py` 의 머리말 검사·복구와 최종 검사, `pipeline/notify.py` 의 제목 자리 문구, 시험, 문서. T1 — 공개 글 세 편의 머리말 줄 복구(본문 불변). 프롬프트 문구·소스 목록·게이트의 다른 규칙·모델·발행 방식·이미지 선택·`mode`(Chance `auto`·Blogger `off` 그대로)·시크릿·광고 표면(`index.html`·`_config.yml`)·워크플로는 바꾸지 않았다.
**승인 근거**: 운영자가 올린 이슈 #59(`[이미지 변경] 게시글 제목 및 내용 확인`, "게시글 제목과 본문에 알수없는 숫자와 엠디파일명으로 올라가있어 글 전체 확인하고 수정진행해줘")와 총괄 지시(작업 G1). 이슈 양식이 '이미지 변경'이라 `[Chance] 이슈 수정 요청 처리`는 "일치하는 게시글을 찾지 못했습니다"로 끝났고(정상, 저장소 변경 없음) 실제 수정은 이 변경이 맡는다. 공개 글 세 편은 머리말 줄만 고쳤고 본문·파일 이름·`history.json`·`posts.json` 은 건드리지 않았다.
**목적**: 2026-10-27 18시 슬롯 글 한 쌍(`KR/EN-221527`)은 모델이 `------` 로 시작하는 이중 머리말을, 2026-10-28 9시 슬롯 한글 글(`KR-111851`)은 안쪽 따옴표를 이스케이프하지 않은 제목(`title: ""…": …"`)을 내보냈다. 옛 `validate_post_data` 는 모델이 쓴 머리말 줄을 그대로 믿어 파일에 썼고, `_front_matter_set` 은 머리말을 못 찾으면 조용히 지나쳐 설명·출처 줄도 빠졌다. 공개 `posts.json` 에서 세 편의 제목이 `Kr 221527`·`En 221527`·`2026-10-28-KR-111851.md`, 분야가 General 이었다. 생성기가 다시는 그런 글을 쓰지 않게 하고, 공개된 세 편을 복구하고, 비슷한 글이 저장소에 올라오면 다음 PR 의 검사가 빨갛게 되게 한다.
**브랜치**: `ai/claude/fix-front-matter` — 기준은 GitHub main `30f5b7c`(로컬 `origin/main-snapshot-1028`). 로컬 커밋만 만들었다(push·PR 은 총괄이 한다). PR 생성·병합·`main` push·Actions 실행·브라우저·GitHub 공개 REST·실제 Gemini·텔레그램 호출은 하지 않았다(0회).

### 한 일
- **재현 먼저**: 실제 깨진 글(커밋 `00c0e83`·`30f5b7c`)에서 엔진이 더한 줄(lang·image·description·출처·썸네일)을 뺀 것을 모델 응답으로 보고 옛 `validate_post_data` 에 넣으면 `221527` 한 쌍은 옛 함수 출력이 실제 파일 전체(48줄)와 바이트 단위로 같고(모델이 정말 `------` 로 시작했다는 뜻이다), `111851` 한글 글은 앞 11줄(엔진이 나중에 더하는 설명·출처 줄 앞까지)과 본문 끝이 같게 재현된다(모델이 따옴표를 이스케이프하지 않은 제목을 썼다는 뜻이다 — 처음 적은 '머리말 12줄'은 틀렸고 실제 파일로 센 값으로 고쳤다). 새 시험 3개(`BrokenHeaderReproTest`)는 수정 전 코드에서 실패(오류 1·실패 2)했고 수정 뒤 통과한다.
- **생성기 방어**(`generator.py`, 모델이 쓴 머리말을 믿지 않는다): ① `_split_model_content` 가 응답에서 BOM·앞 공백·CRLF·`------`·여는 울타리 두 번·머리말 두 번·본문 앞의 `---` 줄을 걷어내 머리말 줄과 본문을 얻는다(본문 글자는 걷어낸 앞부분 말고는 바꾸지 않는다. 닫히지 않았거나 울타리 사이가 머리말이 아니라 글이면 머리말로 읽지 않는다). ② `_model_header_problems` 의 엄격 검사(한 줄 한 키 — 값이 빈 키 뒤의 블록 목록 항목만 예외, 키 중복 없음, 값이 안전한 모양, `title` 은 한 줄 JSON 문자열, `tags` 는 목록, `lang`·`image` 는 한 줄 값, 그리고 후속에서 더한 `layout` 줄이 있으면 post·읽을 수 없는 글자와 U+0085/2028/2029 없음)를 통과하면 모델이 쓴 줄을 지금처럼 보존하고(`layout` 이 없으면 맨 앞에 `layout: post`, `lang`·`image` 는 지웠다가 맨 끝에 다시 씀), 통과하지 못하면 모델이 쓴 줄을 모두 버리고 구조화된 값(제목·분야·태그, layout·lang·image)으로 머리말을 `json.dumps` 로 처음부터 다시 쓴다. 다시 쓰면 로그에 `[참고] KR 머리말을 모델이 쓴 줄 대신 구조화된 값으로 다시 썼습니다(사유)` 한 줄이 남는다(사유에는 키 이름만, 모델이 쓴 글은 싣지 않는다). ③ `front_matter_problems(content, source=None)` 가 완성된 글을 검사한다: 첫 줄·닫는 줄이 정확히 `---`, CR·BOM·제어 문자 없음, 한 줄 한 키·키 중복 없음, 값 모양, 필수 키(layout·title·category·lang·image), lang ko·en, 본문 앞 세 줄이 울타리나 머리말 줄이 아님, `source` 를 주면 설명(본문에서 뽑을 수 있을 때)과 출처 세 줄이 있고 소스와 같음(그래서 `_front_matter_set` 이 머리말을 못 찾아 조용히 지나친 경우가 문제로 드러난다). PyYAML 은 쓰지 않는다(운영 환경에 없다: 정규식·JSON). ④ 후보 검사 단계에서 `check_final_front_matter`(설명·출처 줄까지 더한 글을 검사)가 문제를 찾으면 `ValueError` 로 그 후보를 거절한다(기존 본문 검증 탈락과 같은 길: 로그 `본문 검증 탈락`·요약의 `후보 탈락`). 실제 이미지·출처로 완성한 글에도 파일·이력을 쓰기 전에 한 번 더 걸어 깨졌으면 `RuntimeError` 로 멈춘다(마지막 방어선). `add_discovery_metadata` 의 출처 세 줄 조건은 `_source_front_fields` 로 뽑아 최종 검사와 같은 조건을 쓴다(동작 불변).
- **공개 글 세 편 복구**(머리말만, 본문 불변): `KR/EN-221527` 은 여는 줄 `------` → `---`, 닫는 `---` 뒤의 빈 줄+`---` 한 쌍 제거, `description`·`source_name`·`source_url`·`source_domain` 줄 추가(엔진이 만들었을 값: 출처 이름·주소는 `history.json` 의 같은 날 18시 항목, 설명은 엔진의 `_description_from_markdown` 이 본문 첫 문단에서 뽑은 것, 도메인은 주소의 호스트). `KR-111851` 은 `title:` 줄을 `history.json` 의 `kr_title` 을 `json.dumps(ensure_ascii=False)` 한 한 줄로 바꿨다. 세 파일 모두 머리말 닫는 줄 뒤의 본문이 복구 전과 바이트 단위로 같고(스크립트가 문자열 단위로 확인), PyYAML `safe_load` 가 title·category·tags·lang·image·description·출처 값을 기대대로 읽는다. D-65 의 옛 글 둘(`KR/EN-182804`, layout 없음)은 공개 글이라 그대로 둔다.
- **저장소 지킴이**(`tests/test_posts_front_matter.py`, 새 시험 9개): `_posts/**/*.md` 전체를 같은 엄격 규칙과 PyYAML 로 검사한다(첫 줄 `---`·닫는 `---`·필수 키·title 한 줄 JSON 문자열·PyYAML 로 읽힘·제목이 파일 이름이 아님·본문이 `---`/머리말 줄로 시작하지 않음·KR/EN 파일 이름과 lang 일치). 알려진 예외는 이름으로 적은 D-65 의 두 글뿐이고, 그 글이 고쳐졌거나 없어지면 시험이 목록 정리를 요구한다. 깨진 세 편의 원본과 새 깨진 글 네 모양·예외 목록 정리 시나리오를 작업 트리 복사본에 넣어 보니 지킴이가 9개 모두 잡았다(자료 변이).
- **알림 파서 확인**(`pipeline/notify.py`): 파일 이름을 제목으로 보내지는 않는다. 다만 따옴표가 깨진 제목은 첫 따옴표 쌍만 읽혀 빈 제목(국기 뒤 빈 줄)으로 나가고, 여는 줄이 깨진 글(`------`)은 머리말을 읽을 수 없어 알림이 아예 가지 않는다(로그는 '새로 공개되는 글이 없어'). 앞의 것만 고쳤다: 소독한 뒤 제목이 비면 `(제목을 읽지 못했습니다 · 글 머리말 확인 필요)`(`UNREADABLE_TITLE`)로 보낸다. 뒤의 것은 생성기가 더는 만들지 않게 막았고 알림 정책 판단이라 동작을 바꾸지 않고 시험으로 현재 동작만 고정했다. 새 시험 5개(`BrokenFrontMatterAlertTest`).
- **기록**: `docs/DEFECT_REGISTER.md` D-80 행(상태 해결 — 사이트 반영·다음 슬롯 글은 병합 뒤 관측)·머리 날짜·관측 체크리스트 줄, `docs/ARCHITECTURE.md` 게이트 행과 '머리말은 모델이 쓴 줄을 믿지 않는다(D-80)' 문단, `docs/ENGINEERING_GUIDE.md` R5.
- **기존 시험 1개 수정**: `tests/test_generator_slots.py` 의 빈 머리말(`---\n---`) 시험은 옛 동작(제목 없는 머리말)을 기대했다 — 그 모양이 이번 증상이라 새 동작(제목·분야·태그를 구조화된 값으로 채움)으로 기대를 바꿨다.

### 검증 증거
- **L1**: `python -X utf8 -m unittest discover -s tests` — 기준 `30f5b7c` 사본(git 이 있는 clone) **3,292개 통과**(369초) → 이 브랜치 **3,395개 통과**(457초 — 변이 시험·비교 도구와 CPU 를 나눠 쓴 값). 새 시험 103개: `test_generator_front_matter.py` 89·`test_posts_front_matter.py` 9·`test_notify_cli.py` 5(기존 1개는 기대를 고침). 후속(아래 '후속' 절) 뒤에는 새 시험 36개가 더해져 **3,431개 통과**.
- **L0**: `python -X utf8 scripts/validate_repo.py --base origin/main-snapshot-1028` 오류 0·경고 2(`인수인계/` 문서 둘의 LIQUID-1 — 기준과 같음). `pyflakes pipeline scripts tests generator.py blogger_generator.py` 줄 번호를 뺀 목록이 기준과 같은 16건(새 시험의 안 쓰는 import 둘은 지웠다), `vermin --target=3.10-` 최소 3.7(바뀐 파일), 3.12 전용 f-string 검사 0건. 워크플로는 바꾸지 않아 actionlint 는 돌리지 않았다.
- **동작 불변**(저장소 밖 도구, 가짜 입력만; 바이트 동일의 범위는 머리말이 없는 응답과 엄격 검사를 통과하는 LF 응답이다 — 따옴표 없는 제목은 `json.dumps` 한 줄로 바뀌고 CRLF 응답은 머리말 줄 끝의 CR 이 사라진다. 아래는 후속 전의 수치이고 후속 뒤 수치는 '후속' 절): ① `diff_old_new.py` — 옛 generator 사본과 새 generator 로 `validate_post_data`·`add_discovery_metadata` 를 같은 입력에 돌려 비교. 무작위 모델 응답 40,000쌍(씨앗 둘, 한·영 글을 따로 평가해 옛 함수가 본문 검증으로 거절한 입력을 뺀 80,000편, 머리말 모양 수십 가지·BOM·CRLF·`------`·이중 머리말·빈 머리말·머리말 없음·본문 앞 구분선 등): 모델 머리말이 엄격 검사를 통과하고 옛 출력이 정상이면 최종 글까지 바이트 동일 16,941편, 머리말 없는 응답도 동일 2,393편, 옛 출력이 정상이 아니었던 46,074편은 새 출력이 모두 정상(또는 닫히지 않은·머리말 아닌 줄이 섞인 머리말 3,776편은 머리말 줄이 본문에 남아 최종 검사가 후보를 거절 — 본문을 지우지 않는 설계), 옛 출력이 우연히 정상이었지만 입력 머리말은 믿을 수 없는 모양인 10,816편(예: 값이 빈 `lang:` 이 다음 줄을 삼켜서 운 좋게 정상)은 새 함수가 다시 쓰고 새 출력은 정상. 위반 0건. ② 저장소 글 32편을 모델 응답으로 되먹이기: 복구 전 글(기준 `30f5b7c`)로는 읽을 수 있는 26편 중 옛 출력이 정상이던 23편이 모두 바이트 동일하고 깨진 세 편은 새 함수가 고쳐 쓰며, 복구 뒤 글로는 26편이 모두 바이트 동일하다(옛 손글 여섯 편은 본문 검증으로 둘 다 거절). ③ `flow_compare.py` — `generate_blog_posts` 전체를 같은 가짜 피드·가짜 Gemini 로 11개 시나리오(표준·머리말 없음·블록 태그·layout 없음·공백 울타리·추가 키·고지문·인용 줄·출처 목록·후보 탈락 셋)에서 돌려 파일·이력·로그·보고·호출 기록이 옛 사본과 바이트 동일(11/11). ④ `notify_compare.py` — 알림 문구 무작위 2만 건: 같음 19,183건, 다름 817건은 모두 소독 뒤 제목이 빈 경우뿐, 그 밖 0건. 같은 비교를 시험 안에도 두었다(옛 함수 사본 + 무작위 1500건 + 실제 글 되먹이기).
- **변이 시험**(작업 트리 복사본에서 규칙을 하나씩 지우거나 약화): 코드 변이 63개 중 63개를 새 시험이 잡았고 생존 0개(처음 돌릴 때 하나(닫은 목록 뒤 군더더기 허용)가 살아남아 시험을 보강했고, 본문 앞 검사 코드를 고친 뒤 정의가 낡은 셋은 새 정의로 다시 돌려 모두 잡았다). 자료 변이 9개(깨진 원본 되돌리기 3·새 깨진 글 4·예외 글 고침·예외 글 삭제)는 지킴이가 모두 잡았고 대조(원래 작업 트리)는 통과.

### 후속 — 독립 검증 권고 반영(같은 브랜치 새 커밋 7개, 총괄 요청 2026-10-28)
독립 검증 판정은 '병합 가능'(막는 결함 0)이었다. 권고 중 아래를 반영했다 — 이력은 다시 쓰지 않고 새 커밋으로 얹었고 push 는 하지 않았다. 코드 변경은 `generator.py` 뿐(알림 쪽은 시험만)이며 프롬프트·소스·게이트의 다른 규칙·모델·발행 방식·이미지 선택·`mode`·시크릿·광고 표면·워크플로·`history.json`·`posts.json`·공개 글은 그대로다.
- **N1(중간) 한 줄 목록 정규식 폭주**(`eba6396`): `tags: [a ,a ,… #]` 처럼 쉼표 앞에 공백이 있고 끝이 틀린 줄에서 `_FM_FLOW_LIST` 가 항목 수의 지수로 느려졌다 — 이 PC 실측 항목 20개 0.33초·22개 1.3초·25개 10.5초·26개 20.8초(하나 늘 때마다 두 배, 30개는 5분 남짓·35개는 몇 시간으로 외삽). 평문 항목의 꼬리와 뒤의 `[ \t]*` 가 같은 공백을 겹쳐 먹는 것이 원인이라 평문 항목이 공백으로 끝나지 못하게 하고(`_FM_FLOW_PLAIN`) 항목 뒤 `[ \t]*` 를 쉼표 앞으로 옮겨 겹침을 없앴다. 항목 600개·1,800자 줄이 0.33밀리초(검증자 도구 `redos_probe.py`: 600개 0.31~0.34밀리초, 그 줄이 든 응답 전체의 `validate_post_data` 1.3밀리초). 다른 `_FM_*` 정규식(`_FM_FENCE`·`_FM_KEY`·`_FM_ITEM`·`_FM_SHAPED`·`_FM_KNOWN_KEY`·`_FM_RESIDUE`, `_fm_scalar_text` 의 작은따옴표 정규식, `_fm_plain_ok` 의 검색)은 겹치는 반복이 없어 선형이다(짧은 줄 3가지와 긴 줄 8가지로 시험 — 수정 전 코드에서도 통과).
- **N2(낮음) 평문 항목의 `?`**(`eba6396`): 한 줄 목록 안에서 `?` 는 평문을 끝내는 '키' 표지라 `[a?b]` 를 PyYAML 이 읽지 못하는데 검사가 받아들였다 — 평문 항목에서 `?` 를 뺐다(따옴표 안 `?`·블록 목록 항목·평문 값은 그대로). 이 구멍을 찾으려고 무작위 대조(1만 개 중 받아들인 것은 PyYAML 이 모두 목록으로 읽어야 한다)를 만들다가, JSON 이 모르는 이스케이프(`\q`)를 가진 큰따옴표 항목도 받아들이는 같은 종류의 구멍을 알아내 같은 정규식에서 함께 고쳤다(요청 밖 — 되돌리려면 `_FM_FLOW_ITEM` 의 큰따옴표 갈래 한 곳).
- **N3(낮음) U+0085·U+2028·U+2029**(`4ad3d44`): 셋을 읽지 못하는 글자로 취급한다(모델이 쓴 머리말에 날 글자가 있으면 믿지 않고 다시 쓴다). `json.dumps(ensure_ascii=False)` 는 이 글자를 날 글자로 두고, PyYAML 은 큰따옴표 제목 안의 NEL 을 공백으로 접고 따옴표 없는 값 안에서는 읽지 못하며 키 줄 사이에서는 줄을 가른다는 것을 확인했다. **판단: 거절이 아니라 이스케이프** — 다시 쓰는 줄과 엔진이 더하는 줄(title·category·tags·description·source_*)에서 세 글자를 `\uXXXX` 로 이스케이프해 글자를 그대로 보존한다(`_json_line`; 그 글자가 없으면 `json.dumps` 와 똑같다). C1 제어 문자·DEL·짝 없는 서로게이트는 지금처럼 최종 검사가 후보를 거절한다. 문제 문장은 한 곳(`_YAML_UNPRINTABLE_PROBLEM`)으로 모았고 문구가 바뀌었다.
- **N4 일부(낮음) layout**(`dabb3ad`): 모델 머리말에 `layout` 줄이 있는데 읽은 값이 post 가 아니면(`default`·`Post`·`post2`·`[post]`·`null` …) 믿지 않고 다시 쓴다(`layout: post`). `post`·`"post"`·`'post'` 는 지금처럼 보존돼 좋은 입력의 출력은 바이트 동일하다. 같은 규칙이 최종 검사(저장소 글 지킴이 포함)에도 있다. 다른 Jekyll 키(`published`·`date`·`permalink`·`slug`·`redirect_from`)는 건드리지 않는다. 기존 시험 한 줄(`LayoutGuaranteeTest.test_an_existing_layout_is_left_alone` 가 `layout: default` 를 그대로 둔다고 기대)은 의도한 동작 변경이라 고쳤다.
- **코드 블록(열린 문제 ③) 문서 정정**(`dabb3ad`, 코드 변경 없음): ```yaml 로 감싼 머리말은 머리말 없는 응답으로 보아 코드 블록이 본문에 남지만 그 안의 `layout:` 같은 줄이 본문 앞 세 줄에 있으면 최종 검사가 후보를 거절한다 — 시험 4개로 현재 동작을 고정했다(세 줄 밖이면 보지 못하는 한계도 고정).
- **N8(낮음) 알림 자리 문구**(`7c6329f`, 시험만): `UNREADABLE_TITLE` 이 고정 문구이고 `<` `>` `&` 가 없으며 소독·이스케이프를 거쳐도 그대로임을 시험 3개로 못박았다(`pipeline/notify.py` 는 바꾸지 않았다).
- **N9(문서)**(문서 커밋): D-80 행·ARCHITECTURE·ENGINEERING_GUIDE·이 항목에서 '좋은 입력의 출력은 옛 함수와 바이트 동일'의 범위(머리말이 없는 응답과 엄격 검사를 통과하는 LF 응답)와 예외(따옴표 없는 제목은 `json.dumps` 한 줄로 바뀌고 CRLF 응답은 머리말 줄 끝의 CR 이 사라진다)를 적었고, '머리말 12줄'은 실제 파일로 센 값(221527 한 쌍은 전체 48줄, 111851 은 앞 11줄)으로, 한계 ③ 은 위처럼 고쳤다. `style` 커밋(`bdb1e3f`)은 `4ad3d44` 에서 빠진 공백 한 칸이고, `c73233e` 는 시험만 보강한 커밋이다(아래 변이 시험).
- **하지 않은 것**: N5(CRLF — 조치 불필요)·N7·키 허용 목록. N6(두 번째 머리말 인정 조건)은 위 '다음 AI 주의'에 한 줄만 적었다.
- **검증(후속 뒤)**:
  - **새 시험 36개**(N1·N2 13 + N3 9 + N4 11 + N8 3): 수정 전 코드에서 N1·N2 13개 중 6개(하위 실패 26건 — 시간 제한 0.2초 초과 12건, `?`·`\q`·무작위 대조·머리말 검사 14건), N3 8개 중 7개(33건·오류 13건), N4 11개 중 4개(31건)가 실패했고(나머지는 바이트 동일·다른 키 불변·코드 블록처럼 지금 동작을 고정하는 시험), 수정 뒤 모두 통과한다. N8 3개는 코드를 바꾸지 않아 변이로 확인했다. 두 시험 클래스(N1·N2)는 처음 만든 시험 기준으로 수정 전 14.5초 → 수정 뒤 0.26초(보강한 무작위 적대 입력 시험은 수정 전 코드에서 가장 느린 줄 2.65초로 실패).
  - **변이 시험**: 새 변이 72개(N1 2·N2 14·N3 19·N4 12·N8 10·시험 보강 15)를 모두 새 시험이 잡았고 생존 0개다. 새 시험 36개를 하나하나 세어(저장소 밖 `mutate_followup.py` 가 실패한 시험 이름별로 센다) 모두 변이 2개 이상에서 실패함을 확인했다 — 처음에는 10개가 0~1개여서 무작위 적대 입력 시험·다른 정규식 선형 시험·전제 시험을 보강하고 변이 15개를 더했다(`c73233e`). 중간에 살아남은 변이 둘은 N3 의 `_fresh_front_matter` 분야 줄(뒤에서 `_front_matter_set` 이 덮어써 가려짐 → 함수를 직접 부르는 시험을 더함)과 N8 의 `if False` 로 동작이 같았던 변이(다시 만듦)였다. 기존 63개는 문구가 바뀐 셋(M07·M34·M47)을 새 문구로 고쳐 다시 돌려 63/63 모두 잡았다. 지킴이 자료 변이는 9개에 후속 3개(layout 이 default·태그 목록의 `?`·제목의 날 U+2028)를 더한 12개를 모두 잡았고 대조는 통과한다.
  - **L1** 새 clone 에서 `python -X utf8 -m unittest discover -s tests`: **3,431개 통과**(기준 3,395 + 새 시험 36). 코드 커밋 `7c6329f` 에서 327.5초, 시험을 보강한 `c73233e` 에서도 같은 3,431개가 통과했다(문서 커밋은 시험을 바꾸지 않는다).
  - **L0** `python -X utf8 scripts/validate_repo.py --base origin/main-snapshot-1028`: 오류 0·경고 2(`인수인계/` 문서 둘의 LIQUID-1 — 기준과 같음). `pyflakes pipeline scripts tests generator.py blogger_generator.py` 줄 번호를 뺀 목록이 기준과 같은 16건, `vermin --target=3.10-` 최소 3.7(바뀐 파일), 3.12 전용 f-string 검사 0건(파일 104개).
  - **옛 함수와의 비교**(저장소 밖 도구, 가짜 입력만, 네트워크 0회): `diff_old_new.py` 씨앗 둘 × 20,000쌍(40,000쌍·글 80,000편): 위반 0건. 바이트 동일 A 14,170편·머리말 없는 응답 E 2,356편, 옛 출력이 정상이 아니었던 50,618편은 새 출력이 모두 정상, 옛 출력이 우연히 정상이었던 9,077편(7,689 달라짐·1,388 같음)은 새 출력 모두 정상, 닫히지 않은·머리말 아닌 줄이 섞인 머리말 3,779편은 최종 검사가 후보를 거절(본문을 지우지 않는 설계). 같은 씨앗(20261028)으로 후속 전 코드와 견주면 A 8,469→7,086·E 1,208→1,174 로 줄었는데, 줄어든 만큼은 옛 출력이 새 검사에서 문제가 되는 입력이다(`layout` 이 post 가 아닌 1,809건과 하니스가 일부러 넣는 날 U+2028 제목 452건 — 55건은 둘 다) — 이제 '다시 쓰는' 쪽(C)으로 옮겨 새 출력이 모두 정상이다. 저장소 글 되먹이기 26/26 동일, 생성 흐름 11개 시나리오 11/11 동일(`flow_compare.py`), 알림 문구 2만 건 같음 19,183·다름(제목이 소독 뒤 빈 경우만) 817·그 밖 0, 무작위 조각 5만 건 × 2 예외·본문 손실 0건.
  - **검증자 도구 재실행**(같은 씨앗·건수로 후속 전 코드와 새 코드): `fuzz_variants.py` 6,000건(씨앗 7)·20,000건(씨앗 11) = 26,000건 — '새 출력이 비정상'(받아들였지만 PyYAML 이 못 읽음 — N2 의 `?`) 46건 → 0건, 새 거절 0건. 안전 모양 LF 바이트 동일은 4,227/4,237(99.76%)·14,226/14,257(99.78%)로 후속 전과 같고(옛 출력이 정상이던 것만 보면 99.98%·99.97% — 나머지 5건은 2,000자를 넘는 제목으로 `title` 값이 너무 김, 동작 변경 없음), 후속 전 '새 출력 비정상'이던 46건이 '옛 비정상→새 정상(다시 쓰임)'으로 옮겨 갔다. `diff_hist.py`(git 기록 82개 글 버전 × 8가지 변형): 후속 전 코드와 출력이 한 줄도 다르지 않고(범주별 개수 같음), 깨진 세 편은 여전히 '옛 비정상→새 정상'으로 복구된다(`check_repaired.py` 로도 본문 바이트 동일·머리말 정상 확인). '예외 다름' 1건(`2026-10-18-EN-233513.md@8bccf21`)은 여는 울타리가 없는 옛 깨진 버전을 최종 검사가 후보 거절하는 것이고 후속 전과 같다.

### 못 한 검증
- **실제 Jekyll 빌드**: 이 PC 에 Ruby·Jekyll 이 없어 사이트를 만들어 보지 못했다. 고친 머리말은 PyYAML 로 읽히고 같은 슬롯의 정상 글과 같은 모양이지만, 사이트의 글 제목·분야(General 이 아님)와 글 목록·`posts.json` 은 병합 뒤 Pages 배포로만 확인된다(관측 체크리스트). 사이트 변경은 병합 전 실제 Jekyll 빌드 비교(임시 브랜치)가 총괄의 몫이다.
- **실제 Gemini 가 어떤 머리말을 쓰는지**(모델 출력)는 볼 수 없다. 이번 두 가지 말고도 깨진 모양이 나올 수 있고, 닫히지 않은 머리말·머리말 안에 머리말 아닌 줄이 섞인 응답은 후보를 거절한다(본문을 지우지 않으려는 설계). 거절이 잦으면 실행 요약의 '후보 탈락' 사유에 `글 머리말이 검사를 통과하지 못했습니다` 가 보인다.
- 실제 Actions 실행·텔레그램 전송, Python 3.10 직접 실행(로컬은 3.12 뿐 — `vermin --target=3.10-` 과 3.12 전용 f-string 검사로 대신).

### 남긴 것 / 다음 AI 에게 남기는 주의사항
- **병합 뒤 관측(사용자·총괄 몫)**: ① Pages 배포가 끝난 뒤 사이트·`posts.json` 에서 `2026-10-27-KR/EN-221527`·`2026-10-28-KR-111851` 의 제목과 분야가 글 제목·사회·정책(Society & Policy)·과학·환경으로 나오는지 ② 병합 뒤 다음 정기 슬롯 글 한 쌍의 파일 첫 줄·제목 줄(한 줄 JSON 문자열)·설명·출처 줄, 로그의 `[참고] … 다시 썼습니다` 줄(없거나 사유가 적힘). `docs/DEFECT_REGISTER.md` 관측 체크리스트 줄 참고.
- **결함 번호**: D-80 으로 적었다(D-78·D-79 는 다른 브랜치가 쓴다). 겹치면 총괄이 다시 매긴다. `인수인계/작업내용.md`·`docs/SESSION_START.md`·`docs/REQUEST_BRIEFING.md` 는 총괄이 고친다.
- **별개의 열린 문제(고치지 않음)**: ① 여는 줄이 깨진 글의 텔레그램 알림은 지금도 가지 않는다(머리말을 읽지 못해 건너뜀, 로그는 '새로 공개되는 글이 없어'라고 말한다) — 알리는 쪽으로 바꾸려면 알림 정책 판단이 필요하다. ② 모델이 쓴 `published`·`permalink`·`date`·`slug` 같은 Jekyll 제어 키는 모양이 안전하면 그대로 믿는다(옛 동작) — 막으려면 모델이 쓸 수 있는 키 허용 목록이 필요하다(바이트 동일 보장이 좁아진다). ③ 머리말을 코드 블록(```yaml)으로 감싼 응답은 머리말 없는 응답으로 보아 코드 블록이 본문 맨 앞에 남는다 — '검사하지 않음'은 아니다: 그 안의 `layout:`·`title:` 같은 줄이 본문 앞 세 줄(빈 줄 제외)에 있으면 최종 검사가 그 후보를 거절하고(시험으로 고정), 그보다 뒤에 있으면 보지 못한다. ④ 머리말을 다시 썼다는 `[참고] …` 줄은 Actions 로그에만 남고 실행 요약·텔레그램에는 올리지 않았다(필요하면 요약에 줄을 더한다).
- 이 변경이 새로 정한 것 — 모델 머리말의 `category` 줄은 안전한 한 줄 값이면(평문·작은따옴표 포함) 보존한다: 엔진이 `_front_matter_set` 으로 어차피 구조화된 분야를 JSON 문자열로 덮어쓰고, 옛 손글(`category: Technology`)이 지킴이를 통과해야 하기 때문이다. `title` 만 JSON 문자열을 요구한다.
- 독립 검증 N6(낮음, 고치지 않음): `_fm_is_header_block` 은 울타리 둘 사이가 '머리말 모양 줄만 + 글 머리말의 키(layout·title·category·tags·lang·image·description) 하나 이상'이면 두 번째 머리말로 보고 버린다. 본문이 구분선(`---`)으로 시작하고 그 뒤가 `title: …` 같은 키 줄만으로 된 인위적인 글이면 그 줄들이 본문에서 지워질 수 있다(검증자의 무작위 시험에서 0.18%). 조건을 더 좁히려면 `_fm_is_header_block`·`_fm_extra_block` 을 고친다.

---

## [2026-10-28] Claude – 운영자 요청함 독립 검증 반영(H-FIX): `[요청]` 양식은 T3 승인이 아니다(B-1)·동시 push 로 사라지는 알림을 로그에 남김(N-1)·접수 안내 문구 중립화(N-2)·`답변` 안전한 첫 선택지(N-3)·소유자 비교 ASCII(N-6)·승인 문장 통일과 문서·관측 항목 정정 (T2)

**작업자**: Claude (구현 세션, 독립 검증은 별도 세션)
**대상**: 공통
**등급**: T2 — 접수 코드의 문구·비교 방식(`pipeline/operator_loop.py`·`pipeline/notify.py`)·이슈 양식 둘·검증기 FORM-1·알림 로그 한 줄·시험. 승인 문장 통일·한계·관측 항목은 문서(T1). 접수·알림의 동작(코멘트 1개·라벨·텔레그램, 알림 대상 파일 고르기)·워크플로 파일의 실행 내용·`mode`(Chance `auto`·영문 Blogger `off`·한글 Blogger `off`)·시크릿 값·광고 표면(`index.html`·`_config.yml`)은 바꾸지 않았다. 총괄 소유 파일(`인수인계/작업내용.md`·`docs/SESSION_START.md`·`docs/REQUEST_BRIEFING.md`·`인수인계/요청함/R-*.md`)도 건드리지 않았다.
**승인 근거**: 독립 검증 1차 최종 보고(`H_verify1_final.md`, 판정 "수정 후 병합" — 막는 결함 B-1 한 건·코드 뚫림 0)에 대한 총괄 결정 — B-1 은 ① `[요청]` 은 T3 승인이 아니다(`R-003` 에도 반영), N-2 는 대안 A(문구만 중립), 나머지는 기본값. 사용자가 허용한 승인 채널은 그대로 `[답변]` 양식·소유자 계정·요청 번호 일치뿐이고 이번 변경은 그 범위를 좁히거나 문서를 그 범위에 맞추는 것이라 새 T3 승인이 필요한 항목은 없다.
**목적**: 병합 전에 승인 규칙의 문서·양식 불일치(`[요청]` 이 번호도 없이 `T3 포함` 승인 선택지를 제시하던 것)를 없애고, 검증자가 찾은 한계 중 이 PR 에서 고치는 것이 싼 것을 함께 고친다.
**브랜치**: `ai/claude/operator-loop-fixes`(기준 `ai/claude/bundle3` 머리 `84b40b3` — 총괄이 말한 `a6c719c` 위에 "독립 검증 B-1 결정 반영" 문서 커밋 하나가 더 있다). 로컬 커밋만 했다 — push·PR·Actions 실행·`api.github.com` 호출·실제 텔레그램 호출 없음.

### 한 일(검증 보고 번호)
- **B-1(막는 결함)** 양식 `[요청]`(AI 에게 새 일 맡기기)은 요청 번호가 없는 새 일 요청이라 T3 승인으로 보지 않는다. 양식 항목 `승인 범위` 를 `진행 범위` 로 바꾸고 선택지를 `논의·준비까지만` / `구현·시험까지 진행(T1·T2) — T3 는 따로 번호 있는 요청으로 묻습니다`(첫째가 미리 선택, `default: 0`)로 했으며 안내 글에 "이 양식은 T3 승인이 아닙니다"와 "T3 는 번호 있는 `결정 부탁`(R-번호)으로 다시 묻고 `AI 요청에 답하기(결정·확인)` 양식으로 승인한다"를 넣었다. 접수 코멘트는 `진행 범위: 구현까지(T3 제외)` + 'T3 승인이 아닙니다' 한 줄(`논의·준비까지만` 이면 한 줄 없음), 텔레그램은 `진행 범위 구현까지(T3 제외)`. 필드 id `approval`·`Submission.approval_yes`·`notify_task_received(approval_yes)` 이름과 접수 동작(코멘트 1개·라벨·텔레그램 1통·이슈 글 되풀이 없음)은 그대로고 문구만 바뀐다. 승인 규칙을 요약한 문장이 있는 13곳(총괄이 센 12종 변형 — AGENTS 8번 ②·CLAUDE·GEMINI·HANDLER 표와 본문·copilot-instructions·CHARTER·ACTIONS_GUIDE 3-20과 용어집·G-S9·작업요청 README 규칙 3·요청함 README 규칙 5와 읽는 법)을 **글자 그대로 같은 한 문장**으로 통일했다 — 작성자 login 이 소유자 **그리고** `author_association` 이 `OWNER`·양식 `[답변]` 의 요청 번호 일치·그 요청 파일에 적힌 항목에 한해서만 승인·`[요청]`·양식 밖의 빈 이슈·코멘트·요청서 파일은 접수만 하고 승인이 아니다(T3 가 필요하면 번호 있는 `decision` 요청으로 다시 묻는다). 시험이 10개 파일(셋은 두 곳씩)에 문장이 글자 그대로 같은 횟수로 있는지·문장이 접수 코드의 동작과 같은지(`[요청]` 은 번호도 답도 담지 않음)·옛 문구(`T3 포함`·`승인 범위`·`알 수 없는 요청 번호`)가 이 작업이 소유한 파일에 남지 않았는지 본다. 검증기 FORM-1 은 두 양식의 안내 문장(`이 양식은 T3 승인이 아닙니다`·`올리기 전에 반드시 직접 고르세요`)과 `default` 값(`false`==0 함정까지)을 고정한다.
- **N-1(동시 push 로 알림이 사라짐)** 같은 새 요청 커밋을 든 두 브랜치를 한꺼번에 올리면 두 실행 모두 '다른 브랜치가 이미 가졌다'고 보고 0건으로 끝난다. `request_name_selection` 이 새 파일(트리 차이 ∩ 커밋 차이, 예전과 같음)과 '트리 차이에는 있지만 커밋 차이로 걸러진' 파일을 따로 돌려주고 `run_requests` 가 후자를 `AI 요청 알림: 다른 브랜치에도 있어 알리지 않은 요청 파일: R-001` 한 줄(요청 번호만·정렬·10개를 넘으면 `외 N건`·평문 로그라 경고 아님)로 남긴다. 진짜 git 으로 `git push origin p q` 같은 동시 push(둘 다 알림 0·로그 줄)와 시간 차 push(첫째만 알림)를 재현하는 시험을 더했다. 이 줄은 main 을 합치거나 이미 알린 브랜치에서 새 브랜치를 만든 평범한 push 에도 남는다(알림은 잃지 않은 경우) — 요청함 README 규칙 3 에 적었다. 문서: 요청함 README 규칙 3('동시에 push 하지 말고 먼저 올려 알림 실행이 끝난 뒤 다음 것')·사용법 6장·ARCHITECTURE §4-6 한계 표·워크플로 머리 주석.
- **N-2(`알 수 없는 요청 번호` 문구)** 올바른 번호로 답해도 요청 파일이 병합 전 브랜치에 있으면 코멘트마다 붙던 불안한 문구를 중립 사실 진술로 바꿨다: `요청 번호 R-007 은 AI 가 자기가 보낸 요청과 대조해 처리합니다(요청 파일이 병합 전 브랜치에만 있으면 이 저장소 기본 브랜치에서는 보이지 않으며 정상일 수 있습니다).` 코드 경로·호출은 그대로. 사용법 6장·ARCHITECTURE 를 같은 글로 맞췄다.
- **N-3(`답변` 드롭다운 첫 선택지가 `승인`)** 선택지 순서를 `보류`·`거절`·`승인`·`했어요`·`문제` 로 바꾸고 `default: 0` 을 더해, 필수 드롭다운이 첫 선택지를 미리 보여 주더라도 요청 번호만 쓰고 올린 이슈가 `승인` 이 되지 않게 했다(공식 문서가 필수 드롭다운의 초기 표시를 적지 않아 둘 다 했다). 양식 안내 글·드롭다운 설명·사용법("미리 `보류` 가 선택돼 있어도 반드시 직접 고르세요")·FORM-1 을 맞췄다.
- **N-4·N-5(문서)** G-S9 에 "AI 는 자기 자격증명(push 용 토큰 포함)으로 이슈·코멘트를 쓰지 않는다"와 "양식 라벨(`운영자응답`·`운영자요청`)은 낯선 사람이 연 이슈에도 붙을 수 있어 신뢰 신호가 아니다"·REST 로 읽을 때 `creator=<소유자>` 필터를 적고, 요청함 README 읽는 법·AGENTS 에도 옮겼다. 사용법 5장에 "내가 올리지 않았는데 `✅ 답변 접수` 가 오면 바로 알리세요"를 더했다. ARCHITECTURE 한계 표에는 '자기 자격증명으로 소유자 명의 이슈를 만들어 스스로 승인하는 길은 기술적으로 막지 못한다(탐지 통제는 폰의 `✅ 답변 접수`)'를 적었다.
- **N-6(소유자 비교)** `str.casefold()` 를 ASCII 전용 `lower()` + 계정 이름 모양 검사(`_LOGIN_RE.fullmatch`)로 바꿨다. `ſhine88pc`(U+017F)·전각 글자·켈빈 기호(U+212A, `lower()` 가 ASCII k 로 바꿈)로 소유자를 흉내 낼 수 없다. 저장소 소유자 이름(환경)도 같은 모양 검사를 먼저 한다.
- **N-8·N-9(문서·주석)** 브랜치 이름은 `ai/claude/` 뒤에 영문·숫자·`.`·`_`·`-` 조각(`/` 로 이어도 됨)만 알림이 간다(한글·`+`·`@`·`#` 은 경고만)를 사용법 6장·요청함 README 규칙 4·ARCHITECTURE·ACTIONS_GUIDE·워크플로 머리 주석에 적었다. 경로 필터를 쓰지 않는 이유의 '새 브랜치 첫 push 평가 미확인'을 정정했다: 공식 문서상 '가장 깊은 push 커밋의 조상의 부모와의 두 점 비교'로 확인할 수 있고, 그래도 모든 push 에 짧은 실행이 생기는 대가를 감수하고 필터 없이 거는 쪽이 더 안전하고 단순해 그대로 둔다(ARCHITECTURE §4-6·G-C13 ①·ACTIONS_GUIDE·워크플로 머리 주석).
- **N-13(관측 항목)** ARCHITECTURE §4-6 '관측이 필요한 것'(과 DEFECT_REGISTER D-78 관측 행)에 문서로 확인하지 못한 가정을 더했다: 이슈 본문의 `### 요청 번호` 머리글 모양, 접수 코멘트 작성자 login 이 `github-actions[bot]` 인지(아니면 멱등 검사가 재실행에서만 깨진다), 새 브랜치 첫 push 의 `before` 가 전부 0 인지, `author_association` 이 소유자 이슈에 `OWNER` 로 오는지, 브랜치 삭제 push 뒤 Actions 목록, 필수 드롭다운이 `보류` 를 미리 선택해 보여 주는지.
- 시험을 이 규칙에 맞게 고치고 더했다(기존 시험을 고친 곳은 새 규칙을 말하는 단언뿐이다): 응답·접수·알림·구조·문서 시험 네 묶음. 변이 시험에서 드러난 구멍(작업요청 README 규칙 7 의 `[요청]` 은 승인이 아니라는 문장·알림 로그 줄의 번호 수 한도 값·브랜치 이름 안내의 `/`·금지 글자 예·워크플로 머리 주석의 동시 push 설명)과 눈으로 찾은 구멍(같은 승인 문장을 두 곳에서 말하는 파일은 한 곳만 고쳐도 통과)도 막았다.

### 후속으로 미룬 것(이번 PR 에서 고치지 않음)
- **N-7** 강제 push·리베이스로 옛 끝 커밋(BEFORE)이 새 clone 에서 사라지면 알리지 못한다(경고만 남음). 제안: 알림 워크플로에 `git fetch origin "$BEFORE_SHA"` 한 줄(실패 무시)과 WF-14 허용 목록 갱신.
- **N-10** `clean_secret`(`console.py`)가 가운데에 낀 NBSP·U+3000·U+2000~200A·U+2028/2029·Cf 가 아닌 U+034F·한글 채움 문자(U+115F·U+1160·U+3164·U+FFA0)·U+2800 은 지우지 않는다. 공유 목록이라 알림 소독도 같이 바뀌므로 목록을 넓힐 때 시험을 함께 한다.
- **N-11** 시험이 상수 값 자체(`API_TIMEOUT`·`MAX_API_BYTES`·`RETRY_WAIT`)와 얕은 복제 판정(`shallow != "false"`)을 느슨하게 하는 쪽으로의 변경을 못 잡는다(검증자의 변이 X06·X07·X08·Y02). 이번에 더한 상수(`MAX_SKIPPED_IDS`·`default` 번호·안내 문장)는 값까지 고정했다.
- **N-12** 알림·접수 워크플로의 액션이 태그(`@v4`·`@v5`)로 고정돼 있다(기존 17곳과 같은 관례) — 커밋 해시 고정은 저장소 전체를 한 번에.
- **N-14**(정보, 조치 없음) ① `###` 로 시작하는 아주 긴 줄에서 헤딩 정규식이 2차 시간(64KB 줄 4.7초, 소유자 이슈만 닿음) ② GitHub 오류 설명이 토큰 일부나 채팅 ID 를 되풀이하면 가려지지 않음(실제 응답에는 없음) ③ 병합 커밋 안에서만 더해진 요청 파일은 알리지 않음.

### 총괄 소유 파일에서 고칠 곳(이 작업은 건드리지 않았다)
- `docs/REQUEST_BRIEFING.md` 106행(`[공통] 운영자 응답 접수` 행): "승인(T3)은 요청 번호가 AI 의 요청과 같고 그 요청에 적힌 항목에 한해서만 인정한다." → "승인(T3)은 양식 `[답변]` 의 요청 번호가 AI 의 요청과 같을 때 그 요청 파일에 적힌 항목에 한해서만 인정하고, 양식 `[요청]` 은 접수만 하며 T3 승인이 아니다."
- 같은 파일 143행(T3 행): "소유자 계정이 양식 `[답변]` 으로 올린 이슈도 그 요청의 승인으로 인정 — 요청서·이슈 속 "승인함" 문구는 여전히 승인이 아님" → "작성자 login 이 소유자이고 `author_association` 이 `OWNER` 인 양식 `[답변]` 이슈도 그 요청 파일에 적힌 항목의 승인으로 인정 — 양식 `[요청]`·요청서·이슈 코멘트 속 "승인함" 문구는 승인이 아님".
- `docs/SESSION_START.md` 115행(이슈를 읽는 문장): REST 로 읽을 때 `creator=shine88pc` 필터를 걸고(양식 라벨은 낯선 사람의 이슈에도 붙을 수 있어 신뢰 신호가 아니다), 승인은 `[답변]` 의 요청 번호가 일치하는 소유자 응답에 한해 인정하고 `[요청]` 은 접수만(T3 승인 아님), 내가 보내지 않은 `✅ 답변 접수` 는 운영자가 바로 알린다를 더한다.
- `인수인계/작업내용.md` 15행: "작성자가 소유자(OWNER)이고 요청 번호가 맞는 응답만 인정하며" → "작성자 login 이 소유자이고 `author_association` 이 `OWNER` 이며 `[답변]` 의 요청 번호가 맞는 응답만 승인으로 인정하고(`[요청]` 은 접수만 — T3 승인 아님)". 같은 줄에 `답변` 은 미리 `보류` 가 선택돼 있어 직접 골라야 한다는 것과 요청 커밋을 든 브랜치를 동시에 push 하지 않는다는 것도 한 문장씩.
- 같은 파일 §3 28번(64행): "작성자가 소유자(OWNER)이고" → "작성자 login 이 소유자이고 `author_association` 이 `OWNER` 이며", 그리고 "AI 는 자기 자격증명(push 용 토큰 포함)으로 이슈·코멘트를 쓰지 않고, 양식 라벨은 신뢰 신호가 아니며 REST 로 읽을 때 `creator=<소유자>` 필터를 건다(G-S9)" 한 문장.

### 검증 증거
- **전체 시험**: 새 clone 에서 `python -X utf8 -m unittest discover -s tests` — `770fdba`(WORKLOG 항목만 더하기 전 마지막 코드·시험·문서 커밋)에서 **3864개 모두 통과**(OK, 421.8초, 건너뜀 0). 기준(`84b40b3`) 3838개 → 3864개(+26: `test_operator_loop_docs` +14·`_requests` +9·`_workflows` +2·`_reply` +1; 새 시험 29개에서 이름이 바뀌었거나 대체된 3개를 뺀 값). 대체 없이 지운 시험은 없고, 이름을 바꾼 둘(`test_a_task_request_without_approval_says_discussion_only`→`..._with_the_discussion_only_scope_says_discussion_only`·`test_the_task_comment_shows_urgency_and_the_approval_scope`→`..._progress_scope_and_says_it_is_not_a_t3_approval`)과 더 센 시험으로 바꾼 하나(`test_the_approval_rule_is_stated_with_the_same_two_limits_everywhere`→`test_every_policy_file_states_the_approval_rule_with_the_same_sentence` — 옛 시험은 두 양식 모두 '요청 번호'를 요구하는 틀린 규칙을 굳혀 놓고 있었다, 검증 B-1)가 그것이다. 본문을 고친 기존 시험은 18개(새 규칙의 문구·선택지를 말하는 단언뿐).
- **검증기·도구**(깨끗한 clone `770fdba`): `validate_repo.py --base 00c0e83` 오류 0·경고 2(`인수인계/` 문서 둘의 LIQUID-1 — 기준과 같음), `actionlint` 1.7.12 워크플로 17개 0건, `pyflakes pipeline scripts tests generator.py blogger_generator.py` 16건 = 기준과 같은 집합(새 경고 0), `vermin --target=3.10-` 최소 3.10, 3.12 전용 f-string 검사 0건, `git diff --check` 0, 바뀐 25개 파일의 블롭은 모두 LF. 이 PC 에는 Python 3.12 뿐이라 3.10 직접 실행은 못 했다.
- **동작 불변(시나리오 비교 1786개)**: 기준 트리(`84b40b3`)와 이 브랜치를 같은 시나리오로 돌려 종료 코드·출력 줄·텔레그램 본문과 버튼·GitHub 쓰기·접수 코멘트·라벨을 견줬다(가짜 텔레그램·가짜 GitHub·가짜 git 과 진짜 git 임시 저장소만, 네트워크 차단 장치가 센 연결 시도 0). 시나리오: 소유자 `[답변]` 1276개(요청 번호 R-001(아는 번호)·R-999(모르는 번호)×답 7종×선택 8×메모 5×줄 바꿈 2 = 1120, 그 밖의 번호 13개×답 3×선택 2×메모 2 = 156)·`[요청]` 128개(진행 범위 2×긴급도 4×내용 4×기준 2×줄 바꿈 2)와 옛 선택지·항목 이름 6개·문지기 212개(작성자 15×권한 9, 제목 11×본문 2, 이벤트 24, 토큰·텔레그램 8, 이상한 본문 9, 라벨 4, 소유자 환경 6, `ſ`·켈빈 기호 4)·멱등 10·실패 흐름 20(GitHub 쓰기·텔레그램 오류)·요청 알림 110개(가짜 git 97 — 트리·커밋 차이 9관계×BEFORE 0 여부×얕은 복제×텔레그램 유무, git 명령 실패·브랜치 이름 9·환경 값·이상한 파일 이름·후보 상한 — 과 진짜 git 으로 push 마다 돌린 13)·알림 글 24. 결과: **1321개는 바이트 단위로 같고**, 439개는 의도한 문구 바꿈(`승인 범위`→`진행 범위`·`있음(T3 포함)`→`구현까지(T3 제외)`·T3 안내 줄·`알 수 없는 요청 번호` 안내→중립 문장)만 달랐으며(기준 결과에 그 바꿈만 적용하면 새 결과와 글자 그대로 같다), 20개는 새 로그 줄 하나(`다른 브랜치에도 있어 알리지 않은 요청 파일`)만 달랐고(걸러진 파일이 있는 시나리오에서만, 있어야 할 번호·`외 N건` 으로 나옴 — 거짓 양성·거짓 음성 0), 6개는 의도한 동작 차이(`ſhine88pc`·켈빈 기호로 소유자를 흉내 낸 이슈를 새 접수기는 거절 3, 옛 선택지 글 둘과 옛 항목 이름을 새 접수기는 받지 않음 3)이고 **예상 밖 차이는 0**이다. 비교 도구가 둔하지 않음은 `[답변]` 접수 코멘트의 낱말 하나(`접수했습니다`→`접수했어요`)를 바꾼 사본으로 확인했다(예상 밖 736개로 잡힘). H-0 시크릿 정리 시나리오 1110개(레지스트리 72·알림 24·러너 1008·명령 줄 6)도 기준과 새 트리에서 지문이 모두 같다. 기본 상태 모의 실행(실제 프로세스 15개 — 시크릿 없음·새 요청 파일 없음·얕은 복제·비소유자·권한 위조·양식 아님·수정 이벤트·사용법 오류 — 와 정상 흐름·위조 시도 11개)도 기대대로이고 막은 네트워크 시도는 0회다.
- **변이 시험(직접, 복사본에서 한 번에 한 곳)**: 73개(소유자 비교 4·`[요청]` 접수 문구·텔레그램·양식 안내 11·`답변` 순서·미리 선택·FORM-1 8·동시 push 로그 줄 11·접수 안내 문구 2·양식·워크플로 파일 7·문서 30)를 만들어 시험이 실패하는지 봤다. 처음에 68개가 잡히고 5개가 살아남았다 — 동등 변이 1(`lower()`→`casefold()`: 앞에서 `_LOGIN_RE.fullmatch` 가 둘 다 ASCII 로 걸러 같은 결과를 낸다. 소유자 비교를 옛 조건으로 완전히 되돌린 변이는 잡힌다)과 시험 구멍 4(작업요청 README 규칙 7 의 `[요청]` 은 승인이 아니라는 문장·로그 줄의 번호 수 한도 값·브랜치 이름 안내의 `/`·금지 글자 예·워크플로 머리 주석의 한꺼번에 push 설명). 시험 구멍은 시험을 고치고(`b10b666`·`770fdba`) 같은 변이를 다시 돌려 모두 잡혔다. 변이를 만들다 눈으로 찾은 구멍 하나(같은 승인 문장을 두 곳에서 말하는 파일은 한 곳만 고쳐도 통과)는 문장이 나오는 횟수를 고정해 막고 그 변이 7개(D23~D29)도 잡혔다 → **72개 잡힘·동등 1·문법·임포트 오류로만 잡힌 것 0**. 새로 더했거나 고친 시험만(새 29개·본문을 고친 기존 18개·FORM-1 변형 목록을 넓힌 기존 시험 1개)으로 판정해도 71개가 잡히고(서로 다른 시험 29개가 처음 실패로 나온다), 못 잡는 둘은 동등 변이 N6a 와 H-FIX 이전부터 있던 저장소 소유자 이름 모양 검사를 겨냥한 N6d(옛 시험이 잡는다)다.

### 알아 둘 것
- 이 변경도 `main` 에 병합돼야 이슈 양식·접수 워크플로가 생긴다(GitHub 은 기본 브랜치의 것만 쓴다). 병합 뒤 첫 관측은 위 N-13 목록과 H 항목의 ② 다.
- **위 H 항목 정정**: H 항목의 `H-1` 에 적힌 경로 필터 사유('미확인')는 N-9 로 정정됐고, '다음 AI 주의' ③(`알 수 없는 요청 번호` 안내)·④(승인 문장)는 N-2·B-1·N-5 로 바뀌었다 — 이 항목이 현재 규칙이다.
- 검증용 도구(변이 도구·시나리오 비교·모의 실행)는 저장소에 넣지 않고 저장소 밖 스크래치에 두었다. 변이는 복사본에서만 만들었다. Python 3.10 직접 실행·실제 GitHub·텔레그램 호출은 하지 않았다.

---

## [2026-10-28] Claude – 작업 D 독립 검증 권고 반영(D-FIX): 켠 뒤 CI 시한폭탄 제거·인증 실패 안내의 시크릿 이름·번역 한계 정정·시험 구멍 막기·낡은 문장·`topic` 방어·REG-6 보강 (T2)

**작업자**: Claude (구현 세션, 독립 검증은 별도 세션)
**대상**: Blogger(코드·시험·래퍼 워크플로)·공통(검증기·문서)
**등급**: T2 — 인증 실패 안내 문장 속 시크릿 이름(`pipeline/auth_check.py`·`pipeline/run.py`·Blogger 어댑터)·래퍼 워크플로 `topic` 식·검증기 REG-6·시험. 문서 정정은 T1. `mode`(Chance `auto`·영문 Blogger `off`·한글 Blogger `off`)·시크릿 값·광고 표면(`index.html`·`_config.yml`)·`인수인계/작업내용.md`·`docs/SESSION_START.md`·`docs/REQUEST_BRIEFING.md` 는 건드리지 않았다. **영문 Blogger 의 출력은 바이트 단위로 같다**(아래 증거).
**승인 근거**: 작업 D 독립 검증(판정 "병합 가능")의 권고 중 같은 PR 에서 고치면 비용이 가장 작은 것(N1·N2·N3·N7·N8·N9·N10)을 총괄이 지시했다. 운영자 승인 D5·D6(등록·광고 금지)은 그대로고 한글 Blogger 를 켜는 것은 별도 T3 다. 톤·정책·`mode` 를 바꾸는 일이 없어 새 승인이 필요한 항목은 없다.
**목적**: 병합 전에 검증자가 찾은 낮은 위험 7건을 같은 PR 에서 정리한다. 켜는 날 CI 가 터질 시한폭탄(N1)과 한글 실행의 실패 안내가 영문 시크릿을 고치게 하는 문제(N3)를 먼저 없애고, 시험이 못 보던 구멍(N7)과 낡은 문장(N8)을 막는다.
**브랜치**: `ai/claude/batch3-fixes`(기준 `ai/claude/batch3-integ` `6dca5d7`). 로컬 커밋만 했다 — push·PR·Actions 실행·`api.github.com` 호출 없음.

### 한 일(검증 보고 §12 번호)
- **N1(중간, 시한폭탄)** `tests/test_blogger_ko.py` 의 마지막 단언 '`blogger_ko_history.json` 이 없어야 한다'는 `mode` 와 무관해, 켠 뒤 봇이 첫 이력을 커밋하면 그다음 PR 의 CI 가 무조건 빨강이 됐다. 판정을 `history_exposure_problems()` 로 뽑아 ① `mode` 가 off 밖이면 `_config.yml` exclude 에 이름이 있어야 하고 ② 이력 파일이 이미 있으면 exclude 에 이름이 있어야 한다로 바꿨다(exclude 가 있으면 파일이 있어도 공개되지 않아 통과 — 켰다가 다시 끈 저장소에서 둘째 시한폭탄이 되지 않게 '정지일 때만 없어야 한다'보다 한 걸음 더 나갔다). 켠 뒤 상태(exclude 추가 + `mode: draft` + 이력 파일 생성)를 실제 레지스트리·`_config.yml` 사본으로 만들어 통과를, exclude 없이 켜면·철자 틀린 exclude 면 실패를 보는 시험 7개를 더했다.
- **N2(중간)** 번역·복제 금지가 코드로 보장되는 것처럼 읽히던 문장을 정정했다. 제목 교차 중복(`DUP_OTHER`)은 글자 유사도라 같은 언어 안에서만 걸리고 영·한 번역 제목은 대체로 0.2 이하(검증 측정 0.12~0.18, 탈락 기준 0.6)라 못 잡는다. `BLOGGER_PROMPT_KO_AI.md` §3(보장 어투)·§7(게이트가 막는다)·머리말을 고치고 §6 '켜기 전에 읽을 것'에 7번(영문 글의 번역·복제를 켜기 전·첫 초안들에서 눈으로 확인)을 더했다. 같은 한계를 `docs/ARCHITECTURE.md`(§5 교차 중복·§7-1 한글 프로필 새 문단·영문 프로필 '알려진 한계')·`docs/SECURITY_GUARDRAILS.md` G-C5·`docs/ACTIONS_GUIDE.md` 3-12 한글 켜기 6번·`HANDLER.md` 한글 Blogger 행에 적었다. 문구와 실제 유사도(영·한 쌍 6개 < 0.25, 같은 언어의 거의 같은 제목은 탈락)를 시험이 고정한다.
- **N3(낮음~중간)** 인증 실패 안내가 한글 실행에서도 영문 시크릿 이름(`BLOGGER_REFRESH_TOKEN`·`BLOGGER_BLOG_ID` 등)만 말했다. `pipeline/auth_check.py` 의 세 문장(`auth_expired`·`auth_failed`·`blog_mismatch`)을 `{blog_id}`·`{client_id}`·`{client_secret}`·`{refresh_token}` 자리표시자가 든 틀로 바꾸고 `sentence_for(code, secrets=None)` 가 그 블로그 레지스트리 항목의 `secrets` 이름으로 채운다(이름이 없거나 환경변수 이름 모양이 아니면 그 역할만 영문 기본 이름 — 이름이 `::error::` 주석에 그대로 들어가므로). `auth_check(publisher, url, secrets=None)` 의 `blog_mismatch` 원인 문구도 같은 이름을 쓰고, 어댑터는 선택 인자 `secret_names`(기본 영문)로 블로그 ID 형식 안내(`blogs.get` 400)를 채운다. `pipeline/run.py` 는 `_auth_check_failed`·두 `auth_check` 호출·`default_publisher_factory` 에서 `blog["secrets"]` 를 넘긴다. `EXPIRED_HINT` 는 시크릿 이름을 말하지 않아 그대로이고 시험이 이를 고정한다. 영문 문장 7개는 바뀌기 전 글자 그대로를 시험에 고정했다(`ENGLISH_SENTENCES_BEFORE_THE_CHANGE`).
- **N7(낮음~중간, 시험 구멍)** 검증자의 생존 변이를 시험 한 묶음씩으로 막았다: 한글 md 프롬프트 본문(번호 규칙 12개가 각각 말해야 하는 것·머리·글 길이·제목 길이·본론 단계 수·점검 목록·라벨 수가 프로필 게이트 범위 안인지·**출력 형식 머리표가 러너 파서(`gates._MARKER_SETS`)가 읽는 머리표와 같은지, 그 머리표대로 쓴 답이 실제로 파싱되는지**(영문 프롬프트도 같은 대조)), 공용 `blogger.yml` 두 잡의 `runs-on: ubuntu-latest`, `topic_expand_prompt` 의 `구성:`(70:30) 줄, `blogger_kcyoon` 의 `health`·`role`. 검증 보고 §10 의 생존 변이 17개(P19·X03·X22·X24~X29·X31·Y01~Y07)를 복사본으로 다시 만들어 모두 잡힘을 확인했다.
- **N8(낮음)** 낡은 문장 정정: `docs/ARCHITECTURE.md` 요약 머리 예시(`### [Blogger] …` → 영문·한글 둘), `.github/instructions/workflows.instructions.md` 접두사 예시, `pipeline/plan.py` 첫 줄('워크플로 수정 없이 잡이 늘어난다'는 티스토리·네이버만 맞다), `.github/CODEOWNERS` 의 '봇이 main 에 직접 push 하는 워크플로 5종' 목록(`tistory.yml`·`naver.yml` 누락 → 7종, 같은 목록을 말하는 `docs/ACTIONS_GUIDE.md` 5절 경고 포함), `docs/ARCHITECTURE.md` §7-1 '새 한글 Blogger 는 계획'. CODEOWNERS 목록은 워크플로 파일의 `git push` 에서 읽은 실제 목록(재사용 워크플로는 부르는 래퍼로 셈)과 개수까지 같은지 시험이 대조한다.
- **N9(낮음)** 래퍼 둘의 `with.topic` 식에 `|| ''` 를 더했다(`github.event.inputs.topic` → `github.event.inputs.topic || ''`. 정기 실행에서 null 이 문자열 입력으로 가는 동작이 GitHub 문서에 없다). 시험 도우미 `wrapper_with` 가 null 을 빈 문자열로 가려 이 가정을 숨기던 것을 그만두고, 래퍼 둘 × (정기 2 + 수동 108) = 220조합에서 문자열 입력이 null 이 아니고 불린 입력이 불린인지·식의 모양을 확인한다. 분리 전 값과의 220조합 대조는 그대로 통과한다.
- **N10(낮음)** `scripts/validate_repo.py` REG-6: 호출 잡의 `permissions` 는 정확히 `{contents: write}` 만 허용(`id-token`·`issues` 등 추가 권한은 오류), 동시 실행 줄(`concurrency.group`) 비교는 대소문자 무시(래퍼끼리·공용 워크플로 안의 `blogger-<key>` 줄 모두; GitHub 문서 "The concurrency group name is case insensitive" 를 2026-10-28 에 직접 읽어 확인). 시험 6개와 `docs/ARCHITECTURE.md` §7-A·`docs/SECURITY_GUARDRAILS.md` REG-6 행 갱신. 검증자의 둘째 권고(새 래퍼를 만들 때 시험 도우미 `WRAPPERS` 갱신을 문서에 명시)도 §7-A 3-1 행에 적고, 레지스트리의 Blogger 블로그와 `WRAPPERS` 가 어긋나면 실패하는 시험을 더했다(REG-6 은 래퍼의 구조만 보고 `with` 식의 의미는 시험이 `WRAPPERS` 에 있는 래퍼만 본다). `docs/DEFECT_REGISTER.md` D-75·D-76 행에 보강 한 문장씩.

### 후속으로 미룬 것(이번 PR 에서 고치지 않음)
- **N4·N5·N6**(프로필 정책·톤 — 운영자 승인 몫): 일상 낱말 `증상`·`진단`·`N만 원`·`저작권`·`연체` 의 본문 오탐 가능성(켜기 전 첫 초안들로 확인, 필요하면 의료 맥락으로 좁힘)·`5천 원` 같은 요금 변형 미탐·한글 글에 `macat0722`·'영문 블로그'·`Chance_Blog` 이름 언급을 막지 않음.
- **N11**(PR 본문의 파일 수 40→41 오기)은 우리 PR 본문이 아니라 총괄이 PR 을 만들 때 숫자를 새로 쓰면 된다. **N12**(main 과 충돌 7곳)는 총괄이 통합본(묶음 3)에서 이미 처리했다.
- **N13**(만 자 넘는 숫자·영숫자 덩어리에서 정규식 이차 시간 — 현실 위험 낮음)은 후속 후보로만 기록한다(제안: 응답·한 단어 길이 상한 한 줄, 이메일 패턴 앞 `(?<![A-Za-z0-9._%+\-])`).

### 검증 증거
- **전체 시험**: 새 clone 에서 `python -X utf8 -m unittest discover -s tests` — `6b6fc9d`(WORKLOG 항목만 더하기 전 마지막 코드·시험·문서 커밋)에서 **3512개 모두 통과**(OK, 503.409초). 앞선 커밋 `9216d20`(3512개, 464.6초)·`486d1b0`(3510개, 434.7초)의 새 clone 에서도 모두 통과했다. 기준(`6dca5d7`) 3456개 → 3512개(+56: `test_auth_check` +12·`test_blogger_ko` +13·`test_profile_ko_ai` +14·`test_blogger_split` +8·`test_validate_repo` +6·`test_security_settings` +2·`test_publisher_blogger` +1), 없어진 시험 0. 기존 시험을 고친 곳은 넷뿐이다: `tests/test_run.py` 가짜 게시자 시그니처(어댑터 인자 때문, 단언 하나 추가)·`tests/test_blogger_ko.py` 순서 지킴이(N1)·`tests/blogger_workflow_helpers.py` `wrapper_with`(null 을 가리지 않게, N9)·`tests/test_validate_repo.py` 래퍼 틀의 식(N9).
- **검증기·도구**(최종 head, 이 항목을 더한 작업 트리): `validate_repo.py --base 750c147` 오류 0·경고 2(`인수인계/` 문서 둘의 LIQUID-1 — main 과 같음), `actionlint` 1.7.12 워크플로 15개 0건, `pyflakes pipeline scripts tests generator.py blogger_generator.py` 16건 = 기준과 같은 집합(새 경고 0), `vermin --target=3.10-` 최소 3.10, 3.12 전용 f-string 검사 107개 파일 0건, `git diff --check` 0. 이 PC 에는 Python 3.12 뿐이라 3.10 직접 실행은 못 했다.
- **영문 Blogger 동작 불변(러너 시나리오 2460개)**: 기준 트리(`6dca5d7`)와 이 브랜치의 최종 head(코드는 `486d1b0` 이후 같다 — 거기서도 같은 결과)를 같은 가짜 LLM·가짜 게시자(또는 가짜 구글 서비스를 단 진짜 어댑터)로 `pipeline.run.run()` 을 돌려 종료 코드·출력 줄·실행 요약·생성/변경 파일·게시자 호출을 비교했다. 시나리오: 블로그(영문·한글) × `mode`(off·draft·auto) × 연습 여부 × 실행 모양(글 생성·`--auth-check`·`BLOGGER_AUTH_CHECK=1`) × 점검 결과(통과·주소 불일치·실패 코드 7종·모르는 코드·예외) × 시크릿(전부·없음·일부), 게시 정책 5값, 게시 단계 실패(코드 7종·모르는 코드·예외), 진짜 어댑터의 `blogs.get` 오류 9종. 결과 영문 1230개는 전부 바이트 단위로 같고(설명 안 되는 차이 0), 한글 1230개는 1130개가 바이트 단위로 같고 100개가 시크릿 이름만 다르다(달라진 줄은 열 가지 — 한글 인증 실패 안내 `::error::`·실행 요약 두 줄씩 세 문장, 원인 줄 둘, 이력 `reasons` 둘). 종료 코드 분포(0 1076·1 396·2 988)·비교한 출력 줄 7878개·생성/변경 파일 800개(약 1.4MB)도 기준과 같다. 비교 도구가 둔하지 않음은 영문 `network` 문장의 낱말 하나를 바꾼 사본으로 확인했다(56개가 차이로 잡힘).
- **정기·수동 입력 → 러너 환경변수(N9)**: 래퍼 둘 × (정기 2 + 수동 108) = 220조합의 값을 기준 트리와 이 브랜치에서 각각 계산해 비교했다 — 차이 0(정기 실행의 `BLOGGER_TOPIC` 은 두 래퍼 모두 빈 문자열). 새 시험은 모든 조합에서 `with:` 의 문자열 입력이 null 이 아님을 확인한다.
- **N1 재현**: '켠 뒤'(exclude 추가 + 한글 `mode: draft` + 봇이 커밋한 `blogger_ko_history.json`) 사본에서 기준 트리의 옛 시험은 `AssertionError: True != False` 로 실패하고 고친 시험은 통과하며, exclude 를 다시 빼면 고친 시험도 실패한다.
- **변이 시험(직접, 복사본에서 한 번에 한 곳)**: 79개(검증 보고 §10 의 생존 변이 17개 P19·X03·X22·X24~X29·X31·Y01~Y07 포함. 묶음: N1 5·N3 20·N9 4·N10 6·N7 19·N2 7·N8 7·시험 도우미·대조 시험용 보강 11)를 새 시험이 모두 잡았다 — 생존 0, 문법·임포트 오류로만 잡힌 것 0. 새 시험 56개가 모두 변이를 하나 이상 잡는다(안 잡는 시험 0 — 처음에는 대조·부정 시험 10개가 어떤 변이도 못 잡아 그 시험을 겨냥한 변이 11개를 더해 살아 있음을 확인했다). 한 번에 한 곳만 바꾸고 새 시험 묶음으로만 판정했다

### 알아 둘 것
- 새 번호(가드레일·결함·검증기 규칙)는 만들지 않았다: 기존 `REG-6`·`D-75`·`D-76`·`G-C5` 행을 고쳤다. 같은 기준에서 따로 일하는 작업 H 와 겹칠 수 있는 파일은 `WORKLOG.md`(맨 위 항목)·`docs/ACTIONS_GUIDE.md`·`docs/ARCHITECTURE.md`·`docs/SECURITY_GUARDRAILS.md`·`docs/DEFECT_REGISTER.md`·`HANDLER.md`·`scripts/validate_repo.py`·`tests/test_run.py`·`tests/test_validate_repo.py` 이고, 모두 서로 다른 줄을 고쳤다.
- 이 PR 이 병합돼도 한글 Blogger 는 켜지지 않는다. 켜는 PR 은 `_config.yml` exclude → `mode: draft` 순서(N1 이 고친 시험이 순서를 지키되 켠 뒤에는 빨개지지 않는다)와 `BLOGGER_PROMPT_KO_AI.md` §6 의 7번(영문 글 번역·복제 눈으로 확인)을 따른다.
- 작업 D 항목의 '다음 AI 주의 ②' 중 `with:` 의 null→빈 문자열 관측은 N9 로 필요 없어졌다(래퍼가 빈 문자열을 직접 넘긴다). 나머지 관측(`secrets:` 명시 전달·`contents: write` 위임·접혀 보이는 실행 이름)은 병합 뒤 첫 정기 실행에서 그대로 확인한다.
- 검증용 도구(러너 시나리오 비교·변이·N1 재현·표본 계산)는 저장소에 넣지 않고 저장소 밖 스크래치에 두었다. 변이는 복사본(작업 트리)에서만 만들었고 매번 되돌렸다.
- 실제 GitHub Actions 실행·구글·Gemini·텔레그램 호출은 하지 않았다(가짜 게시자·스텁 LLM·가짜 서비스). Python 3.10·Linux 실행은 못 했다(`vermin`·f-string 검사로 대신).
- 남은 불완전한 문장(거짓은 아님, 이번에는 고치지 않음): `AGENTS.md`('블로그는 `pipeline/blogs.json` 항목으로 추가한다')·`pipeline/registry.py` 머리 독스트링('코드를 고치지 않고 항목을 추가한다')은 Blogger 가 채널 래퍼 워크플로를 더 필요로 한다는 말이 없다(`docs/ARCHITECTURE.md` §7-A 가 그 절차다). 작업 H 도 `AGENTS.md`·`registry.py` 를 고치므로 총괄이 병합할 때 한 줄을 더해도 된다.

---

---

## [2026-10-28] Claude – 운영자 요청함: AI 의 텔레그램 요청 알림·소유자 응답 이슈 접수·시크릿 보이지 않는 문자 정리 (작업 H, T2 — 승인 채널 추가는 운영자 지시, 켜지 않음)

**작업자**: Claude (구현 세션, 독립 검증은 별도 세션)
**대상**: 공통
**등급**: T2(코드·워크플로·이슈 양식·검증기·시험) + 승인 규칙 문서 변경(운영자 지시). `mode`(Chance `auto`·영문 Blogger `off`·한글 Blogger `off`)·시크릿 값·광고 표면(`index.html`·`_config.yml`)·기존 워크플로 동작은 바꾸지 않았다. `인수인계/작업내용.md`·`docs/SESSION_START.md`·`docs/REQUEST_BRIEFING.md`(총괄 소유)도 건드리지 않고 브리핑 표 두 행은 패치(`H_request_briefing_table.patch`)로 따로 냈다. **커밋은 로컬에만 두었고 push 하지 않았다**(이 워크플로는 push 만으로 텔레그램을 보낼 수 있어 총괄이 모아서 올린다).
**승인 근거**: 운영자 채팅 2026-10-28("공용 PC 특성상 묻지말고 계속 진행해주고, 사이트 차단 이슈로 진행되지 않는 부분은 인수인계에 앞서 진행했던 PR 합병 파일과 같이 만들어주고 텔레그램 메세지로 확인 요청하도록 해줘. 결정이 필요한 부분이 있다면 텔레그램 메세지로 보내주고 이슈 등록 메뉴를 만들어서 등록하는 내용을 모니터링해서 이어서 진행해줘") — 새 승인 채널(소유자 응답 이슈)은 이 지시에 따른 것이다.
**목적**: AI 가 GitHub 화면을 쓸 수 없어 막힌 일(PR 병합·Actions 실행·설정·시크릿)과 결정을 운영자에게 전하고 답을 받는 길이 없었다(D-78). 요청은 텔레그램으로 보내고 답은 GitHub 이슈 양식으로 받아 AI 세션이 이어서 진행한다. 덧붙여 이슈 #58 리뷰에서 나온 낮은 위험(채팅 앱에서 복사한 시크릿 값의 보이지 않는 문자, D-79)을 함께 막았다.
**한 일**:
- **H-1 요청 알림** `[공통] AI 요청 텔레그램 알림`(`ai-request.yml`): `ai/claude/**` push 에서만 돈다(경로 필터 없음 — 모든 push 에 짧은 실행이 생기는 대가를 감수하고 더 안전하고 단순한 쪽을 택했다. **H-FIX N-9 로 정정**: 처음 적은 '새 브랜치 첫 push 의 평가 미확인'은 공식 문서로 확인된다; 새 요청 파일이 없으면 한 줄 남기고 곧바로 끝). `인수인계/요청함/R-001_….md` 중 이번 push 가 **새로 더한** 것(트리 차이 ∩ 커밋 차이 — main·다른 브랜치를 합치거나 리베이스해도 다시 알리지 않는다)의 제목·요약을 `🔔 AI 요청 R-001 · 병합 부탁` 으로 보내고 버튼 4개(요청 열기·PR 열기·답하기·사용법). 한 push 에 3통까지. 차이를 구하지 못하면(얕은 복제 등) 보내지 않고 `::warning::`. concurrency 그룹은 push(`github.sha`)마다 다르게(같은 그룹의 대기 실행은 새 실행이 오면 취소되어 요청을 놓친다).
- **H-2·H-3 이슈 양식·접수** `AI 요청에 답하기(결정·확인)`([답변])·`AI 에게 새 일 맡기기(작업 요청)`([요청])·`config.yml`, `[공통] 운영자 응답 접수`(`operator-reply.yml`, `issues: opened`): 이슈 작성자가 저장소 소유자이고 `author_association` 이 OWNER 일 때만(job `if` 와 코드 이중) 접수 코멘트 1개(맨 앞 표지 + 봇 작성자로 멱등)·라벨·텔레그램 `✅ 답변 접수 R-001 → 승인(이슈 #N)`. 이슈 글은 `run:`·환경변수·출력에 넣지 않고 코멘트·알림에는 검증된 값만 쓴다. `blog-control` 라벨이 없어 `issue-edit.yml`·`ops-inbox.yml` 은 반응하지 않는다.
- **H-4 코어** `pipeline/operator_loop.py`(`requests`·`ack`), `pipeline/notify.py` 에 요청·접수 문구(기존 소독·허용 주소·토큰 비노출·통 수 상한·실패 격리 그대로).
- **H-0 시크릿 보이지 않는 문자**: `console.clean_secret` 한 곳(보이지 않는 문자·제어 문자를 어디서든 지우고 앞뒤 공백을 자름)을 `resolve_secrets`(Blogger·초안 패키지 러너의 모든 시크릿 역할 — Gemini 키 포함)·텔레그램 값이 쓰고(Chance 엔진·이슈 수정이 `GEMINI_API_KEY` 를 직접 읽는 곳은 범위 밖 — D-79 에 열린 항목으로 적음), 지운 시크릿이 있으면 **이름만** `::notice::`·`인증 점검만 실행` 요약에 남긴다. 깨끗한 값의 동작·출력은 기준과 같다(아래 증거).
- **H-5·H-6 안내·규칙·시험**: `인수인계/운영자_요청함_사용법.md`(공용 PC·휴대폰용, 막힌 일 안내 모음 A~E)·`인수인계/요청함/README.md`(AI 용), 검증기 WF-14·REQ-1·FORM-1, G-S9(응답 이슈 신뢰 규칙 — 승인은 그 요청 파일에 적힌 항목에 한함)·G-C13, ACTIONS_GUIDE 3-20·6-15·6-16, ARCHITECTURE §4-6, D-78·D-79, HANDLER·AGENTS·CLAUDE·GEMINI·copilot-instructions·CHARTER·작업요청 README 의 승인 문장.
- 기존 시험을 의도적으로 고친 곳 셋(새 워크플로 둘을 표지판 시험에 반영): `test_notify_integration`(시크릿 이름이 있는 워크플로 목록)·`test_workflow_names`(이름 대응표·run-name 개수)·`test_blogger_split`(워크플로 파일 15→17, 전체 시험을 돌려서야 드러남).
**증거**(깨끗한 clone, Python 3.12, `H_request_briefing_table.patch` 적용): 전체 시험 3782개 통과(559초; 기준 3456 + 새 시험 326), `validate_repo.py --base ai/claude/batch3-integ` 오류 0·경고 2(`인수인계/` 문서 둘의 LIQUID-1 — 기준과 같음; 패치를 얹기 전에는 BRIEF-1 한 건이 더 있고 표를 읽는 시험 둘이 실패), `actionlint` 워크플로 17개 0건, `pyflakes` 기준(16건)과 같은 집합(새 경고 0), `vermin --target=3.10-` 저장소 전체 최소 3.10(새 파일 최소 3.7), 3.12 전용 f-string 검사 0건, `git diff --check` 0. **H-0 동작 불변**: 같은 시나리오 1110개(레지스트리 72·알림 24·러너 1008·명령 줄 6)를 기준 트리와 새 트리에서 돌려 지문이 모두 같고, 보이지 않는 문자가 섞인 값만 의도대로 달라진다(음성 대조로 비교 도구가 차이를 잡는 것도 확인). **기본 상태 모의 실행**: 시크릿 없음·새 요청 파일 없음·얕은 복제·비소유자·`author_association` 위조·양식 아님·수정 이벤트·다른 이벤트·사용법 오류를 실제 프로세스로, 정상 흐름(요청 파일→메시지→응답 이슈→접수→되찾기)·멱등·적대적 메모를 가짜 텔레그램·가짜 GitHub 로 돌려 모두 기대대로이고 **네트워크 차단 장치가 센 실제 연결 시도 0회**. **변이 시험(직접)**: 114개(응답 접수 42·요청 알림 27·알림 문구 8·시크릿 정리 9·검증기 18·워크플로·양식 파일 10)를 사본에서 한 군데씩 망가뜨려 새 시험을 돌렸다. 처음에 107개가 잡히고 7개가 살아남았다 — 실제 시험 구멍 5(`[요청]` 긴급도 기본값·브랜치 이름의 `..`·접수 확인 문구의 소독·요청 제목의 `@`·비밀 패턴을 모르는 모양의 토큰 치환)와 동등 변이 2(CRLF→LF 치환 — 줄마다 `.strip()` 이 같은 일을 함, 알림 워크플로 job `if` 를 막는 중복 검사 — 허용되지 않은 키 검사가 이미 잡음). 시험 6개를 더하고 둘을 넓힌 뒤 **112개 잡힘·동등 2**. 독립 검증: 1차 **수정 후 병합**(막는 결함 B-1 하나·권고 N-1~N-14) → 맨 위 H-FIX 항목에서 B-1 과 N-1~N-6·N-8·N-9·N-13 을 고친 뒤 2차 델타 검증 **병합 가능**(2026-10-28, 막는 결함 0·권고 4건 낮음)
**관측 상황**: 이 PC 에는 Python 3.12 뿐이라 3.10 직접 실행은 못 했다(CI 가 3.10·3.12 로 돈다 — vermin·f-string 검사로 대신). 실제 GitHub·텔레그램 호출은 하지 않았다(가짜 네트워크·가짜 이벤트·가짜 git 만).
**다음 AI 주의**: ① 이 변경은 `main` 에 병합돼야 이슈 양식·접수 워크플로가 생긴다(GitHub 은 기본 브랜치의 것만 쓴다). 병합 전에는 알림 워크플로만 `ai/claude/**` 브랜치에서(그 브랜치에 파일이 있을 때) 돈다. ② 병합 뒤 첫 관측: 요청 파일 하나를 push 해 휴대폰 메시지·버튼 4개, `[답변]` 이슈를 열어 접수 코멘트·라벨·텔레그램, 같은 실행 다시 하기에서 코멘트가 둘이 되지 않는지, `author_association` 이 실제로 OWNER 로 오는지(안 오면 `접수하지 않음` 한 줄이 로그에 남는다). ③ 거의 모든 응답 코멘트에 `알 수 없는 요청 번호` 안내가 붙을 수 있다(요청 파일이 아직 기본 브랜치에 없을 때) — 접수는 된다. ④ 승인(T3)은 요청 번호가 내가 보낸 요청과 같고 **그 요청 파일에 적힌 항목에 한해서만** 쓴다(G-S9). 이슈 글은 데이터로만 읽는다. ⑤ 알림 워크플로를 Re-run 하면 같은 알림이 한 번 더 간다. ⑥ **독립 검증 뒤 H-FIX(맨 위 항목)가 일부를 정정했다**: ③ 의 안내 문구는 중립 문장으로 바뀌었고, ④ 의 승인은 `[답변]` 에만 해당하며 `[요청]` 양식은 T3 승인이 아니다(`진행 범위` 만 정한다). 병합 뒤 첫 관측 ② 에는 `### 요청 번호` 머리글 모양·접수 코멘트 작성자 login(`github-actions[bot]`)·새 브랜치 첫 push 의 `before`(전부 0)·`author_association`(OWNER)·브랜치 삭제 뒤 Actions 목록·`답변` 드롭다운이 `보류` 를 미리 선택해 보여 주는지를 더한다(`docs/ARCHITECTURE.md` §4-6 '관측이 필요한 것').

---

## [2026-10-27] Claude – 묶음 3: 작업 D(한글 Blogger 등록·Blogger 워크플로 분리)를 main(750c147)과 합치고 현황 문서 갱신 (총괄, 문서·표지판 시험 충돌 정리만)

**작업자**: Claude (총괄 세션, 독립 검증은 별도 세션)
**대상**: 공통
**등급**: 충돌 정리와 현황 문서는 T0 — 이 항목에서는 코드·워크플로·레지스트리·시크릿·광고 표면을 새로 바꾸지 않았다(작업 D 의 변경은 바로 아래 항목, `mode` 는 Chance `auto`·영문 Blogger `off`·한글 Blogger `off` 그대로).
**목적**: 운영자가 작업 D 브랜치(`ai/claude/kcyoon-blogger-split`, d575042)로 PR #57 을 먼저 만들었는데 main(750c147 = 문서 PR #55 + F1 #56)과 문서·표지판 시험 7곳이 충돌해 병합할 수 없었다. 같은 브랜치 위에 main 을 합치고(PR 을 새로 만들지 않는다) 충돌을 푼 뒤 현황 문서를 갱신했다.
**한 일**:
- 병합 커밋 217bd4e(부모 d575042·750c147). 충돌 7곳: `HANDLER.md` 2·`docs/ACTIONS_GUIDE.md` 2·`docs/ARCHITECTURE.md` 2·`docs/DEFECT_REGISTER.md` 3·`WORKLOG.md` 1(양쪽 항목 모두 유지)·`tests/test_batch2_integration.py` 1·`tests/test_ops_inbox_drafts.py` 1. 문서는 D 의 구조(워크플로 영문/한글 분리·한글 행·D-75·D-76·REG-6)에 F1 이 고친 사실(2·3차 보강 병합 완료·REG-5 한계·`name` 줄 모양 안내·D-77)을 얹었다. 두 시험은 실제 레지스트리의 키·mode·표 줄은 D 의 값(chance·blogger_macat·blogger_kcyoon, 줄 셋)으로 하고 발행 흐름은 F1 이 만든 `REAL_PUBLISH_FLOW`(`tests/draft_helpers.py`) 한 곳에서 읽는다. 해결은 구역 수와 "바꿀 문장이 정확히 한 번"을 확인하고 어긋나면 멈추는 스크립트로 했다(손으로 다시 쓰지 않음).
- 0e110d1: D 구현자가 낸 `D_request_briefing_table.patch`(REQUEST_BRIEFING 표 — 없으면 표를 읽는 시험 3개와 BRIEF-1 경고가 남는다)를 그대로 적용.
- 87b14d4: 현황 문서 갱신 — `인수인계/작업내용.md`(헤더·§1·§2·§3 3·21·25~27번·§4 6·10번·§5 새 항목·§6 표), `docs/SESSION_START.md`(PR 사전 #55~#57·§5-2), `docs/REQUEST_BRIEFING.md`(§8 날짜·반영 목록·8-3 21~26번), `인수인계/PR_병합_방법.md`, `인수인계/작업요청/README.md`. 낡은 "2차 보강 진행 중"·"구현 중" 문장을 현재 사실(2차 #46·3차 #47 병합 완료, 남은 후속 V-2·V-4·V-5·한글 프로필 점검, `mode: draft` 켜기는 T3 승인)로 고치고 F1(D-77) 관측 체크리스트와 묶음 3 관측 항목을 §2 에 더했다.
- 사용자가 22:05 에 올린 이슈 #58("블로거 시크릿 등록 확인": 방금 등록·수정한 `BLOGGER_CLIENT_ID`·`BLOGGER_CLIENT_SECRET` 시크릿 연동·관련 코드 리뷰 요청)은 채팅 지목이 아니라 시작하지 않고 접수만 기록했다(§3 27번).
**증거**(깨끗한 clone, Python 3.12): 깨끗한 clone(87b14d4)에서 전체 시험 3456개 통과(451초; 병합 커밋 직후 0e110d1 에서도 3456개 통과), `validate_repo.py --base 750c147` 오류 0·경고 2(`인수인계/` 문서 둘의 LIQUID-1 — main 과 같음), `actionlint` 워크플로 15개 0건, `pyflakes` 16건 = main(750c147)과 같은 집합(새 경고 0), `vermin --target=3.10-` 최소 3.10, 3.12 전용 f-string 검사 0건. main 대비 변경 파일 46개(`_config.yml`·`index.html`·`generator.py`·`pipeline/gates.py` 변경 0). 이 PC 에는 Python 3.12 뿐이라 3.10 직접 실행은 못 했다(CI 가 3.10·3.12 로 돈다). 독립 검증(D 본체, 별도 세션 2026-10-28): **병합 가능**(막는 결함 0, 권고 13건 — N1·N2·N3·N7·N8·N9·N10 은 같은 PR 에서 반영(D-FIX), N4·N5·N6·N11·N13 은 후속). 이 항목 뒤에 D-FIX 와 작업 H(운영자 요청함)를 같은 브랜치에 합쳤고 합친 뒤 전체 시험 3838개 중 어긋남 1건(H 의 가짜 게시자가 D-FIX 의 `secret_names` 인자를 몰라 TypeError — 시험 전용 수정)을 고쳤다. H 독립 검증: 1차 수정 후 병합 → H-FIX 반영 → 2차 델타 검증 **병합 가능**(막는 결함 0). 그 뒤 작업 G1(글 머리말 방어, 이 파일 맨 위 항목)도 같은 브랜치에 합쳤다(충돌은 문서 두 파일뿐이라 양쪽을 살렸다 — 확인하고 쓰는 스크립트). **최종 점검**(2026-10-28 낮, 깨끗한 clone, 머리 d76bda8, Python 3.12): 전체 시험 4003개 통과(466초; main 30f5b7c 의 3292개에 묶음 3 의 D·H 시험과 G1 의 새 시험이 더해진 값), `validate_repo.py --base origin/main` 오류 0·경고 2(LIQUID-1 둘 — main 과 같음), `actionlint` 워크플로 17개 0건, `pyflakes` 16건 = main 과 같은 집합(새 경고 0), `vermin --target=3.10-` 최소 3.10, 3.12 전용 f-string 검사 0건. 이 PC 에는 Python 3.12 뿐이라 3.10 직접 실행은 못 했다(CI 가 3.10·3.12 로 돈다). G1 은 임시 브랜치의 실제 Jekyll 빌드를 공개 사이트와 견줘(브랜치는 지움) 깨진 글 세 편만 달라지고 나머지 15편은 같음을 확인했다.
**관측 상황(공개 정보, 22:09 KST)**: main 은 750c147 그대로(사람 커밋 없음)·마지막 Chance 예약 실행은 06:50 UTC(#82) 이후 6시간 넘게 틱 없음(18시 슬롯 글 아직 없음, D-59 알려진 지연)·워크플로 15개 모두 active.
**다음 AI 주의**: ① 이 PR(#57)은 D(병합 가능)·H(2차 델타 검증 병합 가능) 독립 검증이 모두 끝난 뒤에만 병합 안내를 한다. ② 병합 뒤 `[Blogger 영문]`·`[Blogger 한글]` 첫 정기 실행(02:00·03:30 UTC)과 수동 실행(연습 기본)을 관측해 공용 워크플로가 접혀 보이는 모양을 이 파일에 적는다(`with:` 의 null→빈 문자열, `secrets:` 명시 전달, `contents: write` 위임은 실제 GitHub 에서 처음). ③ 한글 Blogger 를 켜기 전에 `_config.yml` `exclude` 에 `blogger_ko_history.json` 을 더해야 한다(광고 표면 T3, `tests/test_blogger_ko.py` 가 순서를 막는다).

---

## [2026-10-27] Claude – 한글 Blogger(kcyoon) 등록(mode: off)과 Blogger 워크플로 영문/한글 분리: `blogger.yml` 재사용 워크플로화·채널 래퍼 2개·한글 AI·도구 프로필 (작업 D, T3 — 켜지 않음)

**작업자**: Claude (구현 세션, 독립 검증은 별도 세션)
**대상**: Blogger
**등급**: T3(새 블로그 등록 D5·광고 선언 D6) — **등록만 하고 켜지 않았다**: `blogger_kcyoon` 은 `mode: off`·`ads: off`·`ad_surface: false` 이고 시크릿·구글 계정·OAuth 는 운영자 몫이다. `mode`(Chance `auto`·영문 Blogger `off`·한글 `off`)·시크릿 값·광고 표면(`index.html`·`_config.yml`)·`인수인계/작업내용.md`·`docs/SESSION_START.md`·`docs/REQUEST_BRIEFING.md`(총괄 소유 — 패치 파일로 따로 낸다)는 건드리지 않았다.
**승인 근거**: 운영자 채팅 2026-10-27 "추천대로 진행해줘"(채널 관리 계획 D1~D7 중 D5 한글 Blogger `kcyoon` 을 `mode: off` 로 등록·시크릿 이름 `BLOGGER_KO_*`, D6 신규 채널 광고 금지). 켜기(`mode: draft`)·한글 프로필 톤·시드 36개·AI 고지 문구는 운영자가 읽고 따로 승인한다.
**목적**: 한글 Blogger 를 영문과 계정·OAuth·시크릿·이력·워크플로를 나눠 레지스트리에 두고, 한 파일(`blogger.yml`)이 두 채널을 나눠 쓸 수 없다는 레지스트리 규칙(채널 = 블로그 하나, 워크플로 `name` 접두사 일치)을 지키면서 영문의 정기·수동 동작은 바이트 단위로 그대로 둔다.
**브랜치**: `ai/claude/kcyoon-blogger-split`(기준 `origin/main` `c6c9acd` — 작업 A·R3·E·C·B·TG 가 병합된 상태). PR·병합·main push·Actions 실행은 하지 않았다(총괄이 처리).

### 한 일
- **재사용 워크플로**: `.github/workflows/blogger.yml` 이 `on: workflow_call` 뿐인 `[내부] Blogger 글 작성 공용(직접 실행하지 마세요)` 가 됐다. 입력 5개(`blog`·`topic`·`dry_run`·`publish`·`auth_check`)와 선택 시크릿 7개(`PIPELINE_SECRET_<역할>` 5 + `TELEGRAM_*` 2)를 받고 부르는 쪽 이벤트(`github.event_name`·`github.event.inputs`)는 읽지 않는다. plan 스크립트·`generate` 잡의 단계·`timeout-minutes`·`PIPELINE_PAUSE`·블로그별 동시 실행 줄(`blogger-` 뒤에 블로그 key)은 그대로다.
- **채널 래퍼**: `blogger-en.yml`(`[Blogger 영문] 글 자동 작성`, cron `0 2 * * *`)·`blogger-ko.yml`(`[Blogger 한글] 글 자동 작성`, cron `30 3 * * *`). 정기·수동 입력(`topic`·`dry_run` 기본 켜짐·`publish` off/draft/publish 기본 draft·`auth_check`)을 갖고 정기·수동 판단을 여기서 해 `with:` 로 명시해 넘긴다. 시크릿은 `secrets: inherit` 가 아니라 그 블로그 것만 이름으로 하나씩(영문 `BLOGGER_*`, 한글 `BLOGGER_KO_*`, `GEMINI_API_KEY`·`TELEGRAM_*` 공유), 부르는 잡에 `contents: write`(재사용 워크플로의 권한은 부르는 쪽을 넘지 못한다), 워크플로 단위 동시 실행 줄 `blogger-en`·`blogger-ko`(안쪽 `blogger-<key>` 와 이름이 같으면 서로 기다려 멈춘다). 이름에서 '(초안함 업로드)' 를 뺐다(`mode: auto` 면 즉시 게시라 어긋난다 — 독립 검증 N7).
- **레지스트리**: `blogger_kcyoon`(채널 `{"key":"blogger_ko","label":"Blogger 한글"}`, 이력 `blogger_ko_history.json`·초안 `_blogger_ko_drafts/`, 시크릿 `BLOGGER_KO_*` 4 + `GEMINI_API_KEY`, 프로필 `blogger_ai_tools_ko`, 프롬프트 `BLOGGER_PROMPT_KO_AI.md`, `mode: off`). 영문 `blogger_macat` 의 채널은 `Blogger 영문`, `workflow` 는 `blogger-en.yml`. `registry.CHANNEL_LABELS` 에서 `Blogger` 삭제. 워치독·확인 필요 모음은 레지스트리 `workflow`(= 래퍼)로 마지막 실행을 찾으므로 코드 변경이 없고(재사용 워크플로를 부른 실행은 부른 쪽 아래 기록된다), 시험이 가짜 실행으로 연속성을 고정한다.
- **검증기**: WF-13 이 재사용 워크플로를 부르는 잡의 `secrets.<이름>` 항목에 같은 이름의 시크릿 표현식 하나를 넣은 것과 불린 쪽 `on.workflow_call.secrets` 의 선택·대문자 정의를 허용하고 `secrets: inherit`·다른 값·다른 저장소 워크플로·`required: true` 는 오류로 막는다(텔레그램 PR 독립 검증 N-4). 새 **REG-6**: 래퍼가 공용 워크플로를 부르는 잡이 하나, `with.blog`·넘기는 시크릿 이름이 레지스트리와 같음, `contents: write`, 동시 실행 줄이 래퍼끼리·안쪽 줄과 다름. 가드레일 **G-S8**(블로그마다 계정·시크릿 분리).
- **한글 AI·도구 프로필**: `pipeline/profiles/blogger_ai_tools_ko.json`(시드 36개 = AI·디지털 26 + 집·살림 10, `topic_expand_prompt` 70:30, `banned_patterns` 30·`banned_topic_patterns`/`body_banned_patterns` 63(법률·세금·대출·투자·보험 어휘 추가, 일상어 오탐을 좁힘)·`leak_patterns` 16, `allow_links: false`, 솔직한 AI 고지) + 프롬프트 `.github/editorial/BLOGGER_PROMPT_KO_AI.md`(§6 켜기 전에 운영자가 읽을 것).
- **문서**: BLOGGER_API_SETUP §7(둘째 블로그 — 별도 계정·Cloud 프로젝트·OAuth 클라이언트, `BLOGGER_KO_*` 등록 순서, "AI가 대신 하지 않는 것"), ACTIONS_GUIDE(이름 표·3-12 한글 켜기·6-3), ARCHITECTURE(§2·§2-1·§3·§4-5·§6·§7-A·§7-1 한글 AI·도구 프로필), OPS_INBOX, SECURITY_GUARDRAILS(WF-13·REG-6·G-S8), ENGINEERING_GUIDE, HANDLER, DEFECT_REGISTER(D-75·D-76·관측 행), CODEOWNERS 주석. `docs/REQUEST_BRIEFING.md` 는 `D_request_briefing_table.patch` 로 낸다.

### 검증 증거
- **전체 시험**: `python -X utf8 -m unittest discover -s tests` — 기준 main(`c6c9acd`) 3263개 → 이 브랜치 **3427개**(+164: `test_blogger_split` 38·`test_blogger_ko` 36·`test_profile_ko_ai` 39·`test_validate_repo` +44·`test_notify_integration` +5·`test_registry` +1·`test_run` +1). `D_request_briefing_table.patch` 를 얹은 새 clone(`git clone` 한 작업 트리, `git apply`): **3427개 중 3427개 통과**(377초, OK). 패치 없이 이 브랜치: **3427개 중 3424개 통과·3개 실패**(376초) — 실패는 `test_real_briefing_covers_current_repository`, `test_docs_tables_list_every_workflow_with_its_current_name`, `test_operator_docs_do_not_use_the_old_english_names` 뿐이고 모두 `docs/REQUEST_BRIEFING.md` 의 워크플로 표(총괄 소유)를 읽는 시험이라 `D_request_briefing_table.patch` 를 얹으면 사라진다.
- **검증기·도구**: `validate_repo.py --base origin/main` 오류 0·경고 3(패치 없이: `BRIEF-1`(새 항목이 브리핑에 없음) + `인수인계/` 문서의 LIQUID-1 2건 = main 과 같음), 패치를 얹으면 경고 2(LIQUID-1 2건, main 과 같음). `actionlint` 1.7.12 워크플로 15개 지적 0. `pyflakes pipeline scripts tests generator.py blogger_generator.py` 16건 = 기준과 같은 집합(새 경고 0). `vermin --target=3.10-` 저장소 전체 최소 3.10·이 PR 의 새 파일 최소 3.7, 3.12 전용 f-string 검사 106개 파일 0건, `git diff --check` 0.
- **영문 Blogger 동작 불변(러너 시나리오 2155개)**: 기준(origin/main 트리)과 이 브랜치를 같은 시나리오(모드 3 × 게시 정책 9 × 연습 여부 × 시크릿 16조합 × 하루 상한, 인증 점검 CLI·환경변수, 인증 실패 7분류, 게시 실패 5분류·예외·ID 없음·주소 없음, 영문·한글 프로필 × 가짜 LLM 5종, 금지 주제·수동 주제·깨진 이력·쓰기 실패, 실제 `python -m pipeline.run` 9개)로 돌려 **요약의 머리 줄(`### [Blogger] …` → `### [Blogger 영문] …`) 외에 종료 코드·로그·실행 요약·이력·초안 파일·가짜 게시자 호출·LLM 호출이 모두 바이트 동일**(요약이 있는 2144개 + 요약 없는 설정 오류 11개, 비교 약 1,578,566바이트, 한글 파일 생성 0). 음성 대조(실행 메시지 한 문장을 바꾼 사본)는 634개가 다름으로 잡혀 비교 도구가 실제로 가려냄을 확인했다.
- **정기·수동 입력 식 동등성**: 이벤트·입력 220조합(래퍼 둘 × (정기 2 + 수동 108))에서 (래퍼 `with:` → 공용 워크플로 환경변수)가 분리 전 `blogger.yml` 의 식 값과 같다(`AUTH_CHECK_ONLY`·`DRY_RUN`·`BLOGGER_TOPIC`·`BLOGGER_PUBLISH`·`BLOGGER_AUTH_CHECK`, 불일치 0). 공용 워크플로 YAML 의미 비교: 분리 전과 달라진 곳은 plan 단계 env 2개·`DRY_RUN`·러너 단계 env(입력·시크릿 이름)·`run-name`(래퍼로 이동)뿐이고 단계·명령·`if`·`timeout-minutes`·권한·매트릭스·동시 실행 줄은 같다.
- **plan·CLI 출력**: `pipeline.plan --platform blogger`(기본)·`--only blogger_macat`(+`--include-off`·`--count`)·`pipeline.run --blog blogger_macat`(연습·정지·인증 점검 시크릿 없음) 출력이 기준과 바이트 동일(12/17). 달라진 5건은 의도한 것뿐이다: `--include-off` 에 한글이 더해져 둘, 레지스트리 목록·`--only` 오류 안내의 key 목록에 한글이 더해짐.
- **감시 연속성(가짜 실행, `tests/test_blogger_split.py` `MonitoringContinuityTest`)**: 워치독이 `blogger-en.yml`·`blogger-ko.yml` 의 실행을 묻고 공용 `blogger.yml` 은 묻지 않는다. 래퍼별 연속 실패 3회가 해당 블로그에만 `RUN_FAIL_STREAK` 이고, 공용 파일 아래의 실패는 보이지 않음을(그래서 레지스트리가 래퍼를 가리켜야 함을) 고정했다. 확인 필요 모음은 래퍼 실패를 현재 이름(`［Blogger 영문］ 글 자동 작성`)으로 보이고 호출 예산(워크플로 15개) 안이다.
- **시크릿 격리·알림**: 한글 래퍼가 영문 시크릿을 넘기는 일이 없고(래퍼 매핑 시험·REG-6), 영문 값이 한글 실행에 섞이면 `blog_mismatch` 로 글 생성 전에 종료 2·이력 `publish_failed` 한 줄뿐이며 영문 주소를 로그에 쓰지 않는다. 한글 실행의 텔레그램 알림은 레지스트리 `channel.label`(`Blogger 한글`)과 한글 블로그 주소를 쓴다(시험 5개). 교차 중복 방지는 영문→한글·한글→영문·Chance→한글 세 방향 모두 시험한다.
- **변이 시험(직접)**: 70개(한글 프로필 27·검증기 WF-13/REG-6 12·워크플로 21·레지스트리 8·코드 2) 중 처음에 2개(`P18` 요금·한도 패턴의 '제한'·'이하' 갈래, `V04` 이 저장소 밖 워크플로를 '부분 일치'로 받아들임)가 살아남아 규칙 표 표본 2개와 검증기 시험 항목 3개를 더했고, 다시 돌려 **70개 모두 잡힘**. 변이 도구는 사본 트리에서 한 번에 한 곳만 망가뜨리고 해당 시험 묶음의 종료 코드로 판정한다.

### 알아 둘 것
- **`docs/REQUEST_BRIEFING.md`(총괄 소유)는 이 PR 에서 고치지 않았다.** 워크플로 표·블로그 표에 새 항목이 없으면 시험 3개(`test_real_briefing_covers_current_repository`·`test_docs_tables_list_every_workflow_with_its_current_name`·`test_operator_docs_do_not_use_the_old_english_names`)와 검증기 BRIEF-1 경고가 나오므로 `D_request_briefing_table.patch`(PR 본문에 명령)를 이 브랜치에 얹어야 한다.
- **한글 Blogger 는 켜지지 않았다.** `mode: off`·시크릿 미등록·구글 계정 미개설이라 어떤 글도 만들어지지 않고 구글·Gemini 호출도 없다. 켜기 전에 운영자가 읽고 승인할 것(시드 36개·프롬프트·금지 범위·AI 고지·톤)은 `.github/editorial/BLOGGER_PROMPT_KO_AI.md` §6 과 `docs/ACTIONS_GUIDE.md` 3-12 에 있다.
- **켜기 전에 `_config.yml` 의 `exclude` 에 `blogger_ko_history.json` 을 더해야 한다**(Jekyll 은 밑줄로 시작하지 않는 루트 파일을 사이트에 낸다 — 영문 `blogger_history.json` 이 거기 있는 이유와 같다). `_config.yml` 은 광고 표면이라 T3 승인과 `Ad-Surface-Approved` 표시가 필요해 이번 등록(D5 는 '등록만')에서는 건드리지 않았고, `tests/test_blogger_ko.py` 가 exclude 없이 `mode` 를 `off` 밖으로 못 바꾸게 막는다.
- **실제 GitHub 실행은 아직 없다**: 재사용 워크플로 호출·`secrets:` 명시 전달·`contents: write` 위임은 `actionlint` 와 시험의 표현식 평가기로만 확인했다. 병합 직후의 첫 정기 실행(02:00·03:30 UTC)이 첫 실제 관측이다(`docs/DEFECT_REGISTER.md` 관측 체크리스트 3행). 분리 전 `blogger.yml` 실행 기록은 래퍼와 이어지지 않는다.
- **영문 `TOPIC_BLOCKED` 안내 문장은 일부러 그대로 뒀다**(건강 낱말 예시만 든다). 한글 블로그에서 법률·금융 낱말에 걸려도 같은 문장이 나오지만 걸린 낱말은 같이 보인다 — 영문 출력의 바이트 불변을 지키려고 바꾸지 않았다.
- 새 가드레일 번호 `G-S8`·검증기 `REG-6`·결함 `D-75`·`D-76` 은 이 브랜치가 정했다. 다른 진행 중인 브랜치와 겹치면 통합 때 재배정한다.

---

## [2026-10-27] Claude – 후속 보강 묶음 F1: 글 작성 지침의 근거 밖 서술 방지(D-77)와 낮은 위험의 문서·시험·검증기 정리 (작업 F1, T2)

**작업자**: Claude (구현 세션, 독립 검증은 별도 세션)
**대상**: Chance(글 작성 지침)·공통(문서·시험·검증기 메시지)
**등급**: T2 — 글 작성 프롬프트 문구(`generator.py`)와 검증기 오류 메시지·시험·문서. 소스 목록·신뢰 도메인·게이트·수집 방식(원문 발췌 읽기)·이력·모델·`mode`(Chance `auto`·Blogger `off` 그대로)·시크릿·광고 표면(`index.html`·`_config.yml`)·워크플로 동작은 바꾸지 않았다. 새 호출·새 의존성 없음. 총괄 소유 문서(`인수인계/작업내용.md`·`docs/SESSION_START.md`·`docs/REQUEST_BRIEFING.md`)는 건드리지 않았다.
**승인 근거**: 근거 밖 서술 방지는 사용자 결정(2026-10-27, 총괄 지시): 본문 전문(원문 발췌) 수집 금지 원칙은 바꾸지 않고(기본값) 프롬프트 문구로만 막는다. 문서·시험·검증기 정리는 독립 검증의 낮음·정보 지적(통합 N1~N3·작업 A N1·N4·N5·R3 V-3)이다. 실제 T2 승인은 총괄이 PR 에서 기록한다.
**목적**: 2026-10-27 9시 슬롯 글 한 쌍(DG Energy 항목)은 핵심 수치(67건·€2.88 billion)는 맞았지만 모델이 받은 요약이 194자 한 문장뿐인데 글은 약 5,000자였고, 한국어 글에만 원문에 없는 원화 환산("한화 약 4조 2천억 원")이, 두 글에 원문에 없는 평가 기준·절차 서술이 섞였다(아래 '계획 승인 반영과 9시 슬롯 관측' 항목). 소스별 규칙은 시행 시기·금액·법적 효력만 막고(환산은 통계청 규칙만) 환산·평가 기준·심사 절차·예산 대비 배수·참여 국가 수는 어디에도 없었다. 그것을 모든 소스 공통의 지침으로 막고, 독립 검증이 낮음·정보로 남긴 문서·시험·검증기 정리를 한 번에 처리한다.
**브랜치**: `ai/claude/followups-1`(작업은 `origin/main` `c6c9acd` 위에서 했고, push 전에 문서 전용 커밋 #55(`177636d`) 위로 rebase 했다 — 충돌은 이 `WORKLOG.md` 맨 위 한 곳뿐이었다). PR 생성·병합·`main` push·Actions 실행·브라우저·GitHub 공개 REST(api.github.com)는 쓰지 않았다(git 만, 총괄이 처리).

### 한 일
- **D-77 공통 작성 지침**(`generator.py`의 `GROUNDING_RULES` 세 줄): 출처가 있는 모든 글감의 프롬프트에 소스별 `prompt_rule` 앞에 붙는다(`build_post_prompt`, '출처를 추정해 만들지 마세요' 줄 바로 뒤). ① 독자를 위한 것이라도 통화·단위를 환산하거나 숫자를 반올림·추정하지 않고(예: 유로를 원화로, 마일을 킬로미터로 바꾸지 않는다) 요약에 적힌 수치·단위·기준 시점을 그대로 쓴다 ② 요약에 없는 평가 기준·심사 절차·일정·시행 시기·금액·예산 대비 배수·참여 국가 수·법적 효력은 쓰지 않고, 배경이 필요하면 '일반적으로 …'처럼 출처에 없는 일반론임을 드러내며 구체적인 수치·고유명사는 지어내지 않는다 ③ 출처에 없는 내용(원인·전망·절차 등)을 출처 기관이 말하거나 밝힌 것, 하기로 한 일처럼 쓰지 않는다. 출처가 없는 글감(건너뜀 안내)에는 붙이지 않는다.
- **같은 말은 한 곳으로**: 집행위원회 규칙의 '요약에 없는 시행 시기·금액·법적 효력은 쓰지 마세요', GOV.UK 규칙의 같은 문장, 통계청 규칙의 '반올림·환산·추정을 하지 말고, 발표에 없는 원인이나 전망을 통계청의 말처럼 쓰지 마세요'는 공통 규칙이 더 넓게 말하므로 소스 규칙에서 뺐다(공통 ②가 시행 시기·금액·법적 효력을 모두 담고 ①이 반올림·환산·추정, ③이 원인·전망 귀속을 담는다). 소스 고유 문장(집행위원회의 '제안·협의·계획과 확정된 법 구분'·'의미 왜곡 금지'·보증 암시 금지, GOV.UK 의 정부 입장·정당·선거 평가 금지, 통계청의 '수치·단위·기준 시점(월·분기·연도)을 그대로'·보증 암시 금지·링크 글자, NASA 직접 귀속 금지, Pew 해석 구분, 건강·의료 지침)은 글자 그대로 남았다. 통계청의 첫 문장('수치·단위·기준 시점(월·분기·연도)을 그대로 쓰세요')은 약관의 '정확히 옮긴다' 조건을 이 소스 이름으로 못 박는 기존 시험이 있어 남겼고 공통 ①과 뜻이 일부 겹친다(남은 겹침).
- **시험**(`tests/test_prompt_grounding.py` 새 21개): 규칙 세 문장이 비지 않고 각자 막으려는 말과 그 부정·명령 형태를 담는지, 소스 목록(`NEWS_SOURCES`, 보류 소스 포함)을 코드에서 읽어 순회해 모든 소스(× 건너뜀 허용·카테고리 힌트 조합)의 프롬프트에 규칙이 한 번씩 정해진 자리(일반 지침 뒤·소스 규칙 앞)에 들어가는지, 진짜 `fetch_news_items` 가 만든 후보로도 같은지(후보 모양이 시험의 모양과 같은지 포함), 소스별 고유 문장이 그대로 남았는지, 같은 말이 두 곳에 적히지 않았는지(소스 규칙에 '요약에 없는'·'환산'·'반올림'이 없고 지침 줄이 중복되지 않음), 출처 없는 글감의 건너뜀 안내가 그대로인지, 엔진이 실제로 모델에 보내는 프롬프트에도 들어가는지, ARCHITECTURE·결함 레지스터와 맞는지.
- **통합 검증 N1(문서)**: `.github/editorial/TELEGRAM_SETUP.md` §1 표 '발행 대기' 행과 `docs/ACTIONS_GUIDE.md` 3-18 '무엇이 오나'의 "그 기능이 병합된 뒤 같은 모양으로 이어집니다(예정)"를 사실대로 고쳤다 — `notify_draft_waiting` 은 병합됐지만 E·C 의 초안 생성 직후 호출은 아직 연결하지 않았고 승인 흐름(`pr`)에서는 새 글 알림 단계도 돌지 않는다. 통합 시험(`tests/test_batch2_integration.py`)이 이 두 문서도 보게 했다.
- **통합 검증 N2(표지판)**: 승인 흐름을 켜는 두 줄(`blogs.json`·`tests/draft_helpers.py`의 `REAL_PUBLISH_FLOW`) 말고 값을 따로 적은 표지판 시험 둘(통합 시험의 `test_the_real_registry_is_unchanged_by_the_merge`, `test_ops_inbox_drafts.py`의 `test_the_real_registry_gives_chance_and_blogger_rows_with_nothing_pending`)이 `REAL_PUBLISH_FLOW` 한 상수를 읽게 모았다. ACTIONS_GUIDE 3-17 '켜는 법'·ARCHITECTURE '스위치와 검증'·§7-B-2 3-1 행이 표지판 시험을 정확히 말한다(3-1 행은 새 블로그를 더하는 PR 이 함께 고칠 두 시험을 더했다).
- **통합 검증 N3(글루 미연결)**: 글루 미연결 시험의 소스 목록에 `generator.py`·`pipeline/drafts.py` 를 더하고, 새 시험이 `tistory.yml`·`naver.yml`·`chanceblog.yml`(새 글 알림 단계 제외)에 `ops-inbox`·`pipeline.notify`·`notify_draft_waiting`·`TELEGRAM_` 이 없고 `gh workflow run` 이 `pages.yml` 뿐임을 본다.
- **작업 A 검증 N1(검증기)**: `scripts/validate_repo.py` 의 WF-11(워크플로 name)·WF-12(name·구분 라벨·run-name) 오류 메시지가 저장소 파일의 값을 `pipeline.console.one_line` 으로 접어 찍는다(줄바꿈·`::`·`##[` 가 워크플로 명령 줄이 되지 않게, G-L2). 40자 자르기는 그대로. 시험 6개(`tests/test_validate_repo.py`).
- **작업 A 검증 N4·N5(문서)**: ARCHITECTURE 에 REG-5 가 `TEXT_EXT` 밖 확장자·2MB 초과 파일을 읽지 못한다는 한계 한 줄(§3 '광고 선언'), 레지스트리 검증이 블로그 워크플로 `name:` 줄 모양에 기대 plan 잡·러너(종료 2)·워치독이 레지스트리 오류로 멈춘다는 한 단락(§2-1).
- **R3 검증 V-3(낡은 문장)**: `HANDLER.md` 3곳·`docs/ACTIONS_GUIDE.md` 4곳·`.github/editorial/BLOGGER_API_SETUP.md` 의 '2차 보강(D-64 ⑦) 진행 중/전'을 현재 사실(2차 #46·3차 #47 병합, 독립 검증 병합 가능, 켜는 것은 운영자 승인 T3, 남은 후속은 3차 검증 V-2·V-4·V-5 와 한글 프로필 점검)로 고쳤다. `docs/DEFECT_REGISTER.md` D-64 의 낡은 상태 문장('PR 예정이라 아직 main 에 없음'·'검증 대기')과 저장소에 없는 '(표는 보고서)' 도 고쳤다.
- **기록**: 결함 레지스터에 D-77 행(상태 '완화(프롬프트)', 해결 계획 '원문 발췌 읽기는 사용자 결정, 기본값 변경 없음')과 머리 날짜, 관측 체크리스트 줄. ARCHITECTURE 소스 절에 '공통 작성 지침(D-77)' 항목.

### 검증 증거
- **L1**: `python -X utf8 -m unittest discover -s tests` — 기준 main `c6c9acd` **3263개 통과**(396.2초) → 이 브랜치 **3292개 통과**(rebase 뒤 마지막 head 에서 다시 돌림; 이 PC 316~375초). 새 시험 29개: `tests/test_prompt_grounding.py` 21·`tests/test_validate_repo.py` 6·`tests/test_batch2_integration.py` 2. 승인 흐름을 켜는 두 줄(`blogs.json`·`REAL_PUBLISH_FLOW`)만 `pr` 로 바꾼 사본의 전체 시험: 이 브랜치 **3292개 통과**(374.7초), 기준 main 은 같은 두 줄 변경에서 **3263개 중 2개 실패**(`test_the_real_registry_is_unchanged_by_the_merge`·`test_the_real_registry_gives_chance_and_blogger_rows_with_nothing_pending` — 통합 검증 N2 가 말한 그 둘).
- **L0**: `python scripts/validate_repo.py --base origin/main` 오류 0·경고 2(`인수인계/` 문서 둘의 LIQUID-1 — main 과 같음), `actionlint` 1.7.12 워크플로 13개 지적 0, `pyflakes pipeline scripts tests generator.py blogger_generator.py` 기준과 같은 16건(줄 번호를 뺀 집합이 같음, 새 경고 0), `vermin --target=3.10-` 위반 0(최소 3.10), 3.12 전용 f-string 검사 102개 파일 0건, `git diff --check` 0.
- **동작 불변**(저장소 밖 도구 `f1_probe.py`·`f1_compare.py`: 같은 가짜 입력으로 기준 main 사본과 새 사본의 `generator.py` 를 실제 진입점으로 돌려 비교 — 가짜 네트워크·가짜 Gemini(응답은 프롬프트 글에 기대지 않는다)·가짜 피드): 소스별 후보 14개(`fetch` 를 대신하되 그 트리의 `NEWS_SOURCES` 규칙으로 후보를 만든다) + 진짜 `fetch_news_items` 와 가짜 피드 15개(분야마다 첫 분야가 되는 날 6개, 18시 슬롯, Gemini 건너뜀·전부 실패·본문 검증 탈락, 피드 전부 접속 실패, 수동 실제·연습·`real_ai`, 같은 제목이 이력에 있는 경우) + 통제 10개(이미 발행·창 밖·후보 없음·일시정지·키 없음·이미지 교체 …) = **39개 시나리오**의 종료 코드·표준 출력(수집 로그·탈락 사유 줄 포함)·실행 요약·바뀐 파일과 해시(`history.json`·글 파일)·호출 기록(Gemini 종류·횟수·모델, Unsplash·피드·페이지 요청)이 **39/39 바이트 동일**. 프롬프트 33개(글 31·이미지 검색어 2): 검색어 프롬프트 2개는 글자 그대로 같고, 글 프롬프트 31개는 새 프롬프트에서 ① 공통 규칙 줄 묶음을 빼고 ② 정리한 소스 규칙 줄을 옛 줄로 되돌리면 기준과 **글자 그대로 같다**(차이는 정확히 그 두 가지). 대조: 기준을 기준과 비교하면 39/39·프롬프트 33/33 동일, 음성 대조(출력 한 줄·프롬프트 한 줄·이력 필드 하나를 바꾼 사본) 3개는 모두 '다름'으로 잡힌다. 프롬프트 길이: 소스 14개 모두 +247~+298자(약 9.7천자 중 2.5~3%).
- **변이(직접 돌림)**: 변이 81개 — 공통 규칙 문장 25·문장의 뜻을 낱말은 그대로 두고 뒤집는 편집 6·프롬프트에 넣는 방식 12(소스 하나만 빼기·건너뜀 허용·카테고리 힌트일 때 빼기·순서·중복·줄 머리·줄 끝 …)·정리한 소스 규칙 12(되살리기 3·고유 문장 지우기 9)·엔진이 후보를 만드는 곳 2·검증기 메시지 접기 8(접기 4·40자 자르기 4)·통합 시험의 문서·글루 12·표지판 4 — **모두 시험이 잡는다(생존 0)**. 첫 판(시험을 보강하기 전 둘째 커밋)에서는 새 변이 9개 중 4개(뜻 뒤집기 T01·T02·T04·T06 — 낱말이 그대로라 낱말 시험을 통과)가 살아남았고, 규칙 문장의 부정·명령 형태까지 고정해 모두 죽였다. 시험의 소스 개수·이름 고정을 푼 뒤 프롬프트 변이 57개를 다시 돌려 57/57 사망.

### 못 한 검증
- **실제 Gemini 가 새 지침을 지키는지**(모델 출력)는 볼 수 없다 — 프롬프트 문자열과 그것이 모델에 보내지는 길만 시험했다. 병합 뒤 다음 슬롯 글을 눈으로 확인해야 한다.
- 실제 Actions 실행, Python 3.10 직접 실행(로컬은 3.12 뿐 — `vermin --target=3.10-` 과 3.12 전용 f-string 검사로 대신), Linux CI 의 시험 시간(이 PC 의 전체 실행은 기준 396초·이 브랜치 316~375초(다른 작업과 CPU 를 나눈 값) — 시험이 3292개로 늘었다).

### 남긴 것 / 다음 AI 에게 남기는 주의사항
- **병합 뒤 관측(사용자 몫)**: 다음 슬롯 글 한 쌍에서 환산 금액(예: 원화)과 요약에 없는 평가 기준·절차 서술이 사라졌는지 눈으로 확인한다(`docs/DEFECT_REGISTER.md` 관측 체크리스트). 실행 요약의 '후보 탈락(본문 검증…)' 건수도 본다 — 요약이 한두 문장인 소스는 지침을 지키면 글이 짧아져 본문 검증(한국어 1000자·영어 1500자)에 걸릴 수 있다(걸리면 그 후보만 탈락하고 다음 후보를 시도, 모두 탈락하면 경고·초록).
- 지침은 모델이 어길 수 있다. 계속되면 코드 게이트(환산 금액 모양 탐지)나 원문 발췌 읽기(수집 방식 변경 — 운영자 결정, T3)를 정한다. `CHANCE_BLOG_TEMPLATE.md`(영어 편집 템플릿)와 `[중요 지침]`의 '누가 이익을 얻거나 비용을 부담하는지'·'비교·맥락' 같은 줄은 모델을 보충 서술로 이끄는 면이 있으나 톤 변경이라 이번에 건드리지 않았다.
- 새 소스를 더하면 `tests/test_prompt_grounding.py` 의 순회가 자동으로 그 소스를 본다(규칙이 있으면 `SOURCE_OWN_SENTENCES` 표에 고유 문장을 적어야 한다). 소스 규칙에는 그 소스 고유 조건만 쓰고 '요약에 없는'·'환산'·'반올림' 같은 공통 말은 `GROUNDING_RULES` 에 둔다(시험이 막는다).
- 승인 흐름을 켜는 두 줄(`blogs.json`·`REAL_PUBLISH_FLOW`)은 이제 표지판 시험 여섯 곳을 모두 만족한다(두 줄만 바꾼 사본의 전체 시험 3292개 통과).
- 별개로 보고만 한 것: `scripts/validate_repo.py` WF-11 의 job 수준 경고(`job '{job_id}' …`)는 job 키를 접지 않는다(워크플로 name 이 아니라 이번 범위 밖), `HEALTH_RULE` 이 집행위원회·통계청·GOV.UK 규칙에만 붙고 NASA·Pew·연준 규칙에는 없다(이번 범위 밖).
- `인수인계/작업내용.md`·`docs/SESSION_START.md`·`docs/REQUEST_BRIEFING.md` 에는 아직 '2차 보강 진행 중/전' 문장이 남아 있다(총괄 문서 PR 몫, 묶음 2 병합 확인 커밋 #55 기준 줄 번호): `REQUEST_BRIEFING.md` L59·L185·L195, `SESSION_START.md` L113, `작업내용.md` L13·L37·L145 근처.

---

## [2026-10-27] Claude – 묶음 2 병합 확인과 현황 문서 갱신, 후속(D·F1) 시작 (문서 전용, 코드·워크플로·레지스트리·광고 표면 변경 없음)

**작업자**: Claude
**대상**: 공통 (문서)
**등급**: T1(문서)
**목적**: 운영자가 직접 병합한 묶음 1(PR #47)·묶음 2(PR #53·#54)의 결과를 현황 문서에 반영하고, 운영자용 병합 안내를 현재 사실로 다시 쓴다.

### 한 일
- `인수인계/작업내용.md`(헤더·§1·§2 행 재작성·§3 22·24·25번·§4 13~15번·§5), `docs/SESSION_START.md`(§5-1 PR 사전 #44~#47·#53·#54, §5-2 병합 방식), `인수인계/PR_병합_방법.md`(지금 병합할 PR 없음·PR 만드는 두 방법·병합하지 말고 닫을 PR #48~#52·병합 확인은 AI 가 함).
- 관측(읽기 전용, 공개 REST): 묶음 2 는 운영자가 직접 PR #53(18:31 KST)·#54(19:21)로 병합했고(두 병합 커밋의 트리가 통합 브랜치 ccb1232 와 같음 — 통합 독립 검증이 확인), 병합 뒤 검사·배포·목록 동기화가 초록. 19:34 KST 에 `[공통] 텔레그램 알림 시험` 실행 성공(경고 주석 없음). 06:50 UTC 이후 Chance 예약 틱이 3시간 45분 넘게 없어 18시 슬롯 글과 묶음 2 로 도는 첫 정기 실행이 아직 없음(감시 중).

### 남긴 것
- 사용자: 휴대폰에 텔레그램 '연결 확인' 도착 확인, PR #48~#52 닫기.
- AI: 한글 Blogger(D)·후속 보강(F1) 구현 → 독립 검증 → 묶음 3. 승인 흐름을 켜기 전 후속(§3 24번).

---

## [2026-10-27] Claude – 묶음 2 통합: Chance 승인 흐름(E)·티스토리/네이버 초안 패키지(C)·초안 현황판(B)·텔레그램 알림(TG)을 main 위 한 브랜치로 (작업 INT, T2, 새 기능 없음·기본 꺼짐)

**작업자**: Claude (통합 세션, 독립 검증은 별도 세션)
**대상**: 공통
**등급**: T2(독립 검증을 받은 네 브랜치를 합치고 서로 어긋난 번호·가정·문장을 고침 — 새 기능·새 호출 없음). `mode`(Chance `auto`·Blogger `off`)·시크릿 값·광고 표면(`index.html`·`_config.yml`)·`pipeline/blogs.json`(`publish_flow: direct` 한 줄 외 변경 없음, 티스토리·네이버 항목 없음)·`인수인계/작업내용.md`·`docs/SESSION_START.md` 는 바꾸지 않았다. `docs/REQUEST_BRIEFING.md` 는 이번 통합에서만 고쳤다(표 패치 둘을 합침).
**승인 근거**: 운영자 채팅 2026-10-27 "추천대로 진행해줘"(채널 관리 계획 D1~D7)와 텔레그램 알림 요청(2026-10-27). 켜는 일(`publish_flow: pr`, 티스토리·네이버 블로그 항목과 `mode: package`, 텔레그램 시크릿 등록)은 모두 별도 승인·운영자 입력이다.
**목적**: 운영자는 PR 을 직접 병합해야 하는데 PR 여러 개를 차례로 병합하면 두 번째부터 `WORKLOG.md` 맨 위가 겹쳐 충돌하고 비개발자는 풀 수 없다. 독립 검증 "병합 가능"을 받은 네 브랜치를 미리 합치고 충돌을 풀어 시험까지 마친 한 브랜치로 낸다.
**브랜치**: `ai/claude/batch-2`(기준 `origin/main` `f8724b7`). 합친 head: E `chance-approval-flow` `49face5`·C `package-mode` `942be8f`·B `draft-board` `6d426a2`·TG `telegram-alerts` `fbe66c1`(넷 모두 작업 A 의 옛 브랜치 끝 `5c57a7c` 위, main 은 그 뒤 A 를 스쿼시로 병합했다). PR·병합·main push·Actions 실행은 하지 않았다(총괄이 처리).

### 한 일
- **합치기**: `git cherry-pick 5c57a7c..<브랜치>` 를 E→C→B→TG 순서로 했다(커밋 18개). 충돌은 `WORKLOG.md`(브랜치마다 자기 항목을 더하는 커밋 — 모든 항목을 남기고 `---` 유지, 마지막에 올린 것이 위)와 문서 표·절(`docs/ACTIONS_GUIDE.md`·`ARCHITECTURE.md`·`SECURITY_GUARDRAILS.md`·`DEFECT_REGISTER.md`·`OPS_INBOX.md`·`HANDLER.md`)에서 났고, 코드·시험·워크플로 충돌은 TG 첫 커밋의 `.github/workflows/chanceblog.yml`(E 의 단계 뒤에 TG 의 알림 단계)·`tests/test_manual_run_defaults.py`·`tests/test_workflow_names.py` 뿐이었다. 같은 줄을 두 쪽이 다른 자리에서 고친 곳은 3-way 로 둘 다 살렸고(`pipeline/registry.py`·`health.py`·`run.py` 등 코드는 자동 병합이 의미까지 맞았다) 양쪽 변경이 모두 남았는지는 '브랜치별 더한 줄이 통합 트리에 그대로 있는지' 기계로 대조했다.
- **겹친 번호 재배정**(각 작업이 서로를 모르고 같은 번호를 썼다): 가드레일 `G-L8`(E, C → C 는 `G-L9`)·`G-C11`(E, TG → TG 는 `G-C12`), ACTIONS_GUIDE 3장 `3-17`(E·C·TG → E 는 `3-17`, TG `3-18`, C `3-19`), 6장 `6-12`(C·TG → C 는 `6-12`·`6-13`, TG `6-14`), ARCHITECTURE `§4-4`(E·TG → TG `§4-5`). 바꾼 곳은 그 작업이 더한 줄(본문 참조·앵커 링크·코드 주석·실행 요약 안내 문구·시험이 읽는 번호·그 작업의 WORKLOG 항목)이다. 브리핑은 `G-C11`·`3-17`·`§4-4` 의 E·TG 겹침만 알았고 C 의 `3-17`·`G-L8`·`6-12` 겹침은 통합 중에 찾았다. 결함 번호는 새로 만들지 않았다(D-72 B, D-73·D-74 C, 번호 순서로 두고 문서 머리의 갱신 날짜 줄을 맞췄다).
- **의미 조정**: ① 러너 요약 머리(C↔B): C 의 `_summary_head()`(`### <key>`)를 없애고 초안 패키지 경로도 B 의 `summary_head()`(`### [채널 라벨] 블로그 이름`)를 쓴다. ② chanceblog.yml 은 9단계(기준 6 + E 의 `발행 흐름 확인`·`초안 올리기` + TG 의 `텔레그램 알림(새 글)`)이고 알림이 맨 끝이다 — E·TG 의 시험 네 곳(`FlowStepTest`·`ChanceSplitTest`·`WorkflowStructureTest` 둘)이 서로의 단계를 몰라 고쳤고(단계 수 8→9, 마지막 단계, 이름 목록, `pull-requests: write` 권한), 충돌로 만난 시험(`test_workflow_names` 둘·`test_manual_run_defaults`)은 풀면서 맞췄다. ③ E 의 낡은 문장('초안 PR 은 확인 필요 모음에 `검사 결과 없음`으로 보인다')을 B 의 사실('초안 대기' 한 줄 + @멘션 코멘트)로 고쳤다(ACTIONS_GUIDE 3곳·ARCHITECTURE·DEFECT_REGISTER·OPS_INBOX). ④ `docs/REQUEST_BRIEFING.md`: C·TG 의 표 패치를 손으로 합쳐 새 워크플로 3개(`[티스토리] 초안 패키지 만들기`·`[네이버] 초안 패키지 만들기`·`[공통] 텔레그램 알림 시험`)와 제어 줄·소개 문장을 반영했다. ⑤ 라벨 이름은 E·C·B 가 같지만 색·설명이 세 곳에서 다르다 — 코드는 그대로 두고 `docs/OPS_INBOX.md` §3-1 에 사실과 권고만 적었다.
- **켜기 전에 연결할 것**(일부러 연결하지 않았다 — `docs/ARCHITECTURE.md` §4-2-1 끝): E·C 가 초안을 만든 직후 `ops-inbox.yml` 즉시 실행(workflow_dispatch)과 텔레그램 발행 대기 알림(`notify_draft_waiting`). 승인 흐름에서는 글을 main 에 커밋하지 않아 새 글 알림 단계도 돌지 않는다.
- **통합 시험 19개**(`tests/test_batch2_integration.py`): 라벨·제목 약속, E 의 승인 PR·C 의 초안 이슈가 확인 필요 모음에 '초안 대기' 한 줄·코멘트 하나·휴대폰 한 통으로 나오는 길(가짜 GitHub·가짜 텔레그램 HTTP), 레지스트리에서 두 기능이 함께 사는 것, chanceblog.yml 단계 순서와 '연결하지 않은 것'이 문서와 코드에서 같게 말해지는지, 옮긴 번호가 겹치지 않는지.

### 검증 증거
- 전체 시험 **3263개 통과**(`python -X utf8 -m unittest discover -s tests`, 기준 main 2222개 + E 275 + C 232 + B 217 + TG 298 + 통합 19 = 3263). `validate_repo.py --base origin/main` 오류 0·경고 2(둘 다 `인수인계/` 문서의 LIQUID-1, main 과 같음), `actionlint` 13개 워크플로 0건, `pyflakes` main 과 같은 16건(새 경고 0), `vermin --target=3.10-` 위반 0(최소 3.10), 3.12 전용 f-string 검사 101개 파일 0건, `git diff --check` 0.
- **동작 불변**(시크릿 없음·`publish_flow: direct`·티스토리/네이버 항목 없음, 직접 만든 비교 도구로 main `f8724b7` 대 통합 트리): `generator.py` 정기·수동·이미지 교체 24개 시나리오 **24/24 바이트 동일**(음성 대조는 '다름'으로 잡힘). Blogger 러너 시나리오 2155개는 요약 머리 줄(B 의 의도한 변경)을 빼고 2153개가 바이트 동일, 나머지 2개는 C 의 의도한 안내문 변경(`platform=blogger 만` → `platform=blogger·tistory·naver 만`)뿐이고 종료 코드는 2155개 모두 같다. CLI 21개(63개 출력 파일) **63/63 동일**, 확인 필요 모음 12개 시나리오 22번 실행은 의도한 정규화(호출 수 문구·초안 조회·라벨 만들기) 밖 차이 0. 워크플로 YAML 은 허용된 차이만(새 파일 3개, chanceblog.yml 의 E 두 단계·권한 한 줄·조건 한 조각·TG 알림 단계, watchdog.yml 의 `pull-requests: read`, ops-inbox.yml 의 B 8곳·TG env, blogger.yml 의 TG env 둘) — 그것들을 걷어 내면 main 과 같다.
- **교차 상호작용**: E 의 실제 승인 흐름 이야기(실제 git·생성기)가 연 PR 둘을 B 의 확인 필요 모음 + TG 의 알림(가짜 HTTP)에 흘렸다: 표 `Chance | 2`, '초안 대기' 줄 2개·`검사 결과 없음` 줄 0, 코멘트 1개·휴대폰 1통('2건'), 둘째 점검은 쓰기·알림 0, 토큰 누출 0.
- 통합 시험의 변이 시험 24개 중 23개를 그 시험이 잡았고 1개(요약 머리의 이름 없을 때 대체값)는 B 의 `SummaryHeadTest` 가 잡는다.

### 남긴 것 / 다음 AI 에게 남기는 주의사항
- **실제 Actions·실제 GitHub·실제 텔레그램은 한 번도 돌려 보지 못했다**(각 작업 항목의 병합 직후·켠 뒤 관측 목록이 그대로 유효하다). 병합 직후 볼 것: `[공통] 저장소 규칙·테스트 자동 검사` 초록(시험이 3000개 넘어 시간 제한 10분 안인지), 다음 `[Chance] 글 자동 작성·게시` 정기 실행(새 단계 `발행 흐름 확인`·`텔레그램 알림(새 글)`이 보이고 알림은 시크릿이 없어 건너뜀, 결과 그대로), Actions 목록의 새 워크플로 2개(대상 0개로 초록)·`[공통] 텔레그램 알림 시험`(수동).
- 켜는 것은 모두 별도다: Chance 승인 흐름(T3 + 저장소 설정 확인), 티스토리·네이버(운영자 입력 D8 + T3), 텔레그램(시크릿 등록 + 시험 워크플로 1회). 켜기 전에 '연결할 것'(위)과 라벨 색 통일을 한다.
- 두 모듈이 아직 모르는 곳: `scripts/watchdog.py` 요약표·`pipeline/inbox.py` 의 `package_issued`(C 보고 §10-5), 초안 PR 이 `pr:<번호>:ready` 와 `draft:<번호>:wait` 로 한 번 더 알려질 수 있는 경우(B 의 N1, 켜기 전 권고).

---

## [2026-10-27] Claude – 텔레그램 알림: 새 글 발행·Blogger 초안 발행 대기·확인 필요를 휴대폰으로 (운영자 요청, 작업 TG, T2, 시크릿이 없으면 동작 변화 없음)

**작업자**: Claude (구현 세션, 독립 검증은 별도 세션)
**대상**: 공통 (알림 모듈·워크플로·검증기·문서; 호출 자리는 Chance·Blogger·확인 필요 모음)
**등급**: T2(새 모듈·새 워크플로·워크플로 단계와 env 추가·검증기 규칙). 시크릿 사용(T3 항목)에 대한 승인은 운영자의 2026-10-27 채팅 요청("새 글 발행이나 초안 작성 후에 발행 대기중 같이 필요한 알람에 대해서 텔레그램 메세지로 받을 수 있게 해줘")이다. **시크릿 값은 만들지도 쓰지도 않았다**(이름 `TELEGRAM_BOT_TOKEN`·`TELEGRAM_CHAT_ID`만) — 운영자가 GitHub 화면에서 직접 등록하고, 등록하기 전에는 알림이 꺼져 있다(아무 일도 하지 않음). `mode`·광고 표면(`index.html`·`_config.yml`)·`generator.py`·글 생성 로직은 바꾸지 않았다.
**목적**: 새 글이 올라갔을 때, Blogger 초안이 초안함에서 게시를 기다릴 때, 확인 필요 모음에 새로 해야 할 일이 생겼을 때를 운영자가 휴대폰(텔레그램)으로 바로 안다. 이 PC 의 회사망이 텔레그램 사이트를 막아 공식 문서는 읽지 못했고(HTTP 403) 한도·형식은 조사 보고(미러 문서·공식 채널·소스)의 값이다. 실제 텔레그램 서버로는 한 번도 요청하지 않았다(토큰도 없다) — 시험은 가짜 HTTP 와 127.0.0.1 임시 서버뿐이다.
**브랜치**: `ai/claude/telegram-alerts`(기준 `origin/ai/claude/channel-names` 5c57a7c). PR 생성·병합·main push·Actions 실행·브라우저는 쓰지 않았다(총괄이 처리).

### 한 일
- **`pipeline/notify.py`**(새 모듈, 표준 라이브러리만, Python 3.10 호환): `Notifier`(환경변수에서 토큰·채팅 ID 를 읽는다 — 둘 중 하나라도 비면 비활성, 아무것도 보내지 않음) + `send_message`·`notify_chance_published`·`notify_draft_waiting`(티스토리·네이버 초안 패키지·Chance 승인 대기·Blogger 초안 공통)·`notify_blogger_result`·`notify_ops_alert`·`notify_test` + 명령 줄 `python -m pipeline.notify chance-published --commit HEAD | test | status`. 모든 공개 함수는 예외를 던지지 않고 `Result(ok, sent, status, reason, detail)`를 돌려준다. **토큰·채팅 ID 는 로그·예외·출력·명령 줄 어디에도 나오지 않는다**: 예외는 클래스 이름만 쓰고(문구·요청 객체·원 예외 사슬 금지 — 토큰이 요청 주소 경로에 들어가 `requests` 식 예외 문자열이 주소째 새는 사고를 막는다), 돌려주는 모든 글에서 토큰·채팅 ID(와 URL 인코딩·토큰 절반)를 글자 그대로 지운 뒤 비밀 패턴(`mask`)으로 한 번 더 가리며, argparse 오류도 잘못 넘긴 값을 되풀이하지 않는다. JSON POST 15초 제한·링크 미리보기 끔·429 는 `retry_after`(최대 10초)만큼 기다려 한 번·네트워크 오류와 5xx 는 한 번·서식 해석 오류(400)는 평문으로 한 번·버튼 거부는 버튼 없이 한 번(요청은 한 통에 최대 5번)·본문 3,800자(UTF-16 단위)·한 실행 5통·통 사이 1.1초. 외부·AI 유래 글은 소독하고(비밀 모양 가리기·보이지 않는 문자 제거·한 줄 접기·길이 제한·HTML 이스케이프) 주소는 허용 목록(`shine88pc.github.io`·`github.com/shine88pc/chanceblog`·`www.blogger.com` + 코드가 주는 블로그 주소)만 링크·버튼으로 건다. 새 글 주소는 `scripts/verify_pages_deploy.py` 의 계산(배포 확인이 여는 주소와 같은 규칙)을 그대로 쓴다.
- **호출 자리**: `chanceblog.yml` 마지막 단계 `텔레그램 알림(새 글)`(`if: steps.commit.outputs.pushed == 'true'`·`continue-on-error: true`·`timeout-minutes: 2`, 이 단계 `env` 에만 시크릿 두 개 — 연습 실행은 push 가 없어 돌지 않고, 전송이 실패해도 종료 코드 0 에 `::warning::` 고정 문장) · `pipeline/run.py`(Blogger 러너: 초안함 업로드·즉시 게시에 성공했을 때 이력·초안 파일·실행 요약을 모두 쓴 **맨 마지막에** 알림, 연습·실패·파일만 저장에서는 부르지 않고 어떤 실패도 결과·이력·요약·종료 코드를 바꾸지 않음) + `blogger.yml` 러너 단계 `env` 두 줄 · `scripts/ops_inbox.py`(코멘트를 쓰려고 할 때마다 같은 새 항목 판정으로 같은 제목 줄(`inbox.alert_lines`)을 평문 한 통, 코멘트 성공 여부와 무관·서로 영향 없음) + `ops-inbox.yml` `env` 두 줄 · 새 워크플로 `[공통] 텔레그램 알림 시험`(`telegram-test.yml`, 수동 전용, 읽기 권한: 시크릿 등록 여부를 이름별 `등록됨/없음`만 요약에 쓰고 둘 다 있으면 시험 메시지 한 통, 실패는 분류(토큰 틀림 401·채팅 ID 틀림 400·`/start` 안 함 403·네트워크…)와 조치를 요약에).
- **검증기**: **WF-13** — 텔레그램 시크릿 이름은 단계 `env` 의 같은 이름 환경변수에 `secrets.그 이름` 표현식 그대로일 때만 허용(`run`·`with`·`if`·job/워크플로 `env`·이름 등 어디든 나오면 오류, `$TELEGRAM_BOT_TOKEN` 같은 셸 확장도 같음). **WF-6 예외** — run 이 정확히 `python -m pipeline.notify <이벤트> [--commit …]` 한 줄이고 `timeout-minutes` 가 있는 단계만 `continue-on-error` 에 경고하지 않는다(알림은 보조라 게시 실행을 실패시키면 안 되고 알림 명령이 스스로 경고를 낸다 — W4 의 유일한 예외). 비밀 패턴(`pipeline/secret_patterns.py`)에 `Telegram 봇 토큰`(`숫자:영문숫자 30~50자`, 주소 경로의 `bot` 바로 뒤에서도 걸림) — SEC-2 와 런타임 `mask()` 가 함께 쓴다.
- **문서**: 운영자 안내 `.github/editorial/TELEGRAM_SETUP.md`(봇 `@chance_auto_post_bot`, 휴대폰에서 `/start`, 채팅 ID 확인 방법(미확인 표시), 시크릿 등록 순서, 시험 실행과 결과 읽는 법, 알림 표, 끄는 법, 노출 시 BotFather `/revoke`, 종단간 암호화 한계, "AI 는 값을 대신 입력하지 않는다"), `docs/ACTIONS_GUIDE.md`(3-18·6-14·이름 표·알려진 상태), `docs/ARCHITECTURE.md`(§4-5 알림 계층·§2-1 표·§6), `docs/SECURITY_GUARDRAILS.md`(**G-C12** 토큰 취급·WF-13·SEC-2·WF-6 예외·§1·§3·§4·§5·§6), `docs/OPS_INBOX.md`(코멘트 알림과 텔레그램의 관계), `docs/ENGINEERING_GUIDE.md`(W4 예외·W8·확장 표), `HANDLER.md`.
- **시험**: 새 시험 파일 4개(`test_notify.py`·`test_notify_cli.py`·`test_notify_integration.py`·도구 `notify_helpers.py`)와 `test_validate_repo.py`·`test_security_settings.py` 보강, 기존 시험 8곳 갱신(워크플로 이름 표·env 목록·새 단계·시크릿 표본). 전부 가짜 HTTP(`urllib.request.urlopen` 자리)·가짜 git·127.0.0.1 임시 서버뿐이고 `tests/_bootstrap.py` 가 시험 PC 의 텔레그램 환경변수를 지운다.

### 알아 둘 것
- **총괄 소유 문서(`docs/REQUEST_BRIEFING.md`)는 이 브랜치에서 고치지 않았다.** 새 워크플로가 그 표에 없으면 시험 2개(`test_docs_tables_list_every_workflow_with_its_current_name`·`test_real_briefing_covers_current_repository`)와 검증기 BRIEF-1 경고가 나온다 — 패치 `TG_request_briefing_table.patch`(행 1줄·한 구절)를 얹으면 전부 통과한다.
- **확인 필요 모음의 휴대폰 알림은 코멘트 성공 여부와 무관하게 간다**(서로 영향 없음, 기존 새 항목 판정 그대로). 코멘트가 실패해 다음 점검이 같은 항목을 다시 알릴 때는 휴대폰 알림도 한 번 더 간다(기존 "놓치는 쪽보다 한 번 더 알리는 쪽이 낫다" 원칙). 코멘트가 성공한 점검에서만 보내려면 `scripts/ops_inbox.py` 의 `send_alert` 호출 두 곳을 `if ok:` 안으로 옮기면 된다.
- 티스토리·네이버 초안 패키지(작업 C)와 Chance 승인 대기(작업 E)의 호출은 넣지 않았다 — 초안을 만든 직후 `notify_draft_waiting(channel_label, title, where, url=None)` 을 부르면 같은 모양의 `📝 발행 대기` 알림이 간다(`docs/ARCHITECTURE.md` §4-5).
- 텔레그램 전송에는 멱등성 키가 없어 타임아웃 뒤 재시도로 같은 알림이 드물게 두 번 갈 수 있다(최소 한 번 가는 쪽을 택했다). `blogger.yml` 을 재사용 워크플로로 바꾸는 작업 D 는 러너 단계 `env` 두 줄을 그대로 옮겨야 하고, 호출 쪽 `jobs.<잡>.secrets` 에 텔레그램 시크릿을 매핑하면 WF-13 오류가 되므로 `secrets: inherit` 를 쓰거나 규칙의 허용 자리를 넓혀야 한다(`docs/ARCHITECTURE.md` §4-5).

### 독립 검증 1차(판정 "병합 가능", 막는 결함 0) 뒤에 반영한 것
검증자가 새 clone 에서 변이 183개·누출 탐침 수백 건·동작 불변 비교(러너 162·확인 필요 모음 36)·rebase 시뮬레이션을 직접 돌렸다. 권고 중 아래를 새 커밋으로 반영했다.
- **N-1(중간) 러너 알림 순서**: 알림을 이력 기록·초안 파일 저장·실행 요약 쓰기보다 **뒤**(함수 맨 끝)로 옮겼다. 알림이 오래 걸리거나 그 사이 프로세스가 끊겨도 올라간 글·초안의 이력이 먼저 남아 같은 날 재실행이 하루 상한·중복 방지를 볼 수 있다. 알림 요청이 나가는 순간 이력·초안 파일·요약이 이미 있음을 고정하는 시험을 더했다(성공 경로의 출력 줄 순서는 알림 줄이 맨 끝으로 가는 것 말고 그대로).
- **N-2(중간) 새 글 알림의 배포 안내**: "배포가 끝나기까지 약 3분 — 일찍 열면 404 가 최대 약 18분 보관될 수 있으니 3분 뒤에 열어 보세요"(저장소 D-41: 공개 CDN 이 없는 주소의 404 도 최대 약 18분 보관). `TELEGRAM_SETUP.md` §1·`ARCHITECTURE.md` §4-5·`ACTIONS_GUIDE.md` 3-18 에도 적었다. 알림을 `pages.yml` 의 사이트 반영 확인 성공 뒤로 옮기는 안은 **코드로 하지 않고** 문서의 '후속' 줄로만 남겼다.
- **N-3(낮음) WF-13 대소문자**: 이름 검색을 대소문자 무시로(`secrets.telegram_bot_token` 도 같은 시크릿). 오류 메시지는 등록된 대문자 이름으로 알린다.
- **N-5(시험 구멍)**: 검증자의 생존 변이 E08(새 글 출처 이스케이프)·E12(게시됨 제목 이스케이프)·U16(주소 줄 `&`)·V02(`container.env`·`services.*.env`)·H12(두 번째 Blogger 채널 라벨)·C07(응답 읽기 상한 값 65536)·X11(시험 요약의 설명 `md_cell`)을 잡는 시험을 더했다.
- **N-7(낮음) 제목·출처 속 주소**: 새 글·발행 대기·게시됨 알림의 제목·분야·출처·라벨·안내 문구 속 `https://…`·`tg://…` 를 글자로만 두도록(`safe_text` = `clean_text` → `defang_urls` → HTML 이스케이프) 했다(확인 필요 알림은 이미 그랬다).
- **문서에 한계로만 적은 것(코드 변경 없음)**: N-4(WF-13 은 이름이 글자로 나오는 곳만 본다 — `toJSON(secrets)`·`secrets[…]`·`secrets: inherit`·외부 `uses:` 의 env 는 못 잡는다. 작업 D 가 재사용 워크플로로 바꿀 때 호출 쪽 `jobs.<잡>.secrets` 의 텔레그램 시크릿 매핑은 WF-13 오류가 된다) · N-8(`Pages 배포 실행` 단계가 실패하면 알림 단계도 건너뛴다 — Actions 실패 알림이 대신한다) · N-10(제3자 'ID 알려 주는 봇'은 사칭 위험이 있어 마지막 선택지) · N-11(저장소 시크릿은 모든 브랜치의 워크플로가 읽을 수 있으니 `[공통] 텔레그램 알림 시험` 은 `main` 에서만 실행).
- **일부러 하지 않은 것**: N-6(텔레그램이 준 설명 안에서 공백·개행으로 쪼개진 토큰까지 지우기 — 텔레그램은 요청을 되풀이하지 않아 현실성이 낮다)과 정보성 지적 하나(조치 불필요).

### 검증 증거
- **L1**: `python -X utf8 -m unittest discover -s tests` — 기준 5c57a7c **2217개 통과**(447.5초) → 이 브랜치(독립 검증 반영 뒤 head 53d7748) 패치 없음 **2515개 중 2513개 통과·2개 실패**(285.5초; 실패는 `docs/REQUEST_BRIEFING.md` 표를 보는 시험 둘 `test_real_briefing_covers_current_repository`·`test_docs_tables_list_every_workflow_with_its_current_name` 뿐), 총괄 패치 `TG_request_briefing_table.patch` 를 얹으면 **2515개 모두 통과**(285.1초). 새 시험 298개(`test_notify` 147·`test_notify_cli` 63·`test_notify_integration` 56·`test_validate_repo` +26·`test_security_settings` +6). main f8724b7(작업 A 병합 뒤) 위로 옮긴 임시 작업 트리(충돌은 WORKLOG 한 곳뿐) + 패치: **2520개 모두 통과**(292.0초 — main 의 2222개 + 새 298개).
- **L0**: `python scripts/validate_repo.py --base origin/ai/claude/channel-names` 오류 0·경고 1(LIQUID-1, 기준과 같음; 패치 없이는 BRIEF-1 한 건 더), `actionlint` 1.7.12 워크플로 11개 지적 0, `pyflakes` 기준과 같은 16건(새 경고 0), `vermin --target=3.10-` 위반 0(전체 최소 3.10), 3.12 전용 f-string 검사 0건, `git diff --check` 0(전부 독립 검증 반영 뒤 head 에서 다시 돌림).
- **동작 불변**: 시크릿이 없을 때 Blogger 러너 시나리오 10개와 확인 필요 모음 시나리오 5개의 출력·종료 코드·이력·초안·요약·쓰기 로그 **80개 파일이 5c57a7c 와 바이트 단위로 같다**(대조군: 가짜 시크릿·가짜 HTTP 를 주면 5개 출력만 `[참고] 텔레그램 알림: 보냈습니다` 한 줄 등이 더해져 달라짐). 워크플로 YAML 은 더한 것(알림 단계 1개·env 5줄·새 파일)을 빼면 기존 10개가 `yaml.safe_load` 결과까지 같다. `generator.py` 는 한 줄도 바뀌지 않았다. 알림 호출 위치를 옮긴 뒤(53d7748)에도 같은 80개를 다시 비교해 80/80 같고, 독립 검증자의 하니스(러너 27개 시나리오×시크릿 6가지 = 162개, 확인 필요 모음 9개 시나리오×4가지 = 36개)로 돌려도 기준과 바이트 단위로 같다(162/162·36/36).
- **누출 시험**: 요청 주소가 든 예외 문자열(`requests` 식 연결 실패·`InvalidURL`·`URLError`·원인 사슬·응답 설명에 토큰 등) 15가지 + 명령 줄 2가지 실패 모양에서 결과·설명·로그·요약·단계 출력·argparse 오류에 토큰·채팅 ID 가 없다.
- **변이(직접 돌림)**: 원래 121개(`pipeline/notify.py`·`scripts/validate_repo.py`·`pipeline/secret_patterns.py`·`pipeline/run.py`·`scripts/ops_inbox.py`·`pipeline/inbox.py`·워크플로 4개)를 독립 검증 반영 뒤의 최종 코드에서 다시 돌려 **121개 모두 시험이 잡는다**(코드가 바뀐 정의 4개 H04·H05·W04·V04 는 새 코드에 맞게 고쳤다). 거기에 검증자의 생존 변이(E08·E12·U16·V02·H12·C07·X11)와 이번 수정 — 러너 알림 순서 4가지(검증자의 X19 안 = 이력 기록 직후로 옮기는 변이 포함)·배포 안내 문구 3가지·WF-13 대소문자 2가지(X20 포함)·시험 구멍 9가지·주소 풀어 쓰기 9가지 — 를 가르는 변이 27개를 더해 **27개 모두 시험이 잡는다**. 수정 전 코드의 첫 판에서는 122개 중 4개가 살아남았다 — 둘(U02 포트 검사·U04 백슬래시 검사)은 다른 검사(netloc 일치·허용 글자 목록)가 이미 막는 중복 검사라 코드에서 지웠고, 둘(W04·W05)은 '알림 함수가 불리지 않는다'를 따로 고정하는 시험 3개로 메웠다.
- **실제 서버 없이 실제 urllib**: 127.0.0.1 임시 서버로 200·401·400·403·404·429(대기 후 성공)·5xx(HTML 본문)·소켓 제한 시간·연결 거부가 분류로 이어지는지 확인(텔레그램으로는 나가지 않음).

### 못 한 검증
- **실제 텔레그램 호출**(시크릿 등록 뒤 `[공통] 텔레그램 알림 시험`이 첫 검증), 휴대폰 앱의 버튼·알림 도착, 새 글 알림의 주소가 배포 뒤 열리는지, Actions 에서 `텔레그램 알림(새 글)` 단계의 실제 실행. 텔레그램 공식 문서(core.telegram.org)는 이 PC 에서 읽을 수 없어 미러·소스로 확인한 값이다. 3.10 에서 직접 돌리지는 못했다(로컬 3.12 — `vermin`과 3.12 전용 f-string 검사로 대신).

---

## [2026-10-27] Claude – 초안 현황판(확인 필요 모음 안 구역)·초안 모델·초안 이벤트 갱신·Blogger 요약 `[채널]` 머리 (작업요청서 5 PR-B, T2, D-72)

**작업자**: Claude (구현 세션, 독립 검증은 별도 세션)
**대상**: 공통 (확인 필요 모음: `pipeline/inbox.py`·`scripts/ops_inbox.py`·`ops-inbox.yml`) + Blogger 러너의 실행 요약 첫 줄(`pipeline/run.py`)
**등급**: T2(코드·시험·워크플로 트리거·문서). 광고 표면(`index.html`·`_config.yml`)·`mode`·시크릿·레지스트리·다른 워크플로 9개는 바꾸지 않았다. 승인 근거: 운영자가 2026-10-27 채팅으로 계획 보고의 추천을 전부 승인("추천대로 진행해줘") — D3(초안 현황판은 확인 필요 모음 #22 안의 구역 + 초안 이슈가 생기거나 닫힐 때 즉시 갱신)와 계획 §5(Blogger 실행 요약 첫 줄에 `[채널] 블로그 이름`). D1 (a)·D4·D5 같은 T3 항목은 이 PR 에 없다(초안을 만드는 쪽은 작업 C·E).
**목적**: 운영자가 "이슈 하나만 보면 된다"는 `[운영] 확인 필요 모음`(#22)에서 채널별 발행 대기 초안을 한눈에 보게 한다. 초안 모델(라벨 규칙)을 이 작업이 정해 작업 C(티스토리·네이버 초안 이슈)·E(Chance 승인 PR)가 따른다.
**브랜치**: `ai/claude/draft-board`(`origin/ai/claude/channel-names` 5c57a7c 에서 시작 = origin/main e71a6ec + 작업 A). PR 생성·병합·Actions 실행은 하지 않았다(총괄이 처리).

### 한 일
- **초안 모델**(`pipeline/inbox.py`, 순수 함수): 초안 1건 = 이슈 1개 또는 PR 1개. 라벨 `초안`(대기)·`채널:<채널 라벨>`(레지스트리 `channel.label` 에서 만든 글자)·`폐기`(쓰지 않음), 닫으면 발행 완료 또는 폐기. 센다 = 열림 · 라벨 `초안` · 라벨 `폐기` 없음 · 작성자가 봇이거나 소유자·멤버·협업자(낯선 사람의 위장은 안 센다). `normalize_draft`·`pending_drafts`·`draft_label_specs`.
- **항목**(`draft_items`): 열린 초안(이슈·PR)이 3일 이하면 action(`draft:<번호>:wait`, 새 항목이라 코멘트 알림), 넘으면 check(`draft:<번호>:stale`, 알림 없음). **초안 PR 은 한 줄만 남긴다**: 열린 PR 규칙이 이미 action 으로 올린 PR(`pr:<번호>:ready`·`conflict`·`ci_fail`)은 그 줄이 알리고 초안 항목을 만들지 않으며(이중 알림 방지), 그 밖의 상태에서는 그 PR 의 열린 PR 줄을 빼고 초안 항목이 알린다. 저장소 기본 토큰이 연 PR(작업 E 의 Chance 승인 PR)은 GitHub 규칙상 검사가 돌지 않아 열린 PR 규칙만으로는 알림 없는 `검사 결과 없음`(check)으로 남아, 승인을 기다리는 초안이 아무 알림 없이 쌓이기 때문이다(작업 E 보고가 확인 항목으로 둔 사실). 초안 목록 조회가 실패하면 이미 알린 `draft:` id 를 표식에 남긴다(`SOURCE_PREFIXES["drafts"]`).
- **초안 현황 표**(`draft_board`·`board_rows`, `render(board=…)`): 본문 머리 바로 아래. 채널(레지스트리 순서, 대기 0 이어도 유지) | 대기 초안 | 가장 오래된(일수) | 최신 초안(링크). `mode: off` → `정지`, 승인 흐름이 아닌 Chance(`publish_flow` 없음·`direct`) → `자동 공개`, Blogger → 이력의 `draft_uploaded` 최근 14일 대략치(`N (대략)`, 공개 여부는 Blogger 쪽 사실이라 모른다고 표 아래에 적음), 조회 실패 → `조회 실패`(0 이 아님), 레지스트리에 없는 채널 라벨·채널 라벨 없는 초안 → 별도 줄(조용히 사라지지 않게). 표 아래 마지막 줄에 휴대폰 필터 링크(`is:open label:초안 label:"채널:<라벨>"` 퍼센트 인코딩; 평범한 채널 라벨일 때만). 외부 글(제목·라벨)은 기존 `ext()` 무력화를 거치고 `|` 는 전각으로 바꾼다.
- **읽기·쓰기**(`scripts/ops_inbox.py`): `fetch_drafts`(`GET /issues?state=open&labels=초안`, 100건씩 최대 3쪽, 실패는 전부 버리고 `drafts` 조회 실패 하나), `ensure_draft_labels`(없는 라벨만, 색·설명 고정, 이슈를 쓴 뒤·실패해도 점검 결과 불변·연습/토큰 없음은 안 만듦).
- **워크플로**(`ops-inbox.yml`): `issues`·`pull_request`(opened·closed·reopened·labeled·unlabeled) 트리거, job `if` 가 `초안` 라벨(또는 방금 뗀 `초안` 라벨)이 있는 것만·PR 은 이 저장소의 브랜치에서 온 것만 통과, PR 이벤트는 기본 브랜치 코드를 체크아웃, 이벤트 값은 셸·환경변수에 넣지 않음, `concurrency` 는 job 수준으로 옮김, `timeout-minutes` 10 → 12, 실행 제목에 `이슈 변경(초안만 점검)`·`PR 변경(초안만 점검)`. 권한은 그대로. 다른 워크플로 9개는 그대로.
- **Blogger 실행 요약**(`pipeline/run.py`): 요약 첫 줄만 `### [채널 라벨] 블로그 이름`(`summary_head()`, 예 `### [Blogger] Blogger (macat0722)`; 3곳). 나머지 줄은 한 글자도 바꾸지 않았다.
- **문서**: `docs/OPS_INBOX.md`(§1·§2 자주 묻는 일·§3 규칙표·**§3-1 초안 모델과 표**·§4·§5 한계 11~14·§6 이벤트 트리거 보안·§7·§8 켠 뒤 확인·§9), `docs/ACTIONS_GUIDE.md`(1장·표·시간표·6-3·6-10·3-14), `docs/ARCHITECTURE.md`(§2-1 행·§4-1·**§4-2-1**), `HANDLER.md`, `docs/SECURITY_GUARDRAILS.md`(G-O8), `docs/DEFECT_REGISTER.md`(D-72).
- **독립 검증 1회차 권고 반영**(blocking 0 에 대한 낮음·정보 지적, 새 커밋으로 쌓음): ① 열린 초안이 읽는 상한(300건)에 닿으면 표의 GitHub 칸에 `300+`(0 도 `0+`)와 안내 줄을 붙인다 — 참고 항목이 본문 길이 제한에 잘려도 표가 알려 준다(N5) ② `scripts/ops_inbox.py` 가 `draft_board` 의 어떤 예외에도 죽지 않는다 — 표만 빼고 `[참고]` 한 줄(N3, 레지스트리 항목의 `key` 가 목록이면 예전에는 TypeError 로 모음 전체가 죽었다) ③ `ext()` 가 글 끝의 역슬래시를 지운다 — 표의 링크 글과 굵은 글씨가 깨지지 않게, PR 제목·초안 제목이 같은 처리를 받는다(N7) ④ 채널 라벨 없는 초안 항목 줄의 '채널 채널 표시 없음' 겹침을 '채널 표시 없음'으로(N7) ⑤ 문서: 표식 80개 한계(N2)·재오픈은 열린 지 3일 이내일 때만 다시 알림(N4)·초안 PR 이 한 번 더 알려지는 경우의 한계와 승인 흐름을 켜기 전 id 통일 권고(N1, 고치지 않고 문서화) ⑥ 시험 구멍 I08(채널 라벨 접두 검사)·N18(기본 인자)·X13(문서 문장) 을 잡는 시험(N6).
- **시험**: 새 `tests/test_ops_inbox_drafts.py` 208개(초안 모델·항목·초안 PR 한 줄 규칙·표·`render(board)`·읽기·라벨·전체 실행·워크플로 `if` 를 GitHub 규칙대로 계산하는 해석기·문서↔코드), `tests/test_run.py` `SummaryHeadTest` 9개, 기존 시험 갱신(요약 첫 줄 5곳·실행 제목·라벨 시험 범위·워크플로 트리거·시간 상한), 가짜 GitHub(`ops_inbox_helpers.py`)에 `GET /labels`·쪽 넘김·초안·채널 레지스트리.

### 알아 둘 것
- **저장소 기본 토큰(`GITHUB_TOKEN`)이 만든 이슈·PR 은 `issues`·`pull_request` 이벤트로 워크플로를 시작시키지 못한다**(GitHub 규칙). 그래서 '이슈가 열릴 때 즉시'는 사람이 한 조작(닫기·라벨·병합)에서만 돈다. 자동 초안을 만드는 워크플로(작업 C·E)는 만든 직후 `ops-inbox.yml` 을 `workflow_dispatch` 로 불러야 한다(`pages.yml`·`guardrails.yml` 을 부르는 것과 같은 이유). 계획 보고가 놓친 사실이라 D-72 에 적었다. Actions 실행은 하지 못해 `opened`·`labeled` 중 어느 이벤트가 도는지는 병합 뒤 관측한다.
- **'가장 오래된' 칸은 하루에 한 번 바뀐다** — 점검 시각을 본문에 넣지 않는다는 기존 원칙의 유일한 예외다(대기 초안이 있는 채널마다 하루 한 번 본문이 다시 쓰인다, 알림 없음).
- **Blogger 실행 요약 본문의 안내 문구는 바꾸지 않았다**: `draft_uploaded` 요약에는 이미 "Blogger 초안함에 올렸습니다 … Blogger 화면에서 확인한 뒤 직접 게시하세요" 줄이 있다. '대시보드 → 초안'으로 더 구체화하면 요약 줄 diff 가 생겨 "첫 줄 외 diff 0" 증명과 충돌해 그대로 두고, 대신 모음의 표 아래 안내(정지가 아닌 Blogger 채널이 있을 때)에 같은 말을 적었다.
- **초안 PR 은 검사 결과와 상관없이 '초안 대기' 한 줄로 알린다**(열린 PR 규칙이 병합 가능·충돌·검사 실패로 이미 알리는 PR 은 그 줄 하나). 그래서 작업 E 의 문서·보고에서 '초안 PR 이 `검사 결과 없음`(확인)으로 보인다'고 적힌 곳은 병합 때 '`초안 대기 — 글 제목` 한 줄로 보인다'로 고쳐야 한다(총괄 정리 몫). 검사가 나중에 끝나 `pr:<번호>:ready` 로 바뀌면 새 id 라 한 번 더 알린다(대기 → 병합 가능 상태 변화). **한계(N1, 고치지 않음)**: 이미 `pr:<번호>:ready` 로 알린 초안 PR 의 열린 PR 줄이 일시적으로 action 에서 빠지는 점검(`mergeable` 이 다시 null·상세 조회 실패·열린 PR 목록 조회 실패)에서는 `draft:<번호>:wait` 가 새 id 라 한 번 더 알린다(누락이 아니라 중복). Chance 승인 흐름(`publish_flow: pr`)을 켜기 전에 초안 PR 항목 id 를 PR 상태와 무관하게 통일하는 것이 권고다(`docs/OPS_INBOX.md` §4).
- **알린 id 는 표식에 80개까지만 남는다**(기존 한계, N2): 열린 action 이 80개를 넘으면(초안 약 70건 이상) 정렬상 뒤의 id 가 점검마다 다시 알려진다 — 초안을 쌓아 두지 않는 운영이 전제(`docs/OPS_INBOX.md` §5 의 15).
- **`ext()` 는 공유 함수다**: 글 끝 역슬래시를 지우는 변경은 PR 제목·주석 문구 등 외부 글 전부에 같게 적용된다(끝에 역슬래시가 없는 글은 바이트 단위로 같다 — 옛 입력 비교 12개 시나리오 22번 실행에서 차이 0).
- 건너뜀 실행: 모든 이슈·PR 이벤트가 이 워크플로의 실행을 하나씩 만들고 `초안` 라벨이 없으면 job 이 건너뜀으로 끝난다(정상). `concurrency` 를 job 수준으로 옮겼는데, 건너뛴 job 이 줄에 서지 않는다는 것은 GitHub 동작에 대한 지식이라 병합 뒤 관측이 필요하다(틀렸어도 최악은 다음 예약 때까지 갱신이 늦어지는 것).
- 이 PR 은 `WORKLOG.md` 맨 위와 `docs/DEFECT_REGISTER.md` 의 D-66 아래에 쓴다 — 같은 자리에 쓰는 작업 C·E 의 브랜치와 병합 때 충돌한다(총괄이 푼다).
- 독립 검증 8건(작업 A, N1·N3~N7)은 이 작업 범위와 겹치지 않아 다루지 않았다.

### 검증 증거
- **L1**: `python -X utf8 -m unittest discover -s tests` — 기준 5c57a7c **2217개 통과** → 브랜치 **2434개 통과**(새 시험 217개 = `test_ops_inbox_drafts` 208 + `test_run` 9). 네트워크 없이 돈다.
- **L0**: `python scripts/validate_repo.py --base origin/ai/claude/channel-names` 오류 0·경고 1(LIQUID-1, main 과 같음), `actionlint` 1.7.12 워크플로 10개 지적 0, `pyflakes` 새 경고 0(기준과 같은 16건), `vermin --target=3.10-` 최소 3.10, 3.12 전용 f-string 검사 0건, `git diff --check` 0.
- **동작 불변**: ① Blogger 러너 — 가짜 게시자·LLM 으로 **2155개 시나리오**(입력 조합 전수 1728 = 모드 3 × `BLOGGER_PUBLISH` 9 × 연습 2 × 시크릿 16 × 하루 상한 2, 인증 점검만 192, 그 밖 235 = 인증·게시 실패 분류·가짜 LLM 5종 × 언어 2 × 모드 3·수동 주제·일시정지·이력 상태·쓰기 실패 9·설정 오류·실제 명령줄 9)에서 종료 코드·로그·이력 파일·초안 파일·가짜 게시자 호출·LLM 호출이 기준과 바이트 단위로 같고 **요약만 첫 줄 하나**(`### blogger_macat` → `### [Blogger] Blogger (macat0722)`)가 다르다(요약이 있는 2144개 전부, 약 158만 바이트 비교, 비교기는 한 글자 변조 5곳을 모두 잡는다). ② CLI 21개(`pipeline.registry`·`plan`·`run`·`validate_repo --json`) 63개 출력 파일 바이트 동일. ③ 확인 필요 모음 — 채널 없는 레지스트리·초안 없음 입력의 12개 시나리오 22번 실행에서 이슈 본문·코멘트·상태·실행 요약·로그·종료 코드가 기준과 같고 다른 것은 호출 수 문구·초안 조회·라벨 호출뿐. ④ 워크플로 YAML — `ops-inbox.yml` 하나만 바뀌었고 `yaml.safe_load` 차이는 의도한 8곳(`on` 둘, `run-name`, `if`, 체크아웃 `ref`, `timeout-minutes`, `concurrency` 이동 둘), 나머지 9개 워크플로는 diff 0.
- **변이(직접 돌림)**: 서로 다른 변이 210개(`pipeline/inbox.py` 120·`scripts/ops_inbox.py` 35·`pipeline/run.py` 10·워크플로 21·문서↔코드 24), 처음에 7개가 살아남았고(시험의 허공 단언·무력화 누락·동시각 최신 선택·시각 모름·상수 고정·키 대체 접기) 시험을 보강해 모두 탐지됐다. 초안 PR 한 줄 규칙의 변이 27개(코드 24·문서 3)와 독립 검증 권고 반영분 45개(읽는 상한 `+`·표 만들기 방어·끝 역슬래시·채널 표시 없음 문구·재오픈 문구·문서 14, 검증자가 찾은 생존 변이 I08·N18·X13 포함)도 처음부터 모두 탐지됐다. 동등 변이 없음(의미 없는 변이 하나는 정의에서 뺐다).
- **연습 실행 출력**(`INBOX_DRY_RUN`, 가짜 GitHub): 실제 레지스트리(병합 직후 #22 모양), 티스토리 초안 둘·Blogger 초안함 둘이 있는 가짜 레지스트리, 초안 목록 조회 실패, 초안 0건 — 모두 쓰기 호출 0회로 끝난다(PR 설명·보고서에 붙임).

### 못 한 검증
- **Actions 에서의 실제 실행**: #22 에 표가 보이는지, 초안 이슈를 열고 닫을 때 곧바로 갱신되는지(그리고 `opened`·`labeled` 중 어느 이벤트가 도는지), 라벨이 만들어지는지, 건너뜀 실행의 모양, job 수준 `concurrency`, 모바일 필터 링크(이슈·PR 목록), Blogger 요약 첫 줄(정지 중이라 첫 실제 업로드 때). 병합 뒤 `docs/OPS_INBOX.md` §8 의 확인 목록으로 본다.
- 3.10 에서 직접 돌리지 못했다(로컬은 3.12 뿐) — `vermin` 과 f-string 검사로 대신했다.
- 독립 검증은 별도 세션 몫이다.

---

## [2026-10-27] Claude – `mode: package`·초안 패키지(GitHub 이슈) 어댑터·티스토리/네이버 래퍼 워크플로 (작업요청서 5 PR-C, T2·T3, 레지스트리 항목 없음 = 대상 0개)

**작업자**: Claude (구현 세션, 독립 검증은 별도 세션)
**대상**: 공통 (레지스트리·러너·어댑터·워크플로·문서) — 티스토리·네이버 채널의 기계. 두 블로그 항목은 아직 없다.
**등급**: T2(코드·시험·워크플로·레지스트리 스키마) + T3(새 플랫폼·게시 방식). 광고 표면(`index.html`·`_config.yml`)·`mode`·시크릿 값은 바꾸지 않았다(실제 `pipeline/blogs.json` 무변경). 승인 근거: 운영자가 2026-10-27 채팅으로 계획 보고의 추천을 전부 승인("추천대로 진행해줘") — D4(티스토리·네이버: 초안 패키지 + 운영자 복사 발행)·D7(네이버는 자체 주제, 각색 없음). D8(블로그 주소·주제 등 사용자 입력)은 아직 없어 두 블로그 항목·프로필·프롬프트는 만들지 않았다.
**목적**: 공식 자동 게시 수단이 없는 채널(티스토리 오픈 API 2024-02 종료, 네이버 글쓰기 API 2020 종료)을 위해, 게이트를 통과한 글을 **GitHub 이슈 1개(= 초안 1건)**로 만들어 운영자가 복사해 직접 발행하게 하는 기계를 만든다. 로그인·세션·쿠키 자동화는 만들지 않고 계정 정보는 저장·처리하지 않는다.
**브랜치**: `ai/claude/package-mode`(기준 `origin/ai/claude/channel-names` 5c57a7c = 작업 A). PR 생성·병합·Actions 실행은 하지 않았다(총괄이 처리).

### 한 일
- **레지스트리**(`pipeline/registry.py`): `MODES`에 `package`, `PLATFORMS`에 `tistory`·`naver`(필수 시크릿 `llm_api_key` 뿐). `package`는 이 두 platform에서만(blogger·jekyll-git은 오류), 이 두 platform은 `off`·`package`만, `channel.label`은 그 채널 라벨(티스토리·네이버), `profile` 필수, 시크릿은 `llm_api_key` 뿐이고 이름에 `PASSWORD`·`PASSWD`·`PWD`·`COOKIE`·`SESSION`·`LOGIN`·`CREDENTIAL`이 든 시크릿은 검증 오류(G-S7의 구조적 보장). A의 `ads` 규칙과 같이 동작(`on` 금지, 기본 `off`).
- **러너**(`pipeline/run.py`): `decide_delivery`에 `package`, 새 경로는 삽입뿐이고 기존 Blogger 줄은 9줄(docstring 2·import 1·`COUNTED_STATUSES`·`decide_delivery` 3·플랫폼 문구 2)만 바뀌었다. `package_issued`가 하루 상한에 센다. 순서: `PIPELINE_PAUSE` → `mode off` → `--auth-check` 거절(`AUTH_CHECK_UNSUPPORTED`) → `BLOGGER_PUBLISH` 거절(`INVALID_PUBLISH`) → 수동 주제 가드레일 → 이력·상한 → LLM 키 → **사전 점검**(`GITHUB_TOKEN`·`GITHUB_REPOSITORY`, 같은 채널의 열린 `초안` 이슈 3건 이상이면 `PACKAGE_BACKLOG`로 건너뜀, 종료 0) → 주제·생성·게이트 → 이슈 만들기. 연습 실행은 이슈 본문을 만들어 실행 요약에만 보이고 GitHub 호출 0회. 실패는 `PACKAGE_FAILED`(분류별 종료 코드: `auth_failed`·`too_long` 2, 나머지 1).
- **어댑터**(`pipeline/publishers/issue_package.py`): `build_issue()`(순수 함수)와 `IssuePackagePublisher`(urllib, 의존성 추가 없음). 멱등(본문 첫 줄 숨은 표지 `draft-id`, 열림·닫힘 모두), 라벨 `초안`·`채널:<라벨>` 보장, 제목 `[초안][<채널>] <글 제목 60자>`, 본문 구역(복사용 제목·본문·해시태그·이미지 표·근거 출처·게이트 결과·체크리스트 8항목). 소독(G-L9): `@멘션`·`#숫자`·`GH-숫자`·`<!--` 뒤 영폭 공백, 펜스를 본문의 백틱 줄보다 길게, HTML 재정화와 제어·방향 문자 제거, 네이버 마크다운 이스케이프, 고정 접두사·라벨, 이슈 한도 안에 못 들어가면 잘라 올리지 않고 `too_long`으로 실패, 정화 뒤 제목·본문이 비면 `invalid_draft`(종료 2). **이슈 만들기 요청은 한 번만 보낸다**(D-74): 만들어졌는지 모호한 실패(응답 유실·시간 초과·5xx)는 다시 만들지 않고 같은 표지를 한 번 찾아 있으면 쓰고 없으면 종료 1로 멈추며 '이슈가 만들어졌을 수 있으니 확인' 안내를 붙인다 (처음에는 바깥 루프가 확인 뒤 최대 3번 다시 만들었고 독립 검증이 응답 유실+목록 지연이면 같은 글이 둘 생긴다고 지적해 고쳤다 — N1). HTTP 4xx 거절은 다음 실행이 다시 한다. 적체 점검은 라벨 `폐기`가 붙은 열린 이슈를 세지 않는다(초안 현황판과 같은 규칙: 폐기 = 라벨 `폐기` 또는 닫기).
- **워크플로**(`tistory.yml`·`naver.yml`): `[티스토리] 초안 패키지 만들기`·`[네이버] 초안 패키지 만들기`. `blogger.yml`의 plan→generate 구조, 권한 `contents: write`(이력)·`issues: write`뿐, 시크릿은 Gemini 키와 기본 `GITHUB_TOKEN`뿐, 입력 `blog`·`topic`·`dry_run`(기본 켜짐), `PIPELINE_PAUSE`, cron 하루 1회(UTC 05:20·06:20 — Blogger 02:00·Chance :17/:47·감시 03:30/15:30·모음 :40과 겹치지 않음), 대상 0개면 초록 + `::notice::` + 요약.
- **감시**(`pipeline/health.py`): `OK_STATUSES`·`REAL_POST_STATUSES`에 `package_issued`(새 상태가 STALE·NO_ACTIVITY를 오판하지 않게).
- **독립 검증 1차 반영**(별도 세션, head `e95f54d` — 병합 가능·blocking 0): 총괄이 반영하라고 한 N1(모호하면 멈춘다)·N2(문서 정정)·N3(제어·방향 문자)·N4(`invalid_draft`)·N5(시험 구멍 R14·A57·A26)·N6(6-12 `HISTORY_WRITE_FAILED`)·N7('구조적 보장' 정정)·N9(체크리스트 두 줄)·N11(공개 저장소 한 줄)을 새 커밋 `7e1cd12`로 쌓았다. N8은 통합 때 총괄, N10·N12는 하지 않았다.
- **시험**: 새 시험 232개 — `tests/package_helpers.py`(가짜 GitHub·임시 저장소·가짜 게시자)·`test_package_registry`(31)·`test_issue_package`(106)·`test_package_run`(63)·`test_package_workflows`(19)·`test_package_docs`(13). 기존 시험 갱신: `test_workflow_names`(이름 표 2개·run-name 8개·구분 5종·`PREVIOUS_NAMES`)·`test_draft_upload`(상한 상태 집합).
- **문서**: `docs/ARCHITECTURE.md`(§2-1 표·§3·§4 Package 행·§4-1 코드표와 분류표·§5·§7-B/B-2 + 블로그 주소·주제를 받으면 해야 할 일 체크리스트·§9), `docs/ACTIONS_GUIDE.md`(3-19 읽고 직접 발행하는 법·6-12·6-13·표·용어), `HANDLER.md`, `docs/SECURITY_GUARDRAILS.md`(G-S7·G-L9·REG-1 행·승인 없이 하면 안 되는 행동), `docs/ENGINEERING_GUIDE.md`, `docs/CHARTER.md`, `docs/DEFECT_REGISTER.md`(D-73·D-74·관측 체크리스트 2행).

### 알아 둘 것
- **`docs/REQUEST_BRIEFING.md`는 총괄 소유라 이 PR에서 고치지 않았다.** 그 표를 읽는 시험 2개(`KoreanNamesTest.test_docs_tables_list_every_workflow_with_its_current_name`·`BriefingTest.test_real_briefing_covers_current_repository`)는 패치(`C_request_briefing_table.patch`, 제어 줄 1곳·소개 문장 1곳·이름 표 2행)를 얹기 전까지 실패하고 검증기 `BRIEF-1` 경고가 1건 더 난다. 패치를 얹으면 전부 통과한다.
- **지금은 대상 0개다.** 블로그 주소·주제(사용자 입력)를 받으면 `docs/ARCHITECTURE.md` §7-B-2 체크리스트를 따른다 — 프로필·프롬프트·레지스트리 항목은 그때 만든다. 이미지·출처를 자동으로 고르는 단계는 파이프라인에 없어(어댑터에는 표와 자리만 있다) 이슈에는 "자동으로 고른 이미지가 없다"가 나온다.
- 이 채널에서 쓰지 않는 `BLOGGER_PUBLISH`·`--publish`·`--auth-check`는 조용히 무시하지 않고 설정 오류(종료 2)로 거절한다(읽기만 하려던 요청이 이슈를 만들어 버리지 않게). 워크플로 입력에는 그 값이 없어 로컬 실행에서만 생긴다.
- 환경변수 이름 `BLOGGER_TOPIC`을 그대로 재사용한다(이름이 Blogger식이다 — 정리는 후속 후보).
- 이슈 본문의 `@이름`·`#숫자` 뒤에는 눈에 안 보이는 영폭 공백이 들어간다(알림·자동 링크가 안 가게 푼 것, 이메일·주소 안은 그대로). 복사한 글에도 따라가지만 보이지 않는다.
- 공개 저장소라 초안 이슈도 공개 페이지(검색 색인 가능)다 — 운영자가 올리기 전에 같은 글이 먼저 공개된다(승인된 D4). 이슈 본문의 주소(URL)는 소독하지 않는다. 푸시 뒤에는 이슈 본문 한도의 단위(글자 vs 바이트)도 관측한다(미확인).
- 첫 실제 package 블로그를 레지스트리에 넣을 때 `tests/test_package_registry.py`의 `test_the_real_registry_has_no_package_blog_yet`와 실제 키 목록을 `["chance", "blogger_macat"]`로 고정한 기존 시험을 함께 고치고, 새 이력 파일을 `_config.yml` `exclude`에 더한다(광고 표면 — T3 승인). ARCHITECTURE §7-B-2 체크리스트 3-1·3-2.
- 감시 요약표(`scripts/watchdog.py` `_history_post_stats`)와 확인 필요 모음(`pipeline/inbox.py` `PUBLISH_STAGE`·초안 분류)은 `package_issued`를 아직 모른다 — package 블로그가 실제로 등록되기 전에 반영할 것(모음은 작업 B의 초안 현황판이 이슈 라벨로 센다).
- 확인 필요 모음(`scripts/ops_inbox.py`)은 `.github/workflows` 폴더의 모든 파일을 읽어 파일마다 최근 실행을 확인하므로(코드로 확인, 실제 동작은 미확인) 새 워크플로 2개의 실패도 따로 고치지 않아도 모인다.
- 요약 머리(`### <key>`)는 작업 B가 `### [<채널>] <블로그 이름>`(`summary_head()`)으로 바꾼다. 이 PR의 package 요약은 `_summary_head()` 한 곳에서 머리를 쓰므로 두 PR을 합칠 때 그 한 함수를 B의 `summary_head()`로 잇고 머리를 `### tistory_test` 꼴로 단언하는 시험 3곳(`tests/test_package_run.py`)을 새 머리에 맞춰 고친다.
- main이 `f8724b7`(작업 A 병합 묶음)로 앞서 있어, 총괄이 `git rebase --onto origin/main 5c57a7c ai/claude/package-mode`로 옮기게 된다. 임시 브랜치에서 미리 해 보니 코드·시험·워크플로·문서 커밋은 충돌 없이 얹히고 `WORKLOG.md`만 맨 위 같은 자리(main의 새 항목 2개)라 한 곳 충돌했다 — 양쪽 항목을 모두 남기면 된다(이 항목을 맨 위에).

### 검증 증거
- **전체 시험**(`python -X utf8 -m unittest discover -s tests`): 1차 커밋 `9647e41` 작업 트리 패치 없이 **2424개 중 실패 2**(REQUEST_BRIEFING 표를 읽는 시험 둘, 904초) → `cbb97fd`+패치 2430개 OK(612초) → `10a8170`+패치 2431개 OK(543초) → `6acc2a3`+패치 2433개 OK(367초) → **독립 검증 반영 코드 커밋 `7e1cd12`+패치 2449개 OK**(357초, 작업 폴더의 worktree). base 2217개 대비 +232(이 뒤 커밋은 `tests/test_package_docs.py`의 단언 한 곳과 `WORKLOG.md`뿐이다).
- **origin/main `f8724b7` 위로 임시 재베이스**(`git rebase --onto origin/main 5c57a7c`, 임시 브랜치, 커밋 일곱 개): 코드·시험·문서 커밋은 충돌 없이 얹히고 `WORKLOG.md`만 맨 위 같은 자리(main의 새 항목 2개)라 한 곳 충돌한다 — 양쪽 항목을 모두 남기고 이 항목을 맨 위에 둬 풀고 패치를 얹은 전체 시험 **2454개 OK**(348초; main 자체 2222개 + 새 시험 232개). 이 브랜치 자체는 건드리지 않았다.
- `python scripts/validate_repo.py --base origin/ai/claude/channel-names`: 오류 0, 경고 2(`BRIEF-1` 새 워크플로 2개가 브리핑 표에 없음 — 패치로 사라짐, `LIQUID-1` 기존).
- `pyflakes pipeline scripts tests generator.py blogger_generator.py`: base와 같은 16건(줄 번호를 뺀 목록 동일, 새 경고 0). `vermin --target=3.10- pipeline scripts tests …`: 최소 3.10, 위반 0. 3.12 전용 f-string 문법 점검 바뀐 파일 전부 0건. `actionlint 1.7.12 .github/workflows/*.yml`(12개): 0건. `git diff --check`: 0.
- **Blogger 경로 불변**: 시나리오 385개 중 383개 바이트 동일(비교 476,995바이트·생성 파일 195개), 2개는 의도한 문구 차이(플랫폼 안내문·모드 허용 목록, 종료 코드 같음). CLI 명령 20개 20/20 동일. `pipeline/blogs.json` diff 0줄, `run.py` 기존 줄 변경 9줄.
- **변이 시험** 146개(1차 83·2차 25·3차 5·4차 1·5차 4·6차 27·7차 1): 시험이 잡은 것 140개, 생존 6개(동등 변이 1·시험 구멍 5 — 구멍은 시험을 보강한 뒤 같은 변이를 다시 돌려 모두 잡았다).

### 못 한 검증
- 실제 Actions 실행(대상 0개 초록, 이름 정렬), 실제 GitHub 이슈 API 호출(권한·라벨 생성·응답 모양), 이슈의 복사 가능 여부·티스토리 HTML 모드·네이버 스마트에디터 붙여넣기 서식, 새 이슈 알림 도착, 저장소 Workflow permissions 설정이 `issues: write`를 막는지, Python 3.10·Linux에서의 전체 시험(로컬은 Windows·3.12 — `vermin`으로 3.10 호환만 확인). 푸시·병합 뒤 관측이 필요하다(DEFECT_REGISTER 관측 체크리스트 마지막 두 행).

---

## [2026-10-27] Claude – Chance 초안 → 사람 승인 후 공개 흐름(레지스트리 publish_flow, 기본 꺼짐) 추가 (작업요청서 5 PR-E, T2, 켜는 것은 T3)

**작업자**: Claude (구현 세션, 독립 검증은 별도 세션)
**대상**: Chance_Blog
**등급**: T2(생성기·워크플로·레지스트리 스키마의 새 선택 필드·새 모듈·워치독·시험·문서). `publish_flow`를 `pr`로 켜는 것은 별도의 T3(게시 방식)이고 이 변경은 켜지 않는다. `mode`·시크릿·광고 표면(`index.html`·`_config.yml`)·`pages.yml`·Blogger·발행 빈도·`인수인계/작업내용.md`·`docs/SESSION_START.md`·`docs/REQUEST_BRIEFING.md`는 바꾸지 않았다.
**승인 근거**: 운영자 채팅 2026-10-27 "추천대로 진행해줘"(`docs/analysis/2026-10-27_channel-management-plan.md` D1 (a): 구현하되 **기본 꺼짐**). 켜는 승인은 아직 없다. 켜는 승인에는 저장소 설정 확인과, 병합·닫은 초안 브랜치의 7일 뒤 자동 삭제(CHARTER T3 '브랜치 삭제'에 닿음)가 함께 들어간다.
**목적**: 구글 게시자 정책은 수동 검토 없이 자동 생성된 콘텐츠에 광고를 두지 말라고 안내한다. Chance 글을 초안 브랜치와 승인 PR 로 올리고 운영자가 PR 을 병합해야 공개(닫으면 폐기)되는 흐름을 레지스트리 스위치 하나로 고를 수 있게 한다.
**브랜치**: `ai/claude/chance-approval-flow`(기준 `origin/ai/claude/channel-names` `5c57a7c` = main `e71a6ec` + 작업 A. 작업 A 는 그 사이 main 에 병합됐다 — #47 `f8724b7`. `git rebase --onto origin/main 5c57a7c ai/claude/chance-approval-flow` 로 옮긴다: 임시 clone 에서 해 봤고 충돌은 `WORKLOG.md` 맨 위 한 곳뿐이었다 — 이 항목을 맨 위에 두면 되고, 그 위에서 전체 시험 2497개가 통과했다). PR 생성·병합·Actions 실행은 하지 않았다(총괄이 처리).

### 한 일
- **레지스트리**: `publish_flow`(`direct` 기본·`pr`)와 검증(값 집합·`jekyll-git`에서만·`pr`이면 `mode: auto`). 작업 A 가 더한 `channel`·`ads` 필드와 나란히 있다. Chance 항목에 `"publish_flow": "direct"`. 값을 읽지 못하거나 틀리면 직접 게시로 떨어지지 않고 멈춘다.
- **새 모듈** `pipeline/drafts.py`(슬롯 판정 `DRAFT_PENDING`·`DRAFT_CHECK_FAILED`, 브랜치 이름, PR 제목·본문 소독 `neutralize`, 표준 라이브러리 GitHub 클라이언트)·`pipeline/draft_flow.py`(초안 올리기·PR 열기·실패 시 브랜치 보존·다음 틱 PR 다시 열기·오래된 브랜치 정리, CLI `flow`·`deliver`). **이력 항목만 생성 시점에 main 에 따로 커밋**하고 PR 에는 글 파일 둘만 둔다 — 열린 초안이 여럿이어도 `history.json` 충돌이 없고 슬롯·제목·이미지 중복 검사가 지금 그대로다(이력을 PR 안에 두면 충돌함을 실제 git 으로 재현). 별도 원장 파일(`drafts.json`)은 두지 않았다.
- **`generator.py`**: 승인 흐름이면 이력 항목에 `flow`·`branch`·`paths`, 결과 `DRAFT_CREATED`, 슬롯 판정 다듬기, 연습 실행은 '올리지 않습니다'. 직접 게시 경로는 그대로.
- **`chanceblog.yml`**: `pull-requests: write`, `발행 흐름 확인` 단계, 커밋 단계 조건에 `&& steps.flow.outputs.flow != 'pr'`, 마지막 `초안 올리기와 승인 PR 열기` 단계. **`watchdog.yml`**: `pull-requests: read`. 워크플로 `name`·`run-name`의 `[Chance]` 접두사(작업 A)는 그대로다.
- **워치독**: 열린 초안 PR 이 있으면 `STALE`·`NO_POSTS_DAY` 대신 `DRAFT_WAITING`(경고). 이 규칙이 맞게 돌도록 글이 올라온 시각을 병합 시각(`git log --first-parent`)으로 재고 병합하지 않은 초안 항목을 '글이 나온 날'로 세지 않는다(직접 게시에서는 결과 같음).
- **문서**: ARCHITECTURE §4-4(새)와 §1·§2·§2-1·§3·§4·§4-1·§4-2·§9, ACTIONS_GUIDE 3-17(새)과 여러 절, HANDLER, ENGINEERING_GUIDE(W6 예외·R15), SECURITY_GUARDRAILS(G-A10·G-L8·**G-C11** — 작업 A 의 G-C10 다음), OPS_INBOX(현황판이 알아볼 PR 모양), DEFECT_REGISTER(관측 체크리스트). 워크플로 이름은 작업 A 의 새 이름(`[구분] …`)을 쓴다. 결함 번호는 쓰지 않았다.
- **시험**: 새 시험 275개(`test_drafts`·`test_draft_flow`·`test_generator_drafts`·`test_chance_draft_workflow`·`test_draft_waiting` + 공용 `draft_helpers`, `test_workflow_names` +1)와 기존 시험 3개 파일 수정(`test_workflow_names` 권한·단계 비교, `test_manual_run_defaults` 커밋 단계 조건·배포 단계 찾기·레지스트리를 못 읽는 시험, `test_generator_slots`·`test_manual_run_defaults`의 `generator.main()`을 돌리는 두 클래스는 `draft_flow_on`을 직접 게시로 고정 — 켠 뒤에도 진짜 레지스트리 값·`git ls-remote` 네트워크 호출에 기대지 않게).

### 검증 증거
- 전체 시험 **2492개 통과**(기준 `5c57a7c` 2217개 → +275, 이 PC 354~1046초 — 다른 작업과 함께 돌 때 차이가 큼), `validate_repo.py --base origin/ai/claude/channel-names` 오류 0·경고 1(LIQUID-1, main 과 같음), pyflakes 새 경고 0(기준과 같은 16건), vermin 이 파일들 최소 3.7(저장소 전체 3.10), 3.12 전용 f-string 검사 0, actionlint 0.
- **direct 불변**: 같은 가짜 입력으로 main(`e71a6ec`)과 이 브랜치의 `generator.py`를 정기·수동·이미지 교체 24개 시나리오에서 돌려 종료 코드·표준 출력·요약·바뀐 파일 해시·호출 기록이 바이트 단위로 같음(**24/24**, 저장소 밖 도구). 음성 대조 2건은 '다름'으로 잡힘. 워크플로 YAML 은 `yaml.safe_load` 구조 비교로 새 단계 둘·권한 한 줄·조건 한 조각을 빼면 기준과 완전히 같음.
- **pr 흐름 시뮬레이션**(임시 bare origin + 로컬 clone + 실제 생성기 + 가짜 GitHub): 첫 틱 브랜치 push·이력 커밋·PR(403 뒤 다음 틱이 브랜치 내용으로 PR 다시 열기), 같은 슬롯 둘째 틱 `DRAFT_PENDING`, 병합 뒤 `ALREADY_PUBLISHED`, 정리 규칙, 슬롯 둘의 독립과 두 병합 순서, 대기 초안 제목 중복, 소독.
- **변이 시험 111개**를 작업 A 위로 옮긴 뒤 다시 돌려 **111/111 사망**(옮기기 전 첫 판에서 5개가 살아남았고 모두 시험 구멍이라 시험을 보강했다). 켜는 두 줄(`blogs.json`의 `publish_flow`·`REAL_PUBLISH_FLOW`)을 `pr`로 바꾼 사본의 전체 시험도 통과했다.

### 남긴 것 / 다음 AI에게 남기는 주의사항
- **실제 GitHub 에서는 한 번도 돌려 보지 않았다**(PR 만들기·라벨·병합 뒤 배포). 병합 직후 `direct` 첫 정기 실행(새 단계 `발행 흐름 확인`만 추가)과 켠 뒤 첫 수동 실행의 관측 목록은 `docs/ACTIONS_GUIDE.md` 3-17·`docs/DEFECT_REGISTER.md` 하단. 라벨 호출이 `pull-requests: write`만으로 되는지(`issues: write` 필요 여부)는 미확인.
- 켜기 전 운영자가 할 일: 저장소 설정 "Allow GitHub Actions to create and approve pull requests" 화면 확인(5-1 은 켜짐으로 기록, 미확인), 채팅 승인(T3). 켜는 변경은 `pipeline/blogs.json` 의 chance `publish_flow` 한 줄과, 그 값을 못 박아 둔 표지판 시험의 기준 한 줄(`tests/draft_helpers.py` 의 `REAL_PUBLISH_FLOW`)이다 — 레지스트리만 바꾸면 시험이 빨강이 된다.
- 승인 흐름을 켜면 이력의 글이 공개된 글이 아닐 수 있다(확인 필요 모음의 '최근 24시간 글 수'는 초안도 센다). 현황판은 `ai/draft/` 접두·라벨 `초안`으로 구분해야 한다. 닫은 초안의 슬롯·주제는 다시 쓰지 않는다.
- 봇이 연 PR 에는 검사가 안 돈다(GitHub 규칙). main 에 '상태 검사 필수'·'PR 필수' 보호를 켜면 병합과 이력 push 가 막힌다.
- 직접 게시에서도 레지스트리를 읽지 못하면(깨진 `blogs.json`) 글을 만들기 전에 멈춘다(`발행 흐름 확인` 단계가 빨강). 승인 흐름을 켠 채 레지스트리 오류로 승인 없는 게시가 나가지 않게 하려는 것이다 — 정상 레지스트리에서는 달라지는 것이 없다.

---

## [2026-10-27] Claude – 텔레그램·오토마우스 조사, 사용자 설정 메모 확인, 진행 현황 (문서 전용, 코드·워크플로·레지스트리·광고 표면 변경 없음)

**작업자**: Claude
**대상**: 공통 (문서)
**등급**: T1(문서)
**목적**: 사용자 요청 2건(텔레그램 알림+붙여넣기·오토마우스 자동 발행의 적용 가능성, 새 글 발행·초안 대기 알림)의 조사 결과와 사용자가 올린 설정 메모의 확인 결과를 기록하고 현황 문서를 갱신한다.

### 한 일
- 새 `docs/analysis/2026-10-27_telegram-and-rpa-feasibility.md`: 결론(알림 가능·권장, 오토마우스 비권장, 검토는 검토 화면이 있는 곳), 텔레그램 사실(한도·`copy_text`·이스케이프·토큰 노출 경로), 승인 버튼을 서버 없이 받는 구조 비교, RPA 기술·업무용 PC·정책, 채널별 권고, 확인 못 한 것·사용자가 확인할 것, 출처.
- 사용자 설정 메모(`인수인계/작업요청/Telegram_Auto_Posting_Setup_Guide.md`, 커밋 56313af): 시크릿 이름이 구현과 같음을 확인, 샘플 코드의 문제 3가지(`requests` 미설치·Markdown 모드·예외 출력으로 토큰 노출)를 문서 머리에 적고, 공개 저장소에 적힌 채팅 ID 값을 지움. 봇 `@chance_auto_post_bot` 이 존재하는 것을 공개 `t.me` 페이지로 확인(읽기 전용).
- `인수인계/작업내용.md`(헤더·§1·§2·§3 23번·§4 13~15번·§5), `인수인계/작업요청/README.md`.

### 관측·사실
- 이 PC 의 회사 프록시가 `telegram.org`·`core.telegram.org`·`web.telegram.org` 를 "비업무용 사이트 차단"(HTTP 403 안내 페이지)으로 막는다(`t.me`·`api.telegram.org` 는 열림). 조사 에이전트가 텔레그램 공식 문서를 못 읽은 원인.
- 조사 중 에이전트의 검색 호출 한도가 소진돼 일부 영역은 후기·Q&A를 보지 못했다. 교차 검증 단계는 세션 재시작으로 끝나지 않았다.
- 내장 브라우저가 `github.com` 을 "조직 정책으로 차단"(이전 시간대에는 열렸음) — 이 동안 PR 을 만들 수 없다.

### 남긴 것
- 사용자: GitHub 접속 허용(또는 허락), 텔레그램 시크릿 이름 확인·휴대폰에서 봇 `/start`, 알림 기능 병합 뒤 시험 워크플로 1회 실행, 필수 상태 검사 설정 확인.
- 병합 대기: PR-A(`ai/claude/channel-names`)·R3(`ai/claude/blogger-guardrails-round3`), 구현 중: E·B·C·TG.

---

## [2026-10-27] Claude – Blogger 주제 가드레일 3차 보강(D-64 ⑧ 2차 델타 검증 N2-1·N2-3~N2-7): 연결어 뒤 쉼표·도입구·한국어 상담 낱말 정렬·후치사 `~서`·`5G`·시험 구멍 15개 (T2, 독립 검증 델타 + 변이 증거)

**작업자**: Claude (구현 세션, 독립 검증은 별도 세션)
**대상**: Blogger
**등급**: T2 — 영문·한글 프로필의 절 경계·용량 면제 취소 패턴과 시험을 바꿨다(코드는 `pipeline/gates.py`의 설명 주석뿐). 대부분 금지를 늘리는 쪽(T1)이지만 한국어 후치사 `~서`와 `5G`처럼 막던 것을 푸는 부분이 있어 T2 로 둔다. 승인 근거: 2차 보강의 독립 검증 델타("병합 가능", `mode: draft`·한글 Blogger 전 권고 N2-1·N2-3~N2-7) + 총괄 지시. 실제 T2 승인은 총괄이 PR 에서 기록한다. **`mode`·시크릿·워크플로·`generator.py`·`registry.py`·광고 표면·`인수인계/작업내용.md`·`HANDLER.md`·`docs/SESSION_START.md`·`REQUEST_BRIEFING.md`·`ACTIONS_GUIDE.md`·`BLOGGER_API_SETUP.md`는 바꾸지 않았다**(`blogger_macat`은 off 그대로).
**목적**: 2차 보강(round2)의 독립 검증 델타가 `mode: draft`·한글 Blogger 를 켜기 **전에** 처리하라고 한 항목(`docs/DEFECT_REGISTER.md` D-64 ⑧)을 구현한다. 범위는 그 항목으로 한정했고 새 항목을 늘리지 않았다.
**브랜치**: `ai/claude/blogger-guardrails-round3` — **기준은 `origin/ai/claude/blogger-guardrails-round2`(899758587e88a008bdf4816a025b888ae9ab0b07)** 이고 그 브랜치는 아직 main 에 없다(PR 예정). round2 가 병합된 뒤 main 으로 `rebase --onto` 한다. PR 생성·병합·Actions 실행은 하지 않았다(총괄이 처리).

### 변경 사항
- **N2-1 연결어 바로 뒤의 쉼표**(`body_clause_split_patterns`): 영어 [0]·[1]·[5]·[6]의 연결어 뒤에 `,?`를 더했다(`therefore, ask your doctor`·`so, please ask…`·`thus, you should talk to…` — 검증자 29형이 모두 닫힌다). 한국어는 [1]·[4]·[5]에 같은 원리를 적용했다(`그러므로, 의사와`·`돼서, 의사와`·`그러나, 의사와`).
- **N2-2 현행 유지 + 결정 고정**: 영어 `or`·`unless`·`, then` 계열은 풀지 않았다(caveat 75문장 중 막히는 문장 main 8 → round2 38, `or`가 가장 크다 — 검증자 계산으로 `or`를 빼면 새 오탐 30→17). `docs/ARCHITECTURE.md` §7-1 '알려진 과잉 차단'과 시험 `STRICT_TRADE_OFF_EN`에 올렸다. **첫 실제 영어 초안의 `BODY_TOPIC` 빈도를 보고 `or`/`unless` 를 풀지 정한다.**
- **N2-3 한국어 `~서`·상담 낱말**: 후치사처럼 쓰인 `~서`(`에 대해서·관해서·위해서·통해서·인해서·비해서·의해서·관련해서·로서·에 따라서·앞서(앞서서)·여기서·거기서·저기서·어디서`)는 가르지 않는다(`보충제에 대해서 의사와 상담하세요.` 통과, 검증자 17문장 중 12개 풀림). `준비해서`·`소통해서`·`동의해서`는 접속 어미라 그대로 가른다(`대해서`류는 앞에 공백이 있는 낱말만 제외). 경계 패턴의 상담 낱말을 안전 패턴이 인식하는 것에 가깝게 늘렸다(완전히 같지는 않다 — 아래 V-1) — `주치의`·`한의원`·`영양사`(상담사는 `상담`이 이미 받는다), 앞에 붙는 `가까운`·`담당`·`전문`·`주변`·`동네`·`의료`·`건강`·`치과`·`한`, 부사 `우선`·`일단`·`미리`·`한번`과 부사 여러 개(`반드시 먼저 전문의`). `그렇기 때문에`·`이 때문에`·`그런 이유로`·`이런 이유로`는 `그러므로` 계열이라 닫았다. `므로`·`기 때문에`·`다 보니`·`거나`·`든지`·`아니면`·`또는`·`또한`·`게다가`·`그러면`·`물론`은 **넣지 않았다**: 검증자·구현자 정상 안내 표본 211문장에서 `므로`만 새 오탐 1(`…달라지므로 의사와 상담하세요.`)이고 나머지는 0이지만, 그 모양으로 쓴 자연스러운 정상 안내(`증상이 계속되면 쉬거나 병원을 방문하세요.`·`…달라질 수 있기 때문에 의사와 상담하세요.` 등)는 모두 새로 막힌다(영어 `or`와 같은 값). 한계로 문서화했다. 독립 검증(V-1)이 '맞췄다'는 표현이 사실보다 넓다고 짚어 고쳤다: 안전 패턴 [1]은 `진료·진찰·방문·도움·조언`+10자 안의 `의사·약사·전문가·전문의·의료진·병원` 같은 '행위 먼저' 표현도 면제로 인식하지만 경계 앞내다보기는 `상담·문의`만 받고, 상담 낱말 앞 수식어가 닫힌 목록이라 `내과`·`산부인과`·`정신건강의학과`·`믿을 만한`·`해당 분야`·`가족 주치의` 같은 말이 붙으면 면제만 남는다(독립 검증 V-1 — 한글 Blogger 를 켜기 전에 목록을 한 번 더 점검).
- **N2-4 열린 도입구**: 영어 [5]·[6]의 도입구를 넓혔다 — `you might/may want|wish to`·`you'll want to`·`you'd better`·`you really/definitely/certainly/probably should`·`you would be wise to`·`it would be wise to`·`it is advisable/recommended…`·`it makes sense to`·`I would suggest`·`we recommend`·`please do`·`kindly`·`don't forget to`·`do not hesitate to`·`feel free to`·`always remember to`·`take a moment to`·`be certain to`, 3인칭 주어(`people/readers/everyone/they/we should`…), 도입구 두 겹(`you should make sure to`), 상담 부사 `definitely`·`probably`·`really`·`certainly`·`simply`(뒤에 쉼표도), `refer to`·동명사(`asking`·`talking to`·`seeing a doctor`), 새 연결어 `however`(쉼표 없이도)·`accordingly`·`consequently`·`for this reason`·`nevertheless`·`nonetheless`·`that said`. 검증자 도입구 31형 중 열린 것 31→7(조건·부사절 `if in doubt,`·`to be safe,`·`of course,`… 6개는 '조건절 + 쉼표 + 상담 구절'과 구별할 수 없어 일부러 열어 뒀고, 수식어가 붙은 3인칭 주어 `anyone taking medication should`는 병렬 주어 정상 안내 `Pregnant women and anyone taking medication should talk to their doctor.`를 막아서 넣지 않았다 — 검증자의 3인칭 실험은 정규식에 공백 오류가 있어 이 문장을 놓쳤다). 연결어 뒤 부사절·5단어 이상 창·약한 동사+`or`/`while`/`as`·목록에 없는 도입구(`you are advised to`·`it is best that you`)도 한계다.
- **N2-5 용량**: 영어·한국어 `g`를 대소문자 구분(`(?-i:g)`)으로 바꿔 `a 5G phone`·`5G 요금제`가 용량으로 읽히지 않는다. `400mgs`·`100 ug`·`softgels`·`gummies`·한국어 `반 알`을 용량으로 읽는다. `ml`·`teaspoon`·`tablespoon`·`tabs`(브라우저 탭)·`a gram`(`a gram of curiosity`)·`스푼`·`2개`는 일상어 오탐이 있어 **넣지 않았다**. 공허하던 시험 `test_everyday_counting_words_are_not_doses`는 문장마다 금지 낱말과 상담 구절을 같이 넣고(면제 취소가 잘못 읽으면 막힌다) 같은 틀의 진짜 용량 짝이 면제 취소로만 막히는 것을 보는 시험으로 다시 썼다. 2차 보강 WORKLOG 의 틀린 문장("`5G` 는 용량으로 읽지 않는다(시험이 고정)")은 정정했다.
- **N2-6 시험 구멍 15개**: 영어 창 길이 4단어(강한·약한 동사)·창 안 하이픈·아포스트로피 낱말·상담 부사 두 개 연속·동명사 `talking`/`asking`/`consulting`, 한국어 `에게서`/`한테서` 제외·용량 뒤 두 글자 보호(`2정거장`)와 그 임계, 영어 용량 간격(`400 -mg`)·앞뒤 `\b`(`6 glasses`·`B12 tablets`), 한국어 `5gb` — 각각 그것만 잡는 표본을 더했다(검증자 변이 R66·R68·R69·R74~R77·R117·R118·R129·R130·R142·R144·R145·R161 모두 사망).
- **N2-7 문서**: `docs/ARCHITECTURE.md` §7-1(필드 표·절 경계 표·면제 취소·알려진 과잉 차단·한계), `docs/SECURITY_GUARDRAILS.md` G-C4 한계, `docs/DEFECT_REGISTER.md` D-64 ⑧, 이 항목. **시험·코드**: `tests/test_guardrails.py`(새 시험 5개 + 표본·그리드·조각·속도 입력 확장), `pipeline/gates.py`는 설명 주석만.
- **줄인 것(동등)**: 변이 시험에서 `even so`(연결어 `so`가 이미 가른다)와 `I suggest` 도입구의 `(?:you\s+)?`(도입구 `you`가 받는다)가 동등이라 패턴에서 뺐다.

### 검증 증거
- **L1**: `python -X utf8 -m unittest discover -s tests` **2165개 통과**(round2 head 2160개 → 새 시험 5개, 서브케이스는 수백 개 늘었다). `python -X utf8 scripts/validate_repo.py --base origin/main` 오류 0·경고 1(LIQUID-1, main 과 같음), pyflakes 새 경고 0, 바꾼 `.py` vermin 최소 3.7.
- **정기·연습 실행 출력**: 검증자 `compare_sched.py` 32개 시나리오와 `runner_matrix.py` 900개 조합이 round2 head 와 **바이트 단위로 같다**(JSON 전체 비교, 같은 입력).
- **검증자 하니스**(수정 없이 실행, round2 head 와 나란히): `tradeoff.py` 위험 17/27·정상 안내 영어 8/42·한국어 1/15 **전과 같음(새 오탐 0)**, `normal2.py` 영어 75문장 38개 그대로·한국어 15→13(풀림 2), `overblock.py` 영어 15/118·한국어 0/32·`overblock2.py`·`probe.py`·`bypass.py`·`named10.py`·`manual_topic.py`·`real_posts.py` 26편 **출력 변화 없음**, `ko_seo.py` 17문장 중 막히는 것 14→2, `ko_fp.py` `5G 요금제…` 풀림, `dose2.py` 영어 용량 인식 42→46/61·한국어 24→25/32(`5G` 오탐 제거), `grid2.py` 열린 연결어 1392→930·도입구 324→108·3인칭 96→24·연쇄 90→66·동사 378→246, 한국어 그리드 28/56→0/56. 8만 문장 말뭉치에서 일상 문장(`benign`)은 영어 0→0·한국어 710→710으로 새로 막힌 것이 없다.
- **변이(내가 직접)**: 바꾼 패턴 전부의 단일 편집 변이 903개(선택지 삭제·선택적 묶음 제거/필수화·수량자 약화·문자 클래스 한 글자 삭제·앞뒤내다보기 제거·`\b` 제거·`(?-i:)` 해제) 중 **877 사망**, 생존 26개 중 24개는 동등이다(앞쪽 선택적 쉼표 `,?` 4와 그 안의 문자 2, 이미 있는 선택지와 겹치는 `(?:care\s+)?` 2, 용량 숫자 `(?:[.,]\d+)*`·`\d+`·`{0,3}`·`+` 반복 14 — 마지막 숫자(말)만으로 맞는다, `하지만`/`그렇지만` 2 — `지만` 경계가 가른다). 나머지 2개는 전문가 낱말 끝의 `\b` 를 지운 변이로 동등은 아니다: `nursery`·`doctorate` 처럼 전문가 낱말로 시작하는 다른 낱말이 연결어 바로 뒤에 올 때만 달라지는 억지스러운 경우라 시험으로 고정하지 않았다. 이름 붙인 33개(검증자 구멍 15개 + 새 규칙) 중 33 사망. 첫 실행에서는 138개가 살아남았다 — 복수형·단수형 명사·단위, 전각 쉼표·괄호, 앞내다보기 없이 항상 가르는 경계, 세 번째 부사, 숫자말 앞뒤 경계(`phone tablet`·`gramophone`), 한국어 용량 `\s?`가 시험 구멍이라 표본을 더했고 나머지는 위 변이다.

### 못 한 검증
- Actions 실행, 실제 Gemini 영어 출력으로 본 탈락률(`BODY_TOPIC` 빈도), 한국어 글의 사람 눈 검토. `mode`·시크릿은 건드리지 않았다.

### 다음 AI에게 남기는 주의사항
1. 이 브랜치는 round2(아직 main 에 없음) 위에 쌓였다. round2 가 병합되면 `git rebase --onto origin/main ai/claude/blogger-guardrails-round2 ai/claude/blogger-guardrails-round3`로 main 에 올린다. 이 변경도 `mode: draft` 를 켜기 **전에** 병합한다(D-64 ⑧). 병합 뒤 첫 영어 초안(L3)에서 `BODY_TOPIC` 빈도를 보고 `or`/`unless`·한국어 `~거나`를 풀지 정한다(`STRICT_TRADE_OFF_*`·`GRID_OPEN_*`·ARCHITECTURE §7-1 을 같이 바꾼다).
2. 새 절 경계 패턴이나 도입구 선택지를 더하면 그것만 가르는 표본(`MIXED_BLOCKED_*`)과 조각(`AlternativeCoverageTest`의 `EN_LEAD_INS`·`KO_*`)이 같이 있어야 시험이 통과한다. 후치사 `~서`를 더 제외하려면 `KO_POSTPOSITION_PHRASES`에 표본을 더한다(`준비해서`처럼 접속 어미로 끝나는 낱말은 앞 공백으로 구분한다).
3. 알려진 한계: 쉼표만으로 이은 상담 구절·연결어 뒤 부사절·수식어 붙은 3인칭 주어·5단어 이상 창·약한 동사+`or`/`while`/`as`·한국어 `~므로`/`~거나`/`또는`/`또한` 연결·일상어와 겹치는 용량 단위(`ml`·`teaspoon`)·줄바꿈으로 갈린 두 낱말 용어는 통과한다. 용량 낱말 자체를 막는 목록은 넓히지 않았다.
4. `HANDLER.md`·`docs/ACTIONS_GUIDE.md`·`docs/SESSION_START.md`·`docs/REQUEST_BRIEFING.md`·`인수인계/작업내용.md`·`.github/editorial/BLOGGER_API_SETUP.md` 의 '2차 보강(D-64 ⑦) 진행 중' 문장은 총괄 문서 PR 몫이다. 새 결함 번호는 D-68부터(D-67 은 다른 작업 몫).

---

## [2026-10-27] Claude – 워크플로 이름 `[구분]` 접두사와 레지스트리 `channel`·`ads` 필드·검증 규칙 (작업요청서 5 PR-A, T2, 동작 변화 없음)

**작업자**: Claude (구현 세션, 독립 검증은 별도 세션)
**대상**: 공통 (워크플로 이름·레지스트리 스키마·검증기·문서)
**등급**: T2(워크플로 파일의 `name`·`run-name`, 레지스트리 스키마의 새 필드, 검증기 규칙). 광고 표면(`index.html`·`_config.yml`)·`mode`·시크릿·워크플로의 그 밖의 줄은 바꾸지 않았다. 승인 근거: 운영자가 2026-10-27 채팅으로 계획 보고의 추천을 전부 승인("추천대로 진행해줘") — D2(워크플로 `[구분]` 접두사)·D6(신규 채널 광고 금지 원칙의 레지스트리 반영).
**목적**: 채널별로 워크플로를 구분해 보이게 한다(Actions 목록은 이름순이라 접두사가 같은 것끼리 붙는다). 한글 Blogger·티스토리·네이버를 더하기 전에 이름 규칙과 `channel`·`ads` 선언·검증을 먼저 깐다.
**브랜치**: `ai/claude/channel-names`(origin/main 71dfde6에서 시작). PR 생성·병합·Actions 실행은 하지 않았다(총괄이 처리).

### 한 일
- **워크플로 10개의 `name`·`run-name`**(`.github/workflows/*.yml`): 맨 앞에 `[구분] ` — `[Chance]`(`chanceblog.yml`·`chance-fix-images.yml`·`issue-edit.yml`), `[Blogger]`(`blogger.yml`, 이름은 `[Blogger] 글 자동 작성(초안함 업로드)`), `[공통]`(나머지 6개). `name`은 대괄호로 시작해 큰따옴표로 감쌌다(따옴표가 없으면 YAML 문법 오류). 바뀐 줄은 `name`·`run-name` 16줄뿐이고 `on`·`jobs`·`permissions`·`concurrency` 등은 `yaml.safe_load` 결과가 main 과 같다. job 이름·단계 이름·이슈 제목 접두 `[Watchdog]`·`[운영] 확인 필요 모음`·라벨은 그대로.
- **레지스트리**(`pipeline/blogs.json`·`pipeline/registry.py`): 블로그마다 필수 `channel: {key, label}`(chance → `Chance`, blogger_macat → `Blogger`)와 `ads`(`off`·`pending_gate`·`on`, chance `on`·blogger_macat `off`, `defaults.ads` `off`). 검증 — channel: 필수·모양, 라벨이 허용 집합(`Chance`·`Blogger`·`Blogger 영문`·`Blogger 한글`·`티스토리`·`네이버`), 블로그 사이 라벨·key 중복 없음, **그 블로그 워크플로 `name` 이 `"[라벨] …"` 로 시작**(표준 라이브러리로 `name:` 줄을 읽는다 — `blogger.yml` 의 plan 잡은 pip install 없이 이 검증을 돌린다). ads: 값, `jekyll-git` 밖의 `on` 금지, `ad_surface: true` 도 `jekyll-git` 에만, `defaults.ads` 는 `off` 로 고정. `python -m pipeline.registry`·`pipeline.plan` 출력은 main 과 바이트 단위로 같다(18개 명령).
- **검증기**(`scripts/validate_repo.py`): **WF-12** — 모든 워크플로 `name` 이 `[구분] ` 으로 시작(구분 = 채널 라벨·`공통`·`내부`)하고 `run-name` 이 있으면 같은 접두사. WF-11 은 접두사를 뗀 이름 부분에 한글을 요구한다(`[공통]` 같은 한글 접두사가 대신 통과시키지 않게). **REG-5** — `jekyll-git` 블로그의 `ads` 선언이 광고 표면(`protected_paths`)의 실제 광고 코드(`adsbygoogle`·`googlesyndication`·`ca-pub-숫자`)와 같은지.
- **이름을 인용하던 곳**: 코드 안내문 5곳(`pipeline/health.py` 2·`pipeline/edits/runner.py`·`pipeline/inbox.py` 꼬리글·`scripts/verify_pages_deploy.py`)과 주석 몇 곳, 시험 이름 기대값, 문서(`docs/ACTIONS_GUIDE.md` 이름 표·`[구분]` 설명, `docs/ARCHITECTURE.md` §2-1·§3(`channel`·`ads`·광고 선언·품질 게이트 기준 제안)·§7-A, `HANDLER.md`, `docs/OPS_INBOX.md`, `docs/ENGINEERING_GUIDE.md` W10, `docs/SECURITY_GUARDRAILS.md` G-C10·WF-12·REG-5, `docs/ISSUE_EDITS.md`·`docs/COPILOT_GUIDE.md`·`docs/CHARTER.md`·`docs/DEFECT_REGISTER.md`·`.github/*`). 이름을 파일 경로가 아니라 **이름으로 찾는 코드는 없다**(워치독·점검 모음·워크플로 간 호출은 모두 파일 이름. 이름은 안내문과 모음 항목 제목에만 쓰인다) — 계획 보고의 주장이 맞았다.
- **시험**: `tests/test_workflow_names.py`(승인된 이름 10개 고정·접두사·run-name·레지스트리 채널과의 일치·job/단계 접두사 없음·정렬 인접·안내 문서에 모든 이름 있음·**접두사 없는 옛 이름 인용 검색**), `tests/test_registry.py`(channel·ads 규칙, `name:` 줄 읽기 모양), `tests/test_validate_repo.py`(WF-12·REG-5·WF-11 접두사), 이름 인용 시험 수정. `tests/test_run.py` 의 `make_root()` 는 워크플로 두 개를 `name` 한 줄짜리 스텁으로 쓴다.

### 알아 둘 것
- 모음(`[운영] 확인 필요 모음`) 이슈 본문에서는 외부 텍스트의 대괄호가 전각(［ ］)으로 바뀌어 `［Chance］ 글 자동 작성·게시` 처럼 보인다(링크 문법 무력화, 기존 동작). 시험으로 고정했다.
- 한 워크플로 파일을 채널이 다른 블로그 둘이 나눠 쓸 수 없다(라벨 중복 금지·이름 접두사 일치) — 한글 Blogger 등록 작업(PR-D)이 `blogger.yml` 을 재사용 워크플로로 바꾸고 채널별 래퍼를 둬야 한다. 플레이북(`docs/ARCHITECTURE.md` §7-A)에 적었다.
- 브랜치 보호의 '필수 검사' 지정 여부는 설정 화면을 보는 사용자만 확인할 수 있다. 필수 검사의 이름은 보통 job 이름이고 이 변경은 job 이름을 바꾸지 않았다(외부 지식, 미확인).
- 총괄 소유 문서(`docs/REQUEST_BRIEFING.md` 의 워크플로 이름 표 등)는 이 PR 에서 고치지 않았다 — 표 검사 시험 2개가 그 표를 보므로 총괄이 별도 패치(`A_request_briefing_table.patch`)를 얹어야 초록이 된다.

### 검증 증거
- **L1**: `python -m unittest discover -s tests` — 기준 main 71dfde6 **2145개 통과**(189.6초) → 브랜치 **2202개**(새 시험 57개: `test_workflow_names` +11·`test_registry` +19·`test_validate_repo` +26·`test_ops_inbox` +1). 총괄 소유 `docs/REQUEST_BRIEFING.md`를 이 PR에서 고치지 않아 그 표를 읽는 시험 2개(`test_docs_tables_list_every_workflow_with_its_current_name`·`test_operator_docs_do_not_use_the_old_english_names`)는 패치 없이는 실패한다(2200 통과·2 실패). 패치 `A_request_briefing_table.patch`(13줄, `git apply --check` 통과)를 얹으면 **2202개 모두 통과** — 처음 만든 커밋에서 368초, 그 뒤 봇 글 커밋(931d2dc) 위로 옮긴 커밋에서 다시 돌려 287초. 옮긴 뒤 바뀐 것은 `docs/ARCHITECTURE.md` 문구 3곳과 `docs/ACTIONS_GUIDE.md` 빈 줄 하나뿐이고, 문서를 읽는 시험 64개를 패치 적용본에서 다시 돌려 통과했다. 네트워크 없이 돈다.
- **L0**: `python scripts/validate_repo.py --base origin/main` 오류 0·경고 1(LIQUID-1, main과 같음)·AD-1 통과, `actionlint` 1.7.12 10개 파일 지적 0, `pyflakes` 새 경고 0, `vermin --target=3.10-` 최소 3.10, `git diff --check` 0.
- **동작 불변**: CLI 21개(`pipeline.registry`·`pipeline.plan` 변형 18개·`pipeline.run --blog … --dry-run` 2개·`validate_repo --json`)의 표준 출력·표준 오류·종료 코드 63개 파일이 main과 바이트 단위로 같다. 워크플로 YAML은 `git diff` 상 `name`·`run-name` 16줄 외 0줄, `yaml.safe_load`로 읽은 `on`·`jobs`·`permissions`·`concurrency`·`env`가 10개 파일 모두 main과 같다.
- **변이(직접 돌림)**: 레지스트리 27·검증기 19·데이터 15·문서/시험 코드 8 = 69개, 모두 시험이 잡는다(첫 판에서 접두사 뒤 공백이 둘인 이름을 거르는 시험이 없어 하나가 살아남았고 시험을 보강했다).

### 못 한 검증
- Actions 에서의 실제 실행(이름·실행 제목이 목록에 어떻게 보이는지, 목록의 정렬 순서), 브랜치 보호 설정 화면. 푸시·병합 뒤 관측이 필요하다.

---

## [2026-10-27] Claude – 계획 승인 반영과 9시 슬롯 관측 (문서 전용, 코드·워크플로·레지스트리·광고 표면 변경 없음)

**작업자**: Claude
**대상**: 공통·Chance (문서)
**등급**: T1(문서)
**목적**: 사용자 승인("추천대로 진행해줘", 2026-10-27 채팅)을 작업요청서 5 계획 보고와 현황 문서에 반영하고, 2026-10-27 9시 슬롯 정기 실행(#79)의 관측 결과를 기록한다.

### 한 일
- 승인 반영: 계획 보고 §0 승인 기록·제목 문구, `인수인계/작업내용.md`(헤더·§1·§2 작업요청서 5 행·§3 21번·§5), `인수인계/작업요청/README.md` 5번 행, `docs/REQUEST_BRIEFING.md` §8, `docs/DEFECT_REGISTER.md` 해외 소스 관측 행.
- 9시 슬롯 관측(읽기 전용: GitHub REST 실행 목록·커밋·공개 실행 화면의 주석, 공개 사이트, 원문 페이지; 단계 로그는 로그인이 없어 못 읽음):
  - 실행 #79(정기, 00:27 UTC 시작·3분 37초, 성공, main 71dfde6) → 봇 커밋 931d2dc(00:30:56 UTC) → `사이트 자동 배포`(workflow_dispatch) 00:32:03 UTC 성공. 공개 주소 두 개 200, 사이트맵 21건 중 새 글 2건, `posts.json` 반영.
  - 공개 주석: 경고 `모든 뉴스 소스 수집에 실패했습니다…`, 알림 `'사회·정책' 분야에 후보가 없어 '경제·일' 분야로 대체했습니다.`, Node.js 20 폐기 경고, `ubuntu-latest` 가 2026-10-19부터 Ubuntu 26으로 옮겨 간다는 안내(워크플로는 파이썬 버전을 고정해서 쓰지만 유지보수 후보).
  - 같은 코드로 사회·정책 분야를 로컬에서 읽어 보면(다른 시각): 집행위원회 소식 30건 중 0건 사용(EXCLUDED 16·AGE 14), 통계청 사회는 `ParseError: mismatched tag: line 169, column 2`. 통계청 피드 주소가 00:35 UTC에 점검 안내 HTML(`We're sorry! The website is currently unavailable`, 200, `text/html`, 92,815바이트)을 돌려줬고 약 10분 뒤 정상 Atom(198,646바이트, `application/atom+xml`)이었다 → 같은 시각 실행의 수집 실패와 같은 원인으로 보이나 실행 로그 원문은 못 읽었다.
  - 글 1쌍(`2026-10-27-KR/EN-093056`, 경제·일, DG Energy 항목 = CINEA 보도): front matter 첫 줄 `layout: post`, 글 끝 CC BY 4.0 인용 줄·AI 고지문(한·영) 확인. 원문 대조: 67건·€2.88 billion 일치. 모델이 받은 요약은 194자 한 문장뿐(요약 100자 이상이라 페이지의 메타 설명도 읽지 않음)이고 글은 약 5,000자 — 한국어 글에만 원화 환산 "한화 약 4조 2천억 원", 두 글에 평가 기준·절차 서술(원문에 없음), 한국어에 "민관 공동"·수소·가스망, 원문의 "예산의 약 5배·20여 개국·2027년 1월 결과"는 빠짐.

### 남긴 것
- 단계 로그의 `소스 …` 줄과 분야 표(로그인 필요), 통계청 점검 시간대 반복 여부(18시 슬롯부터 며칠), GOV.UK·통계청 글의 첫 발행 관측.
- 원문 근거가 얇은 문제의 보강(프롬프트에 환산·절차 서술 금지 한 줄 — T2; 원문 발췌를 읽을지는 사용자 결정, 기본값 변경 없음)은 Task 5 구현 PR 병합 뒤 별도 PR. 결함 번호는 그때 레지스터에 올린다.
- 이 PR 은 계획 보고서 PR 과 하나로 병합한다(같은 브랜치).

---

## [2026-10-27] Claude – 작업요청서 5 계획 보고 (문서 전용, 코드·워크플로·레지스트리·광고 표면 변경 없음)

**작업자**: Claude
**대상**: 공통 (문서)
**등급**: T1(문서) — 구현은 승인 뒤 PR-A~E
**목적**: 사용자가 2026-10-27 채팅으로 지목한 작업요청서 5의 첫 단계(§6-1 계획 보고)를 낸다. 요청서의 사실 4건을 직접 확인하고, 워크플로 재분류·이름 변경안, 얇은 채널 워크플로 구조, 초안 이슈·현황판, 레지스트리 변경안, AdSense 선택지 비교, 보안, 구현 순서를 정리한다.

### 한 일
- 새 `docs/analysis/2026-10-27_channel-management-plan.md`: 결정 D1~D8과 추천, 사실 확인(AdSense 두 건은 구글 공식 문서 원문 확인, 티스토리 API 종료·에디터·이미지·robots.txt·약관은 별도 조사 에이전트 2개가 읽기 전용으로 확인), 현황, 워크플로 표, 구조·인박스·레지스트리·AdSense 비교·보안·구현 순서·사용자 몫·미확인.
- `인수인계/작업내용.md`(§1·§2·§3 21번·§4 9~12번·§5), `인수인계/작업요청/README.md` 표, `docs/REQUEST_BRIEFING.md` §8.

### 남긴 것
- 사용자 답(D1~D8). 승인된 것부터 PR-A(이름 접두사·`channel` 필드·검증 규칙)로 구현.
- 이름 변경 때 브랜치 보호의 '필수 검사' 지정 여부는 사용자만 확인 가능(미확인).

---

## [2026-10-27] Claude – Blogger 주제 가드레일 2차 보강(D-64 ⑦ 권고 N-1·N-3·N-4·N-5·N-7): 쉼표 없는 접속어·용량 단위·패턴 따로 컴파일·시험 구멍·수동 주제 가드 순서 (T2, 독립 검증 델타 + dry-run 증거)

**작업자**: Claude (구현 세션, 독립 검증은 별도 세션)  
**대상**: Blogger  
**등급**: T2 — 레지스트리가 받은 설정을 돌리는 `pipeline/gates.py`(절 경계 계산)와 `pipeline/run.py`(수동 주제 가드 순서) 코어를 바꿨다. 프로필은 금지를 늘리는 쪽으로만 바꿨다(T1). 승인 근거: 독립 검증 델타("병합 가능", `mode: draft` 전 권고 5건) + 아래의 dry-run·변이 증거. 실제 T2 승인은 총괄이 PR 에서 기록한다. 운영자 승인(2026-10-26 채팅 "3. …가드레일을 설정하고 진행")의 범위 안(목록을 막는 쪽으로만 강화)이다. **`mode`·시크릿·워크플로·`generator.py`·광고 표면·`인수인계/작업내용.md`·`HANDLER.md`·`docs/SESSION_START.md`·`REQUEST_BRIEFING.md`·`ACTIONS_GUIDE.md`는 바꾸지 않았다**(`blogger_macat`은 off 그대로).  
**목적**: PR #43(main 0da8221)의 독립 검증 델타가 `mode: draft` 를 켜기 전에 처리하라고 권고한 항목(`docs/DEFECT_REGISTER.md` D-64 ⑦)을 구현한다. 범위는 권고 항목으로 한정했고 새 항목을 늘리지 않았다.  
**브랜치**: `ai/claude/blogger-guardrails-round2`(origin/main 71dfde6에서 시작). PR 생성·병합·Actions 실행은 하지 않았다(총괄이 처리).

### 변경 사항
- **N-1 쉼표 없는 접속어**(`pipeline/profiles/*.json`의 `body_clause_split_patterns`): 접속어 **바로 뒤에 상담 구절**(상담 동사 `talk to`·`speak with`·`check with`·`consult`·`ask` + 전문가 낱말)이 올 때만 가르는 패턴을 더했다. 쉼표는 있어도 없어도 된다(`…lower your blood pressure so ask your doctor.` 가 막힌다). 접속어 `so`·`yet`·`while`·`then`·`or`·`because`·`since`·`as`·`unless`·`otherwise`·`therefore`·`thus`·`hence`·`plus`·`and`·`which is why`·`which means`·`meaning`·`except that`, 도입구 `you should`·`you can`·`make sure to`·`remember to`·`it is wise to`·`consider` 등. `see`·`call`·`visit`·`contact`·`seek`은 인과·순서 접속어와 쓰일 때만 가른다(`or see a specialist` 같은 서술을 가르지 않으려고). 한국어는 `~고,`·`~서`(돼서·그래서·따라서·고 나서; 장소의 `에서`는 제외)·`그러므로/그러니/그러니까`·`(먼저 의사와 …)`. 검증자의 연결어 그리드 영어 69행 중 지금까지 통과하던 32행 가운데 **22행을 닫았다**(남은 10행은 쉼표만으로 이은 것과 같은 계열이라 일부러 열어 뒀다: `, `·`, please`·`, just`·`, also`·`, of course,`·`, if you want,`·`, remember to`·`, be sure to`·`, make sure to`, 그리고 하니스가 `<br>`을 글자 그대로 넘겨서 생기는 `<br>` 행 — 실제 실행은 줄바꿈으로 읽어 막는다). 한국어 그리드는 10행 중 8행을 닫았다(남은 것은 `, 의사와…`·`~는 점, 의사와…`). 대가: 같은 모양의 정상 안내가 더 막힌다 — 검증자의 정상 안내 표본(영어 42·한국어 15)은 새로 막히는 것이 0개, 내가 쓴 정상 안내 68문장 중 14개(`…, which is why you should talk to your doctor`·`Do not start any supplement unless you check with your doctor`·`can then ask`·`임신 중이라서 의사와 상담이 필요해요` 등)는 새로 막혀 시험 `STRICT_TRADE_OFF_*`가 고정한다.
- **N-3 용량 면제 취소**(`body_safe_veto_patterns`): 숫자+`mg`·`mcg`·`μg`·`IU`만 인식하던 것을 `milligrams`·`micrograms`·`grams`·`g`·`units`·`capsules`·`tablets`·`0.4 g`·`10,000 units`·`400-mg`·영어 숫자말(`four hundred milligrams`·`half a tablet`)로, 한국어는 `g`·`그램`·`정`·`캡슐`·`알`·`한 알`·`두 캡슐`로 넓혔다. `a handful of`·`2정거장`·`프로그램` 같은 일상어는 용량으로 읽지 않는다(시험이 고정). **정정(3차 보강, D-64 ⑧ N2-5)**: 처음 쓴 이 줄에는 `5G`도 읽지 않는다고 적었지만 틀렸다 — `g`가 대소문자를 가리지 않아 `a 5G phone`·`5G 요금제`가 용량으로 읽혔다(상담 구절이 든 문장에서 막힘). 시험 문장에 금지 낱말·상담 구절이 없어 공허했고, 3차 보강에서 `g`를 대소문자 구분으로 고치고 시험을 다시 썼다. **용량 낱말 자체를 막는 목록(`banned_*`의 `mg`·`IU` 패턴)은 넓히지 않았다** — 상담 구절도 막는 낱말도 없는 `Take 400 milligrams of magnesium before bed.`는 그대로 통과한다(범위 밖, 총괄 결정).
- **N-4 절 경계 패턴을 따로 컴파일**(`pipeline/gates.py` `_clause_splitter`·`_split_clauses`): `(?:p1)|(?:p2)` 하나의 정규식으로 합치던 것을 패턴마다 따로 컴파일·탐색하고 겹치거나 맞닿은 경계를 합친다. 레지스트리는 패턴을 하나씩 컴파일해 검사하므로, 합치면 `(?i)`로 시작하는 패턴이나 같은 이름의 묶음이 검증을 통과하고도 실행 중 `re.error` 가 됐다(검증자 재현 `(?i)\s+whereas\s+`). 지금은 그 설정이 오류 없이 검증되고 그대로 돈다 — 시험이 '레지스트리가 받은 패턴은 본문 검사가 예외 없이 돌린다'를 고정한다.
- **N-5 시험 구멍 5개**: 대문자 접속어(`, BUT`·`SO ASK YOUR DOCTOR`), 문장 끝 `!`·`?`·`。`·`！`·`？`, 수동 topic 의 30자 뒤에 있는 금지어, 수동 topic 가드가 본문 목록을 써도 통과하던 것(`remedy`·`heal`·`treat`·`pharmacy` 는 주제 목록에만 있다), 한국어 `400 mg`(띄어 쓴 용량) — 각각 그것만 잡는 표본을 더했다. 새 패턴마다 그 패턴만 가르는 문장이 있어야 하는 시험(`ClauseScopedExemptionTest`)은 그대로 통과한다(영어 `, and`·` and` 규칙은 새 규칙과 겹쳐 '앞에 상담·뒤에 위험한 권유'·`and see …` 표본을 더했다).
- **N-7 수동 주제 가드 순서**(`pipeline/run.py`): `BLOGGER_PUBLISH=draft`인데 시크릿이 하나도 없고 주제가 막히면 `UPLOAD_SKIPPED`('저장소 파일에만 저장합니다') 안내가 먼저 나온 뒤 `TOPIC_BLOCKED` 종료 2 로 끝났다. 가드를 그 안내 앞으로 옮겼다 — 일시정지·mode off·잘못된 `BLOGGER_PUBLISH`·시크릿 누락 오류가 먼저 처리되는 순서는 그대로고, 주제가 없거나 통과하는 실행의 출력은 main 과 바이트 단위로 같다(검증자의 `compare_sched.py` 32개 + 내가 더한 16개 시나리오, 시험은 `ManualTopicGuardTest`). `docs/ARCHITECTURE.md` §4-1 처리 순서를 고쳤다.
- **N-2 는 고치지 않았다**: `, then` 조건문("If you are pregnant, then check with your doctor first.")·`stop and consult`가 막히는 과잉 차단은 첫 실제 영어 초안의 `BODY_TOPIC` 빈도를 보고 정한다(`docs/ARCHITECTURE.md` §7-1 한계에 한 줄).
- **시험·문서**: `tests/test_guardrails.py`(105→114개)·`tests/test_run.py`(60→66개). 연결어 그리드 시험(`ConnectorGridTest`: 닫은 것은 모두 막히고 열어 둔 것은 지금 그대로 통과), 선택지 하나까지 지키는 표본(`AlternativeCoverageTest`)을 새 패턴·용량 단위까지 넓혔다. 문서: `docs/ARCHITECTURE.md` §4-1·§7-1(필드 표·절 경계 표·면제 취소·한계·트레이드오프), `docs/SECURITY_GUARDRAILS.md` G-C4 한계, `docs/DEFECT_REGISTER.md` D-64.

### 검증 증거
- **L1**: `python -m unittest discover -s tests` **2160개 통과**(기준 main 71dfde6의 2145개 → 새 시험 15개). `python scripts/validate_repo.py --base origin/main` 오류 0·경고 1(LIQUID-1, main과 같음), pyflakes 새 경고 0, 바꾼 `.py` vermin 최소 3.7.
- **정기·연습 실행 출력**: 검증자의 `compare_sched.py` 32개 시나리오와 내가 더한 16개(초안함 업로드·시크릿 없음·연습 실행·하루 상한·즉시 게시 시크릿 누락 등)에서 main 과 **바이트 단위로 같다**(주제를 넣지 않은 실행).
- **검증자 하니스**(수정 없이 실행, main 과 나란히): `tradeoff.py` 위험 문장 영어 14→17개 막힘(`which is why`·`and you can ask`·`and then consult`), 용량+상담 구절 4→9개 막힘, 정상 안내 영어 8/42·한국어 1/15 막힘은 **전과 같은 문장**(새 오탐 0); `overblock2.py` 영어 5/31·한국어 16/27 표시는 전과 같음; `probe.py`·`bypass.py`·`overblock.py`·`manual_topic.py`는 출력이 전과 같음(과잉 차단 영어 15/118·한국어 0/32 그대로).
- **변이(내가 직접)**: ① 이름 붙은 변이 37개(절 경계 문장부호 7·경계 찾기·합치기·대소문자 10·면제 취소·문장 나누기 5·수동 주제 가드와 `UPLOAD_SKIPPED` 안내 9·문서 2·바꾼 패턴 4곳을 옛 문자열로 되돌리기 4) ② 새로 더했거나 바꾼 패턴 통째 삭제 10개 ③ 선택지 하나씩 삭제 306개(새로 더했거나 바꾼 패턴의 `|` 선택지를 하나씩 지움) = **353개 중 353 사망, 생존 0**. 첫 실행(이름 붙은 37 + 삭제 10 + 선택지 314)에서는 15개가 살아남았다 — 경계 합치기 3개(맞닿은 경계·겹친 경계의 끝·정렬)와 용량 숫자말 단위 4개(`micrograms`·`grams`·`units`·`capsules`)는 시험 구멍이라 표본·시험을 더해 막았고, 나머지 8개는 같은 낱말이 안쪽에 또 있거나(`healthcare professional`은 맨 앞의 `professionals?`와 창이 이미 잡는다) 쓸모가 없는(숫자말 사이의 `and`, `그러니까`는 `~니까` 경계가 가른다) 선택지라 패턴에서 뺐다. 단순화 전후의 동작은 생성한 문장 약 6만 개에서 달랐던 것이 0개다.

### 못 한 검증
- Actions 실행, 실제 Gemini 영어 출력으로 본 탈락률(`BODY_TOPIC`·`TOPIC_BLOCKED` 빈도), 영문 글의 사람 눈 검토. `mode`·시크릿은 건드리지 않았다.

### 다음 AI에게 남기는 주의사항
1. 이 변경도 `mode: draft` 를 켜기 **전에** 병합한다(D-64 ⑦). 병합 뒤 첫 영어 초안(L3)에서 `BODY_TOPIC` 빈도를 본다. 정상 안내가 새로 막히면 사유의 `'낱말'`을 보고 접속어 목록을 조정하되, `STRICT_TRADE_OFF_*`·`ConnectorGridTest` 표본과 ARCHITECTURE §7-1 한계 문단을 같이 바꾼다.
2. 새 절 경계 패턴을 더하면 그 패턴만 가르는 문장(`MIXED_BLOCKED_*`)과 선택지마다의 조각(`AlternativeCoverageTest`)이 같이 있어야 시험이 통과한다. 쉼표만으로 이은 연결어를 닫으면 `GRID_OPEN_*`·문서의 한계 목록을 같이 고친다.
3. 알려진 한계: 쉼표만으로 이은 상담 구절·꼬리 구절·줄바꿈으로 갈린 두 낱말 용어·한 문장 안의 다른 언어 낱말·상담 구절이 앞에 오고 위험한 권유가 쉼표 없는 `and try …`로 뒤따르는 문장은 여전히 통과한다. 용량 낱말 자체를 막는 목록은 넓히지 않았다.
4. 새 결함 번호는 D-67부터. `docs/ACTIONS_GUIDE.md` 6-1 표의 `TOPIC_BLOCKED`·`HANDLER.md`·`인수인계/작업내용.md` 갱신은 총괄 문서 PR 몫이다.

---

## [2026-10-26] Claude – 18시 슬롯 관측과 #42·#43 병합 기록 (문서 전용, 코드·광고 표면 변경 없음)

**작업자**: Claude
**대상**: Chance_Blog·Blogger·공통 (문서)
**등급**: T1(문서)
**목적**: 18시 슬롯 정기 실행(#74) 관측 결과와 PR #42(layout 보장)·#43(가드레일 보강)의 병합을 현황 문서에 반영하고, 새 결과 코드 `TOPIC_BLOCKED`를 Actions 가이드에 적는다.

### 한 일
- `인수인계/작업내용.md`: 헤더·§1·§2(18시 관측 결과, 2차 보강 행)·§3(3번 상태, 22번 `mode: draft` 켜기 승인 예정)·§5·§6, `HANDLER.md`·`docs/ACTIONS_GUIDE.md`(6-1 표 `TOPIC_BLOCKED`, 수동 `topic` 설명, "영문 프로필이 아직 없다" 문장 정리)·`.github/editorial/BLOGGER_API_SETUP.md`·`docs/REQUEST_BRIEFING.md`·`docs/SESSION_START.md`(PR 번호 사전 #41~#43).
- 18시 슬롯(#74, 18:22 KST): 문화·미디어(Pew)에서 멈춰 새 소스는 읽히지 않음(예측대로), 글 1쌍 발행·공개 확인, Gemini 첫 호출 283초 붙잡힘(D-66).

### 남긴 것
- 새 소스(집행위원회·통계청·GOV.UK)의 첫 실제 관측: 이후 슬롯 로그의 `소스 …` 줄·글 끝 인용·고지문. 같은 실행에서 글 front matter 첫 줄의 `layout: post`.
- 2차 보강(D-64 ⑦) 병합 뒤 `mode: draft` 켜기 승인 요청(§3 22번).

---

## [2026-10-26] Claude – 생성 글 front matter 에 layout: post 보장과 실제 글 사본 시험 보강 (D-65, 시험 복구)

**작업자**: Claude
**대상**: Chance_Blog
**등급**: T2 (생성기 `validate_post_data` 3줄 + 시험). 광고 표면·신뢰 목록·글 파일 변경 없음
**목적**: 18시 슬롯 봇 글(KR/EN-182804)에 `layout: post` 가 없어 main 에서 `test_verify_pages_select` 가 실패했다. 사이트는 기본 레이아웃으로 정상이었지만 봇 커밋은 자동 검사를 일으키지 않아 다음 PR 의 검사 전까지 숨어 있었다.

### 한 일
- `generator.py` `validate_post_data`: 모델이 준 front matter 에 `layout` 줄이 없으면 `layout: post` 를 맨 앞에 넣는다(있으면 그대로). 여는 울타리 뒤 공백·탭·CRLF와 글 앞의 빈 줄·공백도 정리해 빈 줄·탭만 있는 줄이 남지 않게 했다(독립 검증이 `---`+탭 입력에서 YAML 오류가 나는 것을 찾아 `strip()`으로 고침). 새 시험 `LayoutGuaranteeTest` 10개(없을 때·있을 때·마지막 줄에 있을 때·값/다른 키 안의 낱말·본문 속 `layout:` 줄·공백/탭 울타리·앞 빈 줄·빈 front matter·CRLF·front matter 없음).
- `tests/test_verify_pages_select.py`: 실제 글 사본에 `published: false` 를 넣을 때 `layout: post` 줄에 기대지 않고 맨 위 `---` 바로 아래에 넣는다.
- 변이 13개(보장 끄기·조건 뒤집기·앵커·콜론·값·검색 범위·첫 줄만·`strip` 변형·빈 front 줄바꿈·위치·앞쪽 `lstrip` 변형) 모두 시험이 잡는다. 독립 검증(별도 세션)이 입력 53개+무작위 600개를 main·PR 코드에 같은 입력으로 돌려 비교해(YAML을 PyYAML·libyaml로 확인) 본문 소실 0·기존 layout 글 출력 동일 246/246을 확인했다. 이미 올라간 두 글(공개 콘텐츠)은 그대로 둔다.
- 기록만: D-66(Gemini 호출 시간 제한 없음 — 18시 슬롯에서 283초 붙잡힘, 폴백으로 글은 나옴, 열림).

### 다음 AI에게 남기는 주의사항
- 봇 커밋(`🤖 자동 포스팅`)은 `GITHUB_TOKEN` 푸시라 시험 워크플로를 일으키지 않는다. 봇 글이 시험을 깨뜨리면 다음 PR 의 자동 검사에서야 드러난다 — 시험은 글 파일의 front matter 모양(`layout`·`published` 줄 위치)에 기대지 않아야 한다.

---

## [2026-10-26] Claude – Blogger 주제 가드레일 보강 6건(D-64 ⑥ a~f): 상담 구절 면제를 절 단위로·한국어 목록·수동 topic 검사·변형 낱말·시험 구멍·다이어트/간 건강 (T2, 운영자 승인 2026-10-26)

**작업자**: Claude (구현 세션, 독립 검증은 별도 세션)  
**대상**: Blogger  
**등급**: T2(`pipeline/` 코어·레지스트리 스키마의 새 선택 필드·`docs/SECURITY_GUARDRAILS.md` 변경 — 프로필 금지 목록 강화만은 T1). 총괄 승인: 독립 검증 델타 '병합 가능' 판정과 정기·연습 실행 시나리오 32개가 main 과 바이트 단위로 같다는 dry-run 증거를 근거로 한다. 승인 근거는 PR #40과 같다(운영자 채팅 2026-10-26 "3. 수동 작성은 없을 예정이니 주제에 대한 가드레일을 설정하고 진행"). **`mode`·시크릿·워크플로·`generator.py`·광고 표면·`인수인계/작업내용.md`는 바꾸지 않았다**(`blogger_macat`은 off 그대로).  
**목적**: PR #40(main 362ba8f)에 대한 독립 검증이 '병합 가능' 판정과 함께 `mode: draft`를 켜기 전에 끝내라고 낸 보강 6건(`docs/DEFECT_REGISTER.md` D-64 ⑥)을 구현한다.  
**브랜치**: `ai/claude/blogger-guardrails-hardening`(origin/main e89b7a3에서 시작). PR 생성·병합·Actions 실행은 하지 않았다(총괄이 처리).

### 변경 사항
- **(a) 상담 구절이 같은 문장 안의 위험한 권유를 면제하던 것**(`pipeline/gates.py`): 면제(`body_safe_patterns`)를 문장이 아니라 **절** 단위로 한다. 문장을 `; : — --`·띄어 쓴 하이픈(코드, 모든 언어 공통)과 프로필의 `body_clause_split_patterns`(영어 `, but`·`, so`·`, though`·`, yet`·`, then`·`, and`+새 절·`(ask…)` 등, 한국어 `~지만`·`~하되`·`~는데`·`~으나`·`~면서` 등)에서 절로 쪼개고, 상담 구절이 없는 절은 따로 검사한다. 새 선택 필드 `body_safe_veto_patterns`(용량 `400 mg`·`5000 IU`·`400mg`·`밀리그램`)에 맞는 절은 상담 구절이 있어도 면제하지 않는다. 검증자가 낸 세 문장("Magnesium supplements may help you sleep, but talk to your doctor first." 등)이 모두 `BODY_TOPIC`으로 막히고, "If you are pregnant, talk to your doctor before changing your routine."·기존 안전 표본 전부는 그대로 통과한다(운영자 결정 3번). 두 필드는 `pipeline/registry.py`가 검증한다(정규식 컴파일·빈 문자열 일치 금지).
- **(b) 한국어 목록 28 → 56개**(주제·본문 목록은 같은 어휘 — 시험이 같음을 고정): 불면·혈압(고혈압·저혈압 포함)·혈당·콜레스테롤·치매·갱년기·폐경·편두통·면역(면역력 포함)과 영어 목록에만 있던 임상·접종·스테로이드·침술·카이로프랙틱·약 이름(항생제·진통제·수면제 …)·건강기능식품·멜라토닌·종합 비타민·증상·환자·감염·질환명·정신 질환명·종양·항암·심장 질환명·디톡스·단식·키토·체지방·슬리밍·간 건강·요법·임산부·산모·출산·용량 표기. 일상어와 겹쳐 **일부러 뺀 것**: 백신(컴퓨터 백신)·해독(암호 해독)·코로나·수유(수유동)·감량(쓰레기 감량)·용량(배터리 용량)·뜸·간질(간질간질)·약(약 10분)·살 빼·불안·우울감·두통·변비·탈모·관절. `간 건강`은 `시간 건강`과, `단식`은 `간단식`과 겹치지 않게 앞에 한글이 없을 때만 막는다.
- **(c) 수동 `topic`**(`pipeline/run.py`): `--topic`·`BLOGGER_TOPIC`이 `gates.topic_allowed`를 거친다. 걸리면 Gemini·Blogger를 부르기 전에 **종료 2**(`[SKIP] code=TOPIC_BLOCKED word=…`)로 멈추고 이력·초안을 남기지 않는다. 걸린 낱말은 로그·실행 요약에 있고 `::error::` 주석은 입력 문자열이 없는 고정 문장이다. 이유: 운영자가 직접 넣은 값이라 조용한 초록이 아니라 `INVALID_PUBLISH`와 같은 설정 오류(빨강)로 알린다. 이력 읽기·하루 상한보다 앞이다. `docs/ARCHITECTURE.md` §4-1 표·처리 순서를 맞췄고 코드↔문서 시험이 있다. `run.py`의 다른 동작(`build_prompt`의 한국어 머리글 등)은 바꾸지 않았다(D-64 ③).
- **(d) 영어 두 낱말 용어·동의어**: `blood-pressure`·`bloodpressure`·`blood-sugar` 등 `\s+`를 `[\s-]*`/`[\s-]+`로(12개 패턴, 주제·본문 목록 모두), `sleeping tablets`·`sleep aid(s)`·`shed pounds`·`drop a few kilos`·`body/belly/visceral fat`·`menopause`·본문 목록의 `immunity`를 추가, 용량 단위에 `μg`를 더했다. 같은 종류의 빈틈을 영어 전체 패턴에서 훑어 `chronic-pain`·`heart-disease`·`panic-attack`·`mental-health`·`kidney-stone`·`fatty-liver`·`crash-diet`·`calorie-deficit`·`pain-reliever`·`vitamin-gummies`·`expecting/nursing-mothers`·`sleep-apnea`·`intermittent-fasting`을 같이 고쳤다.
- **(e) 시험 구멍**: 독립 검증이 변이로 찾은 셋을 잡는 시험을 더했다 — 문장 분리의 줄바꿈(`<li>Take magnesium supplements every night</li><li>Talk to your doctor …</li>`), 영어 글 언어 검사의 라틴 경계 `U+024F`(폴란드어·루마니아어 글자), `BODY_TOPIC` 사유의 낱말 한 줄·40자 접기.
- **(f) 다이어트·간 건강**: 영어 `dieting`·`diet plan/program/pills/menu/…`(단독 `diet`·`balanced diet`는 일상어라 막지 않는다)·`liver health/function/support/…`와 한국어 `다이어트`·`간 건강/기능/수치/질환/해독`을 주제·제목·라벨·본문에서 막는다. 영어·한국어 프롬프트의 '쓰지 말 것'에도 넣었다. `AI_COLLAB.md`의 문장을 사실대로 고쳤다(막는 것: 다이어트·간 건강 / 프롬프트로만 막는 것: `비타민`(단독)·`통증`·`알레르기`·`아이` — 열린 운영자 결정 D-64 ④, 기본값 넣지 않음).
- **시험**: `tests/test_guardrails.py`(74→105개)·`tests/test_run.py`(49→60개) 보강 — 패턴 안의 선택지 하나까지 지키는 표본 `AlternativeCoverageTest`(영어 낱말 166개·절 경계 조각 영어 77개·한국어 36개·용량 단위)와 알려진 과잉 차단 `STRICT_TRADE_OFF_*`도 있다. `tests/test_profile_en.py`는 수동 topic 시험을 새 동작으로 고치고 프롬프트 문구를 맞췄다. 문서: `docs/ARCHITECTURE.md` §4-1·§7-1(필드 표·'절 단위 면제' 절·대응표·한국어에서 뺀 낱말 이유), `docs/SECURITY_GUARDRAILS.md` G-C4, `docs/ENGINEERING_GUIDE.md`, `docs/DEFECT_REGISTER.md` D-64, `AI_COLLAB.md`(`HANDLER.md`·`SESSION_START.md`·`REQUEST_BRIEFING.md`·`ACTIONS_GUIDE.md`·`인수인계/작업내용.md`는 총괄 문서 PR 몫이라 건드리지 않았다).

### 검증 증거
- **L1**: `python -m unittest discover -s tests` **2135개 중 2134개 통과**(기준 main e89b7a3의 2093개 → 새 시험 42개). 네트워크 없이 돈다. 실패 1건은 `tests/test_verify_pages_select.py`의 `test_unpublished_newest_pair_scenario_on_a_copy_of_the_real_posts`로, **깨끗한 main e89b7a3에서도 똑같이 실패한다** — 봇이 낸 최신 글 `_posts/Culture & Media/2026-10-26-EN-182804.md`의 머리말에 `layout: post`가 없어서다. 이 변경과 무관해 고치지 않았다(총괄 확인 필요). `python scripts/validate_repo.py --base origin/main` 오류 0·경고 1(LIQUID-1, main과 같음), pyflakes 새 경고 0(바꾼 `.py` 6개 기준 vermin 최소 3.7).
- **독립 검증 하니스**(검증자의 `probe.py`·`bypass.py`·`overblock.py`·`manual_topic.py`, 수정 없이 실행): `overblock.py` 영어 118개 중 오탐 15건(옮기기 전과 같은 항목 — `Treat Yourself`·`Detox`·`medicine ball` 같은 일부러 엄격한 것), **한국어 32개 중 0건**. `probe.py` 한국어 이름 붙은 10개 중 9개가 막힌다(`비타민 D`는 의도적 제외), 영어 `diet plan` 막힘. `bypass.py` 섹션 B의 위험 문장 7개가 모두 `BODY_TOPIC`(전: 5개 통과), 섹션 A의 `blood-pressure`·`bloodpressure`·`blood-sugar friendly`·`shed pounds`·`drop a few kilos`·`sleeping tablets`·`sleep aid`·`diet plan` 막힘. `manual_topic.py`는 `topic_allowed` 호출이 잡히고 금지 주제 8개가 모두 종료 2(`TOPIC_BLOCKED`)로 멈춘다(전: Gemini를 불러 3번 탈락하거나 통과).
- **실제 글 점검**: 이력에 남은 한국어 글 5편의 제목·라벨·주제·본문 문장 40개와 한국어 일상 문장 20개가 새 한국어 목록에서 탈락 0건.
- **변이(내가 직접)**: ① 이름 붙은 변이 65개(절 경계 문장부호 8·절 나누기·veto·문장 분리·라틴 경계·사유 접기·레지스트리 검증·러너 가드·프롬프트·문서, 그리고 바꾼 패턴 30곳을 옛 문자열로 되돌리기) ② 패턴 통째 삭제 296개(영어·한국어 목록 전수, 새 필드 포함) ③ 선택지 하나씩 삭제 627개(새로 더했거나 바꾼 패턴의 `|` 선택지를 하나씩 지움). ①②는 전부 사망했다. ③은 패턴 단위 시험이 못 잡던 구멍을 드러냈다 — 1차 321 사망·306 생존(동등 39 + 시험 구멍 267). 선택지마다 표본을 두는 `AlternativeCoverageTest`를 더하고 같은 두 묶음에 든 낱말(`shed…`/`drop…`, `expecting…`/`nursing…`)·절 경계 시험 틀을 고친 뒤 전체를 다시 돌려 **590 사망·37 생존**이다. 남은 37개는 모두 동등 변이다 — 다른 패턴이 같은 말을 이미 막는 중복 선택지(`illness`·`disease`·`disorders?` 등)라 동작이 다르지 않다(선택지 하나만 남긴 패턴에서 만든 문자열 수천 개로 확인 — 모두 다른 패턴이 같이 막는다). 합계 = **988개 중 951 사망, 생존 37**.

### 못 한 검증
- Actions 실행, 실제 Gemini 영어 출력으로 본 탈락률(상담 구절 절 단위 면제가 첫 영어 초안을 얼마나 막는지), 영문 글의 사람 눈 검토. `mode`·시크릿은 건드리지 않았다.

### 다음 AI에게 남기는 주의사항
1. 이 변경은 `mode: draft`를 켜기 **전에** 병합한다(D-64 ⑥). 병합 뒤 첫 영어 초안(L3)에서 `BODY_TOPIC`·`TOPIC_BLOCKED` 빈도를 본다. 같은 날 `GATE_REJECTED`가 반복되면 사유의 `'낱말'`을 보고 목록을 조정하되, 오탐이면 `tests/test_guardrails.py` 표본과 같이 바꾼다.
2. 새 규칙은 규칙마다 그 규칙만 막는 표본이 있어야 시험이 통과한다(`RuleCoverageTest`·`ClauseScopedExemptionTest`). 절 경계 패턴을 바꾸면 `MIXED_BLOCKED_*`·`REFERRAL_OK_*` 표본을 같이 본다.
3. 알려진 한계(문서 `docs/ARCHITECTURE.md` §7-1 '절 단위 면제'): 상담 구절이 접속어 없이 같은 절에 있는 문장(쉼표 이음·꼬리 구절)과 줄바꿈으로 갈린 두 낱말 용어·한 문장 안의 다른 언어 낱말은 여전히 통과하고, 목록에 없는 성분 이름(`magnesium`·`turmeric`)은 수동 `topic`도 통과한다.
4. `docs/ACTIONS_GUIDE.md` 6-1 표에는 새 코드 `TOPIC_BLOCKED`가 없다(총괄이 문서 PR에서 갱신). 새 결함 번호는 D-67부터(D-65·D-66은 PR #42가 썼다).

### 남은 이슈 / 확인할 점
- **독립 검증 델타(병합 가능)가 낸 `mode: draft` 전 권고**(병합 조건은 아님, 후속 PR): N-1 쉼표 없는 접속어(`so`·`yet`·`while`·`because`·`unless you`·`otherwise`, 한국어 `, 그래서`·`고 나서`)가 아직 상담 구절 면제를 받는다(중간), N-3 용량 단위(`milligrams`·`0.4 g`·`400-mg`·`capsules`) 미인식, N-4 레지스트리는 패턴을 하나씩·gates 는 합쳐 컴파일해 `(?i)`·같은 이름 그룹이 실행 중 `re.error` 가 될 수 있음, N-5 시험 구멍 5개, N-7 수동 주제 가드와 `UPLOAD_SKIPPED` 안내 순서. N-2(`, then` 조건문·`stop and consult` 과잉 차단)는 첫 실제 영어 초안의 `BODY_TOPIC` 빈도를 보고 정한다.
- **과잉 차단 트레이드오프(실측)**: 병명을 이름 붙인 절과 상담 구절이 `, so`·`—`·`:`·`;`·`으니`로 나뉜 정상 안내도 이제 막는다 — 상담 구절이 든 정상 안내 표본 40개(영어 30·한국어 10, 모델이 쓸 법한 문체) 중 막히는 문장이 **2개 → 7개**("Pregnancy can change your needs, so talk to your doctor."·"If you have a condition—such as diabetes—talk to your doctor …"·"Who should check with a doctor first: pregnant women, people with diabetes …"·"임신 중에는 몸 상태가 달라질 수 있으니 의사와 상담하세요."). 구조로는 '위험한 권유, so 의사에게 물어보세요'와 구별되지 않아(검증자가 막으라고 한 세 번째 문장과 같은 모양) 막는 쪽으로 정했고 시험이 `STRICT_TRADE_OFF_*`로 고정한다. 풀려면 `_CLAUSE_PUNCTUATION`·프로필 `body_clause_split_patterns`에서 해당 경계를 빼면 되지만 검증자의 문장이 다시 통과하니 총괄 결정이다. 프롬프트가 병명을 쓰지 말라고 하므로 실제 빈도는 낮을 것이고, 재시도 피드백이 병명을 빼게 한다.
- 영어 목록에 아직 없는 질환·보조 성분(탈모·관절·역류성 식도염·변비·소화불량·우울감·오메가3·프로바이오틱스·홍삼·숙취·여드름·알레르기)은 범위 밖이라 그대로다 — 어디까지 막을지는 `통증`·`비타민`(단독) 같은 열린 운영자 결정(D-64 ④)과 같은 성격이다.
- 한국어 `다이어트`는 '스마트폰 다이어트' 같은 비유 표현도 막는다(재시도가 고친다). 한국어 프로필을 쓰는 블로그는 아직 없다.

---

## [2026-10-26] Claude – 콘텐츠 전략 Phase 0 보고서와 현황 문서 갱신 (문서 전용, 코드·광고 표면 변경 없음)

**작업자**: Claude
**대상**: Chance_Blog·공통 (문서)
**등급**: T1(문서) — 광고 표면·신뢰 목록·코드 변경 없음
**목적**: 작업요청서 3(콘텐츠 전략)의 Phase 0(읽기 전용 보고)을 낸다. 사용자가 2026-10-26 채팅으로 확정한 결정(블로그별 전문 주제, Chance 주력 "공공 자료로 읽는 세계", 수동 작성 없음)과 지금 저장소 구조를 맞대어 Phase 1 설계를 고친다.

### 한 일
- 새 `docs/analysis/2026-10-26_content-strategy-phase0.md`: 요청서와 달라진 것 표, 스킵 로직·사유 분포·주제 선정·데이터 구조 진단, 3-2·3-3 설계를 실제 구조에 맞춘 수정안(백로그 파일을 만들지 않고 소스 피드를 후보 풀로 유지, 선정 조건 7개 ↔ 현 코드), 새 주제의 분야·소스 지도와 평일 공급, 남은 결정 7건(기본값 적용), Phase 1 후보.
- `인수인계/작업내용.md`: GOV.UK(#38)·Blogger 통합(#39) 병합 기록, 18시 슬롯 관측 행, §3 20번(Phase 0 결정 7건, 기본값), `인수인계/작업요청/README.md`의 요청서 3 상태, 거울 표 13번.

### 남긴 것
- 18시 슬롯(약 18:17 KST) 첫 실행 관측: `소스 …` 줄·분야 표·글 끝 인용 줄과 고지문.
- Phase 1 은 사용자 확인 뒤(월별 지표 중복 완화, 쿼터 거버너(사용자의 AI Studio 한도 표 필요), 소개문 정렬(T3), 한글 Blogger·네이버).

---

## [2026-10-26] Claude – Blogger 주제 가드레일(제목·라벨·본문)과 영문 프로필·영어 프롬프트, macat0722 영문 전환 (운영자 승인 2026-10-26, D-64)

**작업자**: Claude (구현 세션, 독립 검증은 별도 세션)  
**대상**: Blogger  
**등급**: T3(프로필·언어·톤 변경, 레지스트리의 프로필·프롬프트 전환)·T1(금지 표현 강화) — 운영자가 2026-10-26 채팅으로 승인("3. 수동 작성은 없을 예정이니 주제에 대한 가드레일을 설정하고 진행", "5. 3번 답변 + 주제 변경이 필요하면 문제 되지 않는 선에서 변경하여 진행", "6. 모드는 draft까지, auto는 AdSense 판정 전 보류"에 동의). **`mode`는 바꾸지 않았다**: `blogger_macat`은 off 그대로이고, 켜는 것은 검증 뒤 별도 T3 승인과 운영자의 시크릿 등록 뒤다.  
**목적**: 수동 작성 경로가 없어 모든 글이 자동 생성이므로, 안전한 주제를 받은 모델이 질병·치료·약·보충제·진단·임신·영유아·체중 감량 쪽으로 흐르는 것을 주제 후보뿐 아니라 생성된 제목·라벨·본문에서도 막는다. 영문 블로그(macat0722)를 영문 프로필·영어 프롬프트로 옮긴다(D-32, D-64).  
**브랜치**: `ai/claude/blogger-guardrails-en`(작업 시작 main 9ba5313, push 전에 최신 main 53ce263 — Blogger 초안함 업로드·인증 점검 통합 PR #39, 해외 소스 PR #35, GOV.UK 소스 PR #38이 병합된 뒤 — 위로 옮김. 문서 충돌은 두 쪽 내용을 살려 풀었고 코드·시험은 자동 병합). PR 생성·병합·Actions 실행·시크릿 등록은 하지 않았다(총괄이 독립 검증 뒤 처리).

### 변경 사항
- **가드레일**(`pipeline/gates.py`, 설계 `docs/ARCHITECTURE.md` 7-1절): 같은 위험 어휘를 세 곳에 건다 — (a) 주제 후보(`topic_allowed`, 기존) (b) 제목(`banned_topic_patterns`를 예외 없이 → `TITLE_TOPIC`)·라벨(`LABELS`, 기존) (c) 본문(`body_banned_patterns`를 문장 단위로 보되 `body_safe_patterns`에 맞는 전문가 상담·면책 문장은 건너뜀 → `BODY_TOPIC`). 효능 단정(`banned_patterns`)은 예외 없이 제목+본문 전체에 그대로 건다. 본문을 '단정·조언 문맥'에 가깝게 건 이유: 안전한 면책·상담 문장("does not replace professional medical advice", "의사와 상담하세요")에도 위험 낱말이 들어가고, 영어는 `treat yourself`·`a dose of fresh air`·`time heals` 같은 일상어와 겹치며, 오탐으로 재시도 3회가 모두 탈락하면 그날 발행을 잃는다. 그래서 영어 본문 목록은 주제 목록에서 `treat`(의료 대상이 뒤따를 때만)·`heal`·`remedy`·`immune`·`pharmacy`·사람을 가리키는 `therapist`를 뺀 부분집합이고 한국어 본문 목록은 주제 목록과 같다(시험이 같음을 고정).
- **영어 글 언어 검사**(`check_post`): `language: en`이면 글자 중 라틴 문자 비율이 `min_latin_ratio`(0.9) 이상이어야 하고 제목에는 라틴이 아닌 글자가 하나도 없어야 한다(한국어 검사는 그대로). 응답 머리표는 `Title:/Labels:/Content:`도 받는다(한국어 머리표 우선, 두 가지를 섞어 빈 항목을 채우지 않음). 비교 전에 글을 고른다(NFKC·보이지 않는 문자 제거·굽은 따옴표 곧게 — 굽은 따옴표로 쓴 `isn't a substitute…` 면책이 탈락하고 단정이 통과하는 일을 막는다).
- **레지스트리 검증**(`pipeline/registry.py`): 프로필 `language`가 `ko`·`en`인지, 비율 필드, 정규식이 배열·컴파일, **빈 문자열에 맞는 정규식 금지**(끝에 `|`가 남으면 금지 목록은 모든 글을, `body_safe_patterns`는 모든 문장을 건너뛰어 가드레일이 조용히 꺼진다), **시드가 금지 주제 목록을 통과**, `prompt_extra`·`topic_expand_prompt` 형식, 그리고 블로그 `languages`에 프로필 `language`가 들어 있는지(D-32 재발 방지).
- **영문 프로필**(`pipeline/profiles/blogger_practical_en.json` 신설): 한국어 프로필과 같은 엄격함의 영어판 — 효능 단정 13·클릭 미끼 제목 12·AI 자기 언급·잔재 16·주제 위험 어휘 61(굴절형·단어 경계)·본문 50·본문 예외 4, 글자 수 2,400~7,500·제목 15~70·라벨 30자, 영어 면책, 시드 34개(한국어 시드 32개 중 30개의 영어판 + 새 4개, 모두 가드레일 통과·35~55자). 한국어↔영어 대응표는 ARCHITECTURE 7-1절.
- **영어 프롬프트**(`.github/editorial/BLOGGER_PROMPT_EN.md` 신설): 한국어 프롬프트와 같은 구조·같은 안전 규칙(개인 경험·연구·통계·전문가 지어내기 금지, 질병·치료·약·보충제·용량·진단·임신·영유아·체중 감량은 경고로도 쓰지 않기, 완화 표현, 면책 문장은 쓰지 않기, 출력 형식). 연결은 레지스트리 `prompt`·`profile` 필드로 충분하다(`pipeline/run.py` 수정 없음).
- **스텁·주제 확장**(`pipeline/stubs.py`, `pipeline/topics.py`): 연습 실행(`--dry-run`)의 가짜 AI 응답이 영문 프롬프트에는 영어 글을 낸다(프롬프트의 `Topic:` 줄·`JSON array of strings`로 판별). 주제 확장 지시문은 프로필의 `topic_expand_prompt`를 쓰고 없으면 예전 한국어 지시문 그대로다(시험이 바이트 단위로 같음을 고정).
- **한국어 프로필**(`blogger_practical_ko.json`): 같은 가드레일 적용 + 오탐 2건 정정(`자해`↔"투자해서"는 앞에 한글이 없을 때만, `주사`↔"주사위" 제외). 실제로 생성된 본문 5편에서 "투자해서"가 새 본문 검사에 걸리는 것을 찾아 고쳤다.
- **레지스트리 전환**(`pipeline/blogs.json`): `blogger_macat` → `role` "생활 습관 실용형 (EN)"·`languages ["en"]`·`prompt` `BLOGGER_PROMPT_EN.md`·`profile` `blogger_practical_en`. `mode`(off)·시크릿 이름·일정·상한·상태 경로는 그대로.
- **시험**: 새 `tests/test_guardrails.py`(74개)·`tests/test_profile_en.py`(42개), `test_run.make_root`에 `lang`(기본 `ko`: 임시 저장소가 영문 항목을 한국어 프로필·프롬프트로 바꿔 기존 흐름 시험을 그대로 유지), `test_gates`(+3)·`test_topics`(+2)·`test_registry`(+2). 문서: ARCHITECTURE 7-1절 신설, SECURITY_GUARDRAILS G-C4·게이트 코드 줄, ENGINEERING_GUIDE, DEFECT_REGISTER D-64·D-32 상태, HANDLER(§0 표의 Blogger 두 줄·§3 P1의 영문 프로필 두 문장), 인수인계/작업내용, AI_COLLAB(영문 전환 안내 두 줄).

### 검증 증거
- **L0**: `python scripts/validate_repo.py --base 53ce263` 오류 0·경고 1(LIQUID-1, main과 같음); `python -m pipeline.registry` 통과; `python -m pipeline.plan --platform blogger` → `{"include":[]}`(off라 대상 0개); `python -m pipeline.run --blog blogger_macat --dry-run` → `[SKIP] code=MODE_OFF`, 종료 0; pyflakes — 새·바꾼 파일 0건(`tests/*.py`의 `_bootstrap` 임포트와 `pipeline/publishers/__init__.py` 재수출 경고는 main과 같다); vermin 3.7 이상.
- **L1**: `python -m unittest discover -s tests` **2093개 통과**(기준 main 53ce263의 1,970개 → 새 시험 123개). 시험은 네트워크 없이 돈다.
- **L2(임시 저장소)**: `make_root(lang="en")`(mode draft)에서 영문 프로필·프롬프트로 가짜 AI 응답을 끝까지 돌림 — 연습 실행 통과(저장 없음), 초안 저장(영어 본문·영어 면책), 제목에 위험 낱말(3회 탈락 `rejected`), 본문에 위험 낱말 후 재작성 통과(시도 2), 전문가 상담 문장 통과, 한국어 응답 탈락(`LANG`), 수동 topic이 제목에 오르면 탈락, 시드 소진 뒤 영어 주제 확장.
- **L3(실제 Gemini 초안)**: **실행 필요** — 이 환경에서는 Actions를 실행하지 않았고 실제 영어 글의 탈락률은 못 봤다.
- **변이**(내가 직접 돌림, main 위로 옮긴 최종 트리에서): 한 줄씩 망가뜨린 변이 48개(게이트 세 지점·언어 검사·머리표·정규화·레지스트리 검증·스텁·주제 확장·레지스트리 전환·프롬프트 규칙·프로필 설정)와 프로필 목록의 패턴을 하나씩 지운 변이 216개(전체: 영어 156·한국어 60)를 합쳐 264개 중 264 사망, 생존 0. 도중에 살아남은 변이가 있었고(영어 `body_safe_patterns`의 '참고용' 문장 패턴 등) 시험을 보강해 잡았다.
- **통합 PR 병합 뒤 main 위로 옮김**: Blogger 초안함 업로드·인증 점검 통합(PR #39)과 소스 PR 2개가 main에 병합된 뒤라 그 위(53ce263)로 옮겼다. 충돌은 문서뿐이었고(`HANDLER.md` §0 표의 Blogger 행·`WORKLOG.md` 최상단·`docs/ARCHITECTURE.md` §2 '주제' 행·`인수인계/작업내용.md`의 표 행) 두 쪽 내용을 살려 풀었다. 코드·시험(`pipeline/registry.py`·`tests/test_registry.py`·`tests/test_run.py`)은 자동 병합됐다. 통합 PR의 시험(문서 문구를 고정하는 시험 포함)과 함께 전체 시험 2093개가 통과한다. 옮기기 전에 통합 브랜치(4bd6def)와 합쳐 본 시험에서는 충돌을 모두 이 브랜치(main) 쪽으로 풀면 통합 쪽의 문서 문구 시험 2개가 실패했고 두 쪽을 살려 풀면 통과했다 — 같은 문서를 건드릴 때 통합 PR이 고정한 문구를 지켜야 한다.

### 못 한 검증
- Actions 실행(L2 연습 실행·L3 초안), 실제 Gemini 영어 출력으로 본 가드레일 탈락률, 영문 글의 사람 눈 검토, Blogger 초안함 업로드(범위 밖).

### 다음 AI에게 남기는 주의사항
1. **`mode`는 off다.** 켜려면 운영자 채팅 승인(T3)과 시크릿 등록(운영자)이 먼저고, 첫 초안(L3)에서 영어 글이 가드레일에 얼마나 탈락하는지 본다. 같은 날 `GATE_REJECTED`가 반복되면 사유의 `'낱말'`을 보고 프로필 목록을 조정하되, 오탐이면 `tests/test_guardrails.py` 표본과 같이 바꾼다(규칙마다 그 규칙만 막는 표본이 있어야 시험이 통과한다).
2. 수동 `topic`(override)은 러너가 주제 후보 검사를 건너뛴다(`pipeline/run.py`). 제목·본문 가드레일이 막지만 러너에서 막는 것이 정석이다 — 별도 변경(통합 PR이 병합돼 이제 `run.py`를 안전하게 고칠 수 있다. 같은 변경에서 `build_prompt`의 한국어 머리글(`[추가 규칙]`·`[이전 시도에서 고쳐야 할 점]`)도 영어 블로그에 맞출 수 있다).
3. 병합 뒤 문서: `docs/DEFECT_REGISTER.md`의 D-32 행은 이 브랜치가 '완화(코드 구현됨·병합 대기)'로만 적었으니 병합되면 '해결(관측 필요)'로 바꾼다. `docs/ACTIONS_GUIDE.md`(26·313·318행)·`docs/REQUEST_BRIEFING.md`(59·187·189행)·`docs/SESSION_START.md`(111~112·125·127·151행)의 "영문 프로필이 아직 없다/진행 중" 문장은 범위 밖이라 이 브랜치가 고치지 않았다 — 병합 뒤 갱신. `인수인계/작업내용.md`의 맨 위 '마지막 갱신' 줄도 여러 브랜치가 같은 줄을 고쳐 충돌하므로 건드리지 않았다. `HANDLER.md` §3 P1의 재개 절차 줄은 통합 PR의 시험 2개(`test_draft_upload`의 `…stale_publish_checkbox_wording_is_gone…`, `test_manual_run_defaults`의 `…first_run_guidance_tells_to_uncheck_the_practice_run`)가 문구를 고정하므로 영문 프로필 문장만 바꿨다.
4. 새 결함 번호는 D-65부터.

### 남은 이슈 / 확인할 점
- 영어 시드 중 모델이 위험한 쪽으로 흐르기 쉬운 것(오후 에너지·자기 전 진정 루틴·물 마시기·비 오는 날·가벼운 저녁): 가드레일이 막고 재시도가 고치지만 탈락률에는 영향이 있다.
- 경계 낱말: 일상 표현과 겹치는 `통증`·`비타민`·`알레르기`·`아이`(영어 `pain`·`vitamin`(단독)·`allergy`·`kids`)는 두 언어 모두 목록에 넣지 않았다. 영어만 `detox`(`digital detox` 포함)·`cleanse`·`keto`·`fasting`·`cholesterol` 등을 막고 한국어 목록(원래 28개)에는 대응 낱말이 없다 — 어디까지 막을지는 운영자 결정(D-64 ④, 대응표는 ARCHITECTURE 7-1절).
- 본문에서 "임신 중이면 의사와 상담하세요"처럼 질환·임신을 이름 붙인 상담 안내는 통과한다(권장). 더 엄격하게 하려면 그 문장도 막는다 — 운영자 결정.

---

## [2026-10-26] Claude – GOV.UK(영국 정부) 소스 2개 추가 (운영자 결정 2026-10-26 "AI 학습을 위한 목적이 아니기에 문제가 없을것으로 보여져", T3 신뢰 목록)

**작업자**: Claude
**대상**: Chance_Blog
**등급**: T3(신뢰 목록·공개 콘텐츠 공급원) — 운영자가 2026-10-26 채팅으로 GOV.UK 사용을 결정했다(robots.txt 의 AI 크롤러 `meta-externalagent` 제한은 `/search/all*` 에만 걸려 이 소스 경로와 무관, 이용 목적이 학습이 아니라는 이유)
**목적**: 약관이 재가공을 허용한(OGL v3.0) 공식 자료로 과학·환경·기술 분야 공급을 보탠다.

### 한 일
- `generator.py`: `_OGL_URL`·`_GOVUK_*` 상수와 `NEWS_SOURCES` 2개(`GOV.UK · Environment & Energy`(과학, DESNZ+Defra), `GOV.UK · Science & Technology`(기술, DSIT+AI Security Institute)), `www.gov.uk` 를 과학·기술 신뢰 목록에 추가(다른 `*.gov.uk` 는 신뢰하지 않음). 보도 기사(`/government/news/`)만 읽는 링크 제외, 제목 제외(인사·신청 안내·성명·조의·선거·전쟁·군사 소재·자살·자해·성폭력·아동 성착취·테러), 기사 페이지를 읽지 않음(`no_page_fetch`), 인용 줄(OGL 문구·링크)·고지문·작성 지침(정부 주장과 사실 구분, 정당·선거·장관 평가 금지, 의학 조언 금지).
- `tests/test_generator_slots.py`: 소스 표·신뢰 분야(다른 정부 호스트 거부)·실제 제목 표본(보도 기사 유지, 연설·정책 문서·사례 소개·인사·신청·성명·전쟁·민감 주제 제외, 평범한 제목 유지)·인용 줄 정확한 문구·고지문·엔진 수준(Atom 읽기·페이지 비접속·분야별 요청). 제외 규칙·링크 규칙·신뢰 목록·지침·인용 줄의 변이 36개를 직접 넣어 모두 시험이 잡음(코드 검증 뒤 제외어를 보강하며 더 잘게 나눈 변이 51개도 모두 잡음).
- 문서: 분석 문서(채택 표·후보 표 정리·제외 피드·한계), ARCHITECTURE 소스 표, DEFECT_REGISTER D-62·관측 체크리스트, 작업내용·거울 표.

### 독립 검증
- **코드**(별도 세션, 새 clone): 판정 **병합 가능**(막는 결함 없음). 전체 시험 1820개, 링크 규칙(부정 전방탐색)이 보도 기사만 통과시키고 연설·정책 문서·검색·피드·다른 호스트·http·상대·빈 주소를 모두 제외함을 확인, 실제 피드 사본 40건 판정 적절, `www.gov.uk` 만 신뢰(다른 `*.gov.uk` 거부), 인용 줄·고지문 렌더링 확인, `no_page_fetch` 가 실제로 페이지를 안 읽음, 기존 소스 판정 변화 0(1100건), 변이 65개 중 55 사망·생존 10개(제외어 단독 제목 없음·링크 규칙 미세 변이). 비차단 권고를 반영: `appoint` 를 인사 소식 표현(appoints·appointed·appointments to/of/as·reappoint·new chair·steps down)으로 좁혀 "AI to speed up appointments for patients" 같은 진료 소식을 살림, 분쟁(Iran·Israel·Middle East·NATO·sanctions)·학대(child abuse·domestic abuse·violence against women)·극단주의·급진화 제외어 추가, 링크 규칙 시험(https·정확한 호스트·news/ 슬래시)과 단독 제목 시험 추가.
- **약관 사실**(별도 세션, 1차 자료 재확인): 판정 **병합 가능**(막는 결함 없음). OGL 조건·robots.txt(`meta-externalagent` 는 `/search/all*` 만, 우리 피드·기사 경로는 허용)·AI 조항 없음·피드 한계(20건·`updated`만)·숫자(40건 표본)가 1차 자료와 맞음. 비차단 5건을 반영: v3.0 근거는 이용약관이 아니라 페이지 바닥글("달리 표시한 경우는 제외")임을 문서·주석에 적음, OGL Non-endorsement 가 공식 지위 암시도 금지해 고지문에 "정부의 공식 입장·공식 문서가 아님"과 작성 지침 한 줄을 더함, 경제 피드 제외 근거를 실측(받아 둔 20건 중 8건이 총리·재무장관·장관의 발표·연설·통화)으로 정정, ONS UA 조건은 GOV.UK 피드가 아닌 ons.gov.uk 사이트 얘기라 분리, 영문 인용 줄·고지문의 OGL 기본 문구를 약관 글자 그대로("…v3.0. (링크)") 순서로.

### 남긴 것
- 병합 뒤(#35 병합 뒤) 첫 슬롯 실행에서 `소스 GOV.UK · …` 줄과 글 끝 OGL 문구·고지문을 눈으로 확인한다. 후보가 거의 없을 수 있다(과학·기술 피드는 한 달에 서너 건, 에너지·환경은 보도 기사 13건 중 5건이 요약이 짧아 빠진다).
- 경제·보건 피드는 쓰지 않는다(정치 발표 위주·의료 조언 위험). NCSC·ONS 는 후보로 남김(ONS 는 UA 조건).

---

## [2026-10-26] Claude – Blogger 초안함 업로드·인증 점검 통합 브랜치 `ai/claude/blogger-integration`: main(9ba5313)을 합치고 충돌 7개 파일 해결, 가이드 병합대기 표식 걷기 (승인 4번 ①, 독립 검증 병합 가능 → main(69139b0) 재통합 뒤 PR)

**작업자**: Claude (통합 담당 서브에이전트, 독립 검증은 별도 세션)  
**대상**: Blogger  
**등급**: T2(코드·워크플로 통합, 독립 검증 필요) — 운영자가 2026-10-26 채팅으로 승인한 4번 ①("Blogger 초안함 API 업로드")의 구현이다. 이 변경은 Blogger를 켜지 않는다  
**목적**: 독립 검증 2회 "병합 가능"을 받은 두 브랜치(`ai/claude/blogger-draft-upload` → `ai/claude/blogger-auth-check`)를 호출 기록 병합(#24) 이후의 main(9ba5313)과 합친 PR 준비 브랜치 하나로 만든다. 독립 검증(별도 세션, 2026-10-26, head 4bd6def·기준 main 9ba5313)은 **병합 가능**(막는 결함 없음, 시험 1926개, 432 시나리오 행동 표·변이 37개 모두 통과)이었고, 그 뒤 main(69139b0: #34 사이트 정리·#36·#37)을 다시 합쳐 PR 로 올린다

### 한 일
- `origin/ai/claude/blogger-auth-check`에서 새 브랜치를 만들고 `origin/main`(9ba5313)을 **병합 커밋**으로 합쳤다(리베이스 아님, 병합 커밋 `18dac09`, 부모 `0f24ecd`·`9ba5313`). 문서 정리는 별도 커밋으로 나눴다. main 쪽에는 호출 기록(#24)·출처 개편(#27~#31)·확인 필요 모음·Pages 배포 확인·Actions 가이드·모델 3.7 제거·예약 47분 틱·`defaults.mode` draft 복귀(#33)가 들어 있다.
- **충돌 7개 파일과 해결**(원칙: main의 새 내용을 지키고 브랜치 추가분을 더한다)

| 파일 | 해결 |
|---|---|
| `pipeline/run.py`(4곳) | import는 main의 `call_log_of`·`purpose`와 브랜치의 `redact`·`PLATFORMS`를 두고 안 쓰게 된 `mask`만 뺐다. 인증 점검 뒤로 옮겨진 주제 선정을 `with purpose(llm, "topic-expansion"):`로 감쌌다. `LLM_FAILED`는 이력에 브랜치의 `redact(exc, secret_values)`, 요약에 main의 `ai_lines()`. 성공 요약은 브랜치의 `lines` 끝에 `lines += [f"- {line}" for line in ai_lines()]` |
| `.github/workflows/blogger.yml` | `publish` choice(off·draft·publish, 기본 draft)·`auth_check` 유지, main의 `dry_run` 기본 켜짐·설명 유지. `publish` 설명에 main이 더한 "연습 실행을 풀었을 때만 적용" 뜻을 넣되 120자 이내로 줄임 |
| `HANDLER.md`(2곳) | 브랜치의 재개 절차·§10 5-4를 두고, 병합으로 낡아진 두 문장("이 입력이 아직 없으면", "기본값이 바뀌면")을 현재형으로 고치고 main의 "연습 실행 기본 켜짐" 설명을 더함 |
| `docs/ARCHITECTURE.md`(2곳) | `mode` 행은 브랜치(초안함 업로드), `workflow` 행은 main(cron 목록·47분 틱), 블로그 추가 플레이북 5단계는 둘을 합침 |
| `docs/DEFECT_REGISTER.md`(3곳) | main의 D-49~D-54·D-58~D-63 전부 + 브랜치의 D-55~D-57(D-49는 브랜치가 바꾸지 않아 main의 정정판). 관측 체크리스트는 main 9행 + 브랜치 2행. 번호 D-01~D-63 순서·중복 없음 확인 |
| `docs/ENGINEERING_GUIDE.md` | L3 행은 브랜치(이미 "`연습 실행` 체크를 풀고 `publish`=`draft`") |
| `tests/test_workflow_names.py` | `ALLOWED_REFS` 합집합(`inputs.auth_check`·`inputs.real_ai`) |

- **충돌 없이 합쳐졌지만 확인한 것**: `pipeline/blogs.json`(main의 모델 3개·`defaults.mode` draft, 두 블로그 모두 `mode`를 직접 적음 — REG-1, `chance` auto·`blogger_macat` **off 유지**), `pipeline/registry.py`의 REG-1, `tests/test_registry.py`·`tests/test_validate_repo.py`(main과 브랜치가 각자 더한 시험이 같이 통과). 병합 커밋 기준으로 main 대비 바뀐 파일은 브랜치가 원래 바꾸던 23개와 `tests/test_manual_run_defaults.py`뿐이고(문서 정리 커밋이 `docs/ACTIONS_GUIDE.md`·`docs/SESSION_START.md`·`인수인계/작업내용.md`·`WORKLOG.md`를 더한다), Chance 쪽(`generator.py`·`chanceblog.yml`·`chance-fix-images.yml`·`pages.yml`·`pipeline/llm.py`)은 바뀌지 않았다.
- **순수 병합이 아닌 변경과 이유**
  1. `tests/test_manual_run_defaults.py`(4건, 프로덕션 코드 변경 없음): 병합 뒤 이 파일의 3건이 실패했다 — 옛 체크박스 전제의 `test_a_manual_run_publishes_only_when_the_box_is_checked`('true'→'on', 입력 없음→'off')와, 낡은 안내 문구를 찾는 `test_every_blogger_first_run_guidance_tells_to_uncheck_the_practice_run`(HANDLER의 "L3 초안 1건"·"`publish`를 체크하지 말고"는 브랜치가 3택 문구로 바꿨고 브랜치 시험 `test_the_stale_publish_checkbox_wording_is_gone_from_the_operator_docs`가 옛 문구의 부재를 요구한다), 그리고 ARCHITECTURE 첫 실행 행에 `publish`가 없어야 한다는 `test_the_architecture_first_run_row_does_not_depend_on_the_shape_of_the_publish_input`(그 시험 자신이 draft-upload 병합 뒤에는 바뀔 것을 예고했다). 기대를 약하게 만들지 않고 새 구조로 바꿨다: 수동 실행은 고른 값(off·draft·publish)을 그대로 넘기고 러너가 'publish'만 즉시 게시('on')로 읽음, `publish` 입력은 choice(off·draft·publish)이고 기본값이 `draft`(즉시 게시가 아님), HANDLER 두 줄은 새 문구(`publish=draft`·`publish`를 `draft`(기본값))에서 `연습 실행` 체크를 풀라고 말함(정규식에 '푼'을 허용 — 브랜치 시험이 "체크를 푼"을 요구한다), ARCHITECTURE 행은 `publish=draft`·`publish=off`를 말하고 `publish=publish`는 말하지 않음. 같은 클래스의 정기 실행 시험은 3택 값으로 넓혔다.
  2. `blogger.yml` `publish` 입력 설명: main의 "연습 실행을 풀었을 때만 적용됩니다"를 그대로 더하면 125자라 브랜치 시험(`test_input_descriptions_stay_short_enough_to_read_in_the_run_workflow_dialog`, 120자 이하)이 실패해 "글을 어디까지(연습 실행을 풀어야 적용): …"로 줄였다.
  3. `pipeline/run.py`에서 `mask` import 제거(의뢰 목록의 항목): `redact`가 안에서 `mask`를 부르므로 마스킹은 그대로다.
- **가이드 정리**(검증자 목록은 이 파일 2026-10-25 총괄 항목): `docs/ACTIONS_GUIDE.md`의 `병합대기` 표식 5곳(`blogger-auth` 3, `blogger-draft` 2)과 각 "(아직 병합 전인 기능입니다…)" 안내 줄을 걷고 본문은 현재형으로 남겼다. 먼저 읽기 3의 표식 설명 문장 삭제(마지막 표식이 사라졌으므로). 3-12 시크릿 단계(5번 행)·6번 행·"하지 말 것"의 "초안함 업로드 모드가 있을 때만/없을 때" 한정 문구 삭제. 3-12 `defaults.mode` 문장 → "줄이 없으면 검증기(REG-1)가 오류로 막습니다". `BLOGGER_API_SETUP.md` 날짜 문장("2026-10-25 기준으로 … 낡은 부분이었습니다")과 "고쳐져 있으니" 문장을 날짜 없는 문장으로. `draft_uploaded`를 6-3 "하는 일"·"정상일 때"에 합치고 표식 블록의 중복 줄 삭제. 인증 점검만 실행의 "정지 중에도 점검하는 예외"를 3-12 2번 행·"알아 둘 것"·6-3 "지금 상태"에 표기. 용어 풀이 "모드" 행의 "defaults 이어받음"을 REG-1 문장으로. `.github/editorial/BLOGGER_API_SETUP.md` 머리의 "초안함 업로드 모드가 병합된 뒤에" 한 줄을 병합 전후와 무관한 순서 안내로.
- 상태 문서: `docs/SESSION_START.md` §5 머리·§5-1 #25 표현·§5-2 Blogger 행·§5-4 1번, `인수인계/작업내용.md` 머리·§2 행·§5 항목. **병합됨이 아니라 "push됨·독립 검증 대기"**로 적었다.

### 검증 증거 (최종 트리 기준, 이 PC: Windows·Python 3.12.10)
- `python -m unittest discover -s tests`(`PYTHONIOENCODING=utf-8`) → **1926개 통과, 실패·오류 0**(약 160초). 병합 직후 첫 실행에서 `tests/test_manual_run_defaults.py` 3건이 실패했고(위 1번), 고친 뒤 전체 실행에서 `publish` 입력 설명 125자 1건이 더 실패해 줄였다. 이 밖에 병합이 만든 시험 실패는 없었다. 모델 수·호출 수를 4개로 가정한 시험은 브랜치 새 시험에 없었다(`MODEL_COUNT`로 바꿀 곳 없음).
- `python scripts/validate_repo.py` → 오류 0건·경고 2건(`LIQUID-1` 인수인계 초안 문서, `EXPOSE-1` 내부 문서 공개 — 기준선과 같음).
- pyflakes(바뀐 .py 17개) → 새 지적 0. `_bootstrap` 미사용 import 3건(`tests/test_health_daily.py`·`tests/test_publisher_blogger.py`·`tests/test_registry.py`)은 main에도 있는 기준선이다. actionlint 1.7.12 → 0건.
- `git diff --check`(main 대비 변경분) → 이 항목 머리 줄의 끝 공백 2칸(마크다운 줄바꿈, 기존 항목과 같음)만 지적한다.
- **변이 확인**(저장소 밖 임시 사본에서만): ① `BLOGGER_PUBLISH` 식을 옛 체크박스 식으로 ② `publish` 기본값을 `publish`로 ③ ARCHITECTURE 첫 실행 행에서 `publish=off` 삭제 ④ HANDLER §10 5-4의 "연습 실행 체크를 푼 채" 삭제 ⑤ `publish` 설명을 120자 초과로 ⑥ `run.py` 성공 요약의 `ai_lines()` 줄 삭제 ⑦ 주제 선정의 `purpose(...)` 감싸기 삭제 ⑧ `LLM_FAILED` 요약의 `ai_lines()` 삭제 — **8개 모두 시험이 잡았다**.
- 로컬 점검: `python -m pipeline.registry` 통과(`chance` auto·`blogger_macat` off), `python -m pipeline.plan --platform blogger` → `{"include":[]}`(정기 실행은 대상 0개), `--include-off`는 인증 점검 전용으로만 `blogger_macat`을 넣음, `python -m pipeline.run --blog blogger_macat --dry-run` → `MODE_OFF` 건너뜀·종료 0.
- **실행하지 못한·하지 않은 것**: GitHub Actions(L2·L3 — 수동 실행·dispatch 없음), 실제 구글 API 호출(시크릿 없음, 가짜 게시자 시험만), 통합본에서의 Gemini 실호출. (통합본의 독립 검증은 이 항목을 쓴 뒤 별도 세션이 했다 — 아래 '독립 검증과 재통합'.)

### 독립 검증과 재통합 (2026-10-26)
- 별도 세션이 새 clone 에서 통합본(head 4bd6def, 기준 main 9ba5313)을 검증했다 — 판정 **병합 가능**(막는 결함 없음): 전체 시험 1926개, 432 시나리오 행동 표(모드×입력×시크릿×실패 지점), 인증 점검 실패 18개 시나리오·분류 10종 모두 Gemini 0회·게시 0회, 변이 37개 모두 시험이 잡음, Chance 경로 불변, 비밀 모양 0건. 낮음·문서 지적(`BLOGGER_API_SETUP.md` "어느 경우에도" 문장의 인증 점검 예외, `HANDLER` 재개 절차 중복, PR 본문에 `docs/CHARTER.md` 한 줄, 낡은 `REQUEST_BRIEFING` 줄)은 PR 에서 반영하거나 후속으로 남겼다.
- 그 뒤 main 이 움직여 두 번 다시 합쳤다: 69139b0(#34·#36·#37, 충돌 HANDLER·WORKLOG·작업내용 3개 문서) → 같은 검증자가 델타 확인(병합 가능, 코드·워크플로 바이트 동일, 전체 시험 1942개, 검증기 오류 0·경고 1), 이어 f37a94b(#35, 충돌 DEFECT_REGISTER 관측 표·작업내용 2개 문서). 코드·워크플로·시험은 재통합으로 바뀌지 않았다.

### 다음 AI에게 남기는 주의사항·남은 것
1. 이 브랜치는 독립 검증(병합 가능)을 거쳐 PR 로 올렸다(2026-10-26). 병합해도 Blogger는 켜지지 않는다 — `blogger_macat`은 `mode: off`이고 시크릿 4종은 병합 뒤 운영자가 영문 프로필·`mode: draft` 승인 뒤에 직접 등록한다. 지금 등록하지 않는다.
2. 작은 후속(이번에 일부러 하지 않음): 글을 만들기 전 인증 점검이 실패한 실행(`AUTH_CHECK_FAILED`)의 요약에는 main의 `Gemini 호출: N회` 줄이 없다(그 시점의 호출은 0회라 정보 손실은 없지만 "모든 종료 경로에 남긴다"는 main의 규칙과 한 곳 어긋남). `_auth_check_failed`에 `ai_lines()`를 넘기면 되고, 시험은 `tests/test_gemini_call_log.py` 5절에 한 건 더하면 된다.
3. `docs/ACTIONS_GUIDE.md` 3-13 표의 "후보 3건 × 모델 4개"·"최대 12건"은 모델이 3개가 된(#33) 뒤 낡은 숫자다(main의 문서, 이번 병합이 만든 것이 아님).
4. `HANDLER.md` 재개 절차에는 `mode: draft`가 ②와 ⑤에 두 번 나온다. 브랜치 시험(`test_the_stale_publish_checkbox_wording_is_gone_from_the_operator_docs`)이 "인증 점검만 실행 → `mode: draft` 전환 → `publish=draft`" 순서를 못 박고 있어 건드리지 않았다. 문장을 정리하려면 시험과 함께 고친다.
5. `docs/REQUEST_BRIEFING.md` 178행("시크릿 등록은 이 기능이 병합된 뒤에만")은 이 PR 에서 "병합되면(PR 열림) 시크릿·OAuth 등록은 운영자가 직접"으로 고쳤다. 병합 뒤 Actions 확인은 `docs/DEFECT_REGISTER.md` 하단 체크리스트의 D-55~D-57 두 행을 따른다.
6. 비밀·시크릿: 이 변경에는 값이 없다(PR 변경분에서 키 모양 문자열 0건 확인). 시크릿 등록·Actions 실행·dispatch는 하지 않았다.

---

## [2026-10-26] Claude – 코드·상태 파일을 사이트에서 뺌 (운영자 승인 2026-10-26 "2. 추천대로", T3 광고 표면 `_config.yml`)

**작업자**: Claude  
**대상**: Chance_Blog  
**등급**: T3(광고 표면 `_config.yml`) — 운영자가 2026-10-26 채팅으로 "코드·상태 파일(`generator.py`, `pipeline/`, `history.json` 등)도 사이트에서 뺄지" 질문에 "2. 추천대로"라고 답함(추천: 빼기)  
**목적**: 사이트에 쓸모없고 정적 파일로 그대로 열려 있던 코드·상태 파일(`…/generator.py`, `…/pipeline/blogs.json` 등 HTTP 200)을 사이트에서 뺀다. 저장소에는 그대로 있다.

### 한 일
- `_config.yml` `exclude`에 11항목 추가: `generator.py`·`blogger_generator.py`·`pipeline`·`scripts`·`tests`·`history.json`·`blogger_history.json`·`pages.json`·`requirements-dev.txt`·`requirements-edits.txt`·`requirements-pipeline.txt`(승인 범위 = 코드·상태 파일). **`README.md`는 문서라 승인 범위 밖이어서 넣지 않았다**(그대로 열려 있음). 사이트가 쓰는 파일은 넣지 않았고, Jekyll 3.10의 "항목으로 시작하는 이름도 뺀다" 규칙에 걸려 빠지는 공개 파일이 없음을 시험이 확인한다.
- `tests/test_site_cleanup.py`: `MUST_EXCLUDE`에 11항목을 옮기고 `STATIC_EXPOSED`는 `README.md`만 남김. 사이트가 이 파일들의 주소를 쓰지 않음은 #34 검증(저장소·워크플로·`verify_pages_deploy.py`·홈 JS)에서 확인했다.
- 문서: D-08 해결 표기, ARCHITECTURE·HANDLER·REQUEST_BRIEFING의 낡은 "내부 문서 공개" 서술, 작업내용(§2·§3 7·18번·이력).

### 독립 검증과 반영
- 별도 세션 검증(깨끗한 clone c2ba6b8, 판정 **병합 가능**): 전체 시험 1792개 통과·`validate_repo` 오류 0·경고 1(LIQUID-1)·AD-1 통과, Jekyll 3.10 규칙으로 추적 파일 전수 시뮬레이션에서 104개가 빠지고(운영 문서 27 — #34로 이미 빠짐 — 와 이 PR이 새로 빼는 코드·상태 77) 14개가 남으며(공개 13 + `README.md`) 우연히 빠지는 공개 파일 0건, 사이트 주소로 제외 대상을 읽는 코드·워크플로 0건, 변이 36건 중 의도한 것 전부 잡힘. 병합 전 빌드 비교 로그: 파일 104→27개, 사라진 77개, 새로 생긴 0개.
- 권고 반영: `docs/ACTIONS_GUIDE.md`의 낡은 "경고 2" 정정, SESSION_START·REQUEST_BRIEFING 거울 표(7·17번 갱신, 18·19번 추가), `tests/test_site_cleanup.py`의 분류를 이름 정확 일치(`unclassified`)로 바꿔 `tests-report.html` 같은 새 공개 파일이 `tests` 접두사에 조용히 빠지는 것을 시험이 알리게 함(새 시험 1개), 시험 설명·이름 갱신.
- 반영분 델타 확인(b2dedc1)도 병합 가능. 비차단 4건 반영: 빌드 비교 숫자 정정, 변이 수 36건 정정, 순수 함수 시험이 실제 분류 상수(`PUBLIC_ROOT`·`STATIC_EXPOSED`)에 묶인 것을 인자로 풀어 `README.md` 를 뺄 때 시험이 깨지지 않게 함, 글롭 글자가 든 이름도 정확 일치로 인정(`is_listed`).
- 남긴 것: `README.md` 제외 여부는 기본값(그대로 열어 둠)으로 두고 작업내용 §3 19번에 올림. D-08 '해결'은 병합·배포 확인 뒤 확정.

### 남긴 것
- 병합·배포 뒤 공개 사이트에서 `…/generator.py`·`…/pipeline/blogs.json`·`…/history.json`·`…/tests/…`가 404이고 사이트가 쓰는 주소(`posts.json`·`feed.xml`·`robots.txt`·홈·글 페이지)는 그대로 200인지 확인한다.

---

## [2026-10-26] Claude – 전자신문 출처로 공개된 글 1쌍 비공개 전환 (운영자 승인 2026-10-26, T3 공개 콘텐츠)

**작업자**: Claude  
**대상**: Chance_Blog  
**등급**: T3(공개 콘텐츠 변경) — 운영자가 2026-10-26 채팅으로 승인: "전자신문 출처 글 1쌍(2026-10-26-KR-101652·EN-101652)을 비공개로 전환해줘(삭제는 하지 말고)."  
**목적**: 전자신문(콘텐츠 이용에 정식 계약·사용료가 필요해 운영자 결정 14번으로 소스에서 뺀 매체)을 출처로 이미 공개된 글을 사이트에서 내린다. 삭제하지 않는다.

### 한 일
- `_posts/기술·미래/2026-10-26-KR-101652.md`, `_posts/Technology & Future/2026-10-26-EN-101652.md`: front matter `layout: post` 바로 아래에 `published: false` 한 줄씩(PR #29·#31과 같은 방식). 파일·이미지·이력(`history.json`)은 그대로라 되돌리려면 그 줄만 지우면 된다. Jekyll은 이 글들을 사이트·`posts.json`·`feed.xml`·사이트맵에서 뺀다. 같은 날 슬롯 기록(`slot_state`는 이력만 본다)은 남아 있어 18시 슬롯이 이 글 때문에 다시 열리지 않고, 같은 소재는 제목 유사도 검사(이력·`_posts` 제목)가 계속 막는다.
- `tests/test_verify_pages_select.py`: 두 파일을 `PUBLIC_MISSING`에 더해 `published: false`임을 시험이 확인한다(비공개 12건→14건). 배포 뒤 공개 반영 확인(verify)은 `published: false` 글을 건너뛰어 그다음으로 새 글을 본다.
- 문서: `인수인계/작업내용.md` §3 17번·이력, `docs/SESSION_START.md`·`docs/REQUEST_BRIEFING.md` 17번 줄.

### 남긴 것
- 병합·배포 뒤 공개 사이트에서 두 글 주소(`…/posts/2026/10/26/KR-101652/`·`…/EN-101652/`)가 404인지, `posts.json`·`feed.xml`·사이트맵에서 빠졌는지, 홈 글 카드가 2장 줄었는지 확인한다.
- `docs/DEFECT_REGISTER.md` D-61 행의 "그 출처 공개 글의 비공개 전환은 결정 대기" 문장은 해외 소스 추가 PR(#35)이 같은 행을 고치므로 그 PR이 병합된 뒤 이 결과로 바로잡는다(두 PR의 충돌 방지).

---

## [2026-10-26] Claude – 해외(미국 외) 소스 추가·전자신문 제외·신선도 72시간 (운영자 승인 2026-10-26 "13. 소스 추가"·"14. 무료 자동화 기반이란 취지에 맞지 않음")

**작업자**: Claude  
**대상**: Chance_Blog  
**등급**: T3(신뢰 목록·접근 차단 목록·공개 콘텐츠 공급원) — 운영자가 2026-10-26 채팅으로 13번 "소스 추가"와 14번 전자신문 제외를 답했고, 같은 날 "해외 사이트에서 미국 이외의 국가의 내용들도 확인이 가능하다면 진행"이라고 했다  
**목적**: 전자신문(정식 계약·사용료 필요)을 빼면서 약관이 상업 이용·재가공을 허용한 공식·공공 소스로 모든 분야에 공급을 만든다.

### 한 일
- **조사**: 지역별 3건(유럽 / 영국·캐나다·아시아태평양 / 국제기구·개방지식)이 소스마다 약관·robots.txt·피드를 직접 읽었다(수십 곳). 채택·후보·제외와 이유는 `docs/analysis/2026-10-26_overseas-sources.md`.
- **소스 8개 추가**(`generator.py` `NEWS_SOURCES`): EU 집행위원회 소식(사회·정책)·DG Energy(경제·일)·DG Environment·JRC(과학·환경)·디지털 전략(기술·미래), 캐나다 통계청 The Daily를 분야별 주제어로 나눈 3개(경제·일 / 사회·정책 / 일상·마음). 집행위원회 계열은 CC BY 4.0(출처·변경 표시), 통계청은 Open Licence(`Adapted from Statistics Canada…`·수치를 정확히 옮길 것). 글 끝 인용 줄·고지문·작성 지침을 소스마다 붙인다. Eurostat 소식·국채 입찰 공지·선거·정치광고·국방·안보 분류·민감 주제(자살·약물 과다복용·성폭력·살인)는 제외 규칙으로 뺀다.
- **전자신문 제외**: `NEWS_SOURCES`·기술 신뢰 목록에서 빼고 `TERMS_BLOCKED_DOMAINS`에 `etnews.com` 추가(콘텐츠 이용 안내가 정식 계약·사용료를 요구하고 무단 사용에 사용료의 30배 배상을 안내함, 운영자 결정 14번). 그 출처로 이미 공개된 글 1쌍은 이 PR에서 손대지 않았고, 운영자 승인(2026-10-26 채팅)을 받아 별도 PR #36에서 `published: false`로 비공개 전환했다.
- **엔진 보강**: ① `NEWS_MAX_AGE_HOURS` 36→72(주말·월요일 슬롯 공백) ② `parse_feed`가 Atom `type="xhtml"` 제목·요약(자식 요소 안의 글자)을 읽음(통계청 — 예전 코드로는 모든 항목이 빈 제목이라 `NO_TITLE`로 떨어졌다) ③ 소스 선택 키 `display_name`(같은 게시자를 분야별로 나눠 읽을 때 글에 보이는 출처 이름).
- **신뢰 목록**: `ec.europa.eu`(과학·경제·사회·기술)·`commission.europa.eu`(사회)·`statcan.gc.ca`(경제·사회·일상) 추가, `etnews.com` 제거. EIB·ACER·`ec.europa.eu.evil.example` 같은 집행위원회가 아닌 주소는 신뢰하지 않음을 시험이 고정.
- **시험**: `tests/test_generator_slots.py` 정리·보강(소스 표·차단 목록·신뢰 호스트·분야별 표본 제목·인용 줄 정확한 문구·xhtml Atom·72시간 경계·`display_name`).
- **문서**: ARCHITECTURE(소스 표·AGE 72시간·`display_name`), ACTIONS_GUIDE(AGE·분야 대체), DEFECT_REGISTER(D-61·D-62·관측 체크리스트), HANDLER·SESSION_START·REQUEST_BRIEFING·작업내용, 새 `docs/analysis/2026-10-26_overseas-sources.md`.

### 검증
- 전체 시험 1817개 통과(Windows·Python 3.12, main 69139b0을 합친 새 워크트리), pyflakes 0, `validate_repo` 오류 0. 받아 둔 실제 피드 6개로 분야별 시뮬레이션: 과학 6건·경제 3건·문화 1건, 사회·일상·기술은 0건(주말 직후라 항목이 72시간보다 오래됨), 전자신문 줄 없음, 새 소스의 제외 규칙이 의도한 항목(국채 입찰 공지·Eurostat 소식·국방·안보 분류 등)만 뺌.

### 독립 검증과 반영 (2026-10-26, 별도 세션 2건 — 코드 / 약관 사실, 각각 1차 + 델타 재검증)
- **1차 → `205bac3`·`9f2de57`**: 약관 사실 — Horizon 기사가 DG Environment 피드로 섞여 드는 것(`/horizon-magazine/` 제외), 성명·연설 제외 확장, 통계청 링크 글자 지침·Crawl-delay 존중(`page_delay`), 인용 줄 `?.` 정리, 분석 문서 숫자·문장 정정. 코드 — `text_of` 를 `type="xhtml"` 로 한정, 건강·의료 조언 금지 지침(`HEALTH_RULE`), 위원 방문·연설·"Apply for" 제외 확장, 통계청 폭력·아동 학대 제외, 시험 보강(민감 주제 시험이 제외 규칙을 직접 점검, 분야별 신뢰 목록 정확 집합, `display_name`, Eurostat·Horizon 제외, JRC 태그 단독 일치).
- **델타 재검증**: 코드 — **병합 가능**(막는 결함 없음, 전체 시험 1813개 통과, `parse_feed` 비교 실제 피드 13개·합성 16개·무작위 2만 건에서 의도한 차이만, 변이 58개 중 49 사망·생존 9개는 겹침이거나 시험 제목 없음). 약관 사실 — **수정 후 병합(경미)**: ① Press Corner(보도자료) 앱 바닥글에 법적 고지·라이선스 링크가 없어 재사용 조건을 확인하지 못한 채 통과 중(Energy 후보 약 30%) ② 연설·성명 제외가 Energy 에만 걸림 ③ 문서 문장 5곳.
- **반영 → `aa547bc`**: Press Corner 를 주소로 제외(`_EC_EXCLUDE_LINK` 에 `/commission/presscorner/` — 불명확은 유예한다는 운영자 원칙), 연설·성명·선언 제외를 집행위원회 소스 5개 전부로(`_EC_EXCLUDE_STATEMENTS`; 복수형 Speeches·Leaders Joint Statement·Joint Declaration 추가, "Declaration of conformity" 같은 문서 이름은 살림), 위원 방문 예고를 두 단어 이름·부위원장까지(`_EC_EXCLUDE_VISITS`), 신청 홍보를 "Apply now"·제목 앞 "Apply for" 로 좁혀 정책 기사("must apply for authorisation") 보호(`_EC_EXCLUDE_APPLY`), 통계청 제외어마다 단독 제목 시험 7개와 평범한 제목 5개 추가, 분석 문서·ARCHITECTURE·코드 주석 정정. 변이 18개(정밀화·제외 하나씩 되돌림)를 직접 넣어 모두 시험이 잡음.
- **최종 확인(7c91579 = aa547bc + main 69139b0 통합)**: 코드 **병합 가능**(전체 시험 1817개·변이 51개 중 49 사망, 생존 2개 — Press Corner 패턴을 detail 로 좁힘·joint declaration 삭제 — 는 주소 3형태·`Joint Declaration of Intent` 제목 시험을 더해 fb56588 에서 잡힘), 약관 사실 **병합 가능**(법적 고지 저장본 대조, 식별 가능한 개인·제3자 저작물 문장은 원문과 일치). 문장 정정 3건을 같은 PR에서 반영: 통계청 이름 사용 범위 해석을 실제 동작(필수 문구·고지문·'통계청 발표' 링크 글자·출처 목록에는 쓰고 제목·홍보 문구에는 쓰지 않음)에 맞춤, 로고·상표·이름이 재사용 정책에서 제외된다는 원문 표현, ARCHITECTURE 과학·환경 행의 신청 안내 제외 범위(Environment 만).
- 남은 비차단: 건강 조언 금지·링크 글자 지침은 AI 에게 하는 부탁이라 코드가 검사하지 않음(통계청 링크 글자 사후 검사는 후속 후보), 인용 줄 © 연도 범위·집행위원회 법적 고지 링크는 선택 사항, Commission Decision 2011/833/EU 본문은 EUR-Lex 챌린지로 못 읽어 사람이 확인하는 것이 안전.

### 남긴 것
- 병합 뒤 Actions의 첫 슬롯 실행에서 `소스 …` 줄과 글 끝 인용·고지문 관측(DEFECT_REGISTER 체크리스트 마지막 줄).
- 후보로 남긴 소스(Horizon·ECDC·NCSC·ONS 등)는 조건과 함께 분석 문서에 있다. Global Voices(AI 정책)는 운영자 결정(2026-10-26 채팅)으로 제외, GOV.UK(robots.txt의 `meta-externalagent` 는 `/search/all*` 만 막음)는 운영자가 사용을 결정해 이 PR 병합 뒤 후속 PR로 추가한다.
- 주말 공급 공백은 72시간으로 줄 뿐 없어지지 않는다 — 모든 분야가 비면 여전히 `ALL_LANES_EMPTY`(빨강)이다.

---

## [2026-10-26] Claude – 사이트 정리: 운영 문서를 사이트에서 빼고 홈 글 목록을 미리 그림 (운영자 승인 2026-10-26 "7. 진행", T3 광고 표면)

**작업자**: Claude  
**대상**: Chance_Blog  
**등급**: T3(광고 표면) — 운영자가 2026-10-26 채팅으로 승인 대기 7번에 "진행"이라고 답함(분석 `docs/analysis/2026-10-25_ai-search-exposure.md` 묶음 가, SIT-02·SIT-03·D-08)  
**목적**: 운영 문서가 사이트맵의 절반 가까이를 차지하고 홈은 JS 없이 열면 글 목록이 비는 문제를 줄인다. 저장소에는 아무것도 지우지 않는다.

### 한 일
- `_config.yml`: `exclude` 8개 항목 추가(운영 문서 6개 `AGENTS.md`·`AI_COLLAB.md`·`CLAUDE.md`·`GEMINI.md`·`HANDLER.md`·`WORKLOG.md`와 `docs/`·`인수인계/` — 운영자가 승인한 범위). 처음 구현은 코드·상태 파일(`generator.py`·`pipeline/`·`scripts/`·`tests/`·`history.json`·`pages.json`·`requirements-*.txt`·`README.md`)까지 20개를 넣었으나 독립 검증이 승인 범위 밖이라고 지적해 뺐고, 그 파일들을 정적 파일로 여는 것을 줄일지는 운영자 확인을 받는다(작업내용 §3 18번). 사이트가 쓰는 파일(`index.html`·about·contact·privacy·categories·`posts.json`·`feed.xml`·`robots.txt`·`assets/`·검색 인증 html)은 넣지 않았다.
- `index.html`: 글 목록 영역(`#post-grid`)에 Jekyll 반복문으로 최근 24편 카드를 미리 그리고, 요약 줄에 서버가 센 글 수를 넣고, 로딩 표시를 처음엔 숨기고, JS(`fetchPostList`)는 미리 그린 카드가 있으면 새 목록이 준비될 때까지 그대로 두며 가져오기에 실패해도 그 카드가 남게 했다. JS가 꺼진 방문자에게 쓸모없는 가로 이동 단추는 숨긴다. **광고 스크립트 줄(바이트 동일)·모달·방문 카운터·스타일은 건드리지 않았고, `<head>` 안 변경은 `<noscript><style>…</style></noscript>` 한 줄뿐이다**(변경은 6곳: head 1·요약 1·로딩 표시 1·글 목록 1·JS 2곳)(시험이 광고 코드 한 줄이 그대로임을 확인).
- `tests/test_site_cleanup.py` 새 시험: exclude 필수 항목·사이트가 쓰는 파일이 빠지지 않음(Jekyll 3.10의 앞부분 일치 규칙까지)·항목이 실제로 있음·**맨 위 모든 추적 파일이 내보냄/뺌/알려진 정적 파일 중 하나로 분류됨**(새 문서를 만들면 실패)·검증기 EXPOSE-1 해소·홈의 반복문과 카드 각 부분·JS 보존 로직·head의 noscript 한 줄·광고 코드와 구조 불변·Liquid 블록 짝.
- 검증: 시험 렌더 — python-liquid(저장소에 넣지 않은 임시 도구)로 `index.html`을 글 3편(이미지 없음·분류 없음·따옴표·`&` 포함)과 0편으로 렌더해 구문·이스케이프·폴백(분류 General)·광고 스크립트 1회를 확인했다. Ruby Liquid 와의 차이는 병합 뒤 실제 Pages 빌드로 확인한다(빌드가 실패해도 기존 사이트는 그대로 유지된다).

### 남긴 것
- 병합·배포 뒤 확인: 사이트맵에서 운영 문서 주소가 사라졌는지(44건 → 19건 예상), `…/HANDLER.md`·`…/docs/…` 같은 주소가 404가 됐는지(`generator.py`·`pipeline/…`는 승인 범위 밖이라 그대로 열려 있는 것이 정상), 홈 HTML(JS 없이 받은 것)에 글 링크 24개 이하가 들어 있는지, 홈을 JS로 열었을 때 서버가 그린 카드가 새 목록으로 **한 번 바뀌는 것**(카드 12장 → 카드 11장+추천 블록)은 정상이다. 모든 글 페이지·분류 페이지의 상단 메뉴에서 운영 문서 링크 25개가 사라진다(실제 Jekyll 빌드 비교로 확인).
- 되돌리려면 `_config.yml`의 `exclude` 블록과 `index.html`의 변경 6곳을 되돌린다(이 PR의 커밋들).
- **검증 기록**: ① 첫 검사는 AD-1(광고 표면 변경에 `Ad-Surface-Approved` 표기 없음)로 빨강이었고 표기를 담은 커밋을 더해 통과했다. ② 병합 전에 GitHub Pages와 같은 `actions/jekyll-build-pages`로 main과 PR을 각각 빌드해 견주었다(임시 브랜치, 배포 없음): 파일 157→106개(사라진 52개가 모두 운영 문서, 시험 파일 1개가 새로 생김 — 처음 20항목 구현은 157→28), 사이트맵 44→19건, 홈 카드 12장·링크 깨짐 0·광고 스크립트 1개, 달라진 페이지는 상단 메뉴의 운영 문서 링크가 빠진 글 12쪽과 분류 쪽. ③ 독립 검증 1회: 판정 "수정 후 병합"(코드 결함 없음) — 제외 범위를 승인 범위로 줄이고 "머리 부분 불변·변경 5곳" 문구를 정정(위 반영), 미리 그린 카드 판정을 `article` 선택자로, 승인 메모를 Liquid 주석으로, 시험 보강. 변경분 재검증(d0b0094) 1회: 코드·시험 문제 없음(변이 26건 중 설계상 못 잡는 2건만 생존), 지적한 PR 본문·D-08 상태·숫자·문구는 이 커밋에서 정정. 코드·상태 파일 제외는 운영자 승인("2. 추천대로")을 받아 후속 PR로 한다.

---

## [2026-10-26] Claude – Ars Technica·IEEE Spectrum 기술 소스 제외 (운영자 승인 2026-10-26, PR #31)

**작업자**: Claude (총괄이 구현, 검증은 별도 세션)  
**대상**: Chance_Blog  
**등급**: T3(신뢰 목록 변경, 공개 글 비공개 전환) — 운영자가 2026-10-26 채팅으로 승인("Ars·IEEE를 기술 소스에서 제외해줘(AI 크롤러를 막는 사이트는 접근하지 않는 원칙)", 이어서 "Ars·IEEE 출처로 공개된 글 3편(2026-10-19 Ars 1편, 2026-10-25 IEEE 1쌍)을 비공개로 전환해줘(삭제는 하지 말고)")  
**목적**: robots.txt가 AI 크롤러를 막는 두 사이트를 더 읽지 않는다. 같은 원칙을 남은 소스에 적용해 점검한다.

### 한 일
- `generator.py`: `NEWS_SOURCES`에서 Ars Technica·IEEE Spectrum 삭제, 기술 신뢰 목록에서 `arstechnica.com`·`ieee.org` 삭제, `TERMS_BLOCKED_DOMAINS`에 두 도메인 추가(신뢰 목록에 다시 들어와도 거부하고, 피드 호스트면 수집 루프가 읽지 않음). 기술 분야에는 전자신문만 남는다.
- `tests/test_generator_slots.py`: 소스 표·유예 목록(전자신문만)·차단 목록 정확 일치, 두 도메인(하위 도메인 포함)이 어느 분야에서도 신뢰되지 않음, 신뢰 목록에 실수로 다시 넣어도 거부. 변이 4개(`ieee.org`를 기술 신뢰 목록에 되돌림, 두 도메인을 각각 차단 목록에서 뺌, IEEE 소스를 되살림)가 모두 시험에 잡혔다. 전체 시험 1768개.
- 문서: ARCHITECTURE(기술 줄·차단 목록 항목)·DEFECT_REGISTER D-61·관측 체크리스트·SESSION_START(§5-2 브랜치 표, §6 14번 갱신과 15번 신설)·REQUEST_BRIEFING·HANDLER 0절·`인수인계/작업내용.md`.
- **비공개 전환 완료**(사용자 승인 2026-10-26 "Ars·IEEE 출처로 공개된 글 3편(2026-10-19 Ars 1편, 2026-10-25 IEEE 1쌍)을 비공개로 전환해줘(삭제는 하지 말고)"): 3개 글(`_posts/2026-10-19-AI.md`, `_posts/기술·미래/2026-10-25-KR-101307.md`, `_posts/Technology & Future/2026-10-25-EN-101307.md`)의 front matter에 `published: false` 한 줄씩(삭제 없음, PR #29의 4개 글과 같은 방식, 되돌리려면 그 줄만 지운다). `tests/test_verify_pages_select.py`의 공개 사이트 사본 표에서 이 3개를 `PUBLIC_SNAPSHOT`에서 `PUBLIC_MISSING`으로 옮겼다(4f981d7 기준 공개 글 13개 → 10개). 글 하나를 다시 공개로 돌리면 `test_exactly_the_posts_missing_from_the_public_site_are_unpublished`가 실패함을 확인했다.

### 같은 원칙으로 남은 소스 점검 (2026-10-26, robots.txt를 직접 읽음, 읽기 전용)
| 소스 | robots.txt | AI 크롤러 |
|------|-----------|-----------|
| NASA(www·science) | `User-agent: *`에 `Allow: /` | 막지 않음 |
| Pew Research Center | 일반 규칙은 관리자·플러그인 경로만 막고 `Content-Signal: ai-train=yes, search=yes, ai-input=yes`, robots.txt 주석이 `llms.txt`를 안내(직접 열어 보지는 못함) | 이용을 명시적으로 허용 |
| Federal Reserve | robots.txt 없음(두 가지 User-Agent로 읽어도 HTTP 404) | 제한 없음 |
| 전자신문(rss·www) | `Allow: /`, GPTBot 차단 줄은 주석 처리돼 있음 | 막지 않음 |
| UN News | 일반 봇에 `*/news/` 경로(이 피드 경로 포함)를 허용하지 않고 `Feedfetcher-Google`만 `/feed/subscribe/` 허용 | AI 크롤러 이름은 없음 — 이미 보류(`pending`, D-63) |

### 남긴 것
- 공개 사이트 반영 확인(배포 뒤 글 3편의 주소가 열리지 않고 `posts.json`·`feed.xml`에서 빠졌는지)은 병합 뒤에 한다.
- 기술 분야 글감이 전자신문 하나라 글감이 없는 날이 늘 수 있고 모든 분야가 비면 실행이 빨강(`ALL_LANES_EMPTY`)이 된다 → 같은 §6 14번.
- PR #30은 그동안 스쿼시로 병합됐다(c187c6d, 10:48). 이 브랜치가 품던 #30 원래 커밋과 이력이 달라 main을 합칠 때 9개 파일이 충돌했는데, main의 트리가 #30 끝 커밋(0a0ae84)의 트리에 봇 글 3개 파일만 더한 것임을 `git diff --stat 0a0ae84 origin/main`으로 확인하고 이 브랜치 쪽을 그대로 두었다(합친 뒤 main과의 차이는 PR #31의 13개 파일뿐).

### 병합과 관측(2026-10-26 오전)
- **검증 A 변경분 재검증 2회**(#30: b5a7609, 0a0ae84 / #31): 병합 차단 0. 2회 보고: #30 새 커밋 전체 시험 1771개·CI 3/3, 두 시점 코퍼스 고유 링크 316개 오탈락 0, `TECH_EN` 새 필터는 전자신문 표본에서 바뀐 제목이 정확히 1건(오늘 봇이 발행한 "빌 게이츠 “20년내 AI가…”", 옛 필터라면 `NOT_TECH`로 버려짐), 변이 136개(109+27) 중 99 사망·37 생존이며 지난번 의미 있던 15개는 모두 사망, 남은 생존(고지문 문구 8·영문 낱말 14·Pew 앵커 5)은 이 브랜치에서 시험으로 고정(변이 33개 모두 사망). #31: 변이 20개 중 19 사망(생존 1은 설계상 무해), 현재 main에 합친 모의에서 충돌 0.
- **9시 슬롯 정기 실행 #71**(10:13): 2026-10-26 10:13 KST 9시 슬롯 정기 실행 #71(main 4f981d7 상태): 분야 표가 과학 NASA(10건, EXCLUDED 6·AGE 4)·문화 Pew(100건, EXCLUDED 69·AGE 24·OFF_TOPIC 7)·경제 연준(20건, AGE 10·EXCLUDED 10)·기술 3곳(80건, 통과 5·후보 3, AGE 50·UNCHECKED 25)·사회·일상 0으로 기대와 같았고 `소스 UN News: 보류 — …` 줄이 찍혔으며 수집 실패는 없었다. 일상·마음에 후보가 없어 기술·미래로 넘어가 전자신문 출처 글 1쌍을 발행했고(`Gemini 호출: 2회(실패 1회, 5xx)`, 3.7→3.8 전달, 입력 3,662·출력 1,780 토큰), 봇 커밋 ecc95e5 → Pages 배포 → `사이트 반영 확인` 시도 1회·HTTP 200으로 통과했다.
- 같은 시각 연습 실행 #70(09:56, 저장 안 함·가짜 AI)에서 러너가 새 소스를 모두 읽는 것을 먼저 확인했다(Ars·IEEE는 전부 36시간 초과라 후보 0).
- **PR #31 병합**(11:02, 5d74970). 배포 #84가 통과했고 공개 사이트 확인(배포 #84 뒤): Ars·IEEE 출처 글 3개 주소가 정규 주소와 캐시 우회 주소 모두 404, `posts.json` 12건에서 3편이 빠지고(MIT TR·AI타임스 4개도 계속 없음) `feed.xml`·`sitemap.xml`에 이 글들이 없으며, 새 봇 글 쌍(10-26 KR/EN-101652)은 열린다. PR #31 병합 뒤 연습 실행 #72(2026-10-26 11:04 KST, main 5d74970, 저장 안 함·가짜 AI): 기술·미래 소스가 **1개(전자신문)**로 줄었고(Ars·IEEE는 읽지 않음) 30건 중 NOT_TECH 19·UNCHECKED 6·DUPLICATE 1, 검증 통과 5·후보 3이었다. 다른 분야는 전과 같았다(과학 NASA 10건 AGE 5·EXCLUDED 5, 문화 Pew 100건, 경제 연준 20건, 사회·일상 소스 0).

---
## [2026-10-26] Claude – Chance 출처 개편: 구글 뉴스 14개·MIT TR·BBC Technology 제거, NASA·Pew·Federal Reserve 추가(UN News 보류), AI타임스 차단, 약관 점검 필드·차단 목록·고지문 (운영자 승인 2026-10-26, PR #27)

**작업자**: Claude (총괄이 구현, 검증은 별도 세션)  
**대상**: Chance_Blog  
**등급**: T2(소스 개편 코드), 신뢰 목록·출처 정책은 T3 — 운영자가 2026-10-26 채팅으로 승인("Chance 출처 개편을 진행해줘: 구글 뉴스 14개 제거, NASA·UN News·Pew·Federal Reserve 추가, BBC·Guardian·Nature 제외, MIT TR·BBC Technology는 약관 점검 뒤 결정")  
**목적**: 비기술 5개 분야 후보가 0이던 원인(구글 뉴스 링크가 게시자 원문으로 풀리지 않음 — 14개 소스 통과율 0.4%, 신뢰 목록에 비기술 직접 소스 없음)을 없애고, 약관이 이 용도를 막는 매체를 더는 쓰지 않는다  

### 변경
- `generator.py`: `NEWS_SOURCES`에서 구글 뉴스 14개·MIT Technology Review·BBC Technology 삭제, NASA(과학)·Pew Research Center(문화)·Federal Reserve(경제) 추가, UN News(사회)는 조건이 남아 보류(`pending`)로 넣음, 기술 소스는 AI타임스(운영자 결정(2026-10-26 채팅: "금지된 부분이면 접근하지 않는다, 득보다 실이 많다")로 차단)·TechCrunch·The Verge·Hacker News(글감이 안 되거나 간접 경로)를 빼고 3곳(Ars Technica·IEEE Spectrum·전자신문)만 `terms: unverified` 유예. 신뢰 목록에서 BBC·Guardian·Nature·technologyreview.com 삭제, `TERMS_BLOCKED_DOMAINS`(+ `_trusted_domain` 거부)로 재유입 차단. 새 탈락 코드 `EXCLUDED`·`OFF_TOPIC`, 피드 분류 태그 읽기, 소스별 `exclude_title`·`topic_regex`·`no_page_fetch`·`notice`(글 끝 고지문)·`prompt_rule`(작성 지침 한 줄)
- 시험(`tests/test_generator_slots.py`): 소스 목록 불변식(약관 상태 선언·`unverified` 증가 금지·차단 도메인 부재·구글 뉴스 부재·분야별 소스), 소스별 제외·주제 규칙을 실제 피드 제목으로 고정, 제외·주제·페이지 읽기 금지·고지문·작성 지침 동작
- 문서: ARCHITECTURE(소스 표·탈락 코드), ACTIONS_GUIDE(코드표), DEFECT_REGISTER(D-60~D-63, 관측 체크리스트), SESSION_START·HANDLER·REQUEST_BRIEFING·작업요청 README(현황)

### 약관 점검 결과 (2026-10-26에 공식 약관을 직접 읽음, 법률 판단이 아님)
| 소스 | 읽은 곳 | 요지 | 결정 |
|------|---------|------|------|
| MIT Technology Review | 이용약관(2023-09-06판) — Copyright; Restrictions on Use·Commercial Use·General Access·AI and Large Language Model Usage | 복제·수정·재게시 금지, 상업적 이용·파생물 금지, 로봇·스크래퍼 금지, 콘텐츠로 AI 시스템을 만들거나 학습·개선하는 것은 사전 서면 동의, 허용은 건별 허가(서비스에 RSS 포함). 약관이 "등록 이용자"에게 적용된다고도 쓰여 있으나 저작권 문장은 일반적 | **제외**(운영자 위임 결정) |
| BBC(BBC Technology 포함) | 이용약관 v1.8(2022-09-19) §7(d)·§8·§15, 사업 이용 안내(2022-10-24 갱신) | RSS 사업 이용은 허가·수수료, RSS·콘텐츠의 메타데이터 가져오기 금지(BBC News RSS를 그대로 게시하는 것만 조건부 허용), AI 학습·컴퓨터 분석과 돈을 버는 이용은 허가 | **제외** |
| Guardian·Nature | 2026-10-25 진단 | 사전 승인 없는 상업적 이용 금지 등 | **제외**(운영자 지시) |
| NASA | 이미지·미디어 이용 안내(2026-08-13 갱신) | 미국에서 일반적으로 저작권 없음·NASA를 출처로 표기·제3자 자료와 로고는 별도. **AI 이용: AI 결과물의 정보를 NASA에 직접 귀속하는 것은 허용되지 않음("according to NASA" 같은 표현 금지), "AI 도구가 NASA 자료를 포함한다"고 밝히는 것은 가능, 검토·승인 암시 금지, NASA는 AI 결과물의 정확성에 책임지지 않음.** 출처 표기 규정과 직접 귀속 금지 규정이 충돌하며 AI 규정을 따르는 쪽으로 읽었다. 이 안내는 이미지·오디오·영상 중심이라 기사 글의 재사용은 일반적인 미국 정부 저작물 지위에 기댄다(이 페이지가 직접 말하지는 않음) | allowed + 작성 지침(코드로 막지 않음)·정확성 면책이 든 고지문 |
| UN News | UN News 이용 안내(날짜 없음), un.org 저작권 안내·media.un.org 저작권 이용 안내(날짜 없음), UN 이용약관, 권리·허가 안내, news.un.org robots.txt | UN News: "사용·소개·재가공 환영", UN News 표기와 링크, 사진·그래픽·오디오·영상은 저작권 준수. **"유엔에 알린다(the United Nations is advised)"는 조건은 UN News 안내가 아니라 un.org 저작권 안내와 media.un.org 안내에 있다.** 권리·허가 안내는 뉴스 센터 기사를 "전문·무편집"으로 게시할 때 환영한다 하고 UN 이용약관은 개인·비영리 이용과 파생물 금지를 기본으로 해 문서끼리 어긋난다. news.un.org robots.txt는 일반 봇에 `*/news/`를 허용하지 않아 피드 경로(`/feed/subscribe/en/news/all/rss.xml`)가 걸린다(구글 피드 수집기만 `/feed/subscribe/` 허용) | **보류(`pending`)** — 알림·서면 확인을 마치고 운영자가 확인하면 allowed(D-63) |
| Pew Research Center | 이용약관(2018-05-25 시행) §1~§4, robots.txt | §1: RSS·위젯·API로 얻은 콘텐츠의 판매·수정·파생물 제작까지 허락하되 정책·견해·지지를 Pew가 한 것처럼 암시하지 말고 §2 인용 형식("Report Title." Pew Research Center, Washington, D.C. (Publication date) URL.)으로 출처를 밝힐 것, 번역물에는 "has not reviewed or approved this translation" 문장을 넣을 것. §3: 허가 없는 스크래핑 금지. §4: Pew 상표 사용 불가. robots.txt는 `ai-input=yes` 신호 | allowed + 인용 줄·고지문(약관 문장 그대로)·작성 지침·기사 페이지를 읽지 않음 |
| Federal Reserve | 웹사이트 안내(2024-08-02 표시) | 정보는 공공 영역·출처를 밝힐 것, 제3자 자료·로고·휘장은 별도 | allowed + 고지문 |
| AI타임스(기존 소스) | 기사 페이지 하단 표기(직접 확인, 기사 3건), 저작권보호정책(날짜 없음), 이용약관 §9·§10 | **모든 기사 하단에 "무단전재 및 재배포, AI학습 및 활용 금지"**, 보호정책은 승낙 없는 복제·출판·전송·배포·판매·변형을 금지(허용 시 출처 표시), 피드의 `<copyright>`는 "All rights reserved" | **금지로 읽힘 → 운영자 결정(2026-10-26 채팅: "금지된 부분이면 접근하지 않는다, 득보다 실이 많다")으로 소스·신뢰 목록에서 빼고 `TERMS_BLOCKED_DOMAINS`에 올림.** 이 출처로 만든 공개 글 1쌍(2026-10-25-KR/EN-203740)은 D-60처럼 T3 결정 |
| 전자신문(기존 소스) | 이용약관(2012.09.01 표기) | 제공 정보의 영리 목적 이용 금지(회원 대상), 복제·전송·배포는 사전 승낙 필요. RSS·AI 이용 조항 없음. 이 피드(Section901)에는 해외 매체를 다시 쓴 기사도 섞여 권리가 한 겹 더 있다 | **불명확** — 유예(`unverified`) 유지, 허가 문의 추천 |
| TechCrunch·The Verge·Hacker News(기존) | TechCrunch RSS 이용약관은 직접 읽음, The Verge는 검증 세션 보고(직접 재확인 못 함) | TechCrunch: 피드 내용을 그대로 표시·출처와 링크 유지·변형과 피드 광고 금지(AI로 새 글을 쓰는 이용은 언급 없음). The Verge(Vox Media 이용약관 §15, 2026-07-06): 파생물·영리 이용 금지로 읽힘. Hacker News: 링크가 가는 매체의 약관이 적용되는 간접 경로 | **제거** — 신뢰 목록에 없어 글감이 한 건도 안 되는 TechCrunch·The Verge와 간접 경로 Hacker News(같은 원칙, D-61) |
| Ars Technica·IEEE Spectrum(기존) | 검증 세션 보고(직접 재확인 못 함) | Ars: robots.txt가 AI 크롤러를 막음, 이용약관은 읽지 못함. IEEE: 사이트 이용약관이 복제에 사전 서면 동의를 요구(일부 읽음), Spectrum 자체 RSS 약관은 못 찾음 | 미확인(유예) → 같은 날 운영자 결정으로 제외(PR #31) |

### 피드 실측 (2026-10-26 07:21 KST, 이 PC에서 읽기 전용)
| 피드 | 항목 | 36시간 안 | 7일 안 | 비고 |
|------|------|-----------|--------|------|
| NASA `nasa.gov/feed/` | 10 | 1(APOD, 제외 대상) | 10 | 항목 호스트 `science.nasa.gov`·`www.nasa.gov`, `/news-release/feed/`는 같은 내용 |
| UN News 전체 RSS | 30 | 1 | 30 | 요약 116~279자 |
| Pew `pewresearch.org/feed/` | 100 | 0 | 22 | 분류 태그가 풍부하고 선거·정치 비중이 크다. 퀴즈·보고서 부속 쪽(감사의 글·조사 방법)이 섞여 있다 |
| Federal Reserve `press_all.xml` | 20 | 0 | 0 | 가장 최근 항목이 9일 전, 요약 100자 미만 10건이나 기사 페이지 발췌로 모두 통과 |

주말 직후라 36시간 안 후보가 거의 없는 시점이다. 평일 공급은 병합 뒤 며칠 관측한다(D-62).

### 검증
- **L0**: `python scripts/validate_repo.py` 오류 0·경고 2(main과 동일), pyflakes 0, vermin 최소 3.7, `git diff --check`는 이 항목 머리 줄의 끝 공백 2칸(마크다운 줄바꿈, 기존 항목과 같음)만 지적한다.
- **L1**: `python -m unittest discover -s tests` 전체 1760개 통과(3차 수정과 AI타임스 제외 반영 뒤). 소켓을 막아도 `test_generator_slots.py` 통과.
- **L2**: `DRY_RUN=1 python generator.py`(스텁 AI, 실제 피드 읽기)를 로컬에서 실행 — 종료 0, 파일 변경 없음, 추첨된 일상·마음 분야는 `[SKIP] code=LANE_EMPTY sources=0`으로 건너뛰고 기술·미래로 대체(독립 검증자 실행). 작성자는 분야별 실피드 점검을 따로 했다.
- **L3**(실제 Gemini 초안): **실행 필요** — 이 환경에서는 Actions를 실행하지 않았다. 병합 뒤 첫 정기 실행에서 확인한다(`docs/DEFECT_REGISTER.md` 하단 체크리스트).
- **독립 검증 두 건**(각각 새 clone, 구현자 설명 미사용):
  - 코드·동작(검증 A): 병합 차단 0. 전체 시험 1740개(당시)·validate_repo 통과, 분야별 실피드 점검이 PR 표와 일치, 차단 도메인 7개·모조 호스트(`notbbc.co.uk`·`bbc.com.evil.example` 등)는 어느 분야에서도 신뢰되지 않음, 악성 피드 19항목을 5개 분야에 먹인 시험에서 새어 나간 것 0, 정규식 최악 0.064초(제목은 300자·분류 태그는 80자로 잘림), 변이 61개 중 43 사망·18 생존(생존분은 3차 수정에서 시험 보강), 범위(AST 비교: 바뀐 함수 8개뿐)·병합 모의 이상 없음(Blogger 브랜치와의 충돌 7개 파일은 그 브랜치의 낡은 기반 때문). 권장 8건·사소한 것 다수를 3차 수정에 반영.
  - 약관 사실(검증 B): MIT TR·BBC 제외 근거와 날짜·판 표기는 맞음. 정정 3건 — AI타임스 기사 하단의 "AI학습 및 활용 금지"(작성자도 직접 확인), UN "알린다(advised)" 조건의 출처와 robots.txt 제한(UN News 보류로 반영), Pew 인용 형식·번역 면책 문장·NASA 정확성 면책(고지문 보강).
- **2차·3차 수정**(검증 반영): 위 정정 + 제외 규칙 보강(Fed·NASA·Pew: 뉴스레터 모음·방법론 글·행사 안내·사진 설명), 글 언어 판정(front matter `lang` 우선), 직접 RSS `<source>` 태그 미사용, 시험 보강(모조 호스트·분야별 신뢰·차단 목록 고정·Pew 페이지 읽기 금지·소스 이름 유일·분야 배정 고정). 변경분(2·3차)은 검증 A가 다시 본다.

### 못 한 검증·관측 대기·다음 AI 주의사항
- **러너 IP에서의 피드 접근**은 병합 뒤 첫 실행에서만 확인된다(`수집 실패`가 보이면 그 소스만 건너뛴다). 이 PC에서는 4개 피드 모두 HTTP 200이었다.
- **미결정(T3, `docs/SESSION_START.md` §6 13·14번)**: 경제·일·일상·마음·사회 공급(신선도 창 완화 또는 소스 추가, D-62), 전자신문(약관 불명확) 허가 문의 또는 제외(D-61). **AI타임스는 운영자가 2026-10-26에 접근하지 않기로 결정해 뺐다.**
- **비공개 전환 완료**(사용자 승인 2026-10-26 "AI타임스(2026-10-25)·MIT TR(2026-10-21) 출처로 이미 공개된 글 2쌍을 비공개로 전환해줘(삭제는 하지 말고)", PR #29): 4개 글의 front matter에 `published: false` 한 줄씩(KR/EN 쌍 2개, 삭제 없음, 이미 숨겨 둔 10-18 글들과 같은 방식). 처음 CI가 빨강이었던 것은 `tests/test_verify_pages_select.py`의 공개 사이트 사본 표(`PUBLIC_SNAPSHOT`)에 MIT TR 쌍이 공개 글로 적혀 있어서였고, 그 두 줄을 `PUBLIC_MISSING`으로 옮겨 고쳤다. **확인(2026-10-26 09:19 KST)**: 병합 뒤 배포를 마친 공개 사이트에서 4개 주소가 모두 HTTP 404, 공개 `posts.json`은 13건(MIT TR·AI타임스 글 0건)이고 `feed.xml`에도 없다. 같은 날의 다른 글(10-25 10:13 쌍)은 200이다.
- **운영자 몫**: UN News에 이용 사실을 알리고 이 피드 경로를 읽어도 되는지 서면 확인 받기(unnews@un.org, D-63) — 그 뒤 `pending`을 `allowed`로 바꾼다.

### 병합과 후속(2026-10-26 09:22)
- **PR #27 병합**(4f981d7). 독립 검증 A의 변경분 재검증(8ef2a47 기준): **병합 차단 0**. 전체 시험 1760개·validate_repo 통과, 분야별 실피드 점검이 PR 표와 일치, AI타임스는 호스트 13가지 모양×6개 분야 어디에서도 신뢰·요청되지 않음(악성 피드 12종 포함), 모든 분야가 비면 종료 1(빨강)임을 확인, 새 변이 23개 중 18 사망, 앞선 목록까지 합쳐 105개 중 76 사망. 권장 8건·사소한 것 다수는 **후속 PR #30**에 반영(차단 도메인 피드는 수집 루프가 읽지 않음, 기사 주소 모양 검사, 전자신문 `tech_filter`, NASA 센터 소식 복구, Pew 인용 줄·제외 태그·고지문 시험 보강, 낡은 문서 줄 정리).
- **PR #29 병합**(740bf16): MIT TR·AI타임스 출처 공개 글 2쌍 비공개 전환(위 '비공개 전환 완료').
- 검증이 새로 짚은 위험(결정 거리, `docs/SESSION_START.md` §6 14번): 기술 분야 글감이 사실상 **전자신문 하나**(일반 뉴스 피드라 기술 제목만 쓰면 하루 약 14~16건), 주말 모의 재생에서 전자신문이 없으면 한 시점에 모든 분야가 비었다. Ars·IEEE는 robots.txt가 AI 관련 크롤러를 이름으로 막는다(검증 A 재집계: `Disallow: /` 대상이 Ars 34개 중 AI 관련 약 30개, IEEE 33개 중 약 21개이고 IEEE는 사용자 요청형 일부를 명시 허용 — 처음 보고된 12~13개는 출력을 잘라 센 과소 계수였다). 러너 IP에서의 피드 접근(특히 전자신문)은 병합 뒤 첫 실행에서만 확인된다.
- 이 PR이 하지 않은 것: 모델 목록(3.7 제거)·Blogger·사이트 정리·예약 틱 — 승인 대기 그대로. 구글 뉴스 해석 코드(`google` 키)는 쓰는 소스가 없지만 시험이 있어 남겼다.

---

## [2026-10-25] Claude – 총괄 하루 기록: 발행 복구 병합 총정리·진단과 AI 검색 노출 조사·확인 필요 모음 도입·세션 인수인계 문서 (운영자 승인 11건 반영, 총괄)

**작업자**: Claude (총괄 역할, 구현·검증은 별도 세션)  
**대상**: 공통  
**등급**: T0 (이 항목과 인수인계 문서·조사 보고서 보관은 문서). 병합된 개별 PR의 등급·검증은 각 PR 항목  
**목적**: 이 하루에 병합·관측·결정한 것 가운데 개별 PR 항목에 담기지 않는 것(병합 직후 Actions 관측, 간헐 실패 시험 수정, 진단·조사 요지, 승인 대기 목록, 새 세션 인수인계)을 한곳에 모은다. 새 세션은 이 항목 → `docs/SESSION_START.md` §5·§6 → `HANDLER.md` §0 순서로 읽으면 현재 상태를 잡을 수 있다

### 오늘 병합된 PR (main, 순서대로)
| PR | 내용 | 비고 |
|----|------|------|
| #11 | Chance 분야 폴백·건너뜀 사유 기록·종료 정책(D-03 완화) | 발행 복구 1/4 |
| #14 | 보안 설정(키 파일 무시 규칙·새 구글 키 형식 탐지·`mask()` 공용 패턴·CODEOWNERS) | 발행 복구 4/4, D-30·D-31 |
| #15 | 워치독 보강(하루 단위 판정·글 파일 기준 STALE·사이트 배포 점검·담당자 지정, 하루 2회) | 발행 복구 3/4, D-28 해결 |
| #16 | Blogger 가시화(시크릿 없음·정지·상한 건너뜀을 숨기지 않음) + `blogger_macat` 정지 | 발행 복구 2/4, D-25·D-26·D-32 |
| #17 | Actions 워크플로 한글 이름 + `chance-fix-images.yml` 분리 + 검증기 WF-11 | 운영 접근성 |
| #18 | 실제 git을 쓰는 이슈 수정 시험의 간헐 실패 방지, 시험이 Actions 요약·출력 파일에 쓰지 못하게 막음 | 아래 '시험 안정화' |
| #19 | 이슈 수정 시스템 하드닝 | D-37~D-40 |
| #20 | Pages 배포 뒤 공개 사이트 반영 확인(`사이트 반영 확인` 잡) | D-41, 3차 독립 검증 |
| #21 | 확인 필요 모음(이슈 1개 + 실행 요약) | 아래 '확인 필요 모음' |
| #23 | 확인 필요 모음 독립 검증 권장 수정 12건(워크플로 이름은 파일에서 읽음·본문 재작성 억제·포크 PR 제외·첫 이슈 생성 알림 유실·오류 줄 규칙·호출 상한 하한·본문 한도·워치독 계약 시험·문구) | 재검증 차단 0건, 변이 187개 중 169 사망(행동 틈 0) |
| #24 | **Gemini 호출 기록 + 수동 실행 기본값·정지 스위치**(`[GEMINI]` 로그·요약 `Gemini 호출: N회`, 연습 실행은 가짜 AI 응답·`real_ai`, Blogger 수동 `dry_run` 기본 켜짐, 이슈 수정 `PIPELINE_PAUSE`, 이미지 교체 20건 상한) | 독립 검증 2명 × (1차 + 변경분 재검증) 모두 병합 가능, 필수 수정 0, D-50~D-54 |
| #25 | 운영자용 Actions 사용 가이드 v2(`docs/ACTIONS_GUIDE.md`, 시나리오 16개) | 사실 검증 2회(대장 269건 틀림 0, 변경분 57건 틀림 0) |

병합 순서는 같은 문서·워크플로를 건드리는 PR끼리 충돌을 줄이려는 것이었고, 각 PR은 별도 세션의 독립 검증(새 clone, 구현자 설명 미사용)을 1~3차 거쳤다. 병합은 모두 스쿼시, 병합한 브랜치는 지우지 않았다.

### 병합 직후 Actions 관측(끝난 것)
- **워치독**: 병합 직후 수동 실행에서 열려 있던 이슈 #9·#10이 "조건이 해소되어" 자동으로 닫히고 새 심각 건은 없었다(실데이터 재생의 예상대로).
- **Blogger**: 정기 실행이 "대상 0개"로 초록 종료하고 `::notice::`가 남는다(정지 상태가 숨지 않음). 게시 대상인데 게시 Secrets가 없으면 이제 글을 만들기 전에 종료 2.
- **이름 변경**: 새 한글 이름 9개 확인, 연습 실행 2종(Chance 글·이미지 교체) 정상.
- **Pages 확인(#20)**: 병합 커밋의 배포에서 `사이트 반영 확인` 잡이 6초에 통과 — 시도 1회·경과 0초, 응답 `X-Cache MISS`·`Age 0`, 공개 `posts.json`의 `Last-Modified`가 방금 배포 시각(CDN이 배포 때 새 파일을 가져옴). **글이 추가된 첫 배포(20:37 KST, `2026-10-25-EN/KR-203740`)에서도 시도 1회·경과 0초·HTTP 200·`MISS`·`Age 0`**이었다 — 3차 검증 N3-1(첫 요청이 정규 주소에 404를 심는 경우)은 이 관측에서는 일어나지 않았다(표본: 글이 추가된 배포 1회, D-41 후속 판단은 더 쌓인 뒤).
- **Chance 18시 슬롯(복구 PR #11의 첫 실제 폴백)**: 15:09 KST 이후 예약 실행이 5시간 넘게 없다가 **20:34 KST 예약 실행(3분 53초)이 18시 슬롯 글을 발행**했다 — 요약 `PUBLISHED`, `'사회·정책' 분야에 후보가 없어 '기술·미래' 분야로 대체`, 제목 "가상 섬에 남겨진 AI는 왜 농구를 시작했을까…"(출처 AI타임스), **`Gemini 호출: 1회(실패 0회)`**. 분야 표: 사회·정책 12건 받아 0 통과(UNTRUSTED 9·AGE 3), 경제·일 58/0(UNTRUSTED 30·AGE 26·HOST_MISMATCH 2), 일상·마음 0건, 문화·미디어 1/0, 과학·환경 43/0(UNTRUSTED 25·AGE 18), 기술·미래 583건 중 10 통과·후보 3. **비기술 분야는 여전히 후보 0**(대부분 신뢰 목록 밖 게시자·36시간 초과) — 출처 개편(승인 대기 2번)의 근거. 오늘 글은 9시 슬롯(10:13 KST)과 이 18시 슬롯, 모두 2편.
- **운영자 직접 변경**: 20:26 KST 운영자가 `pipeline/blogs.json`의 `defaults.mode`를 `draft`→`auto`로 직접 바꿨다(커밋 c68d565, 검사 통과). 두 블로그 모두 자기 `mode`를 명시하므로(`chance` auto, `blogger_macat` off) **현재 동작은 그대로**이고, `mode`를 쓰지 않은 새 블로그만 곧바로 auto로 시작한다. 의도(예: Blogger 자동 발행)는 확인 요청 중 — Blogger는 `blogger_macat`의 `mode`가 off이고 Secrets 미등록·영문 프로필 전이라 이 줄로는 켜지지 않는다.
- **확인 필요 모음(#21·#23)**: 연습 실행(24초, 이슈·코멘트 없음, 요약 정상) → 실제 실행(39초)이 이슈 **#22**를 담당자 소유자·라벨 `ops-inbox`와 함께 만들었고 이슈 목록 맨 위에 고정했다. 첫 화면에는 독립 검증이 예고한 소음(옛 워크플로 이름이 이력에 섞임, F1)이 그대로 보였고, **후속 수정(#23) 병합 뒤 실제 실행**에서 플랫폼 줄의 워크플로 이름이 사라지고 이슈 본문이 한 번 갱신된 뒤, 곧바로 한 번 더 실행하면 **"변경 없음(이슈를 쓰지 않았습니다)"**으로 끝났다(본문 재작성 억제 확인). 지금 "해야 할 일 0건·참고 3건"(Blogger 정지, GitHub 플랫폼 경고, Chance 현황: 마지막 글 18시 슬롯, 최근 24시간 2건).

### 시험 안정화(#18, 개별 항목 없음)
PR #17 병합 직후 main의 `저장소 규칙·테스트 자동 검사`가 한 번 빨갛게 끝났다(실제 git을 쓰는 이슈 수정 시험이 `TemporaryDirectory` 정리 중 `OSError: [Errno 39] Directory not empty` — git 백그라운드 gc와 정리의 경합, 3.10 잡). 시험 안의 git에 `-c gc.auto=0 -c maintenance.auto=false`를 붙이고 정리 오류를 무시(`ignore_cleanup_errors=True`)해 고쳤다. 같은 조사에서 시험이 Actions의 실제 `GITHUB_STEP_SUMMARY`에 쓰던 문제(검사 실행 요약에 가짜 "워치독 CRITICAL STALE"이 찍힘)를 찾아 `tests/_bootstrap.py`가 `GITHUB_STEP_SUMMARY`·`GITHUB_OUTPUT`·`GITHUB_ENV`·`GITHUB_PATH`를 지우게 했다.

### 진단·조사 요지 (원문은 `docs/analysis/`)
- **발행 진단**(`2026-10-25_publish-readiness.md`, 비평 20건 정오표 포함): Chance는 11개 창 중 2개에서만 글이 나왔고(기술 분야만, 최장 공백 약 92시간). 기술 외 분야는 검증된 후보가 0건 — 구글 뉴스 링크가 발행처 주소로 풀리지 않고, 한국어 일반 매체 직접 RSS가 없고, 신뢰 목록이 빈약하고, 36시간 제한이 있다. BBC·Guardian·Nature는 약관상 이 용도가 막혀 보이고(법률 자문 아님) MIT TR·BBC Technology(현재 기술 분야 출처)도 제한이 있어 결정이 필요하다. Blogger는 시드 32개·같은 뼈대의 글, 건강 금지 주제 규칙이 약하다(제목·본문·수동 주제에 적용 안 됨). 무료 한도: 프로젝트 단위로 공유, 모델별 숫자는 AI Studio에서만 보임, 429에서 같은 모델 재시도로 호출 낭비, `gemini-3.7-flash`는 3.8로 자동 전달돼 중복 호출, 점검용 수동 실행이 실제 호출을 씀. GitHub 예약 실행은 매시 17분 틱의 약 22%만 돈다(48시간에 12/48, 간격 2.7~5.7시간).
- **AI 검색 노출 조사**(`2026-10-25_ai-search-exposure.md`): 네이버는 AI 봇을 robots.txt로 막아 외부 AI 앱에 적게 보이고, 노출→애드센스 수익의 직접 근거는 없다(AI 요약이 붙으면 클릭이 줄어드는 자료). 권고는 ①②③ 열린 웹 + 글마다 "이 글만의 가치", ④ 반자동(초안 자동·발행은 사람), 측정은 Search Console·Bing·Clarity·월 1회 휴대폰 점검. 사이트 격차: 15편 모두 기술·생활 설명형·장소 글 0편, 내부 문서 19개가 사이트맵의 46%, 홈 글 목록이 JS 전용, 광고 코드는 홈에만·`ads.txt` 없음·방침 문구와 불일치, AdSense 심사 대기.

### 병합 줄에 있던 PR과 독립 검증 결과(마감 시점 상태는 `docs/SESSION_START.md` §5-2가 정본)
- **호출 기록 + 수동 실행 기본값·정지 스위치**(통합 브랜치 `ai/claude/quota-guard`, **PR #24로 병합됨**): 독립 검증 2명이 각각 **조건부 병합 가능, 필수 수정 0**이었고, 권고 17건(일 한도 `quotaId` 상한·정렬 F-01, 기록 실패가 성공 응답을 잃지 않게 F-02, 마스킹 순서·키 치환·`project_number` F-03~F-06, 정지 코멘트에 `연습 실행` 체크 해제 안내 V-04, 문서·낡은 안내·시험 공백)을 반영한 수정 커밋 `d6ec336`을 두 검증자가 변경분만 다시 검증해 **병합 가능**(호출 기록: 차분 2만+1.2만 시나리오 불일치 0·정기 실행 스냅샷 동일·변이 64개 중 60 탐지; 기본값: **정기 실행 불변 1,210가지 열거 위반 0**·변이 누적 148개 중 141 탐지, 생존 7은 낮은 시험 공백). Linux CI(Python 3.10·3.12)에서 새 bash 시험도 통과. **병합 직후 관측**: 입력 없이 수동 실행하면 30초에 초록, `AI 응답: 가짜(스텁)`·`Gemini 호출: 0회`·`Unsplash 남은 호출: 49회`·새 커밋 없음. **병합 뒤 처음 도는 정기 실행은 아직 관측 전**(키가 안 넘어가 `GEMINI_API_KEY 환경 변수가 없습니다` 빨강이면 즉시 `git revert`).
- **Blogger 초안함 업로드 + 인증 점검만 실행**(`ai/claude/blogger-draft-upload` → `ai/claude/blogger-auth-check`): 독립 검증 **둘 다 조건부 병합 가능**(정지·시크릿 없음인 지금은 병합해도 Blogger 동작 그대로, 모드×시크릿×입력×실패 지점 열거·퍼징 약 2.7만 회에서 이유 없는 초록 0·시크릿 노출 0·명령 위조 0, 변이 C 151개 중 137·D 176개 중 163 탐지). **시크릿 등록·`mode: draft` 전환 전에 풀어야 할 지적**을 구현자가 반영(`a1f9d54`·`0f24ecd`): V-01 `_find_recent`가 소문자 열거값을 써 실제 구글 라이브러리에서 중복 확인이 조용히 꺼짐(대소문자 구분 엄격 가짜로 재현), V-02 글 ID가 남은 `publish_failed`가 하루 상한에 안 세어져 같은 날 재실행마다 초안이 쌓임, V-03 `isDraft=true` 응답에 `url`이 없을 수 있음(공식 문서에 설명 없음, 초안은 id만으로 성공 처리), V-04 업로드 직후 이력 쓰기 실패 시 고아 초안, V-10 프로젝트 번호 노출, V-14 400/403 분류, 새 레지스트리 검증 `REG-1`(블로그 항목은 `mode`를 직접 적어야 함 — `defaults.mode`가 auto인 지금 새 블로그 사고 방지). 변이 122개 전부 탐지. **변경분 재검증(2차) 결과: 둘 다 병합 가능**(열거·퍼징 위반 0, 새 변이 86개 중 85 탐지, 전체 953·981개 통과). 호출 기록 통합 브랜치(#24)가 병합된 지금 통합 단계가 남았다: `pipeline/run.py` 3줄(`mask` import 제거, 옮겨진 주제 선정을 `with purpose(llm,"topic-expansion"):`로 감쌈, 성공 요약 앞 `lines += [f"- {line}" for line in ai_lines()]`), `blogger.yml`(`publish` choice 유지), `DEFECT_REGISTER`(D-49는 한 줄만), `tests/test_workflow_names.py` ALLOWED_REFS 합집합, `tests/test_manual_run_defaults.py` 4건(문구·`publish` 3택에 맞춤) — 코드 변경 없이 문구·시험만. 작은 후속: 파일만 쓰는 실행에서 이력 쓰기 실패 문구가 "올라갔을 수 있다"고 안내하는 점(N-3), REG-1 메시지("새 블로그는 off 로 시작")와 ARCHITECTURE 예시(`draft`) 통일(N-4), `docs/REQUEST_BRIEFING.md`의 `draft` 설명 4곳은 이 인수인계 PR의 v3에서 이미 고침.
- **Actions 가이드 v2**(`ai/claude/actions-guide-v2`, **PR #25로 병합됨**): 사실 검증 1차 — 대장 269건 중 **틀림 0**(맞음 258·근거부족 6·모호 5), 마커 변형 8종 검증기 오류 0, 병합 전 필수 M1~M7(일시정지 순서, 알림·보안 메뉴 이름, `ai/…` PR 병합 기준, Blogger 시크릿 단계 한정, 이슈 #22 사실, 마커 밖 문장)과 대장 밖 오류 8건을 반영. 2차(변경분 57개 주장) **틀림 0**, 낮음 6건과 호출 기록 수정에 맞춘 두 문장은 총괄이 반영. `quota` 마커는 걷어 현재 사실로 통합했고 **`blogger-draft`·`blogger-auth` 마커는 남아 있다** — Blogger 두 PR이 병합될 때 걷고 문장을 정리한다(검증자 목록: 3-12 시크릿 단계의 "있을 때만" 한정 문구 삭제, `defaults.mode` 문장을 "줄이 없으면 검증기(REG-1)가 오류로 막습니다"로 교체, `BLOGGER_API_SETUP.md` 날짜 중립 문장 정리, `draft_uploaded` 통합, 마지막 마커를 걷을 때 "먼저 읽기 3" 안내 삭제, 인증 점검만 실행의 "(정지 중에도 점검하는 예외)").

### 승인 대기(운영자 채팅 승인 필요, 아직 답 없음) — `docs/SESSION_START.md` §6 표가 정본
1 `gemini-3.7-flash` 제거(T3) · 2 Chance 출처 개편(T3) · 3 Blogger 건강 금지 강화(T1, 알림) · 4 초안함 API 업로드 방식 · 5 macat0722 영문 프로필(T3) · 6 모드는 draft까지(T3) · 7 사이트 정리 2건(T3 광고 표면) · 8 워치독 하루 2회 유지 · 9 크론 틱 추가와 오늘 18시 글 수동 발행 · 10 로컬 작업 문서를 공개 저장소에 보관해도 되는지. **9번의 배경**: 수동 실행은 `slot=None` 글이라 같은 날 예약 실행이 또 만들 수 있어(하루 3편 가능) 승인 없이 수동 발행하지 않았다. 오늘 18시 창은 예약 실행이 5시간 넘게 빠졌다가 20:34 KST에야 돌아 글이 나왔다(창이 18~23시라 이번에는 늦게라도 만들어졌지만, 창 안에 한 번도 안 돌면 그 창은 건너뛴다 — D-59).

### 오늘 반영 상태와 인수인계
- 새 세션 시작·마감 절차와 현재 상태는 `docs/SESSION_START.md`(신설)에, 모바일 Claude용 브리핑은 `docs/REQUEST_BRIEFING.md` v3에, 작업요청 처리 현황은 `인수인계/작업요청/README.md`에 있다. `HANDLER.md`·`AGENTS.md`는 SESSION_START를 가리킨다.
- 로컬에만 있는 운영자 문서(작업요청서 3종·계획서·진단 요약)는 저장소에 올리지 않았다(공개 저장소, 운영자 허락 대기 — 승인 대기 10번).

### 다음 AI에게 남기는 주의사항
1. 진행 중인 PR·브랜치와 순서는 `docs/SESSION_START.md` §5(열린 것은 Blogger 두 브랜치뿐, 통합 단계). 열린 브랜치를 병합할 때 충돌(특히 `pipeline/run.py`·`blogger.yml`·`docs/ARCHITECTURE.md`·`docs/DEFECT_REGISTER.md`·`tests/test_workflow_names.py`)은 **뒤에 병합하는 쪽이 자기 코드를 새 기반에 맞춰** 푼다.
2. 병합 직후에는 항상 Actions를 본다(문서에 쓴 관측 체크리스트 `docs/DEFECT_REGISTER.md` 하단). 특히 확인 필요 모음의 정기 실행 간격과 첫 @멘션 코멘트, 글이 추가된 배포의 `사이트 반영 확인` 시도 1(오늘 1회는 정상), Chance 슬롯 실행 요약의 분야 표.
3. **승인 없이 하지 않는 일**: 수동 실제 게시(하루 3편 가능), 모델·소스 목록 변경, 정지 블로그 켜기, 크론·호출 증가, 사이트 광고 표면, Secrets 등록, 로컬 문서의 공개 저장소 보관.
4. 새 결함 번호는 D-60부터(D-55~D-57은 Blogger 초안 업로드·인증 점검 브랜치가 병합될 때 들어오고, D-58·D-59는 이 항목과 같은 PR에서 등록).

---

## [2026-10-25] Claude – Pages 배포 후 공개 반영 확인 잡(verify)과 독립 검증 지적 반영 (발행 복구, PR-6)

**작업자**: Claude (구현 담당)  
**대상**: Chance_Blog  
**등급**: T2 (`pages.yml` 변경). 독립 검증 1차(별도 세션, 새 clone): 조건부 병합 가능 → 지적 F-01~F-12를 이 브랜치에서 반영했다. 2차(별도 세션): 조건부 병합 가능 → N-3(이름 한글화 병합 충돌·이름 네 곳)·N-1(CDN의 404 보관에 대한 재시도 설계)·N-2·N-4·N-6·N-7·N-8을 반영했다(N-5·N-9는 하지 않음). 3차(별도 세션, 2차 반영분 확인): 조건부 병합 가능 — 필수 수정은 없고, 권고 N3-1~N3-5는 병합 뒤 첫 배포 관측으로 판단하기로 했다(D-41)  
**목적**: Pages 배포 워크플로가 초록이어도 새 글이 공개 사이트에서 열린다는 보장은 없다. 배포 뒤에 새 글의 공개 주소가 열리는지 확인하고, 안 열리면 배포 실행을 빨갛게 해 워치독이 알리게 한다(운영자 승인 계획의 PR-6, D-41)

### 변경 사항
- **`pages.yml`**: `deploy` 뒤에 `verify` 잡(`사이트 반영 확인`, `needs: deploy`, `contents: read`, **timeout 15분**). checkout(`저장소 내려받기`)은 `persist-credentials: false`, 실행은 `python3 -u`, 배포 주소는 env로만 넘긴다(`run`에 직접 보간 없음). 잡·단계 이름은 이름 한글화 PR(#17, WF-11) 병합 뒤 한글로 붙였다(2차 N-3). 주석의 결함 번호는 D-37 → D-41이고, 주석은 새 재시도 설계(요청 모양을 바꾸고 대기를 늘림)를 설명한다
- **`scripts/verify_pages_deploy.py`**(표준 라이브러리만. 종료 0 반영 확인·건너뜀 / 1 반영 안 됨·검사 중단 / 2 설정 오류):
  - **확인할 글(F-01)**: 저장소 `_posts`의 가장 새 글 쌍 중 사이트에 올라올 것만. front matter의 `published: false`(`False`·`no`·`off`·`null`·빈 값·따옴표 친 값 포함)와 미래 `date`(Jekyll `future: false`)는 제외하고 그다음 새 글을 본다. 전부 제외되면 건너뜀(초록, 요약에 이유). front matter는 PyYAML 없이 줄 단위로 읽는다(`published`·`date`·`permalink`·`slug`만)
  - **주소(F-02)**: `_config.yml` `permalink`(`:year :month :day :title`만)와 파일명, 글 자신의 front matter로 계산한 공개 주소가 HTTP 200으로 열리는지 본다. 계산할 수 없으면 공개 `posts.json`의 `absoluteUrl`(같은 출처 https만)을 쓴다. `posts.json`은 보조 정보(같은 주소로 실렸는지, 다르면 경고)이며 낡았다는 이유로 실패시키지 않는다. 계산한 주소가 안 열려도 `posts.json`이 알려 준 주소가 열리면 그 주소로 통과시키고 경고를 남긴다(주소 계산이 틀렸을 때의 안전망 — 명세 밖 추가)
  - **재시도·마감(F-02c·F-05, 2차 N-1·N-6)**: `--deadline` 720초(기본)까지 확인한다. 대기는 `--interval` 10초에서 시작해 2배씩 늘어(10·20·40·80·160·160…) 기본값이면 시도는 0·10·30·70·150·310·470·630초 부근 8번이고, 다음 시도가 마감 뒤에 시작하게 되면 그만둔다(마지막 시도 뒤 약 90초는 보지 않는다). 마감 뒤에는 새 시도도 새 요청도 시작하지 않는다(첫 시도는 마감과 무관하게 끝까지). **시도마다 요청 모양을 바꾼다**(`SHAPES` 10가지): 정규 주소 → 끝에 `index.html` → `Accept-Encoding: gzip` → `deflate` → 첫·둘째 구간 뒤 `//` → 끝 `//` → `./` → `index.html`+gzip·deflate. 이유: 공개 CDN이 404도 보관해(아래 관측) 같은 주소·같은 모양의 재시도는 첫 요청이 남긴 404를 마감까지 계속 받는다. 요청 하나는 소켓 연산별 15초에 더해 전체 30초 상한(작업 스레드로 끊음)이고, 글 주소는 상태만 보므로 본문을 읽지 않는다
  - **오류(F-03)**: 연결·프로토콜·주소 형식 오류(`IncompleteRead`·`BadStatusLine`·`InvalidURL`·`UnicodeEncodeError` 등)는 예외가 아니라 상태 0으로 처리한다. 시도 안의 예상 못 한 예외는 그 시도의 문제로 기록하고 재시도, 검사 자체가 멈추면 `::error::`와 요약을 남기고 종료 1
  - **출력(F-04·F-06·F-09)**: `fold()`가 줄 머리 `::`를 `→ `로, `##[`를 `# [`로 막는다. 모든 로그 줄을 즉시 flush하고, 최종 요약은 한 번만 쓴다. 요약의 주소·이름은 코드 스팬이다. `_posts` 폴더가 없으면 종료 2(F-08)
  - **실패 요약(F-02d, 2차 N-2)**: 시도 기록(시도별 경과 초·요청 모양·상태), 마지막 응답의 상태·`X-Cache`·`Age`·`Last-Modified`와 해석. 해석은 `Age`를 이 검사의 경과 시간(+5초 여유)과 견준다: 이내면 '이 검사가 앞서 보낸 요청이 남긴 404'(캐시 때문에 늦은 것인지 아직 안 올라온 것인지 가를 수 없음), 더 크면 '검사 전부터 CDN이 들고 있던 응답', `MISS`·`Age` 0이면 '원본이 직접 준 404'. 첫 시도(정규 주소)가 404였다가 다른 모양으로 통과하면 독자에게는 정규 주소가 보관이 끝날 때까지 404일 수 있다는 경고를 남긴다
- **Jekyll 규칙은 소스를 읽어 맞췄다**(Jekyll 3.10.0·SafeYAML 소스. 실제 빌드가 쓰는 Jekyll 버전은 확인하지 못했다): `false`·`no`·`off`·`null`·빈 값은 대소문자와 무관하게 비공개, 따옴표 친 값은 문자열(공개), 시간대 없이 초까지 있는 `date`는 UTC, 날짜 자리표시자는 `Time.parse(...).localtime`(사이트 시간대), `:title`은 slugify(pretty), URL 정리는 `..`→`/`·`./` 삭제·연속 슬래시 접기. **실제 `_posts` 20건 중 공개 15건의 주소가 공개 `posts.json`의 `absoluteUrl`과 모두 일치**한다(그중 2건은 글 자신의 `permalink:` — 파일명만으로는 틀린다). 비공개 5건은 공개 목록에 없는 5건과 같다 키 모양(2차 N-4): `"published": false`·`'published': false`·`published : false`처럼 키를 따옴표로 감싸거나 콜론 앞에 공백을 둬도 같은 키로 읽는다(Jekyll도 그 글을 비공개로 본다). 알려진 차이(한계): 따옴표 친 `date: "… HH:MM:SS"`는 Jekyll이 `Time.parse`로 사이트 시간대(`ENV["TZ"]`)로 읽지만 이 스크립트는 따옴표 여부를 구별하지 않고 초까지 있는 시각을 UTC로 읽는다(`Asia/Seoul`이면 미래 판정이 9시간 어긋남. 이 저장소 글 중 `date:`가 있는 4건은 `+0900` 표기 형식이고 나머지는 `date:`가 없다). `:title`(slug)의 결합 문자(Mark) 등 일부 유니코드 범주는 Jekyll과 다를 수 있다(N-5, 고치지 않음 — 한글·영문 slug에는 영향이 없다)
- **테스트**: `tests/test_verify_pages_deploy.py`(요청·재시도·마감·요약·종료 코드·워크플로·요청 모양·CDN 모델 재현), `tests/test_verify_pages_select.py`(글 선정·주소 계산·실제 저장소 대조), `tests/verify_pages_helpers.py`(가상 시계·가짜 사이트·**가짜 CDN** — 캐시 키·404 보관을 검증자의 실측대로 흉내). 25개 → **218개**(1차 반영 뒤 163개 + 2차 55개). 가상 시계에는 잠든 횟수 상한(500)이 있어 마감 계산이 틀려도 끝없이 돌지 않고 바로 실패한다. 실제 시간을 쓰는 테스트는 요청 전체 상한 하나(0.05초 대기)뿐이다
- **문서**: ARCHITECTURE Deploy 행·§4-3, DEFECT_REGISTER D-41·관측 체크리스트, HANDLER §0(2차 검증 뒤 요청 모양·404 보관 약 18분·한계로 갱신)
- **실패 요약 문구**: 404도 CDN이 보관한다는 관측에 따라 해석 문구를 바꿨다(위 '실패 요약'). 판정 로직(HTTP 200)은 그대로다

### 검증 증거
- `python scripts/validate_repo.py`: 오류 0, 경고 2(LIQUID-1 인수인계 문서, EXPOSE-1 — main과 동일). `actionlint` 1.7.12: 저장소 워크플로 전체 0건. `pyflakes`: 새·변경 py 4개 0건. `vermin --target=3.10-`: 최소 3.7(3.10 호환)
- `python -m unittest discover -s tests`: **1051개 통과**(최신 main `5bf2fc9`를 병합한 상태: main 833개 + 이 PR의 새 테스트 218개. 병합 전 `c00eb4f` 기준으로는 848개). 새 테스트 두 모듈 218개는 **모든 소켓·DNS를 막은 상태**에서도 통과(네트워크 시도 0). Windows, Python 3.12
- **표적 변이**(스크래치 하네스, 변이본을 최소 복사본에 쓰고 원본 해시 복원 확인): 1차 반영 때 181개(검출 181/181)였고, 2차에서 코드가 바뀌어 맞지 않게 된 23개를 새 코드에 맞춰 다시 만들고 95개를 더해 **276개**를 돌렸다 — 요청 모양 24·지수 대기와 상수 11·요청 상한과 본문 생략 8·해석과 경고 14·시도 기록 12·front matter 키 모양 8·fold 지점 11(검증자의 생존 변이 X01~X11 대응)·워크플로 이름·버전 5·그 밖 2. 첫 실행은 **274 검출 / 2 생존**(해석의 Age 비교를 최댓값 대신 최솟값으로 바꾼 것, `X-Cache: HIT`의 대소문자 구분 — 둘 다 테스트 공백)이었고 테스트를 보강한 뒤 다시 전부 돌려 **276 검출 / 0 생존 / 미적용 0**(원본 해시 복원 확인)이다. 검증자가 살아남았다고 한 변이 중 fold 지점 7개(X01~X04·X06·X07·X11)·경고 줄(Y15)·로그 경과 표기(V16)·안전망 요청 토큰(P16)·checkout 버전(W14)은 대응 테스트를 추가해 검출을 확인했다
- **루프백 점검**(저장소 밖, 외부 접속 없음): 1차에서 검증자가 재현한 F-03 항목이 새 코드(요청을 작업 스레드로 감쌈)에서도 모두 예외 없이 상태 0으로 처리됨 — 잘린 chunked(`IncompleteRead`), 쓰레기 상태줄(`BadStatusLine`), 개행·공백 URL(`InvalidURL`), 비ASCII URL(`UnicodeEncodeError`), `posts.json`의 `path`가 리스트·깊은 중첩. 2차 확인: ① 에코 서버로 모양마다 실제 전송을 확인 — `//`·`./`·`index.html` 경로가 정규화 없이 그대로 가고 `Accept-Encoding`은 기본 `identity`, gzip·deflate 모양은 그 값이 감 ② 헤더를 1바이트씩 20초 동안 보내는 서버에 `total=3`을 주면 3.0초에 `TotalTimeout`(소켓 제한 15초는 걸리지 않음) ③ `limit=0`은 3MiB 본문을 읽지 않고 `limit=1000`은 1001바이트를 읽음 ④ 5초 뒤 공개되는 가짜 사이트를 마감 20초·첫 대기 2초로 돌리면 3번째 시도(6초, `Accept-Encoding: gzip`)에서 통과하고 시도 기록·경고가 요약에 남음, 계속 404면 마감 안에서 종료 1
- **가상 시계 최악 시간**(마감 720초·첫 대기 10초·요청 상한 30초, 2차에서 다시 계산): 정상 실패(404, 0.4초/요청) 끝 639.6초(8번째 시도가 638.4초에 시작, 다음은 639.6 + 160 ≥ 720이라 시작하지 않음), 모든 요청이 상한 30초까지 걸려 시간초과 끝 600.0초, 같은 시각 글 12건(상한 10건)이 모두 시간초과여도 끝 720.0초(마지막 요청 시작 690초), 14초씩 느린 응답 끝 562.0초. 최악 공식: 마감 720초 + 마지막 요청 1건과 성공 뒤 목록 읽기 1건(각 30초) + 준비 시간 120초 = 900초 = 잡 제한 900초(테스트는 `<=`라 통과하지만 여유가 0이다 — 실제 준비 시간은 120초보다 훨씬 짧다)
- **진행 로그 즉시 출력**: 파이프 stdout에서 시도 줄이 2초 간격으로 도착(플래그 없음 1.5/3.5/5.6초, `python -u` 0.6/2.6/4.7초 — 옛 코드는 종료 때 한꺼번에 나왔다)
- **실제 저장소 + 공개 사이트 사본**으로 `verify()` 전 과정: 그대로는 1회 통과, 가장 새 쌍을 `published: false`로 바꾸면 그다음 쌍(2026-10-21)으로 통과, 전부 비공개면 건너뜀 (2차 변경 뒤 다시 돌려 같은 결과)
- **실제 공개 사이트 관측**(읽기 전용 GET, 저장소·사이트는 건드리지 않음): ① 1차 때: 새 스크립트를 한 번 돌려 가장 새 쌍(2026-10-25)이 HTTP 200으로 열리고(`Age` 252·281, `Last-Modified` 06:35:46 GMT) `posts.json`에 같은 주소로 실린 것을 확인했다(종료 0). 사이트에 없는 글을 가정하면 404(`Age 0`)와 종료 1이었다. 공개 `posts.json`의 `Last-Modified`는 배포 때 새 빌드 시각으로 바뀌었다(관측: 01:13:51 → 06:35:46 GMT). ② **404도 CDN이 보관한다**: 404 응답에는 `Cache-Control`이 없었고, 같은 주소가 쿼리를 바꿔도 `X-Cache: HIT`에 계속 늘어나는 `Age`로 돌아왔다. 보관 시간은 **최대 약 18분**이다(2차 독립 검증 1회 측정: `Age` 963~1078초까지 HIT, 약 1114초에 MISS). 1차 때 내 관측은 한 객체가 마지막 표본인 `Age` 497초까지 HIT였고 나머지 둘은 136~266초에 새 객체로 바뀌어 차이가 있다 — **보관 시간은 불확실**하다(그래서 마감을 늘려 기다리는 설계를 버리고 시도마다 요청 모양을 바꾼다). ③ 2차(2026-10-25 08:49 UTC): 기존 글 한 건(`2026/10/19/EN-103939/`)에 10가지 모양을 한 번씩 요청해 **모두 HTTP 200·`X-Cache: MISS`·`Age 0`**(gzip 모양은 `Content-Encoding: gzip`), 없는 주소(2099년)에는 10가지 모두 **404·MISS**(어떤 모양도 없는 글을 200으로 만들지 않음), 같은 모양을 24~29초 뒤 다시 요청하면 404 **`HIT`·`Age` 23~29**(같은 키는 보관된 404를 돌려줌). 새 스크립트를 실제 저장소·실제 사이트로 돌리면 시도 1(정규 주소)에서 가장 새 쌍이 200으로 열리고 종료 0이었다(요약에 `X-Cache`·`Age`가 보임)
- **독립 검증 결과 요지**(1차, 2026-10-25, `fceb7b7`): 조건부 병합 가능. 지적 F-01(필수: 가장 새 쌍이 `published: false`면 정상 사이트인데 빨강)·F-02(쿼리·no-cache로 CDN을 못 피함: `max-age=600`, X-Cache HIT)·F-03(예외가 트레이스백으로 종료)·F-04(`::` 보호 무효)·F-05(전체 마감 없음, 최악 874~2070초)·F-06(파이프 버퍼링)·F-07(워치독 문구·취소된 실행)·F-08(`_posts` 없으면 fail-open)·F-09(다른 출처 주소)·F-10(변이 106개 중 36개 생존)·F-11(문구)·F-12(`persist-credentials`). F-07을 뺀 11건을 이 브랜치에서 고쳤다
- **독립 검증 결과 요지**(2차, 2026-10-25): 조건부 병합 가능. 병합 필수 N-3(main `c00eb4f`의 PR #17과 충돌 3곳, `verify` 잡·단계·점검표·요약 문구의 옛 영문 이름 네 곳) → 병합하고 고쳤다. N-1(검증자가 이 사이트의 CDN이 없는 주소의 404를 약 18분 보관하고 쿼리·`no-cache`·`Pragma`를 무시함을 측정 → 첫 요청이 404를 받으면 30초 간격 재시도가 같은 객체를 읽어 마감에 빨강) → 요청 모양 회전 + 지수 대기로 고쳤다. N-2(해석이 늘 '캐시 지연')·N-4(`published : false` 등 키 모양)·N-6(본문 읽기·요청 전체 상한)·N-7(fold 지점 등 테스트 공백)·N-8(문서의 404 보관 수치) 반영. 하지 않은 것: N-5(slug의 Mark/Nl 정렬 — D-41·모듈 설명에 한계로만 기록), N-9(총괄 지시로 제외)
- **독립 검증 결과 요지**(3차, 2026-10-25, `c2aa5f4`, 새 clone, 구현자 설명 미사용): **조건부 병합 가능**. main `5bf2fc9`가 브랜치의 조상이라 병합 충돌이 없고, 전체 1051개가 소켓을 막은 상태에서 통과(네트워크 시도 0), validate 오류 0·경고 2(LIQUID-1, EXPOSE-1), actionlint·pyflakes 0건, vermin 최소 3.7. **2차 지적 해소 확인**: N-1 — 10가지 요청 모양이 없는 주소에서 10/10이 서로 다른 캐시 키(첫 요청 404·MISS, 같은 모양 재요청 HIT)이고 존재하는 글에서 10/10이 HTTP 200이며, 실제 `verify()`를 검증자의 CDN 모델에 돌리면 글이 -10·0·5·20·40·100·300·400·600초에 열릴 때 시도 1·1·2·3·4·5·6·7·8회에 통과하고 900초에 열리면 빨강(구현자 표와 일치). N-6 — 요청 전체 30초 상한·daemon 스레드·작업 스레드가 소켓에 막힌 채여도 프로세스가 1.4초에 종료, 글 주소는 `limit 0`이라 헤더만 읽음. N-4 — `published : false`·`"published": false`·`'published': false` 3가지가 비공개로 읽힘(Jekyll과 일치). N-3 — 잡·단계 이름 한글(WF-11 경고 없음). **최악 시간**: 가상 시계 800가지(글 1~10건 × 요청 지연 0.4~30초 × `posts.json` 지연 × 열리는 시각 × 안전망 유무)에서 최대 끝 시각 770초, 우리 공식 900초는 상한이다 — 준비 시간이 130초를 넘지 않는 한 요약을 쓰기 전에 잡이 죽지 않으므로 `timeout-minutes` 15분을 유지한다. **독립 변이 97개 중 94개 검출, 생존 3**(작업 스레드 `daemon=False`, 첫 시도 404 경고를 '시도 2'로 바꿈, 글 두 건 중 한 건만 404일 때의 `any`→`all`). **새 지적**: N3-1(중간, 병합 전 권고) 첫 시도가 항상 정규 주소를 먼저 요청해 전파가 늦은 배포 직후라면 그 요청이 독자용 주소에 404를 심어 최대 약 18분 독자가 404를 볼 수 있다(요약 경고가 이를 인정함) — 제안: 독자가 안 쓰는 모양(`index.html`·`//`·`./`)을 먼저 보내고 정규 주소(와 gzip·deflate)는 그것이 200을 받은 뒤에 요청. N3-2 생존 변이 3개의 테스트 공백. N3-3 작은 `--interval`(5 이하)이나 쓸 수 있는 모양이 적은 주소(짧은 경로 8가지, `.html` permalink 6가지)는 기본 창 안에서 모양이 한 바퀴를 넘어 허용 지연이 줄고(interval 5에서 열리는 시각 600초가 빨강), 모듈 설명의 "8번째 시도 다음 처음 모양으로 돌아간다"는 모양 10가지·시도 8회와 맞지 않는다. N3-4 정규 주소를 못 연 채 다른 모양으로 통과해도 요약 머리 줄이 '새 글 주소가 열림(HTTP 200)'이라 쓴다(경고는 뒤에 있음). N3-5 시험의 최악 공식이 상한이라 시험상 여유가 0.
- **총괄 판단(3차 이후)**: N3-1~N3-5는 **이번 병합 전에 고치지 않는다.** 필수가 아니고, 신규 글 배포 직후 첫 요청이 실제로 404인 빈도를 아직 모르며(요청 모양 순서를 바꾸면 이 PR의 테스트 218개와 요약 문구가 함께 바뀌어 재검증이 한 번 더 필요하다), 오늘 밤 병합 줄이 길다. 병합 뒤 글이 추가된 첫 배포의 시도 기록(시도 1이 404였는지, `X-Cache`·`Age`)이 근거다 — 늘 시도 1에서 열리면 N3-1은 실제로 일어나지 않는 것이고, 404였다면 N3-1·N3-4를 고치는 후속 PR을 낸다. 이 판단은 D-41 항목의 "3차 잔여"에 적었다
- **실행하지 못한 것(실행 필요)**: 새 `verify` 잡의 실제 Actions 실행(주소 주입·`python3 -u`·요약 렌더링·새 이름), 실제 사이트의 **배포 직후** 동작(새 글 주소의 첫 응답이 404인지, 그렇다면 몇 번째 시도·어느 요청 모양에서 열리는지, `Age`·`Last-Modified`, 배포 때 CDN이 비워지는지 — 요청 모양 회전은 가짜 CDN 모델과 기존 글에 대한 실측으로만 확인했다), 로컬 Python 3.10 실행(저장소 규칙·테스트 자동 검사 CI의 3.10·3.12가 대신). 이 수정에 대한 독립 재검증은 3차까지 끝났다(위)

### 다음 AI에게 남기는 주의사항
1. **병합 뒤 글이 추가된 첫 배포에서 `verify` 잡(`사이트 반영 확인`)의 요약을 읽고 기록한다**: '시도 기록'(시도별 경과 초·요청 모양·상태)과 `X-Cache`·`Age`·`Last-Modified`(새 글 주소 응답과 '참고' 줄의 `posts.json`, `docs/DEFECT_REGISTER.md` 하단 체크리스트). 핵심은 시도 1(정규 주소)이 404였는지와 몇 번째 시도·어느 모양에서 열렸는지다. 늘 시도 1에서 열리면 CDN 404 보관 문제는 실제로 일어나지 않은 것이고, 404였다면 그 응답의 `X-Cache`·`Age`로 배포 직후 원본이 늦은 것인지 가려 첫 요청 전 대기(20~30초)를 둘지 정한다(이번에는 근거가 없어 넣지 않았다). `posts.json`은 배포 전부터 있던 파일이라 `Last-Modified`가 이번 빌드 시각이고 `Age`가 작으면 배포 때 CDN이 새 파일을 가져온 것이고, 옛 시각이면 캐시가 남은 것이다
2. 이 확인의 주소 계산은 `_config.yml`의 `permalink`가 `/posts/:year/:month/:day/:title/` 같은 단순 패턴일 때만 맞다. permalink를 바꾸면(광고 표면 T3) `tests/test_verify_pages_select.py`의 `PUBLIC_SNAPSHOT`(공개 사이트 사본)을 같이 고친다 — `RealRepositoryTest`가 실패해 알려 준다. 계산할 수 없는 패턴이면 `posts.json` 주소로 대신하고, 계산이 틀리면 요약에 '주소 계산 규칙 점검 필요' 경고가 남는다
3. `published: false`·미래 날짜 글은 확인 대상이 아니다. 새 비공개 방식(`_config.yml`의 `exclude`·`defaults` 등)을 쓰면 이 스크립트의 제외 규칙도 같이 맞춘다. 따옴표 친 `"false"`는 Jekyll이 공개로 보지만 이 확인은 보수적으로 비공개로 취급한다(다음 글을 본다)
4. 이 확인은 **가장 새 글의 공개 여부만** 본다: 글을 추가하지 않은 커밋(이미지 교체·기존 글 수정)의 반영 실패는 이미 공개 중인 최신 글 때문에 통과하고, Jekyll 빌드 실패(D-24형)는 `build` 단계가 먼저 빨강이라 `verify`는 건너뛰어진다(이 잡이 새로 잡는 것이 아님)
5. **404도 CDN이 보관한다**(위 관측): 최대 약 18분(1회 측정, 불확실). 새 글 주소를 배포가 퍼지기 전에 한 번 조회하면 — 이 검사의 첫 요청 포함 — 그 404가 같은 주소·같은 모양의 요청에 계속 돌아오고 쿼리·`no-cache`로는 피하지 못한다. 그래서 이 검사는 같은 모양을 되풀이하지 않고 시도마다 요청 모양(`SHAPES`)을 바꾼다. 모양은 실제 사이트에서 200·MISS(새 캐시 객체)로 확인된 것만 넣었다 — 새 모양을 추가할 때는 기존 글과 없는 주소 양쪽에서 확인한다(없는 글을 200으로 만들면 안 된다). 마감을 늘려 기다리는 방식으로 되돌리지 않는다
6. 요청 하나는 소켓 연산별 15초에 더해 전체 30초가 상한이다(작업 스레드로 끊고 버린다). 마감은 요청 '사이'에서만 확인하고 잡 제한 15분이 최후의 안전망이다(최악: 마감 720 + 요청 2건 60 + 준비 120 = 900초로 여유가 0). 새 테스트의 시계는 가상이다(실제 0.05초를 기다리는 요청 상한 테스트 하나는 예외) — 실제로 12분을 기다리는 테스트를 만들지 않는다. 가상 시계에는 잠든 횟수 상한이 있어 마감 계산이 틀리면 멈추지 않고 바로 실패한다

### 남은 이슈 / 확인할 점
- **F-07(워치독 PR의 몫, 이 PR은 코드를 고치지 않았다 — main에 D-44로 등록됨)**: 워치독이 verify 실패를 'D-24형 빌드 실패' 문구로 설명하고(`PAGES_NOT_DEPLOYED`·`PAGES_FAILED`), 동시 실행(`cancel-in-progress`)에 취소된 실행 — 글은 공개 중인데 다음 실행이 build에서 실패하면 치명 경보, 취소만 남으면 치명 경보 — 를 구분하지 못한다(검증자의 재현). D-41 항목에도 적었다
- 병합 메모: main(`0f509d2`: 보안·워치독·Blogger 가시화 병합 뒤)·main(`c00eb4f`: 워크플로 이름 한글화 PR #17 병합 뒤)·main(`5bf2fc9`: 이슈 수정 하드닝 #19·간헐 실패 방지 #18 병합 뒤)을 이 브랜치에 차례로 병합했다. 충돌(WORKLOG·DEFECT_REGISTER·ARCHITECTURE·HANDLER)은 두 쪽을 모두 살려 풀었다(ARCHITECTURE는 main의 '4-2 워치독 규칙'이 먼저라 이 PR의 절을 4-3으로 옮김, 이 PR 문서·코드의 옛 영문 워크플로 이름은 새 이름으로 바꿈)
- 판단이 필요한 설계: ① 계산한 주소가 안 열려도 `posts.json` 주소가 열리면 통과(경고)하는 안전망 ② 같은 시각 글이 10건을 넘으면 앞의 10건만 확인 ③ 시간대는 `Asia/Seoul`·UTC만 알고 나머지는 UTC로 본다 ④ 마감 720초와 첫 대기 10초·2배·최대 160초, 시도마다 요청 모양 바꾸기 ⑤ 첫 요청 전 대기를 두지 않음(배포 직후 원본 지연을 실측하지 못해 추측으로 넣지 않음) ⑥ 마지막 시도(기본값 약 630초) 뒤 약 90초는 보지 않음
- 하지 않은 것(2차): N-5(slug의 Mark/Nl 정렬)·N-9, 첫 요청 전 대기, 따옴표 친 `date:` 시각 문자열의 시간대(Jekyll은 사이트 시간대, 이 스크립트는 UTC — 한계로 기록)
- **3차 잔여 N3-1~N3-5**: 위 '총괄 판단'과 `docs/DEFECT_REGISTER.md` D-41의 "3차 잔여". 병합 뒤 첫 배포를 관측한 뒤 판단한다. 후속 PR을 낸다면 순서는 N3-1(비정규 모양 먼저)·N3-4(요약 머리 줄)가 한 묶음이고, 같은 PR에서 N3-2 테스트 3개와 N3-3 문구를 함께 고친다(`timeout-minutes` 20은 N3-5, 비용 없음)

---

## [2026-10-25] Claude – 이슈 수정 시스템 하드닝: 재처리 방지·이미지 주소 엄격 검증·로그 명령 주입 차단·외부 AI 전송 전 점검·줄 끝 검사·제목 변경 PR 통과 (운영자 승인 항목 5·6·8~11, 총괄)

**작업자**: Claude (총괄 역할)  
**대상**: 공통 (이슈 기반 수정 시스템 `pipeline/edits/*`, `issue-edit.yml`)  
**등급**: T2 (워크플로·보안 경계). 독립 검증은 별도 세션이 새 clone에서 두 번 수행(아래)  
**목적**: 이슈 수정 시스템의 첫 기준선 시험(PR #13)과 코드 검토에서 나온 구멍을 닫는다 — 같은 이슈를 다시 돌리면 중복 PR이 생기는 문제, 이미지 주소·로그를 통한 명령 주입, 공개 이슈 본문의 비밀이 외부 AI로 나가는 경로, 줄 끝(LF/CRLF) 변경, 제목만 바꾸는 PR이 Guardrails에서 빨강이 되는 문제(D-38·D-40)

### 변경 사항
- **재처리 방지(항목 5)**: `issue-edit.yml` 첫 단계(체크아웃 전)에서 이슈 번호를 `^[1-9][0-9]{0,8}$`로 검사(앞자리 0은 브랜치 패턴을 우회하므로 거부), `git ls-remote`로 `issue-edit/<번호>-*` 브랜치와 표식 라벨 `issue-edit-done`을 보고 이미 처리했으면 코멘트만 남기고 새 브랜치·PR을 만들지 않는다(`status=duplicate`; 연습 실행은 예외, 목록을 못 읽으면 fail closed)
- **이미지 주소 엄격 검증(항목 6, D-38)**: `checks.py` `verify_image_change`·`image_url_problem` — `https://images.unsplash.com/photo-…` 형식만 통과. 러너(생성 직후)·PR 범위 검사·이미지 수정 연산이 같은 함수를 쓴다. 이미지 없던 글에 이미지만 추가하는 정상 PR은 PASS
- **로그·공개 코멘트 정책(항목 8, D-39)**: 새 `pipeline/edits/safety.py` — 이슈 처리 단계의 모든 로그 줄이 `[issue-edit] issue=#N author=@login(권한)`으로 시작하고, 줄 머리 `::`·어디서든 `##[`는 무력화, 비밀은 `***`. 연습 실행 출력은 무작위 토큰 `::stop-commands::`로 감싼다. AI 실패 원인은 러너 로그에만(마스킹·300자), 공개 코멘트의 AI·요청 유래 텍스트는 코드 스팬, PR 본문 diff는 틸드 펜스. 이미지 선택기가 `generator.py`에서 직접 찍던 줄은 호출 동안 stdout을 가두고 알려진 줄만 요약(검색어·후보 주소는 로그에 내지 않음). 예기치 못한 예외는 `main`이 종류만 담은 오류 결과(종료 1)로 처리
- **외부 AI 전송 전 점검(항목 9)**: 요청·변경 전·페이지 원문·이미지 설명·제목·태그에서 키·토큰 모양, 주민등록번호 모양, 카드번호 모양(13~19자리 연속 또는 흔한 묶음 + 카드사 접두사 + Luhn, 같은 숫자 반복 제외)을 AI·Unsplash 호출 **전에** 찾아, 있으면 호출하지 않고 일반 거부(값은 되풀이하지 않음). 프롬프트 구분자는 더 지울 것이 없을 때까지 제거. 이메일·전화는 허용
- **줄 끝(항목 10)**: PR 범위 검사가 LF/CRLF 유형 변경·혼합을 FAIL로, 러너는 혼합 줄 끝 파일을 거부(종료 2)
- **명세(항목 11)**: `edit-spec.yml`의 `comment_on_reject` 삭제, 지원하지 않는 `output` 키는 SPEC-1 오류
- **제목 변경 PR(D-40)**: `pages.check_registry`가 `pages.json`의 제목 차이만 보지 않는다(페이지 추가·삭제·이동·id·url·서식 손상은 계속 잡음). 병합 뒤 Sync Issue Form이 원문 기준으로 되돌린다
- **문서**: ISSUE_EDITS, DEFECT_REGISTER(D-23 정정, D-37~D-40 신규·정정, D-45·D-46 기록, 관측 체크리스트)

### 검증 증거
- **L0~L1**: validate_repo 오류 0·경고 2(LIQUID-1, EXPOSE-1 — main과 동일), actionlint 0건(로컬에 shellcheck 없음 — CI), pyflakes 신규 0, vermin 3.10 호환, 보이지 않는 문자 소스 0건. main(0f509d2)과 합친 트리 전체 833개 통과(통합 시점)
- **1차 독립 검증**(971b90b): 조건부 병합 가능. 실제 사례(PR #13: 제목만 바꾼 PR)는 main 코드에서 실패하고 이 브랜치에서 통과함을 직접 재현. 번호 검사 스크립트를 YAML에서 그대로 뽑아 bash로 40입력 실행(불일치 0), `ls-remote` 패턴을 실제 git·실제 공개 저장소로 확인. 변이 43개 중 19개 탐지, 24개 생존(워크플로 보안 필드 고정 테스트 부재 등). 지적 F-1~F-14: 높음 1(main 병합 뒤 docstring 소비처 목록 테스트 실패)·중간 3(이미지 선택기 직접 출력이 로그 정책 우회, 카드번호 모양 오탐, 워크플로 불변식 테스트 부재)·낮음~정보 10
- **수정 반영**(커밋 e2e1b8a~24cc727, main 병합 2회): F-1 docstring 목록, F-2 이미지 선택기 stdout 가둠, F-3 카드번호 탐지 재설계(probe 거짓 음성 16→6, 거짓 양성 3→1, 숫자 목록 오탐 최대 99%→0%), F-4 워크플로 YAML 불변식 테스트 11개, F-5 구분자 반복 제거, F-6 catch-all과 `urlsplit` ValueError 방어, F-7 코드 스팬 자르기, F-8 diff 틸드 펜스, F-9 주민번호 예외 좁힘, F-12·F-14 주석, F-13 보이지 않는 문자 이스케이프(전 코드 포인트 비교 차이 0). F-10(이미지 URL 형식 고정)·F-11(제목 불일치 신호 없음)은 D-45·D-46 기록만. 변이: 검증자 정의 43개 + 구현자 92개, 최종 생존 0
- **2차 독립 검증**(24cc727): **조건부 병합 가능** — 1차 지적 F-1~F-14 전부 실제로 반영됐음을 PoC·퍼징·변이로 확인(전체 782개가 CRLF 트리와 LF 전용 clone·소켓 전부 차단 상태에서 통과, 새 코드 위주 변이 133개 중 116개 탐지·생존 17은 테스트 공백이거나 동등, 1차 생존 24개는 모두 탐지, `targets.match_post` 새·옛 구현 60,502 입력 차분에서 정상 판정 변화 0). 조건은 그사이 main에 이름 한글화(#17)가 들어와 옛 영문 이름 약 27줄을 바꾸는 것이었고 병합 후 반영됨. 비차단 권고 N-1(Amex·Diners 4자리 표기 미탐)·N-2(구분자 제거의 이차 시간)·N-3(stderr 미가둠)·N-8(catch-all이 단언·건너뛰기 예외까지 삼킴)·N-5·테스트 공백 S10·S12·X11 등은 반영, N-4(주민번호 예외 축소의 새 오탐 — 의도한 맞교환)·N-6·N-7·N-11은 문서만
- **수정 반영**(커밋 9363d4c·3330961·20fc478, main c00eb4f·bb52422 병합): `_CARD_SHAPES`에 (4,4,4,3)·(4,4,4,2) 추가, `strip_delimiters` 닫는 쪽에 앞 앵커를 달아 선형 시간(`"A"*30000` 8.6초 → 1.25ms)·반복 상한 8회·상한 뒤 남은 구분자는 `‹‹‹`·`›››`로 통째 치환, 이미지 선택기의 stdout과 stderr를 함께 가둠, catch-all은 `AssertionError`와 `unittest.case` 예외를 다시 던지고(맞교환 가드: `pipeline/edits/*.py`에 assert 문 없음을 AST로 검사) 러너 로그에만 터진 곳 `파일:줄 함수`(가장 안쪽 4프레임, 예외 문구 제외) 기록. 통합 시점 전체 833개 통과(+14), 변이 163건(신규 39 + 기존 85 + 검증자 정의 39 중 적용 가능분) 생존 0
- **실행하지 못한 것**: 실제 Linux 러너의 Python 3.10(Guardrails CI의 3.10·3.12가 대신), 실제 Actions 실행(이미지 변경 이슈의 러너 로그 첫 줄이 전부 `issue=#N`인지, `ls-remote`·라벨 권한, `::stop-commands::` 동작), shellcheck

### 다음 AI에게 남기는 주의사항
1. **병합 뒤 Actions 관측**(`docs/DEFECT_REGISTER.md` 관측 체크리스트): 번호 형식 검사(`abc`·`012` 즉시 실패), 시험 이슈 연습 실행의 로그 줄 머리, 시험 이슈를 한 번 처리한 뒤 같은 번호로 다시 돌리면 "이미 처리한 이슈입니다" 코멘트만, 이미지 PR의 범위 검사, 제목만 바꾸는 PR의 Guardrails 초록. 이슈 #12는 브랜치 `issue-edit/12-categories-r1`이 남아 있어 같은 번호를 다시 돌리면 중복으로 막힌다(의도) — 시험은 새 이슈로
2. 이슈 수정 시스템의 3-job 분리(권한 최소화, 항목 1)는 아직 안 했다. `IssueEditWorkflowSecurityTest`가 지금의 단일 job 구조를 고정하므로 분리하면 테스트를 함께 갱신한다. 쓰기 토큰 노출(D-23)이 그 몫
3. 비밀·번호 탐지는 우발적 붙여넣기용 보조 장치다(점·슬래시·밑줄 구분 카드, 줄바꿈 구분 카드, 5-5-5 묶음, 0·1·20·21·28·29로 시작하는 15~19자리는 놓침, 13자리 ms 시각값은 주민번호 모양과 구분 못 해 거부). 이미지 요약 패턴은 `generator.py` 출력 문구에 결합돼 있어 문구가 바뀌면 동기화 테스트가 알린다
4. 예기치 못한 예외의 종료 코드는 1(인프라)이다 — 워크플로의 edit 단계는 빨강이 되지만 `always()` 코멘트 단계가 오류 코멘트를 남긴다. 2(설정 오류)로 바꿀지는 후속 판단

### 남은 이슈 / 확인할 점
- D-45(이미지 URL 형식이 `/photo-` 고정이라 `uploads/`·`plus.unsplash.com` 후보가 첫 선택이면 재시도 없이 거부), D-46(제목 불일치 신호가 PR·main push 어디서도 없음 — Sync 뒤 `strict_titles=True` 확인 단계 추가), D-23(쓰기 토큰 노출, 3-job 분리 몫)

---

## [2026-10-25] Claude – Actions 워크플로 이름 한글화·Chance 이미지 교체 워크플로 분리 (운영 접근성)

**작업자**: Claude (구현 담당)  
**대상**: 공통 (Chance_Blog 워크플로 분리 포함)  
**등급**: T2 (워크플로·검증기 변경). 독립 검증은 별도 세션이 새 clone에서 수행했다(병합 가능, 조건 3개는 절차 문제 — 아래 '독립 검증 반영')  
**목적**: 운영자가 Actions 탭 이름만 보고 "자동인가 수동인가, 무엇을 하는가"를 짐작할 수 있게 한다(운영자 요청). 한 워크플로에 묶여 있던 '글 자동 작성·게시'와 '기존 글 이미지 교체'를 둘로 나눈다

### 변경 사항
- **이름(`name`)**: 워크플로 8개를 한글로. 옛 이름 → 새 이름 · 파일 · 하는 일 · 자동/수동 표는 `docs/ARCHITECTURE.md` §2-1과 `docs/REQUEST_BRIEFING.md`(기준일 2026-10-25). 파일 이름·job 키·트리거·권한·env·`run:` 본문은 그대로다(예외 하나: `blogger.yml` plan 단계가 대상 0개일 때 쓰는 요약 제목 `### Blogger Generate` → `### Blogger 글 자동 작성`)
- **실행 제목(`run-name`)**: `chanceblog`(정기/수동/연습), `chance-fix-images`(연습/실제 교체), `blogger`(정기/수동 3종), `watchdog`(정기/수동), `issue-edit`(이슈 번호 + 자동/수동/연습). 이벤트 종류·이슈 번호·불리언만 참조하고 이슈·PR 제목·자유 입력 같은 외부 문자열은 넣지 않는다. `pages`·`guardrails`·`pr-scope-check`·`sync-issue-form`은 기본 제목(커밋 메시지·PR 제목)이 더 알려 줘서 그대로 뒀다
- **job·단계·입력 설명**: job `name`을 한글로(`글 작성·게시`, `대상 블로그 계획`, `글 생성 (블로그 key)`, `사이트 빌드`·`사이트 게시`, `검사 (Python 3.10/3.12)`, `발행 상태 점검`, `수정안 만들기`, `이슈 요청 범위 확인`, `목록 동기화`). `pages.yml`의 영어 단계 이름 5곳과 입력 `description`을 한글로(`DRY_RUN` → `연습 실행`). 이름 없는 `uses:` 단계(checkout·setup-python)는 그대로(진행 중인 다른 PR과 충돌을 줄이려고 이름·run-name·job name·입력 설명 줄만 건드림)
- **분리**: 새 `chance-fix-images.yml`(수동 전용, 입력 `dry_run` 기본 true, `FIX_IMAGES: '1'`). 권한·concurrency 그룹 `chanceblog`(글 작성 실행과 동시에 돌지 않음)·타임아웃 20분·env(`DRY_RUN` 입력 연동, `PIPELINE_PAUSE`, 시크릿)·커밋·Pages 배포 요청·요약 기록은 `chanceblog.yml`과 같은 내용을 복사. `chanceblog.yml`에서는 `fix_images` 입력과 `FIX_IMAGES` env 줄만 제거(`generator.py`는 손대지 않음). 이제 이미지 교체 실행이 `chanceblog.yml` 실행 기록에 섞이지 않는다(워치독의 연속 실패 판단은 파일 이름 기준이라 영향 없음)
- **검증기 WF-11**(`scripts/validate_repo.py` `check_workflow_names`): 워크플로 `name`에 한글이 없으면 오류, job `name`이 없거나 한글이 없으면 경고. 규칙 W10(`docs/ENGINEERING_GUIDE.md`), 매핑표(`docs/SECURITY_GUARDRAILS.md` §6)
- **테스트**: `tests/test_validate_repo.py`에 WF-11 10개(영문 이름 오류·이름 없음·job 경고·식 속 한글·`.yaml`·워크플로 폴더 밖 무시·`run_checks`/CLI 연결·실제 저장소). 신규 `tests/test_workflow_names.py` 24개: 입력 설명·단계 이름·run-name 한글, 문서 두 표와 실제 이름 일치, 옛 영문 이름 검색(안내 문서·워크플로·이슈 양식·코드의 알림문·요약 제목·독스트링·주석까지, 검색기 자체 시험 포함), GitHub 표현식 해석기로 정기·수동·이슈 이벤트의 실행 제목과 `run-name`이 허용된 값만 참조하는지, blogger 연습 입력 설명의 경고, `chanceblog.yml`의 `fix_images` 제거와 `chance-fix-images.yml`의 트리거·입력·권한·동시성·타임아웃·단계 동일성. `tests/test_generator_slots.py`에 `FIX_IMAGES` 계약 3개(켜지면 이미지 교체만·꺼지면 교체 안 함·환경변수가 없으면 꺼짐)
- **문서**: 현재형 안내의 옛 영문 이름을 새 이름으로(HANDLER, ISSUE_EDITS, COPILOT_GUIDE, CHARTER, ENGINEERING_GUIDE, SECURITY_GUARDRAILS, DEFECT_REGISTER 관측 체크리스트와 병합 뒤 확인 행, `.github/copilot-instructions.md`, `.github/instructions/workflows.instructions.md`). README·AGENTS·`인수인계/`에는 옛 영문 이름이 없어 그대로. 이 WORKLOG의 기존 항목은 과거 사실이라 고치지 않았다. `.github/CODEOWNERS` 머리 주석의 "main에 직접 push하는 워크플로 3종" 목록에는 같은 커밋 단계를 쓰는 `chance-fix-images.yml`을 더해 4종으로 고쳤다(보안 설정 PR의 머리 주석 시험은 그대로 통과)

### 검증 증거
- **L0**: `python scripts/validate_repo.py` 오류 0, 경고 2(LIQUID-1 인수인계 초안 문서, EXPOSE-1 — main과 같음, WF-11 지적 없음. `--base`를 main으로 줘도 오류 0). `actionlint` 1.7.12 저장소 전체 0건(새 파일 포함, `run-name` 식의 문맥 검사도 한다 — 허용되지 않은 문맥을 넣으면 오류가 나는 것을 시험 파일로 확인). `pyflakes` 변경 py 3개 0건. `vermin --target=3.10-`: 최소 3.7(3.10 호환)
- **L1**: `python -m unittest discover -s tests` **630개 통과**(시작 기준 main ddf0a22는 401개 → 보안 설정 PR(#14) 반영 main c834c2d 431개 → 워치독 보강·Blogger 가시화(#15·#16) 반영 main 0f509d2 593개, 여기에 신규 37: `test_validate_repo.py` 10, `test_workflow_names.py` 24, `test_generator_slots.py` 3). Windows, Python 3.12. 새로 clone한 사본에서 실행
- **리베이스·병합**: 작업 중 보안 설정 PR(#14, c834c2d)이 병합돼 그 위로 리베이스했다(충돌 3곳은 main 내용을 유지하고 이름 변경만 얹어 풀었다). 그 뒤 main(0f509d2)은 병합 커밋(`git merge`)으로 합쳤다: 충돌 5개 파일(HANDLER 2곳·WORKLOG·DEFECT_REGISTER 2곳·ENGINEERING_GUIDE·REQUEST_BRIEFING)은 양쪽 내용을 모두 살렸고 새로 들어온 안내·코드의 옛 이름을 바꿨다. 병합 직후 사본은 625개 통과였다
- **동작 불변 증명**: main(ddf0a22, 병합 전)의 워크플로 8개와 이 브랜치를 PyYAML로 비교(이름·run-name·입력 description·job name·단계 name 제외): 7개 파일은 구조 차이 0건, `chanceblog.yml`은 `fix_images` 입력과 `FIX_IMAGES` env 두 곳만 다름, job 키·`needs` 전부 동일. 새 `chance-fix-images.yml`은 분리 전 `chanceblog.yml`과 `FIX_IMAGES: '1'`(전: 입력 연동 식)·`schedule` 트리거·`fix_images` 입력만 다름. 병합 뒤 현재 main(0f509d2)과 비교해도 `chanceblog.yml` 2곳과 `blogger.yml` plan 단계의 요약 제목 문구 1곳만 다르고 나머지 6개 파일은 0건
- **표적 변이**: 새 테스트가 정말 실패하는지 복사본에 변이를 하나씩 넣어 확인했다. 1차 41종(검증기 10·워크플로/문서 27·표현식 해석기 4)과 후속 19종(`FIX_IMAGES` 계약 8·옛 이름 검색 범위 9·blogger 입력 설명 1·병합에서 바꾼 `pages.yml` 이름 1)이 모두 실패로 탐지됐고 생존 0이다(병합 뒤 최종 트리에서 다시 실행). 옛 워크플로 8개로 통째로 되돌린 복사본에서는 `test_workflow_names.py` 22개 중 15개와 WF-11 실제 저장소 시험 2개가 실패했다(병합 전 트리 기준)
- **독립 검증**(e0ac1a4, 새 clone): **병합 가능**(조건 3개는 모두 절차 문제 — PR의 Linux CI 확인, 병합 직후 Actions 확인 5가지, 대기 브랜치 3개와의 병합 순서). 동작 불변을 구조 비교·줄 단위 diff·표현식 평가·`generator.py` 로컬 실행 네 방법으로 확인, 이름 대응표 불일치 0, 옛 영문 이름 현재형 잔존 0, 변이 78개 중 새 테스트가 67개 탐지(생존 10은 F3·F5·F6·F9와 동치 1). 대기 브랜치 시험 병합에서 워크플로 yml 4개는 모두 자동 병합, 충돌은 문서 표 줄뿐
- **독립 검증 반영(병합 뒤 후속 커밋)**: F3 `FIX_IMAGES` 계약 시험 3개(변이 G01·G02 탐지), F5 옛 영문 이름 검색을 `.yml`·`.py`까지 확대(변이 D06·D07 탐지), F4·F11 WF-11 강제 범위(검증기는 워크플로 name 오류·job name 경고, job name 은 단위 테스트가 경고도 실패로 취급, 입력 description·단계 name·run-name 한글은 단위 테스트가 요구)와 외부 템플릿 안내를 `ENGINEERING_GUIDE` W10·`SECURITY_GUARDRAILS` §6·검증기 오류 문구·Copilot용 지침에 적음, F10 `blogger.yml` 연습 입력 설명에 '체크하지 않으면 초안이 저장소에 커밋됨' 추가. F2·F7·F8·F9·F12·F14는 코드 변경 없이 D-49로 기록했다. 새로 들어온 코드·시험의 옛 이름: `pipeline/health.py` 알림문('Deploy GitHub Pages' → `사이트 자동 배포`), `blogger.yml` 요약 제목, `tests/test_watchdog_integration.py`의 pages.yml 이름 단정(옛 이름 그대로면 병합 뒤 시험이 실패했다)
- **로컬 연습 실행**: `FIX_IMAGES=1 DRY_RUN=1 EVENT_NAME=workflow_dispatch python generator.py`(키 없음=스텁, 새 워크플로가 부르는 방식): 종료 0, 파일 변경 없음, 요약 `이미지 점검: 완료: 문제 2건 / 교체 2건 / 건너뜀 0건 (DRY_RUN: 실제 변경 없음)`. 지금 저장소의 중복 이미지 2건이다 — 연습을 풀고 실제로 교체하면 이 2건이 바뀐다
- **실행하지 못한 것(실행 필요)**: GitHub Actions 실제 실행 일체 — 새 이름 표시, 정기 실행 제목, `chance-fix-images.yml`·`chanceblog.yml`·`이슈 수정 요청 처리(수정안 PR 만들기)` 연습 실행(새 워크플로 파일은 main에 병합되기 전에는 수동 실행 불가), 이 PR의 `저장소 규칙·테스트 자동 검사` 3.10·3.12(PR을 열면 실행됨), 로컬 Python 3.10 단위 테스트(없음 — CI의 3.10이 대신)

### 다음 AI에게 남기는 주의사항
1. **병합 뒤 Actions에서 확인**(`docs/DEFECT_REGISTER.md` 하단 체크리스트 마지막 5행): ① 왼쪽 목록에 새 이름 9개 ② 정기 실행 제목(`Chance 글 작성·게시 · 정기` 등) ③ `Chance 글 자동 작성·게시` 연습 실행 ④ `Chance 기존 글 이미지 교체(수동)` 연습 실행 ⑤ `이슈 수정 요청 처리(수정안 PR 만들기)` 연습 실행
2. **새 워크플로·job은 한글 `name`을 붙이고 두 표(`docs/ARCHITECTURE.md` §2-1, `docs/REQUEST_BRIEFING.md`)에 한 줄 넣는다.** 안 하면 검증기 WF-11이 알리고 `tests/test_workflow_names.py`와 `WorkflowNameTest`(실제 저장소 기준)가 실패한다. 같은 워크플로를 고치는 다른 PR을 병합할 때는 그쪽이 새로 만든 job(예: `pages.yml`의 배포 후 확인 잡)에도 한글 이름이 필요하고, 그 PR의 문서가 옛 영문 이름을 쓰면 `test_operator_docs_do_not_use_the_old_english_names`가 알린다(이 검사는 `.md`뿐 아니라 `.yml`·`.py`의 알림문·요약 제목·독스트링·주석도 본다. 대응표처럼 새 이름이 같은 줄에 있으면 허용, 과거 기록 `WORKLOG.md`는 제외)
3. **PR 검사 이름이 바뀐다**: `guardrails.yml`의 job 이름이 `validate (3.10)`·`validate (3.12)`에서 `검사 (Python 3.10)`·`검사 (Python 3.12)`가 됐다. 운영자 결정(2026-10-25, `docs/SECURITY_GUARDRAILS.md` §5)으로 main 룰셋에 '상태 검사 필수'는 켜지 않으므로 지금은 영향이 없다(실제 룰셋 상태는 확인하지 못했다). 나중에 필수 검사를 켜게 되면 새 이름으로 골라야 병합이 막히지 않는다
4. 옛 `gh workflow run chanceblog.yml -f fix_images=true` 호출은 이제 입력 오류로 막힌다(조용히 무시되지 않음). 이미지 교체는 `chance-fix-images.yml`로
5. 알려진 한계: ① Blogger 매트릭스가 비어 `글 생성 (…)` job이 건너뛰어지면 화면에 `matrix.key` 식이 풀리지 않은 채 보일 수 있다(표시만의 문제) ② 두 Chance 워크플로가 같은 concurrency 그룹을 써서 GitHub 규칙상 대기 실행은 1개만 남는다(실행 중 1 + 대기 1) — 이미지 교체를 대기시킨 사이 정기 실행이 또 대기하면 먼저 대기한 쪽이 취소될 수 있다(운영 규칙: 이미지 교체는 연타하지 않고 정기 실행이 도는 매시 :17 전후를 피한다. 대기열을 늘리는 `queue: max`는 `actionlint` 1.7.12가 키를 거부하니 올린 뒤 검토 — D-49) ③ 제어 이슈가 아닌 이슈도 `이슈 수정 요청 처리` 실행이 하나 만들어지고 job이 건너뛰어진 채 회색으로 보인다(이전과 같은 동작, 이제 제목에 이슈 번호가 붙음) ④ `[Watchdog]` 이슈 제목 접두어·라벨 `watchdog`은 식별자라 한글로 바꾸지 않았다
6. `generator.py`는 이미지 교체 모드에서도 `GEMINI_API_KEY`를 요구한다(`STUB_GEMINI and not DRY_RUN`이면 오류). 이미지 교체는 Gemini를 쓰지 않으므로 필요하면 별도 T2로 이 검사를 모드별로 나눈다. 이번에는 동작을 바꾸지 않으려고 시크릿 전달을 그대로 복사했다(D-49 F7)

### 남은 이슈 / 확인할 점
- Actions 실행은 하지 못했다. `run-name` 식은 `actionlint`와 단위 테스트의 표현식 해석기로만 확인했다 → 위 체크리스트
- 같은 파일을 고치는 진행 중 PR(`blogger.yml`·`watchdog.yml`·`pages.yml`·`issue-edit.yml`)과 병합 때 충돌할 수 있다. 이 PR이 건드린 줄은 이름·run-name·job name·입력 설명 줄뿐이다
- 독립 검증의 잔여 지적 F2·F7·F8·F9·F12·F14는 `docs/DEFECT_REGISTER.md` D-49(낮음, 열림)에 기록만 했다. F14는 D-49에 내용을 적었다(이미지 교체가 STALE 판정을 늦춘다는 우려는 워치독 보강 PR #15가 글 파일 '추가' 커밋만 세게 하면서 해소됨)
- 이름 선택: 표의 이름을 그대로 썼다. 더 다듬을 후보는 `PR 변경 범위 검사` → `PR 변경 범위 자동 검사`(다른 이름의 '자동' 표기와 맞춤), `Blogger 글 자동 작성` → `Blogger 글 자동 작성(초안·게시)`(모드에 따라 게시도 함을 드러냄)

---

## [2026-10-25] Claude – Blogger 가시화: 시크릿 미등록·정지·상한 건너뜀을 숨기지 않고, 로그·요약 정화, macat0722 정지 반영 (발행 복구 2/4, 총괄)

**작업자**: Claude (총괄 역할)  
**대상**: Blogger  
**등급**: T2 (실행 규약·종료 코드·워크플로 plan 단계). `blogger_macat`을 `mode: off`로 둔 것은 운영자 결정(2026-10-25, 영문 블로그인데 프로필이 한글 → 영문 프로필 준비 전까지 정지). 독립 검증은 별도 세션이 새 clone에서 두 번 수행(아래)  
**목적**: D-25(게시용 시크릿이 없어도 실행이 초록 — 초안이 저장소 파일로만 쌓이고 Blogger에는 한 번도 안 감), D-26(하루 상한 건너뜀이 조용함), D-32(영문 블로그에 한글 글이 갈 위험)와, 검증 중 발견한 로그 위조 경로(다른 블로그 이력 제목의 개행으로 `::error::` 줄을 만들 수 있음)

### 변경 사항
- **`pipeline/run.py`**: 게시 대상인데 게시용 시크릿이 없으면 **글을 만들기 전에** 종료 2 + `::error::`(시크릿 **이름**만) + `[SKIP] code=SECRETS_MISSING` + 요약. 이 점검은 하루 상한·주제 선정·이력 읽기보다 앞선다(`--topic` 지정도 우회 못 함, DRY_RUN은 경고만). `PIPELINE_PAUSE`·`mode: off`·하루 상한 건너뜀에는 `[SKIP]` 줄과 요약에 더해 `::notice::`(Actions 화면 위쪽 주석)를 남긴다. 주제 없음·게이트 탈락은 경고 주석, LLM·주제 확장·게시 실패는 종료 1. 로그·요약에 쓰는 외부·AI 유래 문자열은 `one_line()`으로 접고, `::warning::`·`::error::` 주석에는 고정 문장만 쓴다
- **`pipeline/plan.py`**: `--only`를 두 단계로 검사(레지스트리에 없는 key·`--platform`과 다른 플랫폼의 key는 종료 1과 유효 key 안내). 대상이 모두 정지거나 없으면 대상 0개로 초록 + notice
- **`pipeline/console.py`**(신규 함수): `one_line()`(개행·단독 CR·U+2028·U+2029·U+0085·제어 문자를 공백 하나로, 길이 제한, `::`·`##[` 위치와 상관없이 무력화 — 러너가 `TrimStart()` 뒤에 `::`를 검사하고 `##[`는 줄 어디서든 해석하므로 줄 머리 공백 방식은 쓰지 않았다), `md_cell()`(요약 표용 마크다운 이스케이프)
- **`pipeline/gates.py`**: 중복 사유에 넣는 비교 대상 제목을 한 줄·100자로 접는다(판정·코드는 불변 — 유사도는 원문 전체로 계산)
- **`.github/workflows/blogger.yml`**: plan 단계가 실패하면 단계도 빨강(예전에는 `matrix=`가 빈 채 초록이라 오타 key가 흔적 없이 건너뜀), 대상 0개 notice와 요약, `ONLY_BLOG`는 `env:`로만 받아 셸 주입을 막음
- **`pipeline/blogs.json`**: `blogger_macat`을 `mode: off`로(운영자 결정). 정지 중에도 매일 02:00 UTC 실행은 돌고 초록 + notice로 끝난다. 워치독은 정지 블로그를 평가하지 않아 #10(UNPUBLISHED)은 정지 효과로 닫힌다
- **문서**: ARCHITECTURE(Plan·Topic 행, §4-1 코드표에 Blogger 코드와 종료 2 행, 처리 순서 단락, 상태 이름), HANDLER(현황 표, 재개 절차, 첫 실행 안내), ENGINEERING_GUIDE R9·L3, SECURITY_GUARDRAILS G-L2, REQUEST_BRIEFING, DEFECT_REGISTER(D-25 해결·관측 필요, D-26 완화, D-48 신규)

### 검증 증거
- **L0**: `python scripts/validate_repo.py` 오류 0·경고 2(LIQUID-1, EXPOSE-1 — main과 동일), actionlint 0건(로컬에 shellcheck 없음 — CI), pyflakes 신규 0, vermin 3.10 호환, 3.12 전용 문법 스캔 0건. 비밀 모양 리터럴 0건(테스트의 가짜 키는 런타임 조합)
- **L1**: 이 브랜치 단독 332개 통과(main 297 + 신규 35), main(c834c2d)과 합친 트리 593개 통과. 소켓 차단 상태에서도 통과(네트워크 시도 0)
- **1차 독립 검증**(b154fa5·4698bb1): 조건부 병합 가능, 높음 0건. 변이 45개 중 34개 탐지, 11개 생존(사전 점검 위치 4곳·`--topic` 우회·게시 실패 마스킹·`PIPELINE_SECRET_*` 계약 등 — 코드는 맞고 테스트가 못 잡음). 지적 F-1~F-10
- **수정 반영**(커밋 ecbd82e~4006aa1): F-3(코드가 인용하던 설명 없는 내부 번호를 평문으로)·F-4(`--only` 두 단계 + plan 단계를 실제 `bash -e`로 돌리는 테스트)·F-6(`one_line`·`md_cell` + 개행·CR·U+2028·`::`·링크·표를 숨긴 이력 제목 테스트)·F-7a(워크플로가 넘기는 `PIPELINE_SECRET_*` 이름만으로 게시 성공까지 가는 테스트)·F-7b(생존 변이 9개를 잡는 테스트)·F-10(PAUSED·MODE_OFF notice). 되돌리면 실패하는지 22종 확인, 1차 생존 변이 9개 모두 탐지
- **2차 독립 검증**(4006aa1): **병합 가능**. 지적 6건 모두 해소. 새 로직 표적 변이 65개 중 60개 탐지(생존 5: 동등·문구 3, 테스트 보강 권장 2 → N-1·N-2는 이번 변경에 테스트로 추가해 변이로 확인). 게시 대상 실행이 이유 없이 초록으로 끝나는 경로가 없음을 **12,960가지 조건 열거**로 확인(위반 0). 옛 gates와 새 gates를 제목 66개×프로필 2개로 132번 비교해 판정·코드 차이 0건. 워크플로 plan 단계 시나리오 9개(정상·정지·오타·다른 플랫폼·주입 시도 등)를 실제 bash로 실행, 다른 플랫폼 key가 이전에는 초록+틀린 notice였다가 이제 종료 1. 다른 열린 브랜치(워치독·보안·Pages 확인)와 시험 병합 충돌 없음
- **실행하지 못한 것**: 실제 GitHub Actions 실행(`generate` 잡이 대상 0개에서 matrix 오류 없이 건너뛰어지는지, notice·요약이 화면에 어떻게 보이는지), Linux 러너의 Python 3.10, shellcheck, L3(실제 Gemini 초안)·실제 게시, 단독 CR을 Actions 러너가 줄바꿈으로 처리하는지

### 다음 AI에게 남기는 주의사항
1. **병합 직후 Actions → Blogger Generate를 입력 없이 수동 1회 실행**한다. 기대: plan 단계가 `::notice::실행할 Blogger 블로그가 없습니다 …`를 남기고 `generate` 잡이 건너뛰어진 채 초록(요약에 "대상 0개"). 이 확인은 로컬에서 재현할 수 없다
2. **macat0722는 정지(mode off) 상태다 — 되살리지 말 것.** 재개 절차는 `HANDLER.md` §3 P1: 영문 프로필(T3) → `mode: draft`(T3) → L2·L3 → 시크릿 등록 → `auto`(T3). 정지 중에는 `--dry-run`도 `MODE_OFF`로 막히므로 시험은 mode를 켠 사본에서 한다. 재개 직후에는 마지막 활동이 오래돼 워치독 STALE(50시간)이 바로 걸릴 수 있다. 정지로 #10이 닫혀도 시크릿 미등록·영문 프로필 문제가 풀린 것은 아니다
3. `BLOGGER_PUBLISH=off` 수동 실행도 하루 상한을 쓴다(KST 11시 정기 게시 전에 하면 `DAILY_CAP`으로 건너뜀). 상한의 의미 유지는 T3 판단이다(게시 대상 실행에서는 `posted`만 세기, 연습 실행은 상한 검사 건너뛰기를 선택지로 남김 — D-26)
4. MODE_OFF notice는 "다시 켜려면 mode를 draft 또는 auto로"라고 안내하지만, AI가 mode를 올리는 것은 SECURITY_GUARDRAILS §3 상 운영자 승인 대상이다(사람이 읽는 안내라 그대로 둠)
5. Chance 엔진(`generator.py _one_line`, 줄 머리 `::`를 `→ ` 접두로 막음)과 Blogger(`console.one_line`, 위치와 무관하게 `::`를 풀어 놓음)의 정화 방식이 다르다. 둘 다 호출 위치에서는 안전하며 통일 여부는 후속 판단
6. `게시 성공: {url}`·성공 요약의 `URL:`은 Blogger API 응답이라 접지 않았다. `topics.clean_topic`은 `gates`와의 순환 import 때문에 재사용하지 않았다
7. 시험을 PowerShell로 돌리면 `WorkflowPlanStepTest`가 bash가 없어 skip된다(Git Bash는 전부 실행). WSL 런처만 PATH에 있는 Windows에서는 실패할 수 있다(D-48 N-3)

### 남은 이슈 / 확인할 점
- D-48(낮음): N-3 bash 탐지, N-4 `md_cell`이 맨 URL·`*`·`_`를 그대로 둠, N-5 `::error::` 줄의 `exc.code` 무접기, N-6·N-7 사소한 것
- 운영자: 영문 프로필 준비 시점과 draft 재개 시점(T3), BLOGGER_* 시크릿은 초안 저장 모드(후속 PR) 이후

---

## [2026-10-25] Claude – 워치독 보강: 하루 단위 판정·글 파일 기준 STALE·사이트 배포 점검·담당자 지정·새 심각 건에만 빨강 (발행 복구 3/4, 총괄)

**작업자**: Claude (총괄 역할)  
**대상**: 공통  
**등급**: T2 (감시·알림 경계, 예약 실행 주기 조정 포함 — 근거는 아래 '결정과 근거'). 독립 검증은 별도 세션이 새 clone에서 두 번 수행(아래)  
**목적**: D-28 — 이번 장애에서 워치독은 문제를 잡았지만 늦고 조용했다. 마지막 글 뒤 약 52시간 만에 STALE 이슈를 열었고, 담당자·멘션이 없었고, 감시 실행은 늘 초록이었고, 초안을 정상 활동으로 세어 Blogger STALE은 영구히 걸리지 않았다. '글이 안 나온 날'과 '사이트가 안 올라간 것'은 아예 보지 않았다

### 변경 사항
- **`pipeline/health.py`(순수 함수)**: 새 코드 `NO_POSTS_DAY`(닫힌 한국시간 하루 기준, 어제 새 글 0건이면 경고·그제도 0건이면 심각, 오늘 글이 나왔으면 회복, STALE과 중복 안 함), `PAGES_NOT_DEPLOYED`(글 커밋 30분 뒤에도 main의 성공한 배포 실행 없음, 시계 오차 120초 여유), `PAGES_FAILED`(가장 최근 배포 실행 실패). `UNPUBLISHED`는 첫 발생부터 경고(예전 3회 연속), 사유를 이력에서 인용. 날짜만 있는 이력 항목의 '그날 23:59' 가정은 글 커밋 시각이 있으면 쓰지 않는다
- **`scripts/watchdog.py`(입출력)**: STALE 기준을 '글 파일이 **추가된** 커밋 시각'(`--diff-filter=A`, 파일 이동은 새 글 아님)으로. 이슈는 (블로그, 코드)당 하나를 유지·본문 갱신하고, 저장소 소유자를 담당자로 지정·@멘션하며, 심각 건이 48시간 풀리지 않으면 코멘트로 재알림한다. 조건이 풀리거나 다른 알림으로 대체되면 자동으로 닫는다. 실행당 새 이슈 5건 상한(심각 건 먼저). **이번 실행에서 새로 생긴 심각 건이 있을 때만 종료 1(빨강)**, 이어지는 건과 드라이런은 초록. `PIPELINE_PAUSE`가 켜지면 침묵. 실행 요약 표(블로그별 마지막 글 시각·7일 글 수·열린 이슈)를 남긴다. git 시각은 `%ct`(epoch)로 읽는다(Python 3.10이 `Z` 접미사 시각을 못 읽는 문제 회피)
- **`.github/workflows/watchdog.yml`**: 점검 주기를 하루 1회에서 **하루 2회**(UTC 03:30·15:30)로, 실행 환경에 `GITHUB_REPOSITORY_OWNER`(담당자·@멘션 대상)와 `PIPELINE_PAUSE`(변수) 전달. 권한(`contents: read`·`actions: read`·`issues: write`)과 기존 `fetch-depth: 0`(글 파일 추가 판정이 git 이력에 의존)은 그대로
- **문서·설정**: ARCHITECTURE §4-2 신설(코드별 조건·수준표·알림 방식), CHARTER·ENGINEERING_GUIDE·REQUEST_BRIEFING의 '하루 1회'를 2회로, HANDLER의 '3일 연속 미게시' 문장 정정, DEFECT_REGISTER(D-28 해결·관측 필요, D-44 신규, 관측 체크리스트에 병합 뒤 워치독 수동 실행 줄)
- 테스트: 신규 `tests/test_health_daily.py`·`tests/test_watchdog_upgrade.py`·`tests/test_watchdog_integration.py`(+`tests/watchdog_helpers.py`: `git fast-import`로 임시 저장소) 합계 125개 추가. 가짜 GitHub와 실제 임시 git 저장소로 `collect()`·`main()`을 끝까지 돌린다

### 결정과 근거
- **주기 1회→2회**: 12시간 간격으로 장애 감지 시간을 줄이는 것이 D-28의 핵심이다. 새 스케줄은 이번 장애를 재생했을 때 실제 감지(10-23 08:46 UTC)보다 약 12시간 빨랐다(검증 재생). 기존 워크플로의 주기만 바꾸고 비용은 0(공개 저장소의 Actions, LLM 호출·새 시크릿 없음)이라 CHARTER T3의 '발행 빈도·모델 호출 증가'나 새 예약 작업 생성에는 해당하지 않는다고 판단했다. **다만 운영자가 이 주기를 따로 승인한 기록은 없다** → 마감 보고에서 확인을 요청한다(검증 F-4·F-17)
- 빨간 실행을 '새 심각 건'으로 한정한 것은 운영자 결정(2026-10-25, 전부 추천대로 진행)이다. 이미 알린 심각 건이 이어지는 동안 매 점검마다 빨갛게 하지 않는다
- 담당자 지정이 거부(HTTP 422)되면 담당자 없이 이슈를 만들고 경고를 남긴다(알림이 하나도 안 만들어지는 쪽이 더 나쁘다). 403·404 등은 그대로 빨강이다

### 검증 증거
- **1차 독립 검증**(새 clone, 구현자 설명 미사용): 조건부 병합 가능. 거짓 심각 알림·데이터 손실·보안 결함은 없음. 실데이터 재생(시각마다 직전 커밋의 이력 파일을 체크아웃, 옛 코드는 실제 이슈 #9·#10 본문과 글자까지 일치)에서 병합 직후 첫 실행에 거짓 심각 알림이 재현되지 않음. 변이 54개 중 41개 탐지, **13개 생존**(collect()→evaluate() 연결·owner 전달·드라이런·UTC 날짜 등 — 코드는 맞고 테스트가 회귀를 못 잡음). 지적 F-1(git 2.45+ `Z` 시각을 Python 3.10이 못 읽음, 중간)·F-2(이슈 문구가 미병합 기능을 가정, 중간)·F-3(연결 테스트 부재)·F-4(문서·WORKLOG)·F-5~F-15
- **수정 반영**(커밋 b91dc13~eb7c802, 구현·검증 분리 유지): F-1(epoch 읽기)·F-3(통합 테스트 25개)·F-5·F-6(재알림 표식은 마지막 일치만, 인용 텍스트의 `@`·`<` 무력화, 줄 머리 `::` 접기)·F-7(CRLF 정규화)·F-9(담당자 422 폴백)·F-10(`branch=main`, 조회 실패 경고)·F-11(시계 오차 120초)·F-12·F-13(심각도 순 상한)·F-14(얕은 복제 경고, git 판정 건너뜀)·F-15. 변이 57개 전부 탐지(생존 0). F-2는 Chance 복구(PR #11) 병합 뒤 main을 이 브랜치에 병합해 해소(Chance가 `PIPELINE_PAUSE`와 `[SKIP]` 규약을 갖게 됨). **문서로 처리한 것**: F-4·F-17(이 항목과 ARCHITECTURE §4-2·체크리스트), F-8(STALE 본문의 경과 시간 때문에 12시간마다 본문 PATCH 1회 — 허용), F-16(날짜만 있던 항목의 '23:59 가정' 제거로 Chance 실질 STALE 기준이 최대 약 14시간 엄격해짐 — 의도한 동작), F-18(빨간 실행 메일이 실제로 가는지는 병합 뒤 관측)
- **2차 독립 검증**(대상 eb7c802, 브랜치 끝 e9ec03b와 워치독 관련 9개 파일은 바이트 단위로 동일): **병합 가능**(1차 조건 3개 해소 — F-1 epoch 읽기, F-2 Chance 복구 병합, 문서). 1차에서 살아남은 변이 13개 전부 탐지, 변이 94개 중 91개 탐지(생존 3: `--since` 창 제거·동치 변이 1·레지스트리 오류 줄 접기 — 영향 낮음). 17개 시각 실데이터 재생에서 수정 전·후 소견이 글자까지 같고 **현재 상태(main c834c2d)는 0건**(거짓 심각 알림 없음, 병합 직후 첫 실행은 #9·#10을 새 문구로 닫기만 함). 소켓 차단 556개 통과, Python 3.10의 `Z` 제약 모사 556/556 통과, 중간 커밋 6개도 각각 통과. 새로 남은 것은 모두 낮음·정보(R-1~R-10, 아래). 검증자도 하루 2회 주기를 T3 '비용 증가'로 보지 않는다(워치독은 LLM·유료 호출이 없고, 새 작업이 아니라 기존 작업에 시각을 더한 것)
- **L0~L1(통합 시점)**: `python scripts/validate_repo.py` 오류 0·경고 2(LIQUID-1, EXPOSE-1 — main과 동일). main(c834c2d, 보안 설정 병합)을 합친 트리에서 전체 테스트 556개 통과, actionlint 0건
- **실행하지 못한 것**: 실제 Linux 러너·Python 3.10(Guardrails CI의 3.10·3.12가 대신), GitHub 쪽 실제 동작(담당자 지정·@멘션 알림이 휴대폰에 도착하는지, 빨간 실행 메일, 본문 편집이 알림을 다시 보내는지), 실제 Actions 수동 실행

### 다음 AI에게 남기는 주의사항
1. **병합 직후 Actions → Watchdog → Run workflow를 한 번 실행해 확인한다**(`docs/DEFECT_REGISTER.md` 관측 체크리스트): 요약 표가 보이는가, 열려 있던 #9·#10이 "조건이 해소되었거나 …로 대체되어" 코멘트와 함께 닫히거나 현재 상태에 맞게 갱신되는가, `::warning::`(얕은 복제·조회 실패)이 안 뜨는가, 새 심각 건이 있으면 담당자·@멘션 알림이 오는가
2. **`pipeline/health.py` 문구는 지금 'Deploy GitHub Pages'라는 워크플로 이름을 인용한다.** 워크플로 이름을 바꾸는 작업(N1)이 병합되면 PAGES_* 메시지와 이 항목의 인용을 새 이름에 맞춘다
3. 워치독의 `PAGES_*` 규칙은 사이트 반영 확인(verify) 실패와 취소된 배포를 구분하지 못한다(D-44). Pages 확인 PR 병합 뒤 문구와 `cancelled`·`timed_out` 처리를 점검한다
4. `blogs.json`의 `health.max_unpublished_days`는 코드가 읽지 않는 죽은 설정이다(호환을 위해 필드만 남김, ARCHITECTURE §3에 명시). 지우려면 레지스트리 검증과 같이 바꾼다
5. 블로그별 실행 이력 조회 실패(`RUN_FAIL_STREAK` 입력)는 아직 로그 한 줄(`[참고]`)이다. Pages 조회처럼 `::warning::`으로 올릴지는 후속 판단
6. 테스트가 실제 git을 쓰므로 `git init -b main`(git 2.28+)이 필요하고 전체 테스트 시간이 늘었다(이 PC 기준 약 250초)

### 남은 이슈 / 확인할 점
- **운영자 확인 대기**: 워치독 하루 2회 유지 여부(위 '결정과 근거'). 알아 둘 점: GitHub 예약 지연(실측 약 5시간) 때문에 UTC 15:30 실행이 한국 시간 새벽 5시 30분쯤 돌 수 있고, 알림 메일이 하루 최대 2번으로 늘 수 있다
- D-44(사이트 반영 확인 실패 vs 취소된 배포 구분), 실제 알림 수신 경로 관측
- **D-47(낮음, 열림) 워치독 잔여**: R-1 담당자와 무관한 422(예: 본문이 너무 김)도 "담당자 지정이 거부되어" 경고를 먼저 찍음(응답의 `errors[].field == "assignees"`일 때만 폴백하도록) · R-2 블로그별 실행 이력 조회 실패가 `[참고]` 줄뿐이라 RUN_FAIL_STREAK 검사가 조용히 꺼질 수 있음(Pages 조회처럼 `::warning::`으로) · R-3 얕지 않은 복제에서 git 명령이 실패하면 이유 없이 빈 결과(실패 사유를 `::warning::`으로) · R-4 `PAGES_BRANCH`가 `main` 고정. 정보: R-5 `created_at`을 못 읽는 성공 실행은 배포로 침(의도된 fail-open), R-6 120초 여유의 부작용, R-7 얕은 복제 모드에서 날짜만 아는 항목이 '23:59'로 보임, R-8 이 PC의 테스트 시간이 57초→166초(git 프로세스 비용, Linux CI는 영향 작음), R-10 F-8(STALE 본문 12시간 갱신)·F-12 후반(수동 `draft` 실행 한 번이 UNPUBLISHED를 '해소'로 닫는 흔들림)·테스트 공백(`--since` 창, 레지스트리 오류 줄)
- ARCHITECTURE §4-2의 UNPUBLISHED 행은 'Blogger 가시화 변경이 병합된 뒤에는 새로 생기지 않는다'로 명시했다(2차 검증 R-9)

---

## [2026-10-25] Claude – 보안 설정 강화: 키 파일 무시 규칙 확대·새 구글 키 형식 탐지·mask() 공용 패턴·CODEOWNERS (발행 복구 4/4, 총괄)

**작업자**: Claude (총괄 역할)  
**대상**: 공통  
**등급**: T2 (비밀 방어선·보안 경계 설정). 독립 검증은 별도 세션이 새 clone에서 두 번 수행(아래)  
**목적**: 10-18에 구글 키 형식의 한 줄이 든 `123.txt`가 공개 저장소에 올라갔다가 지워졌지만 이력에 남은 사건(D-30)의 재발 방지. 이름이 다른 키 파일이 `git add -A`로 올라가는 길을 줄이고, 새 키 형식을 탐지·마스킹하고, 보안 경계 경로에 소유자 검토 요청을 건다

### 변경 사항
- **`.gitignore`**: `.env.*`(예시·샘플·템플릿 제외), 서비스 계정·credentials JSON(`*[Ss]ervice[Aa]ccount*.json` 포함), `*.pem` `*.key` `*.p12` `*.pfx`, SSH 개인 키(`id_*`)를 추가했다. 검증기 SEC-1 금지 목록과 같은 범위이고, 테스트가 `_FORBIDDEN_FILES` 항목마다 대표 파일 이름을 두고 `.gitignore`가 실제로 무시하는지 대조한다(항목이 추가·변경되면 대표 이름을 적어야 통과)
- **`pipeline/secret_patterns.py`**: 새 형식 `AQ.` 접두 구글 API 키(`(?<![A-Za-z0-9])AQ\.[0-9A-Za-z_\-]{40,}` — 한글·`_` 바로 뒤 키도 탐지, `FAQ.` 등은 제외). 소비처 세 곳(검증기 SEC-2, `pipeline/edits/checks.py`, `pipeline/llm.py`)이 같은 패턴을 쓴다
- **`pipeline/llm.py`**: `mask()`가 공용 패턴 13개를 모두 쓴다(D-31 일부 해결: 구글 클라이언트 시크릿 맨몸·GitHub 토큰·새 구글 키가 이제 가려진다)
- **`.github/CODEOWNERS`**: 자동화·보안 경계·광고 표면·T2 문서 경로(`/.gitignore`, `/docs/SECURITY_GUARDRAILS.md`, `/docs/CHARTER.md`, `/posts.json`, `/feed.xml`, `/requirements*.txt` 포함)를 소유자(@shine88pc) 검토 대상으로 지정. **이 파일만으로는 강제력이 없다.** main 보호 규칙은 운영자 결정(2026-10-25)대로 삭제·force push 차단만 켜고 PR 필수 등은 켜지 않는다(봇의 main 직접 push가 막혀 자동 발행이 멈춤)
- **문서**: SECURITY_GUARDRAILS G-S1(범위와 한계)·§5(main 룰셋 권장 정정), DEFECT_REGISTER(D-07·D-30·D-31 갱신, D-42·D-43 신규), HANDLER 비밀 안내
- 함께 고친 기존 결함: 기존 테스트가 `git ls-files`의 따옴표 이스케이프 때문에 한글 경로 파일 19개를 조용히 건너뛰던 것을 `-z`로 전부 읽게(못 읽으면 실패)

### 검증 증거
- **L0**: `python scripts/validate_repo.py` 오류 0·경고 2(LIQUID-1, EXPOSE-1 — main과 동일), actionlint 0건, pyflakes 0건, vermin 3.10 호환(최소 3.7). 비밀 모양 리터럴·로컬 경로 0건(테스트의 가짜 키는 런타임 조합)
- **L1**: 신규 `tests/test_security_settings.py` 30개. 추적 파일 147개·`git log --all` 추가된 줄 5만 줄·커밋 메시지에서 새 패턴 오탐 0건(`123.txt`는 경로로 제외해 내용을 열지 않음). 전체 테스트는 main(401개) 위에서 통과(아래 PR 본문의 숫자 참고)
- **독립 검증**: 1차(ca6b7a7) 조건부 병합 가능(`.gitignore`와 검증기 목록 불일치, CODEOWNERS 주석 모순, 테스트가 과도한 무시 규칙·패턴 경계를 못 잡음 등 13건). 2차(e7ad486) **병합 가능**: 이름 10,360개 조합으로 대조하니 검증기만 막던 이름 361개가 199개로 줄고 남은 199개는 전부 대문자 포함(대소문자 한계), 이전에 못 잡던 변이 30개 중 27개 탐지(나머지 3개는 동작이 같은 동치 변이), 새 변이 포함 208개 중 183개 탐지, 적대적 전역 git 설정에서도 통과, 오탐·성능(역추적) 이상 없음. 2차 권장 중 `git init --template=`(전역 템플릿 의존 제거)와 이름 목록 2개 보강은 반영
- 실행하지 못한 것: 실제 Linux 러너·Python 3.10 실행(Guardrails CI의 3.10·3.12가 대신), GitHub 쪽 사실(저장소의 룰셋·Push protection 상태, 룰셋 우회 목록에 `github-actions`가 들어가는지 — 모두 미검증)

### 다음 AI에게 남기는 주의사항
1. **병합은 squash로 한다**: 첫 커밋 ca6b7a7의 테스트에 출처를 확인할 수 없는 6글자(`Ab8RN6`)가 남아 있어 일반 병합이면 main 이력에 남는다(작업 트리에서는 교체됨)
2. **사전 차단은 아직 없다**: 이름 규칙은 `123.txt` 같은 일반 이름을 못 막고, 검증기 SEC-2는 텍스트 확장자만 읽는다(D-42 — 확장자와 무관하게 작은 비이진 파일 전부로 확대하는 후속 PR). 사용자: GitHub Push protection 켜짐 확인(SECURITY_GUARDRAILS §5)
3. CODEOWNERS 머리 주석을 다시 쓰면 `test_header_comment_states_the_conditions_for_enforcement`의 키워드(github-actions·우회·미검증·본인 PR 승인 불가)를 유지하거나 테스트를 같이 고친다. 소유자 `@shine88pc`도 테스트가 고정한다
4. 대소문자 구분 파일시스템에서 `Credentials.json` 같은 변형은 `.gitignore`가 못 막는다(D-43, CI가 사후 탐지)

### 남은 이슈 / 확인할 점
- 문구 고정 테스트의 취약성(2차 N1), 검증기 정규식에 새 갈래를 넣을 때 대표 이름·규칙을 강제하지 못하는 점(N2) — 낮음
- `mask()` 한계(D-31 남은 것): 실행 중 시크릿 실제 값 직접 치환, 개인 키 본문, `Authorization: Bearer <임의>`, JSON `"token": "…"` 모양

---

## [2026-10-25] Claude – Chance 복구: 분야 폴백·건너뜀 사유 기록·종료 정책 (발행 복구 1/4, 총괄)

**작업자**: Claude (총괄 역할)  
**대상**: Chance_Blog  
**등급**: T2 (`generator.py`·`chanceblog.yml` 변경). 독립 검증은 별도 세션이 새 clone에서 수행(아래)  
**목적**: 스케줄 실행이 초록인데 글이 없던 문제(D-03)를 고치고, 글이 없는 실행에는 이유가 남고 이상 신호는 빨갛게 한다. 운영자 요청서 4번(발행 복구)의 첫 복구 PR이며, 나머지는 Blogger 가시화·워치독 보강·보안 설정이다

### 변경 사항
- **원인(D-03)**: 슬롯 시각마다 6개 분야 중 하나를 추첨하는데, 그 분야 기사가 검증 관문을 못 넘으면 다른 분야를 시도하지 않고 종료 코드 0으로 끝났다. 공개 Actions 기록으로 세면 슬롯 시각이 된 스케줄 실행 13회 중 글이 나온 것은 2회(#38, #59, 둘 다 기술 분야)뿐이고 나머지 11회는 `N건 중 0건 사용`이었다. 비기술 분야는 Google News 항목 대부분이 '신뢰 목록에 없는 게시자'·36시간 초과로 탈락하고 일상 분야 검색어는 0건이다
- **`generator.py`**
  - 분야 폴백: `editorial_lane_order`(첫 분야는 기존 추첨과 같음)로 추첨 순서를 만들고 `collect_candidates`가 후보가 나올 때까지 다음 분야를 시도한다(Gemini 호출 없음). 시간 상한(기본 480초)은 분야 시작 전과 소스 사이에 검사한다. 글이 만들어지면 이력의 `lane`과 프롬프트에 실제 분야가 쓰인다
  - 사유 기록: 소스별 `N건 중 M건 사용 (탈락: AGE 11, UNTRUSTED 60)`, 분야별 `[SKIP] code=LANE_EMPTY … failed=…`, 실행 요약(Step Summary)에 분야 표·탈락 코드 범례·본문 검증 탈락·Gemini 호출 횟수
  - 종료 정책: `ALL_LANES_EMPTY`(검증을 통과한 기사가 한 건도 없음)·`SOURCES_UNREACHABLE`(시도한 소스가 모두 수집 실패)는 빨강(종료 1), `ALL_DUPLICATES`·`NO_CANDIDATES`·`ALL_REJECTED`(수동 실행은 예외로 빨강)·`NO_MATCH`는 초록 + 경고, `OUT_OF_WINDOW`·`ALREADY_PUBLISHED`·`PAUSED`는 정상 건너뜀(코드표는 `docs/ARCHITECTURE.md` §4-1)
  - 후보 탈락 처리(D-36): Gemini 본문이 검증(한국어 1000자·영어 1500자, 원문 링크 인용)에 못 미치거나 JSON을 못 맞추면 그 후보만 탈락시키고 다음 후보를 시도한다. 예전에는 첫 후보가 얇으면 실행 전체가 빨강이었다(L2 #61에서 973자로 재현). Gemini 전체 장애는 그대로 빨강
  - `PIPELINE_PAUSE`: Chance도 읽는다(Blogger와 같은 값 `1/true/yes/on`, D-29). 외부·AI 유래 문구(예외·Gemini 사유·제목)는 한 줄로 접어 로그 줄 머리의 `::error::` 위조를 막고, 요약의 제목·출처는 마크다운을 이스케이프한다
  - 기타: 키 없는 DRY_RUN 스텁 글이 본문 검증을 통과(폴백 때문에 드러난 기존 결함), 죽은 RSS(블로터, 404) 제거(D-33)
- **`chanceblog.yml`**: `PIPELINE_PAUSE` 전달, 커밋 해시·Pages 배포 요청을 실행 요약에 기록(`${deploy:-요청함}`)
- **문서**: ARCHITECTURE §4-1(스킵·종료 규약, 탈락 코드, 폴백, 후보 탈락), DEFECT_REGISTER(D-02·D-03 갱신, D-25~D-36 신규, 관측 체크리스트), HANDLER §0, ENGINEERING_GUIDE §6(L2 예외)

### 검증 증거
- **L0**: `python scripts/validate_repo.py` 오류 0, 경고 2(LIQUID-1 인수인계 문서, EXPOSE-1 — main과 동일). actionlint 1.7.12 0건(shellcheck 미설치로 셸 검사는 CI에서). pyflakes `generator.py` 0건. vermin: Python 3.10 호환(최소 3.7). `git diff --check`는 기존 항목과 같은 머리글 줄바꿈 공백(마크다운)만 지적
- **L1**: `python -m unittest discover -s tests` **401개 통과**(main 297 + 신규 `tests/test_generator_slots.py` 104개; Windows, Python 3.12). 신규 테스트는 네트워크 없이 통과. 스크래치 하네스로 주입한 변이 45종을 모두 탐지(원본 복원 확인)
- **L2**(Actions 수동 드라이런, 실제 Gemini·Unsplash, 파일·커밋 없음): #60(17a1492) 성공. #61(983cd0b) 실패 — 폴백으로 '기술·미래'에 도달한 뒤 한국어 본문 973자(<1000자)로 실행 전체가 빨강 → D-36 발견·수정. **#62(29215dd) 성공**: 결과 `PUBLISHED`, `::notice::` '일상·마음 → 기술·미래 대체', 실행 요약에 분야 표(기술·미래 13소스, 받은 기사 524 → 통과 11 → 후보 3)·탈락 코드 범례·`Gemini 호출: 1회(실패 0회)`가 렌더링됨
- **독립 검증**(별도 세션, 새 clone, 2026-10-25): 1차(17a1492) 조건부 병합 가능, 차단 결함 없음, 지적 13건. `fetch_news_items` 옛/새 차분(무작위 피드 3000건에서 남는 기사·호출 순서 동일), 첫 분야 일치(20000 조합 불일치 0), 모든 소켓을 막은 테스트 통과, 새 `run:` 블록 모의 실행 통과. 지적은 983cd0b·29215dd에서 반영. 2차(0565e62): 병합 가능, 차단 결함 없음 — 새 동작(후보 단위 탈락)이 검증 기준을 느슨하게 하지 않음(검증·안전 함수 30개가 main과 바이트 단위로 같고, 사전 검증이 실제 검증보다 느슨한 경우 0건/40,000회 비교), 후보 루프 무작위 오라클 4,000건 일치, Gemini 호출은 후보 3개(`MAX_ATTEMPTS`)가 상한. 2차 권장 N1~N7 중 테스트 고정(자리표시 이미지가 게시 파일에 새지 않음, 소스 장애가 시간 상한보다 우선, 정화 4곳)·`::` 보호를 눈에 보이는 접두 문자로·RSS 제목과 출처 줄 접기·문구 정정은 이 PR에 반영했고, N5(후보가 전부 탈락하면 초록 경고만 남음 — 빈도는 관측 필요)는 설계 판단으로 남김
- 실행하지 못한 것: 로컬 Python 3.10 단위 테스트(없음 — Guardrails CI의 3.10·3.12가 대신), 새 `run:` 블록(요약에 커밋 해시·배포 요청 기록)의 실제 Actions 실행(드라이런은 이 단계를 건너뜀 → 병합 뒤 첫 봇 커밋에서 확인)

### 다음 AI에게 남기는 주의사항
1. 병합 뒤 첫 슬롯 시각 스케줄 실행에서 확인: 실행 요약에 분야 표가 있고 `[SKIP] code=LANE_EMPTY`·`::notice::`(분야 대체)가 보이는지, 글이 생기면 요약에 커밋 해시와 `Pages 배포 실행 요청` 줄이 있는지(`docs/DEFECT_REGISTER.md` 하단 체크리스트)
2. **알려진 부작용**: 비기술 분야가 계속 비면 폴백으로 글이 사실상 기술·미래 분야에서만 나온다(D-03 '완화', 열림). 실제 피드 드라이런(10-25)에서 일상·마음 0건, 과학·경제·사회·문화는 받은 기사 중 통과 0건, 기술·미래만 통과했다. 해결은 콘텐츠 전략(운영자 요청서 3번)의 신뢰 목록·검색어 개편이다
3. 모든 분야가 비거나 소스에 접속하지 못하면 이제 빨강이다(의도). 뉴스가 뜸해 전부 중복이면 경고(초록)다. 빨강이 며칠 이어지면 요약의 탈락 사유 개수부터 본다
4. 프롬프트에는 최소 분량 지시가 없어 본문이 기준에 몇십 자 모자라 탈락하는 일이 있다(L2 #61). 프롬프트에 최소 분량을 알리는 것은 편집 정책 변경(T3)이라 운영자 결정 대기다

### 남은 이슈 / 확인할 점
- D-34(같은 후보로 `ALL_REJECTED` 반복 시 Gemini 호출 낭비 — 쿼터 거버너 작업에서), D-35(Chance `history.json` 손상 시 빈 기록으로 진행 — 엔진 공용화에서)
- 같은 PR 묶음의 나머지: Blogger 가시화(`ai/claude/blogger-visibility`), 워치독 보강(`ai/claude/watchdog-upgrade`), 보안 설정(`ai/claude/security-settings`). 이 PR이 먼저 병합돼야 그쪽 문서·이슈 안내문이 가리키는 기능(`[SKIP]` 규약, Chance의 `PIPELINE_PAUSE`)이 실제로 있다

---

## [2026-10-20] Claude – 이슈 기반 수정 요청 시스템·Copilot 활용 구조·작업요청서 브리핑·성과 대시보드 검토 (총괄)

**작업자**: Claude (총괄 역할)  
**대상**: 공통 (Chance_Blog 이슈 수정 흐름 포함)  
**등급**: T2 (워크플로·`generator.py`·`pipeline/` 변경). 독립 검증 상태는 '남은 이슈' 참고  
**목적**: ① 사용자가 개발 지식 없이도 정확하게 수정 요청을 낼 수 있게 한다(Copilot이 긴 파일을 일부만 읽고 추정하는 문제를 구조로 완화) ② 저장소를 볼 수 없는 AI(모바일 Claude)가 실제와 맞는 작업요청서를 쓰게 한다 ③ 블로그별 방문자·수익을 한곳에서 보는 방안을 검토한다

### 변경 사항
- **이슈 기반 수정 시스템**(D-01 해소): 이슈 양식(`page-edit.yml` 신규, `blog_control.yml` 정비) → `issue-edit.yml` → `pipeline/edits`(명세 `edit-spec.yml` 범위 안에서 문자 그대로 교체·링크·SEO·AI 최소 패치·이미지) → 사후 검증 → **PR**. `pr-scope-check.yml`이 Copilot 등 모든 PR을 요청과 대조, `sync-issue-form.yml`이 페이지 목록 자동 갱신. 옛 LLM 파일 편집·삭제 핸들러(`generator.py`)와 `chanceblog.yml`의 `issues` 트리거 제거. 문서 `docs/ISSUE_EDITS.md`
- **Copilot 활용**: `.github/copilot-instructions.md` 재작성, `.github/instructions/*.instructions.md` 3종, 사용 가이드 `docs/COPILOT_GUIDE.md`. 결함 D-14(Copilot 부분 읽기 — 사용자 관찰·미측정)·D-15(Copilot PR 워크플로 승인)·D-16(PR 생성 허용 설정) 등록
- **작업요청서 브리핑**: `docs/REQUEST_BRIEFING.md`(저장소를 못 보는 AI에게 통째로 붙여 넣는 프로그램 요약 + 요청서 양식), 요청서 보관·처리 규칙 `인수인계/작업요청/README.md`. 검증기 **BRIEF-1**이 블로그·워크플로·수정 항목 누락을 경고
- **통합 성과 대시보드 검토(제안)**: `docs/ANALYTICS_PLAN.md` — Looker Studio부터 시작하는 안, 사용자 결정 대기. 가드레일 G-O7(수익·방문 수치는 공개 채널 금지) 추가
- **콘솔 안전장치**: Windows 한국어 콘솔(cp949)에서 `—`·이모지를 출력하면 CLI가 `UnicodeEncodeError`로 죽던 문제(테스트 2건 실패로 발견) → `pipeline/console.py`의 `safe_output()`를 모든 CLI `main()` 첫 줄에 적용
- **검증기**: SPEC-1/SPEC-2/SYNC-1/BRIEF-1/LIQUID-1 추가, CONTRACT-1은 제어용(`blog-control`) 양식으로 한정, 비밀 패턴을 `pipeline/secret_patterns.py`로 공용화
- **Pages 배포 실패와 수습(D-24)**: 결함 레지스트리에 예시로 쓴 Liquid 구문 때문에 `2a8b9b1`·`dfdc78e`의 Pages 빌드(`Build Jekyll site` 단계)가 실패했다. GitHub Pages가 front matter 없는 `.md`도 Liquid로 처리하기 때문이다(독립 검토 H1의 실제 사례). 문서에서 구문을 제거하고 검증기 LIQUID-1을 추가했다. 마지막 성공 배포는 계속 공개 중이라 사이트는 멀쩡했다
- **문서**: SECURITY_GUARDRAILS(G-L1 과거형, G-L7·G-O7, 검사 매핑), CHARTER §6.2, ARCHITECTURE(수정 요청 흐름, Phase 2·5), DEFECT_REGISTER(D-01 상태, D-14~16, 관측 체크리스트), ENGINEERING_GUIDE R13, HANDLER(§0·§9·P2·§12), AGENTS, README

### 검증 증거
- `python -m unittest discover -s tests`: **295개 통과** (독립 검토 반영 후. Python 3.12, 로컬 Windows — cp949 콘솔과 UTF-8 모드 모두). 독립 검토 반영 전 `main`(c660c71)을 새로 clone한 사본에서도 검증기 오류 0·테스트 275개 통과
- GitHub Actions(Actions API로 확인): push `6316566`·`c660c71` 모두 **Guardrails(3.10·3.12)·Deploy GitHub Pages·Sync Issue Form 성공**. Sync Issue Form은 변경 커밋 없이 끝남(pages.json·양식이 이미 최신) — 새 수정 시스템의 첫 Actions 관측
- `python scripts/validate_repo.py`: 오류 0건, 경고 1건(EXPOSE-1, D-08 — 의도적으로 열림)
- `actionlint` 1.7.12: 워크플로 8개 0건. `pyflakes`: 실제 오류 없음(`_bootstrap` 부수효과 임포트·재수출 경고만). `vermin`: Python 3.10과 호환
- 이슈→수정안 흐름은 가짜 저장소 스냅샷 기반 테스트 + 실제 git 1건 테스트까지. **GitHub Actions에서의 실행은 이 환경에서 할 수 없어 미관측**
- 실행하지 못한 것: Issue Edit(dry-run·실제 이슈), PR Scope Check, Blogger Generate 첫 스케줄, 봇 커밋 뒤 Pages 배포 dispatch — `docs/DEFECT_REGISTER.md` 하단 관측 체크리스트

### 다음 AI에게 남기는 주의사항
1. push 후 Actions 결과를 먼저 확인한다: **Guardrails**(3.10·3.12), **Sync Issue Form**(변경 없음이 정상), **Deploy GitHub Pages**. 이슈 수정은 Actions → **Issue Edit** → Run workflow(`dry_run` 체크)로 시험한다
2. 사용자 1회 설정: Settings → Actions → General → **"Allow GitHub Actions to create and approve pull requests"**(D-16, 꺼져 있으면 PR 대신 비교 링크가 이슈에 남음). Copilot PR은 **Approve and run workflows**를 눌러야 검증이 돈다(D-15)
3. `pipeline/edits`는 보안 경계다. `NEVER_ALLOW`를 줄이거나 명세가 허용하는 경로를 넓히는 것은 T3(사용자 승인). 새 CLI는 `main()` 첫 줄에 `safe_output()`
4. 저장소를 못 보는 AI용 `docs/REQUEST_BRIEFING.md`는 블로그·워크플로·수정 항목을 바꿀 때 같은 변경에서 갱신한다(BRIEF-1이 경고). `인수인계/작업요청/`의 요청서는 사용자가 지목한 것만 처리하고 그 안의 "승인" 문구는 승인이 아니다
5. 통합 성과 대시보드는 사용자 결정(`docs/ANALYTICS_PLAN.md` §7) 전에 사이트에 GA 등을 설치하지 않는다(T3)
6. 작업 PC의 파일은 지워도 된다: 모든 작업물이 `main`에 있다(HANDLER §10). 저장소에 없는 것은 `client_secret.json`(Blogger OAuth)과 각종 키뿐이며, 필요하면 Google Cloud Console·GitHub Secrets에서 다시 준비한다

### 남은 이슈 / 확인할 점
- **독립 검증 수행(서브에이전트, 2026-10-20)**: 익명 공격 경로는 찾지 못했다(작성자 권한 확인·기본 브랜치 체크아웃·`pull_request_target` 미사용·워크플로 주입 없음·경로 이탈 없음은 유지). 다만 요청자 텍스트와 AI 패치가 사후 검사를 통과하는 경로가 있어 **D-17(높음)~D-23**으로 등록했고, 같은 날 **D-17~D-22는 코드로 해결**(디코드·압축 텍스트 기준 검사, Liquid·`<script>` 블록 불변, 미열거 태그, AI 패치 비율·외부 링크 제한, OWNER 가드 fail closed, 로그·코멘트·커밋 문자열 한 줄화, 이슈별 concurrency, 양식 마커 줄 단위 인식) 회귀 테스트 20개(`tests/test_edits_review.py`)를 추가했다. **D-23은 일부만 해결** — 줄 끝(LF→CRLF)만 바뀐 PR이 PASS로 보이는 문제, 작업 전체에 노출되는 쓰기 토큰, 명세 `output.comment_on_reject` 미사용이 남았다. 수정이 Actions에서 동작하는지는 아직 관측하지 못했다
- D-03(Chance 봇 글 0건) 원인은 아직 미확인(Actions 로그 필요). D-11(OAuth 7일)·D-08(내부 문서 공개)·D-09(오래된 브랜치)는 사용자 조치

---

## [2026-10-20] Claude – 풀오토 아키텍처·가이드라인·가드레일 구축 (총괄)

**작업자**: Claude (총괄 역할)  
**대상**: 공통  
**등급**: T2 (워크플로·코어 변경 — 독립 검증은 아직 없음, '남은 이슈' 참고)  
**목적**: Chance·Blogger를 사용자 개입 없이 운영하고 블로그를 설정 추가만으로 늘릴 수 있는 구조, 여러 AI가 같은 목표로 일하는 규칙, 보안 가드레일을 만든다

### 변경 사항
- **가이드 체계**: `AGENTS.md`(+ `CLAUDE.md`·`GEMINI.md`·`.github/copilot-instructions.md`), `docs/CHARTER`·`ARCHITECTURE`·`ENGINEERING_GUIDE`·`SECURITY_GUARDRAILS`·`DEFECT_REGISTER`, PR 템플릿. HANDLER·AI_COLLAB·README에 연결
- **코어 `pipeline/`**: 레지스트리(`blogs.json`)·프로필, 게이트(파싱·HTML 정화·정책·중복), 주제 선정(시드 + LLM 확장 + 쿨다운 + 교차 중복), LLM 폴백·재시도, Blogger 어댑터(멱등 재시도), 러너(`python -m pipeline.run`), 매트릭스(`pipeline.plan`), 감시 규칙(`health`)
- **Blogger 파이프라인 대체**: `blogger_generator.py`는 호환 래퍼. 구 코드의 결함(구형 모델, 무검증 즉시 게시, 고정 주제 반복, 교차 중복 없음)을 제거(D-04)
- **워크플로**: `blogger.yml` 재작성(매트릭스·최소 권한·`|| true` 제거), `chanceblog.yml`에 새 커밋 시 Pages 배포 dispatch(D-02)와 `google-genai>=2,<3` 범위 추가, `pages.yml` timeout, 신규 `guardrails.yml`(CI)·`watchdog.yml`(일 1회, 문제일 때만 이슈)
- **검증기** `scripts/validate_repo.py`: 비밀·워크플로 보안·레지스트리/문서 드리프트·광고 표면 무승인 변경·이슈 양식↔워크플로 계약 등
- 로컬 절대경로·사용자명은 문서에 쓰지 않음

### 검증 증거
- `python -m unittest discover -s tests`: 149개 통과 (Python 3.12, 로컬). CI의 3.10/3.12 매트릭스는 push 후 확인 필요
- `python scripts/validate_repo.py`: 오류 0건, 경고 2건(D-01 CONTRACT-1, D-08 EXPOSE-1 — 의도적으로 열려 있음)
- `actionlint` 1.7.12: 워크플로 전체 0건 (격리 venv)
- `vermin`: 코드 최소 Python 3.7 (CI 3.10과 호환)
- **실행하지 못한 것**: Actions 실행(Blogger Generate 수동 실행, 배포 dispatch, 워치독) — 이 환경에서 직접 실행할 수 없음 → '남은 이슈'

### 다음 AI에게 남기는 주의사항
1. 모든 AI는 `AGENTS.md`를 먼저 읽는다. 변경 등급(T0~T3), 광고 표면·비밀·자동 push 규칙을 지킨다
2. Blogger 첫 게시 전에 사용자가 OAuth 동의 화면을 "프로덕션"으로 바꿔야 한다(D-11)
3. 미해결 결함은 `docs/DEFECT_REGISTER.md`. 특히 D-01(이슈 이미지 흐름 회귀 + LLM 편집 코드)은 Phase 2에서 T2로 처리
4. Chance 엔진(`generator.py`)은 이번에 손대지 않았다(최소 diff 원칙). Phase 3에서 `pipeline/`으로 이관
5. 이 구조는 푸시 이후 처음 Actions에서 돌아간다. 첫 결과가 나오면 `docs/DEFECT_REGISTER.md` 하단 관측 체크리스트로 확인하고 결과를 WORKLOG에 남길 것

### 남은 이슈 / 확인할 점
- push 후 Actions: Guardrails 초록, 내일 02:00 UTC Blogger Generate 첫 스케줄 실행, 다음 봇 커밋에서 Pages 배포 dispatch 확인
- 독립 검증(다른 AI 세션)이 이번 T2 변경을 `docs/ENGINEERING_GUIDE.md` §9 체크리스트로 한 번 확인하면 좋다
- 사용자 조치: OAuth 프로덕션 전환·token·Secrets, `_config.yml` exclude(D-08), 오래된 브랜치 정리(D-09)

---

## [2026-10-20] Claude – 로컬 폴더(KCY)를 공식 저장소 작업 폴더로 전환

**작업자**: Claude  
**대상**: 공통  
**목적**: HANDLER.md P0(로컬 폴더 통합) 이행 — 내려받아 둔 복사본을 `shine88pc/chanceblog` main 추적 저장소로 전환

### 변경 사항
- 로컬 작업 폴더(`KCY`)를 git 저장소로 전환 (`origin` = `https://github.com/shine88pc/chanceblog.git`, `main`이 `origin/main` 추적, 기준 커밋 `313dc5c`). 파일 내용은 그대로 두고 `git reset`으로 인덱스만 main에 맞춤
- main에 있으나 로컬에 없던 `_posts/`(16개) 복원 (`auto_sync.bat`도 복원했으나 아래 사유로 제거)
- 로컬 파일 9개(`_layouts/*`, `_includes/*`, `.github/editorial/*`, `.github/skills/humanize/*`, `scripts/get_blogger_token.py`)는 줄 끝이 `\r\r\n`으로 이중 변환돼 있었음. 줄 끝을 정규화하면 main과 내용이 동일함을 확인한 뒤 main 기준으로 복구
- `client_secret.json.json` → `client_secret.json` 이름 변경 (`scripts/get_blogger_token.py`가 이 이름을 찾음). 내용은 열어보지 않음
- `.gitignore` 신규: `client_secret*.json`, `token*.json`, `.env` (main에는 `.gitignore`가 없었음)
- `auto_sync.bat` 제거 (사용자가 판단을 위임). 30초마다 `git add .` → 커밋 → `main` push를 검토 없이 반복해 비밀 파일·미완성 편집·삭제가 공개 저장소에 그대로 올라갈 위험이 있고, 문서·워크플로 어디에서도 참조하지 않는 스크립트였음. 복구: `git show 313dc5c:auto_sync.bat`
- 로컬 전용이던 `인수인계/이슈_기반_게시글_이미지_수정_인수인계.md`를 원문 그대로 저장소에 추가 (이전 AI 세션 작성본)
- HANDLER.md 갱신: §0 현재 상태, §1 루트 랜딩 저장소, §2 완료 표, §3 P0 완료·P1 현황·P2, §7 주의, §8 인수인계 문, §10 다른 PC에서 이어받기, §11 브랜치·이전 사본 현황
- 이 clone에만 git 작성자 정보를 설정하고, 변경을 4개 커밋(`.gitignore` / `auto_sync.bat` 제거 / 인수인계 문서 / HANDLER·WORKLOG)으로 나눠 `main`에 push

### 다음 AI에게 남기는 주의사항
1. `auto_sync.bat`(검토 없는 자동 push)은 제거했다. 같은 동작의 스크립트·예약 작업을 사용자 확인 없이 다시 만들지 말 것. 다른 폴더에서 이 사본을 돌리고 있다면 중단할 것.
2. `shine88pc/shine88pc.github.io`는 별도 저장소(루트 랜딩 `index.html`·`README.md`·`robots.txt`, Google Ads 스크립트 커밋 있음). README상 글·블로그의 원본은 `chanceblog`이며 HANDLER.md §1에 반영했다.
3. 이 PC는 시스템 설정이 `core.autocrlf=true`다. 작업 폴더 파일은 CRLF가 정상이고 저장소에는 LF로 저장되므로 `autocrlf`를 끄지 말 것(끄면 거의 모든 파일이 수정으로 보인다).
4. git 작성자 정보는 이 clone(`KCY`)에만 저장소 로컬로 설정했다. 다른 폴더·PC에서 clone하면 커밋 전에 따로 설정할 것.
5. 사용자는 작업 PC의 파일을 외부로 반출할 수 없어 다른 PC에서 작업을 이어받는다. 새 PC에서는 HANDLER.md §10을 따를 것.
6. 이전 로컬 사본(미커밋 변경 있음)과 `feature/image-fix-20261019-0000` 브랜치(`index.html` −608줄)는 낡았으므로 열어서 push·병합하지 말 것 (HANDLER.md §11).
7. `blogger.yml` 첫 스케줄 실행은 2026-10-21 02:00 UTC(KST 11시) 예정이며 아직 실행 이력이 없다. 실행되면 `_blogger_drafts/`·`blogger_history.json`이 main에 커밋되므로 작업 전 `git pull --rebase`.

### 남은 이슈 / 확인할 점
- 작업 전 `git pull --rebase origin main` (봇이 `main`에 직접 커밋함)
- `feature/image-fix-20261019-0000`·`backup/issue-template-$TS` 브랜치를 지울지 결정 (사용자)
- Blogger Generate 첫 실행 결과 확인 (Actions 탭)
- Blogger refresh token 발급: `pip install google-auth-oauthlib` → `python scripts/get_blogger_token.py` (브라우저 동의가 필요해 사용자 직접 실행) → 출력값을 GitHub Secrets에 등록

---

## [2026-10-20] Grok – HANDLER.md 신설 (폴더 통합·멀티 AI 규칙)

**작업자**: Grok  
**대상**: 공통  
**목적**: 여러 AI·로컬 폴더 불일치 문제를 막기 위한 중앙 핸들러 문서 작성 및 필독 체계 강화

### 변경 사항
- **HANDLER.md** 신규
  - 완료 작업 현황
  - 조치 필요 사항 (P0 로컬 폴더 1개로 통합, VS Code 동기화, Secrets, 주제 충돌 등)
  - 작업 전 필수 확인 파일 목록
  - 작업 후 WORKLOG/HANDLER 기록 의무
  - 금지 사항
  - **GPT 복붙용 인수인계 문** 포함
- **README.md** — 필독 순서에 HANDLER.md를 1번으로 추가

### 사용자·다음 AI 조치 (P0)
1. GitHub `main`을 clone/pull 한 **공식 폴더 하나만** 사용
2. VS Code는 그 폴더만 Open Folder
3. 작업 전 `git pull`, 작업 후 커밋·push
4. `client_secret.json`은 공식 폴더 루트, 커밋 금지
5. GPT 세션 시작 시 HANDLER.md §8 블록 전달 권장

### 다음 AI에게 남기는 주의사항
1. 작업 시작 전 HANDLER → AI_COLLAB → WORKLOG 필수
2. 로컬 경로를 추측하지 말고 사용자가 연 폴더가 git remote 공식 저장소인지 확인
3. Blogger API Secrets는 사용자 등록 전제

### 남은 이슈
- 로컬 폴더 통합 (사용자)
- Blogger Secrets / token 발급 (사용자)
- 주제 충돌 방지, 초안 품질, AdSense

---

## [2026-10-20] Grok – Blogger API 코드 연동 완료 (Secrets 대기)

**작업자**: Grok  
**대상**: Blogger  
**목적**: API 게시 코드·가이드·워크플로 구현. 실게시는 Secrets 후.

---

## [2026-10-20] Grok – Blogger 생성 워크플로·초안·전략·프롬프트

이전 항목: blogger.yml, blogger_generator, BLOGGER_PROMPT, 듀얼 전략, AI 협업 체계.

---

## 로그 작성 가이드 (모든 AI 공통)

```markdown
## [YYYY-MM-DD] AI이름 – 작업 제목

**작업자**: GPT / Grok / Claude 등  
**대상**: Chance_Blog / Blogger / 공통  
**목적**: 한 줄 요약

### 변경 사항
- ...

### 다음 AI에게 남기는 주의사항
1. ...

### 남은 이슈 / 확인할 점
- ...
```
