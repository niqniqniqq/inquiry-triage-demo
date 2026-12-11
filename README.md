# 問い合わせメール仕分けデモ

問い合わせメールを AI が仕分けて、返信の下書きを作るサンプルです。
進め方を示すための参考実装で、完成品ではありません。

デモ: https://niqniqniqq.github.io/inquiry-triage-demo/

## できること
- カテゴリ・緊急度・人の確認が要るかを判定
- 返信の下書きを作成（金額や日付は【要確認】と残す）
- 正解データとの一致率を計算（カテゴリ100%・緊急度93%）

## 作りの工夫
- AI の出力は検証し、おかしければやり直す。それでもだめなら人に回す
- 使う AI は `triage/llm.py` だけ変えれば差し替えられる
- Python の標準ライブラリだけで動く

## 構成
```
data/emails.jsonl   ダミーメール15件（正解付き）
triage/prompt.md    AI への指示
triage/core.py      仕分けの本体
triage/llm.py       AI の呼び出し
triage/evaluate.py  一致率の計算
triage/run.py       まとめて処理
docs/               デモのページ
tests/              テスト
```

## 動かし方
```bash
python3 -m unittest discover -s tests -t .            # テスト
python3 -m triage.run --backend claude --model sonnet  # Claude Code で処理
python3 -m http.server -d docs 8000                    # デモを表示
```
Anthropic API を使う場合は `ANTHROPIC_API_KEY` を設定し、`--backend anthropic` を付けます。

## 本番で追加するもの
- Gmail などからの取り込みと、Slack・スプレッドシートへの連携
- FAQ や料金表を参照した下書き
- 個人情報の扱い、費用と失敗の監視
