"""メールをまとめて仕分けし、結果と評価を docs/results.json に書く（GitHub Pages のデモがこれを読む）

    python -m triage.run --backend claude            # ローカルの Claude Code で実行
    python -m triage.run --backend anthropic         # Anthropic API（ANTHROPIC_API_KEY が必要）
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from .core import Email, triage
from .evaluate import evaluate
from .llm import make_llm

ROOT = Path(__file__).resolve().parent.parent


def load_emails(path: Path) -> list[Email]:
    return [Email.from_dict(json.loads(line)) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def run(emails: list[Email], llm, workers: int = 4) -> list[dict]:
    def one(e: Email) -> dict:
        t = time.monotonic()
        res = triage(e, llm)
        return {"id": e.id, "from": e.sender, "subject": e.subject, "body": e.body,
                "expected": e.expected, "result": res.to_dict(), "seconds": round(time.monotonic() - t, 1)}
    with ThreadPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(one, emails))


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="問い合わせメールの仕分け")
    p.add_argument("--input", default=str(ROOT / "data" / "emails.jsonl"))
    p.add_argument("--output", default=str(ROOT / "docs" / "results.json"))
    p.add_argument("--backend", default="claude", choices=["claude", "anthropic"])
    p.add_argument("--model", default=None)
    p.add_argument("--workers", type=int, default=4)
    a = p.parse_args(argv)

    rows = run(load_emails(Path(a.input)), make_llm(a.backend, a.model), a.workers)
    report = evaluate(rows)
    out = {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "backend": a.backend, "model": a.model, "evaluation": report, "items": rows}
    Path(a.output).parent.mkdir(parents=True, exist_ok=True)
    Path(a.output).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(rows)} 件を仕分けました → {a.output}")
    print(f"カテゴリ一致率 {report['category_accuracy']} / 緊急度一致率 {report['urgency_accuracy']}"
          f" / 緊急「高」の検出率 {report['high_urgency_recall']} / 人の確認 {report['needs_human']} 件")
    return 0


if __name__ == "__main__":
    sys.exit(main())
