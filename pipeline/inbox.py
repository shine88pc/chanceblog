"""확인 필요 모음(운영 인박스) 규칙 — 순수 함수(I/O 없음: 네트워크 없이 테스트한다).

운영자가 해야 할 일·확인할 일을 한 목록으로 모은다. 입력은 Snapshot(열린 이슈·PR과 CI 상태, 워크플로 실행, 실행 주석,
환경 플래그, 블로그 레지스트리·이력, 조회 실패 기록), 출력은 Item 목록과 마크다운이다.
GitHub 읽기·쓰기와 이슈 관리는 scripts/ops_inbox.py 가 맡는다. 설명서: docs/OPS_INBOX.md

수준(level)
  action  지금 해야 할 일 — 사람이 손대야 풀린다(병합·승인·시크릿 등록·실패 원인 확인). 새로 생기면 코멘트(@멘션)로 알린다.
  check   확인하면 좋은 것 — 급하지 않거나 사실 확인이 필요한 것(경고·조회 실패·오래된 PR). 알림은 가지 않는다.
  info    참고 — 현황(블로그별 마지막 글 등)과 진행 중인 것.

초안 현황(2026-10-27, 작업요청서 5 PR-B): 채널별로 발행을 기다리는 초안을 한 표로 보여 준다. 초안 모델 — 초안 1건 = 이슈 1개 또는 PR 1개,
라벨 `초안` + `채널:<채널 라벨>`(채널 라벨은 레지스트리 channel.label), 쓰지 않을 초안은 라벨 `폐기` 또는 닫기. 열린 초안(이슈·PR)이 새로 생기면
action(코멘트 알림), 3일 넘게 열려 있으면 check. 초안 PR 은 검사·병합 상태와 무관하게 초안 항목(draft:<번호>:wait·stale) 하나로만 보이고 열린 PR 규칙의 줄은 항상 뺀다
(R2, 2026-11-09 — 같은 PR 이 두 줄이 되지 않고, 상태가 바뀔 때마다 id 가 달라져 알림이 되풀이되지도 않게. 충돌·검사 실패는 그 줄의 설명 문구로만 알린다). Blogger 는 이력의 draft_uploaded 를 센 값이다 — Snapshot.published(scripts/ops_inbox.py 가
블로그 공개 피드로 확인한 게시된 글 번호)가 있으면 이미 게시한 글은 빼고(이슈 #89), 없으면 공개 여부를 몰라 대략치다.
표는 항목(Item)이 아니라 render() 의 board 인자로 본문 위쪽에 들어간다.

오래된 항목과 의도된 정지(2026-11-11, docs/OPS_INBOX.md §10): 이미 처리된 것과 일부러 멈춘 상태가 '지금 해야 할 일'로 보이지 않게 분류만 고친다(공개 글·초안·설정을 바꾸지 않는다).
  ① 병합됐거나 닫힌 PR 은 '병합 필요' 항목을 만들지 않고, 병합됐거나 닫힌 가지의 승인 대기 실행(Snapshot.branch_prs)도 뺀다. PR 을 못 찾았거나 조회가 실패했으면 예전처럼 보인다.
  ② 일시정지 변수가 켜져 있고 정책 파일(inbox_policy)에 의도된 정지의 이유·재개 조건·결정 근거가 있으면 '참고: 계획된 일시정지'로 보이고, 재개 Gate 통과가 적혀 있을 때만 '재개 승인' 항목이 생긴다.
  ③ 멈춘 채널(mode off)이거나 전체 정지이면 그 채널의 초안은 '정지 전에 생성된 초안'(유지·검토·폐기 중 선택)이고 게시·발행을 권하는 문구를 쓰지 않는다. 표도 같다.
  ④ Blogger 초안은 6시간 넘게 공개되지 않았다는 사실만으로 '게시 검토'가 되지 않는다 — 활성 채널·정지 아님·품질 Gate 통과·건강/안전 차단 없음·사람 검토 가능이 명시적으로 모두 긍정일 때만 action,
     아니면 '참고: 초안 대기(검토 조건 미확인)'. ⑤ 계절·행사 철이 지난 이슈 초안(티스토리·네이버 패키지 초안)은 '폐기 또는 재생성 검토'(check) — PR 초안(Chance 승인 흐름)은 새 초안 알림을 지키려고 이 판정에서 뺀다. ⑥ 정책 파일의 운영자 결정(유지·폐기 후 닫기 권장·무시)을 반영한다.
정책 파일이 없거나(Snapshot.policy 가 None) 이 규칙이 닿지 않는 입력(열린 PR·살아 있는 가지의 승인 대기·정지 아님·활성 채널)은 예전과 글자 하나 다르지 않다.

운영 알림이 조용히 사라지지 않게(2026-11-22, L7, docs/OPS_INBOX.md §11): ① 켜진 허용 목록 제공처의 약관 점검 기한이 14일 안으로 다가오면 check 항목(terms_items — 계산은 pipeline/terms_deadline.py),
지났거나 기한이 없으면 action 항목(id terms:<제공처>:soon·expired·missing)으로 알린다(Snapshot.source_terms 가 None 이면 예전과 글자 하나 다르지 않다). 허용 목록을 읽었으면 같은 사실의 워치독 이슈(SOURCE_TERMS_*)는 싣지 않는다.
② 열린 이슈를 쪽 넘겨 읽다 상한에 닿으면 조회 실패 항목('issues_cap')이 생긴다 — 읽기는 scripts/ops_inbox.py 몫이다.

보안: 외부에서 온 텍스트(PR 제목·주석 문구·이슈 제목·이력 사유)는 ext() 로 한 줄로 접고, 비밀 값 모양을 가리고, '@'·'<'·'&' 를
전각으로 바꾸고, 링크 문법 문자를 바꾸고, '::'·'##[' 를 풀어 쓰고, 끝의 역슬래시를 지운다(뒤에 붙는 ']'·'**' 를 이스케이프해 링크·굵은 글씨를 깨므로).
렌더러는 한 번 더 같은 안전망(safe_text)을 거친다.
링크는 숫자 id 로 직접 만들며 API 가 준 URL 은 쓰지 않는다. 이 이슈는 공개 저장소의 공개 이슈이므로 수익·방문 수치와
비밀 값은 싣지 않는다(docs/SECURITY_GUARDRAILS.md G-O7).
"""
import hashlib
import re
import urllib.parse
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from typing import Optional

from pipeline import draft_labels, inbox_policy, terms_deadline
from pipeline.console import one_line
from pipeline.llm import mask
from pipeline.state import KST

# ----------------------------------------------------------------------------
# 상수(기본값). 규칙의 근거와 한계는 docs/OPS_INBOX.md
# ----------------------------------------------------------------------------
ISSUE_TITLE = "[운영] 확인 필요 모음"      # 워치독 이슈 접두 '[Watchdog]' 와 겹치지 않는다
LABEL = "ops-inbox"
LABEL_COLOR = "fbca04"
LABEL_DESCRIPTION = "운영 확인 필요 모음(자동 관리)"
OWN_WORKFLOW = "ops-inbox.yml"            # 이 모음을 만드는 워크플로(자기 자신의 실행은 점검하지 않는다)
BOT_LOGIN = "github-actions[bot]"
WATCHDOG_PREFIX = "[Watchdog]"
TRUSTED_ASSOCIATIONS = ("OWNER", "MEMBER", "COLLABORATOR")

LEVEL_ACTION, LEVEL_CHECK, LEVEL_INFO = "action", "check", "info"
LEVELS = (LEVEL_ACTION, LEVEL_CHECK, LEVEL_INFO)
SECTION_TITLES = {LEVEL_ACTION: "지금 해야 할 일", LEVEL_CHECK: "확인하면 좋은 것", LEVEL_INFO: "참고"}

RUN_WINDOW_HOURS = 48          # 워크플로 실행은 최근 48시간만 본다
RUNS_PER_FILE = 10             # 워크플로 파일마다 최근 10건
ANNOTATION_RUNS_PER_FILE = 3   # 경고(주석)는 파일마다 최근 성공 실행 3건까지만 읽는다(API 호출 절약)
PR_STALE_DAYS = 3              # 이보다 오래 열린 PR 은 수준을 check 이상으로 올린다
DRAFT_WAIT_DAYS = 7            # Blogger 초안함에 올라간 글은 7일 안의 것만 '게시 대기'로 센다(공개 피드로 이미 게시한 글을 빼고, 올린 직후 DRAFT_REMIND_AFTER_HOURS 안의 것도 뺀다)
APPROVAL_ITEMS_MAX = 5
WARNING_MESSAGES_MAX = 3       # 워크플로 하나의 경고 문구는 서로 다른 것 3개까지만 나열한다
BODY_LIMIT = 58000             # 보이는 본문은 이 길이까지만. 뒤에 붙는 표식(알린 id 80개 × 80자 + 구분자 ≈ 6,530자)을 더해도 GitHub 이슈 본문 한도(65,536자) 안이다
SUMMARY_LIMIT = 500000         # 실행 요약은 사실상 자르지 않는다(같은 마크다운)
COMMENT_ITEMS_MAX = 8
MARKER_IDS_MAX = 80

# 초안 모델(docs/OPS_INBOX.md §3-1): 초안 1건 = 이슈 1개 또는 PR 1개. 라벨 `초안`(대기) + `채널:<채널 라벨>`(어느 채널의 글인가), 쓰지 않을 초안은
# 라벨 `폐기` 또는 닫기(닫기 = 발행 완료 또는 폐기). 라벨이 저장소에 없으면 scripts/ops_inbox.py 가 만든다(이름·색·설명은 아래 값으로 고정).
# 이름·색·설명은 초안을 만드는 쪽(Chance 승인 PR·티스토리·네이버 초안 이슈)과 함께 pipeline/draft_labels.py 한 곳에서 읽는다(R2-5, 2026-11-09)
DRAFT_LABEL = draft_labels.DRAFT_LABEL
DISCARD_LABEL = draft_labels.DISCARD_LABEL
CHANNEL_LABEL_PREFIX = draft_labels.CHANNEL_LABEL_PREFIX
CHANNEL_LABEL_COLOR = draft_labels.CHANNEL_COLOR
DRAFT_LABEL_SPECS = draft_labels.BASE_LABELS       # (라벨 이름, 색, 설명)
LABEL_NAME_MAX = draft_labels.LABEL_NAME_MAX            # GitHub 라벨 이름 길이 한도
DRAFT_STALE_DAYS = 3           # 이보다 오래 열려 있는 초안은 action 에서 check 로 내린다(PR_STALE_DAYS 와 같은 값)
DRAFT_BRANCH_PREFIX = "ai/draft/"       # Chance 승인 흐름의 초안 브랜치 이름 머리(pipeline/drafts.py 의 BRANCH_PREFIX 와 같은 값 — 이 모듈은 순수 함수라 drafts 를 가져오지 않고, tests/test_draft_followups.py 가 같은지 지킨다)
DRAFT_WINDOW_DAYS = 14         # 초안 현황의 Blogger 칸은 초안함 업로드 기록 중 이 기간 안의 것만 센다(게시 여부는 scripts/ops_inbox.py 가 블로그 공개 피드로 확인해 넘긴다 — 못 읽으면 대략치)
DRAFT_REMIND_AFTER_HOURS = 6   # 게시 확인을 마친 Blogger 초안은 올린 지 이 시간이 지나도 공개 글에 안 보일 때만 '게시 대기' action 으로 센다 — 올린 직후에는 러너가 이미 텔레그램으로 '발행 대기'를 알렸다
BOARD_ROWS_MAX = 12            # 초안 현황 표의 최대 줄 수(레지스트리 채널 + 레지스트리에 없는 채널의 초안)
FINISHED_BRANCH_STATES = ("merged", "closed")      # 승인 대기 실행의 가지 PR 이 이 상태이면 그 실행은 이미 처리된 것이라 모음에 싣지 않는다(Snapshot.branch_prs). 'open' 이거나 모르면(키 없음) 예전처럼 싣는다
FINISHED_PULL_STATES = ("closed", "merged")        # 열린 PR 규칙이 건너뛰는 PR 상태(normalize_pull 의 state). 병합됐으면 merged 표시(True)가 따로 있다
BANNER_MAX = 300               # render() 의 맨 위 안내 한 줄의 길이
RESUME_SHOWN = 3               # 계획된 일시정지 항목에 보여 주는 재개 조건의 수(나머지는 '외 N가지')
RESUME_SHOWN_CHARS = 36        # 재개 조건 하나를 보여 줄 때의 길이(항목 설명은 DETAIL_MAX 420자 안에 들어가야 잘리지 않는다)
PLANNED_PAUSE_LONG_DAYS = 21   # 계획된 일시정지가 정책 파일의 시작일(since)부터 이 일수를 넘으면 '정지가 길어졌어요 — 재개 조건을 점검하세요' 확인 항목(check)을 더한다(표시만, D10)
BOARD_TITLE_MAX = 24           # 표 안의 글 제목 길이
DRAFT_TITLE_MAX = 80           # 항목 제목 안의 글 제목 길이

TITLE_MAX, DETAIL_MAX, HINT_MAX, MESSAGE_MAX = 110, 420, 260, 150

PUBLISH_STAGE = ("posted", "draft", "generated_unpublished", "publish_failed", "draft_uploaded")
PACKAGE_STATUS = "package_issued"      # 티스토리·네이버 초안 패키지(GitHub 이슈 1개)를 만든 이력 상태(pipeline/run.py). 공개된 글이 아니라 운영자가 복사해 발행할 초안이다
IGNORED_CONCLUSIONS = ("cancelled", "skipped", "neutral", "stale", "action_required")     # 최근 완료 실행을 고를 때 건너뛴다(승인 대기는 성공도 실패도 아니다)
PULL_EVENTS = ("pull_request", "pull_request_target")     # 이 이벤트의 실행은 head 저장소가 이 저장소일 때만 센다(포크 PR 의 head 브랜치가 main 이어도 섞이지 않게)
FAILED_CONCLUSIONS = ("failure", "timed_out", "startup_failure")
_CONCLUSION_LABELS = {"failure": "실패", "timed_out": "시간 초과", "startup_failure": "시작 실패"}
_CI_LABELS = {"pass": "통과", "fail": "실패", "pending": "진행 중", "none": "기록 없음", "unknown": "알 수 없음"}

# 조회 실패 기록의 소스 이름 → 화면 문구 / 그 소스가 만드는 action 항목 id 접두(조회 실패 때 '해소된 것'으로 오해하지 않으려고 쓴다)
SOURCE_LABELS = {
    "issues": "열린 이슈 목록", "issues_cap": "열린 이슈 목록(일부만 읽음)", "pulls": "열린 PR 목록", "pull_details": "PR 검사·병합 상태",
    "runs": "워크플로 실행 기록", "approvals": "승인 대기 실행", "annotations": "실행 경고(주석)",
    "history": "블로그 이력 파일", "registry": "블로그 레지스트리", "drafts": "열린 초안(이슈·PR) 목록",
    "published": "Blogger 게시 확인(블로그 공개 피드)", "approval_prs": "승인 대기 실행의 PR 상태(가지 이름으로 조회)",
    "source_terms": "허용 목록(약관 점검 기한)",
}
SOURCE_PREFIXES = {
    "issues": ("watchdog:",), "issues_cap": ("watchdog:",), "pulls": ("pr:",), "pull_details": ("pr:",), "runs": ("run:",),
    "approvals": ("approve:",), "history": ("blogger:",), "registry": ("blogger:",), "drafts": ("draft:",), "published": ("blogger:",),
    "approval_prs": ("approve:",), "source_terms": ("terms:",),
}

# 플랫폼(GitHub)이 거의 모든 실행에 붙이는 안내성 주석 — 우리 스크립트가 남긴 것이 아니라서 check 로 올리지 않고 '참고' 한 줄로 합친다.
# 실제 문구(2026-10-25 모든 실행): warning "Node.js 20 is deprecated. The following actions target Node.js 20 but are being forced to
# run on Node.js 24: actions/checkout@v4, actions/setup-python@v5 …" / notice "The ubuntu-latest label will migrate to Ubuntu 26
# beginning October 19, 2026 …". 새 종류가 소음으로 보이면 여기에 정규식을 더하고 tests/test_ops_inbox.py 의 PlatformNoticeTest 에 그 문구를 넣는다.
PLATFORM_NOISE = (
    re.compile(r"(?i)\bnode\.js\s*\d+\b"),                      # Node.js 20 is deprecated … forced to run on Node.js 24 ('Node 18' 처럼 .js 가 없는 우리 쪽 문구는 소음이 아니다)
    re.compile(r"(?i)\bwill migrate\b"),                        # The ubuntu-latest label will migrate to Ubuntu 26 …
    re.compile(r"github\.blog/changelog/"),                     # GitHub 공지(changelog) 링크
    re.compile(r"actions/runner-images"),                       # 러너 이미지 공지 링크
    re.compile(r"(?i)\b(?:set-output|save-state|set-env|add-path)\b.*\bdeprecat"),
    # 지원 종료 예고(deprecated)는 플랫폼 용어(액션·러너·ubuntu·Node)가 함께 있을 때만 — 우리 코드의 deprecated 경고(예: 모델 이름)는 남긴다
    re.compile(r"(?is)(?=.*\bdeprecat)(?=.*(?:\bactions?/|\brunner|\bubuntu|\bnode\b|github actions))"),
)
PLATFORM_LEVELS = ("warning", "notice")      # 이 수준의 플랫폼 문구만 모은다(우리 쪽 notice 는 무시)

EMPTY_TEXT = "지금 확인할 것이 없습니다. 새로 해야 할 일이 생기면 이 이슈에 코멘트로 알려 드립니다."

_ID_RE = re.compile(r"^[a-z0-9_.:]{1,80}$")
_KEY_RE = re.compile(r"^[a-z][a-z0-9_]{1,30}$")
_ENV_RE = re.compile(r"^[A-Z][A-Z0-9_]{2,63}$")
_ROLE_RE = re.compile(r"^[a-z][a-z0-9_]{0,30}$")
_SHA_RE = re.compile(r"^[0-9a-f]{40}$")
_REPO_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]{0,38}/(?!\.+$)[A-Za-z0-9._-]{1,100}$")
_LOGIN_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})$")
_SEVERITY_RE = re.compile(r"심각도[\s*:：]*(critical|warning)", re.IGNORECASE)
_TRUE = ("1", "true", "yes", "on")


# ----------------------------------------------------------------------------
# 외부 텍스트 무력화
# ----------------------------------------------------------------------------
_NO_LIMIT = 10 ** 9      # one_line 에 '자르지 않음'을 알리는 큰 수
# 글자 순서를 뒤집어 속이는 제어 문자(U+200E·U+200F·U+202A~U+202E·U+2066~U+2069). 소스에 보이지 않는 문자를 넣지 않으려고 코드 포인트로 쓴다.
_BIDI_CODEPOINTS = (0x200E, 0x200F, *range(0x202A, 0x202F), *range(0x2066, 0x206A))
_BIDI_RE = re.compile("[" + "".join(chr(c) for c in _BIDI_CODEPOINTS) + "]")
# 알림·HTML·링크 문법을 무력화하는 전각 문자(보이는 모양은 거의 같다): ＠ U+FF20, ＜ U+FF1C, ＆ U+FF06, ［ U+FF3B, ］ U+FF3D
_SAFE_MAP = str.maketrans({"@": chr(0xFF20), "<": chr(0xFF1C), "&": chr(0xFF06)})
_EXT_MAP = str.maketrans({"[": chr(0xFF3B), "]": chr(0xFF3D), "`": "'"})


def _clip(text, limit):
    if limit is None or len(text) <= limit:
        return text
    return text[:max(limit - 1, 0)].rstrip() + "…"


def fold(text, limit=300):
    """외부 유래 문자열을 로그에 넣을 한 줄로 접는다(길이는 limit 이하, 줄이면 끝에 '…'). limit=None 이면 자르지 않는다.

    pipeline.console.one_line 을 쓴다: 줄을 바꾸는 모든 문자(개행·단독 CR·U+2028·U+2029·U+0085·탭)와 그 밖의 제어 문자는 공백으로,
    연속 공백은 하나로 줄이고, 워크플로 명령 표기 '::' 와 로그 서식 표기 '##[' 는 어디에 있든 풀어 쓴다(러너는 줄 맨 앞 '::' 를
    명령으로 읽는다). 여기에 더해 글자 순서를 뒤집어 속이는 제어 문자(bidi)를 지운다."""
    return one_line(_BIDI_RE.sub("", "" if text is None else str(text)), _NO_LIMIT if limit is None else limit)


def safe_text(text, limit=300):
    """GitHub(이슈·코멘트·실행 요약)에 인용해도 알림·HTML 주석·명령이 되지 않는 한 줄 텍스트.

    '@' 는 전각 '＠' 로 바꿔 다른 사람에게 멘션 알림이 가지 않게 하고(문자 참조 '&#64;' 도 멘션이 되므로 '&' 도 전각으로),
    '<' 는 전각 '＜' 로 바꿔 HTML 태그·주석(표식 위조)을 막는다. 멘션과 표식은 이 모듈이 직접 붙인다."""
    return _clip(fold(text, None).translate(_SAFE_MAP), limit)


_TRAILING_RE = re.compile(r"[\\\s]+\Z")


def ext(text, limit=120):
    """외부에서 온 값을 항목에 넣을 때 쓴다: 비밀 값 모양을 가리고, safe_text 에 더해 링크 문법([ ])과 코드 스팬(`)을 무력화한다.
    끝의 역슬래시(와 그 앞 공백)는 지운다 — 이 글 바로 뒤에는 늘 마크다운 기호(링크 글 뒤의 ']', 굵은 글씨의 '**')가 붙는데 역슬래시가 그것을 이스케이프하면
    링크·굵은 글씨가 깨져 보인다(주소는 안전하고 모양만 깨진다). 줄여서 '…' 로 끝나는 글에는 해당 없다."""
    raw = "" if text is None else mask(str(text))
    return _TRAILING_RE.sub("", _clip(safe_text(raw, None).translate(_EXT_MAP), limit))


_URL_RE = re.compile(r"^https://(?:github\.com|www\.blogger\.com)/[A-Za-z0-9._~:/?#@!$*+,;=%\-]*$")


def safe_url(url):
    """github.com·blogger.com 의 단순한 https 주소만 링크로 쓴다(공백·괄호·꺾쇠 따위가 있으면 링크를 만들지 않는다)."""
    text = str(url or "")
    return text if _URL_RE.fullmatch(text) else ""


def is_truthy(value):
    return str(value or "").strip().lower() in _TRUE


def is_valid_repo(repo):
    """'소유자/저장소' 형식인가(링크를 만드는 데 쓰므로 '..' 같은 값은 거른다)."""
    return bool(_REPO_RE.fullmatch(str(repo or "")))


def _as_int(value):
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _slug(text, limit=48):
    return re.sub(r"[^a-z0-9_.]+", "_", str(text).lower()).strip("_")[:limit] or "x"


def _aware(dt):
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def kst_date(now):
    """now(datetime, 시간대가 없으면 UTC)의 한국 날짜. 정책 파일의 날짜(시작일·결정일)와 일시정지 기간을 이 날짜로 본다."""
    return _aware(now).astimezone(KST).date()


def parse_time(value):
    """GitHub·이력의 ISO-8601 시각 → UTC aware datetime. 읽을 수 없으면 None('Z' 는 Python 3.10 도 읽도록 바꿔서 해석)."""
    if isinstance(value, datetime):
        return _aware(value)
    if not isinstance(value, str) or len(value.strip()) <= 10:      # 날짜만 있는 값은 시각이 아니다
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        return _aware(datetime.fromisoformat(text))
    except ValueError:
        return None


def fmt_kst(moment):
    return moment.astimezone(KST).strftime("%Y-%m-%d %H:%M") + " KST"


# ----------------------------------------------------------------------------
# 항목·입력
# ----------------------------------------------------------------------------
@dataclass(frozen=True)
class Item:
    """운영 인박스의 한 줄. id 는 같은 사실이면 항상 같아야 한다(새 알림 판정·표식에 쓴다): 소문자·숫자·_ . : 만 허용."""
    id: str
    level: str
    title: str
    detail: str = ""
    url: str = ""
    hint: str = ""
    since: Optional[datetime] = None

    def __post_init__(self):
        if self.level not in LEVELS:
            raise ValueError(f"알 수 없는 수준: {self.level!r}")
        if not _ID_RE.fullmatch(self.id):
            raise ValueError(f"항목 id 형식이 올바르지 않습니다: {self.id!r}")


@dataclass
class Snapshot:
    """한 번의 점검에서 읽은 사실 전부(규칙의 유일한 입력). 모든 필드는 비어 있어도 된다."""
    now: datetime
    repo: str                                               # "소유자/저장소"
    issues: list = field(default_factory=list)              # 열린 이슈(GitHub 이슈 객체 — 필요한 필드만 읽는다)
    pulls: list = field(default_factory=list)               # normalize_pull() 이 만든 열린 PR
    runs: dict = field(default_factory=dict)                # 워크플로 파일 이름 → 최근 실행 목록(GitHub 실행 객체)
    approvals: list = field(default_factory=list)           # 승인 대기(action_required) 실행
    annotations: dict = field(default_factory=dict)         # 실행 id(int) → 주석 목록(GitHub 주석 객체)
    paused: bool = False                                    # PIPELINE_PAUSE
    blogs: list = field(default_factory=list)               # 레지스트리 블로그(기본값 병합본)
    histories: dict = field(default_factory=dict)           # 블로그 key → 이력 목록
    failures: list = field(default_factory=list)            # [(소스 이름, 사유)] 조회 실패
    notes: list = field(default_factory=list)               # [(id, 문구)] 참고 안내(예: 일부만 확인함)
    workflow_names: dict = field(default_factory=dict)      # 워크플로 파일 이름 → 그 파일의 최상위 name(체크아웃한 파일에서 읽음). 실행(run)의 name 은 run-name 이라 쓰지 않는다
    drafts: list = field(default_factory=list)              # normalize_draft() 가 만든 열린 `초안` 이슈·PR(라벨 초안이 붙은 것). 읽지 못했으면 failures 에 ('drafts', 사유)
    published: Optional[dict] = None                        # Blogger 블로그 key → 공개 피드에서 읽은 게시된 글 번호 집합(None 이면 읽지 못함). dict 가 아니면 이번 점검은 게시 확인을 하지 않은 것(이력만 센 대략치)
    branch_prs: dict = field(default_factory=dict)          # 승인 대기 실행의 head 가지 이름 → 그 가지 PR 의 상태('open'·'merged'·'closed'). scripts/ops_inbox.py 가 가지마다 한 번 조회해 넣는다. 키가 없으면(PR 을 못 찾음·조회 실패) 모르는 것이라 그 승인 대기는 숨기지 않는다
    branch_pr_heads: Optional[dict] = None                  # 가지 이름 → 그 가지의 병합됐거나 닫힌 PR 들의 head 커밋(40자 소문자 16진)의 집합. scripts/ops_inbox.py 가 넣는다 — 실행의 head_sha 가 이 집합에 있을 때만 그 승인 대기를 뺀다(같은 이름의 가지에 새 커밋이 오른 경우를 숨기지 않게, D2). None 이면 커밋을 안 보고 가지 이름만 본다(옛 호출·시험)
    policy: Optional[object] = None                         # inbox_policy.Policy(운영자 결정 데이터). None 이면 정책 파일이 없거나 올바르지 않은 것 — 예전 동작(의도된 정지·운영자 결정 없음)
    source_terms: Optional[list] = None                     # 허용 목록 파일(pipeline/source_registry.json)의 providers 배열(JSON 을 읽은 값) — 켜진 제공처의 약관 점검 기한을 보는 입력(L7, D-360). None 이면 읽지 않았거나 파일이 없는 것(예전과 같다 — 읽지 못한 때는 failures 에 ('source_terms', 사유))
    pause_unknown: bool = False                             # PIPELINE_PAUSE 의 값이 켜짐·꺼짐 어느 쪽도 아니라 정지로 읽고 있다(pipeline/pause.py UNKNOWN — 2차 검증 BP2S-2). True 이면 paused 도 True 여야 하고 확인 항목 `pause:unknown` 이 하나 더 붙는다


# ----------------------------------------------------------------------------
# 규칙 1: 워치독 이슈
# ----------------------------------------------------------------------------
def trusted_author(issue):
    """이슈 작성자가 github-actions 봇이거나 저장소 소유자·멤버·협업자인가(낯선 사람이 같은 제목으로 위장하는 것을 막는다)."""
    login = str((issue.get("user") or {}).get("login") or "")
    return login == BOT_LOGIN or str(issue.get("author_association") or "") in TRUSTED_ASSOCIATIONS


def _watchdog_message(body):
    """워치독 이슈 본문의 '문제 설명' 문단(심각도 줄 바로 다음 문단). 없으면 빈 문자열."""
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", str(body or "").replace("\r\n", "\n").replace("\r", "\n")) if p.strip()]
    for index, paragraph in enumerate(paragraphs):
        if "심각도" in paragraph:
            return paragraphs[index + 1] if index + 1 < len(paragraphs) else ""
    return ""


def watchdog_items(issues, repo_url, hide_titles=()):
    """열린 `[Watchdog] …` 이슈 → 심각(critical)=action, 경고(warning)=check. 심각도를 읽지 못하면 action(놓치는 쪽이 더 위험하다).
    제목만 같은 낯선 사람의 이슈는 걸러낸다(작성자가 github-actions 봇이거나 저장소 소유자·멤버·협업자일 때만).
    hide_titles 에 든 제목의 워치독 이슈는 싣지 않는다 — 모음이 같은 사실을 직접 아는 때(허용 목록을 읽었을 때의 약관 점검 기한, terms_items)에 같은 일이 두 줄이 되지 않게, 그리고 기한을 갱신한 직후
    아직 안 닫힌 낡은 이슈가 새 알림으로 되살아나지 않게(L7, D-360). 기본값은 아무것도 숨기지 않는다."""
    out = []
    for issue in issues:
        if not isinstance(issue, dict) or "pull_request" in issue:
            continue
        title = str(issue.get("title") or "")
        number = _as_int(issue.get("number"))
        if not title.startswith(WATCHDOG_PREFIX) or number is None or not trusted_author(issue):
            continue
        if title in hide_titles:
            continue
        match = _SEVERITY_RE.search(str(issue.get("body") or ""))
        severity = match.group(1).lower() if match else "critical"
        warning = severity == "warning"
        message = ext(_watchdog_message(issue.get("body")), 220) or "이슈 본문을 확인하세요."
        detail = f"{'경고' if warning else '심각'} · {message}"
        out.append(Item(
            id=f"watchdog:{number}", level=LEVEL_CHECK if warning else LEVEL_ACTION,
            title=f"워치독 알림 — {ext(title[len(WATCHDOG_PREFIX):].strip(), 80)}",
            detail=detail, url=f"{repo_url}/issues/{number}", since=parse_time(issue.get("created_at")),
            hint="이슈를 열어 내용을 확인하세요. 문제가 해소되면 워치독이 이슈를 자동으로 닫고 이 목록에서도 사라집니다."))
    return out


TERMS_DOC = "docs/SOURCE_POLICY.md"
TERMS_HINT = ("약관을 다시 읽어 허용 목록(pipeline/source_registry.json)의 점검 기한(snapshot.expires_at)을 갱신해야 합니다 — 약관 판독은 사람이 하고 그 변경은 운영자 승인이 필요하니 AI 에게 요청하세요. "
              "갱신하면 이 항목은 자동으로 사라집니다.")


def terms_items(source_terms, today, repo_url):
    """켜진 허용 목록 제공처의 약관 점검 기한 → 항목(L7, D-360). 순수 계산은 pipeline/terms_deadline.py 가 한다(오늘은 값으로 받는다).
    기한이 14일 안으로 다가온 것(기한 당일 포함)은 check — 미리 알리는 경고라 알림(코멘트·텔레그램)은 가지 않는다. 이미 지났거나 기한이 없는 것은 action — 그 제공처는 이미 ACTIVE 가 아니라
    자동 글감에서 빠졌고(구조화 글이 만들어지지 않는다) 사람이 약관을 다시 읽어야 풀린다. id 가 상태마다 달라 '다가옴 → 지남' 으로 바뀌면 새 알림이 간다.
    항목 글에는 남은·지난 날 수를 넣지 않는다(기한 날짜만) — 같은 상태의 본문이 날마다 바뀌지 않게 하는 이 모듈의 원칙(시각·경과 시간을 넣지 않는다)이다. 마지막 날만 따로 말한다.
    source_terms 가 None(읽지 않았거나 파일이 없음)이면 아무것도 싣지 않는다. 제공처 이름은 파일의 글이라 ext() 로 한 줄로 접는다."""
    if source_terms is None:
        return []
    out = []
    url = f"{repo_url}/blob/main/{TERMS_DOC}"
    for notice in terms_deadline.notices(source_terms, today):
        who = ext(notice.name or notice.provider_id, 60)
        if notice.state == terms_deadline.EXPIRING:
            when = "오늘이 마지막 날입니다(당일까지 유효)" if notice.days_left == 0 else "당일까지 유효합니다"
            out.append(Item(
                id=f"terms:{notice.provider_id}:soon", level=LEVEL_CHECK, title=f"약관 점검 기한이 다가옵니다 — {who}",
                detail=f"점검 기한 {notice.expires_at} — {when}. 기한이 지나면 이 제공처는 자동 글감에서 빠져 구조화 글이 만들어지지 않습니다.", url=url, hint=TERMS_HINT))
        elif notice.state == terms_deadline.EXPIRED:
            out.append(Item(
                id=f"terms:{notice.provider_id}:expired", level=LEVEL_ACTION, title=f"약관 점검 기한이 지났습니다 — {who}",
                detail=f"점검 기한 {notice.expires_at} 이 지나 이 제공처는 지금 자동 글감에서 빠져 있습니다(구조화 글이 만들어지지 않습니다).", url=url, hint=TERMS_HINT))
        else:
            out.append(Item(
                id=f"terms:{notice.provider_id}:missing", level=LEVEL_ACTION, title=f"약관 점검 기한을 읽을 수 없습니다 — {who}",
                detail="켜진 제공처인데 점검 기한(snapshot.expires_at)이 없거나 날짜로 읽을 수 없어 ACTIVE 가 될 수 없고, 지금 자동 글감에서 빠져 있습니다.", url=url, hint=TERMS_HINT))
    return out


# ----------------------------------------------------------------------------
# 규칙 2: 열린 PR
# ----------------------------------------------------------------------------
def summarize_checks(check_runs):
    """헤드 커밋의 check-runs → 'pass' | 'fail' | 'pending' | 'none'.
    실패가 하나라도 있으면 fail, 끝나지 않은 것이 있으면 pending, 끝난 것 중 성공이 있고 실패가 없으면 pass.
    취소·오래됨만 있으면 none(기록 없음). 건너뜀·중립은 통과로 본다."""
    runs = [c for c in (check_runs or []) if isinstance(c, dict)]
    if not runs:
        return "none"
    conclusions = [c.get("conclusion") for c in runs]
    if any(x in FAILED_CONCLUSIONS for x in conclusions):
        return "fail"
    if any(c.get("status") != "completed" or x in (None, "action_required") for c, x in zip(runs, conclusions)):
        return "pending"
    return "pass" if "success" in conclusions else "none"


def normalize_pull(raw, detail=None, check_runs=None, error=""):
    """GitHub 응답(목록의 PR 하나·상세·헤드 커밋의 check-runs)을 규칙이 읽는 평평한 dict 로 바꾼다."""
    raw = raw if isinstance(raw, dict) else {}
    detail = detail if isinstance(detail, dict) else {}
    head = raw.get("head") if isinstance(raw.get("head"), dict) else {}
    base = raw.get("base") if isinstance(raw.get("base"), dict) else {}
    head_repo = head.get("repo") if isinstance(head.get("repo"), dict) else None
    base_repo = base.get("repo") if isinstance(base.get("repo"), dict) else None
    fork = head_repo is None or (base_repo is not None and head_repo.get("full_name") != base_repo.get("full_name"))
    user = raw.get("user") if isinstance(raw.get("user"), dict) else {}
    mergeable = detail.get("mergeable")
    merged_flag = detail.get("merged")                      # 상세(GET /pulls/번호)가 있으면 그 값이 가장 새롭다. 없으면 목록의 merged_at 으로 본다
    merged = merged_flag if isinstance(merged_flag, bool) else bool(detail.get("merged_at") or raw.get("merged_at"))
    return {
        "number": _as_int(raw.get("number")), "title": raw.get("title"), "author": user.get("login"),
        "association": raw.get("author_association"), "created_at": raw.get("created_at"),
        "draft": bool(raw.get("draft")), "head_ref": head.get("ref"), "fork": fork,
        "ci": summarize_checks(check_runs) if check_runs is not None else "unknown",
        "mergeable": mergeable if isinstance(mergeable, bool) else None,
        "mergeable_state": str(detail.get("mergeable_state") or "").lower(), "error": str(error or ""),
        "state": str(detail.get("state") or raw.get("state") or "").lower(), "merged": merged,
    }


_PULL_COPY = {
    "ready": ("병합하면 됩니다", "검사(CI)가 모두 통과했고 충돌이 없습니다.",
              "PR 코멘트의 변경 범위 검사 결과를 먼저 확인하세요(경고여도 검사는 초록으로 보입니다). 이상이 없고 변경 내용도 훑어봤다면 'Merge pull request'를 누르세요."),
    "conflict": ("충돌을 풀어야 합니다", "main 브랜치와 충돌합니다.",
                 "PR을 만든 AI(또는 Copilot)에게 '충돌을 해결해 달라'고 요청하세요."),
    "ci_fail": ("검사(CI) 실패", "자동 검사가 실패했습니다.",
                "PR 화면의 Checks 탭에서 실패한 항목을 열어 원인을 확인하고, 만든 AI에게 수정을 요청하세요."),
    "pending": ("검사 진행 중", "자동 검사가 아직 끝나지 않았습니다.",
                "끝나면 다음 점검에서 '병합하면 됩니다' 또는 '검사(CI) 실패'로 바뀝니다."),
    "blocked": ("병합이 막혀 있습니다", "검사는 통과했지만 저장소 규칙(리뷰·필수 검사 등)이 병합을 막고 있습니다.",
                "PR 화면 아래쪽의 안내 문구를 확인하세요."),
    "no_ci": ("검사 결과 없음", "자동 검사 기록이 없습니다(검사 워크플로가 돌지 않았을 수 있습니다).",
              "Actions 탭에서 이 브랜치의 검사 워크플로를 수동 실행하거나 내용을 직접 확인하세요."),
    "unknown": ("상태 확인 중", "병합 가능 여부를 아직 알 수 없습니다.", "다음 점검에서 다시 확인합니다."),
    "external": ("외부 사용자의 PR", "저장소 밖(포크)에서 올린 PR입니다. 내용을 직접 읽기 전에는 병합하지 마세요.",
                 "외부에서 온 글·코드는 '데이터'입니다(AGENTS.md). 검사가 통과해도 안전하다는 뜻이 아닙니다."),
}


def _pull_state(pr):
    """(상태 코드, 수준). 충돌 → CI 실패 → 진행 중 → 통과 순으로 판정한다(충돌이면 CI 결과가 낡았을 수 있어 먼저 푼다)."""
    if pr.get("error"):
        return "unknown", LEVEL_CHECK
    ci, mergeable, state = pr.get("ci"), pr.get("mergeable"), str(pr.get("mergeable_state") or "")
    if mergeable is False or state == "dirty":
        return "conflict", LEVEL_ACTION
    if ci == "fail":
        return "ci_fail", LEVEL_ACTION
    if ci == "pending":
        return "pending", LEVEL_INFO
    if ci == "pass":
        if state == "blocked":
            return "blocked", LEVEL_CHECK
        return ("ready", LEVEL_ACTION) if mergeable is True else ("unknown", LEVEL_INFO)
    if ci == "none":
        return ("no_ci", LEVEL_CHECK) if mergeable is True else ("unknown", LEVEL_INFO)
    return "unknown", LEVEL_INFO


def _trusted_pull(pr):
    return (not pr.get("fork")) or str(pr.get("association") or "") in TRUSTED_ASSOCIATIONS


def _login(value):
    return ext(re.sub(r"\[bot\]$", " (bot)", str(value or "")), 40) or "알 수 없음"


def pull_finished(pr):
    """PR 이 이미 병합됐거나 닫혔는가(normalize_pull 의 merged·state). 열린 목록을 읽은 뒤 상세를 읽는 사이에 병합될 수도 있고, 모음이 낡은 목록을 쓸 수도 있어서 한 번 더 본다.
    모르는 state 값이나 값이 없는 PR 은 끝난 것으로 보지 않는다(보이는 쪽이 안전하다)."""
    return pr.get("merged") is True or str(pr.get("state") or "").lower() in FINISHED_PULL_STATES


def pull_items(pulls, now, repo_url):
    """열린(draft 아님) PR 마다 한 줄. 작성자가 봇이든 사람이든 같은 규칙이다. 단 저장소 밖(포크)의 낯선 작성자 PR 은
    '병합하면 됩니다'를 안내하지 않고 확인 항목(check)으로만 올린다. 3일 넘게 열린 PR 은 info → check 로 올리고 문구를 덧붙인다.
    이미 병합됐거나 닫힌 PR(pull_finished)은 '병합 필요' 항목을 만들지 않는다."""
    out = []
    for pr in pulls:
        if not isinstance(pr, dict) or pr.get("draft") or pull_finished(pr):
            continue
        number = _as_int(pr.get("number"))
        if number is None:
            continue
        if not _trusted_pull(pr):
            state, level = "external", LEVEL_CHECK
        else:
            state, level = _pull_state(pr)
        label, message, hint = _PULL_COPY[state]
        if pr.get("error") and state == "unknown":
            message = f"PR 검사·병합 상태를 조회하지 못했습니다({ext(pr['error'], 120)})."
        created = parse_time(pr.get("created_at"))
        stale = created is not None and now - created > timedelta(days=PR_STALE_DAYS)
        if stale and level == LEVEL_INFO:
            level = LEVEL_CHECK
        context = [f"작성 {_login(pr.get('author'))}"]
        if pr.get("head_ref"):
            context.append(f"브랜치 {ext(pr.get('head_ref'), 50)}")
        context.append(f"검사 {_CI_LABELS.get(pr.get('ci'), _CI_LABELS['unknown'])}")
        detail = f"{message} ({' · '.join(context)})" + (f" · {PR_STALE_DAYS}일 넘게 열려 있음" if stale else "")
        out.append(Item(
            id=f"pr:{number}:{state}", level=level, since=created, url=f"{repo_url}/pull/{number}",
            title=f"PR #{number} {label} — {ext(pr.get('title'), 70)}", detail=detail, hint=hint))
    return out


# ----------------------------------------------------------------------------
# 규칙 3: 워크플로 실행(실패·경고·승인 대기)
# ----------------------------------------------------------------------------
def _is_noise(message):
    return any(rx.search(message) for rx in PLATFORM_NOISE)


_ACTION_REF_RE = re.compile(r"\b([A-Za-z0-9][\w.-]*/[\w.-]+)@([\w.-]*\w)")   # actions/checkout@v4 → ('actions/checkout', 'v4')
_WORKFLOW_FILE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,80}\.ya?ml$")


def workflow_file(path):
    """실행의 path(예: .github/workflows/pages.yml, 끝에 @refs/… 가 붙기도 한다) → 파일 이름(pages.yml). 알 수 없으면 빈 문자열."""
    base = str(path or "").split("@", 1)[0].rsplit("/", 1)[-1]
    return base if _WORKFLOW_FILE_RE.fullmatch(base) else ""


def _repo_of(repo_url):
    return str(repo_url).rpartition("github.com/")[2]


def foreign_pull_run(run, repo):
    """저장소 밖(포크)에서 온 풀 리퀘스트가 일으킨 실행인가: event 가 pull_request·pull_request_target 이고 head 저장소가 이 저장소가 아니거나 알 수 없다.
    포크 PR 의 head 브랜치가 main 이면 'main 브랜치의 실행'에 섞여 들 수 있어(API 가 막아 주는지는 확인하지 못했다) 방어적으로 거른다.
    다른 이벤트(schedule·push·workflow_dispatch 등)는 head 저장소를 보지 않는다."""
    if not isinstance(run, dict) or run.get("event") not in PULL_EVENTS:
        return False
    head = run.get("head_repository")
    name = head.get("full_name") if isinstance(head, dict) else None
    return not (isinstance(name, str) and name.lower() == str(repo).lower())


def _platform_item(texts, repo_url):
    """플랫폼 안내성 주석(문구 목록)을 한 줄로 합친다: 몇 종인지, 어떤 액션인지, 예시 문구 하나.

    어느 워크플로·어느 실행에서 나왔는지는 싣지 않고 링크도 저장소의 Actions 화면(고정 주소)으로 둔다 — 싣는 순간 다른 워크플로가 돌 때마다
    본문이 바뀌어 이슈를 계속 다시 쓰게 된다(알림은 없어도 수정 이력·쓰기 호출이 늘고 '바로 한 번 더 실행하면 변경 없음'이 깨진다).
    같은 문구 집합이면 입력 순서와 상관없이 항상 같은 항목이다(같은 종류의 문구는 글자 순으로 앞선 것, 예시는 접은 문구 순으로 가장 앞의 것)."""
    kinds, actions = {}, set()
    for text in texts:
        key = fold(text, 400).lower()
        kinds[key] = min(kinds[key], text) if key in kinds else text
        actions.update(_ACTION_REF_RE.findall(text))
    parts = []
    if actions:
        # '@' 는 멘션으로 읽힐 수 있어 공백으로 쓰고, 커밋 해시(40자)로 고정된 액션은 앞 7자만 보인다
        parts.append("액션: " + ", ".join(f"{ext(repo, 40)} {ref[:7] if _SHA_RE.fullmatch(ref) else ext(ref, 12)}" for repo, ref in sorted(actions)))
    parts.append(f"예: “{ext(kinds[min(kinds)], 110)}”")
    return Item(
        id="run:platform_notice", level=LEVEL_INFO, url=f"{repo_url}/actions",
        title=f"GitHub Actions 플랫폼 경고 {len(kinds)}종 — {'액션 버전 갱신 필요' if actions else '플랫폼 변경 예고'}, 당장은 발행에 영향 없음",
        detail=" · ".join(parts),
        hint="우리 스크립트가 남긴 경고가 아니라 GitHub 가 모든 실행에 붙이는 안내입니다. 액션 버전을 올리는 변경을 AI에게 요청하면 됩니다(지금 할 일은 없습니다).")


def _run_time(run):
    return parse_time(run.get("created_at"))


_WORKFLOW_FAILURE_ID_RE = re.compile(r"^run:[^:]+:failed$")


def is_workflow_failure(item):
    """'워크플로 실패 — …' action 항목인가(run_items 가 최근 48시간 안 가장 최근 완료 실행이 실패인 워크플로 파일마다 만드는 id `run:<파일 슬러그>:failed`).
    텔레그램 알림에서는 기본으로 이 항목을 빼되(2026-12-30 운영자 요청 — pipeline/notify.py ENV_OPS_WORKFLOW_FAILURE_ALERT), 이슈 본문·코멘트에는 그대로 싣는다."""
    return bool(_WORKFLOW_FAILURE_ID_RE.fullmatch(str(getattr(item, "id", "") or "")))


def run_items(runs_by_file, annotations, now, repo_url, own=OWN_WORKFLOW, names=None):
    """워크플로 파일마다 main 브랜치의 최근 실행(48시간 창)을 보고 항목을 만든다. 이 모음 자신의 실행·취소·건너뜀·승인 대기는 무시한다.

    - 항목 제목의 워크플로 이름은 names(파일 이름 → 그 파일의 최상위 name)에서 가져온다. 실행(run)의 name 은 run-name 이라 실행마다 다르고
      (연습 여부·이슈 번호 등), 이름을 바꾸기 전에 만든 실행의 옛 이름도 이력에 섞여 있다. 이름을 읽지 못한 파일은 파일 이름으로 보인다.
    - 포크 PR 이 일으킨 실행(foreign_pull_run)은 판단에서 뺀다(그 head 브랜치가 main 이어도 main 의 실패·성공으로 섞이지 않게).
    - 가장 최근 완료 실행이 failure/timed_out/startup_failure → action(연속 실패 횟수와 시작 시각 포함)
    - 성공 실행의 주석(annotations)에 warning 수준 문구가 있으면 → check(서로 다른 문구 3개까지, 한 줄로 접어서). 주석을 읽은
      실행(annotations 에 id 가 있는 실행)만 본다.
    - 플랫폼이 붙이는 안내성 주석(PLATFORM_NOISE, warning·notice 수준)은 check 가 아니라 모든 워크플로를 통틀어 info 한 줄로 합친다
      (몇 종인지·어떤 액션인지·예시 문구). 어느 워크플로·실행인지는 싣지 않는다(다른 워크플로가 돌 때마다 본문이 바뀌므로). info 라서 새 action 알림 대상이
      아니다. 우리 쪽 notice 는 무시한다."""
    items, platform = [], []
    names = names if isinstance(names, dict) else {}
    repo = _repo_of(repo_url)
    for file in sorted(runs_by_file):
        if file == own:
            continue
        runs = [r for r in (runs_by_file.get(file) or [])
                if isinstance(r, dict) and _run_time(r) is not None and now - _run_time(r) <= timedelta(hours=RUN_WINDOW_HOURS)
                and not foreign_pull_run(r, repo)]
        runs.sort(key=_run_time, reverse=True)
        completed = [r for r in runs if r.get("status") == "completed" and r.get("conclusion") not in IGNORED_CONCLUSIONS]
        name = ext(names.get(file) or file, 60)
        slug = _slug(file)

        if completed and completed[0].get("conclusion") in FAILED_CONCLUSIONS:
            streak = []
            for run in completed:
                if run.get("conclusion") not in FAILED_CONCLUSIONS:
                    break
                streak.append(run)
            newest = streak[0]
            kind = _CONCLUSION_LABELS.get(newest.get("conclusion"), "실패")
            items.append(Item(
                id=f"run:{slug}:failed", level=LEVEL_ACTION, title=f"워크플로 실패 — {name}",
                detail=f"가장 최근 실행이 {kind}했습니다({file})" + (f" · 연속 {len(streak)}회" if len(streak) > 1 else ""),
                url=f"{repo_url}/actions/runs/{_as_int(newest.get('id')) or 0}", since=_run_time(streak[-1]),
                hint="실행 화면에서 빨간 단계의 로그를 확인하세요(이 링크를 AI에게 주고 원인 분석을 요청할 수 있습니다)."))

        successes = [r for r in completed if r.get("conclusion") == "success"]
        scanned = [r for r in successes if _as_int(r.get("id")) in annotations]
        hits = []
        for run in scanned:
            messages = []
            for ann in annotations.get(_as_int(run.get("id"))) or []:
                level = ann.get("annotation_level") if isinstance(ann, dict) else None
                text = str(ann.get("message") or ann.get("title") or "").strip() if level in PLATFORM_LEVELS else ""
                if not text:
                    continue
                if _is_noise(text):
                    platform.append(text)
                elif level == "warning":
                    messages.append(text)
            if messages:
                hits.append((run, messages))
        if hits:
            shown, seen = [], set()
            for _run, messages in hits:
                for message in messages:
                    key = fold(message, MESSAGE_MAX).lower()
                    if key not in seen and len(shown) < WARNING_MESSAGES_MAX:
                        seen.add(key)
                        shown.append(f"“{ext(message, MESSAGE_MAX)}”")
            items.append(Item(
                id=f"run:{slug}:warn", level=LEVEL_CHECK, title=f"실행은 성공했지만 경고가 있습니다 — {name}",
                detail=f"경고 문구: {' / '.join(shown)} (확인한 성공 실행 {len(scanned)}회 중 {len(hits)}회)",
                url=f"{repo_url}/actions/runs/{_as_int(hits[0][0].get('id')) or 0}", since=_run_time(hits[-1][0]),
                hint="초록 체크여도 글이 올라가지 않았거나 일부 단계를 건너뛴 경우가 있습니다. 경고 문구와 실행 요약을 확인하세요."))
    if platform:
        items.append(_platform_item(platform, repo_url))
    return items


def approval_runs(runs, own=OWN_WORKFLOW):
    """승인 대기(action_required) 실행 중 번호를 읽을 수 있고 이 모음 자신의 것이 아닌 것. approval_items 와 scripts/ops_inbox.py 의 '가지 PR 상태 조회'가 같은 실행을 센다."""
    out = []
    for run in runs:
        if not isinstance(run, dict) or _as_int(run.get("id")) is None:
            continue
        if run.get("status") != "action_required" and run.get("conclusion") != "action_required":
            continue
        path = str(run.get("path") or "")
        if path == own or path.endswith("/" + own):
            continue
        out.append(run)
    return out


def approval_run_finished(run, repo, states, heads=None):
    """이 승인 대기 실행이 이미 병합됐거나 닫힌 PR 에 딸린 것이라 모음에 싣지 않아도 되는가(오래된 승인 대기를 운영자 작업으로 보이지 않게).
    states(실행의 head 가지 이름 → 그 가지 PR 의 상태)에서 그 가지가 병합됐거나 닫혔고 **그 PR 의 실행이 틀림없을 때만** 참이다 — 틀림없지 않으면 거짓(보이는 쪽이 안전하다, D2):
    ① 포크에서 온 PR 의 실행이거나 head 저장소를 모르면(foreign_pull_run) 이 저장소의 같은 이름 가지와 상관이 없다 ② heads(가지 이름 → 끝난 PR 들의 head 커밋 집합)가 있으면 실행의
    head_sha 가 그 집합에 있어야 한다 — 같은 이름의 가지에 새 커밋이 올라온 경우는 새 일이다. heads 가 None 이면 커밋을 안 보고 가지 이름만 본다."""
    branch = run.get("head_branch")
    if not isinstance(branch, str) or states.get(branch) not in FINISHED_BRANCH_STATES:
        return False
    if foreign_pull_run(run, repo):
        return False
    if heads is None:
        return True
    sha = str(run.get("head_sha") or "").lower()
    return bool(_SHA_RE.fullmatch(sha)) and sha in (heads.get(branch) or ())


def approval_items(runs, repo_url, own=OWN_WORKFLOW, names=None, branch_states=None, branch_heads=None):
    """승인 대기(action_required) 실행 → action 'Approve and run'. 같은 커밋의 실행은 한 항목으로 묶고 최대 5개만 보여 준다.
    워크플로 이름은 실행의 path 가 가리키는 파일의 최상위 name(names)을 먼저 쓰고, 그 파일을 모르면 실행의 name 을 쓴다.
    branch_states(실행의 head 가지 이름 → 그 가지 PR 의 상태 'open'·'merged'·'closed')에서 병합됐거나 닫힌 가지의 실행은 이미 처리된 것이라 싣지 않는다(approval_run_finished — 포크 PR 의 실행·
    그 PR 의 커밋이 아닌 실행은 빼지 않는다). 가지 상태를 모르면(키 없음·조회 실패·PR 없음) 예전처럼 싣는다 — 확인하지 못한 승인 대기를 숨기지 않는다."""
    names = names if isinstance(names, dict) else {}
    states = branch_states if isinstance(branch_states, dict) else {}
    heads = branch_heads if isinstance(branch_heads, dict) else None
    repo = _repo_of(repo_url)
    groups = {}
    for run in approval_runs(runs, own):
        if approval_run_finished(run, repo, states, heads):
            continue
        sha = str(run.get("head_sha") or "")
        key = sha[:7] if _SHA_RE.fullmatch(sha) else f"r{run['id']}"
        groups.setdefault(key, []).append(run)

    def oldest(key):
        times = [t for t in (_run_time(r) for r in groups[key]) if t]
        return (min(times).timestamp() if times else float("inf"), key)

    keys = sorted(groups, key=oldest)
    items = []
    for key in keys[:APPROVAL_ITEMS_MAX]:
        group = sorted(groups[key], key=lambda r: r["id"])
        titles = ", ".join(sorted({ext(names.get(workflow_file(r.get("path"))) or r.get("name") or r.get("path") or "워크플로", 40) for r in group})[:3])
        first = group[0]
        label = ext(first.get("display_title") or first.get("head_branch") or "이름 없음", 70)
        times = [t for t in (_run_time(r) for r in group) if t]
        items.append(Item(
            id=f"approve:{key}", level=LEVEL_ACTION, title=f"승인 대기(Approve and run) — {label}",
            detail=f"워크플로 {titles}가 승인을 기다립니다(브랜치 {ext(first.get('head_branch'), 40)}). 승인 전에는 검사가 시작되지 않습니다.",
            url=f"{repo_url}/actions/runs/{first['id']}", since=min(times) if times else None,
            hint="실행 화면의 'Approve and run workflows'를 누르면 시작됩니다. 모르는 사람이 올린 코드라면 읽어 보기 전에는 승인하지 마세요."))
    if len(keys) > APPROVAL_ITEMS_MAX:
        items.append(Item(
            id="approve:more", level=LEVEL_ACTION, title=f"승인 대기 실행이 {len(keys) - APPROVAL_ITEMS_MAX}건 더 있습니다",
            url=f"{repo_url}/actions", hint="Actions 탭에서 승인 대기 중인 실행을 확인하세요."))
    return items


# ----------------------------------------------------------------------------
# 규칙 4: 일시정지
# ----------------------------------------------------------------------------
def _resume_summary(conditions):
    """재개 조건 목록 → 앞의 RESUME_SHOWN 개를 짧게 이은 글(+ '외 N가지')."""
    shown = [ext(text, RESUME_SHOWN_CHARS) for text in conditions[:RESUME_SHOWN]]
    more = len(conditions) - len(shown)
    return " / ".join(shown) + (f" 외 {more}가지" if more > 0 else "")


_DAY_SHAPE_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")


def _pause_days(since, today):
    """정책 파일의 시작일(YYYY-MM-DD 모양만)부터 today(한국 날짜)까지 지난 일수. 읽을 수 없으면 None(파이썬 3.11 부터 fromisoformat 이 20261109 같은 모양도 읽으므로 모양을 먼저 본다)."""
    if not isinstance(since, str) or not _DAY_SHAPE_RE.fullmatch(since):
        return None
    try:
        return (today - date.fromisoformat(since)).days
    except ValueError:
        return None


PAUSE_UNKNOWN_TITLE = "변수 PIPELINE_PAUSE 의 값을 알 수 없어 정지로 읽고 있습니다 — 값을 고치거나 지우세요"


def pause_items(paused, repo_url, policy=None, today=None, unknown=False):
    """일시정지 변수가 켜져 있으면 항목 하나. 정책 파일(policy)에 '의도된 정지'(이유·재개 조건·결정 근거)가 있으면 지금 해야 할 일이 아니라 참고(`pause:planned`)로 보여 주고 해제를
    '바로 하기'로 권하지 않는다. 재개 Gate 통과가 적혀 있을 때만(`resume_gate_passed`) 별도의 '재개 승인'(`pause:resume_approval`, action)을 만든다.
    정책이 없거나(None) 의도된 정지로 선언되지 않았으면 예전 안내(`pause`, action)다.

    의도된 정지를 점검하는 확인 항목(check — 알림 없음, 표시만이고 변수·초안·설정을 바꾸지 않는다)이 둘 더 있다(D10): ① 정지가 켜져 있고 today(한국 날짜)를 받았으며 시작일(since)부터
    PLANNED_PAUSE_LONG_DAYS 일을 넘었으면 `pause:long`('정지가 길어졌어요 — 재개 조건을 점검하세요') ② 정책은 의도된 정지를 선언했는데 변수가 꺼져 있으면 `pause:unset`('실수로 해제했나요?').
    정책이 없거나 선언이 아니면 둘 다 없다(예전과 글자 하나 다르지 않다). 문구에는 경과 일수를 넣지 않는다(같은 항목은 항상 같은 글자 — 날마다 본문을 다시 쓰지 않게).

    unknown(2차 검증 BP2S-2, D-423): 변수 값이 켜짐도 꺼짐도 아니라 정지로 읽고 있으면(pipeline/pause.py 의 UNKNOWN — 오타 하나로도 발행이 멈춘다) 확인 항목(check — 알림 없음) `pause:unknown`
    '변수 PIPELINE_PAUSE 의 값을 알 수 없어 정지로 읽고 있습니다 — 값을 고치거나 지우세요' 가 위 항목들에 더해 정확히 하나 붙는다. 받은 값은 어디에도 싣지 않는다(비밀이 잘못 들어갔을 수 있다).
    변수가 켜져 있을 때(paused)만 붙고 기본값(False)이면 예전과 글자 하나 다르지 않다 — 방향(정지)·위 항목들·알림 개수는 바꾸지 않는다(워치독은 이 경우에도 일부러 조용하다)."""
    items = _pause_items(paused, repo_url, policy, today)
    if paused and unknown:
        items.append(Item(
            id="pause:unknown", level=LEVEL_CHECK, title=PAUSE_UNKNOWN_TITLE,
            detail=("저장소 변수 PIPELINE_PAUSE 의 값이 켜짐(1·true·yes·on)도 꺼짐(0·false·no·off·비움)도 아니라서, 안전한 쪽인 정지로 읽고 자동 발행을 멈추고 있습니다. "
                    "오타일 수 있습니다. 받은 값은 이 모음에 싣지 않습니다."),
            url=f"{repo_url}/settings/variables/actions",
            hint=("일부러 멈춘 것이라면 값을 true 로 고치세요. 다시 발행하려면 변수를 삭제(또는 false 로 변경)하세요. "
                  "이 모음은 변수를 바꾸지 않습니다.")))
    return items


def _pause_items(paused, repo_url, policy=None, today=None):
    """pause_items 의 본체 — 변수가 켜졌는지(paused)와 정책 파일의 선언만 본다(알 수 없는 값 항목은 붙이지 않는다)."""
    plan = getattr(policy, "planned_pause", None) if policy is not None else None
    declared = plan is not None and plan.declared
    if not paused:
        if not declared:
            return []
        return [Item(
            id="pause:unset", level=LEVEL_CHECK, title="정책 파일은 일시정지를 선언했는데 변수 PIPELINE_PAUSE 가 꺼져 있습니다 — 실수로 해제했나요?",
            detail=(f"정책 파일이 의도된 일시정지(이유: {ext(plan.reason, 110)} · 근거: {ext(plan.decision_ref, 110)} · {ext(plan.since, 12)}부터)를 선언하고 있는데 "
                    "저장소 변수 PIPELINE_PAUSE 는 꺼져 있어 자동 발행이 돌 수 있습니다."),
            hint=("일부러 재개한 것이라면 정책 파일의 일시정지 선언(planned_pause 의 active)을 끄는 변경을 AI 에게 요청하세요. "
                  "실수라면 변수 PIPELINE_PAUSE 를 true 로 다시 켜세요(이 모음은 변수를 바꾸지 않습니다)."))]
    if not declared:
        return [Item(
            id="pause", level=LEVEL_ACTION, title="자동 발행이 멈춰 있습니다 — 해제 방법",
            detail="저장소 변수 PIPELINE_PAUSE 가 켜져 있어 Chance·Blogger 자동 글 생성이 멈춰 있습니다.",
            url=f"{repo_url}/settings/variables/actions",
            hint="변수 PIPELINE_PAUSE 를 삭제(또는 false 로 변경)하면 다음 실행부터 다시 발행합니다. 일부러 멈춘 것이라면 그대로 두어도 됩니다.")]
    reason, ref, count = ext(plan.reason, 110), ext(plan.decision_ref, 110), len(plan.resume_conditions)
    if plan.resume_gate_passed:
        return [Item(
            id="pause:resume_approval", level=LEVEL_ACTION, title="재개 승인 필요 — 제한 재개 조건이 모두 통과했습니다",
            detail=f"일부러 멈춰 둔 자동 발행의 재개 조건 {count}가지가 모두 통과한 것으로 기록돼 있습니다. 정지 이유: {reason} · 근거: {ref}",
            url=f"{repo_url}/settings/variables/actions",
            hint=("재개는 운영자가 직접 정합니다 — 해제 점검표(재개 조건·제한 재개 잠금·16항목 증거 한 장 — 위치는 docs/OPS_INBOX.md 10-3절)를 확인한 뒤 "
                  "변수 PIPELINE_PAUSE 를 직접 삭제(또는 false 로 변경)하세요. 이 모음은 변수를 바꾸지 않습니다."))]
    out = [Item(
        id="pause:planned", level=LEVEL_INFO, title="참고: 계획된 일시정지 — 자동 발행 정지를 유지하는 중입니다",
        detail=f"이유: {reason} · 재개 조건 {count}가지: {_resume_summary(plan.resume_conditions)} · 근거: {ref} · {ext(plan.since, 12)}부터",
        hint=("일부러 켜 둔 정지입니다 — 해제하지 마세요. 재개 조건이 모두 통과했다고 정책 파일에 기록되면"
              "(AI 가 준비하고 운영자가 병합하는 변경) 재개 승인 항목으로 알립니다."))]
    days = _pause_days(plan.since, today) if today is not None else None
    if days is not None and days > PLANNED_PAUSE_LONG_DAYS:
        out.append(Item(
            id="pause:long", level=LEVEL_CHECK, title="계획된 일시정지가 길어졌어요 — 재개 조건을 점검하세요",
            detail=(f"{ext(plan.since, 12)}부터 {PLANNED_PAUSE_LONG_DAYS}일이 넘도록 자동 발행이 멈춰 있습니다. "
                    f"재개 조건 {count}가지: {_resume_summary(plan.resume_conditions)} · 근거: {ref}"),
            hint="계속 멈출지 재개할지는 운영자가 정합니다. 재개 조건을 점검하고 계속 멈추기로 했다면 그대로 두세요(이 모음은 변수·초안·설정을 바꾸지 않습니다)."))
    return out


# ----------------------------------------------------------------------------
# 규칙 5: 블로그 상태(게시 시크릿·정지·초안 대기) / 규칙 6: 현황
# ----------------------------------------------------------------------------
def _parse_day(value):
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def entry_moment(entry):
    """이력 항목의 (시각, 정밀도). 정밀도: 'time' 정확한 시각 / 'slot' 날짜+게시 슬롯 시(KST) / 'date' 날짜만. 읽을 수 없으면 None."""
    if not isinstance(entry, dict):
        return None
    moment = parse_time(entry.get("generated_at"))
    if moment:
        return moment, "time"
    day = _parse_day(entry.get("date"))
    if day is None:
        return None
    slot = entry.get("slot")
    if _as_int(slot) is not None and 0 <= slot <= 23:
        return datetime(day.year, day.month, day.day, slot, tzinfo=KST), "slot"
    return datetime(day.year, day.month, day.day, tzinfo=KST), "date"


def _missing_secret_names(reason, mapping):
    """'[SECRETS] 게시 시크릿 미등록: blog_id, client_id' → 레지스트리의 시크릿 '이름'(값이 아니다) 목록."""
    tail = reason.split(":", 1)[1] if ":" in reason else ""
    names = []
    for role in (t.strip() for t in tail.split(",")):
        env = mapping.get(role) if isinstance(mapping, dict) and _ROLE_RE.fullmatch(role) else None
        if isinstance(env, str) and _ENV_RE.fullmatch(env) and env not in names:
            names.append(env)
    return names


def _secrets_item(blog, key, name, history, repo_url):
    stage = [e for e in history if isinstance(e, dict) and e.get("status") in PUBLISH_STAGE]
    if not stage or stage[-1].get("status") != "generated_unpublished":
        return None
    reasons = stage[-1].get("reasons")
    reason = next((r for r in (reasons if isinstance(reasons, list) else []) if isinstance(r, str) and "[SECRETS]" in r), None)
    if reason is None:
        return None
    streak = []
    for entry in reversed(stage):
        if entry.get("status") != "generated_unpublished":
            break
        streak.append(entry)
    names = _missing_secret_names(reason, blog.get("secrets"))
    moment = entry_moment(streak[-1])
    return Item(
        id=f"blogger:{key}:secrets", level=LEVEL_ACTION, title=f"{name} 게시 설정(시크릿) 필요", since=moment[0] if moment else None,
        detail=(f"최근 {len(streak)}회 연속으로 글은 만들었지만 게시하지 못하고 저장소 초안으로만 남았습니다. "
                + (f"비어 있는 시크릿 이름: {', '.join(names)}." if names else "게시용 시크릿이 비어 있습니다.")),
        url=f"{repo_url}/settings/secrets/actions",
        hint="위 이름으로 저장소 시크릿을 등록하세요(값은 채팅·이슈에 적지 마세요). 발급 절차는 HANDLER.md §10.")


def _published_state(published, key):
    """('unchecked'|'ok'|'failed', 게시된 글 번호 집합). scripts/ops_inbox.py 가 블로그 공개 피드로 게시 여부를 확인해 넘긴 값(Snapshot.published)을 읽는다.
    published 가 dict 가 아니면 이번 점검은 확인하지 않은 것이다('unchecked' — 이력만 센 대략치). dict 에 키가 없으면 확인할 초안이 없어 읽지 않은 것이라
    'ok'(빈 집합), 값이 None 이거나 읽을 수 없는 모양이면 피드를 읽지 못한 것이다('failed')."""
    if not isinstance(published, dict):
        return "unchecked", frozenset()
    if key not in published:
        return "ok", frozenset()
    ids = published[key]
    if ids is None or isinstance(ids, (str, bytes)):
        return "failed", frozenset()
    try:
        return "ok", frozenset(str(i).strip() for i in ids if isinstance(i, (str, int)) and not isinstance(i, bool))
    except TypeError:
        return "failed", frozenset()


def _waiting_records(history, now, days, published_ids=frozenset()):
    """Blogger 이력의 draft_uploaded 중 days 일 안의 것 → [((시각, 정밀도), 이력 항목)]. 블로그 공개 피드에서 이미 보이는 글(post_id 가 published_ids 에 있음)은 뺀다.
    글 번호가 없는 항목은 게시 여부를 알 수 없어 센다. 시각을 읽을 수 없는 항목은 세지 않는다."""
    out = []
    for entry in history if isinstance(history, list) else []:
        moment = entry_moment(entry) if isinstance(entry, dict) and entry.get("status") == "draft_uploaded" else None
        if not moment or now - moment[0] > timedelta(days=days):
            continue
        post_id = str(entry.get("post_id") or "").strip()
        if post_id and post_id in published_ids:
            continue
        out.append((moment, entry))
    return out


def _waiting_entries(history, now, days, published_ids=frozenset()):
    """_waiting_records 의 시각만: [(시각, 정밀도)]."""
    return [moment for moment, _entry in _waiting_records(history, now, days, published_ids)]


REVIEWABLE_GAP = "사람 검토 가능 여부(블로그 공개 주소에서 아직 보이지 않는지)"


def _review_gaps(records, state):
    """Blogger 초안이 '게시 검토' 항목이 되려면 명시적으로 확인돼야 하는 조건 가운데 확인하지 못한 것의 이름(순서 고정). 모두 확인되면 빈 목록이다.
    ① 품질 Gate 통과 ② 건강·안전 차단 없음 — 이력 항목에 review_quality=pass·review_safety=clear 가 적혀 있어야 한다(inbox_policy). 모든 초안이 그래야 한다.
    ③ 사람 검토 가능 — 공개 피드를 읽어 아직 공개되지 않았음을 확인했고(state ok) 모든 초안에 글 번호가 있다. (채널 활성·정지 아님은 부르는 쪽이 이미 가렸다.)"""
    missing = {name for _moment, entry in records for name in inbox_policy.unconfirmed_review_conditions(entry)}
    gaps = [label for label, _key, _value in inbox_policy.REVIEW_LABELS if label in missing]
    if state != "ok" or not all(str(entry.get("post_id") or "").strip() for _moment, entry in records):
        gaps.append(REVIEWABLE_GAP)
    return gaps


def _drafts_item(key, name, history, now, published=None, paused=False, policy=None):
    state, published_ids = _published_state(published, key)
    if state == "failed":
        # 공개 피드를 읽지 못했다 — 게시했는지 모르는 채로 '게시 대기'를 새로 알리면 이미 게시한 글을 또 알릴 수 있다.
        # 조회 실패 항목이 대신 알리고, plan_notice 가 이전 blogger: id 를 이어 가서 복구 뒤에도 같은 항목이 새 알림이 되지 않는다.
        return None
    records = _waiting_records(history, now, DRAFT_WAIT_DAYS, published_ids)
    if state == "ok":
        # 올린 직후에는 러너가 이미 텔레그램으로 '발행 대기'를 알렸다. 확인을 마친 값은 그 알림을 되풀이하지 않도록
        # DRAFT_REMIND_AFTER_HOURS 가 지나도 아직 공개 글에 안 보이는 것만 센다(운영자가 그 사이에 게시했으면 한 번도 되풀이하지 않는다).
        records = [(moment, entry) for moment, entry in records if now - moment[0] >= timedelta(hours=DRAFT_REMIND_AFTER_HOURS)]
    if not records:
        return None
    waiting = [moment[0] for moment, _entry in records]
    count = len(waiting)
    item_id = f"blogger:{key}:drafts:{max(waiting).astimezone(KST).strftime('%Y%m%d%H%M')}"
    since = min(waiting)
    decision = inbox_policy.decision_for(policy, item_id)
    if decision is not None:
        # 운영자 결정(정책 파일)이 먼저다: ignore 는 싣지 않고, keep 은 참고, discard_close 는 확인 항목이다. 자동으로 지우거나 공개하지 않는다.
        if decision.kind == inbox_policy.DECISION_IGNORE:
            return None
        if decision.kind == inbox_policy.DECISION_KEEP:
            return Item(
                id=item_id, level=LEVEL_INFO, since=since, title=f"{name}: 초안 {count}건 유지 — 운영자 결정({decision.date})",
                detail=f"공개하지 않고 유지합니다(운영자 결정 {decision.date}) — {ext(decision.reason, 160)}",
                hint="지금 할 일은 없습니다. 방침이 바뀌면 결정(정책 파일)을 고치는 변경을 AI 에게 요청하세요.")
        return Item(
            id=item_id, level=LEVEL_CHECK, since=since, url="https://www.blogger.com/", title=f"{name}: 초안 {count}건 폐기 권장 — 운영자 결정({decision.date})",
            detail=f"운영자 결정 {decision.date} — {ext(decision.reason, 160)}",
            hint="Blogger 관리 화면의 '글'에서 해당 초안을 지우세요(이 모음은 자동으로 지우지 않습니다).")
    if paused:
        # 정지 중에 읽힌 초안은 정지 전에 만든 것이다 — 공개를 권하지 않고 유지·검토·폐기 중에서 고르게 한다.
        return Item(
            id=item_id, level=LEVEL_CHECK, since=since, title=f"{name}: 정지 전에 생성된 초안 {count}건 — 유지·검토·폐기 중 선택",
            detail=f"일시정지 중이라 지금 공개를 권장하지 않습니다. Blogger 초안함에 올린 글이 최근 {DRAFT_WAIT_DAYS}일 안에 {count}건 있습니다.",
            hint="그대로 두면 유지입니다. 읽어 보려면 Blogger 관리 화면의 '글'을 열고, 쓰지 않을 글은 그곳에서 지우세요(이 모음은 자동으로 지우지 않습니다).")
    gaps = _review_gaps(records, state)
    if not gaps:
        return Item(
            id=item_id, level=LEVEL_ACTION, since=since, url="https://www.blogger.com/", title=f"{name}: 초안 {count}건 게시 검토",
            detail=(f"Blogger 초안함에 올린 지 {DRAFT_REMIND_AFTER_HOURS}시간이 넘었는데 블로그 공개 주소(피드)에서 아직 보이지 않는 글이 최근 {DRAFT_WAIT_DAYS}일 안에 {count}건 있고, "
                    "품질 Gate 통과와 건강·안전 차단 없음이 기록돼 있어 사람이 읽고 검토할 수 있습니다. 이미 게시했다면 공개 주소에 나타나는 대로 이 항목은 저절로 사라집니다."),
            hint="Blogger 관리 화면의 '글'에서 초안을 읽고 게시할지 정하세요(게시는 운영자가 직접 합니다).")
    detail = (f"Blogger 초안함에 올린 글이 최근 {DRAFT_WAIT_DAYS}일 안에 {count}건 있습니다. 확인하지 못한 조건: {' · '.join(gaps)}. "
              "6시간 넘게 공개되지 않았다는 사실만으로는 게시를 권하지 않습니다 — 조건이 모두 확인되면 '게시 검토' 항목으로 바뀝니다.")
    if state != "ok":
        detail += f" 이력으로는 게시했는지 알 수 없어 {DRAFT_WAIT_DAYS}일이 지나면 이 항목은 저절로 사라집니다."
    return Item(
        id=item_id, level=LEVEL_INFO, since=since, title=f"{name}: 초안 {count}건 대기(검토 조건 미확인)", detail=detail,
        hint="지금 할 일은 없습니다. 초안을 직접 읽어 보려면 Blogger 관리 화면의 '글'을 여세요.")


def blog_items(blogs, histories, now, repo_url, published=None, paused=False, policy=None):
    """mode=off 는 참고(정지 이유 포함). auto·draft 블로그는 ① 최신 게시 단계 이력이 generated_unpublished 이고 사유에 [SECRETS] 가 있으면
    시크릿 등록 action, ② Blogger 초안함 업로드(draft_uploaded) 가 최근 7일 안에 있고 아직 게시되지 않았으면 초안 항목(published 로 게시 여부를 확인한 점검에서는
    이미 게시한 글과 올린 지 DRAFT_REMIND_AFTER_HOURS 가 안 된 글을 빼고, 공개 피드를 못 읽은 블로그는 새로 만들지 않는다).
    초안 항목의 수준(2026-11-11): 6시간 넘게 공개되지 않았다는 사실만으로는 '게시 검토' action 이 되지 않는다. 활성 채널(여기까지 온 것)·정지 아님(paused 가 False)·
    품질 Gate 통과·건강·안전 차단 없음·사람 검토 가능이 명시적으로 모두 긍정일 때만 '게시 검토'(action)이고, 하나라도 없거나 확인하지 못하면 '초안 대기(검토 조건 미확인)'(info),
    정지 중(paused)이면 '정지 전에 생성된 초안'(check)이다. 정책(policy)의 운영자 결정이 있으면 그것이 먼저다(inbox_policy.decision_for).
    '최신 게시 단계 이력'은 posted·draft·generated_unpublished·publish_failed·draft_uploaded 중 가장 나중 항목이다
    (rejected·skipped 같은 게시 단계에 가지 못한 실행은 시크릿 상태를 알려 주지 않으므로 건너뛴다)."""
    items = []
    for blog in blogs:
        key = blog.get("key") if isinstance(blog, dict) else None
        if not isinstance(key, str) or not _KEY_RE.fullmatch(key):
            continue
        name = ext(blog.get("name") or key, 50)
        if str(blog.get("mode") or "draft") == "off":
            note = str(blog.get("note") or blog.get("_note") or "").strip()
            items.append(Item(
                id=f"blog:{key}:off", level=LEVEL_INFO, title=f"{name}: 정지 중(mode=off)",
                detail=f"이유: {ext(note, 200)}" if note else "블로그 레지스트리(pipeline/blogs.json)에서 mode=off 로 멈춰 있습니다.",
                hint="다시 켜려면 mode 를 draft(초안만) 또는 auto(자동 게시)로 바꾸는 변경이 필요합니다. auto 전환은 운영자 승인 사항입니다."))
            continue
        history = histories.get(key)
        history = history if isinstance(history, list) else []
        for item in (_secrets_item(blog, key, name, history, repo_url), _drafts_item(key, name, history, now, published, paused, policy)):
            if item is not None:
                items.append(item)
    return items


def _post_kind(entry):
    """'post' 게시된 글 / 'draft' 초안·미게시 / 'package' 초안 패키지 이슈를 만듦(티스토리·네이버) / None 해당 없음.
    Chance 처럼 status 가 없는 dict 는 글 한 건(KR+EN 한 쌍)이다."""
    if not isinstance(entry, dict):
        return None
    status = entry.get("status")
    if status is None or status == "posted":
        return "post"
    if status == PACKAGE_STATUS:
        return "package"
    return "draft" if status in ("draft", "generated_unpublished", "draft_uploaded") else None


def blog_stats(history, now):
    """이력 → {last: (시각, 정밀도) | None, posts_24h, drafts_24h, last_package: (시각, 정밀도) | None}. 날짜만 기록된 항목은 오늘(KST) 날짜면 24시간 안으로 센다.
    초안 패키지(package_issued)는 글이 아니라 초안·미게시라 drafts_24h 에 세고, 마지막 시각은 last 가 아니라 last_package 에 따로 둔다
    (그래서 글이 있는 블로그의 '마지막 글'은 그대로고, 초안 패키지만 있는 블로그는 stats_items 가 last_package 를 보여 준다. D-86)."""
    today = now.astimezone(KST).date()
    posts, last = 0, None
    drafts, last_package = 0, None
    for entry in history:
        kind = _post_kind(entry)
        moment = entry_moment(entry) if kind else None
        if moment is None:
            continue
        when, precision = moment
        inside = (when.astimezone(KST).date() == today) if precision == "date" else (timedelta(0) <= now - when <= timedelta(hours=24))
        if kind == "post":
            posts += 1 if inside else 0
            if last is None or when > last[0]:
                last = moment
        else:
            drafts += 1 if inside else 0
            if kind == "package" and (last_package is None or when > last_package[0]):
                last_package = moment
    return {"last": last, "posts_24h": posts, "drafts_24h": drafts, "last_package": last_package}


def _last_text(last):
    if last is None:
        return "없음"
    when, precision = last
    if precision == "time":
        return fmt_kst(when)
    day = when.astimezone(KST).strftime("%Y-%m-%d")
    return f"{day} {when.astimezone(KST).hour:02d}시 슬롯(KST)" if precision == "slot" else f"{day}(날짜만 기록됨)"


def stats_items(blogs, histories, now):
    """블로그별 현황(참고): 마지막 글 시각(KST)·최근 24시간 글 수. 이력이 없거나 형식이 달라도 죽지 않는다. mode=off 는 제외.
    초안 패키지(package_issued)만 있고 공개된 글이 없는 블로그(티스토리·네이버)는 '마지막 글 없음' 대신 '마지막 초안' 시각을 보여 준다(D-86)."""
    items = []
    for blog in blogs:
        key = blog.get("key") if isinstance(blog, dict) else None
        if not isinstance(key, str) or not _KEY_RE.fullmatch(key) or str(blog.get("mode") or "draft") == "off":
            continue
        history = histories.get(key)
        stats = blog_stats(history if isinstance(history, list) else [], now)
        detail = f"최근 24시간 글 {stats['posts_24h']}건"
        if stats["drafts_24h"]:
            detail += f" · 초안·미게시 {stats['drafts_24h']}건"
        if stats["last"] is None and stats["last_package"] is not None:
            last_text = f"마지막 초안 {_last_text(stats['last_package'])}"       # 초안 패키지(티스토리·네이버)만 있는 블로그: '마지막 글 없음'이 아니라 마지막 초안 이슈의 시각
        else:
            last_text = f"마지막 글 {_last_text(stats['last'])}"
        items.append(Item(id=f"stat:{key}", level=LEVEL_INFO, title=f"{ext(blog.get('name') or key, 50)}: {last_text}", detail=detail))
    return items


# ----------------------------------------------------------------------------
# 규칙 7: 초안(이슈·PR) — 초안 모델·항목·초안 현황 표
# ----------------------------------------------------------------------------
def channel_label_name(label):
    """채널 라벨(레지스트리 channel.label) → 초안에 붙이는 GitHub 라벨 이름(예: `채널:티스토리`)."""
    return draft_labels.channel_label_name(label)


def _registry_channel(blog):
    """레지스트리 블로그의 채널 라벨. 없거나 문자열이 아니면 빈 문자열(그 블로그는 초안 현황에 줄이 없다 — 레지스트리 검증이 channel 을 필수로 요구한다)."""
    channel = blog.get("channel") if isinstance(blog, dict) else None
    label = channel.get("label") if isinstance(channel, dict) else None
    return label.strip() if isinstance(label, str) else ""


def draft_label_specs(blogs):
    """초안 모델의 라벨 [{name, color, description}] — 초안·폐기, 그리고 레지스트리 채널마다 `채널:<라벨>`(레지스트리 순서, 중복·너무 긴 이름은 뺀다).
    scripts/ops_inbox.py 가 저장소에 없는 것만 만든다. 색·설명은 고정이다."""
    specs = [{"name": name, "color": color, "description": text} for name, color, text in DRAFT_LABEL_SPECS]
    seen = {spec["name"].casefold() for spec in specs}
    for blog in blogs:
        label = _registry_channel(blog)
        name = channel_label_name(label)
        if not label or len(name) > LABEL_NAME_MAX or name.casefold() in seen:
            continue
        seen.add(name.casefold())
        _name, color, description = draft_labels.channel_spec(label)
        specs.append({"name": name, "color": color, "description": description})
    return specs


def normalize_draft(raw):
    """GitHub 이슈·PR 객체 하나 → 규칙이 읽는 평평한 dict(번호·종류·제목·채널·라벨·상태·생성 시각·믿을 수 있는 작성자인가). 번호를 읽을 수 없으면 None.

    GET /issues 는 PR 도 돌려주고 PR 에는 'pull_request' 키가 있다(종류 'pull'). 채널은 `채널:` 로 시작하는 라벨에서 읽는다(여럿이면 글자 순으로 첫 번째).
    링크는 번호로 직접 만드므로 API 가 준 주소(html_url 등)는 읽지 않는다."""
    if not isinstance(raw, dict):
        return None
    number = _as_int(raw.get("number"))
    if number is None or number < 1:
        return None
    labels = []
    for label in raw.get("labels") if isinstance(raw.get("labels"), list) else []:
        name = label.get("name") if isinstance(label, dict) else label
        if isinstance(name, str) and name.strip():
            labels.append(name.strip())
    channels = sorted(name[len(CHANNEL_LABEL_PREFIX):].strip() for name in labels if name.startswith(CHANNEL_LABEL_PREFIX))
    channels = [name for name in channels if name]
    return {"number": number, "kind": "pull" if "pull_request" in raw else "issue", "title": raw.get("title"),
            "state": str(raw.get("state") or "open").lower(), "created_at": raw.get("created_at"), "labels": tuple(labels),
            "channel": channels[0] if channels else None, "trusted": trusted_author(raw)}


def pending_drafts(drafts):
    """normalize_draft 결과 중 '대기 초안'만, 번호 순서로: 열려 있고 · 라벨 `초안`이 있고 · 라벨 `폐기`가 없고 · 믿을 수 있는 작성자(github-actions 봇이거나
    소유자·멤버·협업자)가 만든 것. 낯선 사람이 같은 제목으로 위장한 이슈는 세지 않는다(워치독 이슈와 같은 원칙). 같은 번호는 한 번만(이슈와 PR 은 번호를 함께 쓴다)."""
    out, seen = [], set()
    for draft in drafts if isinstance(drafts, (list, tuple)) else []:
        if not isinstance(draft, dict):
            continue
        number = _as_int(draft.get("number"))
        labels = draft.get("labels") if isinstance(draft.get("labels"), (list, tuple)) else ()
        if (number is None or number in seen or draft.get("state", "open") != "open" or DRAFT_LABEL not in labels
                or DISCARD_LABEL in labels or draft.get("trusted") is not True):
            continue
        seen.add(number)
        out.append(draft)
    return sorted(out, key=lambda d: d["number"])


def _draft_title_raw(draft):
    """초안 이슈 제목(`[초안][티스토리] 글 제목`)에서 앞의 `[초안]`·`[채널]` 표지를 뗀 글 제목(무력화·자르기 전의 글자 — 철 지난 초안 판정이 읽는다)."""
    text = " ".join(str(draft.get("title") or "").split())
    for tag in (DRAFT_LABEL, draft.get("channel")):
        if tag and text.startswith(f"[{tag}]"):
            text = text[len(tag) + 2:].lstrip()
    return text


def _draft_title_text(draft, limit):
    """초안 이슈 제목(`[초안][티스토리] 글 제목`)에서 앞의 `[초안]`·`[채널]` 표지를 떼고 ext() 로 무력화한 글 제목. 비면 '제목 없음'."""
    return ext(_draft_title_raw(draft), limit) or "제목 없음"


def _pull_number(item):
    """열린 PR 규칙(pull_items)의 항목 id `pr:<번호>:<상태>` 에서 PR 번호. 다른 항목이면 None."""
    parts = item.id.split(":")
    return int(parts[1]) if len(parts) == 3 and parts[0] == "pr" and parts[1].isdigit() else None


_DRAFT_PULL_STATE_NOTES = {       # 열린 PR 규칙이 본 상태(pr:<번호>:<상태> 의 상태) → 초안 PR 항목 설명에 덧붙이는 문구. 사람이 손대야 하는 두 상태만 알린다
    "conflict": "main 과 충돌해 병합하려면 먼저 풀어야 합니다(만든 AI 에게 충돌 해결을 요청하세요)",
    "ci_fail": "자동 검사가 실패했습니다(PR 화면의 Checks 에서 원인을 확인하세요)",
}


@dataclass(frozen=True)
class DraftContext:
    """초안 항목을 만들 때 쓰는 '지금 상태'(draft_items 의 ctx). 없으면(None) 예전 규칙 그대로다 — 정지·철·운영자 결정을 보지 않는다.
    paused: 전체 정지(PIPELINE_PAUSE) / stopped: 멈춘(mode off) 채널 라벨(casefold) 집합 / policy: inbox_policy.Policy 또는 None."""
    paused: bool = False
    stopped: frozenset = frozenset()
    policy: Optional[object] = None


def _stopped_channels(blogs):
    """레지스트리에서 멈춰 둔(mode off) 블로그의 채널 라벨 집합(casefold). 채널 라벨이 없는 블로그는 뺀다."""
    out = set()
    for blog in blogs if isinstance(blogs, (list, tuple)) else ():
        if isinstance(blog, dict) and str(blog.get("mode") or "draft") == "off":
            label = _registry_channel(blog)
            if label:
                out.add(label.casefold())
    return frozenset(out)


def _decided_draft_item(decision, number, target, where_channel, where, title, created, url):
    """운영자 결정(keep·discard_close)이 걸린 초안의 항목. ignore 는 부르는 쪽이 싣지 않는다."""
    note = f"{where_channel} · {where} · 운영자 결정 {decision.date} — {ext(decision.reason, 160)}"
    if decision.kind == inbox_policy.DECISION_KEEP:
        return Item(id=f"draft:{number}:keep", level=LEVEL_INFO, since=created, url=url, title=f"유지(운영자 결정) — {title}", detail=note,
                    hint="지금 할 일은 없습니다. 방침이 바뀌면 결정(정책 파일)을 고치는 변경을 AI 에게 요청하세요.")
    return Item(id=f"draft:{number}:discard", level=LEVEL_CHECK, since=created, url=url, title=f"폐기 후 닫기 권장(운영자 결정) — {title}", detail=note,
                hint=f"라벨 `폐기`를 붙인 뒤 {target} 닫으세요(이 모음은 자동으로 닫거나 라벨을 붙이지 않습니다). 닫으면 이 목록에서 사라집니다.")


def draft_items(drafts, now, repo_url, pull_states=None, ctx=None):
    """열린 초안(이슈·PR)마다 한 줄. DRAFT_STALE_DAYS 일 이하로 열려 있으면 action(새 초안 — 새 항목이라 코멘트(@멘션)로 알림), 그보다 오래면 check(알림 없음).

    ctx(DraftContext)가 있으면 아래가 먼저다(2026-11-11 — 이미 처리됐거나 일부러 멈춘 초안이 '지금 해야 할 일'로 보이지 않게): ① 정책 파일의 운영자 결정(무시=싣지 않음,
    유지=info `draft:<번호>:keep`, 폐기 후 닫기 권장=check `draft:<번호>:discard`) ② 이슈 초안의 제목에 든 계절·행사 철이 지났으면 check `draft:<번호>:season`('폐기 또는 재생성 검토' — PR 초안은
    이 판정에서 뺀다: 철이 지난 듯 보여도 새 초안의 코멘트·텔레그램 알림을 지킨다) ③ 멈춘 채널이거나
    전체 정지이면 check `draft:<번호>:paused`('정지 전에 생성된 초안 — 유지·검토·폐기 중 선택'). 이 셋의 문구에는 발행·게시·병합을 권하는 말이 없다. 어느 것도 아니면 아래 예전 규칙이다.

    상태가 id 에 들어 있다(draft:<번호>:wait · draft:<번호>:stale) — 같은 초안이 오래되면 새 알림 없이 check 로 옮겨 가고,
    닫았다가 다시 열면 열린 지 DRAFT_STALE_DAYS 일 이내일 때만 새 항목으로 다시 알린다(생성 시각은 그대로라 넘은 초안은 다시 열어도 check 다).
    초안 PR(kind 'pull')의 id 는 **PR 의 검사·병합 상태와 무관하다**(R2, 2026-11-09). 예전에는 열린 PR 규칙이 action(병합하면 됩니다·충돌·검사 실패)으로 올린 PR 은 그 규칙의
    id(pr:<번호>:ready 등)가 알렸고 그 밖의 상태는 이 항목이 알려서, 병합 가능 여부가 계산 중으로 돌아오거나 상세 조회가 한 번 실패하는 것만으로 같은 초안이 새 id 가 되어 알림이
    되풀이됐다. 지금은 build_items 가 초안 PR 의 열린 PR 항목을 항상 빼고 이 항목 하나만 남기며, 그 PR 의 열린 PR 규칙 상태(pull_states: PR 번호 → 'conflict'·'ci_fail' 등)는
    설명 문구로만 덧붙인다(충돌·검사 실패는 사람이 알아야 해서 문구로 남기되 새 알림은 만들지 않는다). pull_states 가 없으면 설명은 상태를 말하지 않는다.
    저장소 기본 토큰으로 연 PR 은 검사가 돌지 않아 열린 PR 규칙만으로는 '검사 결과 없음'(check, 알림 없음)으로 남기 쉬워서, 이 항목이 없으면 승인을 기다리는 초안 PR 이 아무 알림 없이 쌓인다."""
    states = pull_states if isinstance(pull_states, dict) else {}
    out = []
    for draft in pending_drafts(drafts):
        number = draft["number"]
        pull = draft["kind"] == "pull"
        created = parse_time(draft.get("created_at"))
        stale = created is not None and now - created > timedelta(days=DRAFT_STALE_DAYS)
        channel = ext(draft.get("channel") or "", 30)
        where_channel = f"채널 {channel}" if channel else "채널 표시 없음"          # 채널 라벨이 없으면 '채널 채널 표시 없음'처럼 겹치지 않게
        title = _draft_title_text(draft, DRAFT_TITLE_MAX)
        url = f"{repo_url}/{'pull' if pull else 'issues'}/{number}"
        where = f"PR #{number}" if pull else f"이슈 #{number}"
        note = (_DRAFT_PULL_STATE_NOTES.get(states.get(number)) or "") if pull else ""
        tail = f" · {note}" if note else ""
        if ctx is not None:
            target = "PR 을" if pull else "이슈를"
            decision = inbox_policy.decision_for(ctx.policy, f"draft:{number}")
            if decision is not None:
                if decision.kind != inbox_policy.DECISION_IGNORE:
                    out.append(_decided_draft_item(decision, number, target, where_channel, where, title, created, url))
                continue
            channel_text = draft.get("channel") if isinstance(draft.get("channel"), str) else ""          # 글이 아닌 값(참·숫자·목록)이어도 죽지 않는다(D7 — 채널 표시 없음처럼 본다)
            stopped = bool(ctx.paused) or channel_text.casefold() in ctx.stopped
            # 철 지난 초안 판정은 이슈 초안(티스토리·네이버 패키지)에만 쓴다 — PR 초안(Chance 승인 흐름)은 제목에 철 낱말이 있어도 새 초안 알림(wait)을 지킨다(D1)
            season = None if pull else inbox_policy.season_review(_draft_title_raw(draft), _aware(now).astimezone(KST).date())
            if season:
                windows = " / ".join(f"{name} {inbox_policy.season_window_text(name)}" for name in season)
                out.append(Item(
                    id=f"draft:{number}:season", level=LEVEL_CHECK, since=created, url=url, title=f"철 지난 초안 — 폐기 또는 재생성 검토 — {title}",
                    detail=(f"{where_channel} · {where} · 제목의 철({windows}, 끝난 뒤 {inbox_policy.SEASON_GRACE_DAYS}일 유예)이 지났습니다"
                            + (" · 멈춰 있는 채널입니다" if stopped else "")),
                    hint=f"지금 공개를 권장하지 않습니다. 쓰지 않기로 했다면 라벨 `폐기`를 붙이거나 {target} 닫고, 살리려면 철에 맞는 새 초안으로 다시 만드세요."))
                continue
            if stopped:
                out.append(Item(
                    id=f"draft:{number}:paused", level=LEVEL_CHECK, since=created, url=url, title=f"정지 전에 생성된 초안 — {title}",
                    detail=f"{where_channel} · {where} · 멈춰 있는 채널이라 지금 공개를 권장하지 않습니다 · 유지·검토·폐기 중에서 고르세요",
                    hint=f"그대로 두면 유지입니다. 읽어 보려면 {target} 열고, 쓰지 않을 글은 라벨 `폐기`를 붙이거나 닫으세요(이 모음은 자동으로 닫지 않습니다)."))
                continue
        if stale:
            out.append(Item(
                id=f"draft:{number}:stale", level=LEVEL_CHECK, since=created, url=url,
                title=f"초안 {DRAFT_STALE_DAYS}일 넘게 대기 — {title}",
                detail=f"{where_channel} · {where} · {DRAFT_STALE_DAYS}일 넘게 열려 있음{tail}",
                hint=("공개하려면 PR 을 병합하고, 쓰지 않기로 했다면 라벨 `폐기`를 붙이거나 PR 을 닫으세요. 병합하거나 닫으면 이 목록에서 사라집니다." if pull else
                      "발행했다면 이슈를 닫고, 쓰지 않기로 했다면 라벨 `폐기`를 붙이거나 닫으세요. 닫으면 이 목록에서 사라집니다.")))
        else:
            out.append(Item(
                id=f"draft:{number}:wait", level=LEVEL_ACTION, since=created, url=url,
                title=f"초안 대기 — {title}",
                detail=f"{where_channel} · {where} · " + ("검토·병합을 기다립니다" if pull else "발행을 기다립니다") + tail,
                hint=("PR 을 열어 글을 읽고 병합하면 공개되고(닫으면 폐기), 검사·충돌 상태도 PR 화면에서 봅니다. 쓰지 않을 글은 라벨 `폐기`를 붙이거나 PR 을 닫으세요." if pull else
                      "이슈 본문의 제목·본문·태그를 복사해 직접 발행한 뒤 이슈를 닫으세요(닫기 = 발행 완료). 쓰지 않을 글은 라벨 `폐기`를 붙이거나 닫으세요.")))
    return out


def draft_filter_url(repo_url, label=None, pulls=False):
    """휴대폰에서 바로 열 수 있는 대기 초안 목록 주소: `is:open label:초안`(+ `label:"채널:<라벨>"`)을 퍼센트 인코딩해 이슈(또는 PR) 목록의 검색어로 넣는다.
    GitHub 의 이슈 목록은 이슈만, PR 목록은 PR 만 보여 주므로 PR 초안(Chance 승인 흐름)은 pulls=True 주소로 본다."""
    query = f"is:open label:{DRAFT_LABEL}"
    if label:
        query += ' label:"' + channel_label_name(label).replace('"', "") + '"'
    return f"{repo_url}/{'pulls' if pulls else 'issues'}?q={urllib.parse.quote_plus(query)}"


def history_drafts(history, now, published_ids=frozenset()):
    """Blogger 이력의 draft_uploaded 중 DRAFT_WINDOW_DAYS 일 안의 것 → [(시각, 정밀도)]. 시각을 읽을 수 없는 항목은 세지 않는다.
    이력만으로는 사람이 이미 게시했는지 알 수 없다 — published_ids(블로그 공개 피드에서 읽은 글 번호)가 없으면 대략치다. 있으면 그 글은 뺀다."""
    return _waiting_entries(history, now, DRAFT_WINDOW_DAYS, published_ids)


_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
_BAR = chr(0xFF5C)         # '｜' — 표 칸 구분자 '|' 를 대신하는 전각 문자
_LINKABLE_LABEL_RE = re.compile(r"^[0-9A-Za-z가-힣][0-9A-Za-z가-힣 _.\-]{0,39}$")
BOARD_HEADER = ("채널", "대기 초안", "가장 오래된", "최신 초안")
BOARD_NOTE_MODEL = ("초안은 라벨 `초안`과 `채널:티스토리` 같은 채널 라벨이 붙은 열린 이슈·PR 입니다. 이슈 초안은 발행한 뒤 닫고, PR 초안은 병합하면 빠지며, "
                    "쓰지 않을 글은 라벨 `폐기`를 붙이거나 닫으세요(모두 이 표에서 빠집니다). '가장 오래된'은 하루 단위라 하루에 한 번 바뀝니다.")
BOARD_NOTE_MODEL_PAUSED = ("초안은 라벨 `초안`과 `채널:티스토리` 같은 채널 라벨이 붙은 열린 이슈·PR 입니다. 지금은 일시정지 중이라 모두 정지 전에 만든 초안입니다 — "
                           "공개를 권장하지 않으며 유지·검토·폐기 중에서 고릅니다. 쓰지 않을 글은 라벨 `폐기`를 붙이거나 닫으세요(모두 이 표에서 빠집니다). '가장 오래된'은 하루 단위라 하루에 한 번 바뀝니다.")
BOARD_NOTE_MODEL_STOPPED = ("초안은 라벨 `초안`과 `채널:티스토리` 같은 채널 라벨이 붙은 열린 이슈·PR 입니다. `(정지 전 초안)` 이 붙은 칸은 멈춰 둔 채널의 정지 전 초안이라 "
                            "공개를 권장하지 않으며 유지·검토·폐기 중에서 고릅니다. 다른 채널의 초안은 아래 항목의 안내를 따르세요. 쓰지 않을 글은 라벨 `폐기`를 붙이거나 닫으세요"
                            "(모두 이 표에서 빠집니다). '가장 오래된'은 하루 단위라 하루에 한 번 바뀝니다.")
DRAFTS_CAP_NOTE_ID = "drafts_cap"     # scripts/ops_inbox.py 가 열린 초안을 읽는 상한까지 읽었을 때 남기는 참고 항목의 id — 표는 이것을 보고 센 값에 '+' 를 붙인다
BOARD_NOTE_CAP = "열린 초안이 읽는 상한을 넘을 수 있어 `+` 가 붙은 칸은 그 이상일 수 있고, '가장 오래된'도 읽은 범위 안의 값입니다."
BOARD_NOTE_BLOGGER = (f"Blogger 는 초안함에 올린 기록(최근 {DRAFT_WINDOW_DAYS}일)을 센 대략치입니다 — 이미 게시했는지는 Blogger 쪽 사실이라 여기서는 알 수 없습니다. "
                      "확인·게시: Blogger 대시보드 → 글 → 초안(블로그 ID 가 시크릿이라 링크는 싣지 않습니다).")
BOARD_NOTE_BLOGGER_CHECKED = (f"Blogger 칸은 초안함에 올린 기록(최근 {DRAFT_WINDOW_DAYS}일) 가운데 블로그 공개 주소(피드)에서 아직 보이지 않는 글만 셉니다 — 이미 게시한 글은 뺍니다. "
                              "피드를 읽지 못한 채널은 '조회 실패'로 표시합니다. 확인·게시: Blogger 대시보드 → 글 → 초안(블로그 ID 가 시크릿이라 링크는 싣지 않습니다).")
BOARD_NOTE_BLOGGER_PAUSED = (f"Blogger 칸은 초안함에 올린 기록(최근 {DRAFT_WINDOW_DAYS}일)을 센 값입니다 — 블로그 공개 주소의 피드를 읽었으면 이미 공개된 글은 뺍니다. "
                             "일시정지 중이라 모두 정지 전에 만든 초안이니 지금 공개를 권장하지 않습니다. 확인: Blogger 대시보드 → 글 → 초안(블로그 ID 가 시크릿이라 링크는 싣지 않습니다).")


def _cell(text):
    """표 칸에 넣는 글: 칸 구분자 '|' 를 전각으로 바꾼다(ext 가 이미 줄·링크 문법·멘션을 무력화했다)."""
    return str(text).replace("|", _BAR)


def _filter_links(label, repo_url, with_pull):
    """채널 하나의 모바일 필터 링크 [(글, 주소)](이슈 목록, with_pull 이면 PR 목록도). 라벨이 단순한 글자(영문·숫자·한글·공백·_.-, 40자 이하)이고 비밀 값 모양이
    아닐 때만 만든다 — 주소에는 ext() 를 쓸 수 없어서, 레지스트리에 없는 채널 라벨(외부 글)의 멘션·HTML·비밀 값이 주소에 그대로 실리지 않게 한다. 링크가 없어도 표의 줄은 남는다."""
    if not isinstance(label, str) or not _LINKABLE_LABEL_RE.fullmatch(label) or mask(label) != label:
        return []
    shown = _cell(ext(label, 30))
    links = [(shown, draft_filter_url(repo_url, label))]
    if with_pull:
        links.append((shown + " PR", draft_filter_url(repo_url, label, pulls=True)))
    return links


def _age_text(now, moment):
    days = max(int((now - moment).total_seconds() // 86400), 0)
    return f"{days}일" if days else "1일 미만"


def _depends_on_github(blog):
    """이 채널의 대기 초안이 GitHub(라벨 초안인 이슈·PR)에 있는가. Blogger 는 이력, Chance 는 승인 흐름(publish_flow=pr)일 때만 PR, 그 밖의 새 채널(티스토리·네이버 등)은 이슈."""
    platform = str(blog.get("platform") or "")
    if platform == "blogger":
        return False
    return not (platform == "jekyll-git" and blog.get("publish_flow") != "pr")


def _drafts_capped(snap):
    """열린 초안 목록이 읽는 상한에 닿았는가(scripts/ops_inbox.py 가 참고 항목 DRAFTS_CAP_NOTE_ID 를 남겼는가). 그러면 GitHub 에서 센 값은 '그 이상'일 수 있다."""
    notes = snap.notes if isinstance(snap.notes, (list, tuple)) else ()
    return any(isinstance(note, (list, tuple)) and bool(note) and note[0] == DRAFTS_CAP_NOTE_ID for note in notes)


def _candidate_from_draft(draft, repo_url):
    """(생성 시각, 번호, 최신 초안 칸 글, 대략치인가) — GitHub 초안은 번호와 제목이 든 링크."""
    number = draft["number"]
    path = "pull" if draft["kind"] == "pull" else "issues"
    title = _cell(_draft_title_text(draft, BOARD_TITLE_MAX))
    return parse_time(draft.get("created_at")), number, f"[#{number} {title}]({repo_url}/{path}/{number})", False


STOPPED_DRAFTS_TEXT = " (정지 전 초안)"      # 멈춘(mode off) 채널이거나 전체 정지일 때 대기 초안 수 뒤에 붙는 표시 — 이 초안은 정지 전에 만든 것이라 공개를 권하지 않는다


def _row_cells(label, blog, candidates, now, lookup_failed, more=False, paused=False):
    """표의 한 줄 [채널, 대기 초안, 가장 오래된, 최신 초안]. candidates: _candidate_* 목록. more: GitHub 목록이 읽는 상한에서 잘려 센 값이 '그 이상'일 수 있다('N+', 0 도 '0+').
    paused: 전체 정지 — 멈춘(mode off) 채널과 마찬가지로 대기 초안 수 뒤에 '(정지 전 초안)'이 붙는다(게시·발행을 권하는 말 없이)."""
    mode = str(blog.get("mode") or "draft") if blog else "draft"
    if candidates:
        text = (str(len(candidates)) + ("+" if more else "") + (" (대략)" if any(c[3] for c in candidates) else "")
                + (STOPPED_DRAFTS_TEXT if (mode == "off" or paused) else ""))
        moments = [c[0] for c in candidates if c[0] is not None]
        newest = max(candidates, key=lambda c: (c[0] or _EPOCH, c[1]))
        return [label, text, _age_text(now, min(moments)) if moments else "-", newest[2]]
    if mode == "off":
        text = "정지"
    elif lookup_failed:
        text = "조회 실패"
    elif blog and str(blog.get("platform") or "") == "jekyll-git" and blog.get("publish_flow") != "pr":
        text = "자동 공개"
    else:
        text = "0+" if more else "0"
    return [label, text, "-", "-"]


def board_rows(snap, now=None):
    """초안 현황 표의 줄과 모바일 필터 링크. (줄 목록 [[채널, 대기 초안, 가장 오래된, 최신 초안], …], 링크 목록 [(글, 주소), …],
    Blogger 안내 줄이 필요한가 — 정지(mode=off)가 아닌 Blogger 채널이 있을 때 True).

    줄 순서: 레지스트리 블로그 순서의 채널(대기 0 이어도 유지, mode=off 는 '정지') → 레지스트리에 없는 채널 이름의 초안(라벨 글자 순, '(미등록)') → 채널 표시가
    없는 초안('(채널 표시 없음)'). 줄 수는 BOARD_ROWS_MAX 이하(넘치는 미등록 채널은 한 줄로 합친다)."""
    now = _aware(snap.now) if now is None else now
    repo_url = f"https://github.com/{snap.repo}"
    by_channel = {}
    for draft in pending_drafts(snap.drafts):
        by_channel.setdefault((draft.get("channel") or "").casefold(), []).append(draft)
    drafts_failed = any(source == "drafts" for source, _reason in snap.failures)
    capped = _drafts_capped(snap)
    paused = bool(snap.paused)
    rows, links, known, blogger = [], [], set(), False
    for blog in snap.blogs:
        label = _registry_channel(blog)
        if not label or label.casefold() in known:
            continue
        known.add(label.casefold())
        mine = by_channel.get(label.casefold(), [])
        candidates = [_candidate_from_draft(draft, repo_url) for draft in mine]
        github = _depends_on_github(blog)
        failed = github and drafts_failed
        if str(blog.get("platform") or "") == "blogger" and str(blog.get("mode") or "draft") != "off":
            blogger = True           # 대략치가 나올 수 있는(정지가 아닌) Blogger 채널이 있을 때만 표 아래에 Blogger 안내 줄을 붙인다
            history = snap.histories.get(blog.get("key")) if isinstance(snap.histories, dict) else None
            state, published_ids = _published_state(snap.published, blog.get("key"))
            if not isinstance(history, list) or state == "failed":
                failed = True        # 이력을 읽지 못했거나 공개 피드로 게시 여부를 확인하지 못했다 — 모르는 값을 0 으로 보이지 않게 '조회 실패'
            else:
                approximate = state == "unchecked"      # 게시 확인을 마친 값은 대략치가 아니다
                candidates += [(moment[0], 0, _last_text(moment), approximate) for moment in history_drafts(history, now, published_ids)]
        rows.append(_row_cells(_cell(ext(label, 30)), blog, candidates, now, failed, capped and (github or bool(mine)), paused))
        if github or mine:
            links += _filter_links(label, repo_url, blog.get("publish_flow") == "pr" or any(draft["kind"] == "pull" for draft in mine))
    extra = []
    for key in sorted(by_channel, key=lambda k: (k == "", k)):
        if key in known:
            continue
        group = by_channel[key]
        shown = f"{_cell(ext(group[0]['channel'], 30))} (미등록)" if key else "(채널 표시 없음)"
        extra.append((shown, group, group[0]["channel"] if key else None))
    room = max(BOARD_ROWS_MAX - len(rows), 1)
    for shown, group, raw_label in extra[:room - 1 if len(extra) > room else room]:
        rows.append(_row_cells(shown, None, [_candidate_from_draft(draft, repo_url) for draft in group], now, False, capped, paused))
        if raw_label:
            links += _filter_links(raw_label, repo_url, any(draft["kind"] == "pull" for draft in group))
    if len(extra) > room:
        rest = [draft for _shown, group, _label in extra[room - 1:] for draft in group]
        rows.append(_row_cells(f"그 밖의 채널 {len(extra) - room + 1}개", None, [_candidate_from_draft(draft, repo_url) for draft in rest], now, False, capped, paused))
    return rows, links, blogger


def draft_board(snap):
    """초안 현황 구역의 마크다운(`## 초안 현황` 부터). 보여 줄 채널이 하나도 없으면(레지스트리에 channel 이 없고 대기 초안도 없음) 빈 문자열.
    render() 의 board 인자로 넣는다. 같은 입력이면 항상 같은 글자다 — 점검 시각을 쓰지 않고 '가장 오래된'만 하루 단위 경과 일수로 바뀐다."""
    if not is_valid_repo(snap.repo):
        raise ValueError(f"저장소 이름 형식이 올바르지 않습니다: {snap.repo!r}")
    rows, links, blogger = board_rows(snap)
    if not rows:
        return ""
    repo_url = f"https://github.com/{snap.repo}"
    lines = ["## 초안 현황", "", "| " + " | ".join(BOARD_HEADER) + " |", "|" + "|".join("---" for _ in BOARD_HEADER) + "|"]
    lines += ["| " + " | ".join(row) + " |" for row in rows]
    # 표에 '정지 전 초안' 칸이 하나라도 있으면 발행·게시를 안내하는 일반 설명 대신 정지용 설명을 쓴다(D5): 전체 정지이면 '모두 정지 전에 만든 초안'이고, 일부 채널만 멈췄으면(mode off)
    # 그 칸만 정지 전 초안이라 '(정지 전 초안) 이 붙은 칸' 설명이다. 그런 칸이 없으면 설명은 그대로다
    some_stopped = any(STOPPED_DRAFTS_TEXT in row[1] for row in rows)
    stopped = bool(snap.paused) and some_stopped
    lines += ["", f"- {BOARD_NOTE_MODEL_PAUSED if stopped else (BOARD_NOTE_MODEL_STOPPED if some_stopped else BOARD_NOTE_MODEL)}"]
    if _drafts_capped(snap):
        lines.append(f"- {BOARD_NOTE_CAP}")
    if blogger:
        lines.append(f"- {BOARD_NOTE_BLOGGER_PAUSED if stopped else (BOARD_NOTE_BLOGGER_CHECKED if isinstance(snap.published, dict) else BOARD_NOTE_BLOGGER)}")
    shortcut = [("대기 초안 전체(이슈)", draft_filter_url(repo_url)), ("대기 초안 전체(PR)", draft_filter_url(repo_url, pulls=True))] + links
    parts = [f"[{text}]({url})" for text, url in shortcut if safe_url(url)]
    lines.append("- 휴대폰에서 거르기: " + " · ".join(parts))
    return "\n".join(lines) + "\n"


# ----------------------------------------------------------------------------
# 조회 실패·안내 / 전체 조립
# ----------------------------------------------------------------------------
def failure_items(failures, repo_url):
    """소스 조회가 실패하면 그 사실을 check 항목으로 남긴다(조용히 빠지면 '문제 없음'으로 오해한다)."""
    out = []
    for source, reason in failures:
        out.append(Item(
            id=f"source:{_slug(source)}", level=LEVEL_CHECK, title=f"조회 실패 — {SOURCE_LABELS.get(source) or ext(source, 30)}",
            detail=f"{ext(reason, 200)} (이번 점검에서는 이 부분을 확인하지 못했습니다)",
            url=f"{repo_url}/actions/workflows/{OWN_WORKFLOW}",
            hint="다음 점검에 다시 시도합니다. 계속되면 이 워크플로의 실행 로그를 확인하세요."))
    return out


def note_items(notes):
    return [Item(id=f"note:{_slug(note_id)}", level=LEVEL_INFO, title=ext(text, 160)) for note_id, text in notes]


def sort_items(items):
    """수준(action → check → info) → 오래된 것부터(since) → id 순. 입력 순서와 무관하게 항상 같은 결과."""
    return sorted(items, key=lambda i: (LEVELS.index(i.level), i.since is None, i.since.timestamp() if i.since else 0.0, i.id))


def _split_draft_pulls(pulls, drafts):
    """(열린 PR 항목 중 초안 PR 의 것을 뺀 목록, {초안 PR 번호: 그 PR 의 열린 PR 규칙 상태}). 초안 PR 은 상태와 무관하게 초안 항목 하나로만 남긴다(R2, 2026-11-09).

    예전에는 열린 PR 규칙이 action 으로 올린 PR(병합하면 됩니다·충돌·검사 실패)만 열린 PR 줄로 남기고 나머지는 초안 줄로 바꿔서, 같은 초안이 상태가 바뀔 때마다
    새 id(pr:<번호>:ready ↔ draft:<번호>:wait)가 되어 알림이 되풀이됐다. 이제 초안 PR 의 열린 PR 줄은 항상 빼고(상태는 두 번째 값으로 돌려줘 초안 줄의 설명에 쓴다)
    id 는 draft:<번호>:wait·stale 하나뿐이다. 초안이 아닌 PR(AI 의 병합 부탁 PR 등)은 예전 그대로 열린 PR 줄이다."""
    numbers = {d["number"] for d in pending_drafts(drafts) if d["kind"] == "pull"}
    states = {}
    for item in pulls:
        number = _pull_number(item)
        if number in numbers:
            states[number] = item.id.split(":")[2]
    return [i for i in pulls if _pull_number(i) not in numbers], states


GENERIC_DECISION_PREFIXES = ("approve:", "pr:")        # 모든 규칙을 거친 뒤 한꺼번에 결정을 입히는 항목(승인 대기·PR). 초안(draft:)·Blogger 초안(blogger:)은 각자의 규칙이 문구까지 만든다


def _apply_decisions(items, policy):
    """승인 대기(approve:)·PR(pr:) 항목에 정책 파일의 운영자 결정을 입힌다: ignore 는 싣지 않고, keep 은 참고(info), discard_close 는 확인(check)로 낮춘다. id 는 그대로다.
    결정이 가리키는 항목이 없으면(이미 사라짐) 아무 일도 없다. 정책이 없으면 입력 그대로."""
    if policy is None or not policy.decisions:
        return items
    out = []
    for item in items:
        decision = inbox_policy.decision_for(policy, item.id) if item.id.startswith(GENERIC_DECISION_PREFIXES) else None
        if decision is None:
            out.append(item)
        elif decision.kind == inbox_policy.DECISION_IGNORE:
            continue
        elif decision.kind == inbox_policy.DECISION_KEEP:
            out.append(Item(id=item.id, level=LEVEL_INFO, since=item.since, url=item.url, title=f"유지(운영자 결정) — {item.title}",
                            detail=f"운영자 결정 {decision.date} — {ext(decision.reason, 160)}",
                            hint="지금 할 일은 없습니다. 방침이 바뀌면 결정(정책 파일)을 고치는 변경을 AI 에게 요청하세요."))
        else:
            out.append(Item(id=item.id, level=LEVEL_CHECK, since=item.since, url=item.url, title=f"폐기 후 닫기 권장(운영자 결정) — {item.title}",
                            detail=f"운영자 결정 {decision.date} — {ext(decision.reason, 160)}",
                            hint="해당 PR 을 닫거나 실행을 취소하세요(이 모음은 자동으로 하지 않습니다)."))
    return out


def build_items(snap):
    """Snapshot → 정렬된 항목 목록(같은 id 는 먼저 만든 것만 남긴다).

    snap.policy(정책 파일의 운영자 결정)가 None 이면 의도된 정지·운영자 결정이 없는 예전 규칙이고, snap.branch_prs 가 비어 있으면 승인 대기를 가지 PR 상태로 거르지 않는다.
    정지(snap.paused)·멈춘 채널·계절 철 규칙은 정책 파일과 상관없이 늘 쓴다(draft_items 의 ctx)."""
    if not is_valid_repo(snap.repo):
        raise ValueError(f"저장소 이름 형식이 올바르지 않습니다: {snap.repo!r}")
    repo_url = f"https://github.com/{snap.repo}"
    now = _aware(snap.now)
    policy = snap.policy if isinstance(snap.policy, inbox_policy.Policy) else None
    paused = bool(snap.paused)
    today = now.astimezone(KST).date()
    ctx = DraftContext(paused=paused, stopped=_stopped_channels(snap.blogs), policy=policy)
    pulls, pull_states = _split_draft_pulls(pull_items(snap.pulls, now, repo_url), snap.drafts)
    terms = terms_items(snap.source_terms, today, repo_url)         # 켜진 허용 목록 제공처의 약관 점검 기한(L7, D-360) — source_terms 가 없으면(None) 비어 있어 예전과 글자 하나 다르지 않다
    hidden = tuple(f"{WATCHDOG_PREFIX} {terms_deadline.FINDING_BLOG}: {code}" for code in terms_deadline.FINDING_CODES) if snap.source_terms is not None else ()   # 허용 목록을 읽었으면 모음이 약관 기한의 사실을 직접 안다 — 같은 사실의 워치독 이슈는 싣지 않는다(두 줄이 되지 않게, 그리고 기한을 갱신한 직후 아직 안 닫힌 낡은 이슈가 새 알림으로 되살아나지 않게). 못 읽었으면(None) 이슈를 그대로 싣는다
    items = (watchdog_items(snap.issues, repo_url, hidden) + terms + pulls
             + run_items(snap.runs, snap.annotations, now, repo_url, names=snap.workflow_names)
             + approval_items(snap.approvals, repo_url, names=snap.workflow_names, branch_states=snap.branch_prs, branch_heads=snap.branch_pr_heads)
             + pause_items(snap.paused, repo_url, policy, today, bool(getattr(snap, "pause_unknown", False))) + blog_items(snap.blogs, snap.histories, now, repo_url, snap.published, paused, policy)
             + stats_items(snap.blogs, snap.histories, now) + draft_items(snap.drafts, now, repo_url, pull_states, ctx)
             + failure_items(snap.failures, repo_url) + note_items(snap.notes))
    unique, seen = [], set()
    for item in items:
        if item.id not in seen:
            seen.add(item.id)
            unique.append(item)
    return sort_items(_apply_decisions(unique, policy))


# ----------------------------------------------------------------------------
# 렌더링·표식·새 알림 판정
# ----------------------------------------------------------------------------
def _item_block(item):
    lines = [f"- **{safe_text(item.title, TITLE_MAX)}**"]
    meta = [part for part in (safe_text(item.detail, DETAIL_MAX), f"{fmt_kst(item.since)}부터" if item.since else "") if part]
    if meta:
        lines.append("  - " + " · ".join(meta))
    url, hint = safe_url(item.url), safe_text(item.hint, HINT_MAX)
    if url:
        lines.append(f"  - ▶ [바로 하기]({url})" + (f" — {hint}" if hint else ""))
    elif hint:
        lines.append(f"  - 안내: {hint}")
    return "\n".join(lines) + "\n"


BOARD_OMITTED = "초안 현황은 길이 제한으로 줄였습니다. 실행 요약(Actions)에서 볼 수 있습니다."


def _board_text(board, used, limit, reserve):
    """초안 현황 구역(draft_board 의 마크다운)을 본문에 넣는 글. 남은 길이에 통째로 들어갈 때만 넣고, 안 들어가면 한 줄 안내로, 그것도 안 들어가면 넣지 않는다.
    표는 항목이 아니라 머리 바로 아래에 고정이라 항목을 줄일 때도 먼저 자리를 잡는다."""
    text = str(board or "").strip()
    if not text:
        return ""
    for candidate in (text + "\n\n", BOARD_OMITTED + "\n\n"):
        if used + len(candidate) + reserve <= limit:
            return candidate
    return ""


def render(items, repo_url, limit=BODY_LIMIT, board="", banner=""):
    """마크다운 본문(섹션: 지금 해야 할 일 / 확인하면 좋은 것 / 참고). 같은 항목이면 항상 같은 글자(시각·경과 시간을 넣지 않는다).
    board 가 있으면(draft_board 의 초안 현황 구역) 머리 바로 아래, 항목 구역들 앞에 넣는다. 없으면 이 인자가 생기기 전과 글자 하나 다르지 않다.
    banner 가 있으면(예: 정책 파일을 읽지 못했을 때의 안내) 제목 바로 아래에 인용 한 줄로 넣는다(safe_text 를 거친다). 없으면(기본값) 글자 하나 다르지 않다.
    길이가 limit 을 넘으면 뒤쪽 항목을 잘라 내고 몇 건을 줄였는지 한 줄로 알린다."""
    items = sort_items(list(items))
    counts = {level: sum(1 for i in items if i.level == level) for level in LEVELS}
    head = ["# 확인 필요 모음", ""]
    if banner:
        head += [f"> {safe_text(banner, BANNER_MAX)}", ""]
    if not items:
        head.append(EMPTY_TEXT)
    else:
        head += [f"**지금 해야 할 일 {counts[LEVEL_ACTION]}건** · 확인하면 좋은 것 {counts[LEVEL_CHECK]}건 · 참고 {counts[LEVEL_INFO]}건", "",
                 "자동으로 모은 목록입니다. 해소되면 저절로 사라지고, 새로 해야 할 일이 생기면 코멘트로 알려 드립니다."]
    head_text = "\n".join(head) + "\n\n"
    doc_url = f"{repo_url}/blob/main/docs/OPS_INBOX.md"
    foot_text = ("\n---\n\n이 목록은 `[공통] 확인 필요 모음` 워크플로가 갱신합니다(2시간 간격으로 예약돼 있지만 GitHub 사정으로 보통 3~6시간마다 갱신됩니다. 직접 고쳐도 다음 갱신 때 덮어씁니다). "
                 "이 이슈는 공개입니다 — 비밀 값·수익·방문 수치는 싣지 않습니다. "
                 f"규칙·끄는 법: [docs/OPS_INBOX.md]({doc_url})\n")
    note_reserve = 200
    used = len(head_text) + len(foot_text)
    board_text = _board_text(board, used, limit, note_reserve)
    used += len(board_text)
    parts, last_level, shown = [], None, 0
    for item in items:
        block = ""
        if item.level != last_level:
            block += ("\n" if parts else "") + f"## {SECTION_TITLES[item.level]} ({counts[item.level]}건)\n\n"
        block += _item_block(item)
        if used + len(block) + note_reserve > limit:
            break
        parts.append(block)
        used += len(block)
        last_level = item.level
        shown += 1
    text = head_text + board_text + "".join(parts)
    if shown < len(items):
        text += f"\n… 외 {len(items) - shown}건은 길이 제한으로 줄였습니다. 실행 요약(Actions)에서 전체를 볼 수 있습니다.\n"
    return text + foot_text


@dataclass(frozen=True)
class Marker:
    hash: str
    items: tuple


_MARKER_RE = re.compile(r"<!--\s*ops-inbox:hash=([0-9a-f]{8,64});items=([a-z0-9_.:,]*)\s*-->")


def body_hash(visible):
    return hashlib.sha256(visible.encode("utf-8")).hexdigest()[:16]


def _marker_ids(ids):
    return tuple(sorted(set(ids))[:MARKER_IDS_MAX])


def make_marker(digest, ids):
    return f"<!-- ops-inbox:hash={digest};items={','.join(_marker_ids(ids))} -->"


def parse_marker(body):
    """본문 끝의 숨은 표식 → Marker(hash, items). 없거나 모양이 틀리면 None. 인용된 문구와 헷갈리지 않게 마지막 것을 쓴다."""
    matches = _MARKER_RE.findall(str(body or ""))
    if not matches:
        return None
    digest, ids = matches[-1]
    return Marker(digest, tuple(i for i in ids.split(",") if i))


def build_body(visible, ids):
    """이슈 본문 = 보이는 마크다운 + 숨은 표식(해시·알린 action id). 표식은 항상 맨 끝에 한 번만 붙인다."""
    return visible.rstrip() + "\n\n" + make_marker(body_hash(visible), ids) + "\n"


def needs_update(marker, visible, ids):
    """본문을 다시 써야 하나: 표식이 없거나, 보이는 본문의 해시나 알린 id 목록이 달라졌을 때만 True."""
    return marker is None or marker.hash != body_hash(visible) or marker.items != _marker_ids(ids)


def action_ids(items):
    return sorted(i.id for i in items if i.level == LEVEL_ACTION)


def draft_branch_pulls(pulls):
    """열린 PR(normalize_pull 결과) 중 초안 브랜치(ai/draft/…)에서 **이 저장소 안으로** 연 PR 의 번호 집합. 라벨이 아니라 브랜치 이름으로 알아본다 —
    초안 목록(라벨 `초안`)을 읽지 못한 점검에서도 이 PR 이 초안이라는 사실은 PR 목록만으로 안다(R2 수정 P2). 포크의 PR 은 뺀다(낯선 사람이 브랜치 이름만 흉내 낼 수 있다)."""
    found = set()
    for pr in pulls if isinstance(pulls, (list, tuple)) else []:
        if not isinstance(pr, dict) or pr.get("fork"):
            continue
        number = _as_int(pr.get("number"))
        if number is not None and str(pr.get("head_ref") or "").startswith(DRAFT_BRANCH_PREFIX):
            found.add(number)
    return found


def plan_notice(items, previous_ids, failures=(), draft_pulls=()):
    """(새로 알릴 action id 목록, 표식에 남길 id 목록).

    previous_ids 는 이전 표식의 id(표식이 없으면 None → 지금 있는 action 이 전부 '새 것').
    소스 조회가 실패한 때에는 그 소스의 이전 id 를 표식에 그대로 남긴다 — 조회 실패를 '해소됨'으로 오해했다가 복구 때
    같은 항목을 또 새 항목으로 알리지 않도록.

    초안 목록(drafts)만 읽지 못한 점검에서는 초안 PR 이 일반 PR 처럼 보여 열린 PR 규칙의 id(pr:<번호>:ready 등)로 올라온다. 그 줄은 새 알림에서 뺀다(표식에는 남는다 —
    복구되면 같은 PR 이 초안 항목 draft:<번호>:wait 으로 돌아와 그때 알린다). 뺄 PR 은 둘로 알아본다:
    ① draft_pulls — 초안 브랜치(ai/draft/…)에서 이 저장소 안으로 연 열린 PR 의 번호(draft_branch_pulls(snapshot.pulls)). 이전 표식에 기대지 않아서, 표식에 id 가 남지 않는
       3일 넘은 초안(확인 수준 draft:<번호>:stale 은 표식에 안 남는다)도 막는다(R2 수정 P2 — R2-1 은 ② 만 있어서 3일 이내 초안에만 통했고, 3일 넘은 초안은 한 번 더 알렸다).
    ② 이전 표식의 초안 항목 번호(draft:<번호>:…) — draft_pulls 를 모르는 옛 호출에서도 이미 알린 초안을 또 알리지 않게 하는 보조 장치다(표식에는 action 수준 id 만 남으므로 실제로는 draft:<번호>:wait 뿐).
    draft_pulls 가 없고 이전 표식도 없으면 아무것도 빼지 않는다(옛 호출과 글자 하나 다르지 않다)."""
    current = set(action_ids(items))
    previous = None if previous_ids is None else set(previous_ids)
    new = sorted(current if previous is None else current - previous)
    carried = set()
    if previous:
        prefixes = tuple(p for source, _reason in failures for p in SOURCE_PREFIXES.get(source, ()))
        if prefixes:
            carried = {i for i in previous if i.startswith(prefixes) and i not in current}
    if any(source == "drafts" for source, _reason in failures):
        announced = {i.split(":")[1] for i in (previous or ()) if i.startswith("draft:") and i.count(":") == 2}
        announced |= {str(n) for n in (draft_pulls or ()) if isinstance(n, int) and not isinstance(n, bool)}
        new = [i for i in new if not (i.startswith("pr:") and i.count(":") == 2 and i.split(":")[1] in announced)]
    return new, sorted(current | carried)


def comment_text(owner, items, issue_url=""):
    """새 action 항목 알림 코멘트(휴대폰 푸시용 @멘션). 항목 제목은 safe_text 를 거쳐 다른 사람을 멘션하지 못한다."""
    mention = f"@{owner} " if owner and _LOGIN_RE.fullmatch(str(owner)) else ""
    lines = [f"{mention}새로 해야 할 일이 {len(items)}건 생겼습니다."]
    lines += [f"- {safe_text(item.title, TITLE_MAX)}" for item in items[:COMMENT_ITEMS_MAX]]
    if len(items) > COMMENT_ITEMS_MAX:
        lines.append(f"- … 외 {len(items) - COMMENT_ITEMS_MAX}건")
    url = safe_url(issue_url)
    lines += ["", f"▶ [모아 보기]({url})" if url else "이슈 본문의 '▶ 바로 하기' 링크로 바로 처리할 수 있습니다."]
    return "\n".join(lines)


def alert_lines(items):
    """새 action 항목을 휴대폰(텔레그램, pipeline/notify.py)으로 알릴 때 쓰는 제목 줄들. 코멘트(comment_text)와 같은 항목·같은 개수 제한(COMMENT_ITEMS_MAX)·
    같은 소독(safe_text)이고, 넘친 건수를 마지막 줄로 알린다. @멘션·링크는 없다(링크는 알림 버튼이 따로 단다)."""
    lines = [safe_text(item.title, TITLE_MAX) for item in items[:COMMENT_ITEMS_MAX]]
    if len(items) > COMMENT_ITEMS_MAX:
        lines.append(f"… 외 {len(items) - COMMENT_ITEMS_MAX}건")
    return lines


DRAFT_ALERTS_MAX = 3         # 한 번의 점검에서 '발행 대기' 알림으로 따로 보내는 초안(PR·이슈)의 수(넘는 것은 일반 '확인 필요' 알림 줄로 간다 — 한 실행의 텔레그램 5통 상한 안에서 일반 알림 한 통을 남긴다)
_DRAFT_WAIT_ID_RE = re.compile(r"^draft:([0-9]{1,9}):wait$")


def draft_waiting_alerts(new_items, drafts, repo_url, limit=DRAFT_ALERTS_MAX):
    """새로 알릴 action 항목 중 '초안 대기'(id `draft:<번호>:wait`)를 텔레그램 `📝 발행 대기` 알림(pipeline/notify.py 의 notify_draft_waiting) 재료로 바꾼다.
    돌려주는 값: ([{channel, title, where, url}, …] 최대 limit 건, 그 알림이 맡은 항목 id 집합).

    알림이 맡은 항목은 일반 확인 필요 알림(alert_lines)의 줄에서 빼야 한다 — 같은 초안이 텔레그램에 두 번 가지 않게(호출하는 쪽이 한다). 일반 알림에 초안이 남는 것은
    limit 을 넘는 때뿐이다. 초안 PR(Chance 승인 흐름, R2-4 2026-11-09)과 초안 이슈(티스토리·네이버 초안 패키지 — 2026-12-30 운영자 확정)를 모두 이 알림으로 보낸다:
    PR 은 `PR #N — 읽고 병합하면 공개, 닫으면 폐기됩니다` 와 `/pull/N` 버튼, 이슈는 `GitHub 이슈 #N 를 열어 본문을 복사해 붙여넣고 발행하세요` 와 `/issues/N` 버튼이다.
    제목·채널은 외부(AI·사람) 글이라 draft_items 와 같은 무력화를 거치고(notify 가 한 번 더 소독한다), 링크는 번호로 직접 만든다(API 가 준 주소는 쓰지 않는다)."""
    pending = {d["number"]: d for d in pending_drafts(drafts) if d["kind"] in ("pull", "issue")}
    out, handled = [], set()
    for item in new_items:
        found = _DRAFT_WAIT_ID_RE.fullmatch(item.id)
        draft = pending.get(int(found.group(1))) if found else None
        if draft is None or len(out) >= limit:
            continue
        number = draft["number"]
        if draft["kind"] == "pull":
            where, url = f"PR #{number} — 읽고 병합하면 공개, 닫으면 폐기됩니다", f"{repo_url}/pull/{number}"
        else:
            where, url = f"GitHub 이슈 #{number} 를 열어 본문을 복사해 붙여넣고 발행하세요", f"{repo_url}/issues/{number}"
        out.append({"channel": ext(draft.get("channel") or "", 30) or "채널 표시 없음", "title": _draft_title_text(draft, DRAFT_TITLE_MAX), "where": where, "url": url})
        handled.add(item.id)
    return out, handled
