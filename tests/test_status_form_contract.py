"""진행현황 요청하기 양식(`[현황]`, 운영자 확인 076 ① 승인 — 이슈 #329, 2026-12-05)의 양식 파일·검증기(FORM-1·CONTRACT-1)·워크플로·다른 자동화·읽기 도구·안내 문서 시험.
접수 코드의 동작(코멘트·라벨·폰·멱등·승인 경로 차단)은 tests/test_status_form.py 가 지킨다. 여기서는 그 코드를 둘러싼 파일과 규칙이 코드와 어긋나지 않는지 본다.

이 시험이 지키는 것
 1. 양식 파일: 접수 코드가 읽는 이름·제목 머리·라벨·칸과 글자 그대로 같고, 필수 칸이 없어 '등록' 만 눌러도 되며, 안내 글이 비밀 값 금지·승인 아님·본문을 읽지 않음을 말한다.
    GitHub 이 이 양식으로 만드는 본문을 접수 코드에 넣어도 `[답변]`·`[요청]` 으로 읽히지 않는다.
 2. FORM-1: 양식 파일을 한 군데씩 망가뜨리면(제목·라벨·메뉴 이름·안내 문장·필수 여부·칸 id·종류·칸 수) 오류가 난다. 없는 파일·YAML 오류·PyYAML 없음의 동작은 다른 양식과 같다.
 3. CONTRACT-1(강화): 양식 셋의 제목·라벨이 접수 코드의 함수(title_kind)와 표(FORM_KINDS)가 **실제로 알아보는** 것과 맞는다 — 코드를 틀리게 하면(제목 정확 일치를 잊음·판정이 너무 넓음·머리 겹침·라벨 중복·라벨 표에 없음·
    종류 이름을 한쪽만 고침) FORM-1(상수 견주기)이 못 잡는 것까지 오류가 난다.
 4. 워크플로: 접수 워크플로의 `${{ }}` 표현식 집합과 머리 주석, 다른 자동화(이슈 수정·확인 필요 모음·양식 불러오기)가 `[현황]` 에 반응하지 않음, 텔레그램 수신 코드가 현황 접수 함수를 쓰지 않음.
 5. 읽기 도구: 감시 도구 `watch_issues.py` 의 `relevant()`·`line()`(운영자의 `[현황]` 이슈는 알리고 낯선 사람의 것은 알리지 않으며 본문은 싣지 않는다)와 `github_status.py` 의 `issues`·`issue`(절차 J13 이 기대는 출력).
 6. 안내 문서: 운영자용 사용법 3-4·절차서 J13·구조 문서 §4-6 이 코드의 이름과 문장을 그대로 인용한다(사용법의 맨 끝은 기존 시험이 `## 8.` 절로 못박아 두어 새 절은 3-3 바로 뒤에 둔다).
실제 GitHub·텔레그램 접속은 없다(가짜 이벤트·임시 폴더만).
"""
import argparse
import importlib.util
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import yaml

import _bootstrap
import operator_loop_helpers as oh
import test_operator_loop_workflows as wf
from edits_helpers import make_edit_root
from pipeline import notify
from pipeline import operator_loop as ol
from pipeline.edits import forms, pages, spec as spec_mod
from real_repo_helpers import run_checks_once
from test_ops_inbox_drafts import job_runs
from test_workflow_names import load

ROOT = _bootstrap.ROOT
sys.path.insert(0, str(ROOT / "scripts"))
import github_status as gs  # noqa: E402
import validate_repo as vr  # noqa: E402

WORKFLOWS = ROOT / ".github" / "workflows"
TEMPLATES = ROOT / ".github" / "ISSUE_TEMPLATE"
STATUS_FORM = ".github/ISSUE_TEMPLATE/ai-status.yml"
ANSWER_FORM = ".github/ISSUE_TEMPLATE/ai-answer.yml"
TASK_FORM = ".github/ISSUE_TEMPLATE/ai-task.yml"
OPERATOR_REPLY = ".github/workflows/operator-reply.yml"
CODE_PATH = "pipeline/operator_loop.py"
WATCH_TOOL = ROOT / "인수인계" / "도구" / "work" / "scratch" / "watch_issues.py"
OWNER = oh.OWNER

# 글자 그대로 못박는 기대값(상수를 되읽기만 하면 상수를 같이 고친 변경이 통과한다)
FORM_NAME, TITLE, LABEL = "진행현황 요청하기", "[현황] ", "운영자현황요청"


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def section(text, start, end=None):
    """text 에서 start 로 시작해 end(없으면 끝)까지."""
    begin = text.index(start)
    return text[begin:text.index(end, begin + len(start))] if end else text[begin:]


def status_root(tmp, mutate=None):
    """실제 요청함 파일 다섯(워크플로·양식·config)에 현황 양식을 더한 사본(wf.rule_root 는 다섯만 복사한다). mutate({상대 경로: 글})로 글을 바꿔 쓴다."""
    def add(texts):
        texts[STATUS_FORM] = read(STATUS_FORM)
        if mutate:
            mutate(texts)
    return wf.rule_root(tmp, add)


def replace(rel, old, new):
    """사본의 글 한 곳을 바꾸는 변이(바꿀 글이 정확히 한 곳에 있어야 한다)."""
    def mutate(texts):
        wf.swap(texts, rel, old, new)
    return mutate


def rewrite(change):
    """현황 양식을 읽어 change(data) 로 바꾼 뒤 다시 쓰는 변이(칸을 지우거나 더하는 변이)."""
    def mutate(texts):
        data = yaml.safe_load(texts[STATUS_FORM])
        change(data)
        texts[STATUS_FORM] = yaml.safe_dump(data, allow_unicode=True, sort_keys=False)
    return mutate


def replace_text(rel, text):
    def mutate(texts):
        texts[rel] = text
    return mutate


# ----------------------------------------------------------------------------
# 1. 양식 파일
# ----------------------------------------------------------------------------
class StatusTemplateFileTest(unittest.TestCase):
    def setUp(self):
        self.raw = read(STATUS_FORM)
        self.data = yaml.safe_load(self.raw)
        self.notice, *self.inputs = self.data["body"]

    def test_the_file_says_what_the_code_reads(self):
        self.assertEqual((self.data["name"], self.data["title"], self.data["labels"]), (FORM_NAME, TITLE, [LABEL]))
        self.assertEqual((self.data["name"], self.data["title"], self.data["labels"]), (ol.STATUS_FORM_NAME, ol.STATUS_TITLE_PREFIX, [ol.LABEL_STATUS]))
        kinds = {kind: (prefix, label) for kind, prefix, label in ol.FORM_KINDS}
        self.assertEqual(kinds["status"], (TITLE, LABEL))
        self.assertEqual(ol.LABEL_STYLES[LABEL][0], "0e8a16")                    # 라벨 색(접수가 처음 만들 때 쓴다)

    def test_the_only_input_is_one_optional_textarea(self):
        self.assertEqual([(item["type"], item["id"], item["attributes"]["label"]) for item in self.inputs], [("textarea", "memo", "하고 싶은 말")])
        self.assertEqual(dict(ol.STATUS_FIELDS), {"memo": "하고 싶은 말"})
        self.assertEqual(ol.STATUS_FIELD_TYPES, {"memo": "textarea"})
        self.assertEqual(tuple(ol.STATUS_REQUIRED), ())
        for item in self.inputs:
            self.assertFalse((item.get("validations") or {}).get("required"), item["id"])        # 필수 칸이 없다 — 제목 그대로 '등록' 만 눌러도 된다

    def test_it_follows_the_issue_form_schema(self):
        allowed = {"name", "description", "body", "title", "labels", "assignees", "projects", "type"}
        self.assertLessEqual(set(self.data), allowed)
        self.assertNotIn("assignees", self.data)
        for key in ("name", "description", "body"):
            self.assertTrue(self.data.get(key), key)
        self.assertEqual(self.notice["type"], "markdown")
        self.assertTrue(self.notice["attributes"]["value"].strip())
        ids = []
        for item in self.inputs:
            self.assertIn(item["type"], {"input", "textarea", "dropdown", "checkboxes"})
            self.assertRegex(item["id"], r"^[A-Za-z0-9_-]+$")
            ids.append(item["id"])
            self.assertTrue(item["attributes"]["label"].strip())
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(isinstance(label, str) and label for label in self.data["labels"]))

    def test_the_notice_opens_with_the_secret_warning_and_says_the_three_things(self):
        value = self.notice["attributes"]["value"]
        self.assertTrue(value.lstrip().startswith("**비밀번호·토큰·키 값은 절대 쓰지 마세요.**"))
        for needle in (ol.FORM_NOTICE, "공개", "저장소 소유자 계정", ol.STATUS_NOT_APPROVAL_NOTICE, ol.STATUS_UNREAD_NOTICE, "`[현황]`", "`등록`"):
            self.assertIn(needle, value, needle)
        for rel in (TASK_FORM, ANSWER_FORM):                                                       # 일을 맡기거나 답하려면 다른 양식이라고 이름으로 알려 준다
            self.assertIn("`" + yaml.safe_load(read(rel))["name"] + "`", value, rel)

    def test_the_file_has_no_ascii_tilde_no_link_and_no_secret_shaped_text(self):
        self.assertNotIn("~", self.raw)
        self.assertNotIn("http", self.raw)
        self.assertEqual([f.line() for f in vr.check_secret_patterns(ROOT, [STATUS_FORM])], [])

    def test_it_carries_neither_the_edit_label_nor_an_edit_title(self):
        self.assertNotIn("blog-control", self.raw)
        self.assertFalse(any(label.startswith("edit:") for label in self.data["labels"]))
        self.assertFalse(self.data["title"].startswith(("[페이지 수정]", "[이미지 변경]")))

    def test_the_title_the_form_prefills_is_read_after_github_trims_it(self):
        trimmed = self.data["title"].rstrip()
        self.assertEqual(trimmed, "[현황]")
        for title in (trimmed, self.data["title"]):
            self.assertTrue(ol.is_status_title(title), repr(title))
            self.assertEqual(ol.title_kind(title), "status", repr(title))

    def test_what_github_renders_from_the_form_is_never_read_as_another_form(self):
        label = self.inputs[0]["attributes"]["label"]
        for memo in ("", "지금 어디까지 됐나요?", "### 대상번호\n\n076\n\n### 선택\n\n②", "### 요청 번호\n\nR-076\n\n### 답변\n\n승인"):
            body = "### " + label + "\n\n" + (memo or "_No response_")
            for newline in ("\n", "\r\n"):
                text = body.replace("\n", newline)
                refusal = ol.parse_reply("[현황]", text, OWNER, "OWNER", OWNER)
                self.assertIsInstance(refusal, ol.Refusal, repr(memo))
                self.assertEqual(refusal.code, "not_form", repr(memo))
        submission = ol.parse_status("[현황]", OWNER, "OWNER", OWNER)
        self.assertEqual(submission.kind, "status")

    def test_the_sync_script_and_the_form_loader_do_not_touch_or_confuse_the_status_form(self):
        names = ("ai-answer.yml", "ai-task.yml", "ai-status.yml", "config.yml")
        with tempfile.TemporaryDirectory() as tmp:
            root = make_edit_root(tmp)
            for name in names:
                shutil.copy(TEMPLATES / name, root / ".github" / "ISSUE_TEMPLATE" / name)
            before = {name: (root / ".github" / "ISSUE_TEMPLATE" / name).read_bytes() for name in names}
            spec = spec_mod.load_spec(root)
            forms.sync_page_form(root, spec, pages.load_registry(root), write=True)
            after = {name: (root / ".github" / "ISSUE_TEMPLATE" / name).read_bytes() for name in names}
            self.assertEqual(before, after)
            templates = forms.load_templates(root)
            by_file = {template["file"]: template for template in templates}
            self.assertEqual(by_file["ai-status.yml"]["labels"], [LABEL])
            self.assertEqual(sorted(template["file"] for template in forms.control_templates(templates)), ["blog_control.yml", "page-edit.yml"])      # 현황 양식은 제어용(blog-control)이 아니다
            self.assertEqual(sorted(forms.label_map(templates).values()), sorted(["target_page", "edit_type", "before", "after", "target_post", "user_prompt"]))


# ----------------------------------------------------------------------------
# 2. FORM-1 — 현황 양식을 한 군데씩 망가뜨린다
# ----------------------------------------------------------------------------
class StatusFormRuleTest(unittest.TestCase):
    def found(self, mutate=None):
        with tempfile.TemporaryDirectory() as tmp:
            root, files = status_root(tmp, mutate)
            self.assertIn(STATUS_FORM, files)
            return vr.check_operator_forms(root, files)

    MUTATIONS = {
        "제목 머리가 다른 말": replace(STATUS_FORM, 'title: "[현황] "', 'title: "[진행] "'),
        "제목 끝 공백을 뺌": replace(STATUS_FORM, 'title: "[현황] "', 'title: "[현황]"'),
        "제목 앞에 글자": replace(STATUS_FORM, 'title: "[현황] "', 'title: "요청 [현황] "'),
        "제목이 요청 양식의 것": replace(STATUS_FORM, 'title: "[현황] "', 'title: "[요청] "'),
        "제목이 답변 양식의 것": replace(STATUS_FORM, 'title: "[현황] "', 'title: "[답변] "'),
        "제목이 전각 괄호": replace(STATUS_FORM, 'title: "[현황] "', 'title: "［현황］ "'),
        "라벨에 blog-control": replace(STATUS_FORM, 'labels: ["운영자현황요청"]', 'labels: ["blog-control"]'),
        "라벨에 blog-control 을 더함": replace(STATUS_FORM, 'labels: ["운영자현황요청"]', 'labels: ["운영자현황요청", "blog-control"]'),
        "라벨이 요청 양식의 것": replace(STATUS_FORM, 'labels: ["운영자현황요청"]', 'labels: ["운영자요청"]'),
        "라벨이 없음": replace(STATUS_FORM, 'labels: ["운영자현황요청"]\n', ""),
        "메뉴 이름이 다름": replace(STATUS_FORM, 'name: "진행현황 요청하기"', 'name: "진행현황 요청"'),
        "메뉴 이름이 옛말": replace(STATUS_FORM, 'name: "진행현황 요청하기"', 'name: "현황 요청"'),
        "안내 글에서 비밀 문장을 뺌": replace(STATUS_FORM, "**비밀번호·토큰·키 값은 절대 쓰지 마세요.**", "**비밀 값에 주의하세요.**"),
        "안내 글에서 승인이 아니라는 문장을 뺌": replace(STATUS_FORM, "**이 양식은 승인이 아니고 새 일을 시작하지도 않습니다.**", "**이 양식은 접수만 합니다.**"),
        "안내 글이 승인으로 읽힌다고 말함": replace(STATUS_FORM, "**이 양식은 승인이 아니고 새 일을 시작하지도 않습니다.**", "**이 양식은 승인으로 읽힙니다.**"),
        "안내 글에서 본문을 읽지 않는다는 말을 뺌": replace(STATUS_FORM, "아래 `하고 싶은 말` 칸의 글은 접수(코멘트·텔레그램)가 읽지도 되풀이하지도 않습니다.", "아래 `하고 싶은 말` 칸에 적어 주세요."),
        "안내 글이 본문을 읽는다고 말함": replace(STATUS_FORM, "읽지도 되풀이하지도 않습니다", "읽고 되풀이합니다"),
        "글 칸이 필수": replace(STATUS_FORM, "      required: false", "      required: true"),
        "글 칸 종류를 input 으로": replace(STATUS_FORM, "  - type: textarea\n    id: memo", "  - type: input\n    id: memo"),
        "글 칸 id": replace(STATUS_FORM, "id: memo", "id: note"),
        "글 칸 제목": replace(STATUS_FORM, 'label: "하고 싶은 말"', 'label: "메모"'),
        "칸이 하나 더 있음": rewrite(lambda data: data["body"].append({"type": "input", "id": "extra", "attributes": {"label": "더"}})),
        "승인 같은 선택 칸이 더 있음": rewrite(lambda data: data["body"].append({"type": "dropdown", "id": "approval", "attributes": {"label": "승인", "options": ["예", "아니요"]}, "validations": {"required": True}})),
        "칸이 모두 없음(안내 글만)": rewrite(lambda data: data.update(body=data["body"][:1])),
        "안내 글이 맨 위에 없음": rewrite(lambda data: data.update(body=data["body"][1:])),
        "맨 위 항목이 안내 글이 아님": rewrite(lambda data: data["body"][0].update(type="input")),
    }

    def test_the_real_status_form_passes_and_is_really_checked(self):
        self.assertEqual(self.found(), [])
        with tempfile.TemporaryDirectory() as tmp:
            root, files = status_root(tmp, replace(STATUS_FORM, 'title: "[현황] "', 'title: "[진행] "'))
            self.assertTrue(vr.check_operator_forms(root, files))                                  # 검사가 살아 있다
            self.assertEqual(vr.check_operator_forms(root, [name for name in files if name != STATUS_FORM]), [])        # 파일이 목록에 없으면 건너뜀(다른 양식과 같다)

    def test_every_mutation_is_caught(self):
        for label, mutate in self.MUTATIONS.items():
            with self.subTest(label):
                found = self.found(mutate)
                self.assertTrue(found, "FORM-1 이 잡지 못했다: " + label)
                self.assertTrue(all(f.check == "FORM-1" and f.level == "ERROR" and f.path == STATUS_FORM for f in found), [f.line() for f in found])

    def test_a_yaml_error_is_reported_for_the_status_form_only(self):
        found = self.found(replace_text(STATUS_FORM, "name: [\n"))
        self.assertEqual([(f.check, f.level, f.path) for f in found], [("FORM-1", "ERROR", STATUS_FORM)])

    def test_the_rule_does_not_apply_without_pyyaml(self):
        saved = vr.yaml
        vr.yaml = None
        try:
            self.assertEqual(vr.check_operator_forms(ROOT, [STATUS_FORM]), [])
        finally:
            vr.yaml = saved

    def test_messages_fold_values_from_the_file(self):
        found = self.found(replace(STATUS_FORM, 'title: "[현황] "', 'title: "x\\n::error::forged"'))
        self.assertTrue(found)
        for finding in found:
            self.assertEqual(len(finding.line().splitlines()), 1)
            self.assertNotIn("::", finding.message)

    def test_the_validators_form_table_names_the_status_form_beside_the_other_two(self):
        self.assertEqual(vr.STATUS_FORM, STATUS_FORM)
        self.assertEqual(tuple(vr.OPERATOR_FORM_ROLES), ((ANSWER_FORM, "reply"), (TASK_FORM, "task"), (STATUS_FORM, "status")))
        self.assertEqual({kind for _, kind in vr.OPERATOR_FORM_ROLES}, {kind for kind, _, _ in ol.FORM_KINDS})


# ----------------------------------------------------------------------------
# 3. CONTRACT-1 — 접수 코드가 실제로 알아보는 제목·라벨과 양식 파일
# ----------------------------------------------------------------------------
class ContractRuleTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = vr.list_files(ROOT)

    def found(self, mutate=None, drop=()):
        with tempfile.TemporaryDirectory() as tmp:
            root, files = status_root(tmp, mutate)
            return vr.check_issue_contract(root, [name for name in files if name not in drop])

    def assert_contract_errors(self, found, expected):
        """found 가 정확히 expected(경로 → 메시지 조각 목록)만큼의 CONTRACT-1 오류인지."""
        self.assertTrue(all(f.check == "CONTRACT-1" and f.level == "ERROR" for f in found), [f.line() for f in found])
        self.assertEqual(sorted(f.path for f in found), sorted(path for path, _ in expected), [f.line() for f in found])
        for path, needle in expected:
            self.assertTrue(any(f.path == path and needle in f.message for f in found), (path, needle, [f.line() for f in found]))

    def test_the_real_repository_passes_and_the_new_check_is_part_of_it(self):
        self.assertEqual(vr.check_issue_contract(ROOT, self.files), [])
        self.assertEqual(vr._operator_form_contract(ROOT, self.files), [])
        self.assertEqual([f.line() for f in run_checks_once(ROOT) if f.check in ("CONTRACT-1", "FORM-1")], [])

    TEMPLATE_MUTATIONS = {
        "현황 양식 제목 머리가 다른 말": (STATUS_FORM, 'title: "[현황] "', 'title: "[진행] "', "`status`"),
        "현황 양식 제목 앞에 글자": (STATUS_FORM, 'title: "[현황] "', 'title: "요청 [현황] "', "`status`"),
        "현황 양식 제목이 요청 양식의 것": (STATUS_FORM, 'title: "[현황] "', 'title: "[요청] "', "`status`"),
        "현황 양식 제목이 전각 괄호": (STATUS_FORM, 'title: "[현황] "', 'title: "［현황］ "', "`status`"),
        "현황 양식 제목이 괄호 없음": (STATUS_FORM, 'title: "[현황] "', 'title: "현황 "', "`status`"),
        "현황 양식 라벨이 요청 양식의 것": (STATUS_FORM, 'labels: ["운영자현황요청"]', 'labels: ["운영자요청"]', "라벨"),
        "현황 양식 라벨이 둘": (STATUS_FORM, 'labels: ["운영자현황요청"]', 'labels: ["운영자현황요청", "운영자요청"]', "라벨"),
        "현황 양식 라벨이 없음": (STATUS_FORM, 'labels: ["운영자현황요청"]\n', "", "라벨"),
        "답변 양식 제목": (ANSWER_FORM, 'title: "[답변] "', 'title: "[질문] "', "`reply`"),
        "답변 양식 제목이 현황 양식의 것": (ANSWER_FORM, 'title: "[답변] "', 'title: "[현황] "', "`reply`"),
        "답변 양식 라벨": (ANSWER_FORM, 'labels: ["운영자응답"]', 'labels: ["운영자요청"]', "라벨"),
        "요청 양식 제목": (TASK_FORM, 'title: "[요청] "', 'title: "[작업] "', "`task`"),
        "요청 양식 제목이 답변 양식의 것": (TASK_FORM, 'title: "[요청] "', 'title: "[답변] "', "`task`"),
        "요청 양식 라벨": (TASK_FORM, 'labels: ["운영자요청"]', 'labels: ["운영자현황요청"]', "라벨"),
    }

    def test_every_form_file_mutation_is_caught_at_its_own_file(self):
        for label, (rel, old, new, needle) in self.TEMPLATE_MUTATIONS.items():
            with self.subTest(label):
                found = self.found(replace(rel, old, new))
                self.assert_contract_errors(found, [(rel, needle)])

    def test_a_title_that_is_not_text_is_an_error_and_not_a_crash(self):
        for line in ("title: 5", "title: [a, b]", "title:"):
            with self.subTest(line):
                found = self.found(replace(STATUS_FORM, 'title: "[현황] "', line))
                self.assert_contract_errors(found, [(STATUS_FORM, "`status`")])

    def test_a_yaml_error_or_a_non_object_is_left_to_form_1(self):
        for text in ("name: [\n", "- 하나\n- 둘\n", ""):
            with self.subTest(text):
                self.assertEqual(self.found(replace_text(STATUS_FORM, text)), [])
                with tempfile.TemporaryDirectory() as tmp:
                    root, files = status_root(tmp, replace_text(STATUS_FORM, text))
                    self.assertEqual([(f.check, f.path) for f in vr.check_operator_forms(root, files)][:1], [("FORM-1", STATUS_FORM)])

    def test_messages_are_one_plain_line(self):
        found = self.found(replace(STATUS_FORM, 'title: "[현황] "', 'title: "x\\n::error::forged"'))
        self.assertEqual(len(found), 1)
        self.assertEqual(len(found[0].line().splitlines()), 1)
        self.assertNotIn("::", found[0].message)

    def test_the_rule_does_not_apply_without_pyyaml_and_skips_a_file_that_is_not_listed(self):
        self.assertEqual(self.found(drop=(STATUS_FORM,)), [])
        saved = vr.yaml
        vr.yaml = None
        try:
            self.assertEqual(vr.check_issue_contract(ROOT, self.files), [])
        finally:
            vr.yaml = saved

    def test_a_title_reader_that_forgot_the_exact_title_is_caught_while_form_1_stays_green(self):
        """GitHub 은 제목 끝 공백을 지워 `[현황] ` 이 `[현황]` 으로 온다 — 정확 일치를 잊은 판정은 양식으로 올린 이슈를 놓친다. FORM-1(상수 견주기)은 이것을 못 잡는다."""
        def forgetful(title):
            return isinstance(title, str) and title.startswith("[현황] ")
        with mock.patch.object(ol, "is_status_title", forgetful):
            found = vr.check_issue_contract(ROOT, self.files)
            self.assertEqual(vr.check_operator_forms(ROOT, self.files), [])
        self.assert_contract_errors(found, [(STATUS_FORM, "`status`")])

    def test_a_status_reader_that_accepts_everything_is_caught_for_the_other_two_forms(self):
        with mock.patch.object(ol, "is_status_title", lambda title: True):
            found = vr.check_issue_contract(ROOT, self.files)
        self.assert_contract_errors(found, [(ANSWER_FORM, "`reply`"), (TASK_FORM, "`task`")])

    def test_a_title_reader_that_knows_no_form_is_caught_for_all_three(self):
        with mock.patch.object(ol, "title_kind", lambda title: ""):
            found = vr.check_issue_contract(ROOT, self.files)
        self.assert_contract_errors(found, [(ANSWER_FORM, "`reply`"), (TASK_FORM, "`task`"), (STATUS_FORM, "`status`")])

    def kinds(self, change):
        """접수 코드의 양식 종류 목록(FORM_KINDS)을 change(list) 로 바꾼 값."""
        kinds = [list(kind) for kind in ol.FORM_KINDS]
        change(kinds)
        return tuple(tuple(kind) for kind in kinds)

    def contract_with_kinds(self, kinds, styles=None):
        with mock.patch.object(ol, "FORM_KINDS", kinds), mock.patch.object(ol, "LABEL_STYLES", styles if styles is not None else ol.LABEL_STYLES):
            return vr._operator_form_contract(ROOT, self.files)

    def test_overlapping_title_heads_are_caught(self):
        styles = dict(ol.LABEL_STYLES)
        styles["운영자추가"] = ("ffffff", "시험")
        kinds = self.kinds(lambda items: items.append(["other", "[현황]추가 ", "운영자추가"]))
        found = self.contract_with_kinds(kinds, styles)
        self.assertTrue(any(f.path == CODE_PATH and "겹칩니다" in f.message for f in found), [f.line() for f in found])
        kinds = self.kinds(lambda items: items.append(["other", "[요", "운영자추가"]))                      # 앞부분만 같아도(머리가 다른 머리로 시작) 겹친다
        found = self.contract_with_kinds(kinds, styles)
        self.assertTrue(any("겹칩니다" in f.message for f in found), [f.line() for f in found])

    def test_duplicate_labels_are_caught(self):
        kinds = self.kinds(lambda items: items[2].__setitem__(2, ol.LABEL_TASK))
        found = self.contract_with_kinds(kinds)
        self.assertTrue(any(f.path == CODE_PATH and "서로 다르지 않거나" in f.message for f in found), [f.line() for f in found])

    def test_a_label_missing_from_the_style_table_is_caught(self):
        kinds = self.kinds(lambda items: items[2].__setitem__(2, "없는라벨"))
        found = self.contract_with_kinds(kinds)
        self.assertTrue(any(f.path == CODE_PATH and "LABEL_STYLES" in f.message for f in found), [f.line() for f in found])

    def test_a_kind_name_fixed_on_one_side_only_is_caught_both_ways(self):
        kinds = self.kinds(lambda items: items[2].__setitem__(0, "state"))                         # 접수 코드만 종류 이름을 바꿨다
        found = self.contract_with_kinds(kinds)
        self.assertTrue(any("`status`" in f.message and "FORM_KINDS" in f.message for f in found), [f.line() for f in found])
        self.assertTrue(any("`state`" in f.message and "OPERATOR_FORM_ROLES" in f.message for f in found), [f.line() for f in found])
        with mock.patch.object(vr, "OPERATOR_FORM_ROLES", ((ANSWER_FORM, "reply"), (TASK_FORM, "task"))):          # 검증기 표에서 현황 양식이 빠졌다
            found = vr._operator_form_contract(ROOT, self.files)
        self.assertTrue(any("`status`" in f.message and "OPERATOR_FORM_ROLES" in f.message for f in found), [f.line() for f in found])
        with mock.patch.object(vr, "OPERATOR_FORM_ROLES", ((ANSWER_FORM, "reply"), (TASK_FORM, "task"), (STATUS_FORM, "zzz"))):      # 표가 모르는 종류를 가리킨다
            found = vr._operator_form_contract(ROOT, self.files)
        self.assertTrue(any("`zzz`" in f.message and "FORM_KINDS" in f.message for f in found), [f.line() for f in found])

    def test_the_whole_validator_fails_for_a_status_form_the_code_would_not_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(ROOT / ".github", root / ".github")
            path = root / STATUS_FORM
            text = path.read_text(encoding="utf-8")
            self.assertEqual(text.count('title: "[현황] "'), 1)
            path.write_text(text.replace('title: "[현황] "', 'title: "[진행] "'), encoding="utf-8", newline="\n")
            errors = {(f.check, f.path) for f in vr.run_checks(root) if f.level == "ERROR"}
        self.assertIn(("CONTRACT-1", STATUS_FORM), errors)
        self.assertIn(("FORM-1", STATUS_FORM), errors)

    def test_run_checks_registers_both_rules(self):
        source = Path(vr.__file__).read_text(encoding="utf-8")
        for call in ("check_operator_forms(root, files)", "check_issue_contract(root, files)"):
            self.assertIn("findings += " + call, source)

    def test_the_roles_table_matches_what_the_code_reads_from_the_real_files(self):
        for rel, kind in vr.OPERATOR_FORM_ROLES:
            data = yaml.safe_load(read(rel))
            self.assertEqual(ol.title_kind(data["title"].strip()), kind, rel)
            self.assertEqual(data["labels"], [{k: label for k, _, label in ol.FORM_KINDS}[kind]], rel)


# ----------------------------------------------------------------------------
# 4. 워크플로 — 머리 주석만 바뀌었고 다른 자동화는 `[현황]` 에 반응하지 않는다
# ----------------------------------------------------------------------------
class WorkflowStaticTest(unittest.TestCase):
    def setUp(self):
        self.text = read(OPERATOR_REPLY)

    def test_the_expressions_in_the_file_are_exactly_the_known_ones(self):
        found = sorted(re.findall(r"\$\{\{\s*(.*?)\s*\}\}", self.text))
        self.assertEqual(found, sorted(["github.event.issue.number", "github.event.issue.number", "secrets.GITHUB_TOKEN", "secrets.TELEGRAM_BOT_TOKEN", "secrets.TELEGRAM_CHAT_ID"]))

    def test_no_run_line_and_no_comment_line_carries_an_expression(self):
        for line in self.text.splitlines():
            stripped = line.lstrip()
            if stripped.startswith("#") or stripped.startswith("run:"):
                self.assertNotIn("${{", line, line)                                          # 머리 주석을 늘려도 표현식이 늘지 않고 run 줄에는 처음부터 없다
        self.assertEqual([line for line in self.text.splitlines() if line.lstrip().startswith("run:")], ["        run: python -m pipeline.operator_loop ack"])

    BEFORE_THIS_FORM = {
        "name": "[공통] 운영자 응답 접수",
        "run-name": "[공통] 운영자 응답 접수 · 이슈 #${{ github.event.issue.number }}",
        "on": {"issues": {"types": ["opened", "edited"]}},
        "permissions": {"contents": "read", "issues": "write"},
        "concurrency": {"group": "operator-reply-${{ github.event.issue.number }}", "cancel-in-progress": False},
        "jobs": {"ack": {"name": "응답 이슈 접수", "if": "github.event.issue.user.login == github.repository_owner && github.event.issue.author_association == 'OWNER'",
                         "runs-on": "ubuntu-latest", "timeout-minutes": 5, "steps": [
            {"uses": "actions/checkout@v6", "with": {"persist-credentials": False}},
            {"uses": "actions/setup-python@v6", "with": {"python-version": "3.12"}},
            {"name": "접수 확인(코멘트·라벨·텔레그램)", "env": {"GITHUB_TOKEN": "${{ secrets.GITHUB_TOKEN }}", "TELEGRAM_BOT_TOKEN": "${{ secrets.TELEGRAM_BOT_TOKEN }}",
                                                      "TELEGRAM_CHAT_ID": "${{ secrets.TELEGRAM_CHAT_ID }}"},
             "run": "python -m pipeline.operator_loop ack"}]}},
    }

    def test_trigger_permissions_concurrency_job_if_and_steps_are_what_they_were_before_the_status_form(self):
        """진행현황 요청하기를 더해도 워크플로 구조는 한 줄도 안 바뀐다(기준 커밋 066e159 의 구조 — 머리 주석만 늘었다). 값은 기준 파일에서 읽은 글자 그대로의 문자열이다."""
        self.assertEqual(load("operator-reply.yml"), self.BEFORE_THIS_FORM)

    def test_the_header_names_the_status_form_and_its_limits(self):
        header = self.text.split("\non:")[0]
        for needle in ("`[현황]`", "진행현황 요청하기", "운영자현황요청", "docs/AGENT_RUNBOOK.md J13", "승인이 아니고 새 일을 시작하지도 않으며", "고쳐져도 알리지 않는다", "이슈 본문은 읽지도 되풀이하지도 않는다",
                       "확인 076 ①"):
            self.assertIn(needle, header, needle)
        self.assertNotIn("~", header)
        self.assertNotIn("http", header)

    def test_the_workflow_text_below_the_header_has_no_status_words_at_all(self):
        body = self.text.split("\non:", 1)[1]
        for needle in ("현황", "status", "LABEL", "운영자현황요청"):
            self.assertNotIn(needle, body, needle)                                           # on·permissions·concurrency·jobs 에 현황 양식을 위한 조건·단계가 없다(코드가 제목으로 가른다)

    def test_the_telegram_inbox_code_cannot_reach_the_status_receipt(self):
        text = read("pipeline/telegram_inbox.py")
        for name in ("parse_status", "status_comment", "is_status_title", "title_kind", "notify_status_received", "format_status_received", "LABEL_STATUS", "STATUS_TITLE_PREFIX"):
            self.assertNotIn(name, text, name)


class OtherAutomationsIgnoreTheStatusFormTest(unittest.TestCase):
    def test_only_three_workflows_listen_to_issue_events(self):
        listening = []
        for path in sorted(WORKFLOWS.glob("*.yml")):
            on = load(path.name).get("on")
            events = set(on) if isinstance(on, (dict, list)) else {on}
            if "issues" in events:
                listening.append(path.name)
        self.assertEqual(listening, ["issue-edit.yml", "operator-reply.yml", "ops-inbox.yml"])        # 새 워크플로가 이슈 이벤트에 반응하게 되면 이 목록과 아래 시험을 함께 의도적으로 고친다

    def test_the_issue_edit_job_does_not_run_for_a_status_issue_from_any_trusted_author(self):
        condition = wf.job_condition("issue-edit.yml", "edit")
        for association in ("OWNER", "MEMBER", "COLLABORATOR"):
            for title in ("[현황]", "[현황] ", "[현황] 지금 어디까지?"):
                for labels in ((), (LABEL,), (LABEL, "운영자요청")):
                    context = wf.issue_context(association=association, title=title, labels=labels)
                    self.assertFalse(wf.Gh(condition, context).parse(), (association, title, labels))

    def test_the_inbox_job_does_not_run_for_a_status_issue(self):
        self.assertFalse(job_runs("issues", issue_labels=[LABEL]))
        self.assertFalse(job_runs("issues", issue_labels=[LABEL, "운영자요청"]))

    def test_only_the_reply_workflow_runs_and_only_for_an_issue_the_owner_opened(self):
        condition = wf.job_condition("operator-reply.yml", "ack")
        for title in ("[현황]", "[현황] ", "[현황] 지금 어디까지?"):
            self.assertTrue(wf.Gh(condition, wf.issue_context(title=title, labels=[LABEL])).parse(), title)
        for login, association in (("stranger", "NONE"), ("stranger", "OWNER"), (OWNER, "MEMBER"), (OWNER, "COLLABORATOR"), (OWNER, "CONTRIBUTOR"), (OWNER, "NONE"), ("github-actions[bot]", "NONE")):
            context = wf.issue_context(login=login, association=association, title="[현황]", labels=[LABEL])
            self.assertFalse(wf.Gh(condition, context).parse(), (login, association))

    def test_no_other_workflow_names_the_label_or_the_form(self):
        for path in sorted(WORKFLOWS.glob("*.yml")):
            if path.name == "operator-reply.yml":
                continue
            text = path.read_text(encoding="utf-8")
            for needle in (LABEL, "[현황]", FORM_NAME, "ai-status"):
                self.assertNotIn(needle, text, (path.name, needle))

    def test_no_other_workflow_runs_the_operator_loop(self):
        for path in sorted(WORKFLOWS.glob("*.yml")):
            if path.name in ("ai-request.yml", "operator-reply.yml"):
                continue
            self.assertNotIn("operator_loop", path.read_text(encoding="utf-8"), path.name)


# ----------------------------------------------------------------------------
# 5. 읽기 도구 — 감시 도구와 상태 도구
# ----------------------------------------------------------------------------
def load_watch_tool():
    """감시 도구 사본을 경로로 불러온다(함수만 쓴다 — 네트워크 호출·main 은 돌리지 않는다). 저장소 안에 바이트코드 캐시를 쓰지 않는다."""
    spec = importlib.util.spec_from_file_location("watch_issues_under_test", WATCH_TOOL)
    module = importlib.util.module_from_spec(spec)
    saved = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = saved
    return module


class WatchToolTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tool = load_watch_tool()

    @staticmethod
    def item(number=330, title="[현황]", login=OWNER, labels=(LABEL,), pull_request=False, body="비밀 본문 가나다라 고유 문구"):
        item = {"number": number, "title": title, "user": {"login": login}, "labels": [{"name": name} for name in labels], "created_at": "2026-12-05T00:00:00Z", "body": body}
        if pull_request:
            item["pull_request"] = {}
        return item

    def test_the_operators_status_issue_is_relevant_with_or_without_the_form_label(self):
        for title in ("[현황]", "[현황] ", "[현황] 지금 어디까지?"):
            for labels in ((), (LABEL,)):
                self.assertTrue(self.tool.relevant(self.item(title=title, labels=labels)), (title, labels))

    def test_a_strangers_status_issue_is_not_relevant_even_with_the_form_label(self):
        for login in ("stranger", "github-actions[bot]", ""):
            self.assertFalse(self.tool.relevant(self.item(login=login)), login)

    def test_a_pull_request_is_never_relevant(self):
        self.assertFalse(self.tool.relevant(self.item(pull_request=True)))

    def test_the_line_shows_number_title_author_and_label_but_never_the_body(self):
        line = self.tool.line(self.item(title="[현황] " + "가" * 200, body="CANARY_본문_절대_싣지_않는다"))
        for needle in ("#330", "[현황] ", OWNER, LABEL):
            self.assertIn(needle, line, needle)
        self.assertNotIn("CANARY_본문", line)
        for short in ("[현황]", "[현황] 지금 어디까지?"):                                           # 짧은 제목이면 80자 자르기가 본문을 가려 주지 않는다(본문을 줄에 실으면 그대로 보인다)
            self.assertNotIn("CANARY_본문", self.tool.line(self.item(title=short, body="CANARY_본문_절대_싣지_않는다")), short)
        self.assertNotIn("가" * 81, line)                                                     # 제목은 80자까지
        self.assertEqual(len(line.splitlines()), 1)

    def test_the_operator_the_tool_waits_for_is_the_repository_owner_the_receipt_trusts(self):
        self.assertEqual(self.tool.OPERATOR, OWNER)
        self.assertEqual(self.tool.REPO.split("/")[0], OWNER)


class FakeClient:
    """github_status 의 읽기 클라이언트 대역(실제 접속 없음)."""
    repo = OWNER + "/chanceblog"

    def __init__(self, issue):
        self.issue = issue

    def repo_get(self, path):
        if path.startswith("/issues?"):
            return [self.issue]
        if path.endswith("/comments?per_page=50"):
            return []
        return self.issue


class StatusToolTest(unittest.TestCase):
    ISSUE = {"number": 330, "state": "open", "title": "[현황]", "user": {"login": OWNER}, "author_association": "OWNER", "labels": [{"name": LABEL}],
             "created_at": "2026-12-05T01:00:00Z", "updated_at": "2026-12-05T01:00:00Z", "body": "### 하고 싶은 말\n\n_No response_"}

    def test_the_list_command_shows_a_status_issue_with_its_author_and_association(self):
        lines, items = gs.cmd_issues(FakeClient(self.ISSUE), argparse.Namespace(creator=OWNER, limit=30))
        self.assertEqual(len(lines), 1)
        for needle in ("#330", "[현황]", OWNER + "(OWNER)"):
            self.assertIn(needle, lines[0], needle)
        self.assertEqual(items, [self.ISSUE])

    def test_the_read_command_shows_author_association_and_label_and_has_no_approval_comparison(self):
        lines, data = gs.cmd_issue(FakeClient(self.ISSUE), argparse.Namespace(number=330))
        text = "\n".join(lines)
        for needle in ("#330", "[open]", "[현황]", OWNER + "(OWNER)", "라벨: " + LABEL):
            self.assertIn(needle, text, needle)
        self.assertFalse(any(line.startswith("접수대조=") for line in lines))                   # 접수 대조(승인 비교)는 `[답변]`·`[요청]` 에만 있다
        self.assertIsNone(data["ack_check"])
        self.assertIsNone(gs.ack_check(self.ISSUE, [], OWNER))
        self.assertNotIn("[현황]", " ".join(gs.FORM_PREFIXES))


# ----------------------------------------------------------------------------
# 6. 안내 문서
# ----------------------------------------------------------------------------
class DocsTest(unittest.TestCase):
    def setUp(self):
        self.guide = read(ol.GUIDE_PATH)
        self.runbook = read("docs/AGENT_RUNBOOK.md")
        self.architecture = read("docs/ARCHITECTURE.md")
        self.delegation = read("docs/AGENT_DELEGATION.md")

    def test_the_operator_guide_section_is_the_codes_words(self):
        text = section(self.guide, "## 3-4. ", "\n## ")
        self.assertEqual(self.guide.count("## 3-4. "), 1)
        self.assertTrue(text.startswith("## 3-4. 지금 진행현황을 물을 때 — 양식 `진행현황 요청하기`"))
        name = yaml.safe_load(read(STATUS_FORM))["name"]
        for needle in ("`" + name + "`", "**신규 이슈 등록 → 진행현황 요청하기 → 등록**", "`" + ol.STATUS_ACK_HEAD + "`", "`" + ol.LABEL_STATUS + "`", "`[현황]`", ol.STATUS_NOT_APPROVAL_NOTICE,
                       ol.STATUS_UNREAD_NOTICE, "**소유자 계정으로 올린 것만**", "**처음 올린 순간 한 번**", "**비밀번호·토큰·키 값은 절대 쓰지 마세요.**", "`📊 P012`",
                       "3-1 의 `AI 에게 새 일 맡기기(작업 요청)`", "3장의 `AI 확인 요청에 답하기(대상번호)`", "`[공통] 운영자 응답 접수`"):
            self.assertIn(needle, text, needle)
        self.assertEqual(load("operator-reply.yml")["name"], "[공통] 운영자 응답 접수")
        quoted = "✅ 진행현황 요청 접수(이슈 #N)"
        self.assertIn("`" + quoted + "`", text)
        self.assertTrue(notify.format_status_received(12).replace("#12", "#N").startswith(quoted))            # 폰에 오는 글이 안내가 인용한 글이다
        for stale in ("~", "http", "{{", "{%"):
            self.assertNotIn(stale, text, stale)

    def test_the_new_guide_section_sits_after_3_3_and_no_old_section_moved(self):
        """기존 시험(test_merge_notice_docs)이 `## 8.` 절을 문서의 맨 끝으로 못박아 두어 끝에 덧붙일 수 없다 — 새 절은 3-3 바로 뒤, 기존 절의 순서는 그대로."""
        heads = re.findall(r"^## (\S+)", self.guide, re.M)
        self.assertEqual(heads.count("3-4."), 1)
        at = heads.index("3-3.")
        self.assertEqual(heads[at:at + 3], ["3-3.", "3-4.", "4."])
        self.assertEqual([head for head in heads if head != "3-4."][:11], ["1.", "2.", "3.", "3-1.", "3-2.", "3-3.", "4.", "5.", "6.", "7.", "8."])    # 기존 절의 순서는 그대로

    def test_the_runbook_procedure_j13_is_there_with_a_catalog_row_and_a_pointer_from_j2(self):
        text = section(self.runbook, "### J13. ", "\n## 5. ")
        self.assertTrue(text.startswith("### J13. 진행현황 요청 처리(`[현황]` 이슈)"))
        self.assertIn("| **J13** | 진행현황 요청 처리(`[현황]` 이슈) |", self.runbook)
        self.assertIn("8. **`[현황]`**(`진행현황 요청하기` 양식, 확인 076 ①)", section(self.runbook, "### J2. ", "### J3. "))
        for needle in ("`진행현황 요청하기`", "`" + ol.LABEL_STATUS + "`", "J2 의 1번과 같습니다", "`author_association` 이 `OWNER`", "**진행 현황 알림**(J3 — `info` 요청, 알림 번호 `P###`)", "간격 규칙",
                       "**한 통**", "승인이 아니고 새 일 요청도 아닙니다", "**데이터**", "AI 는 이슈에 쓰지도 닫지도 않습니다", "`opened` 이벤트뿐", "python scripts/github_status.py issues --creator " + OWNER,
                       "python scripts/github_status.py issue <번호>"):
            self.assertIn(needle, text, needle)
        self.assertNotRegex(text, r"\d+분")                                                   # 간격 숫자는 §2 의 2 한 곳에만 적는다(여기에 적으면 낡는다)
        for stale in ("~", "http"):
            self.assertNotIn(stale, text, stale)
        row = next(line for line in self.runbook.splitlines() if line.startswith("| `operator-reply.yml` |"))
        for needle in ("`[현황]`", "이슈가 열릴 때", "고쳐질 때", "고쳐도 알리지 않음"):
            self.assertIn(needle, row, needle)

    def test_the_delegation_matrix_has_the_row_for_j13(self):
        row = next(line for line in self.delegation.splitlines() if line.startswith("| J13 "))
        self.assertIn("진행현황 요청 처리", row)
        self.assertIn("S 만", row)

    def test_the_architecture_paragraph_names_the_functions_the_code_has(self):
        text = section(self.architecture, "**진행현황 요청하기 양식 `[현황]`**", "\n## 4-6-1.")
        self.assertIn("## 4-6. ", self.architecture[:self.architecture.index(text)])
        for name in ("_owner_gate", "is_status_title", "parse_status", "title_kind", "FORM_KINDS", "ACK_MARK"):
            self.assertIn("`" + name + "`", text, name)
            self.assertTrue(hasattr(ol, name), name)
        self.assertIn("`format_status_received`", text)
        self.assertTrue(hasattr(notify, "format_status_received"))
        for needle in ("`.github/ISSUE_TEMPLATE/ai-status.yml`", "`" + ol.LABEL_STATUS + "`", ol.STATUS_NOT_APPROVAL_NOTICE, ol.STATUS_UNREAD_NOTICE, "`edited` 는 `[현황]` 에는 아무것도 하지 않는다",
                       "AGENT_RUNBOOK.md", "J13", "FORM-1", "CONTRACT-1", "G-S9"):
            self.assertIn(needle, text, needle)
        for stale in ("~", "http"):
            self.assertNotIn(stale, text, stale)

    def test_the_added_documents_have_no_broken_link_and_no_secret_shaped_text(self):
        rels = [ol.GUIDE_PATH, "docs/AGENT_RUNBOOK.md", "docs/ARCHITECTURE.md", "docs/AGENT_DELEGATION.md", "docs/GLOSSARY.md"]
        self.assertEqual([f.line() for f in vr.check_doc_links(ROOT, rels)], [])
        self.assertEqual([f.line() for f in vr.check_secret_patterns(ROOT, rels)], [])


if __name__ == "__main__":
    unittest.main()
