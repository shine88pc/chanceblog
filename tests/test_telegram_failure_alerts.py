"""@Blog_Auto_Bot 으로 오던 GitHub 실패 알림 둘의 기본 꺼짐 스위치 시험(2026-12-30 운영자 요청).

① 🚨 main 검사 실패 알림은 `tests/test_notify_main_check.py` 의 DefaultOffSwitchTest 가 본다.
② 📌 확인 필요 모음 알림의 '워크플로 실패 — …' 줄은 여기서 본다 — `scripts/ops_inbox.make_alert` 가 기본으로 그 항목을 텔레그램 통에서 빼고,
   남는 항목이 없으면 통을 보내지 않는다. 다른 정상 항목(PR 병합 대기 등)과 이슈 코멘트는 그대로다.
두 알림은 서로 다른 독립 스위치(기본 false)를 쓴다: `TELEGRAM_OPS_WORKFLOW_FAILURE_ALERT` · `TELEGRAM_MAIN_CHECK_ALERT`.
네트워크는 가짜(FakeNet)만 쓴다 — 토큰·채팅 ID 는 시험 도우미가 런타임에 조합한 가짜 값이다.
"""
import unittest
from unittest import mock

import _bootstrap          # noqa: F401 - 저장소 루트를 sys.path 에 넣는다
import ops_inbox_helpers as h
import ops_inbox as oi
from notify_helpers import ENV, FakeNet
from pipeline import inbox, notify


def an_item(item_id, title, url=f"{h.REPO_URL}/actions/runs/1"):
    return inbox.Item(item_id, "action", title, url=url)


class SwitchParseTest(unittest.TestCase):
    def test_missing_empty_and_unknown_values_are_off(self):
        name = notify.ENV_OPS_WORKFLOW_FAILURE_ALERT
        for value in (None, "", "  ", "0", "false", "no", "off", "enabled", "ture", "yes please"):
            self.assertFalse(notify.alert_switch_enabled({name: value}, name), repr(value))
        self.assertFalse(notify.alert_switch_enabled(None, name))
        self.assertFalse(notify.alert_switch_enabled({}, name))

    def test_on_words_are_case_and_space_insensitive(self):
        name = notify.ENV_OPS_WORKFLOW_FAILURE_ALERT
        for value in ("1", "true", "TRUE", " yes ", "On"):
            self.assertTrue(notify.alert_switch_enabled({name: value}, name), repr(value))

    def test_the_two_switches_have_different_names(self):
        self.assertNotEqual(notify.ENV_MAIN_CHECK_ALERT, notify.ENV_OPS_WORKFLOW_FAILURE_ALERT)


class WorkflowFailureItemTest(unittest.TestCase):
    def test_only_run_failed_items_count_as_workflow_failures(self):
        for good in ("run:a.yml:failed", "run:guardrails.yml:failed", "run:x_y:failed"):
            self.assertTrue(inbox.is_workflow_failure(an_item(good, "워크플로 실패 — x")), good)
        for bad in ("run:a.yml:warn", "run:a.yml:failed:more", "run::failed", "pr:1:ready", "watchdog:9", "run:a:b:failed"):
            self.assertFalse(inbox.is_workflow_failure(an_item(bad, "x")), bad)

    def test_values_that_are_not_items_are_not_workflow_failures(self):
        self.assertFalse(inbox.is_workflow_failure(None))
        self.assertFalse(inbox.is_workflow_failure(object()))
        self.assertFalse(inbox.is_workflow_failure(type("Stub", (), {"id": ""})()))


class AlertCallbackSwitchTest(unittest.TestCase):
    """확인 필요 모음의 텔레그램 콜백(make_alert)이 '워크플로 실패' 항목을 기본으로 빼는지 본다."""

    def send(self, new_items, env=None):
        out, net = [], FakeNet()
        alert = oi.make_alert(dict(ENV if env is None else env), out.append, (), h.REPO_URL)
        notify.reset_budget()
        try:
            with mock.patch("urllib.request.urlopen", net), mock.patch("time.sleep", lambda seconds: None):
                alert(new_items, f"{h.REPO_URL}/issues/22")
        finally:
            notify.reset_budget()
        return out, [body["text"] for body in net.bodies()]

    def test_by_default_a_workflow_failure_is_left_out_and_the_other_items_still_go(self):
        out, texts = self.send([an_item("run:guardrails.yml:failed", "워크플로 실패 — [공통] 저장소 규칙·테스트 자동 검사"),
                                an_item("pr:9:ready", "PR #9 병합하면 됩니다", f"{h.REPO_URL}/pull/9")])
        self.assertEqual(len(texts), 1)
        self.assertTrue(texts[0].startswith(f"{notify.PIN_MARK} 확인 필요 모음 — 새로 해야 할 일 1건\n"))
        self.assertIn("PR #9 병합하면 됩니다", texts[0])
        self.assertNotIn("워크플로 실패", texts[0])
        self.assertTrue(any("워크플로 실패 1건은 기본 꺼짐" in line for line in out))

    def test_only_a_workflow_failure_sends_no_telegram_message_at_all(self):
        out, texts = self.send([an_item("run:guardrails.yml:failed", "워크플로 실패 — [공통] 저장소 규칙·테스트 자동 검사")])
        self.assertEqual(texts, [])
        self.assertTrue(any("워크플로 실패 1건은 기본 꺼짐" in line for line in out))
        self.assertNotIn("[참고] 텔레그램 알림: 보냈습니다", out)

    def test_the_switch_must_be_a_truthy_value_to_include_them_again(self):
        items = [an_item("run:guardrails.yml:failed", "워크플로 실패 — [공통] 저장소 규칙·테스트 자동 검사")]
        for value in ("0", "false", "", "enabled"):
            out, texts = self.send(items, dict(ENV, **{notify.ENV_OPS_WORKFLOW_FAILURE_ALERT: value}))
            self.assertEqual(texts, [], value)
        for value in ("1", "true", "YES", " on "):
            out, texts = self.send(items, dict(ENV, **{notify.ENV_OPS_WORKFLOW_FAILURE_ALERT: value}))
            self.assertEqual(len(texts), 1, value)
            self.assertTrue(texts[0].startswith(f"{notify.PIN_MARK} 확인 필요 모음 — 새로 해야 할 일 1건\n"))
            self.assertIn("워크플로 실패 — ", texts[0])

    def test_the_main_check_switch_does_not_turn_this_alert_on(self):
        items = [an_item("run:guardrails.yml:failed", "워크플로 실패 — x")]
        out, texts = self.send(items, dict(ENV, **{notify.ENV_MAIN_CHECK_ALERT: "true"}))
        self.assertEqual(texts, [])

    def test_without_the_telegram_secrets_there_is_still_no_callback(self):
        self.assertIsNone(oi.make_alert({notify.ENV_OPS_WORKFLOW_FAILURE_ALERT: "true"}, [].append))


if __name__ == "__main__":
    unittest.main()
