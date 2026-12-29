"""텔레그램 알림 — 새 글 발행·초안 발행 대기·확인 필요를 휴대폰으로 알린다(표준 라이브러리만, Python 3.10 이상).

운영자가 GitHub 화면을 열지 않아도 '새 글이 올라갔다', 'Blogger 초안이 올라와 게시를 기다린다', '확인할 일이 생겼다'를 휴대폰 알림으로 받게 하는 알림 계층이다.
운영자용 설명서: .github/editorial/TELEGRAM_SETUP.md / 구조·실패 격리: docs/ARCHITECTURE.md §4-5 / 토큰 취급 규칙: docs/SECURITY_GUARDRAILS.md G-C12
운영자 요청함(AI 의 요청 알림 notify_ai_request·응답 이슈 접수 확인 notify_reply_received·notify_task_received·접수 뒤 고쳐진 이슈 알림 notify_issue_edited)의 호출 자리는 pipeline/operator_loop.py — docs/ARCHITECTURE.md §4-6

설정: 환경변수 TELEGRAM_BOT_TOKEN·TELEGRAM_CHAT_ID(GitHub Secrets → 단계의 env). 둘 중 하나라도 비면 **비활성**이다 — 아무것도 보내지 않고 성공으로 끝난다.

원칙
  1. 알림은 보조다. 어떤 경우에도 예외를 호출한 쪽으로 던지지 않고 Result(ok·sent·status·reason·detail)를 돌려준다. 글 게시·초안 업로드·점검 이슈의 결과와
     종료 코드는 알림 때문에 바뀌지 않는다.
  2. **토큰·채팅 ID 는 로그·예외·출력·명령 줄 어디에도 나오지 않는다.** 이 서비스는 토큰이 요청 주소의 경로(https://api.telegram.org/bot<토큰>/sendMessage)에
     들어가므로, 연결 오류 문구를 그대로 출력하면 주소와 함께 토큰이 공개 Actions 로그로 샌다(requests 의 예외 문자열이 요청 주소를 담는 것이 전형적인 사고다).
     그래서 (a) 모든 예외를 잡아 **클래스 이름만** 쓰고 예외 문구·요청 객체·원 예외(`__cause__`)는 어디에도 싣지 않으며,
     (b) 텔레그램이 준 오류 설명(description)과 호출한 쪽에 돌려주는 모든 글은 토큰·채팅 ID(와 URL 인코딩 형태·토큰 절반)를 글자 그대로 지우고
     비밀 모양 패턴(llm.mask)으로 한 번 더 가린 뒤에만 내보내며, (c) 토큰은 요청 주소 말고는 어디에도 쓰지 않는다(헤더·본문·명령 줄에 넣지 않는다).
  3. 길이·전송량 상한: 본문 3,800자(UTF-16 단위로 보수적으로 계산, 텔레그램 한도는 4,096), 한 실행(프로세스)에서 5통, 통 사이 1.1초.
  4. 외부·AI 유래 글(제목·출처 이름)은 소독해서 쓴다: 비밀 모양 가리기 → 보이지 않는 문자·제어 문자 제거 → 한 줄로 접기('::'·'##[' 풀어 씀) → 길이 제한 →
     (HTML 알림이면) 글 속 https://…·tg://… 를 글자로만(defang_urls: ':' 를 전각 콜론으로) → &·<·> 이스케이프. 주소는 허용 목록(allowed_url)만
     링크·버튼으로 쓰고 나머지는 글자로만 둔다.
  5. 재시도(L7, D-362 — 예전에는 종류마다 한 번): 일시 오류(429·네트워크 오류·시간 초과·5xx)는 한 통에 최대 3번 다시 보낸다(429 는 retry_after 1–10초, 네트워크 오류·5xx 는 2 → 4 → 8초 간격). 규칙 셋이 겹친다.
     ① 텔레그램이 받았을 수 있는 실패(요청을 다 보낸 뒤 응답이 끊김 — Reply.lost — 과 5xx 응답: 게이트웨이는 텔레그램이 처리한 뒤에도 5xx 를 준다)는 한 번만 다시 보낸다(UNSURE_RETRIES) — 같은 통이 두 번 가는 일을
     예전보다 늘리지 않는다. 3번까지 가는 것은 확실히 안 간 실패(연결 거부·이름 풀이·핸드셰이크)와 429 뿐이다. 텔레그램에는 중복을 가리는 표식이 없어 한 번의 중복은 놓치는 것보다 낫다고 정했다.
     ② 통마다 첫 재시도 한 번은 언제나 보장한다(예전과 같다). 한 실행 전체의 상한(extra_retries_for — 기본 5통은 4번·3통 이하는 6번·8통(텔레그램 수신)은 0번)은 그 위의 추가 재시도(2·3번째)에만 쓴다 —
     텔레그램이 통째로 막혀 있어도 한도 8통까지(1–8통) 최악 시간이 RUN_TIME_BUDGET(270초) 안에 들어 알림 워크플로의 5분 제한 안에 끝난다(9통 이상은 통마다 보장되는 첫 재시도만으로 예산을 넘어 구조상 안 된다 — 한도를 올리려면 첫 재시도를 줄이는 별도 설계가 필요하다).
     ③ HTML 알림이 400(엔티티 해석 실패)이면 서식 없이 한 번 더, 버튼이 거부되면(400 BUTTON…) 버튼 없이 한 번 더. **영구 오류(400·401·403·404 와 그 밖의 4xx)는 다시 시도하지 않고** 실패(Result)로 돌려줘
     호출한 쪽이 로그·::warning:: 으로 남긴다. 이미 보낸 통은 다시 보내지 않는다(다시 보내는 것은 실패한 그 통뿐).

명령 줄: python -m pipeline.notify <chance-published [--commit HEAD] | main-check-failed | test | status>
  외부 값(제목·토큰)을 명령 줄 인자로 받지 않는다 — 글은 git 커밋의 파일에서, 토큰·커밋·올린 사람·실행 번호는 환경변수에서만 읽는다(main-check-failed 는 Actions 가 주는 값만).
  종료 코드: 0 정상(건너뜀 포함, chance-published·main-check-failed 는 전송이 실패해도 0 — 실패는 ::warning:: 로 드러난다) / 1 test 가 실패 / 2 사용법 오류
"""
import argparse
import html
import importlib.util
import json
import os
import re
import socket
import subprocess
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from collections import namedtuple
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from pipeline.console import (INVISIBLE_CODEPOINTS, INVISIBLE_RE, clean_secret, md_cell, one_line, safe_output,
                              secret_was_cleaned)
from pipeline.llm import mask

ROOT = Path(__file__).resolve().parent.parent

ENV_TOKEN = "TELEGRAM_BOT_TOKEN"
ENV_CHAT = "TELEGRAM_CHAT_ID"
# ---- 기본 꺼짐 알림 스위치(2026-12-30 운영자 요청: @Blog_Auto_Bot 으로 오던 GitHub 실패 알림 둘을 끄기) ----
# 값이 이 이름의 환경변수로 '1'·'true'·'yes'·'on' 일 때만 그 알림을 보낸다. 값이 없거나 그 밖의 값이면 꺼짐(보내지 않음).
#   ENV_MAIN_CHECK_ALERT:              🚨 main 검사 실패 알림(guardrails.yml 의 alert 잡 → `main-check-failed`)
#   ENV_OPS_WORKFLOW_FAILURE_ALERT:    📌 확인 필요 모음 알림에서 '워크플로 실패 — …' 줄(scripts/ops_inbox.py)
ENV_MAIN_CHECK_ALERT = "TELEGRAM_MAIN_CHECK_ALERT"
ENV_OPS_WORKFLOW_FAILURE_ALERT = "TELEGRAM_OPS_WORKFLOW_FAILURE_ALERT"
ALERT_ON_VALUES = ("1", "true", "yes", "on")
API_BASE = "https://api.telegram.org"
TIMEOUT_SECONDS = 15            # 요청 하나의 소켓 제한
RETRY_AFTER_MAX = 10            # 429 의 retry_after 를 기다리는 시간의 상한(초)
NETWORK_RETRY_WAIT = 2          # 네트워크 오류·5xx 뒤 다시 시도하기 전의 첫 대기(초)
TRANSIENT_RETRIES = 3           # 일시 오류(429·네트워크 오류·시간 초과·5xx)로 실패한 한 통을 다시 보내는 최대 횟수(L7, D-362 — 예전에는 종류마다 한 번이라 2초 안에 안 풀리는 장애에 통이 사라졌다)
RETRY_BACKOFF = (NETWORK_RETRY_WAIT, 4, 8)      # 네트워크 오류·5xx 의 대기(초)를 2 → 4 → 8 로 늘린다(429 는 텔레그램이 알려 준 retry_after, 1–RETRY_AFTER_MAX 초)
MAX_RETRIES_PER_RUN = 6         # 한 실행(프로세스) 전체의 '추가 재시도'(통마다 보장되는 첫 재시도 위의 2·3번째 재시도) 상한의 최댓값. 실제 상한은 통 수에 맞춰 줄어든다(extra_retries_for)
RUN_TIME_BUDGET = 270           # 한 실행이 알림을 보내는 데 쓰는 최악 시간(초) — 알림 워크플로의 가장 짧은 제한 5분(300초)에 30초 여유. 텔레그램이 통째로 막혀도(한도 8통까지) 이 안에 끝나게 추가 재시도 상한을 정한다
UNSURE_RETRIES = 1              # 텔레그램이 받았을 수 있는 실패(요청을 다 보낸 뒤 응답이 끊김 — Reply.lost — 과 5xx 응답)를 다시 보내는 횟수 상한. 같은 통이 두 번 가는 일을 예전(한 번)보다 늘리지 않는다
TEXT_LIMIT = 3800               # 본문 길이 상한(UTF-16 단위). 텔레그램의 한도는 4,096(엔티티 해석 뒤 길이)이라 여유를 둔다
MAX_MESSAGES = 5                # 한 실행(프로세스)에서 보내는 통 수 상한
SEND_GAP_SECONDS = 1.1          # 통 사이 간격(같은 채팅에는 초당 1통이 안전하다)
MAX_RESPONSE_BYTES = 65536      # 응답 본문은 이만큼만 읽는다
DESCRIPTION_LIMIT = 120         # 텔레그램이 준 오류 설명을 로그에 싣는 길이
TITLE_LIMIT = 120
SHORT_LIMIT = 60
WHERE_LIMIT = 200
LINE_LIMIT = 160
MAX_BUTTONS = 4
RAW_CAP_FACTOR, RAW_CAP_MIN = 10, 2000   # clean_text 가 읽는 원문의 상한: max(limit × 10, 2000)자
MAX_LINES = 10                  # 확인 필요 모음 알림의 줄 수 상한(코멘트와 같은 8개 항목 + '… 외 N건' 한 줄에 여유)
URL_LIMIT = 600
GIT_TIMEOUT = 30
MAX_NEW_FILES = 10              # 한 커밋에서 알리는 새 글 파일의 상한(그 이상은 이상 징후)

SKIP_LINE = "텔레그램 알림: 건너뜀(시크릿 없음)"
SKIP_MAIN_CHECK_ALERT_LINE = "텔레그램 알림: 건너뜀(설정 꺼짐 — main 검사 실패 알림)"
WARNING_LINE = ("::warning::텔레그램 알림을 보내지 못했습니다. 이유는 바로 앞 로그 줄에 있고, "
                "Actions 의 '[공통] 텔레그램 알림 시험' 으로 연결을 점검할 수 있습니다(글 게시에는 영향이 없습니다).")
ERROR_LINE = "::error::텔레그램 알림 시험이 실패했습니다. 이유와 조치는 실행 요약과 바로 앞 로그 줄에 있습니다."

# 알림 문구의 그림 문자(소스에는 코드 포인트로만 적는다 — 어떤 콘솔·편집기에서도 깨지지 않게)
OK_MARK, PIN_MARK, MEMO_MARK, WAIT_MARK = (chr(0x2705), chr(0x1F4CC), chr(0x1F4DD), chr(0x23F3))
ALERT_MARK = chr(0x1F6A8)       # 🚨
BELL_MARK, SIREN_MARK = chr(0x1F514), chr(0x1F6A8)

# 운영자 요청함(AI 의 요청·운영자의 응답, pipeline/operator_loop.py): 요청 종류와 한국어 라벨, 요청 번호 모양, 글자 수 상한. 사용자 지시 2026-10-28
REQUEST_KIND_LABELS = {"merge": "병합 부탁", "run": "실행 부탁", "confirm": "확인 부탁", "decision": "결정 부탁", "info": "알림", "merged": "병합완료 확인"}
REQUEST_ANSWER_KINDS = ("confirm", "decision")     # 운영자가 양식으로 답해야 하는 종류('답하는 법' 한 줄을 붙인다)
REQUEST_ID_RE = re.compile(r"R-[0-9]{3}")       # 정본 — 요청 파일 이름·앞머리 id·로그·기록은 이 꼴 그대로. 운영자가 읽는 글은 display_id 로 `r090` 꼴(2026-11-04 운영자 요청)
REQUEST_TITLE_LIMIT = 80
REQUEST_SUMMARY_LIMIT = 300
REPO_URL = "https://github.com/shine88pc/chanceblog"
NEW_ISSUE_URL = REPO_URL + "/issues/new/choose"
NEW_ANSWER_URL = REPO_URL + "/issues/new?template=ai-answer.yml"       # 새 답변 양식(대상번호)을 바로 여는 주소 — 허용 주소 규칙 안(블로그 저장소 경로). 확인 요청의 `답하기` 버튼
FLAGS = {"ko": chr(0x1F1F0) + chr(0x1F1F7), "en": chr(0x1F1FA) + chr(0x1F1F8)}
# 새 글 알림은 Pages 배포를 요청한 직후에 오고 주소 버튼이 같이 간다. 배포가 퍼지기 전에 열면 공개 CDN 이 그 404 를 최대 약 18분 보관해 독자에게도 한동안
# 404 가 돌아올 수 있다(docs/DEFECT_REGISTER.md D-41) — 그래서 문구로 3분 뒤에 열어 보게 한다.
DEPLOY_WAIT_NOTE = "사이트 배포가 끝나기까지 약 3분 걸립니다. 일찍 열면 404 가 최대 약 18분 보관될 수 있으니 3분 뒤에 열어 보세요."
# 글 머리말의 제목 줄을 읽지 못했을 때(따옴표가 깨진 제목 등, D-80) 빈 줄로 보내거나 파일 이름을 제목처럼 쓰지 않고 이 문구를 쓴다.
UNREADABLE_TITLE = "(제목을 읽지 못했습니다 · 글 머리말 확인 필요)"

# ---- 결과 -------------------------------------------------------------------
# ok: 문제가 없었다(보냈거나, 일부러 건너뜀) / sent: 실제로 전달됨 / status: HTTP 상태(없으면 None) / reason: 아래 분류 코드 / detail: 소독한 한 줄 설명
Result = namedtuple("Result", "ok sent status reason detail")

SENT, DISABLED, NOT_APPLICABLE = "sent", "disabled", "not_applicable"
BAD_TOKEN, BAD_CHAT, EMPTY_TEXT = "invalid_token", "invalid_chat_id", "empty_text"
UNAUTHORIZED, FORBIDDEN, NOT_FOUND = "unauthorized", "forbidden", "not_found"
CHAT_NOT_FOUND, BAD_REQUEST, PARSE_ERROR, BUTTON_ERROR = "chat_not_found", "bad_request", "parse_error", "button_error"
RATE_LIMITED, SERVER_ERROR, NETWORK, TIMEOUT = "rate_limited", "server_error", "network", "timeout"
BAD_RESPONSE, LIMIT, INTERNAL_ERROR = "bad_response", "limit", "internal_error"
REFUSED = "refused"             # 병합 요청의 PR 제목을 글자 그대로 보낼 수 없어(비밀 모양·보이지 않는 글자) 보내지 않았다(TG-STD)
TRANSIENT_REASONS = (RATE_LIMITED, NETWORK, TIMEOUT, SERVER_ERROR)       # 다시 보내 볼 일시 오류(L7, D-362). 그 밖의 실패(토큰·채팅·요청 모양)는 같은 요청이 같은 답이라 다시 보내지 않는다
UNSURE_REASONS = (SERVER_ERROR,)       # 응답이 왔어도 텔레그램이 이미 처리했을 수 있는 분류 — 앞의 게이트웨이(502·504 …)는 뒤에서 처리한 뒤에도 5xx 를 줄 수 있다(예전에도 한 번만 다시 보냈다). 429 는 처리하지 않았다는 뜻이라 여기에 없다

# 운영자에게 보여 주는 원인 설명(실행 요약·로그). 값(토큰·채팅 ID)은 어디에도 없다
REASON_TEXT = {
    SENT: "보냈습니다",
    DISABLED: "시크릿이 없어 건너뜀",
    NOT_APPLICABLE: "알릴 내용이 없어 건너뜀",
    BAD_TOKEN: "봇 토큰 모양이 올바르지 않습니다(숫자:영문숫자 모양이어야 합니다. 앞뒤 공백·따옴표·`bot` 글자가 섞이지 않았는지 확인)",
    BAD_CHAT: "채팅 ID 모양이 올바르지 않습니다(숫자여야 합니다. 앞뒤 공백·따옴표가 섞이지 않았는지 확인)",
    EMPTY_TEXT: "보낼 글이 비어 있습니다",
    UNAUTHORIZED: "토큰이 틀렸거나 폐기됐습니다(401) — BotFather 에서 토큰을 확인하고 시크릿을 새 값으로 바꾸세요",
    NOT_FOUND: "봇을 찾을 수 없습니다(404) — 토큰을 끝까지 복사했는지 확인하세요",
    CHAT_NOT_FOUND: "채팅 ID 가 틀렸습니다(400 chat not found) — 휴대폰에서 봇에게 먼저 /start 를 보내고 올바른 채팅 ID 를 등록하세요",
    FORBIDDEN: "봇이 이 채팅에 보낼 수 없습니다(403) — 휴대폰에서 봇에게 /start 를 보냈는지, 봇을 차단하거나 대화를 지우지 않았는지 확인하세요",
    BAD_REQUEST: "텔레그램이 요청을 거부했습니다(400)",
    PARSE_ERROR: "텔레그램이 글의 서식을 해석하지 못했습니다(400)",
    BUTTON_ERROR: "텔레그램이 버튼 주소를 거부했습니다(400)",
    RATE_LIMITED: "너무 자주 보내 잠시 막혔습니다(429) — 잠시 뒤 다시 시도하세요",
    SERVER_ERROR: "텔레그램 서버 오류입니다(5xx) — 일시적일 수 있습니다",
    NETWORK: "텔레그램에 연결하지 못했습니다(네트워크 오류) — 일시적일 수 있습니다",
    TIMEOUT: "텔레그램이 제한 시간 안에 답하지 않았습니다 — 일시적일 수 있습니다",
    BAD_RESPONSE: "텔레그램의 응답을 읽을 수 없습니다",
    LIMIT: f"한 실행에서 보내는 통 수 상한({MAX_MESSAGES}통)에 도달했습니다",
    INTERNAL_ERROR: "알림 모듈 안에서 예기치 않은 오류가 났습니다",
    REFUSED: "PR 제목에 비밀 모양이나 보이지 않는 글자가 있어 글자 그대로 보낼 수 없어 보내지 않았습니다(PR 제목은 고치거나 줄이지 않고 그대로만 보냅니다)",
}

# ---- 입력 소독 ---------------------------------------------------------------
_TOKEN_RE = re.compile(r"[0-9]{3,20}:[A-Za-z0-9_\-]{20,100}")
_CHAT_RE = re.compile(r"-?[0-9]{1,20}|@[A-Za-z][A-Za-z0-9_]{3,31}")
# 글자 순서를 뒤집거나 보이지 않게 만드는 문자(소프트 하이픈·폭 없는 공백·방향 제어·단어 결합자·BOM). 목록은 pipeline/console.py 한 곳에 있다 — 시크릿 값 정리(console.clean_secret)가 같은 목록을 쓴다.
_INVISIBLE_CODEPOINTS = INVISIBLE_CODEPOINTS
_INVISIBLE_RE = INVISIBLE_RE
_SURROGATE_RE = re.compile("[" + chr(0xD800) + "-" + chr(0xDFFF) + "]")       # 짝 없는 서로게이트는 UTF-8 로 인코딩할 수 없다
_URL_SCHEME_RE = re.compile(r"(?i)\b(https?|ftp|tg)://")
_URL_CHARS_RE = re.compile(r"[A-Za-z0-9\-._~:/?#@!$&'()*+,;=%]+")
_FULLWIDTH_COLON = chr(0xFF1A)
_FULLWIDTH_AT = chr(0xFF20)

# 링크·버튼으로 쓸 수 있는 주소(호스트, 경로 접두). 나머지는 글자로만 둔다 — 제목·출처 같은 외부 글이 알림에 낚시 링크를 끼우지 못하게 한다.
ALLOWED_URLS = (
    ("shine88pc.github.io", "/"),
    ("github.com", "/shine88pc/chanceblog"),
    ("www.blogger.com", "/"),
)


def clean_text(value, limit=TITLE_LIMIT):
    """외부·AI 유래 글을 알림에 넣을 한 줄로 소독한다: 비밀 모양 가리기 → 보이지 않는 문자·서로게이트 제거 → 한 줄로 접기(제어 문자는 공백,
    '::'·'##[' 풀어 씀) → limit 자 이하(넘으면 끝에 '…'). HTML 알림에는 이 결과를 escape_html 에 한 번 더 통과시켜 쓴다(자른 뒤에 이스케이프해야
    '&amp;' 같은 문자 참조가 중간에서 잘리지 않는다)."""
    raw = ("" if value is None else str(value))[:max(limit * RAW_CAP_FACTOR, RAW_CAP_MIN)]       # 아주 긴 글(수 MB)에 정규식을 돌리지 않게 보이는 부분보다 넉넉히만 읽는다
    raw = _SURROGATE_RE.sub("", _INVISIBLE_RE.sub("", mask(raw)))
    return one_line(raw, limit)


def escape_html(text):
    """텔레그램 HTML 모드에서 글자로 보일 값의 이스케이프: &·<·> 만 바꾼다(그 밖의 태그는 400 이 난다)."""
    return html.escape(str(text), quote=False)


def defang_urls(text):
    """글 속 주소(http·https·ftp·tg)가 링크가 되지 않게 ':' 를 전각 콜론으로 바꾼다. 허용 목록 밖 주소를 글자로만 보여 줄 때 쓴다."""
    return _URL_SCHEME_RE.sub(lambda match: match.group(1) + _FULLWIDTH_COLON + "//", str(text))


def safe_text(value, limit=TITLE_LIMIT):
    """HTML 알림에 글자로 넣을 외부·AI 유래 글(제목·출처·라벨): clean_text → defang_urls(글 속 https://…·tg://… 를 텔레그램이 링크로 바꾸지 못하게) →
    escape_html. 링크는 allowed_url 을 통과한 주소만 코드가 직접 건다."""
    return escape_html(defang_urls(clean_text(value, limit)))


def allowed_url(url, extra_prefixes=()):
    """링크·버튼으로 써도 되는 주소면 그 주소를, 아니면 빈 문자열. 허용: https 이고 호스트·경로 접두가 ALLOWED_URLS(또는 코드가 직접 준 extra_prefixes)에
    들어맞는 것. 사용자 정보(@)·포트·백슬래시·공백·따옴표·꺾쇠·제어 문자·'..' 경로 조각이 있으면 거절한다(허용 호스트로 보이게 속이는 주소와
    href 속성을 끊는 문자를 막는다). extra_prefixes 는 레지스트리의 블로그 주소처럼 **코드가 아는 신뢰할 수 있는 값**만 넘긴다(외부 글을 넘기지 않는다)."""
    text = "" if url is None else str(url)
    if not text or len(text) > URL_LIMIT or not _URL_CHARS_RE.fullmatch(text):
        return ""
    try:
        parts = urllib.parse.urlsplit(text)
        host = parts.hostname
    except ValueError:
        return ""
    # netloc 이 호스트 이름과 똑같아야 한다: 사용자 정보(`허용호스트@다른곳`)나 포트(`:8443`)가 있으면 둘이 달라 거절된다. 백슬래시·공백·따옴표는 위 글자 허용 목록이 이미 거른다.
    if parts.scheme != "https" or not host or parts.netloc.lower() != host:
        return ""
    segments = urllib.parse.unquote(parts.path).split("/")
    if any(segment in (".", "..") for segment in segments):
        return ""
    allowed = list(ALLOWED_URLS)
    for prefix in extra_prefixes or ():
        try:
            extra = urllib.parse.urlsplit(str(prefix))
        except ValueError:
            continue
        if extra.scheme == "https" and extra.hostname and extra.port is None:
            allowed.append((extra.hostname, extra.path.rstrip("/") or "/"))
    for allowed_host, allowed_path in allowed:
        if host != allowed_host:
            continue
        if allowed_path == "/" or parts.path == allowed_path or parts.path.startswith(allowed_path.rstrip("/") + "/"):
            return text
    return ""


def utf16_len(text):
    """텔레그램이 세는 글자 수에 가까운 UTF-16 코드 단위 수(이모지·희귀 한자는 2). 한글은 1."""
    return len(str(text).encode("utf-16-le", "surrogatepass")) // 2


def fit_text(text, limit=TEXT_LIMIT):
    """UTF-16 단위로 limit 이하가 되게 자르고, 잘리면 끝에 '…' 를 붙인다(코드 포인트 단위로 자르므로 서로게이트 쌍이 갈라지지 않는다)."""
    text = str(text)
    if utf16_len(text) <= limit:
        return text
    kept, used = [], 0
    for char in text:
        step = 2 if ord(char) > 0xFFFF else 1
        if used + step > limit - 1:
            break
        kept.append(char)
        used += step
    return "".join(kept).rstrip() + "…"


def html_to_plain(text):
    """HTML 알림에서 태그를 걷고 문자 참조를 풀어 쓴 평문(서식 해석이 거부됐을 때나 너무 길 때의 안전망)."""
    return html.unescape(re.sub(r"<[^>]*>", "", str(text)))


def _pairs(buttons):
    out = []
    for item in buttons or ():
        if isinstance(item, (tuple, list)) and len(item) == 2:
            out.append((item[0], item[1]))
    return out


# ---- 전송 한도(한 실행 안에서 공유) ----------------------------------------------
def extra_retries_for(limit):
    """한 실행(통 수 상한 limit)의 추가 재시도 상한(L7, D-362) — 통마다 보장되는 첫 재시도 위의 2·3번째 재시도를 한 실행 전체에서 몇 번까지 허용하는가.
    텔레그램이 통째로 막혀 모든 요청이 제한 시간(TIMEOUT_SECONDS)까지 가도 알림이 RUN_TIME_BUDGET 안에 끝나게 정한다: 한 통이 치르는 최악(요청 2번 + 첫 재시도 전 대기 + 통 사이 간격)을 limit 통 치르고
    남는 시간에, 추가 재시도 하나의 최악(요청 한 번 + 가장 긴 대기)이 몇 번 들어가는지다(최대 MAX_RETRIES_PER_RUN). 기본 5통은 4번, 3통 이하는 6번, 8통(텔레그램 수신)은 0번이다 —
    한도 1–8통에서 최악이 RUN_TIME_BUDGET 을 넘지 않는다(가짜 시계로 끝까지 실패시키는 시험이 지킨다). 9통 이상은 통마다 보장되는 첫 재시도만으로 예산을 넘어(9통 약 298초) 이 식으로도 맞출 수 없다 — 한도를 9 이상으로 올리려면 첫 재시도를 줄이는 별도 설계가 필요하다."""
    per_message = 2 * TIMEOUT_SECONDS + NETWORK_RETRY_WAIT + SEND_GAP_SECONDS
    per_extra = TIMEOUT_SECONDS + max(RETRY_AFTER_MAX, *RETRY_BACKOFF)
    return max(0, min(MAX_RETRIES_PER_RUN, int((RUN_TIME_BUDGET - limit * per_message) // per_extra)))


class Budget:
    """한 프로세스에서 보내는 통 수와 마지막 전송 시각, 그리고 추가 재시도(통마다 보장되는 첫 재시도 위의 것)의 남은 수. 기본 인스턴스를 모든 Notifier 가 나눠 쓴다(루프 버그가 채팅을 도배하지 못하게).
    retries 를 안 주면 통 수 상한(limit)에 맞춘 값(extra_retries_for)이다."""

    def __init__(self, limit=MAX_MESSAGES, gap=SEND_GAP_SECONDS, retries=None):
        self.limit, self.gap = limit, gap
        self.retries = extra_retries_for(limit) if retries is None else retries
        self.reset()

    def reset(self):
        self.used, self.last, self.retries_left = 0, None, self.retries


_DEFAULT_BUDGET = Budget()


def reset_budget():
    """기본 한도를 처음 상태로(시험이 쓴다)."""
    _DEFAULT_BUDGET.reset()


Reply = namedtuple("Reply", "kind status body headers lost", defaults=(False,))     # kind: ok | http | timeout | network / lost: 요청을 다 보낸 뒤 응답이 끊겨 텔레그램이 받았는지 모르는 실패(L7, D-362)


class Notifier:
    """텔레그램 전송기. 환경변수(또는 넘겨 받은 environ)에서 토큰·채팅 ID 를 읽는다. 값은 이 객체 안에만 있고 repr·str·결과·출력에 나오지 않는다.

    opener(request, timeout=…)·sleep(초)·clock() 은 시험이 가짜로 바꿔 끼운다(기본: urllib.request.urlopen·time.sleep·time.monotonic).
    모든 공개 메서드는 예외를 던지지 않고 Result 를 돌려준다."""

    def __init__(self, environ=None, opener=None, sleep=None, clock=None, budget=None):
        environ = os.environ if environ is None else environ
        # 값에 보이지 않는 문자(채팅 앱에서 복사할 때 섞이는 폭 없는 공백 등)가 있으면 지운다(console.clean_secret) — 보이지 않는 문자가 없는 값은 예전의 `.strip()` 과 같다
        self._token = clean_secret(environ.get(ENV_TOKEN))
        self._chat = clean_secret(environ.get(ENV_CHAT))
        self._opener, self._sleep, self._clock = opener, sleep, clock
        self.budget = budget if budget is not None else _DEFAULT_BUDGET

    def __repr__(self):
        return f"<Notifier enabled={self.enabled}>"

    __str__ = __repr__

    @property
    def enabled(self):
        """토큰과 채팅 ID 가 모두 있으면 True(모양이 맞는지는 보낼 때 본다)."""
        return bool(self._token and self._chat)

    # ---- 비밀 지우기 ---------------------------------------------------------
    def _secret_forms(self):
        forms = set()
        for raw in (self._token, self._chat):
            if len(raw) >= 4:
                forms.update({raw, urllib.parse.quote(raw, safe=""), urllib.parse.quote(raw), urllib.parse.quote_plus(raw)})
        bot_id, _, secret = self._token.partition(":")
        forms.update(part for part in (bot_id, secret) if len(part) >= 6)
        return sorted(forms, key=len, reverse=True)

    def scrub(self, text):
        """text 에서 토큰·채팅 ID(와 URL 인코딩 형태·토큰의 숫자·비밀 절반)를 글자 그대로 지우고, 비밀 모양 패턴(llm.mask)으로 한 번 더 가린다."""
        out = "" if text is None else str(text)
        for form in self._secret_forms():
            out = re.sub(re.escape(form), "***", out, flags=re.IGNORECASE)
        return mask(out)

    def _result(self, ok, sent, status, reason, detail=""):
        return Result(bool(ok), bool(sent), status, reason, one_line(self.scrub(detail), DESCRIPTION_LIMIT))

    # ---- 전송 ------------------------------------------------------------------
    def send_message(self, text, parse_mode=None, buttons=None, silent=False, extra_prefixes=()):
        """한 통을 보낸다. parse_mode 는 None(평문) 또는 'HTML'. buttons: [(라벨, 주소), …](허용 목록의 주소만 버튼이 된다, 최대 4개, 한 줄).
        silent=True 면 소리 없는 알림. 항상 Result 를 돌려준다(예외 없음)."""
        try:
            return self._send(text, parse_mode, buttons, silent, tuple(extra_prefixes or ()))
        except Exception as exc:  # noqa: BLE001 - 알림은 보조다: 어떤 예외도 호출한 쪽으로 보내지 않는다(클래스 이름만 남긴다)
            return self._result(False, False, None, INTERNAL_ERROR, type(exc).__name__)

    def _send(self, text, parse_mode, buttons, silent, extra_prefixes):
        if not self.enabled:
            return Result(True, False, None, DISABLED, "")
        if not _TOKEN_RE.fullmatch(self._token):
            return self._result(False, False, None, BAD_TOKEN)
        if not _CHAT_RE.fullmatch(self._chat):
            return self._result(False, False, None, BAD_CHAT)
        if parse_mode not in (None, "HTML"):
            raise ValueError("parse_mode")
        body = "" if text is None else str(text)
        body = _SURROGATE_RE.sub("", body)
        if not body.strip():
            return self._result(False, False, None, EMPTY_TEXT)
        if self.budget.used >= self.budget.limit:
            return self._result(False, False, None, LIMIT)
        self._wait_turn()
        self.budget.used += 1
        payload = self._payload(body, parse_mode, buttons, silent, extra_prefixes)
        try:
            return self._deliver(payload)
        finally:
            self.budget.last = self._now()

    def _now(self):
        return (self._clock or time.monotonic)()

    def _pause(self, seconds):
        if seconds > 0:
            (self._sleep or time.sleep)(seconds)

    def _wait_turn(self):
        if self.budget.last is not None:
            self._pause(self.budget.gap - (self._now() - self.budget.last))

    def _payload(self, body, parse_mode, buttons, silent, extra_prefixes):
        if parse_mode == "HTML" and utf16_len(body) > TEXT_LIMIT:      # 우리 문구는 이보다 훨씬 짧다 — 길면 서식을 버리고 평문으로(태그를 자르다 깨지 않게)
            body, parse_mode = html_to_plain(body), None
        chat = int(self._chat) if re.fullmatch(r"-?[0-9]+", self._chat) else self._chat
        payload = {"chat_id": chat, "text": fit_text(body), "link_preview_options": {"is_disabled": True}}
        if parse_mode:
            payload["parse_mode"] = parse_mode
        if silent:
            payload["disable_notification"] = True
        row = []
        for label, url in _pairs(buttons)[:MAX_BUTTONS]:
            safe = allowed_url(url, extra_prefixes)
            text = clean_text(label, 30)
            if safe and text:
                row.append({"text": text, "url": safe})
        if row:
            payload["reply_markup"] = {"inline_keyboard": [row]}
        return payload

    def _request(self, payload):
        url = f"{API_BASE}/bot{self._token}/sendMessage"
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8", "replace")
        return urllib.request.Request(url, data=data, method="POST",
                                      headers={"Content-Type": "application/json; charset=utf-8", "User-Agent": "chanceblog-notify"})

    @staticmethod
    def _read_json(response):
        try:
            raw = response.read(MAX_RESPONSE_BYTES)
            data = json.loads(raw.decode("utf-8", "replace"))
        except Exception:  # noqa: BLE001 - 읽을 수 없는 본문은 '본문 없음'으로 본다(내용·예외 문구를 쓰지 않는다)
            return None
        return data if isinstance(data, dict) else None

    def _post(self, payload):
        """요청 한 번. 예외는 모두 분류(timeout·network)로 바꾸고 문구를 버린다."""
        opener = self._opener or urllib.request.urlopen
        try:
            response = opener(self._request(payload), timeout=TIMEOUT_SECONDS)
        except urllib.error.HTTPError as exc:
            body, headers = self._read_json(exc), getattr(exc, "headers", None)
            status = getattr(exc, "code", None)
            try:
                exc.close()
            except Exception:  # noqa: BLE001
                pass
            return Reply("http", status if isinstance(status, int) else None, body, headers)
        except (socket.timeout, TimeoutError):
            return Reply("timeout", None, None, None, True)       # 응답을 기다리다 끊겼다 — 요청은 이미 갔으니 텔레그램이 받았을 수 있다(lost)
        except urllib.error.URLError as exc:                       # 연결·전송 단계의 실패(연결 거부·이름 풀이·핸드셰이크·보내다 시간 초과) — 받지 못했다
            reason = getattr(exc, "reason", None)
            return Reply("timeout" if isinstance(reason, (socket.timeout, TimeoutError)) else "network", None, None, None)
        except Exception:  # noqa: BLE001 - OSError·http.client 오류·잘못된 주소(ValueError) 등: 문구에 요청 주소가 들어 있을 수 있어 버린다
            return Reply("network", None, None, None, True)       # URLError 로 감싸지 않은 실패는 응답을 읽다 끊긴 것(ConnectionResetError·RemoteDisconnected …)이라 받았는지 모른다(lost)
        try:
            status = getattr(response, "status", None)
            if status is None:
                status = response.getcode()
            body = self._read_json(response)
            headers = getattr(response, "headers", None)
        except Exception:  # noqa: BLE001
            return Reply("network", None, None, None, True)       # 응답은 왔는데 읽다 실패했다 — 받았는지 모른다(lost)
        finally:
            try:
                response.close()
            except Exception:  # noqa: BLE001
                pass
        return Reply("ok", status if isinstance(status, int) else None, body, headers)

    @staticmethod
    def _description(reply):
        body = reply.body if isinstance(reply.body, dict) else {}
        value = body.get("description")
        return value if isinstance(value, str) else ""

    def _classify(self, reply):
        """응답 → (reason, 설명). 보냈으면 (SENT, '')."""
        if reply.kind == "timeout":
            return TIMEOUT, ""
        if reply.kind == "network":
            return NETWORK, ""
        description = self._description(reply)
        if reply.kind == "ok":
            ok = isinstance(reply.body, dict) and reply.body.get("ok") is True
            return (SENT, "") if reply.status == 200 and ok else (BAD_RESPONSE, description)
        status, lowered = reply.status, description.lower()
        if status == 400:
            if "chat not found" in lowered:
                return CHAT_NOT_FOUND, description
            if "parse entities" in lowered or "unsupported start tag" in lowered:
                return PARSE_ERROR, description
            if "button" in lowered:
                return BUTTON_ERROR, description
            return BAD_REQUEST, description
        if status == 401:
            return UNAUTHORIZED, description
        if status == 403:
            return FORBIDDEN, description
        if status == 404:
            return NOT_FOUND, description
        if status == 429:
            return RATE_LIMITED, description
        if isinstance(status, int) and status >= 500:
            return SERVER_ERROR, description
        return BAD_REQUEST, description

    @staticmethod
    def _retry_after(reply):
        """429 응답의 기다릴 시간(초): 본문의 parameters.retry_after, 없으면 Retry-After 헤더, 둘 다 없으면 1. 1~RETRY_AFTER_MAX 로 맞춘다."""
        value = None
        body = reply.body if isinstance(reply.body, dict) else {}
        params = body.get("parameters")
        if isinstance(params, dict):
            value = params.get("retry_after")
        if value is None and reply.headers is not None:
            try:
                value = reply.headers.get("Retry-After")
            except Exception:  # noqa: BLE001
                value = None
        try:
            seconds = int(float(value))
        except (TypeError, ValueError, OverflowError):
            seconds = 1
        return max(1, min(seconds, RETRY_AFTER_MAX))

    def _deliver(self, payload):
        """요청을 보내고 재시도·대체 전송을 한다(L7, D-362). 일시 오류(429·네트워크 오류·시간 초과·5xx)는 한 통에 최대 TRANSIENT_RETRIES(3)번 다시 보낸다 — 429 는 알려 준 retry_after(1–10초),
        네트워크 오류·5xx 는 2 → 4 → 8초를 기다린다. 세 가지 규칙이 겹친다.
        ① 받았을 수 있는 실패(요청을 다 보낸 뒤 응답이 끊김 — Reply.lost — 과 5xx 응답: 게이트웨이는 텔레그램이 처리한 뒤에도 5xx 를 준다)는 UNSURE_RETRIES(1)번만 다시 보낸다 — 같은 통이 두 번 가는 일을
        예전(한 번)보다 늘리지 않는다. 3번까지 가는 것은 확실히 안 간 실패(연결 단계의 실패)와 429 뿐이다.
        ② 통마다 첫 재시도 한 번은 언제나 보장한다(예전과 같다 — 앞 통이 한 실행의 재시도를 다 써도 뒤 통이 첫 재시도를 잃지 않는다). 한 실행 전체의 상한(budget.retries_left, extra_retries_for)은 그 위의
        추가 재시도(2·3번째)에만 쓴다 — 텔레그램이 통째로 막혀 있어도 한도 8통까지는 최악 시간이 RUN_TIME_BUDGET 안에 든다(extra_retries_for 설명 참고).
        ③ 서식 해석 실패(400)와 버튼 거부(400)는 각각 한 번 더 보낸다. **영구 오류(400·401·403·404 와 그 밖의 4xx)는 다시 보내지 않는다** — 같은 요청은 같은 답이고, 토큰·채팅 설정은 사람이 고쳐야 한다.
        요청은 한 통에 최대 6번(처음 1 + 일시 오류 3 + 서식 없이 1 + 버튼 없이 1). 이미 보낸 통(SENT)은 거기서 끝나 다시 보내지 않고, 다시 보내는 것은 실패한 그 통뿐이다(여러 통 중 하나가 실패해도 앞의 통은 그대로)."""
        used = {"parse": False, "button": False}
        retries = waits = unsure = 0         # retries: 이 통의 일시 오류 재시도 횟수 / waits: 그 가운데 네트워크·5xx 대기 횟수(대기를 2 → 4 → 8 로 늘리는 순번 — 429 의 대기는 텔레그램이 정한다) / unsure: 받았을 수 있는 실패 뒤의 재시도 횟수
        while True:
            reply = self._post(payload)
            reason, description = self._classify(reply)
            if reason == SENT:
                return self._result(True, True, reply.status, SENT)
            maybe_sent = reply.lost or reason in UNSURE_REASONS
            if (reason in TRANSIENT_REASONS and retries < TRANSIENT_RETRIES
                    and not (maybe_sent and unsure >= UNSURE_RETRIES)
                    and (retries == 0 or self.budget.retries_left > 0)):
                retries += 1
                unsure += 1 if maybe_sent else 0
                if retries > 1:                  # 첫 재시도는 통마다 보장(한 실행 상한과 별개) — 상한은 그 위의 추가 재시도에만 쓴다
                    self.budget.retries_left -= 1
                if reason == RATE_LIMITED:
                    self._pause(self._retry_after(reply))
                else:
                    self._pause(RETRY_BACKOFF[waits])
                    waits += 1
                continue
            if reason == PARSE_ERROR and payload.get("parse_mode") and not used["parse"]:
                used["parse"] = True
                payload = {**payload, "text": fit_text(html_to_plain(payload["text"]))}
                payload.pop("parse_mode", None)
                continue
            if reason == BUTTON_ERROR and payload.get("reply_markup") and not used["button"]:
                used["button"] = True
                payload = {key: value for key, value in payload.items() if key != "reply_markup"}
                continue
            return self._result(False, False, reply.status, reason, description or "")

    # ---- 이벤트별 알림 ---------------------------------------------------------
    def notify_chance_published(self, posts, run_info=None):
        """Chance 새 글(한·영 한 쌍) 발행 알림. posts: [{lang, title, category, source_name, url}, …] — url 은 예상 공개 주소(허용 목록이면 링크).
        run_info: {run_url(실행 기록 주소)·sha} 선택. 보낼 글이 없으면 NOT_APPLICABLE."""
        try:
            ordered = sorted((p for p in posts or () if isinstance(p, dict)), key=lambda p: 0 if p.get("lang") == "ko" else 1)
            if not ordered:
                return Result(True, False, None, NOT_APPLICABLE, "")
            text, buttons = format_chance_published(ordered, run_info or {})
            return self.send_message(text, parse_mode="HTML", buttons=buttons)
        except Exception as exc:  # noqa: BLE001
            return self._result(False, False, None, INTERNAL_ERROR, type(exc).__name__)

    def notify_draft_waiting(self, channel_label, title, where, url=None, extra_prefixes=()):
        """'발행 대기' 알림(티스토리·네이버 초안 패키지, Chance 승인 대기, Blogger 초안 공통): 어느 채널의 어떤 글을 어디서 무엇을 하면 되는지."""
        try:
            text = (f"{MEMO_MARK} <b>발행 대기</b> — {safe_text(channel_label, SHORT_LIMIT)}: {safe_text(title)}\n"
                    f"→ {safe_text(where, WHERE_LIMIT)}")
            buttons = [("열기", url)] if url else []
            return self.send_message(text, parse_mode="HTML", buttons=buttons, extra_prefixes=extra_prefixes)
        except Exception as exc:  # noqa: BLE001
            return self._result(False, False, None, INTERNAL_ERROR, type(exc).__name__)

    def notify_blogger_result(self, result_code, title, url=None, blog_label="Blogger", extra_prefixes=()):
        """Blogger 러너의 결과를 알린다. draft_uploaded → '초안함에 올라옴, 확인·게시', posted(published) → '게시됨'.
        그 밖의 결과(실패·저장소 파일만 저장 등)는 보내지 않는다 — 실패는 확인 필요 모음과 Actions 실패 알림이 맡는다."""
        try:
            label = defang_urls(clean_text(blog_label, SHORT_LIMIT)) or "Blogger"
            if result_code == "draft_uploaded":
                return self.notify_draft_waiting(label, title, "초안함에 올라왔습니다 — Blogger 대시보드 → 초안에서 확인하고 게시하세요",
                                                 url="https://www.blogger.com/")
            if result_code in ("posted", "published"):
                text = f"{OK_MARK} <b>게시됨</b> — {escape_html(label)}: {safe_text(title)}"
                return self.send_message(text, parse_mode="HTML", buttons=[("글 보기", url)] if url else [], extra_prefixes=extra_prefixes)
            return Result(True, False, None, NOT_APPLICABLE, "")
        except Exception as exc:  # noqa: BLE001
            return self._result(False, False, None, INTERNAL_ERROR, type(exc).__name__)

    def notify_ops_alert(self, item_lines, inbox_url, count=None):
        """확인 필요 모음의 '새로 해야 할 일'을 평문 한 통으로. item_lines: 항목 제목 줄들(외부 글이 섞여 있으니 여기서 한 번 더 소독한다)."""
        try:
            lines = []
            for line in item_lines or ():
                cleaned = defang_urls(clean_text(line, LINE_LIMIT))
                if cleaned:
                    lines.append(cleaned)
                if len(lines) >= MAX_LINES:
                    break
            if not lines:
                return Result(True, False, None, NOT_APPLICABLE, "")
            number = count if isinstance(count, int) and not isinstance(count, bool) and count > 0 else len(lines)
            text = f"{PIN_MARK} 확인 필요 모음 — 새로 해야 할 일 {number}건\n" + "\n".join(f"• {line}" for line in lines)
            return self.send_message(text, buttons=[("확인 필요 모음 열기", inbox_url)] if inbox_url else [])
        except Exception as exc:  # noqa: BLE001
            return self._result(False, False, None, INTERNAL_ERROR, type(exc).__name__)

    def notify_main_check_failed(self, sha, actor, run_url=None):
        """main 에 올라간 변경(직접 push·PR 병합)이 저장소 규칙·시험 검사(guardrails)에 떨어졌다는 즉시 알림 한 통(평문, 이슈 #90).
        sha·actor 는 Actions 가 주는 값이지만 모양을 확인한 것만 글에 넣고, 버튼은 허용 목록을 통과한 실행 화면 주소만 단다."""
        try:
            url = allowed_url(run_url)
            buttons = ([("실행 열기", url)] if url else []) + [("AI 에게 요청하기", NEW_ISSUE_URL)]      # 요청 양식을 바로 여는 버튼(운영자는 텔레그램에서 한 번에 이어 간다)
            return self.send_message(format_main_check_failed(sha, actor), buttons=buttons)
        except Exception as exc:  # noqa: BLE001
            return self._result(False, False, None, INTERNAL_ERROR, type(exc).__name__)

    def notify_test(self, now=None):
        """연결 확인 한 통(평문)."""
        try:
            kst = (now or datetime.now(timezone.utc)).astimezone(timezone(timedelta(hours=9)))
            text = (f"{OK_MARK} 알림 연결 확인\n챈스블로그의 새 글·발행 대기·확인 필요 알림이 이 채팅으로 옵니다.\n"
                    f"시험 시각: {kst:%Y-%m-%d %H:%M} KST")
            return self.send_message(text)
        except Exception as exc:  # noqa: BLE001
            return self._result(False, False, None, INTERNAL_ERROR, type(exc).__name__)

    def notify_ai_request(self, request_id, kind, title, summary, urgency="보통", pr=None, buttons=None, more=0):
        """AI 가 운영자에게 보내는 요청(병합·실행·확인·결정·알림) 한 통(HTML). 제목·요약은 소독하고 버튼 주소는 허용 목록을 통과한 것만 쓴다(pipeline/operator_loop.py 가 부른다).
        more: 이 푸시에서 이 통에 담지 못한 요청 수('… 외 N건' 한 줄)."""
        try:
            text = format_ai_request(request_id, kind, title, summary, urgency=urgency, pr=pr, more=more)
            return self.send_message(text, parse_mode="HTML", buttons=buttons)
        except Exception as exc:  # noqa: BLE001
            return self._result(False, False, None, INTERNAL_ERROR, type(exc).__name__)

    def notify_reply_received(self, request_id, answer, issue_number, choice="", buttons=None):
        """운영자의 응답 이슈(양식 `[답변]`)를 접수했다는 확인 한 통(평문). 값은 코드가 검증한 것(요청 번호 모양·양식의 답 선택지·이슈 번호)만 받는다."""
        try:
            return self.send_message(format_reply_received(request_id, answer, issue_number, choice), buttons=buttons)
        except Exception as exc:  # noqa: BLE001
            return self._result(False, False, None, INTERNAL_ERROR, type(exc).__name__)

    def notify_task_received(self, issue_number, urgency, approval_yes, buttons=None):
        """운영자의 새 일 요청 이슈(양식 `[요청]`)를 접수했다는 확인 한 통(평문)."""
        try:
            return self.send_message(format_task_received(issue_number, urgency, approval_yes), buttons=buttons)
        except Exception as exc:  # noqa: BLE001
            return self._result(False, False, None, INTERNAL_ERROR, type(exc).__name__)

    def notify_status_received(self, issue_number, buttons=None):
        """운영자의 진행현황 요청 이슈(양식 `[현황]`, 확인 076 ①)를 접수했다는 확인 한 통(평문). 글은 이슈 번호와 고정 문장뿐이다."""
        try:
            return self.send_message(format_status_received(issue_number), buttons=buttons)
        except Exception as exc:  # noqa: BLE001
            return self._result(False, False, None, INTERNAL_ERROR, type(exc).__name__)

    def notify_notice(self, no, fields, urgency="보통", work="", pr=None, buttons=None, more=0):
        """번호 있는 표준 알림 한 통(HTML) — 진행 현황 `P001`·병합 요청 `M001`·확인 요청 `001`(TG-STD). no·fields 는 operator_loop.parse_request 가 검증한 값이다.
        병합 요청의 PR 제목에 비밀 모양·보이지 않는 글자가 있으면 **고치거나 자르지 않고 보내지 않는다**(Result.reason = REFUSED)."""
        try:
            text = format_notice(no, fields, urgency=urgency, work=work, pr=pr, more=more)
            return self.send_message(text, parse_mode="HTML", buttons=buttons)
        except NoticeRefused:
            return Result(False, False, None, REFUSED, "")
        except Exception as exc:  # noqa: BLE001
            return self._result(False, False, None, INTERNAL_ERROR, type(exc).__name__)

    def notify_merged(self, no, fields, buttons=None, more=0):
        """병합완료 확인 한 통(HTML, 운영자 요청 2026-11-12) — 정상은 `[M050] 병합완료 확인 - 정상` 한 줄, 이상은 그 줄 + 사유 한 줄. no·fields 는 operator_loop.parse_request 가 검증한 값이다."""
        try:
            text = format_merged(no, fields, more=more)
            return self.send_message(text, parse_mode="HTML", buttons=buttons)
        except Exception as exc:  # noqa: BLE001
            return self._result(False, False, None, INTERNAL_ERROR, type(exc).__name__)

    def notify_merged_unreadable(self, request_id, buttons=None, more=0):
        """칸이 맞지 않는 병합완료 확인 파일의 고정 문구 한 통(HTML) — 파일의 제목·요약·결과·번호는 싣지 않는다(format_merged_unreadable). request_id 는 operator_loop.parse_request 가 검증한 값이다."""
        try:
            text = format_merged_unreadable(request_id, more=more)
            return self.send_message(text, parse_mode="HTML", buttons=buttons)
        except Exception as exc:  # noqa: BLE001
            return self._result(False, False, None, INTERNAL_ERROR, type(exc).__name__)

    def notify_answer_received(self, target, choice_no, issue_number, replaced=None, buttons=None):
        """새 양식(`대상번호`)의 답을 접수했다는 확인 한 통(평문). 값은 코드가 검증한 것(번호 모양·선택 기호·이슈 번호)만 받는다."""
        try:
            return self.send_message(format_answer_received(target, choice_no, issue_number, replaced), buttons=buttons)
        except Exception as exc:  # noqa: BLE001
            return self._result(False, False, None, INTERNAL_ERROR, type(exc).__name__)

    def notify_answer_error(self, issue_number, reason, buttons=None):
        """소유자의 답 이슈를 접수하지 못했다는 회신 한 통(평문, TG-STD). reason 은 코드가 정한 고정 문장이다."""
        try:
            return self.send_message(format_answer_error(issue_number, reason), buttons=buttons)
        except Exception as exc:  # noqa: BLE001
            return self._result(False, False, None, INTERNAL_ERROR, type(exc).__name__)

    def notify_issue_edited(self, issue_number, kind, by_owner, buttons=None):
        """접수 뒤에 고쳐진 소유자 이슈(양식 `[답변]`·`[요청]`)의 알림 한 통(평문, 확인 032 ①·결함 D-437). 값은 코드가 검증한 것(이슈 번호·종류·소유자 계정이 고쳤는지)뿐이고 글은 고정 문장이다."""
        try:
            return self.send_message(format_issue_edited(issue_number, kind, by_owner), buttons=buttons)
        except Exception as exc:  # noqa: BLE001
            return self._result(False, False, None, INTERNAL_ERROR, type(exc).__name__)


# ---- 메시지 모양(순수 함수: 네트워크 없이 시험한다) ------------------------------------
def format_chance_published(posts, run_info):
    """새 글 알림의 (HTML 글, 버튼 목록). posts 는 한글 글이 앞."""
    lines = [f"{OK_MARK} <b>새 글이 발행됐습니다</b>"]
    categories, source, links, buttons = [], "", [], []
    for post in posts:
        lang = "ko" if post.get("lang") == "ko" else "en"
        lines.append(f"{FLAGS[lang]} {safe_text(post.get('title')) or UNREADABLE_TITLE}")
        category = defang_urls(clean_text(post.get("category"), SHORT_LIMIT))
        if category and category not in categories:
            categories.append(category)
        source = source or defang_urls(clean_text(post.get("source_name"), SHORT_LIMIT))
        url = allowed_url(post.get("url"))
        if url:
            links.append(escape_html(url))
            buttons.append(("한글 글" if lang == "ko" else "English", url))
        elif post.get("url"):
            links.append(escape_html(defang_urls(clean_text(post.get("url"), LINE_LIMIT))) + " (허용 목록 밖 주소라 링크로 걸지 않았습니다)")
    lines.append("")
    if categories:
        lines.append(f"분야: {escape_html(' · '.join(categories))}")
    if source:
        lines.append(f"출처: {escape_html(source)}")
    lines.append(f"{WAIT_MARK} {DEPLOY_WAIT_NOTE}")
    lines.extend(links)
    run_url = allowed_url(run_info.get("run_url"))
    if run_url:
        lines.append(f'실행 기록: <a href="{html.escape(run_url, quote=True)}">열기</a>')
    return "\n".join(lines), buttons


_SHA_TEXT_RE = re.compile(r"[0-9a-fA-F]{7,40}")
_ACTOR_RE = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?(?:\[bot\])?")      # GitHub 로그인(영숫자·하이픈 39자 이하) + 봇 꼬리표


def format_main_check_failed(sha, actor):
    """main 검사 실패 알림 글(평문). 어느 변경(커밋 앞 7자리)을 누가 올렸는지와 무엇을 하면 되는지."""
    shown_sha = str(sha)[:7] if _SHA_TEXT_RE.fullmatch(str(sha or "")) else "알 수 없음"
    shown_actor = str(actor) if _ACTOR_RE.fullmatch(str(actor or "")) else "알 수 없음"
    return (f"{ALERT_MARK} main 검사 실패 — 방금 main 에 올라간 변경({shown_sha}, 올린 사람 {shown_actor})이 저장소 규칙·시험을 통과하지 못했습니다.\n"
            "Blogger·네이버 발행이 멈췄을 수 있습니다. GitHub 에서 직접 고치지 마시고, AI 에게 [요청]으로 '확인해 달라'고 맡겨 주세요.")


def _positive_int(value, name):
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(name)
    return value


def display_id(request_id):
    """운영자에게 보이는 요청 번호 꼴: 정본 `R-090` → `r090`(소문자 r + 숫자 세 자리, 하이픈 없음). 운영자 요청(2026-11-04 이슈 #110, 메모 '요청번호 작성 방법 수정 / r090 형태로 변경 - 삭제')에 따른 표기다.
    안쪽 기록(요청 파일 이름·앞머리 `id`·브랜치·로그·실행 요약)은 정본 `R-090` 그대로이고, 이 함수는 운영자가 읽는 글(텔레그램·접수 코멘트·양식·사용법)을 만들 때만 쓴다.
    입력은 정본(REQUEST_ID_RE 와 글자 그대로 같은 것)이어야 하고 아니면 ValueError('request_id') — 반대 방향(운영자가 쓴 꼴 → 정본)은 operator_loop.normalize_request_id 가 맡는다."""
    text = str(request_id)
    if not REQUEST_ID_RE.fullmatch(text):
        raise ValueError("request_id")
    return "r" + text[2:]


# display_text 가 바꾸는 번호: 인용·코드 조각 밖의 맨 `R-090` 만. 앞뒤가 영숫자·`_`·`-` 이거나(`PR-123`·`R-0901`·`R-090_x.md`), `[R-090]`(PR·커밋 제목 꼴)이거나, `R-090.md` 같은 파일 이름 꼴이면 그대로 둔다.
_DISPLAY_ID_RE = re.compile(r"(?P<quoted>「[^」]*」|『[^』]*』|`[^`]*`)|(?<![A-Za-z0-9_\-\[])R-(?P<digits>[0-9]{3})(?![A-Za-z0-9_\-\]]|\.[A-Za-z0-9])")
_LEAD_TAG_RE = re.compile(r"\[R-([0-9]{3})\](?=\s|$)")


def display_text(text, lead_tag=False):
    """AI 가 쓴 제목·요약 속 요청 번호도 운영자가 읽는 글에서는 `r090` 꼴로(머리의 번호와 같게). 글자 그대로 두는 곳: 「…」·『…』·백틱(`) 안 — 운영자가 GitHub 에서 **글자까지 같은 PR 제목**을 찾아 병합하므로
    요청은 PR 제목을 「」 로 인용한다(인수인계/PR_병합_방법.md) — 와 `[R-090]`(PR·커밋 제목 꼴)·파일 이름 꼴. lead_tag=True(요청 제목)이면 맨 앞 `[R-090]` 꼬리표(요청 자신의 꼬리표, 예: 진행 현황 알림 제목)만 `[r090]` 으로 바꾼다.
    이미 소독된 짧은 글(제목 80자·요약 300자)을 받는 것이 전제다 — 예외를 던지지 않고 번호 꼴 말고는 글자 하나도 바꾸지 않는다."""
    text = str(text)
    head = ""
    if lead_tag:
        found = _LEAD_TAG_RE.match(text)
        if found:
            head, text = f"[r{found.group(1)}]", text[found.end():]
    return head + _DISPLAY_ID_RE.sub(lambda match: match.group("quoted") or "r" + match.group("digits"), text)


def format_ai_request(request_id, kind, title, summary, urgency="보통", pr=None, more=0):
    """AI 요청 알림의 HTML 글. 머리 `🔔 AI 요청 r001 · 병합 부탁`(급하면 `🚨 급함`, 번호는 운영자에게 보이는 꼴 display_id), 제목, 요약, 관련 PR 번호, 답해야 하는 종류(확인·결정)에는 '답하는 법' 한 줄,
    담지 못한 요청이 있으면 '… 외 N건'. 요청 번호(`R-` 세 자리)·종류(REQUEST_KIND_LABELS)·PR 번호(양의 정수)는 호출한 쪽이 이미 검증한 값이어야 하고 어긋나면 ValueError
    (이 함수는 외부 글을 믿지 않는다 — 제목·요약은 safe_text 로 소독하고 HTML 이스케이프한다). 제목·요약 속 `R-001` 도 보이는 글에서는 `r001` 로 바꾼다(display_text — 인용·`[R-001]` 제목 꼴은 그대로).
    본문 상세는 싣지 않고 버튼으로 연다. (확인·결정 종류의 '답하는 법' 줄은 옛 R 번호용 답변 양식이 없어진 2026-11-16 확인 021 뒤로 새 양식의 대상번호를 가리키고, 옛 번호 요청은 접수만 된다고 말한다 — 이 모양은 알림 칸이 틀린 요청 파일의 폴백으로만 간다.)"""
    shown = display_id(request_id)                  # 정본이 아니면 ValueError("request_id") — 운영자에게는 `r001` 꼴로 보인다
    if kind not in REQUEST_KIND_LABELS:
        raise ValueError("kind")
    head = f"{BELL_MARK} <b>AI 요청 {shown} · {REQUEST_KIND_LABELS[kind]}</b>" + (f" {SIREN_MARK} 급함" if urgency == "급함" else "")
    # 요청 글은 AI 가 쓴 글이다: 소독에 더해 `@이름` 이 텔레그램의 멘션 링크가 되지 않게 전각 `＠` 로 바꾼다
    lines = [head, display_text(safe_text(title, REQUEST_TITLE_LIMIT), lead_tag=True).replace("@", _FULLWIDTH_AT),
             display_text(safe_text(summary, REQUEST_SUMMARY_LIMIT)).replace("@", _FULLWIDTH_AT)]
    if pr is not None:
        lines.append(f"관련 PR: #{_positive_int(pr, 'pr')}")
    if kind in REQUEST_ANSWER_KINDS:
        lines.extend(["", f"답하는 법: 아래 [답하기] → 양식의 대상번호에 {shown} (옛 번호 요청은 접수만 됩니다 — 승인은 AI 가 새 번호로 다시 묻습니다)"])
    if more:
        lines.extend(["", f"… 외 {_positive_int(more, 'more')}건 (저장소의 인수인계/요청함/ 폴더에서 확인하세요)"])
    return "\n".join(lines)


def format_reply_received(request_id, answer, issue_number, choice=""):
    """응답 이슈 접수 확인의 평문: `✅ 답변 접수 r001 → 승인(이슈 #12)`, 선택이 있으면 `→ 승인 · 선택 B(이슈 #12)`(번호는 운영자에게 보이는 꼴 display_id). 값은 한 줄로 소독한다."""
    shown = display_id(request_id)                  # 정본이 아니면 ValueError("request_id")
    word = clean_text(answer, 20)
    picked = clean_text(choice, 10)
    if not word:
        raise ValueError("answer")
    return f"{OK_MARK} 답변 접수 {shown} → {word}" + (f" · 선택 {picked}" if picked else "") + f"(이슈 #{_positive_int(issue_number, 'issue_number')})"


def format_task_received(issue_number, urgency, approval_yes):
    """새 일 요청 이슈 접수 확인의 평문: `✅ 새 일 요청 접수(이슈 #13) · 긴급도 급함 · 진행 범위 구현까지(T3 제외)`.
    approval_yes 는 이름만 옛것이다 — 뜻은 '진행 범위가 구현·시험까지인가'이고 `[요청]` 은 T3 승인이 아니다(독립 검증 B-1)."""
    return (f"{OK_MARK} 새 일 요청 접수(이슈 #{_positive_int(issue_number, 'issue_number')}) · 긴급도 {clean_text(urgency, 10)}"
            + (" · 진행 범위 구현까지(T3 제외)" if approval_yes else " · 논의·준비까지만"))


STATUS_RECEIVED_TAIL = "AI 세션이 현황 알림으로 답합니다. 이 요청은 승인이 아니고 새 일도 아닙니다."


def format_status_received(issue_number):
    """진행현황 요청 이슈(양식 `[현황]`, 확인 076 ①) 접수 확인의 평문: `✅ 진행현황 요청 접수(이슈 #14) — AI 세션이 현황 알림으로 답합니다. 이 요청은 승인이 아니고 새 일도 아닙니다.`
    싣는 값은 이슈 번호(양의 정수)와 고정 문장뿐이다 — 이슈의 제목·본문·작성자 글은 어느 것도 싣지 않는다. 번호가 어긋나면 ValueError."""
    return f"{OK_MARK} 진행현황 요청 접수(이슈 #{_positive_int(issue_number, 'issue_number')}) — {STATUS_RECEIVED_TAIL}"


# ---- 알림 번호와 표준 메시지 3종(TG-STD — 운영자 승인 2026-11-06, 계획 R-165) ----------------------------------------------
# 번호: 진행 현황 `P001`·병합 요청 `M001`·확인 요청은 숫자만 `001`(세 자리 0 채움, 999 다음은 네 자리, 000 은 없다). 유형마다 번호가 따로 늘고 요청 번호(R-nnn)는 작업 식별자로 그대로 남는다.
# 접두어·번호만 영어이고 라벨·문장은 한글 고정 문자열이다. 요청 파일 앞머리 `no` 가 있는 파일만 이 모양으로 가고(operator_loop.parse_request) 없는 옛 파일은 format_ai_request 그대로다.
NOTICE_PROGRESS, NOTICE_MERGE, NOTICE_ASK = "progress", "merge", "ask"
NOTICE_LABELS = {NOTICE_PROGRESS: "진행 현황", NOTICE_MERGE: "병합 요청", NOTICE_ASK: "확인 요청"}
NOTICE_KIND_TYPES = {"info": NOTICE_PROGRESS, "merge": NOTICE_MERGE, "decision": NOTICE_ASK, "confirm": NOTICE_ASK, "run": NOTICE_ASK,
                     "merged": NOTICE_MERGE}     # 요청 종류(kind) → 번호 유형. 병합완료 확인(merged)은 새 번호를 먹지 않고 확인하는 병합 요청(merge)의 M 번호를 그대로 쓴다
# 표준 표기만 번호다: 1~999 는 세 자리 0 채움(`001`~`999`), 1000~9999 는 네 자리(`1000`~`9999`) — 앞에 0 을 더 붙인 네 자리(`P0012`·`0003`)는 번호가 아니다(같은 번호가 두 글자로 적혀
# '유형별 중복 금지'를 피하지 못하게). ASCII 숫자만(`[0-9]`) — 전각·원문자·다른 나라 숫자도 번호가 아니다. 쓸 때는 fullmatch(줄 바꿈 꼬리표 금지)
NOTICE_NO_RE = re.compile(r"[PM]?(?:(?!000)[0-9]{3}|[1-9][0-9]{3})")
NOTICE_NO_MAX = 9999
PROGRESS_ITEMS = (("now", "현재 진행", 200), ("changed", "직전 보고 이후", 200), ("next", "다음 계획", 200), ("eta", "예상 완료", 100), ("waiting", "확인·승인 대기", 200))
CHECK_LIMIT, TARGET_LIMIT, VERIFY_LIMIT, STATE_LIMIT, OPTION_LIMIT = 60, 100, 120, 40, 60
PR_TITLE_LIMIT = 200            # 검증기(REQ-1)의 상한 — 폰 글은 PR 제목을 줄이지 않는다(런타임은 더 길어도 글자 그대로 싣는다)
OPTIONS_MAX = 5                 # 확인 요청의 보기 수 상한(①~⑤)
OPTION_SEPARATOR = " / "
STATE_DEFAULT = "승인 대기"
PROGRESS_MARK, MERGE_MARK, WARN_MARK = chr(0x1F4CA), chr(0x1F500), chr(0x26A0) + chr(0xFE0F)       # 📊 🔀 ⚠️
NOTICE_MARKS = {NOTICE_PROGRESS: PROGRESS_MARK, NOTICE_MERGE: MERGE_MARK, NOTICE_ASK: BELL_MARK}   # 머리 그림 문자: 진행 현황 📊 · 병합 요청 🔀 · 확인 요청 🔔
CIRCLED_DIGITS = tuple(chr(0x2460 + index) for index in range(OPTIONS_MAX))                         # ①②③④⑤
_AT_RE = re.compile(r"([0-9]{4})-([0-9]{2})-([0-9]{2}) ([0-9]{2}):([0-9]{2})")
_PR_TITLE_BAD_CATEGORIES = frozenset({"Cc", "Cf", "Cs", "Zl", "Zp"})          # 제어·서식·짝 없는 서로게이트·줄·문단 구분 문자
# 글자처럼 보이지만 화면에서는 비어 보이는 문자(결합 그래핌 조이너 U+034F·한글 채움 U+115F·U+1160·U+3164·U+FFA0·크메르 고유 모음 U+17B4·U+17B5·점자 빈칸 U+2800) — 운영자가 제목을 눈으로
# 대조할 때 헷갈리므로 PR 제목에서만 거절한다(`pipeline.console` 의 소독 목록은 건드리지 않는다 — 다른 알림의 동작이 달라지지 않게).
PR_TITLE_EXTRA_INVISIBLE_CODEPOINTS = (0x034F, 0x115F, 0x1160, 0x17B4, 0x17B5, 0x2800, 0x3164, 0xFFA0)
_PR_TITLE_EXTRA_INVISIBLE = frozenset(chr(code) for code in PR_TITLE_EXTRA_INVISIBLE_CODEPOINTS)


class NoticeRefused(ValueError):
    """병합 요청의 PR 제목을 글자 그대로 보낼 수 없을 때(빈 제목·제어·보이지 않는 글자·비밀 모양). code 는 pr_title_problem 의 값. 제목을 고치거나 자르지 않고 보내지 않는다."""

    def __init__(self, code):
        super().__init__("pr_title")
        self.code = code


def notice_type(no):
    """알림 번호의 유형 — `P` + 표준 숫자 = 진행 현황(progress), `M` + 표준 숫자 = 병합 요청(merge), 숫자만 = 확인 요청(ask). 표준 숫자는 `001`~`999`(세 자리)·`1000`~`9999`(네 자리, 앞 0 없음).
    번호 꼴이 아니거나 숫자가 0(`P000`·`000`)이거나 앞에 0 이 더 붙었으면(`P0012`·`0003`) 빈 문자열. 번호 전체가 맞아야 한다(앞뒤 공백·줄 바꿈·전각 숫자·원문자·소문자 `p` 는 번호가 아니다)."""
    text = no if isinstance(no, str) else ""
    if NOTICE_NO_RE.fullmatch(text) is None:
        return ""
    return {"P": NOTICE_PROGRESS, "M": NOTICE_MERGE}.get(text[0], NOTICE_ASK)


def notice_number(no):
    """알림 번호의 순번(정수). 번호 꼴이 아니면 0."""
    return int(no.lstrip("PM")) if notice_type(no) else 0


def notice_no_text(kind, number):
    """유형·순번 → 번호 글자(세 자리 0 채움, 1000 부터 네 자리). 유형을 모르거나 순번이 1~9999 밖이면 ValueError."""
    if kind not in NOTICE_LABELS or isinstance(number, bool) or not isinstance(number, int) or not 1 <= number <= NOTICE_NO_MAX:
        raise ValueError("number")
    return {NOTICE_PROGRESS: "P", NOTICE_MERGE: "M"}.get(kind, "") + f"{number:03d}"


def pr_title_problem(value, limit=None):
    """PR 제목을 폰 글에 글자 그대로 싣을 수 있는가 — 빈 문자열이면 가능, 아니면 이유 코드: empty(비었음)·too_long(limit 초과, limit 을 준 검증기만)·
    control(제어·서식·보이지 않거나 비어 보이는 글자·줄 바꿈 — 눈으로 같은지 볼 수 없다)·secret(비밀 모양). 줄이거나 바꿔서 통과시키지 않는다.
    secret 은 `mask`(로그·이력에 쓰기 전에 비밀을 가리는 함수)가 글을 바꾸는지로 가린다 — `key=`·`token=`·`secret=` 꼴은 낱말 경계가 없어 `monkey=banana` 도 걸린다(안전한 쪽)."""
    text = value if isinstance(value, str) else ""
    if not text.strip():
        return "empty"
    if limit is not None and len(text) > limit:
        return "too_long"
    if INVISIBLE_RE.search(text) or any(unicodedata.category(char) in _PR_TITLE_BAD_CATEGORIES or char in _PR_TITLE_EXTRA_INVISIBLE for char in text):
        return "control"
    if mask(text) != text:
        return "secret"
    return ""


def split_options(raw):
    """앞머리 `options` 값(` / ` 로 이은 보기 글) → 보기 글 목록(각각 앞뒤 공백 제거). 비었으면 빈 목록. 개수·길이 검증은 호출한 쪽이 한다."""
    text = "" if raw is None else str(raw)
    return [part.strip() for part in text.split(OPTION_SEPARATOR)] if text.strip() else []


def _shown(value, limit):
    """AI 가 쓴 한 줄 값을 폰 글에 넣는다: 소독(safe_text) → 맨 `R-090` 은 `r090` → `@` 는 전각(멘션 방지). 줄이 비면 빈 문자열."""
    return display_text(safe_text(value, limit)).replace("@", _FULLWIDTH_AT)


def _notice_value(fields, key, limit, required=True):
    value = _shown(fields.get(key), limit)
    if required and not value:
        raise ValueError(key)
    return value


def notice_stamp(raw):
    """`2026-11-06 12:07`(KST) → `11-06 12:07`. 모양이 틀리거나 없는 날짜·시각이면 ValueError("at")."""
    found = _AT_RE.fullmatch(raw if isinstance(raw, str) else "")
    if found is None:
        raise ValueError("at")
    year, month, day, hour, minute = (int(part) for part in found.groups())
    try:
        datetime(year, month, day, hour, minute)
    except ValueError:
        raise ValueError("at") from None
    return f"{found.group(2)}-{found.group(3)} {found.group(4)}:{found.group(5)}"


def _notice_head(no, kind, urgency, work, tail=""):
    head = f"{NOTICE_MARKS[kind]} <b>{no} · {NOTICE_LABELS[kind]}</b>{tail}"
    if work:
        head += f" · 작업 {display_id(work)}"
    return head + (f" {SIREN_MARK} 급함" if urgency == "급함" else "")


def format_progress(no, fields, urgency="보통", work=""):
    """진행 현황(P) 알림의 HTML 글 — 머리 `📊 P012 · 진행 현황 · 11-06 12:07 기준 · 점검 이상 없음` 과 5항목(현재 진행·직전 보고 이후·다음 계획·예상 완료·확인·승인 대기).
    fields: 앞머리 값(at·now·changed·next·eta·waiting 필수, check 선택). 빠졌거나 모양이 틀리면 ValueError(키 이름). 값은 한 줄로 소독한다(`R-090` → `r090`, `@` → 전각)."""
    if notice_type(no) != NOTICE_PROGRESS:
        raise ValueError("no")
    tail = f" · {notice_stamp(fields.get('at'))} 기준"
    check = _notice_value(fields, "check", CHECK_LIMIT, required=False)
    if check:
        tail += f" · 점검 {check}"
    lines = [_notice_head(no, NOTICE_PROGRESS, urgency, work, tail)]
    lines.extend(f"{label}: {_notice_value(fields, key, limit)}" for key, label, limit in PROGRESS_ITEMS)
    return "\n".join(lines)


def format_merge_request(no, fields, urgency="보통", work=""):
    """병합 요청(M) 알림의 HTML 글 — 머리 `🔀 M007 · 병합 요청` 과 5항목(병합 대상·저장소·PR 제목·검증 결과·상태).
    **PR 제목은 글자 그대로**다: `<code>` 안에 HTML 이스케이프(`&`·`<`·`>`)만 거치고 safe_text·display_text·`@` 전각·길이 줄이기를 거치지 않는다(운영자가 GitHub 에서 글자까지 같은 제목을 찾아 병합한다).
    비밀 모양·보이지 않는 글자가 있으면 NoticeRefused(고치거나 자르지 않고 보내지 않는다). fields: repo·target·pr_title·verify 필수, state 선택(기본 `승인 대기`)."""
    if notice_type(no) != NOTICE_MERGE:
        raise ValueError("no")
    title = fields.get("pr_title")
    problem = pr_title_problem(title)
    if problem:
        raise NoticeRefused(problem)
    lines = [_notice_head(no, NOTICE_MERGE, urgency, work),
             f"병합 대상: {_notice_value(fields, 'target', TARGET_LIMIT)}",
             f"저장소: {_notice_value(fields, 'repo', TARGET_LIMIT)}",
             f"PR 제목: <code>{escape_html(title)}</code>",
             f"검증 결과: {_notice_value(fields, 'verify', VERIFY_LIMIT)}",
             f"상태: {_notice_value(fields, 'state', STATE_LIMIT, required=False) or STATE_DEFAULT}"]
    return "\n".join(lines)


def _option_number(fields, key, count):
    """`default`·`approve` 값(보기 번호 1~count). 비었으면 0. 모양이 틀리면 ValueError(키)."""
    raw = fields.get(key)
    if raw is None or str(raw) == "":
        return 0
    text = str(raw)
    if re.fullmatch(r"[1-5]", text) is None or int(text) > count:
        raise ValueError(key)
    return int(text)


def format_ask(no, fields, urgency="보통", work=""):
    """확인 요청(숫자만) 알림의 HTML 글 — 머리 `🔔 003 · 확인 요청`, 확인이 필요한 내용(summary), 보기(`① … ② …`, 최대 5개), 기본값(없으면 '없음 — 답이 필요합니다'),
    `approve` 가 있으면 승인 보기, 답하는 법(`[답하기] → 대상번호 003`). 보기가 없으면 보기·기본값 줄 없이 '내용 칸에 답을 적어 주세요' 로 안내한다. 승인 보기와 기본값은 같은 보기일 수 없다."""
    if notice_type(no) != NOTICE_ASK:
        raise ValueError("no")
    options = split_options(fields.get("options"))
    if len(options) > OPTIONS_MAX or any(not option for option in options) or (options and len(options) < 2):
        raise ValueError("options")
    default, approve = _option_number(fields, "default", len(options)), _option_number(fields, "approve", len(options))      # 보기가 없으면 어떤 번호도 ValueError
    if default and default == approve:
        raise ValueError("approve")                      # 답이 없을 때 진행하는 보기가 곧 승인 보기일 수는 없다(침묵으로 승인이 되지 않게)
    lines = [_notice_head(no, NOTICE_ASK, urgency, work), f"확인이 필요한 내용: {_notice_value(fields, 'summary', REQUEST_SUMMARY_LIMIT)}"]
    if options:
        lines.append("보기: " + "  ".join(f"{CIRCLED_DIGITS[index]} {_shown(option, OPTION_LIMIT)}" for index, option in enumerate(options)))
        lines.append(f"기본값: {CIRCLED_DIGITS[default - 1]} — 답이 없으면 이대로 진행합니다" if default else "기본값: 없음 — 답이 필요합니다")
        if approve:
            lines.append(f"승인 보기: {CIRCLED_DIGITS[approve - 1]} (이 요청에 적힌 항목에 한해 승인으로 읽습니다)")
        lines.append(f"답하는 법: [답하기] → 대상번호 {no} (선택은 비워도 됩니다)")
    else:
        lines.append(f"답하는 법: [답하기] → 대상번호 {no} (내용 칸에 답을 적어 주세요)")
    return "\n".join(lines)


def format_notice(no, fields, urgency="보통", work="", pr=None, more=0):
    """번호 있는 표준 알림의 HTML 글(유형은 번호로 정한다). pr 이 있으면 머리 바로 아래 `관련 PR: #n`, more 가 있으면 끝에 '… 외 N건'(한 푸시에 담지 못한 요청 수).
    번호 모양·유형별 필수 값이 어긋나면 ValueError(키 이름)·병합 요청의 PR 제목을 그대로 보낼 수 없으면 NoticeRefused."""
    kind, fields = notice_type(no), (fields if isinstance(fields, dict) else {})
    builder = {NOTICE_PROGRESS: format_progress, NOTICE_MERGE: format_merge_request, NOTICE_ASK: format_ask}.get(kind)
    if builder is None:
        raise ValueError("no")
    lines = builder(no, fields, urgency=urgency, work=work).split("\n")
    if pr is not None:
        lines.insert(1, f"관련 PR: #{_positive_int(pr, 'pr')}")
    if more:
        lines.extend(["", f"… 외 {_positive_int(more, 'more')}건 (저장소의 인수인계/요청함/ 폴더에서 확인하세요)"])
    return "\n".join(lines)


# ---- 병합완료 확인(kind: merged — 운영자 요청 2026-11-12) -------------------------------------------------------------
# 운영자가 병합을 마친 뒤 '제대로 됐는지'만 짧게 보는 알림이다. 진행 현황 번호(P)를 쓰지 않는다 — 번호는 확인하는 병합 요청의 M 번호를 그대로 쓰고(새 번호를 먹지 않고 다음 M 번호 계산에도
# 들어가지 않는다), 정상이면 제목 한 줄뿐, 이상이면 제목 + 사유 한 줄이다(단추는 operator_loop.request_buttons — 정상은 없음·이상은 '요청 열기' 하나). 긴급도·번호 줄·예상 완료·본문은 없다.
MERGED_KIND = "merged"
MERGED_OK, MERGED_BAD = "정상", "이상"
MERGED_RESULTS = (MERGED_OK, MERGED_BAD)
MERGED_SUMMARY_LIMITS = {MERGED_OK: 60, MERGED_BAD: 100}      # summary 글자 수 상한(검증기 REQ-1) — 폰에는 이상일 때만 싣고 같은 한도로 줄인다


def merged_title(no, result):
    """병합완료 확인의 제목 `[M050] 병합완료 확인 - 정상` — 요청 파일의 `title` 과 폰 첫 줄이 이 글 그대로다. no 가 M 번호가 아니거나 result 가 정상·이상이 아니면 ValueError(키 이름)."""
    if notice_type(no) != NOTICE_MERGE:
        raise ValueError("no")
    if result not in MERGED_RESULTS:
        raise ValueError("result")
    return f"[{no}] {REQUEST_KIND_LABELS[MERGED_KIND]} - {result}"


def format_merged(no, fields, more=0):
    """병합완료 확인 알림의 HTML 글: 정상 = 제목 한 줄뿐, 이상 = 제목 + 사유(summary) 한 줄. more 가 있으면 끝에 '… 외 N건'(한 푸시에 담지 못한 요청 수, format_notice 와 같은 줄).
    fields: result(정상·이상)·summary(이상일 때 필수 — 한 줄로 소독해 싣는다). 번호 모양·결과 값이 어긋나거나 이상인데 사유가 비면 ValueError(키 이름)."""
    fields = fields if isinstance(fields, dict) else {}
    lines = [merged_title(no, fields.get("result"))]
    if fields.get("result") == MERGED_BAD:
        lines.append(_notice_value(fields, "summary", MERGED_SUMMARY_LIMITS[MERGED_BAD]))
    if more:
        lines.extend(["", f"… 외 {_positive_int(more, 'more')}건 (저장소의 인수인계/요청함/ 폴더에서 확인하세요)"])
    return "\n".join(lines)


def format_merged_unreadable(request_id, more=0):
    """`kind: merged` 로 읽혔지만 칸이 맞지 않는 요청 파일의 알림 글(고정 문구 — 독립 검증 D1, 2026-11-12). 파일의 title·summary·result·no 는 **하나도 싣지 않는다**: `정상`·`이상` 글자가 폰에 나가는 길은
    엄격히 읽힌 파일 + merged_title 이 만든 제목 하나뿐이어야 하고, 틀린 파일의 제목(예: result 는 이상인데 제목은 `- 정상`)이 그대로 나가 거짓 '정상' 이 되는 일을 막는다.
    싣는 값은 요청 번호 하나(display_id — 정본 R-nnn 이 아니면 ValueError('request_id'))뿐이다. more 가 있으면 끝에 '… 외 N건'(format_notice 와 같은 줄)."""
    lines = [f"{WARN_MARK} 병합완료 확인 파일 모양이 틀려 내용을 싣지 않았습니다(요청 {display_id(request_id)}) — 요청 열기 단추로 확인하세요"]
    if more:
        lines.extend(["", f"… 외 {_positive_int(more, 'more')}건 (저장소의 인수인계/요청함/ 폴더에서 확인하세요)"])
    return "\n".join(lines)


def format_answer_received(target, choice_no, issue_number, replaced=None):
    """새 양식(`대상번호`) 답 접수 확인의 평문: `✅ 답변 접수 003 → 선택 ②(이슈 #145)`, 선택이 없으면 `→ 확인함 — 승인 아님(이슈 #145) · 번호가 요청과 맞는지는 AI 가 대조합니다`
    (접수 워크플로는 요청 파일이 없는 기본 가지만 봐서 번호가 실제 요청인지 모른다 — 오탈자도 접수로 보이므로 AI 가 대조한다고 말한다), 번호는 접수 코드가 **정규화한** 표준 모양(`19` 로 써도 `019`)으로 받는다, 앞서 같은 번호에 답한 이슈가 있으면
    ` · 이전 답(이슈 #144)을 대체합니다`(가장 나중 답이 이긴다). target 이 옛 요청 번호(`R-149`)면 `r149` 로 보이고 새 양식으로는 승인되지 않는다는 말을 붙인다.
    값은 코드가 검증한 것이다 — 번호 모양·선택 기호(0=없음, 1~5)·이슈 번호. 어긋나면 ValueError."""
    text = target if isinstance(target, str) else ""
    if notice_type(text) == NOTICE_ASK:
        shown, old = text, False
    elif REQUEST_ID_RE.fullmatch(text):
        shown, old = display_id(text), True
    else:
        raise ValueError("target")
    if isinstance(choice_no, bool) or not isinstance(choice_no, int) or not 0 <= choice_no <= OPTIONS_MAX:
        raise ValueError("choice")
    line = f"{OK_MARK} 답변 접수 {shown} → " + (f"선택 {CIRCLED_DIGITS[choice_no - 1]}" if choice_no else "확인함 — 승인 아님") + f"(이슈 #{_positive_int(issue_number, 'issue_number')})"
    if replaced is not None:
        line += f" · 이전 답(이슈 #{_positive_int(replaced, 'replaced')})을 대체합니다"
    if old:
        line += " · 옛 R 번호 요청은 새 양식으로 승인되지 않습니다(옛 R 번호용 양식은 없어졌습니다 — AI 가 새 번호로 다시 묻습니다)"
    if not choice_no:
        line += " · 번호가 요청과 맞는지는 AI 가 대조합니다"
    return line


def format_answer_error(issue_number, reason):
    """소유자의 답 이슈를 접수하지 못했다는 폰 회신의 평문: `⚠️ 답변을 접수하지 못했습니다(이슈 #145) — 대상번호가 필요합니다(텔레그램 확인 요청 맨 위의 숫자, 예: 019 — 19 만 써도 됩니다). 새 이슈로 다시 올려 주세요.`
    reason 은 코드가 정한 고정 문장이다(이슈 글을 되풀이하지 않는다) — 여기서도 한 줄로 소독하고 백틱은 뺀다."""
    word = clean_text(reason, 120).replace("`", "")
    if not word:
        raise ValueError("reason")
    return f"{WARN_MARK} 답변을 접수하지 못했습니다(이슈 #{_positive_int(issue_number, 'issue_number')}) — {word}. 새 이슈로 다시 올려 주세요."


# 접수 뒤에 고쳐진 소유자 이슈의 알림(확인 032 ①, 결함 D-437): 문장은 모두 고정이다(이슈의 제목·본문·대상번호·선택·작성자·고친 계정 이름은 싣지 않는다).
EDITED_ANSWER, EDITED_TASK = "answer", "task"                     # `[답변]` · `[요청]`
EDITED_KINDS = (EDITED_ANSWER, EDITED_TASK)
EDITED_HEADS = {EDITED_ANSWER: "답변이 고쳐졌습니다", EDITED_TASK: "새 일 요청이 고쳐졌습니다"}
EDITED_BY_OWNER = "소유자 계정이 고쳤습니다."
EDITED_BY_OTHER = "소유자 계정이 아닌 계정이 고쳤거나 알 수 없습니다. 본인이 고친 것이 아니면 알려 주세요."
EDITED_TAILS = {EDITED_ANSWER: "접수 때의 대상번호·선택과 달라졌을 수 있어 AI 가 다시 대조하며, 달라졌으면 승인으로 읽지 않습니다.",
                EDITED_TASK: "접수 때의 내용과 달라졌을 수 있어 AI 가 다시 읽습니다. 이 양식은 승인이 아닙니다."}


def format_issue_edited(issue_number, kind, by_owner):
    """접수 뒤에 소유자 이슈가 고쳐졌다는 폰 알림의 평문(확인 032 ①, 결함 D-437): `⚠️ 답변이 고쳐졌습니다(이슈 #145) — 소유자 계정이 고쳤습니다. 접수 때의 대상번호·선택과 달라졌을 수 있어 AI 가 다시 대조하며,
    달라졌으면 승인으로 읽지 않습니다.` kind: `answer`(양식 `[답변]`)·`task`(양식 `[요청]` — `⚠️ 새 일 요청이 고쳐졌습니다(이슈 #145) — … 이 양식은 승인이 아닙니다.`). by_owner 가 거짓이면(고친 계정이 소유자가 아니거나
    알 수 없음) '소유자 계정이 아닌 계정이 고쳤거나 알 수 없습니다. 본인이 고친 것이 아니면 알려 주세요.' 로 더 분명히 알린다.
    싣는 값은 이슈 번호(양의 정수)와 고정 문장뿐이다 — 외부 글(이슈 제목·본문·작성자·고친 계정)은 어느 것도 믿지 않고 싣지 않는다. 종류·번호가 어긋나면 ValueError."""
    if kind not in EDITED_KINDS:
        raise ValueError("kind")
    number = _positive_int(issue_number, "issue_number")
    return f"{WARN_MARK} {EDITED_HEADS[kind]}(이슈 #{number}) — {EDITED_BY_OWNER if by_owner else EDITED_BY_OTHER} {EDITED_TAILS[kind]}"


# ---- 모듈 수준 함수(작업 지시의 공개 이름) ------------------------------------------------
def send_message(text, parse_mode=None, buttons=None, silent=False, notifier=None):
    return (notifier or Notifier()).send_message(text, parse_mode=parse_mode, buttons=buttons, silent=silent)


def notify_chance_published(posts, run_info=None, notifier=None):
    return (notifier or Notifier()).notify_chance_published(posts, run_info)


def notify_draft_waiting(channel_label, title, where, url=None, notifier=None):
    """호출 자리: Chance 승인 대기는 확인 필요 모음의 점검(scripts/ops_inbox.py)이 새 초안 PR 마다 한 건씩 부른다(R2-4, 2026-11-09). Blogger 초안은 notify_blogger_result 가 부른다.
    티스토리·네이버 초안 패키지는 아직 연결하지 않았다(docs/ARCHITECTURE.md §4-2-1)."""
    return (notifier or Notifier()).notify_draft_waiting(channel_label, title, where, url=url)


def notify_blogger_result(result_code, title, url=None, blog_label="Blogger", extra_prefixes=(), notifier=None):
    return (notifier or Notifier()).notify_blogger_result(result_code, title, url=url, blog_label=blog_label, extra_prefixes=extra_prefixes)


def notify_ops_alert(item_lines, inbox_url, count=None, notifier=None):
    return (notifier or Notifier()).notify_ops_alert(item_lines, inbox_url, count=count)


def notify_main_check_failed(sha, actor, run_url=None, notifier=None):
    return (notifier or Notifier()).notify_main_check_failed(sha, actor, run_url)


def notify_test(notifier=None, now=None):
    return (notifier or Notifier()).notify_test(now=now)


def notify_ai_request(request_id, kind, title, summary, urgency="보통", pr=None, buttons=None, more=0, notifier=None):
    return (notifier or Notifier()).notify_ai_request(request_id, kind, title, summary, urgency=urgency, pr=pr, buttons=buttons, more=more)


def notify_reply_received(request_id, answer, issue_number, choice="", buttons=None, notifier=None):
    return (notifier or Notifier()).notify_reply_received(request_id, answer, issue_number, choice=choice, buttons=buttons)


def notify_task_received(issue_number, urgency, approval_yes, buttons=None, notifier=None):
    return (notifier or Notifier()).notify_task_received(issue_number, urgency, approval_yes, buttons=buttons)


def notify_status_received(issue_number, buttons=None, notifier=None):
    return (notifier or Notifier()).notify_status_received(issue_number, buttons=buttons)


def notify_notice(no, fields, urgency="보통", work="", pr=None, buttons=None, more=0, notifier=None):
    return (notifier or Notifier()).notify_notice(no, fields, urgency=urgency, work=work, pr=pr, buttons=buttons, more=more)


def notify_answer_received(target, choice_no, issue_number, replaced=None, buttons=None, notifier=None):
    return (notifier or Notifier()).notify_answer_received(target, choice_no, issue_number, replaced=replaced, buttons=buttons)


def notify_answer_error(issue_number, reason, buttons=None, notifier=None):
    return (notifier or Notifier()).notify_answer_error(issue_number, reason, buttons=buttons)


def notify_issue_edited(issue_number, kind, by_owner, buttons=None, notifier=None):
    return (notifier or Notifier()).notify_issue_edited(issue_number, kind, by_owner, buttons=buttons)


def describe(result):
    """호출한 쪽의 로그에 남길 한 줄 설명(분류·HTTP 상태·소독한 설명). 값(토큰·채팅 ID)은 없다."""
    text = REASON_TEXT.get(result.reason, result.reason)
    extra = ", ".join(part for part in (f"HTTP {result.status}" if result.status else "", result.detail) if part)
    return text + (f" [{extra}]" if extra else "")


def log_result(result, out, label="텔레그램 알림"):
    """다른 프로그램(Blogger 러너·점검 모음)이 자기 로그에 알림 결과를 남긴다. 비활성·해당 없음은 아무것도 쓰지 않는다(시크릿이 없을 때 기존 출력이 그대로이도록).
    보냈으면 한 줄, 실패면 원인 한 줄과 고정 문장 ::warning::(확인 필요 모음이 초록 실행의 경고로 모은다)."""
    if result.reason in (DISABLED, NOT_APPLICABLE):
        return
    if result.sent:
        out(f"[참고] {label}: 보냈습니다")
        return
    out(f"[참고] {label}을 보내지 못했습니다 — {describe(result)}")
    out(WARNING_LINE)


# ---- 새 글 찾기(chance-published) ----------------------------------------------------------
_NAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})-(.+)\.md$")
_PAIR_RE = re.compile(r"^(KR|EN)-(\d{6})$")
_FM_KEYS = ("title", "lang", "category", "source_name", "published", "date", "permalink", "slug")
_FM_LINE = re.compile(r"""^(?P<q>["']?)(?P<key>[A-Za-z_][A-Za-z0-9_-]*)(?P=q)[ \t]*:(?:[ \t]+(?P<value>.*))?$""")
_FALSE_WORDS = frozenset({"false", "no", "off", "null", "~"})
_COMMIT_RE = re.compile(r"HEAD|[0-9a-fA-F]{7,40}")
_BOM = chr(0xFEFF)


class GitError(Exception):
    """git 호출 실패. 문구에는 외부 값이 없고 이유 분류만 있다."""


def _scalar(raw):
    """front matter 한 줄 스칼라 값 → 문자열. 읽을 수 없는 모양(블록·목록·앵커)이면 None."""
    raw = (raw or "").strip()
    if not raw:
        return None
    quote = raw[0]
    if quote in "\"'":
        i = 1
        while i < len(raw):
            char = raw[i]
            if quote == '"' and char == "\\":
                i += 2
                continue
            if char == quote:
                if quote == "'" and raw[i + 1:i + 2] == "'":
                    i += 2
                    continue
                break
            i += 1
        else:
            return None
        inner = raw[1:i]
        if quote == "'":
            return inner.replace("''", "'")
        try:
            return json.loads('"' + inner + '"')
        except ValueError:
            return inner
    if quote in "|>[{&*!%@`#":
        return None
    comment = re.search(r"\s#", raw)
    return (raw[:comment.start()] if comment else raw).strip() or None


def parse_front_matter(text):
    """글 맨 앞 front matter 에서 제목·언어·분야·출처 이름·공개 여부·날짜·permalink·slug 만 읽는다(한 줄 `키: 값` 모양만). 없으면 {}."""
    lines = str(text).lstrip(_BOM).splitlines()
    if not lines or lines[0].rstrip() != "---":
        return {}
    found = {}
    for line in lines[1:]:
        if line.rstrip() in ("---", "..."):
            break
        match = _FM_LINE.match(line)
        if match and match.group("key") in _FM_KEYS:
            key, value = match.group("key"), _scalar(match.group("value"))
            if key == "published" and value is None and not re.sub(r"(?:^|\s)#.*$", "", match.group("value") or "").strip():
                value = "null"      # `published:` 처럼 비면 YAML null 이고 Jekyll 은 그 글을 공개하지 않는다
            found[key] = value
    return found


def is_unpublished(front):
    value = front.get("published")
    return value is not None and str(value).lower() in _FALSE_WORDS


def _git(root, *args, runner=subprocess.run):
    try:
        done = runner(["git", *args], cwd=str(root), capture_output=True, timeout=GIT_TIMEOUT, check=False)
    except (OSError, subprocess.SubprocessError):
        raise GitError("git 을 실행하지 못했습니다") from None
    if done.returncode != 0:
        raise GitError("git 명령이 실패했습니다")
    return done.stdout


run_git = _git      # 다른 모듈(pipeline/operator_loop.py)이 같은 호출 규칙(제한 시간·실패 문구에 외부 값 없음)을 쓴다


def added_posts(root, commit, runner=subprocess.run):
    """commit 이 새로 더한 `_posts/**.md` 파일 경로 목록(앞 MAX_NEW_FILES 개). 부모 커밋이 없으면(얕은 복제의 맨 끝 등) GitError —
    그때 diff-tree 는 저장소 전체를 '새 파일'로 보여 수십 편을 새 글로 오인하게 된다."""
    parents = _git(root, "rev-list", "--parents", "-n", "1", commit, runner=runner).decode("utf-8", "replace").split()
    if len(parents) < 2:
        raise GitError("부모 커밋이 없어 새 글을 가릴 수 없습니다")
    raw = _git(root, "diff-tree", "--no-commit-id", "--name-status", "-r", "-z", commit, runner=runner).decode("utf-8", "replace")
    tokens = raw.split("\0")
    paths = []
    for index in range(0, len(tokens) - 1, 2):
        status, path = tokens[index], tokens[index + 1]
        name = path.rsplit("/", 1)[-1]
        if status == "A" and path.startswith("_posts/") and _NAME_RE.match(name):
            paths.append(path)
    return paths[:MAX_NEW_FILES]


def read_blob(root, commit, path, runner=subprocess.run):
    """commit 시점의 파일 앞부분(front matter 를 읽는 만큼). 작업 트리가 아니라 git 객체에서 읽는다(심볼릭 링크로 밖의 파일을 읽지 않게)."""
    return _git(root, "cat-file", "blob", f"{commit}:{path}", runner=runner)[:65536].decode("utf-8", "replace")


_PAGES = None


def _pages_module():
    """주소 계산은 scripts/verify_pages_deploy.py 의 검증된 구현(배포 확인이 열어 보는 주소와 같은 규칙)을 쓴다. 파일 경로로 직접 읽어 sys.path 를
    건드리지 않고(같은 이름의 다른 패키지가 끼어들 수 없다), 못 읽으면 None — 그때는 주소 없이 알린다."""
    global _PAGES
    if _PAGES is None:
        try:
            spec = importlib.util.spec_from_file_location("_chanceblog_verify_pages_deploy", ROOT / "scripts" / "verify_pages_deploy.py")
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            _PAGES = module
        except Exception:  # noqa: BLE001
            _PAGES = False
    return _PAGES or None


def site_base(root):
    """`_config.yml` 의 url·baseurl 로 만든 사이트 주소(끝 슬래시 포함). 못 읽으면 빈 문자열."""
    try:
        text = (Path(root) / "_config.yml").read_text(encoding="utf-8", errors="replace")[:262144].lstrip(_BOM)
    except OSError:
        return ""
    values = {}
    for line in text.splitlines():
        match = re.match(r"^(url|baseurl)[ \t]*:(?:[ \t]+(.*))?$", line)
        if match:
            values[match.group(1)] = _scalar(match.group(2))
    base = (values.get("url") or "").rstrip("/")
    if not base:
        return ""
    path = (values.get("baseurl") or "").strip("/")
    return base + "/" + (path + "/" if path else "")


def expected_post_url(root, path, front, base=None):
    """새 글의 예상 공개 주소(배포 전이라 아직 열리지 않을 수 있다). 계산할 수 없으면 빈 문자열."""
    pages = _pages_module()
    base = site_base(root) if base is None else base
    match = _NAME_RE.match(path.rsplit("/", 1)[-1])
    if pages is None or not base or not match:
        return ""
    try:
        file_date = date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
        keep = {key: front[key] for key in ("published", "date", "permalink", "slug") if key in front}
        post = pages.Post(path, path.rsplit("/", 1)[-1], file_date, match.group(4), keep)
        config = pages.read_site_config(root)
        url, _why = pages.expected_url(base, post, config, pages.site_timezone(config))
    except Exception:  # noqa: BLE001
        return ""
    return url or ""


def collect_new_posts(root, commit, runner=subprocess.run):
    """commit 이 새로 올린 공개 글을 (날짜·시각) 쌍으로 묶어 돌려준다: [[{lang, title, category, source_name, url}, …], …].
    `published: false` 글은 사이트에 열리지 않으므로 알리지 않는다."""
    base = site_base(root)
    groups = {}
    for path in added_posts(root, commit, runner=runner):
        front = parse_front_matter(read_blob(root, commit, path, runner=runner))
        if not front or is_unpublished(front):
            continue
        name = path.rsplit("/", 1)[-1]
        match = _NAME_RE.match(name)
        pair = _PAIR_RE.match(match.group(4))
        lang = front.get("lang") if front.get("lang") in ("ko", "en") else ("ko" if pair and pair.group(1) == "KR" else "en")
        key = (match.group(1) + match.group(2) + match.group(3), pair.group(2) if pair else name)
        groups.setdefault(key, []).append({
            "lang": lang, "title": front.get("title") or "", "category": front.get("category") or "",
            "source_name": front.get("source_name") or "", "url": expected_post_url(root, path, front, base)})
    return [groups[key] for key in sorted(groups)]


def _run_info(environ):
    """Actions 가 주는 공개 값으로 실행 기록 주소를 만든다(허용 목록을 통과해야 링크가 된다)."""
    repo, run_id = str(environ.get("GITHUB_REPOSITORY") or ""), str(environ.get("GITHUB_RUN_ID") or "")
    if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9._-]{1,100}", repo) and re.fullmatch(r"[0-9]{1,20}", run_id):
        return {"run_url": f"https://github.com/{repo}/actions/runs/{run_id}"}
    return {}


# ---- 명령 줄 -------------------------------------------------------------------------
def _write_summary(environ, text, out):
    target = environ.get("GITHUB_STEP_SUMMARY")
    if not target:
        return
    try:
        with open(target, "a", encoding="utf-8") as fh:
            fh.write(text.rstrip() + "\n\n")
    except OSError as exc:
        out(f"[참고] 실행 요약 쓰기 실패({type(exc).__name__})")


write_summary = _write_summary      # 다른 모듈(pipeline/operator_loop.py)이 같은 실행 요약 쓰기를 쓴다


def _say(out, notifier, text):
    out(notifier.scrub(text))


def run_chance_published(commit, notifier, root, out, environ, runner=subprocess.run):
    if not notifier.enabled:
        out(SKIP_LINE)
        return 0
    try:
        groups = collect_new_posts(root, commit, runner=runner)
    except GitError as exc:
        _say(out, notifier, f"텔레그램 알림: 새 글을 찾지 못해 보내지 않았습니다 — {exc}")
        out(WARNING_LINE)
        return 0
    if not groups:
        out("텔레그램 알림: 이 커밋에 새로 공개되는 글이 없어 보내지 않았습니다")
        return 0
    info = _run_info(environ)
    failed = 0
    for posts in groups:
        result = notifier.notify_chance_published(posts, info)
        if result.sent:
            out(f"텔레그램 알림: 새 글 {len(posts)}편을 알렸습니다")
        else:
            failed += 1
            _say(out, notifier, f"텔레그램 알림: 새 글 알림을 보내지 못했습니다 — {describe(result)}")
    if failed:
        out(WARNING_LINE)
    return 0


CLEANED_HINT = ("값에 보이지 않는 문자(폭 없는 공백·제어 문자 등)가 섞여 있어 지우고 씁니다: {names} — 원본에서 바로 복사해 다시 등록하는 것을 권장합니다"
                "(값은 이 화면에 나오지 않습니다)")


def run_status(notifier, environ, out):
    names = (ENV_TOKEN, ENV_CHAT)
    present = {name: bool(clean_secret(environ.get(name))) for name in names}
    rows = [f"| `{name}` | {'등록됨' if present[name] else '없음'} |" for name in names]
    for name in names:
        out(f"{name}: {'등록됨' if present[name] else '없음'}")
    ready = all(present.values())
    cleaned = [name for name in names if secret_was_cleaned(environ.get(name))]
    if cleaned:
        out("[참고] " + CLEANED_HINT.format(names=", ".join(cleaned)))
    _write_summary(environ, "### 텔레그램 시크릿 등록 여부\n\n| 시크릿 이름 | 상태 |\n|---|---|\n" + "\n".join(rows) + "\n\n"
                   + ("두 시크릿이 모두 등록돼 있어 다음 단계에서 시험 메시지를 보냅니다(값은 이 화면에 나오지 않습니다)." if ready else
                      "**시크릿이 모두 등록돼 있지 않아 시험 메시지를 보내지 않습니다.** 저장소 Settings → Secrets and variables → Actions 에서 "
                      "위 두 이름을 등록한 뒤 다시 실행하세요(`.github/editorial/TELEGRAM_SETUP.md`).")
                   + (("\n\n" + CLEANED_HINT.format(names=", ".join(f"`{name}`" for name in cleaned)) + ".") if cleaned else ""), out)
    target = environ.get("GITHUB_OUTPUT")
    if target:
        try:
            with open(target, "a", encoding="utf-8") as fh:
                fh.write(f"ready={'true' if ready else 'false'}\n")
        except OSError as exc:
            out(f"[참고] 단계 출력 쓰기 실패({type(exc).__name__})")
    return 0


def run_test(notifier, environ, out, now=None):
    if not notifier.enabled:
        out(SKIP_LINE)
        _write_summary(environ, "### 텔레그램 알림 시험\n\n- 결과: **시크릿 없음** — 시험 메시지를 보내지 않았습니다.", out)
        return 0
    result = notifier.notify_test(now=now)
    if result.sent:
        out("텔레그램 알림 시험: 성공 — 휴대폰에서 '알림 연결 확인' 메시지를 확인하세요")
        _write_summary(environ, "### 텔레그램 알림 시험\n\n- 결과: **성공** — 휴대폰 텔레그램에 '알림 연결 확인' 메시지가 도착했는지 확인하세요. "
                                "도착하지 않으면 휴대폰의 텔레그램 알림 설정(방해 금지 모드 등)과 봇 대화방 알림을 확인하세요.", out)
        return 0
    out(notifier.scrub(f"텔레그램 알림 시험: 실패 — {describe(result)}"))
    out(ERROR_LINE)
    _write_summary(environ, "### 텔레그램 알림 시험\n\n- 결과: **실패**\n"
                            f"- 분류: `{result.reason}`" + (f" · HTTP {result.status}" if result.status else "") + "\n"
                            f"- 원인과 조치: {md_cell(REASON_TEXT.get(result.reason, result.reason), 300)}\n"
                            + (f"- 텔레그램이 준 설명: {md_cell(result.detail, 160)}\n" if result.detail else "")
                            + "- 값(토큰·채팅 ID)은 이 화면에 나오지 않습니다. 시크릿을 고쳤다면 이 워크플로를 다시 실행하세요.", out)
    return 1


def alert_switch_enabled(environ, name):
    """기본 꺼짐 스위치(2026-12-30). environ[name] 이 켜짐 낱말(1·true·yes·on, 앞뒤 공백·대소문자 무시)일 때만 참이다 — 없거나 빈 값·모르는 값이면 거짓(알림을 보내지 않는다)."""
    return str((environ or {}).get(name) or "").strip().lower() in ALERT_ON_VALUES


def run_main_check_failed(notifier, environ, out):
    """guardrails 의 alert 잡이 부른다. 값은 명령 줄이 아니라 Actions 가 주는 환경변수(GITHUB_SHA·GITHUB_ACTOR·GITHUB_REPOSITORY·GITHUB_RUN_ID)에서만 읽는다.
    이 알림은 2026-12-30 운영자 요청으로 기본 꺼짐이다 — 켜짐 스위치(ENV_MAIN_CHECK_ALERT)가 있을 때만 보낸다.
    알림은 보조라 보내지 못해도 종료 코드는 0 이다(검사 실패 자체는 앞 단계가 이미 빨갛게 보인다)."""
    if not alert_switch_enabled(environ, ENV_MAIN_CHECK_ALERT):
        out(SKIP_MAIN_CHECK_ALERT_LINE)
        return 0
    if not notifier.enabled:
        out(SKIP_LINE)
        return 0
    result = notifier.notify_main_check_failed(environ.get("GITHUB_SHA"), environ.get("GITHUB_ACTOR"), _run_info(environ).get("run_url"))
    if result.sent:
        out("텔레그램 알림: main 검사 실패를 알렸습니다")
    else:
        _say(out, notifier, f"텔레그램 알림: main 검사 실패 알림을 보내지 못했습니다 — {describe(result)}")
        out(WARNING_LINE)
    return 0


USAGE_ERROR_LINE = "사용법 오류: 이 명령은 chance-published [--commit HEAD|커밋 해시]·main-check-failed·test·status 만 받습니다(제목·토큰 같은 값은 명령 줄이 아니라 git·환경변수에서만 읽습니다)"


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        """argparse 의 기본 오류는 잘못 넘긴 인자를 그대로 메시지에 싣는다 — 실수로 명령 줄에 넘긴 값(토큰 같은)이 로그에 남지 않게 고정 문장만 낸다."""
        self.print_usage(sys.stderr)
        sys.stderr.write(USAGE_ERROR_LINE + "\n")
        raise SystemExit(2)


def build_parser():
    parser = _Parser(prog="python -m pipeline.notify", description="텔레그램 알림(새 글·발행 대기·확인 필요)")
    sub = parser.add_subparsers(dest="event", required=True)
    published = sub.add_parser("chance-published", help="방금 push 한 커밋이 올린 Chance 새 글(한·영 한 쌍)을 알린다")
    published.add_argument("--commit", default="HEAD", help="HEAD 또는 커밋 해시(7~40자리 16진수). 제목 같은 외부 값은 받지 않는다")
    sub.add_parser("main-check-failed", help="main 에 올라간 변경이 규칙·시험 검사에 떨어졌다고 알린다(값은 Actions 환경변수에서만 읽는다)")
    sub.add_parser("test", help="연결 확인 메시지 한 통을 보낸다")
    sub.add_parser("status", help="시크릿 두 개가 등록돼 있는지(이름별 등록됨/없음)만 알린다")
    return parser


def main(argv=None, environ=None, out=print, root=None, runner=subprocess.run, opener=None, sleep=None, clock=None, budget=None, now=None):
    safe_output()
    environ = os.environ if environ is None else environ
    args = build_parser().parse_args(argv)
    notifier = Notifier(environ, opener=opener, sleep=sleep, clock=clock, budget=budget)
    root = Path(root) if root is not None else ROOT
    try:
        if args.event == "status":
            return run_status(notifier, environ, out)
        if args.event == "test":
            return run_test(notifier, environ, out, now=now)
        if args.event == "main-check-failed":
            return run_main_check_failed(notifier, environ, out)
        if not _COMMIT_RE.fullmatch(args.commit):
            out("[사용법 오류] --commit 은 HEAD 또는 7~40자리 16진수 커밋 해시여야 합니다")
            return 2
        return run_chance_published(args.commit, notifier, root, out, environ, runner=runner)
    except Exception as exc:  # noqa: BLE001 - 알림은 보조다: 예기치 않은 오류도 클래스 이름만 남기고 끝낸다(예외 문구에 주소가 있을 수 있다)
        out(f"텔레그램 알림: 예기치 않은 오류({type(exc).__name__}) — 글 게시에는 영향이 없습니다")
        out(WARNING_LINE)
        return 1 if args.event == "test" else 0


if __name__ == "__main__":
    sys.exit(main())
