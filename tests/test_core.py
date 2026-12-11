import json
import unittest

from triage.core import Email, extract_json, triage
from triage.evaluate import evaluate

EMAIL = Email(id="t1", sender="利用者", subject="ログインできません", body="今朝からログインできません。")
GOOD = {"category": "不具合・障害", "urgency": "高", "needs_human": True,
        "summary": "ログイン不可", "reason": "業務停止", "reply_draft": "ご不便をおかけしております。"}


class FakeLLM:
    def __init__(self, outputs):
        self.outputs, self.calls = list(outputs), 0

    def complete(self, prompt):
        self.calls += 1
        return self.outputs.pop(0)


class CoreTest(unittest.TestCase):
    def test_extract_json_with_fence(self):
        self.assertEqual(extract_json("```json\n" + json.dumps(GOOD) + "\n```")["urgency"], "高")

    def test_triage_ok(self):
        r = triage(EMAIL, FakeLLM([json.dumps(GOOD, ensure_ascii=False)]))
        self.assertTrue(r.ok)
        self.assertEqual(r.category, "不具合・障害")

    def test_retry_then_ok(self):
        bad = json.dumps({**GOOD, "category": "障害"}, ensure_ascii=False)
        llm = FakeLLM([bad, json.dumps(GOOD, ensure_ascii=False)])
        self.assertTrue(triage(EMAIL, llm).ok)
        self.assertEqual(llm.calls, 2)

    def test_give_up_goes_to_human_with_high_urgency(self):
        r = triage(EMAIL, FakeLLM(["すみません", "わかりません"]))
        self.assertFalse(r.ok)
        self.assertEqual((r.urgency, r.needs_human), ("高", True))

    def test_evaluate(self):
        rows = [
            {"id": "a", "expected": {"category": "使い方", "urgency": "低"},
             "result": {"category": "使い方", "urgency": "低", "needs_human": False}},
            {"id": "b", "expected": {"category": "不具合・障害", "urgency": "高"},
             "result": {"category": "不具合・障害", "urgency": "中", "needs_human": True}},
        ]
        rep = evaluate(rows)
        self.assertEqual(rep["category_accuracy"], 1.0)
        self.assertEqual(rep["urgency_accuracy"], 0.5)
        self.assertEqual(rep["high_urgency_recall"], 0.0)
        self.assertEqual([m["id"] for m in rep["misses"]], ["b"])


if __name__ == "__main__":
    unittest.main()
