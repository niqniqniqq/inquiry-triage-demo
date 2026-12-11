"""LLM の呼び出し口。追加パッケージなし（標準ライブラリのみ）で動かす

- claude: ローカルの Claude Code（`claude -p`）を使う。API キー不要
- anthropic: Anthropic API を直接呼ぶ。環境変数 ANTHROPIC_API_KEY が必要
本番では、ここを利用する LLM（OpenAI・Gemini など）に差し替えるだけでよい。
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import urllib.request


class ClaudeCLI:
    def __init__(self, model: str | None = None, timeout: int = 120):
        self.bin = shutil.which("claude")
        if not self.bin:
            raise RuntimeError("claude コマンドが見つかりません")
        self.model, self.timeout = model, timeout

    def complete(self, prompt: str) -> str:
        cmd = [self.bin, "-p", "--output-format", "json", "--max-turns", "1", "--tools", ""]
        if self.model:
            cmd += ["--model", self.model]
        proc = subprocess.run(cmd, input=prompt, capture_output=True, text=True,
                              timeout=self.timeout, cwd=tempfile.gettempdir())
        if proc.returncode != 0:
            raise RuntimeError(f"claude -p が失敗しました: {proc.stderr.strip()[:300]}")
        return json.loads(proc.stdout).get("result", "")


class AnthropicAPI:
    URL = "https://api.anthropic.com/v1/messages"

    def __init__(self, model: str = "claude-haiku-5-5", timeout: int = 60):
        self.key = os.environ.get("ANTHROPIC_API_KEY")
        if not self.key:
            raise RuntimeError("ANTHROPIC_API_KEY を設定してください")
        self.model, self.timeout = model, timeout

    def complete(self, prompt: str) -> str:
        body = json.dumps({"model": self.model, "max_tokens": 1024,
                           "messages": [{"role": "user", "content": prompt}]}).encode()
        req = urllib.request.Request(self.URL, data=body, headers={
            "x-api-key": self.key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            data = json.load(r)
        return "".join(b.get("text", "") for b in data.get("content", []))


def make_llm(backend: str, model: str | None = None):
    if backend == "claude":
        return ClaudeCLI(model=model)
    if backend == "anthropic":
        return AnthropicAPI(model=model or "claude-haiku-5-5")
    raise ValueError(f"未対応の backend: {backend}")
