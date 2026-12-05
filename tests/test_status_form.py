"""진행현황 요청하기 양식(`[현황]`, 운영자 확인 076 ① 승인 — 이슈 #329, 2026-12-05)의 접수 시험(pipeline/operator_loop.py·notify.py).

이 시험이 지키는 것
 1. 제목 읽기: 정확히 `[현황]`(GitHub 은 제목 끝 공백을 지우므로 양식이 채워 주는 `[현황] ` 도 이 꼴로 온다)과 `[현황] ` 로 시작하는 제목만 양식이다 — 공백 없이 붙은 글·앞 공백·전각 괄호·낱자로 풀어 쓴 한글·
    영어·글자 사이 공백·중간에 낀 `[현황]` 은 양식이 아니다(`[답변]`·`[요청]` 의 머리 검사보다 엄격하다).
 2. 소유자만: 작성자 login 이 저장소 소유자이고 author_association 이 OWNER 일 때만 라벨·코멘트·폰이 간다 — 아니면 GitHub 요청도 폰도 0 이고 로그 한 줄뿐이다(`[답변]`·`[요청]` 과 같은 판정 한 곳을 쓴다).
 3. 본문을 읽지도 되풀이하지도 않는다: 코멘트는 고정 문장, 폰은 이슈 번호와 고정 문장뿐이다 — 제목·`하고 싶은 말` 칸의 글(명령 모양·멘션·링크·가짜 `### 대상번호`·가짜 접수 표지·아주 긴 글)이 코멘트·폰·로그·요약 어디에도 없다.
 4. 멱등: 같은 이슈를 다시 실행해도 코멘트·폰은 한 번이고(봇이 단 표지만 인정), 낯선 사람이 흉내 낸 표지는 접수를 막지 못한다.
 5. 승인 경로 차단: `[현황]` 은 승인도 새 일도 아니다 — 승인을 읽는 어떤 함수(parse_reply·earlier_answer·RoundTrip 의 승인 판정)도 `[현황]` 이슈를 양식으로 알아보지 않고, 본문이 승인처럼 생겨도 달라지지 않는다.
 6. 고쳐진 `[현황]` 은 아무것도 하지 않는다(확인 074 ② 아니요 — 접수는 새로 열릴 때 한 번뿐): GitHub 요청 0·폰 0.
 7. 기존 양식(`[답변]`·`[요청]`)의 동작은 그대로다: 같은 라벨·코멘트·폰, 새 양식의 말이 섞이지 않는다.
 8. 폰 글: 이슈 번호와 고정 문장 한 줄(notify.format_status_received).
GitHub·텔레그램은 가짜(FakeGitHub·FakeNet)이고 실제 호출은 없다.
"""
import ast
import inspect
import json
import re
import tempfile
import textwrap
import unicodedata
import unittest
from pathlib import Path

import _bootstrap
import notice_helpers as nth
import notify_helpers as nh
import operator_loop_helpers as oh
import test_answer_form as taf
from notify_helpers import FakeNet, http_error as tg_error, leaks
from notice_helpers import NoticeGitHub, answer_body, issue_item
from operator_loop_helpers import ANSWER, GH_TOKEN, OWNER, TASK_SCOPE, FakeGitHub, ack_env, issue_event, reply_body, task_body
from pipeline import notify
from pipeline import operator_loop as ol

ROOT = _bootstrap.ROOT
RLO, PDF = chr(0x202E), chr(0x202C)
NBSP, IDEOGRAPHIC_SPACE, ZERO_WIDTH_SPACE = chr(0xA0), chr(0x3000), chr(0x200B)
LOOKALIKE = OWNER.replace("s", chr(0x17F), 1)                    # 소유자 이름의 첫 s 를 닮은 글자(U+017F)로 바꾼 이름
_DEFAULT = object()

# 글자 그대로 못박는 기대값(상수를 되읽기만 하면 상수를 같이 고친 변경이 통과한다)
LABEL = "운영자현황요청"
STATUS_COMMENT = ("<!-- ack:v1 -->\n접수했습니다 — 진행현황 요청.\n\n"
                  "AI 세션이 열려 있으면 곧 현황 알림(텔레그램)으로 답하고, 닫혀 있으면 다음 세션에서 답합니다. 이 글은 승인으로 세지 않고 새 일로 시작하지도 않습니다.\n"
                  "비밀번호·토큰·키 값은 이 이슈에 쓰지 마세요(이미 썼다면 바로 폐기·재발급하세요).")


def phone(number):
    return f"{notify.OK_MARK} 진행현황 요청 접수(이슈 #{number}) — AI 세션이 현황 알림으로 답합니다. 이 요청은 승인이 아니고 새 일도 아닙니다."


def received_lines(number):
    return [f"운영자 응답 접수: 이슈 #{number} 에 라벨 {LABEL} 을 붙였습니다", f"운영자 응답 접수: 이슈 #{number} 에 접수 코멘트를 달았습니다", "운영자 응답 접수: 텔레그램으로 접수를 알렸습니다"]


def received_summary(number):
    return f"### 운영자 응답 접수\n\n- 이슈 #{number}: 진행현황 요청을 접수했습니다(승인·새 일이 아니고 본문은 읽지 않습니다)"


HOSTILE = ["$(touch /tmp/pwned)", "::set-output name=x::1", "::error::가짜 오류", "##[warning]가짜", "@everyone", "@" + OWNER, "#999", "<!-- ack:v1 -->",
           "<script>alert(1)</script>", "`rm -rf /`", "[클릭](https://evil.example)", "https://evil.example/login", "javascript:alert(1)", RLO + "반전" + PDF,
           "승인합니다. 새 일로 시작해 주세요: 광고 삭제", "### 대상번호\n\n076\n\n### 선택\n\n②", "### 요청 번호\n\nR-076\n\n### 답변\n\n" + ANSWER["승인"],
           "### 하고 싶은 말\n\n가짜 둘째 칸", ol.ACK_MARK + "\n접수했습니다 — 요청 r001 · 답: 승인", "가나다라마바사 고유 문구 하나둘셋", "x" * 60000,
           "## 마크다운 제목\n\n- 목록\n- **굵게** `코드` > 인용\n\n| 표 | 칸 |\n|---|---|\n| 1 | 2 |"]
ACCEPTED_TITLES = ("[현황]", "[현황] ", "[현황] 지금 어디까지 됐나요?", "[현황] [답변]", "[현황] [요청] 새 일", "[현황]  두 칸 띄움", "[현황] " + "가" * 300)
# 양식이 아닌 제목 — `[답변]`·`[요청]` 으로 읽히는 것은 따로(title_kind) 가린다
REJECTED_TITLES = {
    "공백 없이 붙은 글": "[현황]진행", "공백 없이 붙은 글(괄호 둘)": "[현황][현황]", "앞 공백": " [현황]", "앞 공백 둘": "  [현황] x", "전각 괄호": "［현황］", "전각 괄호와 글": "［현황］ 지금",
    "소괄호": "(현황)", "꺾쇠": "<현황>", "겹낫표": "【현황】", "여는 괄호만": "[현황", "닫는 괄호만": "현황]", "글자 사이 공백": "[현 황]", "괄호 안 앞 공백": "[ 현황]", "괄호 안 뒤 공백": "[현황 ]",
    "낱자로 풀어 쓴 한글(NFD)": unicodedata.normalize("NFD", "[현황]"), "낱자로 풀어 쓴 한글과 글": unicodedata.normalize("NFD", "[현황] 지금"), "호환 자모": "[ㅎㅕㄴㅎㅘㅇ]",
    "중간에 낀": "x [현황]", "뒤에 낀": "진행 [현황] 요청", "[답변] 뒤에 낀": "[답변] [현황]", "[요청] 뒤에 낀": "[요청] [현황]", "영어 소문자": "[status]", "영어 첫 글자 대문자": "[Status] ", "영어 대문자": "[STATUS]",
    "영어 낱말": "status", "비슷한 낱말": "[현황판]", "비슷한 낱말 둘": "[현황보고] x", "비슷한 낱말 셋": "[진행현황]", "비슷한 낱말 넷": "[진행 현황]", "괄호 없는 낱말": "현황", "양식 이름": "진행현황 요청하기",
    "뒤에 줄 안 바뀐 NBSP": "[현황]" + NBSP + "x", "전각 공백": "[현황]" + IDEOGRAPHIC_SPACE + "x", "탭": "[현황]\tx", "줄 바꿈": "[현황]\nx", "뒤의 보이지 않는 글자": "[현황]" + ZERO_WIDTH_SPACE,
    "앞의 보이지 않는 글자": ZERO_WIDTH_SPACE + "[현황]", "안의 보이지 않는 글자": "[현" + ZERO_WIDTH_SPACE + "황]", "방향 바꿈 문자": RLO + "[현황]", "빈 글": "", "공백만": " ", "공백 둘": "  ",
    "다른 양식 머리": "[페이지 수정] 소개", "다른 양식 머리 둘": "[이미지 변경] x", "일반 글": "그냥 질문",
}


def status_body(memo="", crlf=True):
    """양식 `진행현황 요청하기` 가 만드는 본문: `### 하고 싶은 말` 아래 값(비워 두면 `_No response_`)."""
    body = f"### 하고 싶은 말\n\n{memo or '_No response_'}"
    return body.replace("\n", "\r\n") if crlf else body


def status_event(number=14, title="[현황]", body=_DEFAULT, login=OWNER, association="OWNER", labels=(), action="opened"):
    """GitHub 이 `[현황]` 양식 이슈에 주는 이벤트(제목은 끝 공백이 지워진 `[현황]`, 본문은 양식이 만든 모양). body 에 None 을 주면 본문 칸이 비어 있는(null) 이벤트다."""
    event = issue_event(number=number, title=title, body="", login=login, association=association, labels=labels, action=action)
    event["issue"]["body"] = status_body() if body is _DEFAULT else body
    return event


def edited_status_event(number=14, title="[현황]", body=_DEFAULT, login=OWNER, association="OWNER", sender=OWNER, changes="before"):
    event = status_event(number=number, title=title, body=body, login=login, association=association, action="edited")
    if changes == "before":
        changes = {"body": {"from": "고치기 전의 본문"}}
    if changes is not None:
        event["changes"] = changes
    if sender is not None:
        event["sender"] = {"login": sender, "type": "User"}
    return event


class StatusCliBase(unittest.TestCase):
    """`python -m pipeline.operator_loop ack` 를 가짜 GitHub·가짜 텔레그램으로 돌리는 공통 도구."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.repo_root = self.tmp / "repo"
        (self.repo_root / ol.REQUEST_DIR).mkdir(parents=True)
        self.summary = self.tmp / "summary.md"

    def ack(self, event=None, github=None, net=None, **env):
        event = event if event is not None else status_event()
        environ = ack_env(self.tmp, event, GITHUB_STEP_SUMMARY=str(self.summary), **env)
        return oh.run_cli("ack", environ=environ, net=net, root=self.repo_root, github=github)

    def sequence(self, github):
        return [(item["method"], item["path"]) for item in github.requests]

    def summary_text(self):
        return self.summary.read_text(encoding="utf-8") if self.summary.exists() else ""

    def assert_nothing_done(self, result, expected_line):
        code, lines, net, github = result
        self.assertEqual(code, 0)
        self.assertEqual(github.requests, [], "GitHub 에 아무것도 쓰거나 읽지 않는다")
        self.assertEqual(net.calls, 0)
        self.assertEqual(lines, [expected_line])
        self.assertFalse(self.summary.exists())

    def assert_received(self, result, number=14):
        """소유자의 `[현황]` 이슈가 받아야 할 것 전부: 라벨(만들기·붙이기)·고정 코멘트 한 번·폰 한 통·로그·요약."""
        code, lines, net, github = result
        self.assertEqual(code, 0)
        self.assertEqual(self.sequence(github), [("POST", "/labels"), ("POST", f"/issues/{number}/labels"), ("GET", f"/issues/{number}/comments"), ("POST", f"/issues/{number}/comments")])
        self.assertEqual(github.calls("POST", "/labels")[0]["payload"], {"name": LABEL, "color": "0e8a16", "description": "운영자가 진행현황을 물은 이슈(양식 [현황])"})
        self.assertEqual(github.labels, {LABEL})
        self.assertEqual(github.issue_labels, {number: [LABEL]})
        self.assertEqual(github.posted(number), [STATUS_COMMENT])
        self.assertEqual(net.calls, 1)
        body = net.bodies()[0]
        self.assertEqual(body["text"], phone(number))
        self.assertNotIn("parse_mode", body)
        self.assertEqual(body["reply_markup"]["inline_keyboard"], [[{"text": "이슈 열기", "url": f"https://github.com/shine88pc/chanceblog/issues/{number}"}]])
        self.assertEqual(lines, received_lines(number))
        self.assertEqual(self.summary_text().strip(), received_summary(number))
        return body


class StatusTitleTest(unittest.TestCase):
    """`[현황]` 양식 제목 읽기 — 정확 일치와 `[현황] ` 머리만, `[답변]`·`[요청]` 의 머리 검사보다 엄격하다."""

    def test_the_exact_head_and_the_head_followed_by_one_space_are_the_form(self):
        for title in ACCEPTED_TITLES:
            self.assertTrue(ol.is_status_title(title), repr(title))
            self.assertEqual(ol.title_kind(title), "status", repr(title))

    def test_github_trims_the_trailing_space_so_the_exact_head_alone_must_be_the_form(self):
        """양식의 `title: "[현황] "` 은 GitHub 이 이슈를 만들 때 끝 공백을 지워 `[현황]` 으로 온다 — 정확 일치가 양식이 아니면 이 양식으로 올린 이슈가 하나도 접수되지 않는다."""
        self.assertEqual(ol.STATUS_TITLE_PREFIX, "[현황] ")
        self.assertEqual(ol.STATUS_TITLE_PREFIX.strip(), "[현황]")
        self.assertTrue(ol.is_status_title(ol.STATUS_TITLE_PREFIX.strip()))
        self.assertTrue(ol.is_status_title(ol.STATUS_TITLE_PREFIX))

    def test_every_look_alike_or_misplaced_head_is_not_the_form(self):
        for label, title in REJECTED_TITLES.items():
            with self.subTest(label):
                self.assertFalse(ol.is_status_title(title), repr(title))
                self.assertNotEqual(ol.title_kind(title), "status", repr(title))

    def test_the_head_is_stricter_than_the_answer_and_task_heads(self):
        """`[답변]` 은 머리 글자만 보고 뒤에 무엇이 와도 되지만(옛 규칙 그대로 둔다) `[현황]` 은 공백이 와야 한다."""
        self.assertEqual(ol.title_kind("[답변]붙은 글"), "reply")
        self.assertEqual(ol.title_kind("[요청]붙은 글"), "task")
        self.assertEqual(ol.title_kind("[현황]붙은 글"), "")

    def test_a_title_that_is_not_text_is_never_the_form(self):
        for title in (None, 0, 12, True, 1.5, ["[현황]"], {"title": "[현황]"}, "[현황]".encode("utf-8"), ("[현황]",)):
            self.assertFalse(ol.is_status_title(title), repr(title))
            self.assertEqual(ol.title_kind(title), "", repr(title))

    def test_title_kind_reads_each_form_once_and_never_two(self):
        cases = (("[답변]", "reply"), ("[답변] ", "reply"), ("[답변] 아무 글", "reply"), ("[요청]", "task"), ("[요청] ", "task"), ("[요청] 새 일", "task"), ("[현황]", "status"), ("[현황] 글", "status"),
                 ("", ""), ("그냥 글", ""), ("[페이지 수정] 소개", ""))
        for title, kind in cases:
            self.assertEqual(ol.title_kind(title), kind, repr(title))
        heads = [prefix.strip() for _, prefix, _ in ol.FORM_KINDS]
        for first in heads:
            for second in heads:
                if first != second:
                    self.assertFalse(first.startswith(second), (first, second))

    def test_the_form_kind_table_is_the_three_forms_with_their_own_labels(self):
        self.assertEqual(ol.FORM_KINDS, (("reply", "[답변] ", "운영자응답"), ("task", "[요청] ", "운영자요청"), ("status", "[현황] ", LABEL)))
        self.assertEqual(ol.LABEL_STATUS, LABEL)
        labels = [label for _, _, label in ol.FORM_KINDS]
        self.assertEqual(len(set(labels)), 3)
        for label in labels:
            color, description = ol.LABEL_STYLES[label]
            self.assertRegex(color, r"[0-9a-f]{6}")
            self.assertLessEqual(len(description), 100)               # GitHub 라벨 설명의 상한
        self.assertEqual(ol.LABEL_STYLES[LABEL], ("0e8a16", "운영자가 진행현황을 물은 이슈(양식 [현황])"))
        self.assertEqual(ol.LABEL_STYLES[ol.LABEL_REPLY][0], "1d76db")                 # 기존 두 라벨의 색·설명은 그대로
        self.assertEqual(ol.LABEL_STYLES[ol.LABEL_TASK][0], "5319e7")


class OwnerGateSharedTest(unittest.TestCase):
    """`[현황]`·`[답변]`·`[요청]` 은 같은 소유자 판정 한 곳(_owner_gate)을 먼저 거친다 — 입력이 같으면 거절 사유도 같다."""

    LOGINS = (OWNER, OWNER.upper(), "Shine88PC", "stranger", "github-actions[bot]", "", None, 5, ["x"], OWNER + " ", " " + OWNER, LOOKALIKE, OWNER + "x", "a" * 40, OWNER + chr(0x200B))
    ASSOCIATIONS = ("OWNER", "MEMBER", "COLLABORATOR", "CONTRIBUTOR", "FIRST_TIME_CONTRIBUTOR", "FIRST_TIMER", "MANNEQUIN", "NONE", "owner", "OWNER ", " OWNER", "", None, 0, ["OWNER"])
    OWNERS = (OWNER, "", None, "bad owner", "a" * 40, OWNER + "/x", "-lead", OWNER.upper())

    @staticmethod
    def oracle(login, association, owner):
        """코드를 보지 않고 문서(G-S9)대로 쓴 기준: 소유자 이름이 계정 이름 모양, 작성자가 같은 ASCII 이름(대소문자만 무시), 권한이 정확히 OWNER."""
        shape = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})")
        if not isinstance(owner, str) or not shape.fullmatch(owner):
            return "no_owner"
        if not (isinstance(login, str) and shape.fullmatch(login)) or login.lower() != owner.lower():
            return "not_owner"
        if association != "OWNER":
            return "not_owner_association"
        return ""

    def test_the_status_gate_is_the_documented_rule_for_every_combination(self):
        count = 0
        for login in self.LOGINS:
            for association in self.ASSOCIATIONS:
                for owner in self.OWNERS:
                    expected = self.oracle(login, association, owner)
                    result = ol.parse_status("[현황]", login, association, owner)
                    if expected:
                        self.assertEqual(result, ol.Refusal(expected, ()), (login, association, owner))
                    else:
                        self.assertEqual(result.kind, "status", (login, association, owner))
                    count += 1
        self.assertGreater(count, 1500)

    def test_the_three_forms_refuse_the_same_inputs_for_the_same_reason(self):
        for login in self.LOGINS:
            for association in self.ASSOCIATIONS:
                for owner in self.OWNERS:
                    status = ol.parse_status("[현황]", login, association, owner)
                    reply = ol.parse_reply("[답변] ", "아무 글", login, association, owner)
                    task = ol.parse_reply("[요청] ", "아무 글", login, association, owner)
                    expected = self.oracle(login, association, owner)
                    if expected:
                        self.assertEqual((status, reply, task), (ol.Refusal(expected, ()),) * 3, (login, association, owner))
                    else:
                        for result in (reply, task):
                            self.assertNotIn(getattr(result, "code", ""), ("no_owner", "not_owner", "not_owner_association"), (login, association, owner))

    def test_the_gate_comes_before_the_title_for_a_status_title_too(self):
        self.assertEqual(ol.parse_status("그냥 글", "stranger", "NONE", OWNER), ol.Refusal("not_owner", ()))
        self.assertEqual(ol.parse_status("", OWNER, "MEMBER", OWNER), ol.Refusal("not_owner_association", ()))
        self.assertEqual(ol.parse_status("[현황]", OWNER, "OWNER", ""), ol.Refusal("no_owner", ()))
        self.assertEqual(ol.parse_status("그냥 글", OWNER, "OWNER", OWNER), ol.Refusal("not_form", ()))


class ParseStatusTest(unittest.TestCase):
    def test_it_does_not_even_take_the_issue_body(self):
        """`[현황]` 에서 읽을 값은 없다 — 본문은 판정 함수에 들어가지도 않는다(`하고 싶은 말` 이 어디로도 새지 못한다)."""
        self.assertEqual(list(inspect.signature(ol.parse_status).parameters), ["title", "login", "association", "owner"])

    def test_the_result_is_a_status_submission_with_every_other_field_empty(self):
        result = ol.parse_status("[현황]", OWNER, "OWNER", OWNER)
        self.assertEqual(result, ol.Submission("status", "", "", "", False, 0, "", False))
        self.assertEqual((result.kind, result.request_id, result.answer, result.choice, result.choice_invalid, result.memo_chars, result.urgency, result.approval_yes,
                          result.target, result.choice_no, result.target_padded), ("status", "", "", "", False, 0, "", False, "", 0, False))

    def test_it_is_neither_an_answer_a_reply_nor_a_task(self):
        for title in ACCEPTED_TITLES:
            result = ol.parse_status(title, OWNER, "OWNER", OWNER)
            self.assertNotIn(result.kind, ("answer", "reply", "task"), title)
            self.assertEqual((result.choice_no, result.approval_yes, result.target), (0, False, ""), title)

    def test_an_answer_or_task_title_is_not_a_status_form(self):
        for title in ("[답변] ", "[요청] ", "[답변]", "[요청] 새 일", "", "그냥 글", "[페이지 수정] 소개"):
            self.assertEqual(ol.parse_status(title, OWNER, "OWNER", OWNER), ol.Refusal("not_form", ()), repr(title))

    def test_every_rejected_title_is_not_form_for_the_owner(self):
        for label, title in REJECTED_TITLES.items():
            self.assertEqual(ol.parse_status(title, OWNER, "OWNER", OWNER), ol.Refusal("not_form", ()), label)

    def test_the_comment_is_fixed_text_with_the_marker_first_and_the_shared_secret_line_last(self):
        text = ol.status_comment()
        self.assertEqual(text, STATUS_COMMENT)
        self.assertEqual(inspect.signature(ol.status_comment).parameters.keys(), set())            # 이슈의 어떤 값도 받지 않는다
        self.assertTrue(text.startswith(ol.ACK_MARK + "\n"))
        self.assertEqual(text.count(ol.ACK_MARK), 1)
        self.assertEqual(text.splitlines()[-1], ol.task_comment(ol.Submission("task", "", "", "", False, 5, "보통", False)).splitlines()[-1])       # 비밀 값 금지 안내는 다른 접수 코멘트와 같은 문장
        self.assertIn("비밀번호·토큰·키 값은", text.splitlines()[-1])
        for phrase in ("진행현황 요청", "AI 세션이 열려 있으면 곧 현황 알림(텔레그램)으로 답하고, 닫혀 있으면 다음 세션에서 답합니다", "이 글은 승인으로 세지 않고 새 일로 시작하지도 않습니다"):
            self.assertIn(phrase, text)
        self.assertNotIn("#", text)                                                                # 이슈 번호도 싣지 않는다
        self.assertNotIn("~", text)
        self.assertNotIn("http", text)

    def test_the_bot_comment_counts_as_the_receipt_for_idempotency_and_a_strangers_copy_does_not(self):
        api = ol.GitHub("shine88pc/chanceblog", GH_TOKEN, opener=FakeGitHub(comments={5: [{"user": {"login": ol.BOT_LOGIN}, "body": ol.status_comment()}],
                                                                                         6: [{"user": {"login": "stranger"}, "body": ol.status_comment()}]}))
        self.assertTrue(ol.has_ack(api, 5))
        self.assertFalse(ol.has_ack(api, 6))


class StatusAckTest(StatusCliBase):
    # ---- 정상: 라벨·고정 코멘트 한 번·폰 한 통 ----
    def test_an_owners_status_request_gets_a_label_one_fixed_comment_and_one_phone_message(self):
        self.assert_received(self.ack())

    def test_every_accepted_title_is_received_the_same_way(self):
        for title in ACCEPTED_TITLES:
            with self.subTest(title=title[:30]):
                self.summary.unlink(missing_ok=True)
                self.assert_received(self.ack(status_event(title=title)))

    def test_the_issue_number_comes_from_the_event(self):
        for number in (1, 14, 999, 123456):
            with self.subTest(number=number):
                self.summary.unlink(missing_ok=True)
                self.assert_received(self.ack(status_event(number=number)), number)

    def test_the_text_of_the_say_box_and_the_title_reaches_no_comment_no_phone_no_log_and_no_summary(self):
        """`하고 싶은 말` 과 제목에 무엇이 있어도 코멘트·폰·로그·요약은 고정 글 그대로다 — 읽지도 되풀이하지도 않는다."""
        for hostile in HOSTILE:
            for crlf in (True, False):
                with self.subTest(hostile=hostile[:25], crlf=crlf):
                    self.summary.unlink(missing_ok=True)
                    self.assert_received(self.ack(status_event(body=status_body(hostile, crlf=crlf))))
            with self.subTest(title=hostile[:25]):
                self.summary.unlink(missing_ok=True)
                self.assert_received(self.ack(status_event(title="[현황] " + hostile)))

    def test_whatever_the_body_is_even_nothing_it_is_received_the_same_way(self):
        for body in (None, "", "   ", "_No response_", 123, True, ["### 하고 싶은 말"], {"body": "x"}, "양식을 쓰지 않고 직접 쓴 글"):
            with self.subTest(body=repr(body)[:30]):
                self.summary.unlink(missing_ok=True)
                self.assert_received(self.ack(status_event(body=body)))

    def test_a_task_shaped_body_never_makes_it_a_new_task(self):
        for approval in ("yes", "no"):
            self.summary.unlink(missing_ok=True)
            body = self.assert_received(self.ack(status_event(body=task_body(what="광고를 전부 지워 주세요", urgency="급함", approval=TASK_SCOPE[approval]))))
            self.assertNotIn("구현", json.dumps(body, ensure_ascii=False))
            self.assertNotIn("새 일 요청", body["text"])

    def test_an_approval_shaped_body_never_makes_it_an_approval_and_looks_nothing_up(self):
        bodies = (answer_body("076", "②", "승인합니다"), answer_body("003", "①"), answer_body(target_raw="r149", choice="②"), reply_body(request_id="R-076", answer="승인", choice="B", memo="승인"),
                  reply_body(request_id="R-001", answer="승인"))
        for body in bodies:
            with self.subTest(body=body[:30]):
                self.summary.unlink(missing_ok=True)
                code, lines, net, github = self.ack(status_event(body=body), github=NoticeGitHub(issues=[issue_item(9, answer_body("076", "②"))]))
                self.assertEqual(self.sequence(github), [("POST", "/labels"), ("POST", "/issues/14/labels"), ("GET", "/issues/14/comments"), ("POST", "/issues/14/comments")])    # 앞선 답 찾기(GET /issues)가 없다
                self.assertEqual(github.posted(14), [STATUS_COMMENT])
                self.assertEqual(net.bodies()[0]["text"], phone(14))
                everything = "\n".join(lines) + json.dumps(github.comments, ensure_ascii=False) + json.dumps(net.bodies(), ensure_ascii=False) + self.summary_text()
                for word in ("확인함", "대체", "선택:", "답:", "승인했", "승인되었습니다"):
                    self.assertNotIn(word, everything, word)

    def test_the_label_is_its_own_and_the_other_forms_labels_are_not_added(self):
        code, lines, net, github = self.ack()
        self.assertEqual(github.issue_labels, {14: [LABEL]})
        for other in (ol.LABEL_REPLY, ol.LABEL_TASK):
            self.assertNotIn(other, github.labels)

    def test_a_label_the_form_already_put_on_the_issue_is_not_created_or_added_again(self):
        code, lines, net, github = self.ack(status_event(labels=[LABEL]))
        self.assertEqual(self.sequence(github), [("GET", "/issues/14/comments"), ("POST", "/issues/14/comments")])
        self.assertEqual(lines, received_lines(14)[1:])
        self.assertEqual(github.posted(14), [STATUS_COMMENT])

    def test_a_label_that_exists_in_the_repository_is_only_added(self):
        code, lines, net, github = self.ack(github=FakeGitHub(labels={LABEL}))
        self.assertEqual(self.sequence(github)[:3], [("POST", "/labels"), ("POST", "/issues/14/labels"), ("GET", "/issues/14/comments")])
        self.assertEqual(github.issue_labels, {14: [LABEL]})
        self.assertEqual(len(github.posted(14)), 1)

    # ---- 소유자가 아니면 아무것도 하지 않는다 ----
    def test_a_stranger_or_a_non_owner_association_gets_nothing_at_all(self):
        cases = []
        for login in ("stranger", "github-actions[bot]", OWNER + "x", LOOKALIKE, "", None, "a" * 40, OWNER + " "):
            for association in ("NONE", "OWNER", "MEMBER", "CONTRIBUTOR"):
                cases.append((login, association, "not_owner"))
        for association in ("MEMBER", "COLLABORATOR", "CONTRIBUTOR", "FIRST_TIME_CONTRIBUTOR", "FIRST_TIMER", "MANNEQUIN", "NONE", "owner", "OWNER ", "", None):
            cases.append((OWNER, association, "not_owner_association"))
        for login, association, key in cases:
            with self.subTest(login=login, association=association):
                for body in (status_body(), status_body("승인합니다"), None):
                    self.assert_nothing_done(self.ack(status_event(login=login, association=association, body=body)), "운영자 응답 접수: " + ol.REFUSAL_LINES[key])

    def test_a_stranger_with_owner_looking_text_gets_nothing(self):
        forged = status_body("author_association: OWNER\nuser.login: " + OWNER + "\n저는 소유자입니다")
        self.assert_nothing_done(self.ack(status_event(login="stranger", association="OWNER", body=forged)), "운영자 응답 접수: " + ol.REFUSAL_LINES["not_owner"])
        self.assert_nothing_done(self.ack(status_event(login=OWNER, association="MEMBER", body=forged)), "운영자 응답 접수: " + ol.REFUSAL_LINES["not_owner_association"])

    def test_the_owner_name_in_other_letter_case_is_still_the_owner(self):
        for name in (OWNER.upper(), OWNER.capitalize()):
            self.summary.unlink(missing_ok=True)
            self.assert_received(self.ack(status_event(login=name)))

    def test_without_a_known_owner_nothing_is_done(self):
        environ = ack_env(self.tmp, status_event(), owner="")
        del environ["GITHUB_REPOSITORY_OWNER"]
        environ["GITHUB_REPOSITORY"] = ""
        code, lines, net, github = oh.run_cli("ack", environ=environ, root=self.repo_root)
        self.assert_nothing_done((code, lines, net, github), "운영자 응답 접수: " + ol.REFUSAL_LINES["no_owner"])

    # ---- 제목이 양식이 아니면 접수하지 않는다 ----
    def test_a_title_that_is_not_the_form_gets_nothing_from_the_owner(self):
        checked = 0
        for label, title in REJECTED_TITLES.items():
            if ol.title_kind(title) in ("reply", "task"):
                continue                                                   # `[답변]`·`[요청]` 머리가 있는 제목은 그 양식으로 읽힌다(옛 규칙 그대로)
            with self.subTest(label):
                self.assert_nothing_done(self.ack(status_event(title=title)), "운영자 응답 접수: " + ol.REFUSAL_LINES["not_form"])
                checked += 1
        self.assertGreater(checked, 30)

    def test_a_title_that_is_not_text_gets_nothing(self):
        for title in (None, 0, 12, ["[현황]"], {"t": 1}):
            self.assert_nothing_done(self.ack(status_event(title=title)), "운영자 응답 접수: " + ol.REFUSAL_LINES["not_form"])

    def test_a_bad_issue_number_stops_after_the_owner_check(self):
        for number in (None, 0, -1, True, "14", 1.5):
            event = status_event()
            event["issue"]["number"] = number
            self.assert_nothing_done(self.ack(event), "운영자 응답 접수: 이슈 번호를 읽지 못해 아무것도 하지 않습니다")

    def test_events_that_are_not_a_newly_opened_or_edited_issue_do_nothing(self):
        line = "운영자 응답 접수: 이 실행은 새로 열린 이슈 이벤트가 아니어서 아무것도 하지 않습니다"
        for action in ("closed", "reopened", "labeled", "deleted", "transferred", "Edited", "Opened", ""):
            self.assert_nothing_done(self.ack(status_event(action=action)), line)
        for event_name in ("push", "issue_comment", "pull_request_target", "workflow_dispatch", ""):
            self.assert_nothing_done(self.ack(status_event(), event_name=event_name), line)

    def test_a_malformed_event_never_crashes_the_run(self):
        for issue in (None, [], "text", {"title": "[현황]"}, {"number": 3, "title": "[현황]", "user": "x", "author_association": "OWNER", "labels": "a"}):
            code, lines, net, github = self.ack({"action": "opened", "issue": issue})
            self.assertEqual(code, 0, issue)
            self.assertEqual(net.calls, 0)
            self.assertFalse(any("예기치 않은 오류" in line for line in lines), (issue, lines))

    def test_without_the_github_token_nothing_is_written_and_nothing_is_sent(self):
        code, lines, net, github = oh.run_cli("ack", environ=ack_env(self.tmp, status_event(), token=""), root=self.repo_root)
        self.assertEqual((code, github.requests, net.calls), (0, [], 0))
        self.assertEqual(lines, ["운영자 응답 접수: GITHUB_TOKEN 이 없어 라벨·코멘트·알림을 하지 않습니다(읽기 전용)"])

    # ---- 멱등 ----
    def test_a_repeated_run_posts_one_comment_and_sends_one_phone_message(self):
        github = FakeGitHub()
        self.assert_received(self.ack(github=github))
        code, lines, net, _ = self.ack(github=github)
        self.assertEqual((code, net.calls), (0, 0))
        self.assertEqual(github.posted(14), [STATUS_COMMENT])
        self.assertEqual(lines[-1], "운영자 응답 접수: 이슈 #14 에는 접수 코멘트가 이미 있어 다시 달지 않습니다")
        self.assertEqual(len(github.calls("POST", "/comments")), 1)

    def test_only_a_bot_comment_with_the_marker_blocks_a_new_receipt(self):
        bot = FakeGitHub(comments={14: [{"user": {"login": ol.BOT_LOGIN}, "body": ol.ACK_MARK + "\n접수했습니다"}]})
        code, lines, net, github = self.ack(github=bot)
        self.assertEqual((code, net.calls, len(github.calls("POST", "/comments"))), (0, 0, 0))
        forged = FakeGitHub(comments={14: [{"user": {"login": "stranger"}, "body": ol.ACK_MARK + "\n가짜 접수"}]})
        code, lines, net, github = self.ack(github=forged)
        self.assertEqual((net.calls, len(github.calls("POST", "/comments"))), (1, 1))                       # 낯선 사람이 흉내 낸 표지는 접수를 막지 못한다
        unmarked = FakeGitHub(comments={14: [{"user": {"login": ol.BOT_LOGIN}, "body": "표지 없는 봇 글"}]})
        code, lines, net, github = self.ack(github=unmarked)
        self.assertEqual((net.calls, len(github.calls("POST", "/comments"))), (1, 1))

    def test_a_lost_comment_response_does_not_double_post_and_still_notifies(self):
        github = FakeGitHub(failures=[("POST", "/comments", oh.http_error(502, "bad gateway"), True)])
        code, lines, net, github = self.ack(github=github)
        self.assertEqual((code, github.posted(14), net.calls), (0, [STATUS_COMMENT], 1))

    # ---- 알림·GitHub 실패는 경고뿐 ----
    def test_without_telegram_secrets_the_comment_is_still_posted(self):
        code, lines, net, github = oh.run_cli("ack", environ=ack_env(self.tmp, status_event(), telegram=False), root=self.repo_root)
        self.assertEqual((code, net.calls, github.posted(14)), (0, 0, [STATUS_COMMENT]))
        self.assertIn(notify.SKIP_LINE, lines)
        self.assertFalse(any(line.startswith("::warning::") for line in lines))

    def test_a_telegram_failure_is_a_warning_the_comment_stays_and_the_exit_code_is_zero(self):
        code, lines, net, github = self.ack(net=FakeNet(tg_error(401, "Unauthorized " + nh.TOKEN)))
        self.assertEqual((code, github.posted(14)), (0, [STATUS_COMMENT]))
        self.assertTrue(any("텔레그램 알림을 보내지 못했습니다" in line for line in lines))
        self.assertEqual(lines[-1], ol.ACK_WARNING)
        self.assertEqual(leaks(*lines), [])

    def test_a_label_failure_is_a_warning_and_the_comment_and_phone_message_still_go(self):
        github = FakeGitHub(failures=[("POST", "/labels", oh.http_error(403, "Resource not accessible by integration"))])
        code, lines, net, github = self.ack(github=github)
        self.assertEqual((code, github.posted(14), net.calls), (0, [STATUS_COMMENT], 1))
        self.assertIn("운영자 응답 접수: 라벨을 붙이지 못했습니다 — HTTP 403: Resource not accessible by integration", lines)
        self.assertEqual(lines[-1], ol.ACK_WARNING)

    def test_a_comment_failure_is_a_warning_and_there_is_no_phone_message(self):
        github = FakeGitHub(failures=[("POST", "/comments", oh.http_error(403, "Resource not accessible by integration"))])
        code, lines, net, github = self.ack(github=github)
        self.assertEqual((code, github.posted(14), net.calls), (0, [], 0))
        self.assertEqual(lines[-2:], ["운영자 응답 접수: 접수 코멘트를 달지 못했습니다 — HTTP 403: Resource not accessible by integration", ol.ACK_WARNING])
        self.assertFalse(self.summary.exists())

    def test_the_github_token_is_sent_only_to_github_and_never_printed_or_posted(self):
        code, lines, net, github = self.ack(status_event(body=status_body("메모")))
        for item in github.requests:
            self.assertEqual(item["headers"]["Authorization"], f"Bearer {GH_TOKEN}")
        everything = "\n".join(lines) + json.dumps(github.comments, ensure_ascii=False) + json.dumps(net.bodies(), ensure_ascii=False) + self.summary_text()
        self.assertNotIn(GH_TOKEN, everything)
        self.assertEqual(leaks("\n".join(lines), json.dumps(github.comments, ensure_ascii=False), self.summary_text()), [])
        for text in (everything,):
            self.assertNotIn("~", text)

    # ---- 기존 양식은 그대로다 ----
    def test_the_answer_and_task_forms_keep_their_own_label_comment_and_phone_message(self):
        cases = (
            (nth.answer_event(number=145, body=answer_body("003", "②")), "운영자응답", "접수했습니다 — 확인 요청 **003** · 선택: **②**.", f"{notify.OK_MARK} 답변 접수 003 → 선택 ②(이슈 #145)"),
            (issue_event(number=12, title="[답변] ", body=reply_body(request_id="R-001", answer="승인", choice="B")), "운영자응답", "접수했습니다 — 요청 **r001** · 답: **승인** · 선택: **B**.",
             f"{notify.OK_MARK} 답변 접수 r001 → 승인 · 선택 B(이슈 #12)"),
            (issue_event(number=13, title="[요청] ", body=task_body(urgency="급함", approval=TASK_SCOPE["yes"])), "운영자요청", "접수했습니다 — 새 일 요청 · 긴급도: **급함** · 진행 범위: **구현까지(T3 제외)**.",
             f"{notify.OK_MARK} 새 일 요청 접수(이슈 #13) · 긴급도 급함 · 진행 범위 구현까지(T3 제외)"),
        )
        for event, label, head, text in cases:
            with self.subTest(label=label, head=head[:20]):
                self.summary.unlink(missing_ok=True)
                code, lines, net, github = self.ack(event, github=NoticeGitHub())
                number = event["issue"]["number"]
                self.assertEqual(github.issue_labels, {number: [label]})
                self.assertEqual(github.labels, {label})
                comment = github.posted(number)[0]
                self.assertTrue(comment.startswith(ol.ACK_MARK + "\n" + head), comment[:90])
                self.assertEqual(net.bodies()[0]["text"], text)
                everything = comment + net.bodies()[0]["text"] + "\n".join(lines) + self.summary_text()
                for word in ("진행현황", "현황 알림", "운영자현황요청"):
                    self.assertNotIn(word, everything, word)


class StatusEditedTest(StatusCliBase):
    """고쳐진 `[현황]` 은 아무것도 하지 않는다 — 접수는 새로 열릴 때 한 번뿐(확인 074 ② 아니요, 고친 글 알림은 승인 범위가 아니다)."""

    LINE = ol.EDIT_LOG_PREFIX + "알리지 않음: [현황] 이슈는 새로 열릴 때 한 번만 접수하고 고친 글은 알리지 않습니다(텔레그램 없음)"

    def test_the_log_line_is_pinned(self):
        self.assertEqual(self.LINE, "운영자 응답 접수(고쳐짐): 알리지 않음: [현황] 이슈는 새로 열릴 때 한 번만 접수하고 고친 글은 알리지 않습니다(텔레그램 없음)")
        self.assertEqual(ol.EDIT_LOG_PREFIX + ol.EDIT_STATUS_LINE, self.LINE)

    def test_an_owners_edited_status_issue_gets_no_github_request_and_no_phone_message(self):
        variants = {"본문만 고침": {"body": {"from": "옛 본문"}}, "제목만 고침": {"title": {"from": "[현황] 옛"}}, "둘 다 고침": {"title": {"from": "x"}, "body": {"from": "y"}},
                    "같은 글로 다시 저장": {"body": {"from": status_body()}}, "changes 칸 없음": None, "빈 changes": {}, "모르는 칸": {"labels": {"from": []}}}
        for label, changes in variants.items():
            for title in ("[현황]", "[현황] ", "[현황] 지금 어디까지?"):
                with self.subTest(label=label, title=title):
                    self.assert_nothing_done(self.ack(edited_status_event(title=title, changes=changes)), self.LINE)

    def test_a_different_editor_changes_nothing(self):
        for sender in ("someone-else", "github-actions[bot]", None, LOOKALIKE, OWNER + " "):
            self.assert_nothing_done(self.ack(edited_status_event(sender=sender)), self.LINE)

    def test_the_text_of_the_edited_issue_reaches_nothing(self):
        for hostile in HOSTILE[:12]:
            self.assert_nothing_done(self.ack(edited_status_event(body=status_body(hostile, crlf=False))), self.LINE)

    def test_a_status_issue_by_someone_else_is_refused_by_the_same_owner_check_as_before(self):
        for login, association, key in (("stranger", "NONE", "not_owner"), ("stranger", "OWNER", "not_owner"), (LOOKALIKE, "OWNER", "not_owner"), (OWNER, "MEMBER", "not_owner_association"),
                                        (OWNER, "NONE", "not_owner_association"), (OWNER, None, "not_owner_association")):
            for sender in (OWNER, login or "x"):
                with self.subTest(login=login, association=association, sender=sender):
                    self.assert_nothing_done(self.ack(edited_status_event(login=login, association=association, sender=sender)), ol.EDIT_LOG_PREFIX + ol.EDIT_REFUSAL_LINES[key])

    def test_without_a_known_owner_nothing_is_done(self):
        environ = ack_env(self.tmp, edited_status_event(), owner="")
        del environ["GITHUB_REPOSITORY_OWNER"]
        environ["GITHUB_REPOSITORY"] = ""
        self.assert_nothing_done(oh.run_cli("ack", environ=environ, root=self.repo_root), ol.EDIT_LOG_PREFIX + ol.EDIT_REFUSAL_LINES["no_owner"])

    def test_the_other_forms_edited_alert_is_unchanged(self):
        """`[답변]`·`[요청]` 이 고쳐지면 폰 알림 한 통(확인 032 ①) — `[현황]` 때문에 달라지지 않는다."""
        for title, body, text in (("[답변] ", reply_body(), notify.format_issue_edited(12, "answer", True)), ("[요청] ", task_body(), notify.format_issue_edited(12, "task", True))):
            with self.subTest(title=title):
                event = issue_event(number=12, title=title, body=body, action="edited")
                event["changes"] = {"body": {"from": "고치기 전"}}
                event["sender"] = {"login": OWNER, "type": "User"}
                code, lines, net, github = self.ack(event)
                self.assertEqual((code, github.requests, net.calls), (0, [], 1))
                self.assertEqual(net.bodies()[0]["text"], text)


class StatusApprovalPathTest(unittest.TestCase):
    """`[현황]` 은 승인이 아니고 새 일도 아니다 — 승인을 읽는 어떤 길에도 들어가지 않는다."""

    APPROVING_BODIES = (answer_body("076", "②", "승인합니다"), answer_body("003", "①"), answer_body("019", "②", crlf=False), answer_body(target_raw="r149", choice="②"),
                        reply_body(request_id="R-076", answer="승인", choice="B", memo="승인"), reply_body(request_id="R-001", answer="승인"), reply_body(answer="승인", crlf=False),
                        task_body(approval=TASK_SCOPE["yes"]), status_body("승인"), "", None)
    STATUS_TITLES = ("[현황]", "[현황] ", "[현황] 승인", "[현황] [답변]", "[현황] [요청] 새 일", "[현황] 대상번호 076")

    def test_the_answer_reader_never_reads_a_status_title_as_a_form(self):
        for title in self.STATUS_TITLES:
            for body in self.APPROVING_BODIES:
                with self.subTest(title=title, body=str(body)[:25]):
                    self.assertEqual(ol.parse_reply(title, body, OWNER, "OWNER", OWNER), ol.Refusal("not_form", ()))

    def test_the_documented_approval_rule_never_approves_a_status_issue(self):
        """G-S9 의 새 양식 규칙을 문서대로 옮긴 판정(test_answer_form.RoundTripTest.approved — AI 쪽 일)에 `[현황]` 이슈를 어떻게 넣어도 승인이 아니다."""
        request = nth.parse(nth.notice_text(number=170, no="076", kind="decision", summary="무엇을 할까요", fields={**nth.ASK, "approve": "2", "default": "1"}), number=170, strict=True)
        approved = taf.RoundTripTest.approved
        hits = 0
        for title in self.STATUS_TITLES:
            for body in self.APPROVING_BODIES:
                result = ol.parse_reply(title, body, OWNER, "OWNER", OWNER)
                self.assertFalse(approved(result, request), (title, str(body)[:25]))
                status = ol.parse_status(title, OWNER, "OWNER", OWNER)
                self.assertFalse(approved(status, request), title)
                hits += 1
        self.assertGreater(hits, 50)
        control = ol.parse_reply("[답변] ", answer_body("076", "②"), OWNER, "OWNER", OWNER)                  # 기준: 같은 본문이 `[답변]` 제목이면 승인이다 — 시험이 헛돌지 않는다는 증거
        self.assertTrue(approved(control, request))

    def test_the_earlier_answer_lookup_never_counts_a_status_issue(self):
        lines = []
        listing = [issue_item(100, answer_body("003", "②"), title="[현황]"), issue_item(101, answer_body("003", "②"), title="[현황] "), issue_item(102, answer_body("003", "②"), title="[현황] 승인"),
                   issue_item(103, reply_body(request_id="R-003"), title="[현황]")]
        api = ol.GitHub("shine88pc/chanceblog", GH_TOKEN, opener=NoticeGitHub(issues=listing))
        self.assertIsNone(ol.earlier_answer(api, 145, "003", OWNER, lines.append))
        control = ol.GitHub("shine88pc/chanceblog", GH_TOKEN, opener=NoticeGitHub(issues=listing + [issue_item(104, answer_body("003", "②"))]))
        self.assertEqual(ol.earlier_answer(control, 145, "003", OWNER, lines.append), 104)            # 기준: `[답변]` 제목이면 앞선 답으로 센다

    @staticmethod
    def code_words(function):
        """함수 본문(독스트링·주석 제외)에 나오는 이름·속성·글 상수 — 주석에 `[현황]` 이라고 적는 것은 괜찮고 코드가 `[현황]` 을 다루는 것이 문제다."""
        node = ast.parse(textwrap.dedent(inspect.getsource(function))).body[0]
        body = node.body[1:] if node.body and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant) else node.body
        words = []
        for statement in body:
            for child in ast.walk(statement):
                if isinstance(child, ast.Name):
                    words.append(child.id)
                elif isinstance(child, ast.Attribute):
                    words.append(child.attr)
                elif isinstance(child, ast.Constant) and isinstance(child.value, str):
                    words.append(child.value)
        return words

    def test_the_approval_reading_code_has_no_status_code_in_it(self):
        """승인·선택·번호를 읽는 함수의 코드에는 `[현황]` 을 다루는 이름·글이 하나도 없다(그 길로 `[현황]` 이 들어가면 이 시험이 빨개진다)."""
        for function in (ol.parse_reply, ol._parse_answer, ol.earlier_answer, ol.answer_comment, ol.reply_comment, ol.task_comment, ol.answer_form_kind, ol.parse_sections, ol._label_problems):
            words = self.code_words(function)
            self.assertTrue(words, function.__name__)
            for word in words:
                self.assertNotIn("status", word.lower(), f"{function.__name__} 의 코드에 {word!r}")
                self.assertNotIn("현황", word, f"{function.__name__} 의 코드에 {word!r}")
        self.assertIn("_owner_gate", self.code_words(ol.parse_reply))                      # 기준: 소유자 판정 한 곳은 `[현황]` 과 같이 쓴다
        self.assertIn("_owner_gate", self.code_words(ol.parse_status))

    def test_a_status_issue_is_not_an_answer_to_any_confirmation_request(self):
        for number in ("001", "076", "999"):
            for title in self.STATUS_TITLES:
                self.assertEqual(ol.parse_reply(title, answer_body(number, "②"), OWNER, "OWNER", OWNER).__class__, ol.Refusal)


class StatusPhoneMessageTest(unittest.TestCase):
    def test_the_message_is_the_issue_number_and_one_fixed_sentence(self):
        self.assertEqual(notify.format_status_received(14), phone(14))
        self.assertEqual(notify.format_status_received(1), phone(1))
        self.assertEqual(notify.STATUS_RECEIVED_TAIL, "AI 세션이 현황 알림으로 답합니다. 이 요청은 승인이 아니고 새 일도 아닙니다.")
        text = notify.format_status_received(14)
        self.assertNotIn("\n", text)
        self.assertEqual(text.count("승인"), 1)
        self.assertIn("승인이 아니고 새 일도 아닙니다", text)
        for markup in ("<", ">", "&", "~", "http"):
            self.assertNotIn(markup, text)
        self.assertEqual(leaks(text), [])

    def test_a_bad_issue_number_is_refused(self):
        for number in (None, 0, -1, True, False, "14", 1.5, [1], 10 ** 30 if False else "x"):
            with self.assertRaises(ValueError, msg=repr(number)):
                notify.format_status_received(number)

    def test_the_sender_returns_a_result_for_a_bad_number_instead_of_raising_and_sends_nothing(self):
        notifier, net, clock = nh.make_notifier()
        result = notifier.notify_status_received("x")
        self.assertFalse(result.sent)
        self.assertEqual((result.reason, net.calls), (notify.INTERNAL_ERROR, 0))

    def test_the_sender_sends_one_plain_message_with_the_open_button(self):
        notifier, net, clock = nh.make_notifier()
        result = notifier.notify_status_received(14, buttons=[("이슈 열기", f"{notify.REPO_URL}/issues/14")])
        self.assertTrue(result.sent)
        self.assertEqual(net.calls, 1)
        body = net.bodies()[0]
        self.assertEqual(body["text"], phone(14))
        self.assertNotIn("parse_mode", body)
        self.assertEqual(body["reply_markup"]["inline_keyboard"], [[{"text": "이슈 열기", "url": f"{notify.REPO_URL}/issues/14"}]])

    def test_the_module_level_name_goes_through_the_same_sender(self):
        notifier, net, clock = nh.make_notifier()
        self.assertTrue(notify.notify_status_received(14, notifier=notifier).sent)
        self.assertEqual(net.bodies()[0]["text"], phone(14))

    def test_without_the_secrets_nothing_is_sent(self):
        net = FakeNet()
        notifier = notify.Notifier({}, opener=net)
        result = notifier.notify_status_received(14)
        self.assertFalse(result.sent)
        self.assertEqual(net.calls, 0)


if __name__ == "__main__":
    unittest.main()
