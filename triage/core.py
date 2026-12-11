"""問い合わせメールの仕分け（核となる処理）

LLM の出力はそのまま信用せず、JSON の形・カテゴリ・緊急度を検証してから使う。
検証に通らなければ1回だけ再試行し、それでもだめなら「人が確認」に回す。
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Protocol

CATEGORIES = ["料金・見積", "不具合・障害", "使い方", "契約・解約", "請求・支払い", "その他"]
URGENCIES = ["高", "中", "低"]
PROMPT = (Path(__file__).parent / "prompt.md").read_text(encoding="utf-8")


class LLM(Protocol):
    def complete(self, prompt: str) -> str: ...


@dataclass
class Email:
    id: str
    sender: str
    subject: str
    body: str
    expected: dict | None = None

    @classmethod
    def from_dict(cls, d: dict) -> "Email":
        return cls(id=d["id"], sender=d.get("from", ""), subject=d.get("subject", ""),
                   body=d.get("body", ""), expected=d.get("expected"))


@dataclass
class Triage:
    category: str
    urgency: str
    needs_human: bool
    summary: str
    reason: str
    reply_draft: str
    ok: bool = True          # 検証に通ったか（False なら人が最初から対応する）
    error: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


class InvalidOutput(ValueError):
    pass


def extract_json(text: str) -> dict:
    """前後に文章やコードフェンスが付いていても、最初の JSON オブジェクトを取り出す"""
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise InvalidOutput("JSON が見つかりません")
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError as e:
        raise InvalidOutput(f"JSON として読めません: {e}") from e


def validate(data: dict) -> Triage:
    if data.get("category") not in CATEGORIES:
        raise InvalidOutput(f"カテゴリが不正です: {data.get('category')!r}")
    if data.get("urgency") not in URGENCIES:
        raise InvalidOutput(f"緊急度が不正です: {data.get('urgency')!r}")
    draft = str(data.get("reply_draft", "")).strip()
    if not draft:
        raise InvalidOutput("返信の下書きが空です")
    return Triage(
        category=data["category"],
        urgency=data["urgency"],
        needs_human=bool(data.get("needs_human", True)),
        summary=str(data.get("summary", "")).strip(),
        reason=str(data.get("reason", "")).strip(),
        reply_draft=draft,
    )


def build_prompt(email: Email) -> str:
    return PROMPT.format(sender=email.sender, subject=email.subject, body=email.body)


def triage(email: Email, llm: LLM, retries: int = 1) -> Triage:
    prompt = build_prompt(email)
    last = ""
    for _ in range(retries + 1):
        try:
            return validate(extract_json(llm.complete(prompt)))
        except InvalidOutput as e:
            last = str(e)
    # 自動で仕分けられなかったものは、緊急度「高」で人に回す（取りこぼさない側に倒す）
    return Triage(category="その他", urgency="高", needs_human=True, summary="", reason="",
                  reply_draft="", ok=False, error=last)
