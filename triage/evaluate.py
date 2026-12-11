"""期待値（人が付けた正解）との一致率を出す

プロンプトやモデルを変えたときに、良くなったのか悪くなったのかを数字で比べるためのもの。
"""
from __future__ import annotations

from collections import Counter


def evaluate(rows: list[dict]) -> dict:
    """rows: [{"expected": {...}, "result": {...}}, ...]"""
    graded = [r for r in rows if r.get("expected")]
    n = len(graded)
    cat_ok = sum(r["result"]["category"] == r["expected"]["category"] for r in graded)
    urg_ok = sum(r["result"]["urgency"] == r["expected"]["urgency"] for r in graded)
    # 「高」を取りこぼす（低く見積もる）のがいちばん困るので、別に数える
    high = [r for r in graded if r["expected"]["urgency"] == "高"]
    high_hit = sum(r["result"]["urgency"] == "高" for r in high)
    misses = [
        {"id": r["id"], "expected": r["expected"],
         "got": {"category": r["result"]["category"], "urgency": r["result"]["urgency"]}}
        for r in graded
        if (r["result"]["category"], r["result"]["urgency"])
        != (r["expected"]["category"], r["expected"]["urgency"])
    ]
    return {
        "total": n,
        "category_accuracy": round(cat_ok / n, 3) if n else None,
        "urgency_accuracy": round(urg_ok / n, 3) if n else None,
        "high_urgency_recall": round(high_hit / len(high), 3) if high else None,
        "needs_human": sum(bool(r["result"].get("needs_human")) for r in rows),
        "failed": sum(not r["result"].get("ok", True) for r in rows),
        "by_category": dict(Counter(r["result"]["category"] for r in rows)),
        "misses": misses,
    }
