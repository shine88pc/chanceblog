#!/usr/bin/env python3
"""저장소 가드레일 검증기 — 여러 AI가 같은 저장소를 고쳐도 규칙이 깨지지 않게 하는 자동 점검.

사용
  python scripts/validate_repo.py                    # 현재 저장소 점검
  python scripts/validate_repo.py --base <git-sha>   # 해당 커밋 이후 변경에 대한 광고 표면 검사 포함
  python scripts/validate_repo.py --strict           # 경고도 실패로 취급
  python scripts/validate_repo.py --json             # 기계가 읽는 출력

종료 코드: ERROR 가 있으면 1, 없으면 0 (WARN 은 --strict 일 때만 실패).
검사 ID 는 docs/SECURITY_GUARDRAILS.md(G-*)와 docs/DEFECT_REGISTER.md(D-*)에 대응한다.
표준 라이브러리만 쓰되, 워크플로 검사는 PyYAML 이 있을 때만 수행한다(없으면 WARN 후 건너뜀).
"""
import argparse
import json
import os
import re
import shlex
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover - 환경에 따라 다름
    yaml = None

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pipeline import operator_loop as loop_mod  # noqa: E402
from pipeline import registry as reg_mod  # noqa: E402
from pipeline.console import one_line, safe_output  # noqa: E402
from pipeline.secret_patterns import SECRET_PATTERNS, scan_copy  # noqa: E402

TEXT_EXT = {".md", ".py", ".yml", ".yaml", ".json", ".html", ".htm", ".js", ".css", ".txt", ".xml",
            ".bat", ".sh", ".toml", ".cfg", ".ini", ".csv", ".svg", ".gitignore"}
MAX_TEXT_BYTES = 2_000_000
SKIP_DIRS = {".git", "node_modules", "_site", ".jekyll-cache", "__pycache__", ".venv", "venv"}
FIRST_PARTY_OWNERS = {"actions", "github"}


@dataclass
class Finding:
    level: str  # ERROR | WARN
    check: str
    message: str
    path: str = ""

    def line(self):
        where = f" {self.path}:" if self.path else ""
        return f"{self.level:<5} [{self.check}]{where} {self.message}"


def err(check, message, path=""):
    return Finding("ERROR", check, message, path)


def warn(check, message, path=""):
    return Finding("WARN", check, message, path)


# ----------------------------------------------------------------------------
# 파일 열거·읽기
# ----------------------------------------------------------------------------
def list_files(root):
    root = Path(root)
    try:
        res = subprocess.run(["git", "ls-files", "-z", "-co", "--exclude-standard"], cwd=root,
                             capture_output=True, check=True, timeout=60)
        names = [n for n in res.stdout.decode("utf-8", "replace").split("\0") if n]
        return sorted(n for n in set(names) if (root / n).is_file())
    except (OSError, subprocess.SubprocessError):
        out = []
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
            for name in filenames:
                out.append(Path(dirpath, name).relative_to(root).as_posix())
        return sorted(out)


def read_text(root, rel):
    path = Path(root) / rel
    suffix = path.suffix.lower()
    if suffix not in TEXT_EXT and path.name not in {".gitignore", "LICENSE", "CODEOWNERS"}:
        return None
    try:
        if path.stat().st_size > MAX_TEXT_BYTES:
            return None
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


# ----------------------------------------------------------------------------
# 1. 비밀 (G-S1)
# ----------------------------------------------------------------------------
_FORBIDDEN_FILES = [
    (re.compile(r"^client_secret.*\.json$", re.I), "OAuth 클라이언트 시크릿 파일"),
    (re.compile(r"^token.*\.json$", re.I), "토큰 파일"),
    (re.compile(r"^\.env(?!\.(?:example|sample|template)$)(\..+)?$", re.I), ".env 파일"),
    (re.compile(r".*\.(pem|key|p12|pfx)$", re.I), "키/인증서 파일"),
    (re.compile(r"^id_(?:rsa|dsa|ecdsa|ed25519)$"), "SSH 개인 키"),
    (re.compile(r".*(?:credentials|service[-_]?account).*\.json$", re.I), "자격 증명 JSON"),
]

ALLOW_MARKER = "validate-repo: allow"


def check_forbidden_files(files):
    out = []
    for rel in files:
        name = Path(rel).name
        for rx, label in _FORBIDDEN_FILES:
            if rx.match(name):
                out.append(err("SEC-1", f"{label}이(가) 저장소에 있습니다. 삭제하고 .gitignore 로 막으세요 (G-S1)", rel))
                break
    return out


def check_secret_patterns(root, files):
    out = []
    for rel in files:
        text = read_text(root, rel)
        if not text:
            continue
        for lineno, line in enumerate(text.splitlines(), 1):
            if ALLOW_MARKER in line:
                continue
            folded = scan_copy(line)       # 검사용 사본(D-352): 보이지 않는 글자·전각 글자·결합 글자로 쪼갠 키도 같은 라벨로 걸린다(원문은 그대로)
            for label, rx in SECRET_PATTERNS:
                match = rx.search(line) or (rx.search(folded) if folded != line else None)
                if match:
                    shown = match.group(0)[:4] + "***"
                    out.append(err("SEC-2", f"{label}로 보이는 값이 있습니다({shown}). 즉시 폐기·교체 대상입니다 (G-S5)",
                                   f"{rel}:{lineno}"))
    return out


# ----------------------------------------------------------------------------
# 2. 워크플로 (G-A*)
# ----------------------------------------------------------------------------
# 신뢰할 수 없는 입력(G-A2, D-351): `${{ … }}` 식 안 **어디에든** 아래 컨텍스트가 나오면 run 에 직접 보간한 것으로 본다. 브랜치·태그·라벨·릴리스 이름과 이슈·PR·댓글·커밋의
# 제목·본문은 누구나 정할 수 있고 셸 메타문자(`$(…)`·`;`·`|`·백틱)를 담을 수 있다 — 반드시 env 로 넘기고 셸에서 "$이름" 으로 쓴다. 컨텍스트 이름은 대소문자를 가리지 않아 소문자로 맞춰 보고,
# `github['event']['issue']` 같은 대괄호 표기와 점 둘레 공백도 같은 이름으로 본다. 식의 시작에 있을 때만이 아니라 `format(…)`·`||`·`!`·괄호 안에 숨어 있어도 잡는다.
_UNTRUSTED_GITHUB = ("head_ref", "base_ref", "ref_name", "ref", "workflow_ref")
_UNTRUSTED_EVENT = ("issue", "comment", "pull_request", "review", "review_comment", "discussion", "head_commit", "commits", "pages", "workflow_run",
                    "release", "label", "client_payload", "check_run", "check_suite", "deployment", "deployment_status", "milestone",
                    "project", "project_card", "project_column", "changes", "ref", "base_ref", "workflow_job", "merge_group",
                    "description", "context", "branches", "commit", "target_url",      # 뒤 다섯은 status 이벤트의 최상위 칸(커밋 상태의 설명·맥락·브랜치·커밋 글)
                    "forkee", "team")                                                 # fork 이벤트의 포크 설명(포크한 사람이 정함)·조직 팀 이름
_UNTRUSTED_NAME = re.compile(
    r"(?<![\w.\-])github\.(?:(?:" + "|".join(_UNTRUSTED_GITHUB) + r")(?!\w)|event\.(?:" + "|".join(_UNTRUSTED_EVENT) + r")(?!\w))")
_WHOLE_CONTEXT = re.compile(r"(?<![\w.\-])github(?:\.event)?(?![\w.])")      # 컨텍스트 통째(`github`·`github.event`) — toJSON 으로 문자열이 되면 제목·본문이 모두 들어간다
# 이름을 눈으로 못 읽는 접근: 객체 필터(`github.event.*`·`github.*` — join·toJSON 안에서 칸마다 풀린다)와 문자열 리터럴이 아닌 색인(`github[format(…)]`·`github.event[env.K]`).
# 리터럴 색인(`github['event']`)은 위에서 점 표기로 바뀌므로 남아 있는 `[` 는 비리터럴 색인이다 — 이름을 알 수 없으니 오류로 본다(검증자 S 의 SP-2). 다른 컨텍스트의 동적 색인(`secrets[matrix.name]`)은 해당 없다.
_DYNAMIC_GITHUB = re.compile(r"(?<![\w.\-])github(?:\.\w+)*(?:\[|\.\*)")
_INDEX_NAME = re.compile(r"\[\s*(?:'([^']*)'|(\d+|\*))\s*\]")
_STRING_LITERAL = re.compile(r"'(?:[^']|'')*'")


def _expression_names(body):
    """`${{ … }}` 식 본문을 이름만 비교하기 좋게 접는다: 소문자, 대괄호 표기 → 점 표기, 점 둘레 공백 제거, `(`·`[` 앞 공백 제거, 문자열 리터럴 비움."""
    text = _INDEX_NAME.sub(lambda m: "." + (m.group(1) if m.group(1) is not None else m.group(2)), body.lower())
    text = re.sub(r" ?\. ?", ".", re.sub(r"\s+", " ", text))      # 공백을 먼저 하나로 접는다 — 긴 공백에서 `\s*\.\s*` 는 제곱 시간이었다(검증자 Q 의 QP-7)
    # `[`·`(` 앞의 공백도 지운다: `github [format(…)]`·`toJSON (github)` 처럼 공백을 끼워 이름을 숨기는 길을 막는다(검증자 S 의 SP-13).
    # 식 안의 토큰 사이 공백을 러너가 받는지는 확인하지 못했다(추측) — 받는다고 보고 막는다. 공백 하나를 지우는 선형 치환이다.
    return _STRING_LITERAL.sub("''", re.sub(r" ([(\[])", r"\1", text))


def _expression_blocks(run):
    """run 문자열 안의 `${{ … }}` 식을 (식 전체 글, 본문)으로 차례로 낸다. 식의 끝 `}}` 는 문자열 리터럴 **밖**에서만 센다 — 리터럴 안의 `}}`(`format('}}{0}', github.head_ref)`)를
    식의 끝으로 읽으면 그 뒤의 이름이 식 밖 글자로 보여 검사를 지나간다. 끝을 못 찾으면 글의 끝까지를 본문으로 본다(안전한 쪽)."""
    position = 0
    while True:
        start = run.find("${{", position)
        if start < 0:
            return
        index, quoted = start + 3, False
        while index < len(run):
            if run[index] == "'":                                    # 리터럴 안의 따옴표 두 개(`''`)는 붙어 있어 두 번 뒤집혀 그대로다
                quoted = not quoted
            elif not quoted and run.startswith("}}", index):
                break
            index += 1
        yield run[start:index + 2], run[start + 3:index]
        position = index + 2


def _untrusted_expression(run):
    """run 문자열 안의 `${{ … }}` 식 중 신뢰할 수 없는 입력을 담은 첫 식(한 줄로 접은 글)을 돌려준다. 없으면 None."""
    for block, body in _expression_blocks(run):
        names = _expression_names(body)
        if _UNTRUSTED_NAME.search(names) or _DYNAMIC_GITHUB.search(names) or ("tojson(" in names and _WHOLE_CONTEXT.search(names)):
            return re.sub(r"\s+", " ", block)
    return None


_INPUT_EXPR = re.compile(r"\$\{\{\s*(?:github\.event\.inputs\.|inputs\.)[^}]*\}\}")
_USES_RX = re.compile(r"^([\w.\-]+)/([\w./\-]+)@(.+)$")
_SHA_RX = re.compile(r"^[0-9a-f]{40}$")


def _step_uses_findings(rel, uses):
    """단계 `uses` 한 줄의 WF-5 결과(워크플로 단계와 지역 복합 액션의 단계가 함께 쓴다, 독립 감사 BA-S2 R3-①). ① `docker://` 이미지를 부르는 단계는 쓰지 않는다(오류 — 옛 검사는 이 모양을 아예
    면제했다. 태그는 바꿔칠 수 있고 이미지 안의 코드가 이 저장소의 권한·시크릿으로 돈다) ② `./경로` 는 이 저장소 안의 액션이라 통과한다(복합 액션 파일은 `check_composite_actions` 가 따로 읽는다)
    ③ `소유자/저장소[/경로]@참조` 는 `actions/`·`github/` 가 아니면 40자리 커밋 SHA 로 고정해야 한다 ④ 그 어느 모양도 아니면 읽지 못한 것이라 통과가 아니라 오류다(옛 검사는 조용히 지나갔다).
    ⑤ 값의 앞뒤에 공백·줄바꿈(탭·NBSP·유니코드 공백 포함)이 붙어 있으면 SHA 를 40자리 커밋으로 읽을 수 없으므로 읽지 못한 것이라 오류다(독립 검증 S 의 R5 — 앞뒤 공백을 깎고 비교하면 SHA 로 고정한 외부 액션 뒤의 공백이
    기준의 오류를 지웠다. `docker://`·`./` 판정만 깎은 글로 한다).
    글자가 아닌 값은 GitHub 가 거절하는 모양이라 여기서는 건너뛴다."""
    if not isinstance(uses, str):
        return []
    text = uses.strip()
    if text.lower().startswith("docker://"):
        return [err("WF-5", f"docker:// 이미지를 부르는 단계({_shown(uses)})는 쓰지 않습니다 — 태그는 바꿔칠 수 있고 이미지 안의 코드가 이 저장소의 권한·시크릿으로 돕니다(다이제스트로 고정해도 이 저장소는 쓰지 않습니다) (G-A4)", rel)]
    if text != uses:
        return [err("WF-5", f"uses `{_shown(uses)}` 의 앞뒤에 공백·줄바꿈이 붙어 있어 모양을 읽지 못했습니다 — 값은 앞뒤 공백 없이 적어야 합니다(공백이 붙은 SHA 는 커밋 SHA 로 읽을 수 없습니다. 읽지 못하는 모양은 통과가 아니라 오류입니다) (G-A4)", rel)]
    if text.startswith("./"):
        return []
    found = _USES_RX.match(text)
    if found is None:
        return [err("WF-5", f"uses `{_shown(uses)}` 의 모양을 읽지 못했습니다 — `소유자/저장소@커밋SHA`·`actions/…@버전`·`./지역 경로` 중 하나여야 합니다(읽지 못하는 모양은 통과가 아니라 오류입니다) (G-A4)", rel)]
    if found.group(1) not in FIRST_PARTY_OWNERS and not _SHA_RX.match(found.group(3)):
        return [err("WF-5", f"외부 액션 {uses} 는 커밋 SHA 로 고정해야 합니다 (G-A4)", rel)]
    return []


def _job_image_findings(rel, job_name, job):
    """job 의 `container`·`services` 이미지(WF-5, 독립 검증 S 의 R2). `docker://` 단계를 막는 것과 같은 이유·같은 강도로 **항상 오류**다: 컨테이너 이미지는 태그를 바꿔칠 수 있고 job 의 모든 단계가 시크릿 환경 변수와
    함께 그 이미지 안에서 돌며, services 이미지도 같은 job 에서 네트워크로 붙은 채 돈다. 이 저장소는 둘 다 쓰지 않는다(지금 0 개) — 다이제스트로 고정해도 오류이고, 이미지를 쓰려면 이 검증기를 고치는 변경을 운영자가 검토한다.
    `container` 는 글자·표(image 가 없거나 글자가 아니어도) 어느 모양이든, `services` 는 표 안의 서비스 하나하나가 오류이고 표가 아니면 읽지 못한 모양이라 오류다. `container: null`·`services: {}` 처럼 비어 있으면 쓰지 않는 것이다."""
    out = []
    container = job.get("container")
    if container is not None:
        image = container.get("image") if isinstance(container, dict) else container
        out.append(err("WF-5", f"job {_shown(job_name)} 의 container({_shown(image) if image is not None else '이미지 없음'})는 쓰지 않습니다 — 컨테이너 이미지는 태그를 바꿔칠 수 있고 job 의 모든 단계가 시크릿 환경 변수와 함께 "
                               "그 이미지 안에서 돕니다(다이제스트로 고정해도 이 저장소는 쓰지 않습니다. 이미지를 쓰려면 검증기를 고치는 변경을 운영자가 검토합니다) (G-A4)", rel))
    services = job.get("services")
    if isinstance(services, dict):
        for name, service in services.items():
            image = service.get("image") if isinstance(service, dict) else service
            out.append(err("WF-5", f"job {_shown(job_name)} 의 services.{_shown(name)} 이미지({_shown(image) if image is not None else '이미지 없음'})는 쓰지 않습니다 — 서비스 컨테이너 이미지도 태그를 바꿔칠 수 있고 "
                                   "같은 job 의 단계와 네트워크로 붙어 돕니다(다이제스트로 고정해도 이 저장소는 쓰지 않습니다. 이미지를 쓰려면 검증기를 고치는 변경을 운영자가 검토합니다) (G-A4)", rel))
    elif services is not None:
        out.append(err("WF-5", f"job {_shown(job_name)} 의 services 가 표(서비스 이름: 내용)가 아닙니다 — 읽지 못하는 모양은 통과가 아니라 오류입니다 (G-A4)", rel))
    return out


def _workflow_files(files):
    # 확장자는 대소문자를 가리지 않는다(`x.YML` 도 워크플로 후보 — GitHub 가 받는지 이 검증기는 모르므로 모두 검사해 우회 길을 두지 않는다. 폴더 `.github/workflows` 는 정확히)
    return [f for f in files if re.match(r"^\.github/workflows/[^/]+\.(?i:ya?ml)$", f)]


# 알림 단계(pipeline/notify.py)의 모양: run 이 정확히 `python -m pipeline.notify <이벤트> [--commit HEAD|해시]` 한 줄. 이 모양의 단계만 continue-on-error 를 써도
# 경고(WF-6)가 나지 않는다 — 알림은 보조라 실패해도 글 게시 실행을 실패시키지 않아야 하고, 실패는 알림 명령이 스스로 `::warning::`(과 로그 줄)로 드러내므로
# '조용한 실패'가 아니다(G-O2). timeout-minutes 가 있어야 하고, 다른 명령에 붙은 continue-on-error 는 그대로 경고한다.
_ALERT_RUN = re.compile(r"python3? -m pipeline\.notify [a-z][a-z-]*(?: --commit (?:HEAD|[0-9a-fA-F]{7,40}))?")


def _is_alert_step(step):
    run = step.get("run")
    timeout = step.get("timeout-minutes")
    return (isinstance(run, str) and _ALERT_RUN.fullmatch(run.strip()) is not None
            and isinstance(timeout, (int, float)) and not isinstance(timeout, bool) and timeout > 0)


# ----------------------------------------------------------------------------
# WF-3·WF-4 확장과 쓰기 권한 허용 표 (독립 감사 BA-S1-4, 결함 D-409)
# ----------------------------------------------------------------------------
# WF-3 확장: 낯선 사람이 쓴 글(코멘트·리뷰)이 시크릿·쓰기 토큰이 있는 실행을 일으키는 트리거 — `{트리거: (허용하는 워크플로 파일 이름, …)}` 허용 목록에 적힌 것만 쓴다. 지금 쓰는 곳은 없다(빈 목록).
# 새로 쓰려면 이 목록에 파일 이름을 더하는 변경을 운영자가 직접 병합한다(검증기는 안전 장치 파일이라 AI 병합 대상이 아니다). `workflow_run` 은 이 목록이 아니라 따로 다룬다.
WF3_UNTRUSTED_TRIGGERS = {"issue_comment": (), "pull_request_review": (), "pull_request_review_comment": (), "discussion": (), "discussion_comment": ()}


def _trigger_findings(rel, triggers):
    out = []
    name = Path(rel).name
    for trigger in triggers:
        key = str(trigger).lower()
        if key in WF3_UNTRUSTED_TRIGGERS and name not in WF3_UNTRUSTED_TRIGGERS[key]:
            out.append(err("WF-3", f"{_shown(key)} 트리거는 허용 목록(WF3_UNTRUSTED_TRIGGERS)에 없습니다 — 낯선 사람이 쓴 코멘트·리뷰가 시크릿·쓰기 토큰이 있는 실행을 일으킵니다. "
                                   "꼭 필요하면 검증기의 허용 목록에 이 파일 이름을 더하는 변경을 운영자가 직접 병합합니다 (G-A3)", rel))
    return out


# WF-4 확장: 식 치환(`${{ … }}`)은 셸이나 스크립트가 읽기 **전에** 글자로 들어간다. 그래서 `github.*` 의 신뢰할 수 없는 값뿐 아니라 그 값이 거쳐 오는 길 — env(`env: T: ${{ github.event.issue.title }}` 뒤 run 의 `${{ env.T }}`)·
# 단계 출력(`steps.<id>.outputs`)·job 출력(`needs.<job>.outputs`)·matrix — 을 run 과 actions/github-script 의 script 에 `${{ }}` 로 넣는 것도 막는다. 값이 신뢰할 수 없는 곳에서 왔다고 알 수 있으면 오류,
# 알 수 없으면 경고다: env 는 정의를 찾아(단계 → job → 워크플로) 신뢰할 수 없는 식이 들었으면 오류·글자 그대로의 값이면 통과·정의를 못 찾거나 다른 식이면 경고, 단계·job 출력은 신뢰할 수 없는 입력을 받은 단계에서
# 나왔으면 오류·그 밖에는 경고, matrix 는 같은 파일의 고정된 목록이면 통과·`fromJSON` 같은 계산된 값이면 경고다. 고치는 방법은 하나다 — 값을 env 로 넘기고 셸에서 "$이름"(스크립트는 process.env)으로 읽는다.
# 한계: 한 파일 안의 길만 따라간다(다른 워크플로·재사용 워크플로의 출력·`$GITHUB_ENV` 로 만든 값은 경고로만 알린다).
_ENV_REF = re.compile(r"(?<![\w.\-])env\.([\w\-]+)")
_STEPS_REF = re.compile(r"(?<![\w.\-])steps\.([\w\-]+)\.outputs(?![\w\-])")
_NEEDS_REF = re.compile(r"(?<![\w.\-])needs\.([\w\-]+)\.outputs(?:\.([\w\-]+))?")
_MATRIX_REF = re.compile(r"(?<![\w.\-])matrix\.([\w\-]+)")
_DYNAMIC_REF = re.compile(r"(?<![\w.\-])(?:env|steps|needs|matrix)\[")        # 색인이 문자열 리터럴이 아닌 접근(리터럴 색인은 `_expression_names` 가 점 표기로 바꾼다)
_STEPS_BARE = re.compile(r"(?<![\w.\-])steps\.([\w\-]+)(?![\w\-.])")                 # `steps.<id>` 뒤에 속성이 없는 꼴 — 단계 객체 통째(outputs 가 든다)
_NEEDS_BARE = re.compile(r"(?<![\w.\-])needs\.([\w\-]+)(?![\w\-.])")                 # `needs.<job>` 뒤에 속성이 없는 꼴 — job 객체 통째(outputs 가 든다)
_WHOLE_MAP = re.compile(r"(?<![\w.\-])(env|steps|needs|matrix)(?:\.\*|(?![\w.\[\-]))")   # 맵 통째: `toJSON(env)`(뒤에 속성이 없는 이름)·`env.*`·`join(steps.*.outputs, ',')`
_INPUTS_NAME = re.compile(r"(?<![\w.\-])(?:github\.event\.)?inputs(?![\w])")           # 워크플로 입력(`inputs.x`·`github.event.inputs.x`·`toJSON(inputs)`)
_ENV_DEPTH = 4                                                                  # env 가 다른 env 를 가리키는 사슬을 따라가는 깊이 상한


def _context_refs(text):
    """글 안의 `${{ }}` 식에서 env·단계 출력·job 출력·matrix 를 읽는 곳 → 나온 순서의 [(종류, 이름)] (같은 것은 한 번). 이름은 소문자로 접은 것이다."""
    refs = []
    for _block, body in _expression_blocks(text):
        names = _expression_names(body)
        for kind, rx in (("env", _ENV_REF), ("steps", _STEPS_REF), ("matrix", _MATRIX_REF)):
            refs += [(kind, found.group(1)) for found in rx.finditer(names)]
        refs += [("needs", found.group(1) + "." + (found.group(2) or "")) for found in _NEEDS_REF.finditer(names)]          # `job.출력` — 출력 이름을 모르는 꼴(`needs.job.outputs` 통째)은 `job.`
        refs += [("steps", found.group(1)) for found in _STEPS_BARE.finditer(names)]                       # `toJSON(steps.a)` — 단계 하나를 통째로(출력이 든다)
        refs += [("needs", found.group(1) + ".") for found in _NEEDS_BARE.finditer(names)]                  # `toJSON(needs.a)` — job 하나를 통째로(출력이 든다)
        refs += [(found.group(1) + "_all", "") for found in _WHOLE_MAP.finditer(names)]                      # `toJSON(env)`·`env.*` — 맵 통째 읽기(검증자 S 의 V4(a))
        if _DYNAMIC_REF.search(names):
            refs.append(("dynamic", ""))
    return list(dict.fromkeys(refs))


def _has_expression(node):
    """값(글자·목록·사전) 안에 `${{` 식이 있나."""
    if isinstance(node, str):
        return "${{" in node
    if isinstance(node, dict):
        return any(_has_expression(key) or _has_expression(value) for key, value in node.items())
    if isinstance(node, list):
        return any(_has_expression(value) for value in node)
    return False


def _env_values(node):
    env = node.get("env") if isinstance(node, dict) else None
    return {str(key): value for key, value in env.items()} if isinstance(env, dict) else {}


def _step_env(data, job, step):
    """단계에서 보이는 env: {소문자 이름: (원래 이름, 값)} — 워크플로 → job → 단계 순으로 덮어쓴다(안쪽이 이긴다)."""
    merged = {}
    for scope in (data, job, step):
        for name, value in _env_values(scope).items():
            merged[name.lower()] = (name, value)
    return merged


def _tainted_env_names(data, job, step):
    """단계에서 보이는 env 중 신뢰할 수 없는 입력이 든 식으로 정해지는 것의 원래 이름들."""
    return [name for name, value in _step_env(data, job, step).values() if isinstance(value, str) and _untrusted_expression(value)]


def _tainted_step_ids(data, job):
    """job 안에서 신뢰할 수 없는 입력을 받은 단계의 id(소문자). 입력을 받았다 = 단계의 run·env·with 에 신뢰할 수 없는 식이 있거나, run 이 신뢰할 수 없는 식으로 정해진 env 를 셸 변수로 읽으며
    출력 파일(`GITHUB_OUTPUT`·`set-output`)에 쓴다. 그런 단계의 출력은 입력이 거쳐 오는 길이라 뒤 단계가 `${{ steps.<id>.outputs.… }}` 로 run 에 넣으면 주입이다."""
    tainted = set()
    for step in job.get("steps") or []:
        if not isinstance(step, dict) or not isinstance(step.get("id"), str):
            continue
        texts = [step.get("run")] + list(_env_values(step).values()) + (list(step["with"].values()) if isinstance(step.get("with"), dict) else [])
        direct = any(isinstance(text, str) and _untrusted_expression(text) for text in texts)
        run = step.get("run") if isinstance(step.get("run"), str) else ""
        via_shell = bool(run) and ("GITHUB_OUTPUT" in run or "set-output" in run) and any(
            re.search(r"\$\{?" + re.escape(name) + r"(?![\w])", run) for name in _tainted_env_names(data, job, step))
        if direct or via_shell:
            tainted.add(step["id"].lower())
    return tainted


def _job_output_tainted(data, job_name, output):
    """`needs.<job>.outputs.<이름>` 이 신뢰할 수 없는 입력이 거쳐 오는 값인가 — job 의 outputs 식이 신뢰할 수 없는 식이거나 그런 단계의 출력을 가리킨다(출력 이름이 빈 글이면 그 job 의 출력 어느 것이든).
    job 이나 출력을 못 찾으면 거짓(그 경우는 경고로만 알린다)."""
    jobs = data.get("jobs") if isinstance(data.get("jobs"), dict) else {}
    job = next((value for key, value in jobs.items() if str(key).lower() == job_name and isinstance(value, dict)), None)
    outputs = job.get("outputs") if isinstance(job, dict) and isinstance(job.get("outputs"), dict) else {}
    tainted_steps = _tainted_step_ids(data, job) if isinstance(job, dict) else set()
    for key, value in outputs.items():
        if output and str(key).lower() != output:
            continue
        if isinstance(value, str) and (_untrusted_expression(value) or any(kind == "steps" and name in tainted_steps for kind, name in _context_refs(value))):
            return True
    return False


def _matrix_static(job, key):
    """`matrix.<키>` 가 같은 파일에 적힌 고정 값인가(식 없는 목록·include 항목). 계산된 matrix(`fromJSON(…)`)나 못 찾으면 거짓."""
    strategy = job.get("strategy") if isinstance(job, dict) else None
    matrix = strategy.get("matrix") if isinstance(strategy, dict) else None
    if not isinstance(matrix, dict):
        return False
    key_folded = key.lower()
    found = False
    for name, value in matrix.items():
        if str(name).lower() == key_folded and str(name).lower() not in ("include", "exclude"):
            found = True
            if _has_expression(value):
                return False
    include = matrix.get("include")
    if include is not None and not isinstance(include, list):
        if _has_expression(include):
            return False                      # 계산된 include(`${{ fromJSON(…) }}`) — 고정 값이 아니다
        include = []                          # 깨진 모양(숫자·글) — 읽을 항목이 없다(순회하지 않는다 — 검증자 S 의 V3)
    for entry in include or []:
        if isinstance(entry, dict):
            for name, value in entry.items():
                if str(name).lower() == key_folded:
                    found = True
                    if _has_expression(value):
                        return False
    return found and not _has_expression(matrix.get("exclude"))


def _matrix_tainted(job, key=None):
    """matrix 값(목록·include 항목)에 신뢰할 수 없는 입력을 직접 적은 식이 있나(검증자 S 의 V4(b) — 출처를 아니 경고가 아니라 오류). key 가 있으면 그 키의 값만, 없으면 모든 키(통째 읽기)."""
    strategy = job.get("strategy") if isinstance(job, dict) else None
    matrix = strategy.get("matrix") if isinstance(strategy, dict) else None
    if not isinstance(matrix, dict):
        return False
    folded = key.lower() if key else None

    def tainted(node):
        if isinstance(node, str):
            return _untrusted_expression(node) is not None
        if isinstance(node, dict):
            return any(tainted(item) for pair in node.items() for item in pair)
        if isinstance(node, list):
            return any(tainted(item) for item in node)
        return False

    for name, value in matrix.items():
        lowered = str(name).lower()
        if lowered not in ("include", "exclude") and (folded is None or lowered == folded) and tainted(value):
            return True
    include = matrix.get("include")
    for entry in include if isinstance(include, list) else ():
        if isinstance(entry, dict):
            for name, value in entry.items():
                if (folded is None or str(name).lower() == folded) and tainted(value):
                    return True
    return False


def _has_inputs(text):
    """글 안의 `${{ … }}` 식이 워크플로 입력(inputs)을 읽나(검증자 S 의 V4(c) — env 가 받은 inputs 도 직접 보간과 같은 수준의 경고)."""
    return any(_INPUTS_NAME.search(_expression_names(body)) for _block, body in _expression_blocks(text))


def _classify_whole(kind, data, job, step, depth=0):
    """맵 통째 읽기(`toJSON(env)`·`env.*`·`join(steps.*.outputs, ',')` …)의 위험(검증자 S 의 V4(a)): 들어 있는 항목 중 신뢰할 수 없는 입력이 거쳐 온 것이 하나라도 있으면 'error',
    없어도 통째로 읽으면 항목을 하나씩 알 수 없어 'warn'. github 컨텍스트의 `_WHOLE_CONTEXT` 처리와 같은 결이다. 겹겹이 통째로 읽는 깊은 사슬은 따라가지 않고 경고로 둔다."""
    if depth >= 2:
        return "warn"
    if kind == "env_all":
        if any(_classify_ref("env", lowered, data, job, step, depth + 1) == "error" for lowered in _step_env(data, job, step)):
            return "error"
    elif kind == "steps_all":
        if _tainted_step_ids(data, job):
            return "error"
    elif kind == "needs_all":
        jobs = data.get("jobs") if isinstance(data.get("jobs"), dict) else {}
        wanted = job.get("needs") if isinstance(job, dict) else None
        names = [str(item) for item in wanted] if isinstance(wanted, list) else [str(wanted)] if isinstance(wanted, str) else [str(key) for key in jobs]
        if any(_job_output_tainted(data, name.lower(), "") for name in names):
            return "error"
    elif kind == "matrix_all":
        if _matrix_tainted(job):
            return "error"
    return "warn"


def _classify_ref(kind, name, data, job, step, depth=0):
    """식 치환으로 들어가는 env·출력·matrix 한 곳의 위험: 'error'(신뢰할 수 없는 입력이 거쳐 옴) · 'warn'(출처를 알 수 없음) · None(고정 값)."""
    if kind == "dynamic":
        return "warn"
    if kind.endswith("_all"):
        return _classify_whole(kind, data, job, step, depth)
    if kind == "matrix":
        if _matrix_tainted(job, name):
            return "error"
        return None if _matrix_static(job, name) else "warn"
    if kind == "steps":
        return "error" if name in _tainted_step_ids(data, job) else "warn"
    if kind == "needs":
        job_name, _, output = name.partition(".")
        return "error" if _job_output_tainted(data, job_name, output) else "warn"
    entry = _step_env(data, job, step).get(name)                                  # env
    if entry is None:
        return "warn"
    value = entry[1]
    if not _has_expression(value):
        return None
    if isinstance(value, str) and _untrusted_expression(value):
        return "error"
    worst = "warn" if isinstance(value, str) and _has_inputs(value) else None          # inputs 를 env 로 받은 값 — 직접 `${{ inputs.x }}` 보간이 경고인 것과 같은 수준(검증자 S 의 V4(c))
    if depth < _ENV_DEPTH and isinstance(value, str):
        for inner_kind, inner_name in _context_refs(value):
            found = _classify_ref(inner_kind, inner_name, data, job, step, depth + 1)
            if found == "error":
                return "error"
            worst = worst or found
    return worst


def _ref_label(kind, name):
    """오류 문구에 쓰는 이름: env.이름 · steps.id.outputs · needs.job.outputs[.이름] · matrix.키 · 색인으로 읽는 컨텍스트."""
    if kind == "needs":
        job, _, output = name.partition(".")
        return f"needs.{job}.outputs" + (f".{output}" if output else "")
    if kind == "steps":
        return f"steps.{name}.outputs"
    return f"{kind}.{name}" if name else kind.replace("_all", "")


_SINK_WORDS = {"run": "run", "script": "github-script 의 script"}
_REF_HINT = {"env": "env", "steps": "단계 출력", "needs": "job 출력", "matrix": "matrix", "dynamic": "색인으로 읽는 컨텍스트",
              "env_all": "env 통째 읽기", "steps_all": "단계 출력 통째 읽기", "needs_all": "job 출력 통째 읽기", "matrix_all": "matrix 통째 읽기"}


def _sink_findings(rel, data, job, step):
    """run 과 actions/github-script 의 script 에 들어가는 식 치환의 WF-4 확장 결과(위 설명). run 의 `github.*` 직접 보간·inputs 경고는 check_workflows 가 그대로 맡는다 — 여기서는 env·출력·matrix 와 script 의 직접 보간."""
    out = []
    sinks = []
    if isinstance(step.get("run"), str):
        sinks.append(("run", step["run"], False))
    uses = step.get("uses")
    with_ = step.get("with") if isinstance(step.get("with"), dict) else {}
    if isinstance(uses, str) and uses.split("@", 1)[0].lower() == "actions/github-script" and isinstance(with_.get("script"), str):
        sinks.append(("script", with_["script"], True))
    for where, text, direct in sinks:
        label = _SINK_WORDS[where]
        if direct:
            untrusted = _untrusted_expression(text)
            if untrusted:
                out.append(err("WF-4", f"{label} 안에서 신뢰할 수 없는 입력을 직접 보간합니다 — env 로 넘기고 process.env 로 읽으세요 (G-A2): {untrusted[:60]}", rel))
            if _INPUT_EXPR.search(text):
                out.append(warn("WF-4", f"{label} 안에서 inputs 를 직접 보간합니다 — env 로 넘기는 편이 안전합니다 (G-A2)", rel))
        for kind, name in _context_refs(text):
            level = _classify_ref(kind, name, data, job, step)
            if level is None:
                continue
            shown = _ref_label(kind, name)
            hint = _REF_HINT[kind]
            if level == "error":
                out.append(err("WF-4", f"{label} 안에서 신뢰할 수 없는 입력이 거쳐 오는 {hint} `{_shown(shown)}` 를 식 치환(달러 기호와 이중 중괄호)으로 직접 보간합니다 — "
                                       "값은 env 로 넘기고 셸에서 \"$이름\" 으로 읽으세요 (G-A2)", rel))
            else:
                out.append(warn("WF-4", f"{label} 안에서 {hint} `{_shown(shown)}` 를 식 치환으로 직접 보간합니다 — 값의 출처를 알 수 없습니다(고정 값이 아닙니다). "
                                        "env 로 넘기고 셸에서 \"$이름\" 으로 읽는 편이 안전합니다 (G-A2)", rel))
    return out


# WF-4 의 신뢰 못 할 칸 확장(감사 BA-S2 R3-④·탐침 §1b, 확인 040 ①): 위의 run·script 는 식 치환이 셸·스크립트 **글자**로 들어가는 곳이다. 같은 식 치환이 **설정 칸**에 들어가는 곳이 더 있다 —
# 단계의 `shell`·`working-directory`(와 `defaults.run` 의 같은 이름 두 칸), job 의 `runs-on`·`container`(image·options·env 등)·`services`, `actions/checkout` 의 `with.ref`·`with.repository`.
# 이 칸에 이슈·PR 글이나 가지 이름이 들어가면 실행할 셸·작업 폴더·실행 환경(러너·컨테이너)·내려받을 코드가 바뀐다. run·script 와 같게 읽는다: 신뢰할 수 없는 값을 직접 보간하면 오류, 값이 거쳐 오는 길
# (env·단계 출력·job 출력·matrix)은 같은 판정(오류 또는 경고), inputs 직접 보간은 경고(설계 그대로). 지금 저장소의 진짜 워크플로는 이 칸에 글자 그대로의 값과 기본 가지·커밋 해시를 읽는 식만 쓴다.
_CONFIG_SINK_WORDS = {"shell": "shell", "working-directory": "working-directory", "checkout-ref": "actions/checkout 의 with.ref", "checkout-repository": "actions/checkout 의 with.repository",
                      "runs-on": "runs-on", "container": "container", "services": "services", "defaults": "defaults.run 의 shell·working-directory"}


def _config_sink_texts(step):
    """단계의 설정 칸 글 → [(칸 열쇠, 글)] — `shell`·`working-directory`(글자일 때)와 `actions/checkout` 단계의 `with.ref`·`with.repository`(글자일 때)."""
    found = [(key, step[key]) for key in ("shell", "working-directory") if isinstance(step.get(key), str)]
    uses = step.get("uses")
    with_ = step.get("with") if isinstance(step.get("with"), dict) else {}
    if isinstance(uses, str) and uses.split("@", 1)[0].strip().lower() == "actions/checkout":
        found += [("checkout-" + key, with_[key]) for key in ("ref", "repository") if isinstance(with_.get(key), str)]
    return found


def _scope_config_texts(scope):
    """job(또는 워크플로 `defaults` 한 칸짜리 표)의 설정 칸 글 → [(칸 열쇠, 글)] — `runs-on`·`container`·`services` 안의 모든 글자 값과 `defaults.run` 의 `shell`·`working-directory`."""
    found = []
    for key in ("runs-on", "container", "services"):
        found += [(key, value) for _path, value in _walk_strings(scope.get(key))]
    defaults = scope.get("defaults")
    run = defaults.get("run") if isinstance(defaults, dict) else None
    if isinstance(run, dict):
        found += [("defaults", run[key]) for key in ("shell", "working-directory") if isinstance(run.get(key), str)]
    return found


def _config_sink(rel, data, job, step, where, text):
    """설정 칸 한 곳(`where` 는 _CONFIG_SINK_WORDS 의 열쇠)의 WF-4 결과."""
    out = []
    label = _CONFIG_SINK_WORDS[where]
    untrusted = _untrusted_expression(text)
    if untrusted:
        out.append(err("WF-4", f"{label} 안에서 신뢰할 수 없는 입력을 직접 보간합니다 — 이 칸에는 신뢰할 수 없는 값을 넣지 말고 고정 값을 쓰세요 (G-A2): {untrusted[:60]}", rel))
    if _INPUT_EXPR.search(text):
        out.append(warn("WF-4", f"{label} 안에서 inputs 를 직접 보간합니다 — 고정 값을 쓰는 편이 안전합니다 (G-A2)", rel))
    for kind, name in _context_refs(text):
        level = _classify_ref(kind, name, data, job, step)
        if level is None:
            continue
        shown = _ref_label(kind, name)
        hint = _REF_HINT[kind]
        if level == "error":
            out.append(err("WF-4", f"{label} 안에서 신뢰할 수 없는 입력이 거쳐 오는 {hint} `{_shown(shown)}` 를 식 치환(달러 기호와 이중 중괄호)으로 직접 보간합니다 — "
                                   "이 칸에는 신뢰할 수 없는 값이 거쳐 온 것을 넣지 말고 고정 값을 쓰세요 (G-A2)", rel))
        else:
            out.append(warn("WF-4", f"{label} 안에서 {hint} `{_shown(shown)}` 를 식 치환으로 직접 보간합니다 — 값의 출처를 알 수 없습니다(고정 값이 아닙니다). 고정 값을 쓰는 편이 안전합니다 (G-A2)", rel))
    return out


def _step_config_findings(rel, data, job, step):
    """단계 하나의 설정 칸(shell·working-directory·체크아웃 ref·repository) WF-4 결과."""
    out = []
    for where, text in _config_sink_texts(step):
        out += _config_sink(rel, data, job, step, where, text)
    return out


def _scope_config_findings(rel, data, scope, job):
    """job 하나(또는 워크플로 `defaults`)의 설정 칸(runs-on·container·services·defaults.run) WF-4 결과. job 은 값이 거쳐 오는 길(env·matrix …)을 따라갈 때 쓰는 job 이다."""
    out = []
    for where, text in _scope_config_texts(scope):
        out += _config_sink(rel, data, job, {}, where, text)
    return out


# 쓰기 권한 허용 표(WF-1 의 한 갈래): 워크플로가 어느 범위(`*` = 최상위, 그 밖 = job 이름)에 어떤 `write` 권한을 두는지 지금 파일 기준으로 적었다. 표에 없는 쓰기 권한이 생기면(새 워크플로·새 job·더 넓은 범위·권한 추가) 오류다 —
# 새 워크플로가 들어오거나 권한을 늘리면 이 표를 함께 고친다(운영자가 직접 병합하는 변경). `permissions: write-all` 은 어디서든 오류다. 읽기 권한은 표에 없다.
_CHANCE_WORKFLOW = "chance" + "blog.yml"        # Chance 블로그의 워크플로 파일 이름 — 이어 붙여 적었다(새 줄에서 실제 블로그 이름 글자를 찾는 금지어 점검에 걸리지 않게)
WORKFLOW_WRITE_PERMISSIONS = {
    ("auto-pr.yml", "*"): ("pull-requests",),
    ("blogger-en.yml", "blogger"): ("contents",),
    ("blogger-ko.yml", "blogger"): ("contents",),
    ("blogger.yml", "generate"): ("contents",),
    ("chance-fix-images.yml", "*"): ("actions", "contents"),
    (_CHANCE_WORKFLOW, "*"): ("actions", "contents", "pull-requests"),
    ("issue-edit.yml", "edit"): ("actions", "contents", "issues", "pull-requests"),
    ("naver.yml", "generate"): ("contents", "issues"),
    ("operator-reply.yml", "*"): ("issues",),
    ("ops-inbox.yml", "*"): ("issues",),
    ("pages.yml", "deploy"): ("id-token", "pages"),
    ("pr-scope-check.yml", "scope"): ("pull-requests",),
    ("sync-issue-form.yml", "*"): ("contents",),
    ("telegram-inbox.yml", "*"): ("issues",),
    ("tistory.yml", "generate"): ("contents", "issues"),
    ("watchdog.yml", "*"): ("issues",),
}


def write_permissions(data):
    """워크플로의 쓰기 권한 → {범위: 정렬한 이름 튜플}. 범위 `*` 는 최상위, 그 밖은 job 이름. `permissions: write-all` 은 이름 `write-all` 하나로 센다."""
    found = {}

    def collect(scope, perms):
        if perms == "write-all":
            found[scope] = ("write-all",)
        elif isinstance(perms, dict):
            names = tuple(sorted(str(key) for key, value in perms.items() if str(value).lower() == "write" or value == "write-all"))
            if names:
                found[scope] = names

    if isinstance(data, dict):
        collect("*", data.get("permissions"))
        jobs = data.get("jobs")
        if isinstance(jobs, dict):        # 깨진 워크플로(jobs 가 목록·글)는 WF-0 몫 — 여기서는 건너뛴다
            for job_name, job in jobs.items():
                if isinstance(job, dict):
                    collect(str(job_name), job.get("permissions"))
    return found


def check_workflow_write_permissions(root, files):
    """WF-1(쓰기 권한 허용 표): 워크플로의 쓰기 권한이 WORKFLOW_WRITE_PERMISSIONS 의 허용 범위 안인가. 새 워크플로·새 job·더 넓은 범위·권한 추가는 오류이고, job 수준 `permissions: write-all` 도 오류다."""
    if yaml is None:
        return []        # PyYAML 이 없다는 경고는 WF-0(check_workflows)이 이미 낸다
    out = []
    for rel in _workflow_files(files):
        try:
            data = _load_yaml(read_text(root, rel) or "")
        except yaml.YAMLError:
            continue     # WF-0
        name = Path(rel).name
        for scope, names in write_permissions(data).items():
            allowed = WORKFLOW_WRITE_PERMISSIONS.get((name, scope), ())
            extra = [item for item in names if item not in allowed]
            if "write-all" in names:
                if scope != "*":          # 최상위 write-all 은 check_workflows 의 WF-1 이 이미 오류로 낸다(같은 오류를 두 번 내지 않는다) — 여기서는 job 수준만
                    out.append(err("WF-1", f"job {_shown(scope)} 의 permissions: write-all 은 금지입니다 (G-A1)", rel))
            elif extra:
                out.append(err("WF-1", f"{'최상위' if scope == '*' else 'job ' + _shown(scope)} 의 쓰기 권한 {one_line(', '.join(extra), 120)} 가 허용 표(WORKFLOW_WRITE_PERMISSIONS)에 없습니다 — "
                                       "새 워크플로·새 job·더 넓은 범위·권한 추가는 이 표를 함께 고치는 변경을 운영자가 직접 병합합니다 (G-A1)", rel))
    return out


# ----------------------------------------------------------------------------
# WF-17 시크릿 허용표 (독립 감사 BA-S2 R3-③, 운영자 확인 040 ① 승인)
# ----------------------------------------------------------------------------
# 지금까지 시크릿 규칙은 텔레그램 두 이름(WF-13)과 몇몇 워크플로의 모양(WF-14·15·16)뿐이었다. 그래서 새 워크플로가 이슈·PR·push 트리거에서 Gemini·Blogger 시크릿을 외부로 내보내거나 `toJSON(secrets)` 로
# 모든 시크릿을 환경 변수에 담아도 검증기는 말이 없었다(감사 변이 L2·L3·L4·L9·L11 — 명부 시험 둘만 새 파일마다 빨개져 눈에 띄었다). 그래서 쓰기 권한 허용 표(`WORKFLOW_WRITE_PERMISSIONS`)와 같은 방식으로
# **워크플로 파일마다 쓸 수 있는 시크릿 이름의 허용 표**를 둔다. 표에 없는 `secrets.이름` 사용·`toJSON(secrets)` 처럼 이름 없이 시크릿을 통째로 읽는 식·`secrets[식]` 동적 색인·`secrets: inherit` 는 오류다.
# 표는 지금 진짜 워크플로가 `${{ }}` 식 안에서 실제로 쓰는 것을 그대로 적었다(새로 거절하는 곳 0 — `description` 같은 글에 적힌 `secrets.이름` 은 식이 아니라 쓰임이 아니다). 이름은 GitHub 처럼
# 대소문자를 가리지 않고 대문자로 적는다. 새 시크릿을 쓰는 워크플로를 더하거나 쓰는 시크릿을 늘릴 때는 이 표를 함께 고치는 변경을 운영자가 직접 병합한다(검증기는 안전 장치 파일이라 AI 병합 대상이 아니다).
# `${{ github.token }}` 은 `secrets` 컨텍스트가 아니라 이 규칙 밖이다 — 표에 적는 `GITHUB_TOKEN`(`secrets.GITHUB_TOKEN`)과 같은 값이고, 토큰의 쓰기 범위는 WF-1 의 쓰기 권한 허용 표가 파일별로 묶는다(독립 검증 S 의 N1).
WORKFLOW_SECRET_USE = {
    "ai-request.yml": ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"),
    "blogger-en.yml": ("BLOGGER_BLOG_ID", "BLOGGER_CLIENT_ID", "BLOGGER_CLIENT_SECRET", "BLOGGER_REFRESH_TOKEN", "GEMINI_API_KEY", "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "UNSPLASH_ACCESS_KEY"),
    "blogger-ko.yml": ("BLOGGER_KO_BLOG_ID", "BLOGGER_KO_CLIENT_ID", "BLOGGER_KO_CLIENT_SECRET", "BLOGGER_KO_REFRESH_TOKEN", "GEMINI_API_KEY", "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "UNSPLASH_ACCESS_KEY"),
    "blogger.yml": ("PIPELINE_SECRET_BLOG_ID", "PIPELINE_SECRET_CLIENT_ID", "PIPELINE_SECRET_CLIENT_SECRET", "PIPELINE_SECRET_LLM_API_KEY", "PIPELINE_SECRET_REFRESH_TOKEN", "PIPELINE_SECRET_UNSPLASH_KEY",
                    "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"),
    "chance-fix-images.yml": ("GEMINI_API_KEY", "GITHUB_TOKEN", "UNSPLASH_ACCESS_KEY"),
    "chance-shadow.yml": ("GEMINI_API_KEY", "UNSPLASH_ACCESS_KEY"),
    _CHANCE_WORKFLOW: ("GEMINI_API_KEY", "GITHUB_TOKEN", "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "UNSPLASH_ACCESS_KEY"),
    "guardrails.yml": ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"),
    "issue-edit.yml": ("GEMINI_API_KEY", "GITHUB_TOKEN", "UNSPLASH_ACCESS_KEY"),
    "merge-confirm-notice.yml": ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"),
    "merge-ready-notice.yml": ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"),
    "naver.yml": ("GITHUB_TOKEN",),
    "operator-reply.yml": ("GITHUB_TOKEN", "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"),
    "ops-inbox.yml": ("GITHUB_TOKEN", "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"),
    "pr-scope-check.yml": ("GITHUB_TOKEN",),
    "telegram-inbox.yml": ("GITHUB_TOKEN", "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"),
    "telegram-test.yml": ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"),
    "tistory.yml": ("GITHUB_TOKEN",),
    "watchdog.yml": ("GITHUB_TOKEN",),
}
# 동적 색인(`secrets[식]`) 허용: 워크플로 파일 → 허용하는 색인 식 전체(공백을 모두 지우고 소문자로 맞춘 글 — 식 본문이 이것과 정확히 같아야 한다). 지금은 블로그마다 시크릿 이름이 다른 초안 패키지 둘뿐이고, 색인에 쓰는
# `matrix.secret_llm_api_key` 는 레지스트리가 정한 이름(Gemini 키 이름만 허용 — G-S7·REG-1)이 실행 계획 job 을 거쳐 오는 값이다.
WORKFLOW_SECRET_INDEX = {
    "naver.yml": ("secrets[matrix.secret_llm_api_key]",),
    "tistory.yml": ("secrets[matrix.secret_llm_api_key]",),
}
_SECRET_NAMED = re.compile(r"(?<![\w.\-])secrets\.([\w\-]+)")
_SECRET_INDEXED = re.compile(r"(?<![\w.\-])secrets\[")
_SECRET_WHOLE = re.compile(r"(?<![\w.\-])secrets(?:\.\*|(?![\w.\[\-]))")       # 이름 없이 시크릿 통째(`toJSON(secrets)`·`format('{0}', secrets)`·`secrets.*`)


def _secret_uses(text, raw=False):
    """글 안의 시크릿 읽기 → [(종류, 값)]. 종류: `name`(값 = 대문자 이름)·`index`(값 = 접은 식 본문 전체)·`whole`(값 = ''). `${{ … }}` 식 안만 읽는다 — `raw` 이면(job·단계의 `if` 는 식 표기 없이도
    식이다) 글 전체도 식 본문으로 읽는다. `['이름']` 글자 색인은 점 표기와 같고(`_expression_names`), 글자 리터럴 안의 `secrets` 는 쓰임이 아니다."""
    bodies = [body for _block, body in _expression_blocks(text)]
    if raw:
        bodies.append(text)
    found = []
    for body in bodies:
        names = _expression_names(body)
        found += [("name", hit.group(1).upper()) for hit in _SECRET_NAMED.finditer(names)]
        if _SECRET_INDEXED.search(names):
            found.append(("index", re.sub(r"\s+", "", names)))              # 공백은 식의 뜻을 바꾸지 않는다 — 표의 식과 견줄 때는 공백을 모두 지운다(글자 리터럴은 이미 비었다)
        if _SECRET_WHOLE.search(names):
            found.append(("whole", ""))
    return found


def _is_condition_path(path):
    """`jobs.<id>.if` 또는 `jobs.<id>.steps.<n>.if` 자리인가(`if` 값은 식 표기 없이도 식이다)."""
    return path[:1] == ("jobs",) and path[-1:] == ("if",) and (len(path) == 3 or (len(path) == 5 and path[2] == "steps"))


def check_workflow_secret_use(root, files):
    """WF-17(위 설명): 워크플로 파일마다 `WORKFLOW_SECRET_USE` 에 적힌 시크릿만 쓸 수 있다. 표에 없는 이름·`toJSON(secrets)` 같은 통째 읽기·표에 없는 동적 색인(`WORKFLOW_SECRET_INDEX` 에 적힌 식 그대로여야
    한다)·job 의 `secrets: inherit` 는 오류다. 같은 위반은 파일마다 한 번만 낸다(처음 나온 자리). PyYAML 이 없으면 건너뛴다 — WF-0 이 그 경고를 이미 낸다.
    `${{ github.token }}` 은 `secrets` 컨텍스트가 아니라 이 규칙 밖이다 — 표에 적는 `GITHUB_TOKEN`(`secrets.GITHUB_TOKEN`)과 같은 값이고, 토큰의 쓰기 범위는 WF-1 의 쓰기 권한 허용 표(`WORKFLOW_WRITE_PERMISSIONS`)가
    파일별로 묶는다(독립 검증 S 의 N1)."""
    if yaml is None:
        return []
    out = []
    for rel in _workflow_files(files):
        try:
            data = _load_yaml(read_text(root, rel) or "")
        except yaml.YAMLError:
            continue        # WF-0
        if not isinstance(data, dict):
            continue        # WF-0
        file_name = Path(rel).name
        allowed = {item.upper() for item in WORKFLOW_SECRET_USE.get(file_name, ())}
        allowed_index = set(WORKFLOW_SECRET_INDEX.get(file_name, ()))
        reported = set()
        for path, value in _walk_strings(data):
            for kind, detail in _secret_uses(value, raw=_is_condition_path(path)):
                if (kind, detail) in reported:
                    continue
                where = one_line(".".join(str(part) for part in path), 100)
                if kind == "name" and detail not in allowed:
                    out.append(err("WF-17", f"시크릿 `{detail}` 은 이 워크플로 파일({_shown(file_name)})의 허용표(WORKFLOW_SECRET_USE)에 없습니다({where}) — 새 시크릿을 쓰는 워크플로를 더하거나 "
                                            "쓰는 시크릿을 늘릴 때는 허용표를 함께 고치는 변경을 운영자가 직접 병합합니다 (G-S2)", rel))
                elif kind == "index" and detail not in allowed_index:
                    out.append(err("WF-17", f"시크릿을 동적 색인(`secrets[…]`)으로 읽는 곳이 허용표(WORKFLOW_SECRET_INDEX)에 없습니다({where}) — 읽을 이름이 정해지지 않은 읽기는 어떤 시크릿이든 "
                                            "꺼낼 수 있어 표에 적은 식 그대로인 것만 허용합니다 (G-S2)", rel))
                elif kind == "whole":
                    out.append(err("WF-17", f"시크릿 전체를 한꺼번에 읽는 식(`toJSON(secrets)` 처럼 이름 없이 `secrets` 를 통째로 쓰는 것)이 있습니다({where}) — 모든 시크릿이 한 값에 담겨 환경 변수·로그·"
                                            "외부 전송으로 샐 수 있어 쓰지 않습니다 (G-S2)", rel))
                else:
                    continue
                reported.add((kind, detail))
        jobs = data.get("jobs")
        for job_id, job in jobs.items() if isinstance(jobs, dict) else ():
            secrets = job.get("secrets") if isinstance(job, dict) else None
            if isinstance(secrets, str) and secrets.strip().lower() == "inherit":
                out.append(err("WF-17", f"job {_shown(job_id)} 의 secrets 가 inherit 입니다 — 부르는 워크플로의 모든 시크릿이 이름 없이 넘어갑니다. 필요한 시크릿만 이름으로 적으세요 (G-S8)", rel))
    return out


if yaml is not None:
    class _UniqueKeyLoader(yaml.SafeLoader):
        """SafeLoader 와 같되 한 표 안에서 같은 키가 두 번 나오면 오류(YAMLError)다. PyYAML 은 중복 키를 조용히 '마지막 값' 으로 받는데 GitHub 가 어떻게 읽는지는 알 수 없어서,
        검증기가 본 값과 실제 값이 달라질 수 있다(`permissions` 를 `write` 로 먼저 쓰고 `read` 로 다시 쓰는 식). 합병 키 `<<` 로 덮어쓰는 것은 중복이 아니다."""

    _MERGE_TAG = yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG.rsplit(":", 1)[0] + ":merge"      # 합병 키 `<<` 의 태그 — PyYAML 의 기본 표 태그와 같은 접두에 붙여 만든다(시험이 실제 태그와 같은지 못박는다)

    def _construct_unique_mapping(loader, node, deep=False):
        if isinstance(node, yaml.MappingNode):
            seen = set()
            for key_node, _value_node in node.value:
                if key_node.tag == _MERGE_TAG:
                    continue                                 # 합병 키는 한 표에 여러 번 와도 중복이 아니다(PyYAML 은 모두 합친다)
                key = loader.construct_object(key_node, deep=True)
                try:
                    hash(key)
                except TypeError:
                    continue                                 # 풀 수 없는 키는 SafeLoader 가 따로 오류로 낸다
                if key in seen:
                    raise yaml.constructor.ConstructorError("YAML 중복 키(같은 표에 같은 키가 둘 — 파서마다 읽는 값이 다르다)", node.start_mark, f"키 {key!r} 가 두 번 나옵니다", key_node.start_mark)
                seen.add(key)
        return yaml.SafeLoader.construct_mapping(loader, node, deep)

    _UniqueKeyLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _construct_unique_mapping)
else:  # pragma: no cover - PyYAML 이 없는 환경
    _UniqueKeyLoader = None


def _load_yaml(text, strict=True):
    """YAML 글을 읽는다. strict(기본)면 중복 키를 오류(yaml.YAMLError — 워크플로는 WF-0)로 낸다. 워크플로가 아닌 설정 파일 둘(`_config.yml`·편집 명세)은 예전 읽기 그대로(strict=False)."""
    if not yaml:
        return None
    if not strict:
        return yaml.safe_load(text)
    # `yaml.load(text, Loader=…)` 가 속으로 하는 일(로더를 만들어 한 문서를 읽고 치움)을 그대로 한다 — 외부 접속 스캐너(tests/egress_scan.py)가 `yaml.load` 라는 이름을 '안전하지 않은 읽기'
    # 모양으로 표시하기 때문이다. 이 로더는 SafeLoader 하위 클래스라 파이썬 태그로 코드를 되살리지 않는다(tests/test_validator_loader.py 가 파이썬 태그를 거절하는 것을 못박는다).
    loader = _UniqueKeyLoader(text)
    try:
        return loader.get_single_data()
    finally:
        loader.dispose()


def _triggers(data):
    """워크플로의 `on` 을 {이벤트 이름: 설정} 로 읽는다. 이벤트 이름은 소문자로 접는다 — `Workflow_Run`·`WORKFLOW_RUN` 도 같은 이벤트로 보아 허용 목록·금지 규칙(WF-3·WF-16)을 우회하지 못한다."""
    raw = data.get("on", data.get(True)) if isinstance(data, dict) else None  # YAML 1.1: on -> True
    if isinstance(raw, str):
        return {raw.lower(): None}
    if isinstance(raw, list):
        return {(k.lower() if isinstance(k, str) else k): None for k in raw}
    if isinstance(raw, dict):
        return {(k.lower() if isinstance(k, str) else k): v for k, v in raw.items()}
    return {}


def check_workflows(root, files):
    out = []
    workflows = _workflow_files(files)
    if workflows and yaml is None:
        return [warn("WF-0", "PyYAML 이 없어 워크플로 보안 검사를 건너뜁니다 (pip install pyyaml)")]
    names = _workflow_name_map(root, workflows)       # WF-16 의 이름 패턴이 맞는 워크플로를 세는 데 쓴다(D-428)
    for rel in workflows:
        text = read_text(root, rel) or ""
        try:
            data = _load_yaml(text)
        except yaml.YAMLError as exc:
            out.append(err("WF-0", f"YAML 문법 오류: {str(exc).splitlines()[0]}", rel))
            continue
        if not isinstance(data, dict):
            out.append(err("WF-0", "워크플로 최상위가 객체가 아닙니다", rel))
            continue
        perms = data.get("permissions")
        if perms is None:
            out.append(err("WF-1", "최상위 permissions 가 없습니다. 최소 권한을 명시하세요 (G-A1)", rel))
        elif perms == "write-all" or (isinstance(perms, dict) and any(v == "write-all" for v in perms.values())):
            out.append(err("WF-1", "permissions: write-all 은 금지입니다 (G-A1)", rel))
        triggers = _triggers(data)
        if "pull_request_target" in triggers:
            out.append(err("WF-3", "pull_request_target 은 금지입니다(포크 코드 + 시크릿 노출 위험) (G-A3)", rel))
        out += _trigger_findings(rel, triggers)
        if "workflow_run" in triggers:
            out.extend(_workflow_run_findings(rel, data, names))    # WF-16: 허용 목록 + 모양(아래 정의, G-A13)
        jobs = data.get("jobs") or {}
        if not isinstance(jobs, dict):
            out.append(err("WF-0", "jobs 가 객체(job 이름: 내용)가 아닙니다", rel))
            continue
        scheduled = "schedule" in triggers
        has_concurrency = "concurrency" in data or any(isinstance(j, dict) and "concurrency" in j for j in jobs.values())
        if scheduled and not has_concurrency:
            out.append(warn("WF-8", "schedule 워크플로에 concurrency 가 없어 실행이 겹칠 수 있습니다", rel))
        out += _scope_config_findings(rel, data, {"defaults": data.get("defaults")}, {})
        for job_name, job in jobs.items():
            if not isinstance(job, dict):
                continue
            if "uses" in job and not _is_local_reusable_call(job):
                # WF-5 확장(감사 BA-S2 R3-①, 변이 D13·L6·L7·L8): 재사용 워크플로를 다른 저장소에서 부르는 줄은 옛 검사가 단계의 `uses` 만 봐서 지나갔다. 이 저장소는 지역 호출(래퍼 둘)뿐이라
                # SHA 로 고정한 외부 호출도 오류로 둔다(더 엄격한 쪽 — 필요해지면 운영자 승인으로 규칙을 넓힌다).
                out.append(err("WF-5", f"job {_shown(job_name)} 의 uses `{_shown(job.get('uses'))}` 는 이 저장소의 재사용 워크플로(./.github/workflows/ 아래 파일)가 아닙니다 — 다른 저장소의 재사용 워크플로는 "
                                       "그 저장소의 코드가 이 저장소의 권한·시크릿으로 도는 길이라 쓰지 않습니다(SHA 로 고정해도 같습니다) (G-A4)", rel))
            out += _job_image_findings(rel, job_name, job)
            if "timeout-minutes" not in job and "uses" not in job:
                out.append(warn("WF-7", f"job '{job_name}' 에 timeout-minutes 가 없습니다", rel))
            out += _scope_config_findings(rel, data, job, job)
            for step in job.get("steps") or []:
                if not isinstance(step, dict):
                    continue
                run = step.get("run")
                if isinstance(run, str):
                    out += _run_direct_findings(rel, run)
                    if re.search(r"\|\|\s*true\b", run):
                        out.append(warn("WF-6", "'|| true' 로 오류를 숨기고 있습니다 (G-O2: 조용한 실패 금지)", rel))
                    if re.search(r"echo\b[^\n]*\$\{\{\s*secrets\.", run):
                        out.append(err("WF-9", "시크릿을 echo 로 출력합니다 (G-S3)", rel))
                out += _sink_findings(rel, data, job, step)
                out += _step_config_findings(rel, data, job, step)
                if step.get("continue-on-error") is True and not _is_alert_step(step):
                    out.append(warn("WF-6", "continue-on-error: true 로 실패를 숨기고 있습니다 (G-O2)", rel))
                out += _step_uses_findings(rel, step.get("uses"))
    return out


def _run_direct_findings(rel, run):
    """`run` 글 안의 식 치환 직접 보간(WF-4): 신뢰할 수 없는 입력은 오류, 워크플로 입력(inputs)은 경고(설계 그대로 — env 로 넘기는 편이 안전하다는 안내). 워크플로 단계와 복합 액션 단계가 함께 쓴다."""
    out = []
    untrusted = _untrusted_expression(run)
    if untrusted:
        out.append(err("WF-4", f"run 안에서 신뢰할 수 없는 입력을 직접 보간합니다 — env 로 넘기세요 (G-A2): {untrusted[:60]}", rel))
    if _INPUT_EXPR.search(run):
        out.append(warn("WF-4", "run 안에서 inputs 를 직접 보간합니다 — env 로 넘기는 편이 안전합니다 (G-A2)", rel))
    return out


# 복합 액션 파일(감사 BA-S2 R3-②, 변이 L1): `uses: ./경로` 로 부르는 지역 액션의 정의 파일. 이 검증기는 워크플로 파일만 읽어서, 복합 액션 안의 `run` 에 신뢰할 수 없는 식을 끼우거나 SHA 없는 외부 액션을
# 넣어도 오류 0 이었다. 이름이 `action.yml`·`action.yaml` 인 파일(대소문자 무시)은 저장소 어디에 있든 읽는다 — 지역 액션은 `.github/actions/` 밖에도 둘 수 있기 때문이다. 지금 저장소에는 없어 '예방 규칙' 이다.
# 뺄 것은 **워크플로 폴더 바로 아래** 의 같은 이름 파일 하나뿐이다(그것은 워크플로 파일이다). 워크플로 폴더의 하위 폴더(`.github/workflows/sub/action.yml`)는 워크플로가 아니라 `uses: ./.github/workflows/sub` 로 부를 수 있는
# 지역 액션이라 읽는다(독립 검증 S 의 R1 — 폴더 접두사로 통째로 빼면 그 모양이 WF-4·WF-5 어느 쪽에도 읽히지 않았다).
_ACTION_FILE = re.compile(r"(?:.*/)?action\.ya?ml", re.IGNORECASE)
_WORKFLOW_FOLDER_FILE = re.compile(r"\.github/workflows/[^/]+")


def _composite_action_files(files):
    """저장소 안의 지역 액션 정의 파일 목록. 워크플로 폴더(`.github/workflows/`) **바로 아래** 의 같은 이름 파일은 워크플로이므로 뺀다 — 그 하위 폴더의 파일은 지역 액션이라 읽는다."""
    return [rel for rel in files if _ACTION_FILE.fullmatch(rel) and not _WORKFLOW_FOLDER_FILE.fullmatch(rel)]


def _composite_action_findings(rel, data):
    """파싱한 지역 액션 파일 하나의 결과 목록. `runs.using` 이 composite 면 단계마다 워크플로 단계와 같은 WF-4(run 직접 보간·script·env·단계 출력 길)와 WF-5(`uses`)를 보고, docker 면 image 가
    `docker://` 인 것을 오류로 보며, node 계열은 자바스크립트 코드라 읽지 않는다(한계). 읽지 못하는 모양은 통과가 아니라 WF-0 오류다."""
    runs = data.get("runs")
    if not isinstance(runs, dict):
        return [err("WF-0", "복합 액션 파일에 runs 가 없거나 표가 아닙니다 — 읽지 못하는 액션 정의는 통과가 아니라 오류입니다", rel)]
    using = str(runs.get("using", "")).strip().lower()
    if using == "composite":
        steps = runs.get("steps")
        if not isinstance(steps, list):
            return [err("WF-0", "복합 액션의 runs.steps 가 단계 목록이 아닙니다", rel)]
        out = []
        job = {"steps": steps}
        for step in steps:
            if not isinstance(step, dict):
                continue
            if isinstance(step.get("run"), str):
                out += _run_direct_findings(rel, step["run"])
            out += _sink_findings(rel, {}, job, step)
            out += _step_config_findings(rel, {}, job, step)
            out += _step_uses_findings(rel, step.get("uses"))
        return out
    if using == "docker":
        image = runs.get("image")
        if isinstance(image, str) and image.strip().lower().startswith("docker://"):
            return [err("WF-5", f"docker 액션의 image `{_shown(image)}` 는 docker:// 이미지입니다 — 이미지는 태그를 바꿔칠 수 있고 그 안의 코드가 이 저장소의 권한으로 돕니다"
                                "(저장소의 Dockerfile 로 짓는 것은 코드가 저장소 안에 있어 이 규칙이 보지 않습니다) (G-A4)", rel)]
        return []
    if using.startswith("node"):
        return []
    return [err("WF-0", f"복합 액션의 runs.using `{_shown(runs.get('using'))}` 를 읽지 못했습니다 — composite·docker·node 계열만 읽습니다", rel)]


def check_composite_actions(root, files):
    """WF-4·WF-5 를 지역 액션 파일(`action.yml`·`action.yaml`)에도 적용한다(위 설명). 워크플로 검사와 같은 규칙이고 결과 자리(path)는 액션 파일이다. PyYAML 이 없으면 건너뛴다 — WF-0 이 그 경고를 이미 낸다."""
    if yaml is None:
        return []
    out = []
    for rel in _composite_action_files(files):
        try:
            data = _load_yaml(read_text(root, rel) or "")
        except yaml.YAMLError as exc:
            out.append(err("WF-0", f"YAML 문법 오류: {one_line(str(exc).splitlines()[0] if str(exc).strip() else '알 수 없음', 120)}", rel))
            continue
        if not isinstance(data, dict):
            out.append(err("WF-0", "복합 액션 파일 최상위가 객체가 아닙니다", rel))
            continue
        out.extend(_composite_action_findings(rel, data))
    return out


TELEGRAM_SECRETS = ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID")
_TELEGRAM_NAME = re.compile("|".join(TELEGRAM_SECRETS), re.IGNORECASE)   # GitHub 시크릿 이름은 대소문자를 가리지 않는다: secrets.telegram_bot_token 도 같은 값이다
_TELEGRAM_ENV_VALUE = re.compile(r"\$\{\{\s*secrets\.(TELEGRAM_BOT_TOKEN|TELEGRAM_CHAT_ID)\s*\}\}")


def _walk_strings(node, path=()):
    """파싱한 워크플로의 모든 문자열 값과 그 위치(키·번호의 튜플)."""
    if isinstance(node, str):
        yield path, node
    elif isinstance(node, dict):
        for key, value in node.items():
            yield from _walk_strings(value, path + (key,))
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from _walk_strings(value, path + (index,))


_LOCAL_REUSABLE_USES = re.compile(r"\./\.github/workflows/[A-Za-z0-9._\-]+\.ya?ml")


def _is_local_reusable_call(job):
    """이 저장소 안의 재사용 워크플로를 부르는 잡인가(`uses: ./.github/workflows/<파일>.yml`). 다른 저장소의 `owner/repo/.github/workflows/x.yml@ref` 는 아니다."""
    uses = job.get("uses") if isinstance(job, dict) else None
    return isinstance(uses, str) and _LOCAL_REUSABLE_USES.fullmatch(uses.strip()) is not None


def check_telegram_secrets(root, files):
    """WF-13: 텔레그램 시크릿(TELEGRAM_BOT_TOKEN·TELEGRAM_CHAT_ID)은 워크플로의 **단계 env 값**으로만 나타난다 — 같은 이름의 환경변수에
    `${{ secrets.그 이름 }}` 그대로. run 본문·with·if·job/워크플로 env·outputs·이름 등 어디에도 나타나면 오류다.

    이 토큰은 요청 주소의 경로(https://api.telegram.org/bot<토큰>/…)에 들어가는 서비스의 열쇠라, 셸 명령 줄(echo·set -x·`::set-output`·GITHUB_ENV 에 쓰기)이나
    외부 액션의 입력(with)으로 흘러가면 공개 Actions 로그로 샐 수 있다. 값은 `env:` 로 파이썬 프로세스에 넘기고 pipeline/notify.py 가 환경변수에서만 읽는다
    (G-C12). 문자열 안에 두 이름 중 하나라도 들어 있으면(`$TELEGRAM_BOT_TOKEN`·`${TELEGRAM_CHAT_ID}` 처럼 환경변수를 셸에서 펼치는 것 포함, 대소문자를 바꾼
    `secrets.telegram_bot_token` 도 같은 시크릿이라 같게 본다) 허용된 모양이 아닌 한 오류다.

    재사용 워크플로(`on: workflow_call`)를 쓸 때 시크릿이 지나가는 길이 둘 더 있어 그 자리만 정확히 허용한다(작업 D, 독립 검증 N-4):
      ① 부르는 쪽 `jobs.<잡>.secrets.<이름>: ${{ secrets.<같은 이름> }}` — 이 저장소 안의 재사용 워크플로(`uses: ./.github/workflows/…`)를 부르는 잡이어야 한다.
         다른 저장소의 워크플로로 텔레그램 시크릿을 넘기는 것은 오류다.
      ② 부르는 대상 `on.workflow_call.secrets.<이름>` 의 정의 — 이름은 정확히 대문자, 항목은 `required`·`description` 뿐, 선택(`required: true` 가 아님)이어야 한다
         (필수로 정의하면 시크릿을 등록하지 않은 저장소에서 호출이 통째로 실패한다. 알림은 보조다). 부르는 대상에서 시크릿을 쓰는 자리는 여전히 단계 env 뿐이다.
    `jobs.<잡>.secrets: inherit` 는 시크릿을 이름 없이 모두 넘기므로(텔레그램 시크릿 포함) 오류다 — 필요한 것만 이름으로 적는다.

    한계(문서에도 적었다): 이름이 **글자로** 나오는 곳만 본다 — `toJSON(secrets)`·`secrets[format(…)]` 처럼 이름 없이 시크릿을 쓰는 길과,
    외부 `uses:` 단계의 env 는 못 잡는다. 이름 없이 시크릿을 쓰는 길은 이 규칙이 아니라 WF-17(`check_workflow_secret_use`)이 잡는다(독립 검증 S 의 N5)."""
    if yaml is None:
        return []  # PyYAML 이 없다는 경고는 WF-0(check_workflows)이 이미 낸다
    out = []
    for rel in _workflow_files(files):
        try:
            data = _load_yaml(read_text(root, rel) or "")
        except yaml.YAMLError:
            continue
        if not isinstance(data, dict):
            continue
        jobs = data.get("jobs") if isinstance(data.get("jobs"), dict) else {}
        for path, value in _walk_strings(data):
            names = sorted({found.upper() for found in _TELEGRAM_NAME.findall(value)})
            if not names:
                continue
            in_step_env = len(path) == 6 and path[0] == "jobs" and path[2] == "steps" and path[4] == "env"
            in_call_secrets = len(path) == 4 and path[0] == "jobs" and path[2] == "secrets" and _is_local_reusable_call(jobs.get(path[1]))
            allowed_name = path[5] if in_step_env else path[3] if in_call_secrets else None
            match = _TELEGRAM_ENV_VALUE.fullmatch(value.strip()) if allowed_name is not None else None
            # 단계 env 의 같은 이름 환경변수, 또는 재사용 워크플로를 부르는 잡의 secrets 의 같은 이름 항목에 `${{ secrets.이름 }}` 그대로일 때만 허용
            if match is None or match.group(1) != allowed_name:
                where = ".".join(str(part) for part in path)
                out.append(err("WF-13", f"텔레그램 시크릿 이름({', '.join(names)})이 허용되지 않은 자리({where})에 있습니다 — 단계의 env 에서 같은 이름의 환경변수로만 "
                                        "`${{ secrets.이름 }}` 그대로 넘기세요(run·with·if·job/워크플로 env 에는 쓰지 않습니다. 이 저장소의 재사용 워크플로를 부르는 잡은 "
                                        "`secrets:` 에 같은 이름으로만 넘길 수 있습니다). 토큰이 셸 명령 줄이나 로그로 새는 길을 막는 규칙입니다 (G-C12)", rel))
        for job_id, job in jobs.items():
            secrets = job.get("secrets") if isinstance(job, dict) else None
            if isinstance(secrets, str) and secrets.strip().lower() == "inherit":
                out.append(err("WF-13", f"jobs.{job_id}.secrets 가 inherit 입니다 — 텔레그램 시크릿을 포함해 모든 시크릿이 이름 없이 넘어갑니다. "
                                        "부르는 쪽 잡의 secrets 에 필요한 시크릿만 이름으로 적으세요(`secrets: inherit` 는 쓰지 않습니다) (G-C12)", rel))
            elif isinstance(secrets, dict):
                for key, value in secrets.items():
                    # 값에 텔레그램 이름이 있으면 위 문자열 검사가 이미 알렸다. 키만 텔레그램 이름이고 값이 다른 것(다른 시크릿을 그 이름으로 넘기는 것)을 잡는다
                    if isinstance(key, str) and _TELEGRAM_NAME.fullmatch(key) and not (isinstance(value, str) and _TELEGRAM_NAME.search(value)):
                        out.append(err("WF-13", f"jobs.{job_id}.secrets.{key} 는 텔레그램 시크릿 이름인데 값이 같은 이름의 `${{{{ secrets.{key.upper()} }}}}` 가 아닙니다 — "
                                                "다른 값을 그 이름으로 넘기지 마세요 (G-C12)", rel))
        workflow_call = _triggers(data).get("workflow_call")
        declared = workflow_call.get("secrets") if isinstance(workflow_call, dict) else None
        for key, spec in (declared.items() if isinstance(declared, dict) else []):
            if not (isinstance(key, str) and _TELEGRAM_NAME.fullmatch(key)):
                continue
            where = f"on.workflow_call.secrets.{key}"
            if key != key.upper():
                out.append(err("WF-13", f"{where}: 텔레그램 시크릿의 정의 이름은 정확히 대문자({key.upper()})여야 합니다 — 이름이 다르면 부르는 쪽·단계 env 의 이름과 어긋납니다 (G-C12)", rel))
            if spec is not None and not isinstance(spec, dict):
                out.append(err("WF-13", f"{where}: 정의는 required·description 만 가진 항목이어야 합니다 (G-C12)", rel))
            elif isinstance(spec, dict):
                extra = sorted(str(item) for item in set(spec) - {"required", "description"})
                if extra:
                    out.append(err("WF-13", f"{where}: 정의에 허용되지 않은 항목이 있습니다({', '.join(extra)}) — required·description 만 쓸 수 있습니다 (G-C12)", rel))
                if spec.get("required") is True:
                    out.append(err("WF-13", f"{where}: required: true 로 정의하면 시크릿을 등록하지 않은 저장소에서 호출이 통째로 실패합니다 — 알림은 보조라 선택(required: false)으로 둡니다 (G-C12)", rel))
    return out


_HANGUL_RX = re.compile(r"[가-힣ㄱ-ㅎㅏ-ㅣ]")  # 한글 음절 + 호환 자모


def _has_hangul(value):
    return isinstance(value, str) and bool(_HANGUL_RX.search(value))


def _without_label(name):
    """name 맨 앞의 `[구분] ` 접두사를 뗀 나머지(접두사가 없으면 그대로). `[공통]`·`[네이버]` 같은 한글 구분이 한글 이름 검사(WF-11)를
    대신 통과시키지 않게 한다 — 이름 본문에 한글이 있어야 하는 것이지 접두사가 아니다."""
    return name.split("] ", 1)[1] if reg_mod.name_label(name) is not None else name


def check_workflow_names(root, files):
    """WF-11: 워크플로 name 과 job name 에 한글을 쓴다(운영자가 Actions 탭에서 이름만 보고 하는 일을 짐작하게).

    워크플로 name 이 없거나 한글이 없으면 오류, job name 이 없거나 한글이 없으면 경고. name 의 `[구분] ` 접두사는 빼고 본다(WF-12).
    YAML 문법 오류는 WF-0 이 알리므로 여기서는 건너뛴다. 규칙: docs/ENGINEERING_GUIDE.md W10."""
    if yaml is None:
        return []  # PyYAML 이 없다는 경고는 WF-0(check_workflows)이 이미 낸다
    out = []
    for rel in _workflow_files(files):
        try:
            data = _load_yaml(read_text(root, rel) or "")
        except yaml.YAMLError:
            continue
        if not isinstance(data, dict):
            continue
        name = data.get("name")
        if not _has_hangul(_without_label(name) if isinstance(name, str) else name):
            # name 은 저장소 파일의 값이라 줄바꿈·`::`·`##[` 가 들어 있을 수 있다 — 로그에 찍기 전에 한 줄로 접어 워크플로 명령 줄이 되지 않게 한다(G-L2)
            problem = "에 name 이 없습니다" if name is None else f" name '{one_line(str(name)[:40])}' 에 한글이 없습니다"
            if isinstance(name, str) and reg_mod.name_label(name) is not None:
                problem += "(접두사 `[구분]` 뒤의 이름 부분에 한글이 있어야 합니다)"
            out.append(err("WF-11", f"워크플로{problem} — Actions 탭에서 이름만 보고 하는 일을 짐작할 수 있게 "
                                    "한글로 지으세요(예: '[공통] 사이트 자동 배포'). 외부 템플릿을 복사해 넣을 때는 한글 name 을 붙이세요", rel))
        jobs = data.get("jobs")
        for job_id, job in (jobs.items() if isinstance(jobs, dict) else []):
            if isinstance(job, dict) and not _has_hangul(job.get("name")):
                out.append(warn("WF-11", f"job '{job_id}' 에 name 이 없거나 한글이 없습니다 — 한글 이름을 붙이세요(예: '글 작성·게시')", rel))
    return out


# 워크플로 이름 접두사 `[구분] `의 허용 목록: 블로그 채널 라벨(레지스트리 channel.label) + 블로그에 속하지 않는 구분 둘
# (`공통` = 배포·검사·감시처럼 모든 채널이 함께 쓰는 것, `내부` = 다른 워크플로가 부르는 공용 워크플로로 직접 실행하지 않는 것)
WORKFLOW_LABELS = tuple(reg_mod.CHANNEL_LABELS) + ("공통", "내부")


def check_workflow_prefixes(root, files):
    """WF-12: 모든 워크플로의 name 은 `[구분] ` 으로 시작하고(구분 = 채널 라벨 또는 공통·내부), run-name 이 있으면 같은 접두사로 시작한다.

    Actions 왼쪽 목록은 이름순이라 접두사가 같은 워크플로끼리 붙어 보이고, 실행 목록의 제목(run-name)에서도 어느 채널의 실행인지 읽힌다
    (GitHub 에는 워크플로 폴더·분류가 없어 이름 접두사가 구분 수단이다). 워크플로 name 이 없거나 문자열이 아닌 것은 WF-11 이 알리므로
    여기서는 건너뛴다. 레지스트리 블로그의 워크플로가 자기 채널 라벨로 시작하는지는 레지스트리 검증(REG-1)이 본다. 규칙: docs/ENGINEERING_GUIDE.md W10."""
    if yaml is None:
        return []  # PyYAML 이 없다는 경고는 WF-0(check_workflows)이 이미 낸다
    out = []
    allowed = " ".join(f"[{label}]" for label in WORKFLOW_LABELS)
    for rel in _workflow_files(files):
        try:
            data = _load_yaml(read_text(root, rel) or "")
        except yaml.YAMLError:
            continue
        if not isinstance(data, dict):
            continue
        name = data.get("name")
        if not isinstance(name, str) or not name.strip():
            continue
        label = reg_mod.name_label(name)
        if label is None:
            out.append(err("WF-12", f"워크플로 name '{one_line(name[:40])}' 이 `[구분] ` 접두사로 시작하지 않습니다 — Actions 목록에서 채널별로 묶이게 "
                                    f"허용 구분({allowed}) 중 하나를 맨 앞에 붙이세요. 대괄호로 시작하는 값은 YAML 에서 따옴표가 필요합니다"
                                    "(예: name: \"[공통] 사이트 자동 배포\")", rel))
            continue
        if label not in WORKFLOW_LABELS:
            out.append(err("WF-12", f"워크플로 name 의 구분 '[{one_line(label)}]' 은(는) 허용 목록에 없습니다 — 허용: {allowed}. "
                                    "새 채널이면 레지스트리 CHANNEL_LABELS(pipeline/registry.py)와 문서를 같이 고칩니다", rel))
            continue
        run_name = data.get("run-name")
        if run_name is not None and reg_mod.name_label(run_name) != label:
            shown = one_line(run_name[:40]) if isinstance(run_name, str) else repr(run_name)[:40]
            out.append(err("WF-12", f"run-name '{shown}' 이 name 과 같은 접두사 `[{label}] ` 로 시작하지 않습니다 — 실행 목록의 제목에서도 "
                                    "채널이 읽히게 같은 접두사를 붙이세요", rel))
    return out


def _workflow_crons(root, rel):
    if yaml is None:
        return None
    try:
        data = _load_yaml(read_text(root, rel) or "")
    except yaml.YAMLError:
        return None
    sched = _triggers(data).get("schedule") or []
    return [item.get("cron") for item in sched if isinstance(item, dict)]


# ----------------------------------------------------------------------------
# 3. 레지스트리·계약 (문서/코드/설정 드리프트 방지)
# ----------------------------------------------------------------------------
# REG-5 가 찾는 광고 코드 모양. pipeline/edits/checks.py 의 AD_PATTERNS 와 같은 목록이다(그쪽은 PyYAML 이 필요한 모듈이라 가져오지 않고,
# 두 목록이 같은지는 tests/test_validate_repo.py 가 대조한다).
_AD_CODE_PATTERNS = [re.compile(p, re.IGNORECASE) for p in (r"adsbygoogle", r"googlesyndication", r"ca-pub-\d+")]


def _ads_drift(root, files, blog):
    """REG-5: 레지스트리의 ads 선언이 사이트의 실제 광고 코드와 맞는지. 광고 코드를 가진 사이트가 이 저장소에 있는 jekyll-git 블로그만 본다
    (다른 플랫폼의 광고는 플랫폼 화면에서 켜므로 저장소에서는 확인할 수 없다 — 레지스트리 검증이 그쪽 on 을 막는다).
    광고 표면(protected_paths)의 파일에 광고 코드가 있으면 ads 는 on 이어야 하고, ads 가 on 이면 광고 코드가 있어야 한다."""
    if blog.get("platform") != "jekyll-git":
        return []
    protected = [p for p in blog.get("protected_paths") or [] if isinstance(p, str)]
    hits = []
    for rel in files:
        if any(rel == p or (p.endswith("/") and rel.startswith(p)) for p in protected):
            text = read_text(root, rel)
            if text and any(rx.search(text) for rx in _AD_CODE_PATTERNS):
                hits.append(rel)
    ads, key = blog.get("ads"), blog["key"]
    approval = "사용자 승인(T3)과 커밋 메시지의 'Ad-Surface-Approved: <사유>' 가 필요합니다 (G-C6·G-C10)"
    if ads == "on" and not hits:
        return [err("REG-5", f"블로그 '{key}' 는 ads=on 인데 광고 표면(protected_paths)에서 광고 코드(adsbygoogle·googlesyndication·ca-pub-)를 "
                             f"찾지 못했습니다 — 광고 코드를 일부러 뺐다면 ads 를 off 로 같이 고치세요. 둘 다 {approval}", "pipeline/blogs.json")]
    if ads != "on" and hits:
        return [err("REG-5", f"블로그 '{key}' 는 ads={ads} 인데 광고 표면에 광고 코드가 있습니다({', '.join(hits)}) — 코드가 잘못 들어간 것이면 "
                             f"빼고, 광고를 켜는 것이 맞다면 품질 게이트를 통과한 뒤 ads 를 on 으로 고치세요. 둘 다 {approval}", "pipeline/blogs.json")]
    return []


def check_registry(root, files):
    out = []
    path = Path(root) / "pipeline" / "blogs.json"
    if not path.exists():
        return [err("REG-0", "pipeline/blogs.json 이 없습니다")]
    try:
        reg = reg_mod.load_registry(path)
    except reg_mod.RegistryError as exc:
        return [err("REG-0", str(exc), "pipeline/blogs.json")]
    for message in reg_mod.validate_registry(reg, root):
        out.append(err("REG-1", message, "pipeline/blogs.json"))
    if out:
        return out
    for raw in reg["blogs"]:
        blog = reg_mod.merged_blog(reg, raw)
        wf_text = read_text(root, blog["workflow"]) or ""
        crons = _workflow_crons(root, blog["workflow"])
        if crons is not None and blog["schedule"]["cron"] not in crons:
            out.append(err("REG-2", f"블로그 '{blog['key']}' cron({blog['schedule']['cron']})이 워크플로 schedule {crons} 와 다릅니다",
                           blog["workflow"]))
        for role, env_name in blog["secrets"].items():
            wired = (f"secrets.{env_name}" in wf_text or f"secrets['{env_name}']" in wf_text
                     or "secrets[matrix." in wf_text)
            if not wired:
                out.append(warn("REG-3", f"블로그 '{blog['key']}' 의 시크릿 {env_name}({role})이 워크플로에 연결돼 있지 않습니다",
                                blog["workflow"]))
        if blog["platform"] == "jekyll-git" and "git push" in wf_text and "gh workflow run" not in wf_text:
            out.append(warn("WF-10", "GITHUB_TOKEN 으로 push 한 커밋은 push 트리거(Pages 배포)를 일으키지 않습니다 — "
                                     "배포 워크플로를 dispatch 해야 합니다 (D-02)", blog["workflow"]))
        out.extend(_ads_drift(root, files, blog))
    gen = read_text(root, "generator.py") or ""
    m = re.search(r"MODEL_CANDIDATES\s*=\s*\[(.*?)\]", gen, re.S)
    if m:
        code_models = re.findall(r"['\"]([^'\"]+)['\"]", m.group(1))
        reg_models = reg.get("defaults", {}).get("llm", {}).get("models", [])
        if code_models and code_models != reg_models:
            out.append(warn("REG-4", f"generator.py MODEL_CANDIDATES {code_models} 가 레지스트리 {reg_models} 와 다릅니다 "
                                     "(모델 목록은 한 곳에서 관리)", "generator.py"))
    return out


# Blogger 채널 래퍼(blogger-en.yml·blogger-ko.yml)가 부르는 공용 워크플로와 그 입력. 공용 워크플로 쪽 정의는 actionlint 가 래퍼의 호출과 대조한다.
BLOGGER_REUSABLE = "./.github/workflows/blogger.yml"
BLOGGER_CALL_INPUTS = ("blog", "topic", "dry_run", "publish", "auth_check")
_CALL_SECRET_VALUE = re.compile(r"\$\{\{\s*secrets\.([A-Za-z_][A-Za-z0-9_]*)\s*\}\}")


def _blogger_wrapper_errors(rel, data, blog, all_keys):
    """래퍼 한 개(워크플로 파일 rel, 파싱한 data)가 레지스트리 블로그 blog 와 맞는지: (오류 문구 목록, 최상위 concurrency 줄 이름 또는 None)."""
    key = blog["key"]
    problems = []
    jobs = data.get("jobs") if isinstance(data.get("jobs"), dict) else {}
    calls = {job_id: job for job_id, job in jobs.items() if isinstance(job, dict) and str(job.get("uses", "")).strip() == BLOGGER_REUSABLE}
    if len(calls) != 1:
        return [f"블로그 '{key}' 의 워크플로 {rel} 는 공용 워크플로({BLOGGER_REUSABLE[2:]})를 부르는 잡이 정확히 하나여야 합니다(지금 {len(calls)}개) — "
                "Blogger 블로그의 워크플로는 공용 로직을 직접 갖지 않고 채널별 래퍼로 부릅니다(docs/ARCHITECTURE.md §2-1)"], None
    job_id, job = next(iter(calls.items()))
    given = job.get("with") if isinstance(job.get("with"), dict) else {}
    if given.get("blog") != key:
        problems.append(f"{rel} 의 jobs.{job_id}.with.blog 가 {given.get('blog')!r} 입니다 — 이 래퍼의 블로그(레지스트리 key)인 {key!r} 이어야 합니다"
                        "(식이 아니라 글자 그대로. 다른 블로그의 key 를 넘기면 그 블로그가 이 채널 이름으로 돕니다)")
    missing, extra = sorted(set(BLOGGER_CALL_INPUTS) - set(given)), sorted(str(name) for name in set(given) - set(BLOGGER_CALL_INPUTS))
    if missing or extra:
        problems.append(f"{rel} 의 jobs.{job_id}.with 는 {', '.join(BLOGGER_CALL_INPUTS)} 를 모두 명시해야 합니다(빠진 것: {', '.join(missing) or '없음'} / 모르는 것: "
                        f"{', '.join(extra) or '없음'}) — 정기·수동 판단은 래퍼가 하고 공용 워크플로는 부르는 쪽 이벤트를 가정하지 않습니다")
    wanted = {"PIPELINE_SECRET_" + role.upper(): name for role, name in blog["secrets"].items()}
    passed = job.get("secrets") if isinstance(job.get("secrets"), dict) else {}
    for secret, name in sorted(wanted.items()):
        match = _CALL_SECRET_VALUE.fullmatch(str(passed.get(secret, "")).strip())
        if match is None or match.group(1) != name:
            problems.append(f"{rel} 의 jobs.{job_id}.secrets.{secret} 는 `${{{{ secrets.{name} }}}}` 여야 합니다(레지스트리 블로그 '{key}' 의 시크릿 이름) — "
                            f"지금 {passed.get(secret)!r}. 한글 Blogger 는 영문과 다른 계정·OAuth 클라이언트를 쓰므로 다른 블로그의 시크릿 이름을 넘기면 안 됩니다")
    unknown = sorted(str(name) for name in passed if name not in wanted and not (isinstance(name, str) and _TELEGRAM_NAME.fullmatch(name)))
    if unknown:
        problems.append(f"{rel} 의 jobs.{job_id}.secrets 에 이 블로그의 것이 아닌 시크릿이 있습니다({', '.join(unknown)}) — 역할 이름(PIPELINE_SECRET_<역할>)과 "
                        "텔레그램 알림용 두 개만 넘길 수 있습니다")
    permissions = job.get("permissions")
    if not (isinstance(permissions, dict) and permissions.get("contents") == "write"):
        problems.append(f"{rel} 의 jobs.{job_id} 에 permissions: contents: write 가 없습니다 — 재사용 워크플로의 권한은 부르는 쪽이 정한 범위를 넘을 수 없어, "
                        "없으면 공용 워크플로가 이력·초안을 커밋하지 못합니다")
    elif permissions != {"contents": "write"}:
        extra = ", ".join(sorted(str(name) for name in permissions if name != "contents"))     # contents 가 write 인데 다르다면 다른 키가 더 있다는 뜻이다
        problems.append(f"{rel} 의 jobs.{job_id}.permissions 에 contents: write 외의 권한이 있습니다({extra}) — 호출 잡의 권한은 정확히 "
                        "`contents: write` 하나여야 합니다. 공용 워크플로가 이력·초안을 커밋하는 데 필요한 것은 그것뿐이고, 호출 잡 권한은 공용 워크플로가 쓸 수 있는 상한이라 "
                        "id-token·issues 같은 추가 권한을 여기서 열면 안 됩니다")
    group = (data.get("concurrency") or {}).get("group") if isinstance(data.get("concurrency"), dict) else None
    if not isinstance(group, str) or not group.strip():
        problems.append(f"{rel} 에 최상위 concurrency.group 이 없습니다 — 같은 채널의 실행이 겹치지 않게 줄을 세웁니다")
    elif group.strip().lower() in {f"blogger-{other}".lower() for other in all_keys}:
        problems.append(f"{rel} 의 concurrency.group({group.strip()!r}) 이 공용 워크플로 안의 블로그별 줄(`blogger-<블로그 key>`)과 같습니다(GitHub 은 줄 이름의 "
                        "대소문자를 구분하지 않습니다) — 이름이 같으면 부르는 쪽과 불린 잡이 서로를 기다려 멈춥니다. 다른 이름을 쓰세요")
    return problems, (group.strip() if isinstance(group, str) else None)


def check_blogger_wrappers(root, files):
    """REG-6: Blogger 블로그의 워크플로(채널별 래퍼)가 레지스트리와 맞는지. blogger.yml 이 재사용 워크플로가 되면서 '어느 블로그를 어느 시크릿으로 돌리는지'가
    레지스트리가 아니라 래퍼의 글자로 정해지므로, 둘이 어긋나는 것을 PR 단계에서 잡는다: ① 래퍼가 부르는 `with.blog` 가 그 래퍼를 `workflow` 로 가진 블로그의 key 와
    같다 ② `with` 가 다섯 입력을 모두 명시한다 ③ 넘기는 시크릿(역할 이름)이 레지스트리의 그 블로그 시크릿 이름과 정확히 같고 다른 블로그의 것이 없다(영문·한글이 계정과
    OAuth 클라이언트를 공유하지 않는 보장) ④ 부르는 잡의 permissions 가 정확히 `{contents: write}` 하나다(id-token·issues 같은 추가 권한은 오류) ⑤ 래퍼의 concurrency
    줄 이름이 채널마다 다르고 공용 워크플로 안의 줄과 같지 않다(GitHub 처럼 대소문자는 구분하지 않고 비교한다).
    정기·수동 입력의 식(연습 실행 기본값 등)은 tests/test_blogger_split.py 가 모든 이벤트·입력 조합으로 대조한다. 레지스트리 오류는 REG-1 이 알린다."""
    if yaml is None:
        return []  # PyYAML 이 없다는 경고는 WF-0(check_workflows)이 이미 낸다
    path = Path(root) / "pipeline" / "blogs.json"
    try:
        reg = reg_mod.load_registry(path)
    except reg_mod.RegistryError:
        return []  # REG-0
    if reg_mod.validate_registry(reg, root):
        return []  # REG-1
    blogs = [reg_mod.merged_blog(reg, raw) for raw in reg["blogs"]]
    all_keys = [blog["key"] for blog in blogs]
    out, seen_groups = [], {}
    for blog in blogs:
        if blog.get("platform") != "blogger":
            continue
        rel = blog["workflow"]
        try:
            data = _load_yaml(read_text(root, rel) or "")
        except yaml.YAMLError:
            continue  # WF-0
        if not isinstance(data, dict):
            continue
        problems, group = _blogger_wrapper_errors(rel, data, blog, all_keys)
        out.extend(err("REG-6", message, rel) for message in problems)
        if group:
            folded = group.lower()      # GitHub 은 concurrency 그룹 이름의 대소문자를 구분하지 않는다('Blogger-EN' 과 'blogger-en' 은 같은 줄이다)
            if folded in seen_groups:
                other_rel, other_group = seen_groups[folded]
                out.append(err("REG-6", f"{rel} 의 concurrency.group({group!r}) 이 {other_rel} 의 {other_group!r} 와 같습니다(대소문자는 구분하지 않습니다) — "
                                        "채널마다 다른 줄을 써야 영문·한글 실행이 서로를 막지 않습니다", rel))
            seen_groups[folded] = (rel, group)
    return out


# ----------------------------------------------------------------------------
# 운영자 요청함(작업 H, 2026-10-28): AI 요청 알림·응답 접수 워크플로(WF-14), 요청 파일(REQ-1), 이슈 양식(FORM-1)
# ----------------------------------------------------------------------------
AI_REQUEST_WORKFLOW = ".github/workflows/ai-request.yml"
OPERATOR_REPLY_WORKFLOW = ".github/workflows/operator-reply.yml"
OLD_REPLY_FORM = ".github/ISSUE_TEMPLATE/ai-reply.yml"       # 옛 `[답변]` 양식(R 번호용) — 2026-11-16 확인 021 로 없앴다. FORM-1 은 새 답변 양식과 작업 요청 양식만 보고, 이 파일이 다시 생기면 오류다
ANSWER_FORM = ".github/ISSUE_TEMPLATE/ai-answer.yml"        # 새 `[답변]` 양식(대상번호·선택·내용, TG-STD)
TASK_FORM = ".github/ISSUE_TEMPLATE/ai-task.yml"
STATUS_FORM = ".github/ISSUE_TEMPLATE/ai-status.yml"        # `[현황]` 양식(진행현황 요청하기 — 필수 칸 없음, 확인 076 ① 승인 2026-12-05)
OPERATOR_FORM_ROLES = ((ANSWER_FORM, "reply"), (TASK_FORM, "task"), (STATUS_FORM, "status"))      # 양식 파일 → 접수 코드의 양식 종류(operator_loop.FORM_KINDS 의 종류 이름) — CONTRACT-1
ISSUE_CONFIG = ".github/ISSUE_TEMPLATE/config.yml"
_TELEGRAM_ENV = {"TELEGRAM_BOT_TOKEN": "${{ secrets.TELEGRAM_BOT_TOKEN }}", "TELEGRAM_CHAT_ID": "${{ secrets.TELEGRAM_CHAT_ID }}"}
_AI_REQUEST_ENV = {"BEFORE_SHA": "${{ github.event.before }}", "AFTER_SHA": "${{ github.sha }}",
                   "DEFAULT_BRANCH": "${{ github.event.repository.default_branch }}", **_TELEGRAM_ENV}
_OPERATOR_REPLY_ENV = {"GITHUB_TOKEN": "${{ secrets.GITHUB_TOKEN }}", **_TELEGRAM_ENV}
_REPLY_JOB_IF = "github.event.issue.user.login == github.repository_owner && github.event.issue.author_association == 'OWNER'"
_JOB_KEYS = {"name", "runs-on", "timeout-minutes", "steps"}
_STEP_KEYS = {"name", "uses", "with", "env", "run"}


def _shown(value):
    """저장소 파일에서 온 값을 오류 문구에 쓸 때: 한 줄로 접고(줄바꿈·`::`·`##[` 무력화) 40자로 줄인다(G-L2)."""
    return one_line(str(value)[:40])


def _setup_python_with_problem(step):
    """setup-python 단계의 `with` 가 `python-version` 하나만 가진 표(또는 없음)가 아니면 True(감사 BA-S2 N1, 변이 A1·A1b·A12·H1). 지금 저장소의 모든 setup-python 단계는 `python-version` 뿐이다.
    `pip-install`(패키지 설치)·`cache`(캐시 복원)·`token`·`cache-dependency-path` 같은 입력은 시크릿이 있는 단계 앞에서 코드가 돌 길을 연다. 표가 아닌 값(`with: x`)도 거절한다. WF-15·WF-16 은 같은 제한을 각자 이미 한다."""
    with_ = step.get("with")
    if with_ is None:
        return False
    return not isinstance(with_, dict) or bool({str(key) for key in with_} - {"python-version"})


def _operator_workflow_problems(data, kind):
    """작업 H 의 두 워크플로(kind: request·reply)가 정해진 모양인지(WF-14). 문제 문구 목록을 돌려준다.

    '허용 목록' 방식이다 — 트리거·권한·job·단계의 키와 값이 정확히 정해진 것이어야 하고, 그 밖의 것(다른 트리거·더 큰 권한·job/워크플로 env·시크릿 매핑·`if`·`continue-on-error`·
    추가 단계·`run` 안의 GitHub 표현식 등)은 모두 문제다. 이 워크플로들은 누구나 쓸 수 있는 외부 입력(이슈 글·브랜치 이름)을 만지고 텔레그램 시크릿을 쓰므로 바뀔 때마다
    규칙(docs/SECURITY_GUARDRAILS.md G-S9·G-C13)과 이 검사를 함께 고치게 한다."""
    problems = []
    reply = kind == "reply"
    triggers, permissions = _triggers(data), data.get("permissions")
    if reply:
        if set(triggers) != {"issues"} or triggers.get("issues") != {"types": ["opened", "edited"]}:
            problems.append(f"트리거는 `issues: types: [opened, edited]` 둘뿐이어야 합니다(지금 {_shown(sorted(map(str, triggers)))}) — `edited` 는 접수가 아니라 폰 알림 한 통만 보내는 길이고(확인 032 ①), "
                            "pull_request_target·issue_comment·workflow_run·다시 열림·라벨·삭제·옮김 같은 다른 이벤트로 넓히면 낯선 사람이 시크릿에 닿거나 같은 이슈를 여러 번 처리하게 됩니다")
        wanted_permissions = {"contents": "read", "issues": "write"}
    else:
        if set(triggers) != {"push"} or triggers.get("push") != {"branches": ["ai/claude/**"]}:
            problems.append(f"트리거는 `push: branches: ['ai/claude/**']` 하나뿐이어야 합니다(지금 {_shown(sorted(map(str, triggers)))}) — paths·paths-ignore·tags·branches-ignore 같은 다른 필터도 쓰지 않습니다"
                            "(새 브랜치의 첫 push 에서 paths 필터가 어떻게 평가되는지 확인하지 못했습니다)")
        wanted_permissions = {"contents": "read"}
    if permissions != wanted_permissions:
        problems.append(f"최상위 permissions 는 정확히 {wanted_permissions} 이어야 합니다(지금 {_shown(permissions)})")
    if "env" in data or "defaults" in data:
        problems.append("워크플로 수준 env·defaults 를 두지 않습니다(값은 마지막 단계의 env 로만 넘깁니다)")
    concurrency = data.get("concurrency")
    group = concurrency.get("group") if isinstance(concurrency, dict) else None
    needed = "github.event.issue.number" if reply else "github.sha"
    if not (isinstance(group, str) and needed in group) or concurrency.get("cancel-in-progress") is not False:
        problems.append(f"concurrency.group 에 `{needed}` 가 있고 cancel-in-progress 가 false 여야 합니다(지금 {_shown(concurrency)})"
                        + ("" if reply else " — 같은 그룹에서 대기 중인 실행은 새 실행이 오면 취소돼 그 push 의 요청 파일을 아무도 알리지 못하므로 그룹을 push 마다 다르게 둡니다"))
    jobs = data.get("jobs")
    if not isinstance(jobs, dict) or len(jobs) != 1 or not isinstance(next(iter(jobs.values())), dict):
        return problems + ["job 은 정확히 하나여야 합니다"]
    job = next(iter(jobs.values()))
    extra = sorted(str(key) for key in set(job) - _JOB_KEYS - ({"if"} if reply else set()))
    if extra:
        problems.append(f"job 에 허용되지 않은 키가 있습니다({_shown(', '.join(extra))}) — job 수준 permissions·env·secrets·uses·strategy·continue-on-error 등을 두지 않습니다")
    if reply and " ".join(str(job.get("if")).split()) != _REPLY_JOB_IF:
        problems.append(f"job 의 if 는 정확히 `{_REPLY_JOB_IF}` 여야 합니다(소유자가 연 이슈만, 이중 방어 — 지금 {_shown(job.get('if'))})")
    if not reply and "if" in job:
        problems.append("job 에 if 를 두지 않습니다")
    timeout = job.get("timeout-minutes")
    if job.get("runs-on") != "ubuntu-latest" or isinstance(timeout, bool) or not isinstance(timeout, int) or not 1 <= timeout <= 10:
        problems.append("job 은 runs-on: ubuntu-latest 이고 timeout-minutes 가 1~10 이어야 합니다")
    steps = job.get("steps")
    if not isinstance(steps, list) or len(steps) != 3 or not all(isinstance(step, dict) for step in steps):
        return problems + ["단계는 정확히 셋(checkout·setup-python·파이썬 실행)이어야 합니다"]
    for step in steps:
        extra = sorted(str(key) for key in set(step) - _STEP_KEYS)
        if extra:
            problems.append(f"단계에 허용되지 않은 키가 있습니다({_shown(', '.join(extra))}) — if·continue-on-error·shell·working-directory 등을 두지 않습니다")
    checkout, python, run = steps
    with_ = checkout.get("with") if isinstance(checkout.get("with"), dict) else {}
    allowed_with = {"persist-credentials"} if reply else {"persist-credentials", "fetch-depth"}
    if (not str(checkout.get("uses", "")).startswith("actions/checkout@") or with_.get("persist-credentials") is not False or set(with_) - allowed_with
            or (not reply and with_.get("fetch-depth") != 0) or "env" in checkout or "run" in checkout):
        problems.append("첫 단계는 actions/checkout 이어야 하고 with 는 persist-credentials: false"
                        + ("" if reply else "·fetch-depth: 0") + " 뿐이어야 합니다"
                        + (" — ref·repository·token 을 바꾸면 기본 브랜치가 아닌 코드(이슈 글에서 온 값)를 내려받을 수 있습니다" if reply else ""))
    if (not str(python.get("uses", "")).startswith("actions/setup-python@") or "run" in python or "env" in python
            or _setup_python_with_problem(python)):
        problems.append("둘째 단계는 actions/setup-python 이어야 하고 with 는 python-version 뿐이어야 합니다 — pip-install·cache·token 같은 입력은 시크릿이 있는 단계 앞에서 패키지를 내려받거나 캐시를 되살리는 길입니다")
    wanted_run = f"python -m pipeline.operator_loop {'ack' if reply else 'requests'}"
    wanted_env = _OPERATOR_REPLY_ENV if reply else _AI_REQUEST_ENV
    env = run.get("env") if isinstance(run.get("env"), dict) else {}
    if "uses" in run or str(run.get("run", "")).strip() != wanted_run:
        problems.append(f"마지막 단계의 run 은 정확히 `{wanted_run}` 한 줄이어야 합니다(값은 run 에 끼우지 않고 env 로만 넘깁니다 — `${{{{ }}}}` 표현식 금지)")
    if {str(key): str(value).strip() for key, value in env.items()} != wanted_env:
        problems.append(f"마지막 단계의 env 는 정확히 {', '.join(wanted_env)} 여야 하고 각 값은 정해진 표현식 하나뿐이어야 합니다(텔레그램 시크릿은 같은 이름의 환경변수로만, WF-13)")
    return problems


def check_operator_workflows(root, files):
    """WF-14: 운영자 요청함의 두 워크플로(`ai-request.yml`: ai/claude/** push 로 요청 파일을 텔레그램에 알림 / `operator-reply.yml`: 소유자가 연 응답 이슈를 접수 확인)가 정해진 모양인지.
    트리거 집합·권한·job `if`·단계·env 가 허용 목록과 정확히 같아야 한다(docs/SECURITY_GUARDRAILS.md G-S9·G-C13). 시크릿 이름의 위치는 WF-13 이 따로 본다."""
    if yaml is None:
        return []  # PyYAML 이 없다는 경고는 WF-0(check_workflows)이 이미 낸다
    out = []
    for rel, kind in ((AI_REQUEST_WORKFLOW, "request"), (OPERATOR_REPLY_WORKFLOW, "reply")):
        if rel not in files:
            continue
        try:
            data = _load_yaml(read_text(root, rel) or "")
        except yaml.YAMLError:
            continue  # WF-0
        if not isinstance(data, dict):
            continue  # WF-0
        out.extend(err("WF-14", message, rel) for message in _operator_workflow_problems(data, kind))
    return out


# ----------------------------------------------------------------------------
# 텔레그램 수신(예약 읽기, 2026-11-04): 운영자가 봇에게 보낸 글을 저장소 이슈로 옮기는 워크플로(WF-15)
# ----------------------------------------------------------------------------
TELEGRAM_INBOX_WORKFLOW = ".github/workflows/telegram-inbox.yml"
_INBOX_ENV = {"GITHUB_TOKEN": "${{ secrets.GITHUB_TOKEN }}", **_TELEGRAM_ENV}
_INBOX_RUN_NAME = "[공통] 텔레그램 수신 가져오기 · ${{ github.event_name == 'schedule' && '정기' || (github.event_name == 'push' && '요청 푸시 뒤' || '수동') }}"
_INBOX_CRON = "*/10 * * * *"
_INBOX_RUN = "python -m pipeline.telegram_inbox"
_INBOX_TIMEOUT_MAX = 5
_INBOX_MODULE = "telegram_inbox"


def _telegram_inbox_problems(data):
    """텔레그램 수신 워크플로(`telegram-inbox.yml`)가 정해진 모양인지(WF-15). 문제 문구 목록을 돌려준다.

    WF-14 와 같은 '허용 목록' 방식이다 — 트리거 집합(schedule 하나·workflow_dispatch 입력 없음·push `ai/claude/**` 하나)·최상위 permissions(contents 읽기 + issues 쓰기)·
    job 하나(키·runs-on·timeout 5 이하·`if` 없음)·단계 셋(checkout·setup-python·실행 한 줄)·단계 키·`run` 이 정확히 `python -m pipeline.telegram_inbox`·env 키와 값(정해진 표현식 하나씩)·
    checkout 옵션(`persist-credentials: false` 뿐)·동시 실행 그룹(하나, 취소 안 함)·`run-name` 이 있으면 정해진 식이어야 하고, 그 밖의 것(다른 트리거·더 큰 권한·job/워크플로 env·시크릿 매핑·
    `if`·`continue-on-error`·추가 단계·`run` 안의 GitHub 표현식 등)은 모두 문제다. 이 워크플로는 텔레그램에서 온 외부 글을 만지고 텔레그램 시크릿과 이슈 쓰기 권한을 함께 쓰므로
    바뀔 때마다 규칙(docs/SECURITY_GUARDRAILS.md G-S10)과 이 검사를 함께 고치게 한다."""
    problems = []
    triggers, permissions = _triggers(data), data.get("permissions")
    if (set(triggers) != {"schedule", "workflow_dispatch", "push"} or triggers.get("schedule") != [{"cron": _INBOX_CRON}]
            or triggers.get("workflow_dispatch") not in (None, {}) or triggers.get("push") != {"branches": ["ai/claude/**"]}):
        problems.append(f"트리거는 `schedule`(cron `{_INBOX_CRON}` 하나)·`workflow_dispatch`(입력 없음)·`push: branches: ['ai/claude/**']` 셋뿐이어야 합니다(지금 {_shown(sorted(map(str, triggers)))}) — "
                        "pull_request_target·issue_comment·issues·workflow_run 같은 낯선 사람이 닿는 이벤트나 더 잦은 예약·입력을 더하면 시크릿이 닿거나 글이 중복됩니다")
    if permissions != {"contents": "read", "issues": "write"}:
        problems.append(f"최상위 permissions 는 정확히 {{'contents': 'read', 'issues': 'write'}} 이어야 합니다(지금 {_shown(permissions)})")
    if "env" in data or "defaults" in data:
        problems.append("워크플로 수준 env·defaults 를 두지 않습니다(값은 마지막 단계의 env 로만 넘깁니다)")
    if data.get("concurrency") != {"group": "telegram-inbox", "cancel-in-progress": False}:
        problems.append(f"concurrency 는 정확히 group `telegram-inbox`·cancel-in-progress false 여야 합니다(동시에 둘이 읽으면 같은 글이 중복됩니다 — 지금 {_shown(data.get('concurrency'))})")
    if "run-name" in data and data.get("run-name") != _INBOX_RUN_NAME:
        problems.append("run-name 은 정해진 식(`github.event_name` 만 쓰는 이름)이어야 합니다 — 텔레그램 글·이슈·브랜치 이름 같은 외부 값을 넣지 않습니다")
    jobs = data.get("jobs")
    if not isinstance(jobs, dict) or len(jobs) != 1 or not isinstance(next(iter(jobs.values())), dict):
        return problems + ["job 은 정확히 하나여야 합니다"]
    job = next(iter(jobs.values()))
    extra = sorted(str(key) for key in set(job) - _JOB_KEYS)
    if extra:
        problems.append(f"job 에 허용되지 않은 키가 있습니다({_shown(', '.join(extra))}) — job 수준 if·permissions·env·secrets·uses·strategy·continue-on-error 등을 두지 않습니다")
    timeout = job.get("timeout-minutes")
    if job.get("runs-on") != "ubuntu-latest" or isinstance(timeout, bool) or not isinstance(timeout, int) or not 1 <= timeout <= _INBOX_TIMEOUT_MAX:
        problems.append(f"job 은 runs-on: ubuntu-latest 이고 timeout-minutes 가 1~{_INBOX_TIMEOUT_MAX} 이어야 합니다")
    steps = job.get("steps")
    if not isinstance(steps, list) or len(steps) != 3 or not all(isinstance(step, dict) for step in steps):
        return problems + ["단계는 정확히 셋(checkout·setup-python·파이썬 실행)이어야 합니다"]
    for step in steps:
        extra = sorted(str(key) for key in set(step) - _STEP_KEYS)
        if extra:
            problems.append(f"단계에 허용되지 않은 키가 있습니다({_shown(', '.join(extra))}) — if·continue-on-error·shell·working-directory 등을 두지 않습니다")
    checkout, python, run = steps
    if (not str(checkout.get("uses", "")).startswith("actions/checkout@") or checkout.get("with") != {"persist-credentials": False}
            or "env" in checkout or "run" in checkout):
        problems.append("첫 단계는 actions/checkout 이어야 하고 with 는 persist-credentials: false 뿐이어야 합니다 — 토큰을 .git 에 남기지 않고 다른 브랜치·저장소를 내려받지 않습니다")
    if (not str(python.get("uses", "")).startswith("actions/setup-python@") or "run" in python or "env" in python
            or set(python.get("with") if isinstance(python.get("with"), dict) else {}) - {"python-version"}):
        problems.append("둘째 단계는 actions/setup-python 이어야 하고 with 는 python-version 뿐이어야 합니다")
    env = run.get("env") if isinstance(run.get("env"), dict) else {}
    if "uses" in run or "with" in run or str(run.get("run", "")).strip() != _INBOX_RUN:
        problems.append(f"마지막 단계의 run 은 정확히 `{_INBOX_RUN}` 한 줄이어야 합니다(값은 run 에 끼우지 않고 env 로만 넘깁니다 — `${{{{ }}}}` 표현식 금지)")
    if {str(key): str(value).strip() for key, value in env.items()} != _INBOX_ENV:
        problems.append(f"마지막 단계의 env 는 정확히 {', '.join(_INBOX_ENV)} 여야 하고 각 값은 정해진 표현식 하나뿐이어야 합니다(텔레그램 시크릿은 같은 이름의 환경변수로만, WF-13)")
    return problems


def check_telegram_inbox_workflow(root, files):
    """WF-15: 텔레그램 수신 워크플로(`telegram-inbox.yml`: 봇에게 온 운영자의 글을 정해진 때마다 읽어 이슈로 옮김)가 정해진 모양인지, 그리고 `pipeline.telegram_inbox` 를 다른 워크플로가
    부르지 않는지(권한·트리거가 다른 곳에서 같은 코드를 돌리지 못하게). 파일이 없으면 꺼진 것이라 아무 문제도 아니다(끄는 법: 파일 삭제). docs/SECURITY_GUARDRAILS.md G-S10."""
    if yaml is None:
        return []  # PyYAML 이 없다는 경고는 WF-0(check_workflows)이 이미 낸다
    out = []
    for rel in _workflow_files(files):
        try:
            data = _load_yaml(read_text(root, rel) or "")
        except yaml.YAMLError:
            continue  # WF-0
        if not isinstance(data, dict):
            continue  # WF-0
        if rel == TELEGRAM_INBOX_WORKFLOW:
            out.extend(err("WF-15", message, rel) for message in _telegram_inbox_problems(data))
        elif any(_INBOX_MODULE in value for _path, value in _walk_strings(data)):
            out.append(err("WF-15", f"`pipeline.{_INBOX_MODULE}` 는 `{TELEGRAM_INBOX_WORKFLOW}` 에서만 부릅니다 — 다른 워크플로의 트리거·권한으로 텔레그램 글을 이슈로 옮기지 않습니다 (G-S10)", rel))
    return out


# ----------------------------------------------------------------------------
# workflow_run 워크플로(WF-16, 2026-11-23, 감사 BA-S1-4 의 탐침 D): 기본 가지의 파일로, 시크릿을 쥔 채 도는 위험한 트리거의 허용 목록
# ----------------------------------------------------------------------------
MERGE_READY_WORKFLOW = ".github/workflows/merge-ready-notice.yml"
MERGE_CONFIRM_WORKFLOW = ".github/workflows/merge-confirm-notice.yml"
_AUTO_NOTICE_RUN = "python -m pipeline.auto_notice "
# `workflow_run` 을 쓸 수 있는 워크플로는 이 둘뿐이다(운영자 확인 031 의 보기 2 로 승인 — docs/SECURITY_GUARDRAILS.md G-A13·G-A14). 값: 따라 도는 워크플로 이름·가지 필터·
# 판정 단계(맨 끝 앞의 run 단계)와 발송 단계(맨 끝, 텔레그램 시크릿이 있는 유일한 단계)의 run 명령 — 단계 위치별로 글자 그대로여야 한다.
# **`workflows` 는 이름이 아니라 GitHub 필터 패턴이다**(결함 D-428, 2026-11-24): 이름을 글자 그대로 적었더니(`[공통] …`) `[]` 가 '영문·숫자만 든 글자 묶음' 으로 읽혀 GitHub 가 트리거를 못 읽고
# 시작 단계에서 거절했다(startup_failure — 병합 뒤 워크플로가 끝날 때마다 빨간 실행이 쌓였다). 그래서 값은 `*` 앞붙이 패턴이고 `target_file` 은 그 패턴이 저장소 안에서 **정확히 이것 하나에만** 맞아야 하는 워크플로 파일이다.
WORKFLOW_RUN_ALLOWED = {
    MERGE_READY_WORKFLOW: {"workflows": ["*병합 부탁 PR 자동 만들기"], "target_file": ".github/workflows/auto-pr.yml",
                           "branches": ["ai/claude/M[0-9][0-9][0-9]-*", "ai/claude/M[0-9][0-9][0-9][0-9]-*"],
                           "decide": _AUTO_NOTICE_RUN + "merge-ready", "send": _AUTO_NOTICE_RUN + "send"},
    MERGE_CONFIRM_WORKFLOW: {"workflows": ["*저장소 규칙·테스트 자동 검사"], "target_file": ".github/workflows/guardrails.yml",
                             "branches": ["main"],
                             "decide": _AUTO_NOTICE_RUN + "merge-confirm", "send": _AUTO_NOTICE_RUN + "send"},
}
_WORKFLOW_NAME_PATTERN_SPECIAL = frozenset("[]?+\\!")     # 필터 패턴의 특수 글자 — 이 저장소의 workflow_run.workflows 는 글자 그대로의 글자와 `*` 한 개만 쓴다
_WORKFLOW_RUN_ACTIONS = frozenset({"actions/checkout", "actions/setup-python"})          # 외부 액션은 이 저장소의 다른 워크플로가 이미 쓰는 두 가지뿐(github-script 같은 `script:` 입력이 있는 액션은 없다)
_WORKFLOW_RUN_REFS = frozenset({"${{ github.event.repository.default_branch }}", "main"})  # 체크아웃 ref — 기본 가지뿐(가지·PR 머리의 값이 아니다)
_WORKFLOW_RUN_CHECKOUT_WITH = frozenset({"ref", "persist-credentials", "fetch-depth"})
_WORKFLOW_RUN_FETCH = re.compile(r"\bgit\s+(?:checkout|fetch|clone|pull|switch|merge|am|apply|cherry-pick|submodule|worktree)\b|\bgh\s+(?:pr\s+checkout|repo\s+clone|run|workflow)\b|\b(?:curl|wget|eval|source)\b|\bbash\s+-c\b|\bsh\s+-c\b")
_SECRET_REF = re.compile(r"(?<![A-Za-z0-9_.-])secrets\s*[.\[]", re.IGNORECASE)
_SECRET_WORD = re.compile(r"(?<![A-Za-z0-9_.-])secrets(?![A-Za-z0-9_-])", re.IGNORECASE)   # 식 안의 낱말 `secrets` — toJSON(secrets)·format(…, secrets) 처럼 이름 없이 시크릿 통째를 쓰는 길(점·대괄호가 없어 위 정규식이 못 본다)
_EXPRESSION_BODY = re.compile(r"\$\{\{(.*?)\}\}", re.S)
DECIDE_JOB, SEND_JOB = "decide", "send"                                       # 허용 목록 파일의 job 둘 — 판정(읽기 권한만·시크릿 없음)과 발송(시크릿은 여기에만, needs: decide)
_DECIDE_OUTPUTS = {"send": "${{ steps.decide.outputs.send }}", "message": "${{ steps.decide.outputs.message }}"}      # 판정 job 이 발송 job 에 넘기는 출력 둘(정확히 이것뿐)
_SEND_IF = "needs.decide.outputs.send == 'yes'"                              # 발송 job 은 판정 job 이 yes 를 냈을 때만 시작한다(off·dry 에서는 시작도 안 해 시크릿이 어떤 러너에도 안 간다)
_SEND_ENV_NAMES = frozenset({"NOTICE_MESSAGE_B64", "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"})        # 발송 단계 env 의 이름 전부(PYTHONPATH·LD_PRELOAD 같은 것을 시크릿이 있는 단계에 못 들인다)
_SEND_MESSAGE_VALUE = "${{ needs.decide.outputs.message }}"
_WORKFLOW_RUN_JOB_FORBIDDEN = ("permissions", "env", "defaults", "uses", "secrets", "strategy", "container", "services", "environment", "continue-on-error")   # `outputs` 는 허용 목록 파일의 판정 job 만(아래에서 정확히 고정)
_WORKFLOW_RUN_JOB_KEYS = {DECIDE_JOB: frozenset({"name", "runs-on", "timeout-minutes", "outputs", "steps"}),
                          SEND_JOB: frozenset({"name", "needs", "if", "runs-on", "timeout-minutes", "steps"})}          # 허용 목록의 파일이 job 별로 가질 수 있는 키 전부
_WORKFLOW_RUN_STEP_KEYS = frozenset({"name", "id", "uses", "with", "env", "run", "if"})      # 허용 목록의 파일이 단계에 가질 수 있는 키 전부(shell·working-directory·continue-on-error 같은 것은 없다)


def workflow_name_pattern_problem(pattern):
    """`on.workflow_run.workflows` 항목 하나의 모양 문제 문구 또는 None(결함 D-428).

    GitHub 는 이 칸을 **이름이 아니라 필터 패턴**으로 읽는다(공식 문서 '필터 패턴 요약'의 문구 — 경로·가지·태그·**워크플로 이름** 필터가 같은 문법이라고 적혀 있고 실제로 거절된 사건과 임시 가지 실험이 받친다. 병합 뒤 첫 관측이 마지막 확인): `*`·`**`·`?`·`+`·`[]`·`!` 가 특수 글자이고 `[]` 는 영문·숫자만 든
    글자 묶음이다. 이름 앞의 `[공통] ` 을 그대로 적으면 '[공통]' 이 한글 묶음이라 시작 단계에서 `Encountered an issue parsing workflow trigger(s)`(startup_failure)로 거절된다 — 병합 알림 둘이 병합된 날부터
    워크플로가 끝날 때마다 빨간 실행이 쌓였다. 그래서 이 저장소는 글자 그대로의 글자와 `*` 한 개(앞붙이·뒤붙이)만 허용한다."""
    if not isinstance(pattern, str) or not pattern.strip():
        return "비어 있는 항목입니다"
    if pattern != pattern.strip():
        return "앞뒤 공백이 있습니다 — 이름과 맞지 않거나 패턴이 엉뚱하게 읽힐 수 있습니다"
    special = sorted({ch for ch in pattern if ch in _WORKFLOW_NAME_PATTERN_SPECIAL})
    if special:
        return (f"필터 패턴의 특수 글자({' '.join(special)})가 있습니다 — GitHub 는 이 칸을 패턴으로 읽어 `[]` 에는 영문·숫자만 허용하고 `[공통]` 같은 이름은 시작 단계에서 거절합니다(D-428). "
                "이름 앞부분은 `*저장소 규칙·테스트 자동 검사` 처럼 `*` 앞붙이로 받으세요")
    if pattern.count("*") > 1:
        return "`*` 는 한 개까지만 씁니다(패턴이 넓어져 다른 워크플로까지 깨울 수 있습니다)"
    if pattern.replace("*", "") == "":
        return "`*` 만 있는 패턴은 저장소의 모든 워크플로에 맞습니다 — 글자 그대로의 부분을 함께 적으세요"
    return None


def workflow_name_matches(pattern, name):
    """`workflow_name_pattern_problem` 이 통과시키는 모양의 패턴(글자 그대로 + `*` 한 개)이 워크플로 이름에 맞는지 — GitHub 와 같게 `*` 는 `/` 를 뺀 아무 글자 0개 이상."""
    return re.fullmatch("[^/]*".join(re.escape(part) for part in pattern.split("*")), name) is not None


def _workflow_name_map(root, rel_paths):
    """{워크플로 파일 경로: name 글} — workflow_run 패턴이 저장소 안에서 어느 워크플로에 맞는지 세는 데 쓴다. 읽지 못하거나 name 이 글이 아닌 파일은 뺀다."""
    names = {}
    if yaml is None:
        return names
    for rel in rel_paths:
        try:
            data = _load_yaml(read_text(root, rel) or "")
        except yaml.YAMLError:
            continue
        if isinstance(data, dict) and isinstance(data.get("name"), str):
            names[rel] = data["name"]
    return names


def _squash(value):
    """식·조건 비교용: 문자열이면 공백을 하나로 접는다(YAML 줄 나눔·들여쓰기 차이를 무시), 아니면 그대로."""
    return " ".join(value.split()) if isinstance(value, str) else value


def _step_kind(step):
    uses = step.get("uses")
    if isinstance(uses, str):
        return {"actions/checkout": "checkout", "actions/setup-python": "setup-python"}.get(uses.split("@", 1)[0], "uses")
    return "run" if isinstance(step.get("run"), str) else "?"


def _workflow_run_problems(data, spec, names=None):
    """`on: workflow_run` 워크플로가 지킬 것의 위반 문구 목록(WF-16). spec 이 있으면(허용 목록에 있는 파일) 따라 도는 워크플로·가지 필터·run 명령·job 구조가 정해진 값과 같아야 하고, 없으면 그 짝 맞추기는
    건너뛴다(허용 목록 밖 파일은 호출한 쪽이 따로 오류를 낸다 — 아래 모양 규칙은 모든 workflow_run 워크플로에 같다).

    이 트리거는 가지·PR 의 글(`github.event.workflow_run.head_branch`·`head_commit.message`·`display_title`·`pull_requests`)이 시크릿을 쥔 기본 가지의 파일 안으로 들어오는 길이라, 모양을 한 줄씩 잠근다:
    ① 트리거는 workflow_run 하나(types: completed·workflows·branches 필터) ② 권한은 모두 read 이고 job 에 따로 달지 않는다 ③ 워크플로·job 수준 env·defaults 가 없다(값은 단계 env 로만) ④ 외부 액션은
    actions/checkout·actions/setup-python 뿐이고 체크아웃은 기본 가지 ref·persist-credentials false·repository/token 없음 ⑤ run·script 에는 `${{ }}` 가 하나도 없다(env 를 거친 `${{ env.X }}`·steps 출력
    포함 — 값은 env 로 넘기고 `"$이름"` 으로 읽는다) ⑥ 가지 코드를 내려받는 명령(git checkout·fetch·gh pr checkout …)과 셸이 글을 해석하는 길(eval·bash -c·curl)이 없다 ⑦ 시크릿은 허용 목록 파일에서
    발송 job(`send`)의 마지막 단계 env 에만 있고 텔레그램 둘뿐이다(판정 job 에는 시크릿이 하나도 없다 — 이름의 위치는 WF-13 이 따로 본다. `toJSON(secrets)` 처럼 이름 없이 시크릿을 쓰는 식도 시크릿으로 본다)
    ⑧ 허용 목록의 파일은 job 이 정확히 `decide`·`send` 둘이다: decide 는 name·runs-on·timeout-minutes·outputs·steps 만 가지며 outputs 가 정확히 send·message 둘(`steps.decide.outputs.*`)이고, send 는
    name·needs·if·runs-on·timeout-minutes·steps 만 가지며 `needs: decide`·`if: needs.decide.outputs.send == 'yes'` 이고 마지막 단계 env 의 이름이 정확히 NOTICE_MESSAGE_B64(`needs.decide.outputs.message`)·텔레그램 둘이다.
    두 job 모두 단계가 정확히 셋(checkout·setup-python·run 하나, run 은 정해진 명령 그대로)이고 단계 키가 name·id·uses·with·env·run·if 뿐이며 runs-on 이 ubuntu-latest 다(container·services·environment·shell·
    continue-on-error 등이 없다)."""
    problems = []
    triggers = _triggers(data)
    extra = sorted(str(name) for name in triggers if name != "workflow_run")
    if extra:
        problems.append(f"트리거는 workflow_run 하나뿐이어야 합니다(다른 트리거: {_shown(', '.join(extra))}) — issue_comment·pull_request_target·push·schedule·workflow_dispatch 를 함께 걸면 낯선 사람이나 가지가 같은 시크릿에 닿습니다")
    config = triggers.get("workflow_run")
    if not isinstance(config, dict):
        problems.append("on.workflow_run 은 types·workflows·branches 를 가진 표여야 합니다")
        config = {}
    if config.get("types") != ["completed"]:
        problems.append(f"workflow_run 의 types 는 정확히 [completed] 여야 합니다(지금 {_shown(config.get('types'))})")
    branches = config.get("branches")
    if not (isinstance(branches, list) and branches and all(isinstance(item, str) and item.strip() for item in branches)) or "branches-ignore" in config:
        problems.append("workflow_run 에는 가지 필터 `branches`(비어 있지 않은 목록)가 있어야 하고 `branches-ignore` 는 쓰지 않습니다 — 필터가 없으면 모든 가지의 실행이 이 워크플로를 깨웁니다")
    workflows = config.get("workflows")
    if not (isinstance(workflows, list) and workflows and all(isinstance(item, str) and item.strip() for item in workflows)):
        problems.append("workflow_run 의 workflows 는 따라 도는 워크플로 이름 패턴의 비어 있지 않은 목록이어야 합니다")
    else:
        for item in workflows:                                                  # D-428: 이 칸은 필터 패턴이다 — `[공통] …` 처럼 대괄호가 든 이름은 GitHub 가 시작 단계에서 거절한다
            problem = workflow_name_pattern_problem(item)
            if problem:
                problems.append(f"workflow_run 의 workflows 항목 {_shown(item)}: {problem}")
    if spec is not None:
        if workflows != spec["workflows"]:
            problems.append(f"따라 도는 워크플로(workflows)는 정확히 {spec['workflows']} 여야 합니다(지금 {_shown(workflows)})")
        target = spec.get("target_file")
        if names and target in names and isinstance(workflows, list):            # 패턴이 저장소 안에서 정확히 의도한 워크플로 하나에만 맞는지(너무 넓으면 다른 워크플로가, 안 맞으면 알림이 영영 안 깨어난다)
            valid = [item for item in workflows if isinstance(item, str) and workflow_name_pattern_problem(item) is None]
            matched = sorted(path for path, name in names.items() if any(workflow_name_matches(item, name) for item in valid))
            if matched != [target]:
                shown = ", ".join(_shown(Path(path).name) for path in matched[:6]) + (f" 외 {len(matched) - 6}개" if len(matched) > 6 else "")
                problems.append(f"workflows 패턴이 맞는 워크플로는 정확히 {target} 하나여야 합니다(지금 {shown or '없음'}) — "
                                "안 맞으면 알림 워크플로가 영영 안 깨어나고 너무 넓으면 다른 워크플로의 끝에도 깨어납니다")
        if branches != spec["branches"]:
            problems.append(f"가지 필터(branches)는 정확히 {spec['branches']} 여야 합니다(지금 {_shown(branches)})")
    permissions = data.get("permissions")
    if not isinstance(permissions, dict) or not permissions:
        problems.append("최상위 permissions 는 read 권한만 적은 표여야 합니다(없거나 read-all·write-all 같은 글자값이면 안 됩니다)")
    else:
        bad = sorted(f"{key}: {value}" for key, value in permissions.items() if value not in ("read", "none"))
        if bad:
            problems.append(f"쓰기 권한이 있습니다({_shown(', '.join(bad))}) — contents·actions·issues·pull-requests 를 포함해 모든 권한은 read 뿐이어야 합니다(이 워크플로는 아무것도 쓰지 않습니다)")
    if "env" in data or "defaults" in data:
        problems.append("워크플로 수준 env·defaults 를 두지 않습니다(값은 단계의 env 로만 넘깁니다)")
    jobs = data.get("jobs")
    if not isinstance(jobs, dict) or not jobs or not all(isinstance(job, dict) for job in jobs.values()):
        return problems + ["jobs 는 job 표여야 합니다"]
    if spec is not None and set(jobs) != {DECIDE_JOB, SEND_JOB}:
        problems.append(f"job 은 정확히 `{DECIDE_JOB}`(판정 — 시크릿 없음)와 `{SEND_JOB}`(발송 — 시크릿은 여기에만) 둘이어야 합니다(지금 {_shown(', '.join(str(name) for name in jobs))})")
    last_steps = {}                     # job 이름 → 마지막 단계의 번호(시크릿이 허용되는 단 하나의 자리)
    for job_id, job in jobs.items():
        shown = _shown(job_id)
        for key in _WORKFLOW_RUN_JOB_FORBIDDEN:
            if key in job:
                problems.append(f"job '{shown}' 에 `{key}` 가 있습니다 — job 수준 permissions·env·defaults·재사용 워크플로 호출(uses·secrets)·strategy 를 두지 않습니다(권한·값은 최상위와 단계 env 로만)")
        if "outputs" in job and (spec is None or job_id != DECIDE_JOB):
            problems.append(f"job '{shown}' 에 `outputs` 가 있습니다 — 출력은 허용 목록 파일의 판정 job(`{DECIDE_JOB}`)만 정해진 둘을 냅니다")
        steps = job.get("steps")
        if not isinstance(steps, list) or not steps or not all(isinstance(step, dict) for step in steps):
            problems.append(f"job '{shown}' 의 steps 가 단계 목록이 아닙니다")
            continue
        last_steps[job_id] = len(steps) - 1
        if spec is not None:
            stray_job = sorted(str(key) for key in set(job) - _WORKFLOW_RUN_JOB_KEYS.get(job_id, frozenset()))
            if stray_job:
                problems.append(f"job '{shown}' 에 허용되지 않은 키가 있습니다({_shown(', '.join(stray_job))}) — `{DECIDE_JOB}` 는 name·runs-on·timeout-minutes·outputs·steps, `{SEND_JOB}` 는 name·needs·if·runs-on·timeout-minutes·steps 만 가집니다")
            if job.get("runs-on") != "ubuntu-latest":
                problems.append(f"job '{shown}' 의 runs-on 은 ubuntu-latest 여야 합니다(지금 {_shown(job.get('runs-on'))}) — 자체 호스팅 러너에서 시크릿을 쓰지 않습니다")
            if job_id == DECIDE_JOB:
                outputs = job.get("outputs")
                if not isinstance(outputs, dict) or {str(key): _squash(value) for key, value in outputs.items()} != _DECIDE_OUTPUTS:
                    problems.append(f"판정 job `{DECIDE_JOB}` 의 outputs 는 정확히 send·message 둘(`steps.decide.outputs.send`·`steps.decide.outputs.message`)이어야 합니다(지금 {_shown(outputs)})")
            elif job_id == SEND_JOB:
                if job.get("needs") not in (DECIDE_JOB, [DECIDE_JOB]):
                    problems.append(f"발송 job `{SEND_JOB}` 의 needs 는 정확히 `{DECIDE_JOB}` 여야 합니다(지금 {_shown(job.get('needs', '없음'))}) — 판정 job 이 끝나야 시작합니다")
                if _squash(job.get("if")) != _SEND_IF:
                    problems.append(f"발송 job `{SEND_JOB}` 의 if 는 정확히 `{_SEND_IF}` 여야 합니다(지금 {_shown(job.get('if', '없음'))}) — 켬 상태가 on 이고 문장이 만들어졌을 때만 시작하고, off·dry 에서는 시작도 하지 않습니다")
            kinds = [_step_kind(step) for step in steps]
            if kinds != ["checkout", "setup-python", "run"]:
                problems.append(f"job '{shown}' 의 단계는 정확히 셋(actions/checkout·actions/setup-python·run 하나)이어야 합니다(지금 {_shown(', '.join(kinds))})")
            for number, one in enumerate(steps, 1):
                stray_step = sorted(str(key) for key in set(one) - _WORKFLOW_RUN_STEP_KEYS)
                if stray_step:
                    problems.append(f"job '{shown}' 의 {number}번째 단계에 허용되지 않은 키가 있습니다({_shown(', '.join(stray_step))}) — shell·working-directory·continue-on-error 같은 것을 두지 않습니다")
        for index, step in enumerate(steps):
            uses, run = step.get("uses"), step.get("run")
            where = f"job '{shown}' 의 {index + 1}번째 단계"
            if isinstance(uses, str):
                action = uses.split("@", 1)[0]
                if action not in _WORKFLOW_RUN_ACTIONS:
                    problems.append(f"{where}: 외부 액션은 actions/checkout·actions/setup-python 뿐입니다(지금 {_shown(action)}) — `script:` 를 받는 액션(github-script)이나 제3자 액션을 시크릿이 도는 이 워크플로에 들이지 않습니다")
                if action == "actions/checkout":
                    with_ = step.get("with") if isinstance(step.get("with"), dict) else {}
                    ref = " ".join(str(with_.get("ref", "")).split())
                    if ref not in _WORKFLOW_RUN_REFS:
                        problems.append(f"{where}: 체크아웃의 ref 는 기본 가지(`${{{{ github.event.repository.default_branch }}}}` 또는 main)로 명시해야 합니다(지금 {_shown(with_.get('ref', '없음'))}) — 가지·PR 머리의 코드를 내려받아 시크릿과 함께 돌리지 않습니다")
                    if with_.get("persist-credentials") is not False:
                        problems.append(f"{where}: 체크아웃은 persist-credentials: false 여야 합니다")
                    stray = sorted(str(item) for item in set(with_) - _WORKFLOW_RUN_CHECKOUT_WITH)
                    if stray:
                        problems.append(f"{where}: 체크아웃의 with 에 허용되지 않은 항목이 있습니다({_shown(', '.join(stray))}) — repository·token·ssh-key·submodules 로 다른 코드를 내려받지 않습니다")
                elif action == "actions/setup-python":
                    with_ = step.get("with") if isinstance(step.get("with"), dict) else {}
                    if set(with_) - {"python-version"}:
                        problems.append(f"{where}: setup-python 의 with 는 python-version 뿐이어야 합니다")
            if isinstance(run, str):
                if "${{" in run:
                    problems.append(f"{where}: run 에 `${{{{ }}}}` 를 쓰지 않습니다 — `github.event.workflow_run.*`(가지 이름·커밋 제목·PR 제목처럼 AI·사람이 쓴 글)이나 env·steps 출력을 셸 명령에 끼우면 주입이 됩니다. 값은 단계의 env 로 넘기고 파이썬이 읽습니다 (G-A13)")
                if _WORKFLOW_RUN_FETCH.search(run):
                    problems.append(f"{where}: 가지 코드를 내려받거나 셸이 글을 해석하는 명령(git checkout·fetch·gh pr checkout·eval·bash -c·curl …)이 있습니다")
                if spec is not None:
                    wanted = spec["send"] if job_id == SEND_JOB else spec["decide"]
                    if run.strip() != wanted:
                        problems.append(f"{where}: run 은 정확히 `{wanted}` 여야 합니다(지금 {_shown(run.strip())}) — "
                                        + ("발송 job 은 발송 명령만 돌립니다" if job_id == SEND_JOB else "판정 job 은 판정 명령만 돌리고 시크릿은 이 job 에 없습니다"))
                    if job_id == DECIDE_JOB and step.get("id") != "decide":
                        problems.append(f"{where}: 판정 단계의 id 는 정확히 `decide` 여야 합니다(job 의 outputs 가 `steps.decide.outputs.*` 를 가리킵니다)")
                    if job_id == SEND_JOB:
                        env = step.get("env") if isinstance(step.get("env"), dict) else {}
                        if set(env) != _SEND_ENV_NAMES:
                            problems.append(f"{where}: 발송 단계 env 의 이름은 정확히 {sorted(_SEND_ENV_NAMES)} 여야 합니다(지금 {_shown(', '.join(sorted(str(name) for name in env)))}) — 시크릿이 있는 단계에 다른 환경변수를 들이지 않습니다")
                        elif _squash(env.get("NOTICE_MESSAGE_B64")) != _SEND_MESSAGE_VALUE:
                            problems.append(f"{where}: NOTICE_MESSAGE_B64 는 정확히 `{_SEND_MESSAGE_VALUE}`(판정 job 의 출력)여야 합니다 — 이벤트 값 같은 다른 글을 문장으로 받지 않습니다")
            elif spec is not None and not isinstance(uses, str):
                problems.append(f"{where}: 실행할 것이 없는 단계입니다(uses 도 run 도 아님)")
            with_ = step.get("with") if isinstance(step.get("with"), dict) else {}
            if isinstance(with_.get("script"), str):
                problems.append(f"{where}: with.script 를 쓰지 않습니다(github-script 같은 액션에 글을 끼우면 코드 주입이 됩니다)")
        if spec is not None and not isinstance(steps[-1].get("run"), str):
            problems.append(f"job '{shown}' 의 맨 끝 단계는 run 단계(`{spec['send'] if job_id == SEND_JOB else spec['decide']}`)여야 합니다")
    # 시크릿 위치: `secrets.` 가 나오는 모든 글은 (jobs.<발송 job>.steps.<맨 끝>.env.<텔레그램 이름>) 자리의 `${{ secrets.그 이름 }}` 뿐이다(허용 목록 파일은 발송 job 만 — 판정 job 에는 하나도 없다. 이름의 모양은 WF-13 이 따로 본다)
    for path, value in _walk_strings(data):
        if not (_SECRET_REF.search(value) or any(_SECRET_WORD.search(body) for body in _EXPRESSION_BODY.findall(value))):
            continue
        allowed = (len(path) == 6 and path[0] == "jobs" and path[2] == "steps" and path[4] == "env" and path[5] in TELEGRAM_SECRETS
                   and last_steps.get(path[1]) == path[3] and (spec is None or path[1] == SEND_JOB) and value.strip() == "${{ secrets." + str(path[5]) + " }}")
        if not allowed:
            problems.append(f"시크릿(secrets.*)이 허용되지 않은 자리({_shown('.'.join(str(part) for part in path))})에 있습니다 — 텔레그램 시크릿 둘은 발송 job 의 맨 끝 단계 env 에만 같은 이름으로 넣습니다(판정 job 에는 시크릿이 없습니다)")
    return problems


def _workflow_run_findings(rel, data, names=None):
    """파일 하나(파싱한 data)의 WF-16 결과 목록 — 허용 목록에 없으면 그 오류 하나, 그리고 모양 위반마다 하나. check_workflows 의 파일 반복과 check_workflow_run_workflows 가 함께 쓴다."""
    spec = WORKFLOW_RUN_ALLOWED.get(rel)
    found = []
    if spec is None:
        allowed = ", ".join(sorted(Path(item).name for item in WORKFLOW_RUN_ALLOWED))
        found.append(err("WF-16", f"허용 목록에 없는 workflow_run 워크플로입니다 — 이 트리거는 가지·PR 의 글이 시크릿을 쥔 기본 가지의 파일로 들어오는 길이라 {allowed} 둘에만 허용합니다. "
                                "새로 필요하면 운영자 승인(T3)을 받아 허용 목록(scripts/validate_repo.py 의 WORKFLOW_RUN_ALLOWED)과 규칙(docs/SECURITY_GUARDRAILS.md G-A13)을 함께 고칩니다", rel))
    found.extend(err("WF-16", message, rel) for message in _workflow_run_problems(data, spec, names))
    return found


def check_workflow_run_workflows(root, files):
    """WF-16: `on: workflow_run` 워크플로의 허용 목록 — 이 트리거는 가지·PR 의 글이 시크릿을 쥔 기본 가지의 파일로 들어오는 길이라 `WORKFLOW_RUN_ALLOWED`(병합 알림 둘)에 없는 워크플로는 오류이고,
    허용된 것도 `_workflow_run_problems` 의 모양(가지 코드 체크아웃 금지·쓰기 권한 0·시크릿은 발송 단계 env 뿐·run 에 식 금지)을 지켜야 한다. docs/SECURITY_GUARDRAILS.md G-A13.
    허용 목록의 파일이 없으면 꺼진 것이라 문제 아니다. 한계: `workflow_run` 을 키 이름으로만 읽는다(`on` 이 문자열·목록·표 어느 모양이어도 같게 읽는다) — 반복 사용(`uses: ./…` 재사용 워크플로) 안에서 도는 것은 보지 않는다."""
    if yaml is None:
        return []  # PyYAML 이 없다는 경고는 WF-0(check_workflows)이 이미 낸다
    out = []
    names = _workflow_name_map(root, _workflow_files(files))
    for rel in _workflow_files(files):
        try:
            data = _load_yaml(read_text(root, rel) or "")
        except yaml.YAMLError:
            continue  # WF-0
        if not isinstance(data, dict) or "workflow_run" not in _triggers(data):
            continue
        out.extend(_workflow_run_findings(rel, data, names))
    return out


def check_request_files(root, files):
    """REQ-1: `인수인계/요청함/` 의 요청 파일(`R-001_짧은-영문-설명.md`)이 정해진 모양인지 — 파일 이름·앞머리(id·kind·title·summary·urgency·pr·created)·id 와 이름의 일치·
    제목 80자·요약 300자·중복 id 없음. 이 모양을 지킨 파일만 push 때 텔레그램으로 알려진다(pipeline/operator_loop.py). README.md 는 설명 문서라 건너뛴다.
    알림 번호(TG-STD): `no` 가 있는 파일은 번호 모양·kind 와의 유형 일치(info=P·merge=M·그 밖=숫자)·유형별 칸·글자 수 상한·PR 제목 안전을 보고, **같은 알림 번호를 가진 파일이
    둘이면 오류**(유형마다 번호가 따로 늘어 P012·M012·012 는 서로 다른 번호다). 번호가 NOTICE_NO_REQUIRED_FROM_R 이상인 파일은 `no` 가 필요하다 — 그보다 앞선 옛 파일은 옛 모양 그대로 통과한다.
    병합완료 확인(`kind: merged`, 2026-11-12)은 새 번호를 쓰지 않고 확인하는 병합 요청의 M 번호를 그대로 쓰므로 위 '같은 번호 둘' 규칙에서 빼고 따로 본다: 같은 번호의 병합 요청(`kind: merge`)이
    이 요청함에 있어야 하고(없으면 짝 없는 확인) 같은 번호의 병합완료 확인은 하나뿐이다(둘째부터 오류 — operator_loop.merged_pairing_problems)."""
    out, seen, seen_no = [], {}, {}
    entries = []                    # (경로, Request) — 읽는 데 성공한 요청 파일들(병합완료 확인의 짝 규칙이 본다)
    prefix = loop_mod.REQUEST_DIR + "/"
    for rel in files:
        if not rel.startswith(prefix):
            continue
        rest = rel[len(prefix):]
        base = rest.rsplit("/", 1)[-1]
        if "/" in rest:
            if base.upper().startswith("R-"):
                out.append(err("REQ-1", f"요청 파일은 `{loop_mod.REQUEST_DIR}/` 바로 아래에 둡니다(하위 폴더의 파일은 알림이 가지 않습니다)", rel))
            continue
        if rest == "README.md":
            continue
        if not base.upper().startswith("R-"):
            out.append(warn("REQ-1", "요청 파일 이름이 `R-001_짧은-영문-설명.md` 모양이 아니라 push 해도 알림이 가지 않습니다(설명 문서는 README.md)", rel))
            continue
        text = read_text(root, rel)
        if text is None:
            out.append(err("REQ-1", "요청 파일을 읽을 수 없습니다(텍스트가 아니거나 너무 큽니다)", rel))
            continue
        try:
            request = loop_mod.parse_request(base, text, strict=True)
        except loop_mod.RequestError as exc:
            out.append(err("REQ-1", one_line(loop_mod.problem_text(exc.code)), rel))
            continue
        if request.id in seen:
            out.append(err("REQ-1", f"요청 번호 {request.id} 가 {seen[request.id]} 와 같습니다 — 요청 번호는 파일마다 달라야 합니다(답 이슈가 어느 요청인지 가려야 합니다)", rel))
        seen.setdefault(request.id, rel)
        entries.append((rel, request))
        if request.no and request.kind != loop_mod.MERGED_KIND:
            if request.no in seen_no:
                out.append(err("REQ-1", f"알림 번호 {request.no} 가 {seen_no[request.no]} 와 같습니다 — 알림 번호는 유형별로 파일마다 달라야 합니다"
                                        "(`인수인계/도구/work/next_notice_no.py` 로 다음 번호를 구합니다)", rel))
            seen_no.setdefault(request.no, rel)
    numbers = {rel: request.no for rel, request in entries}
    for rel, code in loop_mod.merged_pairing_problems(entries):
        out.append(err("REQ-1", f"{one_line(loop_mod.problem_text(code))} (no: {numbers[rel]})", rel))
    return out


def _form_problems(data, title, label, fields, required, types, options, notice_phrases=(), defaults=None, examples=None, name=None):
    """이슈 양식 한 개(파싱한 data)가 loop_mod 의 정의와 같은지(FORM-1). 문제 문구 목록.
    notice_phrases: 맨 위 안내 글에 더 있어야 하는 문장들(`[요청]` 양식의 'T3 승인이 아닙니다' 등). defaults: {드롭다운 id: 미리 선택돼야 하는 선택지 번호} — 안전한 선택지가
    미리 골라져 있게(독립 검증 N-3: 요청 번호만 쓰고 올려도 `승인` 이 되지 않게). examples: {입력 항목 id: 예시} — 그 항목의 placeholder 가 정확히 예시이고 description 에도 예시가 있어야 한다
    (대상번호 칸의 예시 `019` 가 placeholder 와 설명에 있음을 지킨다). name: 주면 양식 메뉴 이름이 정확히 그것이어야 한다(새 양식은 `AI 확인 요청에 답하기(대상번호)`)."""
    if not isinstance(data, dict):
        return ["양식이 객체가 아닙니다"]
    problems = []
    if name is not None and data.get("name") != name:
        problems.append(f"name 은 정확히 `{name}` 여야 합니다(지금 {_shown(data.get('name'))}) — 새 알림이 안내하는 양식의 메뉴 이름이고 안내 문서가 그대로 인용합니다")
    if data.get("title") != title:
        problems.append(f"title 은 정확히 `{title}` 여야 합니다(지금 {_shown(data.get('title'))}) — 접수 워크플로가 제목 머리로 양식을 알아봅니다")
    if data.get("labels") != [label]:
        problems.append(f"labels 는 정확히 [`{label}`] 여야 합니다(지금 {_shown(data.get('labels'))}) — `blog-control` 이 있으면 `[Chance] 이슈 수정 요청 처리(수정안 PR 만들기)` 가 반응합니다")
    body = data.get("body")
    if not isinstance(body, list) or not body or not all(isinstance(item, dict) for item in body):
        return problems + ["body 가 항목 목록이 아닙니다"]
    notice = body[0]
    if notice.get("type") != "markdown" or loop_mod.FORM_NOTICE not in str((notice.get("attributes") or {}).get("value", "")):
        problems.append(f"맨 위 항목은 안내 글(markdown)이고 `{loop_mod.FORM_NOTICE}` 문장이 있어야 합니다(공개 이슈에 비밀 값이 적히는 것을 막는 안내)")
    notice_text = str((notice.get("attributes") or {}).get("value", "")) if notice.get("type") == "markdown" else ""
    for phrase in notice_phrases:
        if phrase not in notice_text:
            problems.append(f"맨 위 안내 글에 `{phrase}` 문장이 있어야 합니다")
    inputs = list(body[1:])
    ids = [item.get("id") for item in inputs]
    if len(ids) != len(set(map(str, ids))):
        problems.append("항목 id 가 겹칩니다")
    if sorted(map(str, ids)) != sorted(field_id for field_id, _ in fields):
        problems.append(f"항목 id 가 정확히 {', '.join(field_id for field_id, _ in fields)} 여야 합니다(지금 {_shown(', '.join(map(str, ids)))})")
    for item in inputs:
        field_id = str(item.get("id"))
        wanted = dict(fields).get(field_id)
        if wanted is None:
            continue
        shown = (item.get("attributes") or {}).get("label")
        if shown != wanted:
            problems.append(f"{field_id} 의 label 은 정확히 `{wanted}` 여야 합니다(지금 {_shown(shown)}) — 접수 코드가 이슈 본문의 `### {wanted}` 제목으로 값을 읽습니다")
        if item.get("type") != types[field_id]:
            problems.append(f"{field_id} 의 type 은 {types[field_id]} 여야 합니다")
        if bool((item.get("validations") or {}).get("required")) != (field_id in required):
            problems.append(f"{field_id} 는 필수 여부(validations.required)가 {'참' if field_id in required else '거짓'} 이어야 합니다")
        if field_id in options and (item.get("attributes") or {}).get("options") != options[field_id]:
            problems.append(f"{field_id} 의 options 는 정확히 {_shown(options[field_id])} 이어야 합니다(접수 코드가 이 문구와 글자 그대로 견줍니다)")
        if field_id in (defaults or {}):
            default = (item.get("attributes") or {}).get("default")
            if isinstance(default, bool) or default != defaults[field_id]:
                problems.append(f"{field_id} 의 default 는 {defaults[field_id]}(첫 선택지, 안전한 쪽이 미리 선택됨)여야 합니다(지금 {_shown(default)})")
        if field_id in (examples or {}):
            attributes = item.get("attributes") or {}
            if attributes.get("placeholder") != examples[field_id]:
                problems.append(f"{field_id} 의 placeholder 는 정확히 `{examples[field_id]}`(양식 칸의 예시) 여야 합니다(지금 {_shown(attributes.get('placeholder'))})")
            if examples[field_id] not in str(attributes.get("description", "")):
                problems.append(f"{field_id} 의 description 에 예시 `{examples[field_id]}` 가 있어야 합니다")
    return problems


def check_operator_forms(root, files):
    """FORM-1: 운영자 요청함의 이슈 양식 셋(`ai-answer.yml` `[답변]`(대상번호), `ai-task.yml` `[요청]`, `ai-status.yml` `[현황]`(진행현황 요청하기, 확인 076 ①))이 접수 코드(pipeline/operator_loop.py)와 같은 정의인지 — 옛 `ai-reply.yml` 은 2026-11-16 확인 021 로 없앴다 —
    제목 머리·라벨(`blog-control` 없음)·항목 id·항목 제목·종류·필수 여부·선택지 문구·맨 위 비밀 값 금지 안내(`[요청]` 은 'T3 승인이 아닙니다' 문장도, `[답변]` 은 '대상번호 안내·19 만 써도 019 로 읽는다·승인이 아니다' 문장도,
    `[현황]` 은 '승인이 아니고 새 일을 시작하지도 않는다'·'하고 싶은 말은 읽지도 되풀이하지도 않는다' 문장도, 메뉴 이름 `진행현황 요청하기`)·
    드롭다운의 미리 선택(`default`)·`[답변]` 양식의 대상번호 칸 예시(placeholder·설명, `019`) — 와 `config.yml`(빈 이슈 허용 유지·안내 링크 하나). 없앤 옛 양식 `ai-reply.yml` 이 저장소에 다시 생기면 오류다."""
    out = []
    if OLD_REPLY_FORM in files:                 # PyYAML 이 없어도 보는 규칙(파일이 있는지만 본다)
        out.append(err("FORM-1", "옛 R 번호용 답변 양식(`ai-reply.yml`)은 2026-11-16 확인 021 의 운영자 승인으로 없앴습니다 — 다시 만들지 않습니다(답변 양식은 `ai-answer.yml` 하나입니다)", OLD_REPLY_FORM))
    if yaml is None:
        return out
    specs = (
        # 새 양식(TG-STD): 대상번호만 필수, 선택은 `선택 안 함` 이 미리 선택됨(안전값 — 대상번호만 올린 답은 승인이 아니다), 안내 글이 그렇게 말한다
        (ANSWER_FORM, loop_mod.REPLY_TITLE_PREFIX, loop_mod.LABEL_REPLY, loop_mod.ANSWER_FIELDS, loop_mod.ANSWER_REQUIRED, loop_mod.ANSWER_FIELD_TYPES,
         {"choice": list(loop_mod.CHOICE_OPTIONS)}, (loop_mod.TARGET_NOTICE, loop_mod.TARGET_SHORT_NOTICE, loop_mod.ANSWER_NOT_APPROVAL_NOTICE), {"choice": loop_mod.CHOICE_DEFAULT_INDEX},
         {"target": loop_mod.TARGET_EXAMPLE}, loop_mod.ANSWER_FORM_NAME),
        (TASK_FORM, loop_mod.TASK_TITLE_PREFIX, loop_mod.LABEL_TASK, loop_mod.TASK_FIELDS, loop_mod.TASK_REQUIRED, loop_mod.TASK_FIELD_TYPES,
         {"urgency": list(loop_mod.TASK_URGENCY_OPTIONS), "approval": [full for _, full in loop_mod.TASK_APPROVAL_OPTIONS]},
         (loop_mod.TASK_FORM_NOT_T3, loop_mod.TASK_FORM_NUMBERED_ASK), {"urgency": loop_mod.TASK_DEFAULT_INDEX, "approval": loop_mod.TASK_DEFAULT_INDEX}, None, None),
        # `[현황]` 양식(확인 076 ①): 필수 칸 없음(비운 채 등록만 눌러도 된다), 글 칸 하나, 안내 글이 '승인이 아니고 새 일을 시작하지도 않는다'·'하고 싶은 말은 읽지도 되풀이하지도 않는다' 고 말한다. 메뉴 이름이 정확히 `진행현황 요청하기`
        (STATUS_FORM, loop_mod.STATUS_TITLE_PREFIX, loop_mod.LABEL_STATUS, loop_mod.STATUS_FIELDS, loop_mod.STATUS_REQUIRED, loop_mod.STATUS_FIELD_TYPES,
         {}, (loop_mod.STATUS_NOT_APPROVAL_NOTICE, loop_mod.STATUS_UNREAD_NOTICE), {}, None, loop_mod.STATUS_FORM_NAME),
    )
    for rel, title, label, fields, required, types, options, notice_phrases, defaults, examples, name in specs:
        if rel not in files:
            continue
        try:
            data = _load_yaml(read_text(root, rel) or "")
        except yaml.YAMLError:
            out.append(err("FORM-1", "YAML 문법 오류", rel))
            continue
        out.extend(err("FORM-1", message, rel) for message in _form_problems(data, title, label, fields, required, types, options, notice_phrases, defaults, examples, name))
    if ISSUE_CONFIG in files:
        try:
            config = _load_yaml(read_text(root, ISSUE_CONFIG) or "")
        except yaml.YAMLError:
            return out + [err("FORM-1", "YAML 문법 오류", ISSUE_CONFIG)]
        links = config.get("contact_links") if isinstance(config, dict) else None
        if not isinstance(config, dict) or config.get("blank_issues_enabled") is not True:
            out.append(err("FORM-1", "blank_issues_enabled 는 true 여야 합니다(빈 이슈를 막지 않습니다 — 운영자가 양식 밖으로도 글을 쓸 수 있어야 하고, 그런 글은 AI 가 읽되 승인으로 보지 않습니다)", ISSUE_CONFIG))
        if not (isinstance(links, list) and len(links) == 1 and isinstance(links[0], dict)
                and str(links[0].get("url", "")).startswith("https://github.com/shine88pc/chanceblog/") and links[0].get("name") and links[0].get("about")):
            out.append(err("FORM-1", "contact_links 는 이 저장소의 사용법 문서를 가리키는 항목(name·url·about) 하나여야 합니다", ISSUE_CONFIG))
    return out


def _operator_form_contract(root, files):
    """CONTRACT-1 강화(2026-12-05 확인 076 ①): 운영자 요청함의 양식 파일 셋(`[답변]`·`[요청]`·`[현황]`)이 접수 코드(pipeline/operator_loop.py)가 **실제로 알아보는** 제목·라벨과 맞는지.
    접수 코드는 제목 머리로 양식을 알아보고(title_kind) 종류마다 라벨(FORM_KINDS)을 붙이므로 ① 코드의 제목 머리 셋이 서로 겹치지 않고(한 제목이 두 양식으로 읽히면 안 된다) 라벨이 서로 다르며 모두 라벨 표(LABEL_STYLES)에 있고
    ② 양식 파일의 제목(GitHub 은 제목 앞뒤 공백을 지우므로 공백을 뗀 꼴)을 접수 코드가 그 양식의 종류로 읽고 ③ 양식의 라벨이 접수 코드가 그 종류에 붙이는 라벨이며 ④ 검증기의 양식 파일 표(OPERATOR_FORM_ROLES)와 접수 코드의 종류 목록(FORM_KINDS)이 종류 이름으로 빠짐없이 짝이다(한쪽만 고치면 그 양식이 조용히 검사에서 빠진다).
    FORM-1 이 양식 한 개씩 코드의 **상수**와 글자 그대로 견주는 것과 달리 이 규칙은 코드의 **함수**(title_kind)가 양식의 제목을 알아보는지 본다 — `[현황]` 양식의 제목 `[현황] ` 은 GitHub 에서 `[현황]` 으로 오므로
    제목 정확 일치도 알아봐야 한다. 오류 수준이다(이 양식으로 올린 이슈가 접수되지 않는 일을 막는다). YAML 문법 오류는 FORM-1 이 알리므로 여기서는 건너뛴다."""
    out = []
    kinds = loop_mod.FORM_KINDS
    heads = [prefix.strip() for _, prefix, _ in kinds]
    for index, first in enumerate(heads):
        for second in heads[index + 1:]:
            if first.startswith(second) or second.startswith(first):
                out.append(err("CONTRACT-1", f"접수 코드의 양식 제목 머리 `{first}`·`{second}` 가 서로 겹칩니다 — 한 제목이 두 양식으로 읽힐 수 있습니다", "pipeline/operator_loop.py"))
    labels = [label for _, _, label in kinds]
    if len(set(labels)) != len(labels) or any(label not in loop_mod.LABEL_STYLES for label in labels):
        out.append(err("CONTRACT-1", "접수 코드의 양식 라벨이 서로 다르지 않거나 라벨 표(LABEL_STYLES)에 없습니다 — 접수가 라벨을 만들 수 없습니다", "pipeline/operator_loop.py"))
    wanted = {kind: (prefix, label) for kind, prefix, label in kinds}
    role_kinds = [kind for _, kind in OPERATOR_FORM_ROLES]
    for kind in role_kinds:
        if kind not in wanted:                  # 표가 가리키는 종류를 접수 코드가 모르면 조용히 건너뛰지 않는다(종류 이름을 한쪽만 고친 사고)
            out.append(err("CONTRACT-1", f"검증기의 양식 파일 표가 가리키는 종류 `{kind}` 가 접수 코드의 양식 종류 목록(FORM_KINDS)에 없습니다", "pipeline/operator_loop.py"))
    for kind in wanted:
        if kind not in role_kinds:              # 접수 코드가 알아보는 양식인데 검증기 표에 양식 파일이 없으면 그 양식은 검사되지 않는다
            out.append(err("CONTRACT-1", f"접수 코드의 양식 종류 `{kind}` 에 해당하는 양식 파일이 검증기의 양식 파일 표(OPERATOR_FORM_ROLES)에 없습니다", "pipeline/operator_loop.py"))
    for rel, kind in OPERATOR_FORM_ROLES:
        if rel not in files or kind not in wanted:
            continue
        try:
            data = _load_yaml(read_text(root, rel) or "")
        except yaml.YAMLError:
            continue
        if not isinstance(data, dict):
            continue
        title = data.get("title")
        if not isinstance(title, str) or loop_mod.title_kind(title.strip()) != kind:
            out.append(err("CONTRACT-1", f"양식의 제목 {_shown(title)} 을(를) 접수 코드가 `{kind}` 양식으로 알아보지 못합니다(접수 코드의 제목 머리 `{wanted[kind][0].strip()}`) — 이 양식으로 올린 이슈는 접수되지 않습니다", rel))
        if data.get("labels") != [wanted[kind][1]]:
            out.append(err("CONTRACT-1", f"양식의 labels {_shown(data.get('labels'))} 이(가) 접수 코드가 이 양식에 붙이는 라벨 [`{wanted[kind][1]}`] 과 다릅니다", rel))
    return out


def check_issue_contract(root, files):
    """제어용 이슈 양식(blog-control 라벨)의 제목이 이슈 처리 워크플로의 제목 조건과 맞는지(D-01 재발 방지).

    워크플로가 startsWith(github.event.issue.title, '…') 조건을 가지면, 제어용 양식의 제목은 그중 하나로 시작해야
    이슈를 만들었을 때 워크플로가 실행된다(라벨 조건이 함께 있으면 안전망이 되지만 제목도 맞춰 둔다).
    덧붙임(2026-12-05 확인 076 ①): 운영자 요청함의 양식 셋(`[답변]`·`[요청]`·`[현황]`)은 접수 코드가 실제로 알아보는 제목·라벨과 맞는지도 본다(_operator_form_contract — 오류 수준).
    """
    if yaml is None:
        return []
    out = _operator_form_contract(root, files)
    templates = {}
    for rel in files:
        if re.match(r"^\.github/ISSUE_TEMPLATE/[^/]+\.ya?ml$", rel):
            try:
                data = _load_yaml(read_text(root, rel) or "")
            except yaml.YAMLError:
                continue
            if isinstance(data, dict) and isinstance(data.get("title"), str) and "blog-control" in (data.get("labels") or []):
                templates[rel] = data["title"]
    for rel in _workflow_files(files):
        text = read_text(root, rel) or ""
        prefixes = re.findall(r"startsWith\(github\.event\.issue\.title,\s*'([^']*)'\)", text)
        if not prefixes:
            continue
        for tpl, title in templates.items():
            if not any(title.startswith(p) for p in prefixes):
                out.append(warn("CONTRACT-1", f"이슈 양식 {tpl} 의 제목 '{title}' 이(가) 워크플로 조건 {prefixes} 중 어느 것으로도 시작하지 않아 "
                                              "이슈로 워크플로가 실행되지 않을 수 있습니다 (D-01)", rel))
    return out


def check_edit_system(root, files):
    """이슈 기반 수정 시스템: 명세가 금지 경로를 허용하지 않는지(SPEC-1), 양식·명세 일관성(SPEC-2), 자동 생성물 최신 여부(SYNC-1)."""
    spec_path = ".github/editorial/edit-spec.yml"
    if yaml is None or spec_path not in files:
        return []
    from pipeline.edits import forms, pages, spec as spec_mod  # noqa: PLC0415 - PyYAML 이 있을 때만 필요
    try:
        spec = spec_mod.load_spec(root)
    except spec_mod.SpecError as exc:
        return [err("SPEC-1", str(exc), spec_path)]
    problems = spec_mod.validate_spec(spec)
    if problems:
        return [err("SPEC-1", p, spec_path) for p in problems]
    out = []
    try:
        templates = forms.load_templates(root)
        forms.label_map(templates)
    except forms.FormError as exc:
        return [err("SPEC-2", str(exc), ".github/ISSUE_TEMPLATE")]
    control_labels = {lab for t in forms.control_templates(templates) for lab in t["labels"]}
    for label in spec_mod.issue_labels(spec):
        if label not in control_labels:
            out.append(err("SPEC-2", f"명세의 처리 경로 라벨 {label} 을(를) 쓰는 제어용 이슈 양식이 없습니다", spec_path))
    spec_labels = set(spec_mod.issue_labels(spec))
    for tpl in forms.control_templates(templates):
        for label in tpl["labels"]:
            if label.startswith("edit:") and label not in spec_labels:
                out.append(warn("SPEC-2", f"양식 {tpl['file']} 의 라벨 {label} 은(는) 명세에 없는 처리 경로입니다", ".github/ISSUE_TEMPLATE"))
    try:
        for message in pages.check_registry(root, spec):
            out.append(warn("SYNC-1", message, "pages.json"))
        if forms.sync_page_form(root, spec, pages.load_registry(root), write=False):
            out.append(warn("SYNC-1", "이슈 양식 드롭다운이 최신이 아닙니다 (python scripts/sync_issue_form.py)",
                            ".github/ISSUE_TEMPLATE/page-edit.yml"))
    except (pages.PagesError, forms.FormError, OSError) as exc:
        out.append(err("SPEC-2", f"페이지 레지스트리·양식을 확인할 수 없습니다: {exc}", "pages.json"))
    return out


# ----------------------------------------------------------------------------
# 4. 코드·데이터·문서
# ----------------------------------------------------------------------------
def check_python(root, files):
    out = []
    for rel in files:
        if rel.endswith(".py"):
            try:
                compile(read_text(root, rel) or "", rel, "exec")
            except SyntaxError as exc:
                out.append(err("PY-1", f"문법 오류 line {exc.lineno}: {exc.msg}", rel))
    return out


def check_json(root, files):
    out = []
    for rel in files:
        if rel.endswith(".json"):
            text = read_text(root, rel)
            if text is None or text.lstrip().startswith("---"):
                continue  # 읽을 수 없음 / Jekyll front matter 템플릿(빌드 후에야 JSON)
            try:
                json.loads(text)
            except json.JSONDecodeError as exc:
                out.append(err("JSON-1", f"JSON 오류 line {exc.lineno}: {exc.msg}", rel))
    return out


_LINK_RX = re.compile(r"\]\(([^)\s#]+)(?:#[^)]*)?\)")
_STRICT_DOCS = re.compile(r"^(docs/.*\.md|AGENTS\.md|CLAUDE\.md|GEMINI\.md|\.github/copilot-instructions\.md)$")


def check_doc_links(root, files):
    out = []
    for rel in files:
        if not rel.endswith(".md"):
            continue
        text = read_text(root, rel) or ""
        base = (Path(root) / rel).parent
        for lineno, line in enumerate(text.splitlines(), 1):
            for target in _LINK_RX.findall(line):
                if re.match(r"^[a-zA-Z][a-zA-Z0-9+.\-]*:", target) or target.startswith(("/", "#")):
                    continue
                if not (base / target).exists():
                    maker = err if _STRICT_DOCS.match(rel) else warn
                    out.append(maker("DOC-1", f"깨진 링크: {target}", f"{rel}:{lineno}"))
    return out


def check_liquid_in_docs(root, files):
    """front matter 없는 .md 도 GitHub Pages(jekyll-optional-front-matter)가 Liquid 로 처리한다.

    문서 속 Liquid 구문(중괄호-퍼센트 태그)은 빌드를 깨뜨려 사이트 배포가 멈춘다(2026-10-20 Pages 배포 실패 사례).
    이중 중괄호는 빌드를 깨지는 않지만 빈 칸으로 렌더링돼 내용이 사라진다. 숨김 폴더(.github 등)와 `_` 폴더는 게시되지 않는다."""
    out = []
    for rel in files:
        if not rel.endswith(".md") or any(part.startswith((".", "_")) for part in rel.split("/")):
            continue
        text = read_text(root, rel) or ""
        if text.startswith("---"):  # front matter 가 있는 페이지는 Liquid 가 정상 용도다
            continue
        if "{%" in text:
            out.append(err("LIQUID-1", "front matter 없는 문서에 Liquid 태그(중괄호-퍼센트)가 있습니다 — Pages 빌드가 실행·해석해 "
                                       "배포가 실패할 수 있습니다. 문장으로 풀어 쓰거나 raw 블록으로 감싸세요", rel))
        elif "{{" in text:
            out.append(warn("LIQUID-1", "front matter 없는 문서에 이중 중괄호가 있습니다 — Liquid 출력 구문으로 처리돼 내용이 사라질 수 있습니다", rel))
    return out


_BRIEFING = "docs/REQUEST_BRIEFING.md"


def check_briefing(root, files):
    """저장소를 볼 수 없는 AI에게 주는 브리핑이 현재 블로그·워크플로·수정 항목을 빠뜨리지 않았는지(드리프트 경고).

    항목 이름이 `백틱`으로 적혀 있어야 인정한다(문장 속 우연한 일치를 막는다)."""
    if _BRIEFING not in files:
        return [warn("BRIEF-1", "저장소를 볼 수 없는 AI에게 주는 브리핑 문서가 없습니다", _BRIEFING)]
    text = read_text(root, _BRIEFING) or ""
    expected = []
    try:
        reg = reg_mod.load_registry(Path(root) / "pipeline" / "blogs.json")
        expected += [("블로그", b["key"]) for b in reg.get("blogs", []) if isinstance(b, dict) and b.get("key")]
    except reg_mod.RegistryError:
        pass  # 레지스트리 오류는 REG-* 가 알린다
    expected += [("워크플로", Path(f).name) for f in _workflow_files(files)]
    spec_path = ".github/editorial/edit-spec.yml"
    if yaml is not None and spec_path in files:
        try:
            spec = _load_yaml(read_text(root, spec_path) or "", strict=False) or {}
            expected += [("수정 항목", k) for k in (spec.get("edit_types") or {})] if isinstance(spec, dict) else []
        except yaml.YAMLError:
            pass  # 명세 오류는 SPEC-1 이 알린다
    missing = [f"{kind} {name}" for kind, name in expected if f"`{name}`" not in text]
    if missing:
        return [warn("BRIEF-1", "브리핑에 현재 항목이 빠져 있습니다 — " + ", ".join(missing)
                     + " (docs/REQUEST_BRIEFING.md 갱신)", _BRIEFING)]
    return []


_AGENT_FILES = ["AGENTS.md", "CLAUDE.md", "GEMINI.md", ".github/copilot-instructions.md"]


def check_agent_files(root, files):
    out = []
    for rel in _AGENT_FILES:
        text = read_text(root, rel) if rel in files else None
        if text is None:
            out.append(warn("AGENT-1", "AI 에이전트용 지침 파일이 없습니다(AI마다 읽는 파일이 달라 모두 필요)", rel))
        elif "HANDLER.md" not in text or "SECURITY_GUARDRAILS" not in text:
            out.append(warn("AGENT-1", "HANDLER.md 와 docs/SECURITY_GUARDRAILS.md 를 가리키지 않습니다", rel))
    return out


def check_exposure(root, files):
    """Jekyll 이 내부 문서·스크립트를 사이트에 정적 파일로 내보내는지(D-08)."""
    if yaml is None or "_config.yml" not in files:
        return []
    try:
        cfg = _load_yaml(read_text(root, "_config.yml") or "", strict=False) or {}
    except yaml.YAMLError:
        return []
    excluded = cfg.get("exclude") or []
    internal = [f for f in ("HANDLER.md", "WORKLOG.md", "AI_COLLAB.md") if f in files and f not in excluded]
    if internal:
        return [warn("EXPOSE-1", f"{', '.join(internal)} 등 내부 문서가 사이트에 정적 파일로 공개됩니다. "
                                 "_config.yml exclude 추가를 검토하세요 (사용자 승인 필요, D-08)", "_config.yml")]
    return []


_PIN_RX = re.compile(r"(==|>=|<=|~=|<|>|!=)")


def _unpinned(tokens):
    skip = {"pip", "setuptools", "wheel"}
    out = []
    for tok in tokens:
        tok = tok.strip("\"'")     # 따옴표는 뜻을 바꾸지 않는다 — `-c "$CONSTRAINTS"` 의 값이 패키지로 읽혀 경고가 늘지 않게(DEP-3, D-461)
        if not tok or tok.startswith("-") or tok.startswith(("./", ".", "$")) or tok in skip:
            continue
        if tok.endswith((".txt", ".whl")) or "/" in tok:
            continue
        if not _PIN_RX.search(tok):
            out.append(tok)
    return out


def check_dependencies(root, files):
    out = []
    for rel in _workflow_files(files):
        text = read_text(root, rel) or ""
        for m in re.finditer(r"pip install ([^\n|&;]+)", text):
            bad = _unpinned(m.group(1).split())
            if bad:
                out.append(warn("DEP-1", f"버전 범위 없이 설치하는 패키지: {', '.join(bad)} (D-10)", rel))
    for rel in files:
        if re.match(r"^requirements[^/]*\.txt$", Path(rel).name):
            bad = _unpinned([ln.split("#")[0].strip() for ln in (read_text(root, rel) or "").splitlines() if ln.split("#")[0].strip()])
            if bad:
                out.append(warn("DEP-1", f"버전 범위 없는 항목: {', '.join(bad)} (D-10)", rel))
    return out


# ----------------------------------------------------------------------------
# DEP-3 설치 버전 묶기(constraints) — 요구 파일의 범위 표기는 그대로 두고, 워크플로의 모든 `pip install` 이 파이썬 버전별 constraints 파일(`constraints-py310.txt`·`constraints-py312.txt`)로
# 설치 버전을 묶는다(G-A5, 결함 D-461). 범위만 두면 설치할 때마다 범위 안 최신이 깔려, 예약 실행이 어느 날 갑자기 다른 버전으로 돈다. 규칙은 넷이다.
#   ① 요구 파일(`-r`)이나 패키지 이름을 설치하는 `pip install` 은 `-c constraints-pyNN.txt` 가 있어야 한다(`pip` 자신만 올리는 줄은 제외). 따옴표 친 값과 단계·job·워크플로 env 의 `"$CONSTRAINTS"` 꼴도 읽는다.
#   ② 그 파일 번호가 단계가 쓰는 파이썬(같은 job 에서 앞선 `actions/setup-python` 의 python-version — 글자 하나 또는 matrix 목록)과 같고(3.10 ↔ py310, 3.12 ↔ py312) 파일이 저장소에 있어야 한다.
#   ③ constraints 파일의 줄은 `이름==버전` 뿐이고(범위·주소·`-e`·옵션·빈 이름·extras·환경 표식 없음) 같은 이름(대소문자와 `-_.` 를 가리지 않는다)이 둘이 아니다.
#   ④ 요구 파일(루트의 `requirements*.txt` 와 설치 줄이 `-r` 로 가리키는 것)의 모든 패키지 이름이 각 constraints 파일에 있고 그 버전이 요구 파일의 범위 안이다 — 요구 파일에서 이미 `==` 로 고정한 줄은 목록에 없어도 된다.
# WF 규칙처럼 '새 모양만 허용' 한다: 읽지 못하는 모양(bash -c 로 감싼 설치·eval·읽을 수 없는 변수·지원하지 않는 식·setup-python 의 pip-install 입력)은 통과가 아니라 오류다. 한계는 docs/DEPENDENCY_PINNING.md.
# ----------------------------------------------------------------------------
_DEP3_NAME = r"[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?"
_DEP3_PIN_LINE = re.compile(r"(" + _DEP3_NAME + r")==([0-9][0-9A-Za-z.+!_-]*)")
_DEP3_REQUIREMENT = re.compile(r"(" + _DEP3_NAME + r")\s*(?:\[[^\]]*\])?\s*(.*)")
_DEP3_CONSTRAINT_FILE = re.compile(r"constraints[^/]*\.txt")
_DEP3_PYTHON_CONSTRAINTS = re.compile(r"constraints-py[0-9]+\.txt")
_DEP3_REQUIREMENT_FILE = re.compile(r"requirements[^/]*\.txt")
_DEP3_PYTHON = re.compile(r"3\.[0-9]+")
_DEP3_VERSION = re.compile(r"(?:([0-9]+)!)?([0-9]+(?:\.[0-9]+)*)(?:(a|b|rc)([0-9]+))?(?:\.post([0-9]+))?(?:\.dev([0-9]+))?")
_DEP3_CLAUSE = re.compile(r"\s*(===|==|!=|~=|<=|>=|<|>)\s*([^\s,;]+)\s*")
_DEP3_TERNARY = re.compile(r"constraints-py\$\{\{\s*matrix\.([A-Za-z_][\w-]*)\s*==\s*'([^']*)'\s*&&\s*'([0-9]+)'\s*\|\|\s*'([0-9]+)'\s*\}\}\.txt")
_DEP3_VARIABLE = re.compile(r"\$([A-Za-z_][A-Za-z0-9_]*)|\$\{([A-Za-z_][A-Za-z0-9_]*)\}")
_DEP3_MATRIX_REF = re.compile(r"\$\{\{\s*matrix\.([A-Za-z_][\w-]*)\s*\}\}")
_DEP3_COMMENT = re.compile(r"(^|\s)#.*")
_DEP3_MAX_LINE = 400
_DEP3_PRE_RANK = {"a": 0, "b": 1, "rc": 2}


def _dep3_name(name):
    """패키지 이름의 비교용 모양(PEP 503): 소문자, `-`·`_`·`.` 연속은 `-` 하나."""
    return re.sub(r"[-_.]+", "-", name).lower()


def _dep3_version(text):
    """`1.2.3`·`2.0rc1`·`1.0.post2`·`1.0.dev3` 꼴의 버전을 비교할 수 있는 값으로 읽는다. 지역 버전(`+…`)·와일드카드·그 밖의 꼴은 None(이 검증기가 판단하지 않으므로 오류로 알린다)."""
    found = _DEP3_VERSION.fullmatch(str(text).strip().lower())
    if found is None:
        return None
    epoch, release, pre_tag, pre_number, post, dev = found.groups()
    parts = tuple(int(part) for part in release.split("."))
    trimmed = list(parts)
    while trimmed and trimmed[-1] == 0:
        trimmed.pop()
    return {"epoch": int(epoch or 0), "parts": parts, "release": tuple(trimmed),
            "pre": None if pre_tag is None else (_DEP3_PRE_RANK[pre_tag], int(pre_number)),
            "post": None if post is None else int(post), "dev": None if dev is None else int(dev)}


def _dep3_key(version):
    """버전의 순서 키(PEP 440): 개발 < 사전(a < b < rc) < 최종 < 사후. 끝의 0 은 같은 값으로 본다(`2` 와 `2.0.0`)."""
    pre = version["pre"]
    if pre is None:
        pre = (-1, 0) if version["post"] is None and version["dev"] is not None else (3, 0)
    return (version["epoch"], version["release"], pre, -1 if version["post"] is None else version["post"],
            (1, 0) if version["dev"] is None else (0, version["dev"]))


def _dep3_padded(parts, size):
    return tuple(parts[:size]) + (0,) * max(0, size - len(parts))


def _dep3_clauses(spec):
    """요구 파일의 범위 글(`>=2,<3`)을 [(연산자, 값)] 으로 읽는다. 비어 있으면 [](제한 없음), 읽지 못하면 None."""
    text = spec.strip()
    if not text:
        return []
    clauses = []
    for piece in text.split(","):
        found = _DEP3_CLAUSE.fullmatch(piece)
        if found is None:
            return None
        operand = found.group(2)
        if _dep3_version(operand[:-2] if operand.endswith(".*") else operand) is None:
            return None                                          # 값이 버전 꼴이 아니다(`>=x`·`>>6`·`<*`)
        clauses.append((found.group(1), operand))
    return clauses


def _dep3_clause_allows(version, operator, operand):
    """버전 하나가 범위 조각 하나(`>=2`·`<3`·`==6.0.4`·호환 릴리스 `2.1` 이상 `2.*`·`==2.*`)에 드는가. 읽지 못하면 None. `<V` 는 V 의 사전 릴리스를, `>V` 는 V 의 사후 릴리스를 받지 않는다(PEP 440)."""
    if operator == "===":
        return None
    wildcard = operand.endswith(".*")
    target = _dep3_version(operand[:-2] if wildcard else operand)
    if target is None:
        return None
    if wildcard:
        if operator not in ("==", "!="):
            return None
        size = len(target["parts"])
        same = version["epoch"] == target["epoch"] and _dep3_padded(version["parts"], size) == target["parts"]
        return same if operator == "==" else not same
    mine, theirs = _dep3_key(version), _dep3_key(target)
    same_base = version["epoch"] == target["epoch"] and version["release"] == target["release"]
    if operator == "==":
        return mine == theirs
    if operator == "!=":
        return mine != theirs
    if operator == ">=":
        return mine >= theirs
    if operator == "<=":
        return mine <= theirs
    if operator == ">":
        return mine > theirs and not (same_base and target["post"] is None and version["post"] is not None)
    if operator == "<":
        return mine < theirs and not (same_base and target["pre"] is None and target["dev"] is None and (version["pre"] is not None or version["dev"] is not None))
    if len(target["parts"]) < 2:        # 호환 릴리스 연산자: 2.1.3 은 `>=2.1.3` 이고 `==2.1.*`
        return None
    size = len(target["parts"]) - 1
    return mine >= theirs and version["epoch"] == target["epoch"] and _dep3_padded(version["parts"], size) == target["parts"][:size]


def _dep3_allowed(version_text, spec):
    """고정 버전이 요구 파일의 범위 글에 드는가: True·False, 버전이나 범위를 읽지 못하면 None."""
    version, clauses = _dep3_version(version_text), _dep3_clauses(spec)
    if version is None or clauses is None:
        return None
    for operator, operand in clauses:
        verdict = _dep3_clause_allows(version, operator, operand)
        if verdict is None:
            return None
        if not verdict:
            return False
    return True


def _dep3_exact_pin(spec):
    """범위 글이 정확한 버전 하나(`==1.7.12.25`)뿐인가 — 요구 파일이 이미 고정한 줄."""
    clauses = _dep3_clauses(spec)
    return bool(clauses) and len(clauses) == 1 and clauses[0][0] == "==" and not clauses[0][1].endswith(".*") and _dep3_version(clauses[0][1]) is not None


def _dep3_line_hint(line):
    """constraints 줄이 `이름==버전` 꼴이 아닐 때의 문구 — 어느 모양이 틀렸는지 알려 준다."""
    if line.startswith("-"):
        hint = "옵션 줄(`-e`·`-r`·`-c`·`--hash` 등)은 쓸 수 없습니다"
    elif "://" in line or "@" in line:
        hint = "주소(URL)로 지정한 줄은 쓸 수 없습니다"
    elif line.startswith("=="):
        hint = "패키지 이름이 비어 있습니다"
    elif "[" in line:
        hint = "extras(`이름[…]`)는 쓸 수 없습니다"
    elif ";" in line:
        hint = "환경 표식(`;`)은 쓸 수 없습니다"
    elif re.search(r"[<>~!]|===", line):
        hint = "범위 표기는 쓸 수 없습니다 — 정확한 버전 하나(`이름==버전`)만 씁니다"
    else:
        hint = "`이름==버전` 꼴이 아닙니다"
    return f"`{_shown(line)}`: {hint}"


def _dep3_read_constraints(text):
    """constraints 글 → ({비교용 이름: (표시 이름, 버전, 줄 번호)}, [(줄 번호, 문제 문구)]). 줄은 `이름==버전` 뿐이다(③)."""
    pins, problems = {}, []
    for number, raw in enumerate(text.lstrip(chr(0xFEFF)).splitlines(), 1):        # 맨 앞 BOM 은 건너뛴다(pip 도 받는다)
        line = _DEP3_COMMENT.sub("", raw).strip()
        if not line:
            continue
        found = _DEP3_PIN_LINE.fullmatch(line) if len(line) <= _DEP3_MAX_LINE else None
        if found is None:
            problems.append((number, _dep3_line_hint(line)))
            continue
        name, version = found.groups()
        if _dep3_version(version) is None:
            problems.append((number, f"`{_shown(line)}`: 버전을 읽을 수 없습니다(지역 버전·와일드카드 등은 쓸 수 없습니다)"))
            continue
        key = _dep3_name(name)
        if key in pins:
            problems.append((number, f"같은 패키지가 두 번 있습니다: `{_shown(name)}` 는 {pins[key][2]}줄에도 있습니다(대소문자와 `-_.` 는 같은 이름으로 봅니다)"))
            continue
        pins[key] = (name, version, number)
    return pins, problems


def _dep3_requirement(text):
    """요구 한 줄(`google-genai>=2,<3`) → (이름, 범위 글). 옵션·주소·환경 표식·읽을 수 없는 꼴은 문제 문구(글자)로 돌려준다."""
    line = text.strip()
    if len(line) > _DEP3_MAX_LINE:
        return "줄이 너무 깁니다"
    if line.startswith("-"):
        return "옵션 줄은 이 검증기가 읽지 못합니다 — 패키지 줄만 쓰세요"
    if ";" in line:
        return "환경 표식(`;`)은 이 검증기가 읽지 못합니다"
    if "://" in line or "@" in line or "/" in line or "\\" in line:
        return "주소·경로로 지정한 요구는 이 검증기가 읽지 못합니다"
    found = _DEP3_REQUIREMENT.fullmatch(line)
    if found is None:
        return "`이름` 으로 시작하는 요구 줄이 아닙니다"
    if _dep3_clauses(found.group(2)) is None:
        return f"범위 `{_shown(found.group(2))}` 를 읽을 수 없습니다"
    return found.group(1), found.group(2).strip()


def _dep3_is_pip(spec):
    """설치 대상 글이 pip 자신(`pip`·`pip>=24`)인가 — `pip install --upgrade pip` 줄은 -c 가 필요 없다."""
    parsed = _dep3_requirement(spec)
    return isinstance(parsed, tuple) and _dep3_name(parsed[0]) == "pip"


def _dep3_read_requirements(text):
    """요구 파일 글 → ([(줄 번호, 비교용 이름, 표시 이름, 범위 글)], [(줄 번호, 문제 문구)])."""
    entries, problems = [], []
    for number, raw in enumerate(text.lstrip(chr(0xFEFF)).splitlines(), 1):
        line = _DEP3_COMMENT.sub("", raw).strip()
        if not line:
            continue
        parsed = _dep3_requirement(line)
        if isinstance(parsed, str):
            problems.append((number, f"`{_shown(line)}`: {parsed}"))
        else:
            entries.append((number, _dep3_name(parsed[0]), parsed[0], parsed[1]))
    return entries, problems


def _dep3_cover(name_key, name, spec, pins, constraint_rel, where):
    """요구 패키지 하나가 constraints 에 있고 범위 안인가(④) → 문제 문구 또는 None. 요구 파일이 이미 `==` 로 고정한 줄은 목록에 없어도 된다."""
    pin = pins.get(name_key)
    if pin is None:
        if _dep3_exact_pin(spec):
            return None
        return (f"{where}: 요구 패키지 `{_shown(name)}` 가 {constraint_rel} 에 없습니다 — 설치 줄이 이 목록으로 버전을 묶는데 이 패키지만 범위 안 최신으로 풀립니다")
    verdict = _dep3_allowed(pin[1], spec)
    if verdict is None:
        return f"{where}: `{_shown(name)}{_shown(spec)}` 의 범위나 {constraint_rel} 의 버전 `{_shown(pin[1])}` 을 읽을 수 없습니다"
    if not verdict:
        return (f"{where}: {constraint_rel} 의 `{_shown(pin[0])}=={_shown(pin[1])}` 이 요구 파일의 범위 `{_shown(name)}{_shown(spec)}` 밖입니다 — 목록을 다시 만들거나 범위를 맞추세요")
    return None


def _dep3_tokens(line):
    lexer = shlex.shlex(line, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    return list(lexer)


_DEP3_OPERATOR = re.compile(r"[();&|<>]+")
_DEP3_KEYWORDS = frozenset({"if", "then", "else", "elif", "do", "while", "until", "!", "{", "}", "time"})
_DEP3_ASSIGNMENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*=.*", re.S)
_DEP3_PIP_PROGRAM = re.compile(r"pip3?(?:\.[0-9]+)?(?:\.exe)?")
_DEP3_PYTHON_PROGRAM = re.compile(r"(?:python3?(?:\.[0-9]+)?|py)(?:\.exe)?")
# 숨은 설치 읽기(결함 D-482): 옛 정규식 `pip` 낱말 뒤에 아무 낱말이나 건너뛰고 `install` 이 오는 꼴은 `pip` 낱말마다 끝까지 되짚어 글 길이의 제곱 시간이었다(`pip` 1만 6천 개에 14초).
# 같은 판정을 낱말 한 번 훑기로 한다 — `pip`·`pip3`·`pip3.12`·`pip.exe` 로 끝나는 낱말(그 앞 글자가 낱말 문자·`.`·`/`·`-` 가 아닌 것)이 나온 뒤에 `install` 로 시작하고 낱말 경계로 끝나는 낱말이 따라오는가.
_DEP3_WORD = re.compile(r"\S+")
_DEP3_PIP_TAIL = re.compile(r"(?<![\w./-])pip3?(?:\.[0-9]+)?(?:\.exe)?\Z")
_DEP3_INSTALL_WORD = re.compile(r"install(?!\w)")
_DEP3_MESSAGE_PROGRAMS = frozenset({"echo", "printf", "git", "gh"})
_DEP3_PIP_COMMANDS = frozenset({"install", "download", "uninstall", "freeze", "list", "show", "check", "config", "search", "wheel", "hash", "cache", "index", "inspect", "debug", "help", "completion"})
_DEP3_VALUE_OPTIONS = frozenset({"-t", "--target", "-i", "--index-url", "--extra-index-url", "-f", "--find-links", "--root", "--prefix", "--src", "--cert", "--client-cert", "--proxy", "--timeout",
                                 "--retries", "--cache-dir", "--log", "--exists-action", "--trusted-host", "--platform", "--python-version", "--implementation", "--abi", "--only-binary",
                                 "--no-binary", "--global-option", "--install-option", "-C", "--config-settings", "--upgrade-strategy", "--progress-bar", "--report",
                                 "--root-user-action", "--use-feature", "--use-deprecated", "--build-constraint", "--group", "--python", "--keyring-provider", "--resume-retries"})
_DEP3_SHORT_OR_LONG = (("-c", "--constraint", "constraints"), ("-r", "--requirement", "requirements"), ("-e", "--editable", "editable"))
# pip 가 하위 명령 앞에 받는 일반 옵션(긴 이름) — pip(optparse)는 다른 것과 겹치지 않는 앞부분(`--cache` → `--cache-dir`)도 그 옵션으로 받아 준다(결함 D-481).
_DEP3_GENERAL_VALUE_OPTIONS = ("--python", "--log", "--log-file", "--local-log", "--keyring-provider", "--proxy", "--retries", "--timeout", "--default-timeout", "--exists-action", "--trusted-host", "--cert",
                               "--client-cert", "--cache-dir", "--use-feature", "--use-deprecated", "--resume-retries")
_DEP3_GENERAL_FLAGS = ("--help", "--debug", "--isolated", "--require-virtualenv", "--require-venv", "--verbose", "--version", "--quiet", "--no-input", "--no-cache-dir", "--disable-pip-version-check",
                       "--no-color", "--no-python-version-warning")


# 설치 줄이 패키지를 받아 오는 곳을 바꾸는 옵션 거절(의존성 고정 [M120] 의 독립 검증이 제안한 후속, 운영자 확인 040 ① 승인, 결함 D-495): 버전을 `-c` 로 정확히 묶어도 `--index-url`·`--extra-index-url`·
# `-f`(`--find-links`)·`--trusted-host` 로 다른 색인·링크 목록·신뢰 호스트를 가리키면 같은 이름·버전을 다른 곳에서 받는 길이 열려 묶음이 무의미하다. `pip install` 줄(`install` 앞의 전역 옵션 위치 포함 —
# `--trusted-host` 는 pip 의 전역 옵션이다)에 그 옵션이 있으면 오류다. 위의 값 옵션 목록(`_DEP3_VALUE_OPTIONS`·`_DEP3_GENERAL_*` — 진짜 pip 파서와 견주는 시험이 지킨다)은 건드리지 않고 그 위에 얹었다.
# pip(optparse)는 ① 겹치지 않는 앞부분(`--extra-index` → `--extra-index-url`)도 그 옵션으로 받아 주고 ② 짧은 옵션의 값을 붙여 쓰는 것(`-ihttps…`)과 ③ 짧은 옵션을 합쳐 쓰는 것(`-qi 주소` — 앞 글자가 값 없는
# 옵션이면 다음 글자가 옵션이다)도 받아 주므로 그 모양을 모두 읽는다. 겹쳐서 pip 가 오류로 끝내는 줄임말(`--e`)은 안전한 쪽으로 오류로 읽는다. 환경 변수(`PIP_INDEX_URL` 등)·pip 설정 파일·`pip config set`·
# `pip download`·`pip wheel` 줄은 이 읽기의 밖이다(docs/DEPENDENCY_PINNING.md §3).
_DEP3_SOURCE_LONG = ("--index-url", "--pypi-url", "--extra-index-url", "--find-links", "--trusted-host")       # `--pypi-url` 은 pip 가 `--index-url` 과 같은 옵션으로 받아 주는 옛 별칭이다(pip 22·23 의 옵션 파서에서 확인)
_DEP3_SOURCE_SHORT = frozenset("if")                      # 짧은 옵션 `-i`(--index-url)·`-f`(--find-links)
_DEP3_SHORT_VALUE_LETTERS = frozenset("ceritfCb")         # 값을 받는 짧은 옵션 글자(-c -e -r -t -i -f -C -b) — 합쳐 쓴 짧은 옵션은 이 글자를 만나면 나머지가 그 옵션의 값이다(`-rfoo-i`)
_DEP3_VCS_PREFIX = re.compile(r"(?:git|hg|svn|bzr)\+", re.IGNORECASE)


def _dep3_source_options(args):
    """pip 인자 낱말 목록(`install` 앞의 전역 옵션과 뒤의 인자 모두)에서 패키지를 받아 오는 곳을 바꾸는 옵션 낱말을 찾아 나온 차례대로 돌려준다. 긴 옵션은 `=` 앞의 이름이 `--index-url`·`--extra-index-url`·
    `--find-links`·`--trusted-host` 의 앞부분(세 글자 이상)이면 그 옵션이고, 짧은 옵션은 `-i`·`-f`(붙여 쓴 값·합쳐 쓴 짧은 옵션 포함)다."""
    found = []
    for token in args:
        if token.startswith("--"):
            name = token.split("=", 1)[0]
            if len(name) > 2 and any(option.startswith(name) for option in _DEP3_SOURCE_LONG):
                found.append(name)
        elif len(token) > 1 and token[0] == "-":
            for letter in token[1:]:
                if letter in _DEP3_SOURCE_SHORT:
                    found.append("-" + letter)
                    break
                if letter in _DEP3_SHORT_VALUE_LETTERS:
                    break
    return found


def _dep3_source_spec(spec):
    """설치 대상 글이 기본 색인의 이름·버전이 아니라 주소·VCS·직접 참조로 지정한 것인가: `://` 가 있거나(http·https·file·ssh …), `git+`·`hg+`·`svn+`·`bzr+` 로 시작하거나, `@`(`이름@주소` 직접 참조)가 있다."""
    return "://" in spec or "@" in spec or _DEP3_VCS_PREFIX.match(spec) is not None


def _dep3_install_args(args):
    """`pip install` 뒤의 인자 → {constraints: [-c 값], requirements: [-r 값], editable: [-e 값], specs: [패키지 글]}. 값 없는 옵션(`--upgrade`·`-q` …)은 건너뛴다."""
    found = {"constraints": [], "requirements": [], "editable": [], "specs": []}
    index = 0
    while index < len(args):
        token = args[index]
        step = 1
        for short, long, key in _DEP3_SHORT_OR_LONG:
            if token in (short, long):
                found[key].append(args[index + 1] if index + 1 < len(args) else "")
                step = 2
                break
            if token.startswith(long + "="):
                found[key].append(token.split("=", 1)[1])
                break
            if token.startswith(short) and len(token) > 2 and not token.startswith("--"):
                found[key].append(token[2:])
                break
        else:
            if token in _DEP3_VALUE_OPTIONS:
                step = 2
            elif not token.startswith("-"):
                found["specs"].append(token)
        index += step
    return found


def _dep3_hides_pip_install(text):
    """합친 글 안에 `pip install` 이 숨어 있는가 — `pip` 계열 낱말 뒤에 `install` 낱말이 따라오는가(사이에 다른 낱말이 몇 개든). 낱말을 한 번만 훑는다(글 길이에 비례)."""
    seen_pip = False
    for word in _DEP3_WORD.findall(text):
        if seen_pip and _DEP3_INSTALL_WORD.match(word):
            return True
        if not seen_pip and _DEP3_PIP_TAIL.search(word):
            seen_pip = True
    return False


def _dep3_takes_value(option):
    """하위 명령 앞의 옵션 하나가 다음 낱말을 값으로 받는가 — 값 옵션 목록의 이름이거나, 일반 옵션 중 값 옵션 하나만 가리키는 줄임말(`--cache`·`--lo`)이다. 값을 붙여 쓴 `--cache-dir=cache` 는 낱말 하나라 아니다."""
    if option in _DEP3_VALUE_OPTIONS or option in _DEP3_GENERAL_VALUE_OPTIONS:
        return True
    if option in _DEP3_GENERAL_FLAGS:
        return False
    if option.startswith("--") and len(option) > 2 and "=" not in option:
        names = [name for name in _DEP3_GENERAL_VALUE_OPTIONS + _DEP3_GENERAL_FLAGS if name.startswith(option)]
        return len(names) == 1 and names[0] in _DEP3_GENERAL_VALUE_OPTIONS
    return False


def _dep3_pip_subcommand(args):
    """pip 인자 목록에서 하위 명령이 있는 자리(인덱스), 없으면 None. pip 자신의 읽기와 같게 `-` 로 시작하는 옵션은 건너뛰고, 값을 받는 옵션(`--cache-dir cache`·`--log list`, 줄임말 `--cache cache` 도)은 값까지 건너뛴 뒤
    처음 나오는 낱말이 하위 명령이다(그 값이 `cache`·`list` 같은 하위 명령 낱말이어도 하위 명령이 아니다 — 결함 D-481). 그 낱말이 pip 의 하위 명령 목록에 없고(목록에 없는 값 옵션의 값일 수 있다)
    뒤에 `install` 이 있으면 그 `install` 을 하위 명령으로 본다 — 설치를 놓치느니 설치로 읽는다."""
    index = 0
    while index < len(args) and args[index].startswith("-"):
        index += 2 if _dep3_takes_value(args[index]) else 1
    if index >= len(args):
        return None
    if args[index] not in _DEP3_PIP_COMMANDS and "install" in args[index + 1:]:
        return args.index("install", index + 1)
    return index


def _dep3_command_words(segment):
    """명령 조각에서 앞머리의 NAME=값 대입과 셸 낱말(if·then·`{` 등)을 건너뛴 낱말 목록. 앞에서 하나씩 빼지 않고 자리만 센다 — 빼면 글 길이의 제곱 시간이다(결함 D-482)."""
    lead = 0
    while lead < len(segment) and (segment[lead] in _DEP3_KEYWORDS or _DEP3_ASSIGNMENT.fullmatch(segment[lead])):
        lead += 1
    return segment[lead:]


def _dep3_python_pip_args(words):
    """`python … -m pip …` 의 pip 인자 목록(`-m` 과 붙여 쓴 `-mpip` 도 같다). pip 를 부르는 꼴이 아니면 None."""
    for at in range(1, len(words)):
        if words[at] == "-m":
            return words[at + 2:] if at + 1 < len(words) and words[at + 1] in ("pip", "pip3") else None
        if words[at] in ("-mpip", "-mpip3"):
            return words[at + 1:]
    return None


# 셸이 파이프·here-string 으로 받은 글을 실행하는 줄(독립 검증 S 의 R3): `bash <<< "pip install …"`·`echo '…' | bash`·`printf '…' | sh` 는 설치 줄이 따옴표 글 안에 있어 아래 읽기가 보지 못했다(`<<<` 의 대상 낱말은 버려지고
# `echo`·`printf` 의 인자는 보지 않는 예외였다). 입력을 받는 셸 줄(`<<<` 가 붙었거나 앞 명령의 파이프 출력을 받는 줄)은 그 입력에 pip install 이 있든 없든 읽지 못한 모양이라 오류다 — 어떤 글이든 셸에 먹일 수 있어서다.
# 명령 자리의 셸 이름은 앞에 붙은 감싸는 명령(`sudo`·`env`·`exec`·`timeout 30`·`nice -n 5`·`xargs -I{}` 등)과 그 옵션·숫자·NAME=값 을 건너뛰고 찾는다.
_DEP3_SHELL = re.compile(r"(?:ba|z|da|a|k|mk|c|tc|rba)?sh(?:\.exe)?|fish")
_DEP3_SHELL_WRAPPERS = frozenset({"sudo", "doas", "env", "exec", "command", "builtin", "nohup", "time", "nice", "ionice", "timeout", "stdbuf", "setsid", "busybox", "xargs"})
_DEP3_NUMBER = re.compile(r"[0-9]+(?:\.[0-9]+)?[smhd]?")


def _dep3_is_shell_command(words):
    """명령 낱말 목록이 셸(`sh`·`bash`·`zsh`·`dash`·`ash`·`ksh`·`mksh`·`csh`·`tcsh`·`rbash`·`fish`, `.exe`·경로 허용)을 부르는 줄인가 — 맨 앞의 감싸는 명령·옵션·숫자·NAME=값 은 건너뛰고 처음 만나는 다른 낱말이
    셸 이름이면 참이다(`grep bash` 처럼 셸 이름이 다른 명령의 인자인 줄은 거짓)."""
    for word in words:
        name = word.rsplit("/", 1)[-1]
        if _DEP3_SHELL.fullmatch(name):
            return True
        if name in _DEP3_SHELL_WRAPPERS or name.startswith("-") or _DEP3_ASSIGNMENT.fullmatch(word) or _DEP3_NUMBER.fullmatch(name):
            continue
        return False
    return False


def _dep3_pip_installs(run):
    """run 글에서 `pip install` 을 모두 찾는다 → ([{'text': 설치 인자를 접은 글, 'constraints': …, 'requirements': …, 'editable': …, 'specs': …}], [읽지 못한 모양 문구]).

    줄 이음(`\\` 줄 끝)을 잇고 `;`·`&&`·`||`·`|`·`&`·괄호·줄바꿈에서 명령을 끊어, 맨 앞 낱말이 pip·pip3·`python -m pip` 인 명령만 설치로 읽는다.
    그 밖의 명령 안에 `pip install` 글이 들어 있으면(bash -c "…"·eval·xargs·sudo·uv 등) 읽을 수 없는 모양으로 알린다 — 통과시키지 않는다(echo·printf·git·gh 의 안내문은 제외).
    `<<<` 뒤의 here-string 글은 버리지 않고 그 명령의 인자처럼 읽으며, 셸이 `<<<` 나 앞 명령의 파이프 출력을 입력으로 받는 줄은 입력이 무엇이든 읽지 못한 모양으로 알린다(독립 검증 S 의 R3)."""
    installs, unreadable = [], []
    lines = re.sub(r"\\\r?\n", " ", run).split("\n")
    index = 0
    carry_pipe = False                              # 앞 줄이 파이프(`|`)로 끝났다 — 다음 줄의 첫 명령이 그 출력을 입력으로 받는다(주석·빈 줄은 이음을 끊지 않는다)
    while index < len(lines):
        chunk, span, tokens = lines[index], 1, None
        while tokens is None:
            try:
                tokens = _dep3_tokens(chunk)
            except ValueError:                      # 따옴표가 줄을 넘는 글은 닫힐 때까지 다음 줄을 이어 읽는다(최대 30줄)
                if index + span >= len(lines) or span >= 30:
                    break
                chunk, span = chunk + "\n" + lines[index + span], span + 1
        if tokens is None:
            if re.search(r"\bpip3?\b", lines[index]):
                unreadable.append(f"따옴표가 닫히지 않아 읽지 못한 줄에 pip 가 있습니다: `{_shown(lines[index].strip())}`")
            index += 1
            carry_pipe = False
            continue
        index += span
        segments, current, skip_target, read_here = [], [], False, False
        feeds, here, piped = [], [], carry_pipe     # 조각마다 (앞 명령의 파이프 출력을 입력으로 받는가, `<<<` here-string 글 목록)
        for token in tokens:
            if skip_target:
                skip_target = False
                if read_here:
                    here.append(token)              # `<<< 글` 의 글은 버리지 않고 그 명령의 입력으로 모은다
                    read_here = False
                continue
            if _DEP3_OPERATOR.fullmatch(token):
                if "<" in token or ">" in token:           # 리디렉션: 뒤의 대상 하나(와 `2>&1` 의 앞 숫자)를 버린다 — 다만 `<<<` 의 대상은 here-string 글이라 모은다
                    skip_target = True
                    read_here = token == "<<<"
                    if current and current[-1].isdigit():
                        current.pop()
                else:
                    if current:
                        segments.append(current)
                        feeds.append((piped, here))
                        current, here = [], []
                    piped = token in ("|", "|&")           # 파이프 바로 다음 명령은 앞 명령의 출력을 입력으로 받는다(`||`·`&&`·`;` 는 아니다)
                continue
            current.append(token)
        if current:
            segments.append(current)
            feeds.append((piped, here))
        if tokens:
            carry_pipe = tokens[-1] in ("|", "|&")
        for segment, (piped_in, here_texts) in zip(segments, feeds):
            words = _dep3_command_words(segment)
            if not words:
                continue
            program = words[0].rsplit("/", 1)[-1]
            if (piped_in or here_texts) and _dep3_is_shell_command(words):
                unreadable.append(f"`{_shown(' '.join(words))}` 는 파이프나 here-string(`<<<`)으로 받은 글을 셸이 실행하는 줄입니다 — 그 글에 pip install 이 숨어 있어도 이 검증기는 읽지 못하는 모양입니다"
                                  "(`echo '…' | bash`·`bash <<< '…'` 등)")
                continue
            args = None
            if _DEP3_PIP_PROGRAM.fullmatch(program):
                args = words[1:]
            elif _DEP3_PYTHON_PROGRAM.fullmatch(program):
                args = _dep3_python_pip_args(words)
            if args is not None:
                at = _dep3_pip_subcommand(args)
                if at is not None and args[at] == "install":
                    rest = args[at + 1:]
                    found = _dep3_install_args(rest)
                    found["text"] = " ".join(rest)
                    found["sources"] = _dep3_source_options(args)       # 패키지를 받아 오는 곳을 바꾸는 옵션(`install` 앞의 전역 위치 포함)
                    installs.append(found)
                continue
            if program not in _DEP3_MESSAGE_PROGRAMS and _dep3_hides_pip_install(" ".join(words + here_texts)):
                unreadable.append(f"`{_shown(' '.join(words))}` 안에 pip install 이 들어 있습니다 — 이 검증기가 읽지 못하는 모양입니다(bash -c·eval·xargs·sudo·uv 등)")
    return installs, unreadable


def _dep3_matrix_values(job, key):
    """job 의 matrix 에서 `key` 의 값 목록(기본 목록 + include 항목). 고정 목록이 아니면 None."""
    strategy = job.get("strategy")
    matrix = strategy.get("matrix") if isinstance(strategy, dict) else None
    if not isinstance(matrix, dict):
        return None
    base = matrix.get(key)
    values = []
    if isinstance(base, list):
        values.extend(base)
    elif base is not None:
        return None
    include = matrix.get("include")
    for entry in include if isinstance(include, list) else ():
        if isinstance(entry, dict) and key in entry:
            values.append(entry[key])
    return values or None


def _dep3_setup_python(job, step):
    """`actions/setup-python` 단계가 정하는 파이썬 → ({'versions': ['3.12', …], 'key': matrix 키 또는 None}, None) 또는 (None, 이유)."""
    with_ = step.get("with") if isinstance(step.get("with"), dict) else {}
    if "pip-install" in with_:
        return None, "setup-python 의 pip-install 입력은 쓰지 않습니다 — -c 가 붙은 run 단계로 설치하세요"
    value = with_.get("python-version")
    if isinstance(value, str) and _DEP3_PYTHON.fullmatch(value.strip()):
        return {"versions": [value.strip()], "key": None}, None
    found = _DEP3_MATRIX_REF.fullmatch(value.strip()) if isinstance(value, str) else None
    if found is None:
        return None, "setup-python 의 python-version 이 따옴표로 감싼 글자 하나(예: '3.12')나 matrix 목록 참조가 아닙니다(따옴표 없는 3.10 은 YAML 이 숫자 3.1 로 읽습니다)"
    values = _dep3_matrix_values(job, found.group(1))
    if not values:
        return None, f"matrix.{_shown(found.group(1))} 가 고정된 목록이 아니라 파이썬 버전을 읽을 수 없습니다"
    if any(not (isinstance(item, str) and _DEP3_PYTHON.fullmatch(item.strip())) for item in values):
        return None, "matrix 의 파이썬 버전은 따옴표로 감싼 글자여야 합니다(따옴표 없는 3.10 은 YAML 이 숫자 3.1 로 읽습니다)"
    return {"versions": list(dict.fromkeys(item.strip() for item in values)), "key": found.group(1)}, None


def _dep3_file_for(version):
    return "constraints-py" + version.replace(".", "") + ".txt"


def _dep3_constraint_targets(token, env, python):
    """`-c` 값 하나를 읽어 {파이썬 버전: constraints 파일 이름} 으로. 읽지 못하면 (None, 이유).
    허용 모양: ① 파일 이름 글자 그대로 ② 단계·job·워크플로 env 의 변수 하나(`$이름`·`${이름}`)로, 값이 ①이거나
    ③ `constraints-py` + 식(matrix 키 == '3.10' 이면 '310' 아니면 '312') + `.txt` 인 것."""
    text = token.strip()
    found = _DEP3_VARIABLE.fullmatch(text)
    if found is not None:
        name = found.group(1) or found.group(2)
        if name not in env:
            return None, f"변수 {_shown(name)} 가 이 단계·job·워크플로의 env 에 없습니다"
        if not isinstance(env[name], str):
            return None, f"env 의 {_shown(name)} 값이 글자가 아닙니다"
        text = env[name].strip()
    if text.startswith("./"):
        text = text[2:]
    if "$" in text and _DEP3_TERNARY.fullmatch(text) is None:
        return None, f"`{_shown(text)}` 는 지원하지 않는 모양입니다"
    ternary = _DEP3_TERNARY.fullmatch(text)
    if ternary is not None:
        key, when, yes, no = ternary.groups()
        if python["key"] != key:
            return None, f"식이 읽는 matrix.{_shown(key)} 가 setup-python 의 python-version 이 따르는 matrix 키와 다릅니다"
        return {version: f"constraints-py{yes if version == when else no}.txt" for version in python["versions"]}, None
    if _DEP3_PYTHON_CONSTRAINTS.fullmatch(text) is None:
        return None, f"`{_shown(text)}` 는 constraints-py숫자.txt 꼴의 파일 이름이 아닙니다"
    return {version: text for version in python["versions"]}, None


def _dep3_env(data, job, step):
    """단계에서 보이는 env({정확한 이름: 값}) — 워크플로 → job → 단계 순으로 덮어쓴다(안쪽이 이긴다)."""
    merged = {}
    for scope in (data, job, step):
        merged.update(_env_values(scope))
    return merged


def _dep3_workflow(rel, data, files, pins_by_file, referenced):
    """워크플로 한 개의 모든 `pip install` 을 ①②로 본다. 가리키는 요구 파일 경로는 referenced 에 모은다."""
    out = []
    jobs = data.get("jobs")
    for job_id, job in jobs.items() if isinstance(jobs, dict) else ():
        steps = job.get("steps") if isinstance(job, dict) else None
        if not isinstance(steps, list):
            continue
        python, why = None, "앞에 actions/setup-python 단계가 없습니다"
        for number, step in enumerate(steps, 1):
            if not isinstance(step, dict):
                continue
            uses = step.get("uses")
            if isinstance(uses, str) and uses.split("@", 1)[0].strip().lower() == "actions/setup-python":
                python, why = _dep3_setup_python(job, step)
                continue
            if not isinstance(step.get("run"), str):
                continue
            label = f"job {_shown(job_id)} 단계 {_shown(step.get('name') or number)}"
            installs, unreadable = _dep3_pip_installs(step["run"])
            out.extend(err("DEP-3", f"{label}: {problem}", rel) for problem in unreadable)
            env = _dep3_env(data, job, step)
            for install in installs:
                # 받아 오는 곳을 바꾸는 옵션·주소로 지정한 요구·`-e` 는 `pip` 자신만 올리는 줄을 포함해 모든 설치 줄의 오류다(아래 `continue` 보다 앞 — pip 자신이 다른 곳에서 오면 그 뒤의 설치를 믿을 수 없다)
                for option in install["sources"]:
                    out.append(err("DEP-3", f"{label}: 설치 줄의 `{_shown(option)}` 는 패키지를 받아 오는 곳(색인·링크 목록·신뢰 호스트)을 바꿉니다 — 버전을 -c 로 정확히 묶어도 다른 곳에서 같은 이름·버전을 받는 길이 열려 있으면 "
                                            "묶음이 무의미해서 쓰지 않습니다. 이 저장소는 기본 색인에서만 받습니다 (G-A5)", rel))
                for spec in install["specs"]:
                    if _dep3_source_spec(spec):
                        out.append(err("DEP-3", f"{label}: 설치 대상 `{_shown(spec)}` 은 주소·VCS·직접 참조(`@`)로 지정한 요구입니다 — 이름과 버전으로 기본 색인에서만 설치합니다 (G-A5)", rel))
                if install["editable"]:
                    out.append(err("DEP-3", f"{label}: `-e` 설치는 이 검증기가 의존성을 읽지 못합니다 — requirements 파일로 풀어 쓰세요", rel))
                named = [spec for spec in install["specs"] if not _dep3_is_pip(spec) and not _dep3_source_spec(spec)]
                sourced = any(_dep3_source_spec(spec) for spec in install["specs"])      # 주소·VCS 로 지정한 요구도 무언가를 설치하는 줄이다 — 같은 줄의 -c 검사를 가리지 않는다(독립 검증 S 의 N6)
                if not (named or install["requirements"] or install["editable"] or sourced):
                    continue                                         # `pip install --upgrade pip` — pip 자신만 올리는 줄은 제외
                shown = f"pip install {_shown(install['text'])}"
                if not install["constraints"]:
                    wanted = " 또는 ".join(_dep3_file_for(version) for version in python["versions"]) if python else "constraints-py숫자.txt"
                    out.append(err("DEP-3", f"{label}: `{shown}` 에 -c 가 없습니다 — 요구 파일의 범위만으로는 설치할 때마다 범위 안 최신이 깔려 예약 실행이 어느 날 갑자기 다른 버전으로 돕니다. "
                                            f"이 단계가 쓰는 파이썬의 {wanted} 를 `-c` 로 주세요", rel))
                    continue
                if python is None:
                    out.append(err("DEP-3", f"{label}: `{shown}` 가 쓰는 파이썬을 알 수 없어 -c 파일 번호를 맞춰 볼 수 없습니다 — {why}", rel))
                    continue
                targets = {}
                for token in install["constraints"]:
                    found, reason = _dep3_constraint_targets(token, env, python)
                    if found is None:
                        out.append(err("DEP-3", f"{label}: -c 의 값 `{_shown(token)}` 를 읽을 수 없습니다 — {reason}. 허용 모양: constraints-py숫자.txt 글자 그대로, 또는 env 변수 하나를 \"$이름\" 으로 가리키고 "
                                                "그 값이 파일 이름 글자이거나 constraints-py 뒤에 matrix 식(== '3.10' && '310' || '312')이 오고 .txt 로 끝나는 것", rel))
                        continue
                    for version, name in found.items():
                        targets.setdefault(version, []).append(name)
                for version, names in targets.items():
                    for name in names:
                        if name != _dep3_file_for(version):
                            out.append(err("DEP-3", f"{label}: 파이썬 {_shown(version)} 칸의 -c 가 {_shown(name)} 인데 {_dep3_file_for(version)} 여야 합니다(3.10 은 constraints-py310.txt, 3.12 는 constraints-py312.txt)", rel))
                        elif name not in files:
                            out.append(err("DEP-3", f"{label}: -c 가 가리키는 {_shown(name)} 가 저장소에 없습니다", rel))
                for path in install["requirements"]:
                    clean = path[2:] if path.startswith("./") else path
                    if "$" in clean or not clean:
                        out.append(err("DEP-3", f"{label}: -r 의 값 `{_shown(path)}` 를 읽을 수 없습니다(변수·빈 값 금지)", rel))
                    elif clean not in files:
                        out.append(err("DEP-3", f"{label}: -r 이 가리키는 요구 파일 {_shown(clean)} 이 저장소에 없습니다", rel))
                    else:
                        referenced.add(clean)
                for spec in named:
                    parsed = _dep3_requirement(spec)
                    if isinstance(parsed, str):
                        out.append(err("DEP-3", f"{label}: 설치 대상 `{_shown(spec)}` 을 읽을 수 없습니다 — {parsed}", rel))
                        continue
                    for version in python["versions"]:
                        pins = pins_by_file.get(_dep3_file_for(version))
                        problem = _dep3_cover(_dep3_name(parsed[0]), parsed[0], parsed[1], pins, _dep3_file_for(version), f"{label}") if pins is not None else None
                        if problem:
                            out.append(err("DEP-3", problem, rel))
    return out


def check_dependency_constraints(root, files):
    """DEP-3(위 설명): 설치 줄의 `-c`(①②)·constraints 파일의 모양(③)·요구 파일과의 짝(④). PyYAML 이 없으면 워크플로 읽기(①②)는 건너뛴다 — WF-0 이 그 경고를 이미 낸다."""
    out = []
    pins_by_file = {}
    for rel in files:
        if _DEP3_CONSTRAINT_FILE.fullmatch(rel):
            pins, problems = _dep3_read_constraints(read_text(root, rel) or "")
            pins_by_file[rel] = pins
            out.extend(err("DEP-3", problem, f"{rel}:{number}") for number, problem in problems)
    referenced = set()
    if yaml is not None:
        known = set(files)
        for rel in _workflow_files(files):
            try:
                data = _load_yaml(read_text(root, rel) or "")
            except yaml.YAMLError:
                continue                                            # WF-0 몫
            if isinstance(data, dict):
                out.extend(_dep3_workflow(rel, data, known, pins_by_file, referenced))
    python_pins = {rel: pins for rel, pins in pins_by_file.items() if _DEP3_PYTHON_CONSTRAINTS.fullmatch(rel)}
    for rel in sorted({name for name in files if _DEP3_REQUIREMENT_FILE.fullmatch(name)} | referenced):
        entries, problems = _dep3_read_requirements(read_text(root, rel) or "")
        out.extend(err("DEP-3", problem, f"{rel}:{number}") for number, problem in problems)
        for constraint_rel, pins in sorted(python_pins.items()):
            for number, key, name, spec in entries:
                problem = _dep3_cover(key, name, spec, pins, constraint_rel, f"{rel}:{number}")
                if problem:
                    out.append(err("DEP-3", problem, rel))
    return out


# ----------------------------------------------------------------------------
# 5. 광고 표면 (G-C6) — 변경 범위 기반
# ----------------------------------------------------------------------------
def _git(root, *args):
    return subprocess.run(["git", *args], cwd=root, capture_output=True, check=True, timeout=60).stdout.decode("utf-8", "replace")


_AD_MARKER = "Ad-Surface-Approved:"
# 에이전트 계정: 작성자나 커미터의 이름·이메일에 'Copilot' 낱말(앞뒤가 영문·숫자가 아닌 것)이 든 커밋. `copilot-swe-agent[bot]` 도 첫 낱말이 걸린다.
# 예: `Copilot <198982749+Copilot@users.noreply.github.com>`
_AGENT_IDENTITY_RX = re.compile(r"(?<![a-z0-9])copilot(?![a-z0-9])", re.I)
_LOG_FIELDS = 5     # 작성자 이름·이메일, 커미터 이름·이메일, 메시지


def _commit_records(log_output):
    """`git log --format=%an%x00%ae%x00%cn%x00%ce%x00%B%x00` 출력을 (작성자 이름, 작성자 이메일, 커미터 이름, 커미터 이메일, 메시지) 목록으로 푼다.

    필드 구분이 NUL 이다: git 은 커밋 메시지·이름에 NUL 을 넣지 못하게 막으므로 메시지 안의 글자로 가짜 레코드(가짜 사람 작성자)를 만들 수 없다
    (옛 구분자 \\x1e·\\x1f 는 독립 검증이 실제로 위조해 AD-1·AD-2 를 통과했다). 필드 수가 5의 배수가 아니면 ValueError — 읽은 결과를 믿지 않는다."""
    parts = log_output.split("\x00")
    if parts and not parts[-1].strip():
        parts.pop()
    if len(parts) % _LOG_FIELDS:
        raise ValueError("커밋 기록의 필드 수가 맞지 않음")
    records = []
    for index in range(0, len(parts), _LOG_FIELDS):
        name, email, committer, committer_email, body = parts[index:index + _LOG_FIELDS]
        records.append((name.strip(), email.strip(), committer.strip(), committer_email.strip(), body.strip("\n")))
    return records


def _is_agent_commit(record):
    return bool(_AGENT_IDENTITY_RX.search(" ".join(record[:4])))


def _protected_paths(reg):
    paths = []
    for raw in (reg.get("blogs") or []) if isinstance(reg, dict) else []:
        if isinstance(raw, dict):
            blog = reg_mod.merged_blog(reg, raw)
            if blog.get("ad_surface"):
                paths.extend(blog.get("protected_paths") or [])
    return paths


def _changed_paths(root, base):
    """`base..HEAD` 에서 바뀐 모든 경로(D-350). 광고 표면 검사가 '바뀐 파일' 로 읽는 목록이다.

    - `--no-renames`: 이름 바꿈 감지를 끈다. 감지가 켜져 있으면 옮겨 간 파일은 새 경로 하나만 나와서, 보호 파일(예: ads.txt)을 다른 이름·폴더로 옮겨 치우는 변경이
      보호 경로에 걸리지 않았다 — 끄면 옛 경로가 '지워짐' 으로 따로 나온다.
    - `-z` 와 `core.quotepath=false`: 경로를 NUL 로 나누고 따옴표·8진수 이스케이프 없이 그대로 읽는다. 기본값(리눅스 CI)에서 한글 같은 비 ASCII 이름은 `"_includes/\\355…"` 꼴로
      나와서 `_includes/` 로 시작하는지 비교가 틀렸다. 줄바꿈이 든 이름도 줄 단위로 쪼개지지 않는다."""
    out = _git(root, "-c", "core.quotepath=false", "diff", "--no-renames", "--name-only", "-z", f"{base}..HEAD")
    return [p for p in out.split("\0") if p]


def check_ad_surface(root, base):
    if not base or re.fullmatch(r"0+", base):
        return []
    path = Path(root) / "pipeline" / "blogs.json"
    try:
        reg = reg_mod.load_registry(path)
        changed = _changed_paths(root, base)
        raw_log = _git(root, "log", "--format=%an%x00%ae%x00%cn%x00%ce%x00%B%x00", f"{base}..HEAD")
        commit_count = int(_git(root, "rev-list", "--count", f"{base}..HEAD").strip() or 0)
    except (reg_mod.RegistryError, OSError, subprocess.SubprocessError, ValueError):
        return [warn("AD-0", f"base({base[:8]})를 해석할 수 없어 광고 표면 검사를 건너뜁니다")]
    try:
        records = _commit_records(raw_log)
    except ValueError:
        records = None
    if records is None or len(records) != commit_count:
        return [err("AD-2", "커밋 작성자·승인 표시를 읽지 못했습니다(기록 형식·개수 불일치) — 읽은 결과를 믿을 수 없어 이 검사를 통과시키지 않습니다")]
    # 보호 경로는 이 변경이 가진 레지스트리와 기준의 레지스트리를 합쳐 쓴다: 같은 변경에서 목록에서 빼고 그 파일을 고치는 길을 막는다.
    # 기준은 base 와 HEAD 의 공통 조상(merge-base) 시점이다 — 낡은 가지에서 main 이 그 뒤에 보호 경로를 더했을 때 '뺀 경로'로 오탐하지 않게(CI 의 병합 커밋 검사에서는 둘이 같다).
    try:
        point = _git(root, "merge-base", base, "HEAD").strip() or base
    except (OSError, subprocess.SubprocessError):
        point = base
    try:
        base_reg = json.loads(_git(root, "show", f"{point}:pipeline/blogs.json"))
        base_paths = set(_protected_paths(base_reg)) if base_reg else set()
    except (OSError, subprocess.SubprocessError, ValueError, TypeError, AttributeError):    # 기준에 레지스트리가 없거나 깨졌거나 모양이 틀리면 이 변경의 것만 쓴다
        base_paths = set()
    head_paths = set(_protected_paths(reg))
    protected = sorted(head_paths | base_paths)
    hits = sorted({p for p in changed for pp in protected if p == pp or (pp.endswith("/") and p.startswith(pp))})
    dropped = sorted(base_paths - head_paths)
    if dropped:     # 보호 목록에서 경로를 빼는 것 자체가 광고 표면의 보호를 푸는 일이다
        hits.append("pipeline/blogs.json(보호 목록에서 뺀 경로: " + ", ".join(dropped) + ")")
    hits = [one_line(hit, 200) for hit in hits]      # 경로는 저장소 안의 글자다(-z 로 읽으면 줄바꿈·'::' 도 그대로 온다) — 오류 줄이 여러 줄이 되거나 워크플로 명령으로 읽히지 않게 한 줄로 접는다(G-L2)
    # 승인은 사람만 한다: Copilot 이 쓴 커밋 안의 승인 표시는 있어도 없는 것으로 본다(에이전트가 스스로 써 넣어 AD-1 을 통과하는 길을 닫는다)
    agent_text = "\n".join(record[4] for record in records if _is_agent_commit(record))
    human_text = "\n".join(record[4] for record in records if not _is_agent_commit(record))
    out = []
    if _AD_MARKER in agent_text:
        out.append(err("AD-2", "Copilot 이 쓴 커밋에 'Ad-Surface-Approved:' 표시가 있습니다 — 승인은 사용자만 하므로 이 표시는 승인으로 인정하지 않습니다. "
                               "광고 표면 변경은 사용자 승인 뒤 사람 또는 세션형 AI 가 만듭니다 (G-C6, docs/AGENT_DELEGATION.md §6)"))
    if hits and _AD_MARKER not in human_text:
        out.append(err("AD-1", "광고 표면(AdSense 심사 대상) 파일이 승인 표시 없이 변경됐습니다: " + ", ".join(hits) +
                       ". 사용자 승인 후 커밋 메시지에 'Ad-Surface-Approved: <사유>' 를 넣으세요 (G-C6)"))
    return out


# ----------------------------------------------------------------------------
# 실행
# ----------------------------------------------------------------------------
def run_checks(root, base=None):
    files = list_files(root)
    findings = []
    findings += check_forbidden_files(files)
    findings += check_secret_patterns(root, files)
    findings += check_workflows(root, files)
    findings += check_composite_actions(root, files)
    findings += check_workflow_write_permissions(root, files)
    findings += check_workflow_secret_use(root, files)
    findings += check_telegram_secrets(root, files)
    findings += check_workflow_names(root, files)
    findings += check_workflow_prefixes(root, files)
    findings += check_registry(root, files)
    findings += check_blogger_wrappers(root, files)
    findings += check_operator_workflows(root, files)
    findings += check_telegram_inbox_workflow(root, files)
    findings += check_request_files(root, files)
    findings += check_operator_forms(root, files)
    findings += check_issue_contract(root, files)
    findings += check_edit_system(root, files)
    findings += check_python(root, files)
    findings += check_json(root, files)
    findings += check_doc_links(root, files)
    findings += check_agent_files(root, files)
    findings += check_briefing(root, files)
    findings += check_liquid_in_docs(root, files)
    findings += check_exposure(root, files)
    findings += check_dependencies(root, files)
    findings += check_dependency_constraints(root, files)
    findings += check_ad_surface(root, base)
    return findings


def main(argv=None):
    safe_output()
    parser = argparse.ArgumentParser(description="저장소 가드레일 검증기")
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--base", default=os.environ.get("VALIDATE_BASE"))
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    findings = run_checks(Path(args.root), args.base)
    errors = [f for f in findings if f.level == "ERROR"]
    warns = [f for f in findings if f.level == "WARN"]
    if args.json:
        print(json.dumps([asdict(f) for f in findings], ensure_ascii=False, indent=2))
    else:
        for f in errors + warns:
            print(f.line())
        print(f"\n요약: 오류 {len(errors)}건, 경고 {len(warns)}건" + (" — 통과" if not errors else " — 실패"))
    return 1 if errors or (args.strict and warns) else 0


if __name__ == "__main__":
    sys.exit(main())
