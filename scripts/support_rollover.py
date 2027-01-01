"""サーバー代の棒（backend/support.py）を今月に切り替える（2027-01-01、利用者の希望「自動化できないか」）。

  PYTHONUTF8=1 .venv/Scripts/python scripts/support_rollover.py [--dry-run]

月が変わっていたら `MONTH` を今月（JST）に進め、`COST_JPY` を `board_data.py` の `money()` の見込みにし、
`RECEIVED_JPY` と `SUPPORTERS` を0に戻す。前の月の締め（見込み・受け取った額・人数）は `metrics/support.jsonl` に1行残す。
月が同じなら何もしない。GitHub Actionsの `support-rollover.yml` が毎日回し、変わった日だけコミットしてpushする
（`backend/` が変わるのでRenderがデプロイし直す）。

**自動なのは月替わりだけ**。届いた支援の額と人数は、これまでどおり利用者から聞いて手で足す
（PayPalとBandcampの入金の知らせは手元から読める所に届いていない。2027-01-01に確かめた。`docs/ui.md`）。

終了コード: 0 = 切り替えた／切り替え不要、1 = 見込みを出せなかった・書き換えられなかった（ファイルは触らない）。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import board_data as bd   # noqa: E402

SUPPORT = bd.ROOT / "backend" / "support.py"
LOG = bd.ROOT / "metrics" / "support.jsonl"
JST = timezone(timedelta(hours=9))


def _num(text: str, name: str) -> int:
    """`名前 = 388 + 104  # …` の形から、コメントより前の整数を足す（board_data.pyのwatch_itemsと同じ読み方）。"""
    m = re.search(rf"^{name} = ([^#\n]*)", text, re.M)
    if not m:
        raise SystemExit(f"{SUPPORT.name} に {name} が無い")
    return sum(int(x) for x in re.findall(r"\d+", m.group(1)))


def _cost_note(m: dict, today: str) -> str:
    """COST_JPYの横に残す内訳。あとから「なぜこの額か」を追えるように、式をそのまま書く。"""
    rate_md = f"{int(m['rate_date'][5:7])}/{int(m['rate_date'][8:10])}"
    parts = [f"Starter ${m['instance_usd']:.2f}"]
    if m["bw_usd"] > 0:
        parts.append(f"帯域の超過 ${m['bw_usd']:.2f}")
    if m["r2_usd"] > 0:
        parts.append(f"R2 ${m['r2_usd']:.2f}")
    bw = "" if m["bw_usd"] > 0 else f"、帯域は直近{m['bw_days']}日で超過なし"
    return f"{today}のmoney()（{' ＋ '.join(parts)} × {m['rate']}、為替は{rate_md}のECB{bw}）"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true", help="書き換えずに、どうなるかだけ出す")
    args = ap.parse_args()

    now = datetime.now(JST)
    month, today = now.strftime("%Y-%m"), now.strftime("%Y-%m-%d")
    text = SUPPORT.read_text(encoding="utf-8")
    mm = re.search(r'^MONTH = "(\d{4}-\d{2})"', text, re.M)
    if not mm:
        print(f"{SUPPORT.name} にMONTHが無い", file=sys.stderr)
        return 1
    prev = mm.group(1)
    if prev == month:
        print(f"{month}のまま。切り替え不要")
        return 0
    if prev > month:
        print(f"MONTH（{prev}）が今月（{month}）より先。触らない", file=sys.stderr)
        return 1

    m = bd.money(bd.build(bd.rows(bd.SERIES_PATH), 0)["series"], bd.r2_from_prune())
    if not m or not m.get("jpy"):
        print("見込みを出せなかった（為替が取れず、控えのmetrics/fx.jsonも無い）", file=sys.stderr)
        return 1

    closed = {"month": prev, "cost": _num(text, "COST_JPY"), "received": _num(text, "RECEIVED_JPY"),
              "supporters": _num(text, "SUPPORTERS"), "closed": today}
    lines = {
        "MONTH": f'MONTH = "{month}"',
        "COST_JPY": f"COST_JPY = {m['jpy']}                    # {_cost_note(m, today)}",
        "RECEIVED_JPY": f"RECEIVED_JPY = 0                    # {today}に月を切り替えた（scripts/support_rollover.py）。届いたら足す",
        "SUPPORTERS": "SUPPORTERS = 0",
    }
    new = text
    for name, line in lines.items():
        new, n = re.subn(rf"^{name} = .*$", lambda _m, s=line: s, new, count=1, flags=re.M)
        if n != 1:
            print(f"{name} の行を置き換えられなかった", file=sys.stderr)
            return 1
    compile(new, str(SUPPORT), "exec")   # 壊れた形でデプロイしない

    print(f"{prev}の締め: 見込み{closed['cost']:,}円に対し{closed['received']:,}円・{closed['supporters']}人")
    print(f"{month}: 見込み{m['jpy']:,}円（{_cost_note(m, today)}）")
    if args.dry_run:
        print("（--dry-run。書き換えていない）")
        return 0
    SUPPORT.write_text(new, encoding="utf-8", newline="\n")
    with LOG.open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(closed, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
