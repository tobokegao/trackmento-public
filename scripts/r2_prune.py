"""共有ファイル（R2またはローカルshares/）を古い順に削除して容量を空ける。

  python scripts/r2_prune.py --older-than-hours 168           # 対象を数えて表示するだけ（削除しない）
  python scripts/r2_prune.py --older-than-hours 168 --apply   # 削除する（取り消せない。該当の共有URLは開けなくなる）

R2のライフサイクル規則はプレフィックスでしか対象を指定できず、共有ファイルの名前は
ランダムな12桁なので絞り込めない。空のプレフィックス（＝バケット全体）で規則を作ると
fonts/ まで消えて本番のフォントが404になるため、削除はこのスクリプトで行う。

KEEP_PREFIXESに挙げたものは古くても消さない:
  - fonts/   … 分割フォント。消えると本番の表示が壊れる（scripts/upload_fonts_r2.pyが上げる）
  - howto/   … 使い方の動画（/howto）の動画。消えると動画が404になる（scripts/upload_howto_r2.pyが上げる）

共有（既定720時間）より短い期限で消すものが2つあり、期限はそれぞれ違う:
  - imgcache/ … 画像キャッシュ。既定336時間（14日）。SQLite側の索引が13日
                （cache.R2_IMAGE_TTL）なので、それより長く置く。**索引 < 掃除**を必ず守る
                （逆にすると、消えた後もリダイレクトし続けて404になる）
  - searchcache/ … 検索結果の控え（backend/searchcache.py）。索引が6日なので168時間（7日）

共有より**長く**置くものが1つある:
  - uploads/ … 端末から上げた画像（手入力のマス・背景の画像）。既定2160時間（90日）。2026-09-25までは共有と同じ30日で消えていた。
               共有は30日で消えるが、手元の並び（localStorage）はずっと残り、そこから画像を指しているので、共有より長く置く
               （利用者と決めた。1か月で約1GB増えるので、90日で約3GBに頭打ちになり、R2の無料の範囲に収まる）

**共有（バケット直下の `<id>.jpg` / `<id>-og.jpg` / `<id>.json`）は日数では消さない**（2026-12-12、利用者の判断）:
  - 共有は**idごとにまとめて**判定し、作った日時は本体画像の最終更新で見る（並びのJSONは「外す」「残す」で
    書き直されて新しくなるので、ファイルごとに見ると画像だけ先に消える）
  - `config.SHARE_NO_EXPIRY_SINCE` より前に作った共有 … 従来どおり `--older-than-hours`（720時間＝30日）で消す。
    ただし並びのJSONに `keep: true`（本人が「共有を残す」を押した）があれば残す
  - それ以降の共有 … 30日を過ぎても残す。**バケット全体が `--budget-gb` を超えるときだけ**、30日を過ぎたものを
    古い順に消す。`keep: true` のものはいちばん最後（それ以外を消し尽くしても超えるとき）
  - JSONを読めなかった共有は残す側に倒す
  - `--budget-gb` はRenderの `SHARE_BUDGET_GB`（共有を受け付けなくなる上限）より、山の日の数日ぶん手前に置く
    （GitHubのcronは遅れることがあり、1日2.5 GB増えた日がある）。0なら容量では消さない
  - `listed/`（みんなのグリッドの控え）はファイルごとに30日で消すまま。探せる期間は30日（`shareindex._alive_after`）

残る量は種類ごとに数えて表示する。**この一覧に相乗りするので、数え直しに追加のClass Aは要らない**。
`--append metrics/r2.jsonl` を付けると1行残り、運用ボードの「R2の使用量」がそこから出る。
削除後に一覧を取り直してはいけない（21万件ぶんのClass Aをもう一度払うことになる）。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv  # noqa: E402

load_dotenv(ROOT / ".env")

from backend import storage  # noqa: E402
from backend.config import SHARE_NO_EXPIRY_SINCE  # noqa: E402

sys.path.insert(0, str(ROOT / "scripts"))
from r2_count import bucket_of  # noqa: E402  種類分けはここだけに持つ（数え方が2つあるとずれる）


def write_line(path: Path, left_n, left_bytes, *, deleted: int, applied: bool, shares_by_day=None) -> None:
    """種類ごとの件数と容量をJSONLに1行足す。掃除の一覧に相乗りするので、追加のClass Aは要らない。"""
    from datetime import datetime as _dt

    jst = _dt.now(timezone(timedelta(hours=9))).strftime("%Y-%m-%d %H:%M")
    row = {
        "jst": jst,
        "applied": applied,
        "deleted": deleted,
        "total_n": sum(left_n.values()),
        "total_bytes": sum(left_bytes.values()),
        "kinds": {k: [left_n[k], left_bytes[k]] for k in sorted(left_n)},
    }
    if shares_by_day:
        # 残っている共有を作られた日（UTC）ごとに、直近31日ぶん。運用ボードの「1日の共有数」はいちばん新しい行だけで描ける
        # （2026-09-22。2026-12-12から共有を期限なしにしたので、日数を区切らないと1行が伸び続ける）
        row["shares_by_day"] = dict(sorted(shares_by_day.items()))
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"[append] {path}に1行足した（{jst} JST）")

# 古くても消さないもの（前方一致）。共有の期限とは無関係に置いておく必要があるファイル
# app/ … 切り出したCSSとJS（scripts/upload_app_r2.py）。配布済みの殻がまだ古い名前を指しているので消さない
KEEP_PREFIXES = ("fonts/", "app/", "howto/")   # howto/ は使い方の動画の動画（scripts/upload_howto_r2.py）
# 共有（既定720時間）より短い期限で消すもの。**2つは期限が違う**ので分けてある
IMAGE_PREFIXES = ("imgcache/",)      # 画像キャッシュ。索引はcache.R2_IMAGE_TTL（13日）
SEARCH_PREFIXES = ("searchcache/",)  # 検索結果の控え（backend/searchcache.py。索引は6日）
SHORT_PREFIXES = IMAGE_PREFIXES + SEARCH_PREFIXES   # 表示用
UPLOAD_PREFIXES = ("uploads/",)     # 端末から上げた画像。共有より長く置く（--upload-hours、既定90日）


SHARE_KEY_RE = re.compile(r"^([a-z0-9]{6,16})(-og)?\.(jpg|png|json)$")
SHARES_BY_DAY_DAYS = 31   # metrics/r2.jsonlの1日の共有数は直近だけ（期限なしにしたので、全部入れると1行が伸び続ける）


@dataclass
class Share:
    sid: str
    files: list = field(default_factory=list)   # [(key, size, modified)]
    created: datetime | None = None              # 本体画像の最終更新（無ければいちばん古いファイル）

    @property
    def size(self) -> int:
        return sum(f[1] for f in self.files)

    @property
    def keys(self) -> list[str]:
        return [f[0] for f in self.files]


def _created(sh: Share) -> datetime:
    img = [m for k, _, m in sh.files if not k.endswith((".json", "-og.jpg"))]
    return min(img) if img else min(m for _, _, m in sh.files)


def plan(objects, now: datetime, *, share_hours: float, image_hours: float, search_hours: float,
         upload_hours: float, budget_bytes: int, read_keep, since: datetime):
    """消すキーを決める（純粋な計算。read_keep(sid) → True/False/None はJSONの keep を読む。Noneは読めない）。
    戻り値: (victims, left, shares_left, notes)。left は残るファイル [(key, size, modified)]、
    shares_left は残る共有 [Share]、notes は表示用の数。"""
    cutoff = now - timedelta(hours=share_hours)
    limits = [(IMAGE_PREFIXES, now - timedelta(hours=image_hours)),
              (SEARCH_PREFIXES, now - timedelta(hours=search_hours)),
              (UPLOAD_PREFIXES, now - timedelta(hours=upload_hours))]
    victims: list[str] = []
    left: list = []
    shares: dict[str, Share] = {}
    for key, size, modified in objects:
        m = SHARE_KEY_RE.match(key)
        if m:
            shares.setdefault(m.group(1), Share(m.group(1))).files.append((key, size, modified))
            continue
        if key.startswith(KEEP_PREFIXES):
            left.append((key, size, modified))
            continue
        limit = next((c for pre, c in limits if key.startswith(pre)), cutoff)
        (victims.append(key) if modified < limit else left.append((key, size, modified)))
    notes = Counter()
    keep_cache: dict[str, bool | None] = {}

    def kept(sid: str) -> bool:
        if sid not in keep_cache:
            keep_cache[sid] = read_keep(sid)
            notes["JSONを読んだ"] += 1
        v = keep_cache[sid]
        return v is None or v   # 読めなければ残す側

    alive: list[Share] = []
    old_new: list[Share] = []    # 切り替え後に作り、30日を過ぎたもの（容量が足りないときの候補）
    old_kept: list[Share] = []   # 30日を過ぎ、本人が残すを押したもの（いちばん最後の候補）
    for sh in shares.values():
        sh.created = _created(sh)
        if sh.created >= cutoff:
            alive.append(sh)
        elif sh.created < since:   # 切り替え前に作った共有は、作ったときの約束どおり30日で消す
            if kept(sh.sid):
                old_kept.append(sh)
                notes["残す（切り替え前）"] += 1
            else:
                victims.extend(sh.keys)
                notes["30日で消す（切り替え前）"] += 1
        else:
            old_new.append(sh)
    total = sum(f[1] for f in left) + sum(sh.size for sh in alive + old_new + old_kept)
    gone: set[str] = set()
    if budget_bytes > 0 and total > budget_bytes:
        later: list[Share] = []
        for sh in sorted(old_new, key=lambda x: x.created):
            if total <= budget_bytes:
                break
            if kept(sh.sid):
                later.append(sh)
                continue
            victims.extend(sh.keys); gone.add(sh.sid); total -= sh.size
            notes["容量で消す"] += 1
        for sh in sorted(later + old_kept, key=lambda x: x.created):
            if total <= budget_bytes:
                break
            victims.extend(sh.keys); gone.add(sh.sid); total -= sh.size
            notes["容量で消す（残すを押したもの）"] += 1
        if total > budget_bytes:
            notes["消し尽くしても上限を超える"] += 1
    shares_left = [sh for sh in alive + old_new + old_kept if sh.sid not in gone]
    for sh in shares_left:
        left.extend(sh.files)
    return victims, left, shares_left, notes


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--older-than-hours", type=float, required=True,
                    help="共有を必ず残す時間数（720＝30日）。切り替え前の共有と、listed/ などはこれより古いものを消す")
    ap.add_argument("--image-cache-hours", type=float, default=336.0,
                    help=f"{', '.join(IMAGE_PREFIXES)}を消すまでの時間数（既定336 = 14日）。"
                         "cache.R2_IMAGE_TTL（13日）より長くしておく")
    ap.add_argument("--search-cache-hours", type=float, default=360.0,
                    help=f"{', '.join(SEARCH_PREFIXES)}を消すまでの時間数（既定360 = 15日）。索引の上限（14日）より長くしておく")
    ap.add_argument("--upload-hours", type=float, default=2160.0,
                    help=f"{', '.join(UPLOAD_PREFIXES)}を消すまでの時間数（既定2160 = 90日）")
    ap.add_argument("--budget-gb", type=float, default=0.0,
                    help="バケット全体がこれを超えるときだけ、30日を過ぎた共有を古い順に消す（0なら容量では消さない）。"
                         "Renderの SHARE_BUDGET_GB より手前に置く")
    ap.add_argument("--apply", action="store_true", help="実際に削除する（無ければ数えるだけ）")
    ap.add_argument("--append", type=Path,
                    help="種類ごとの件数と容量をJSONLに1行足す（既定metrics/r2.jsonl。運用ボードの元）")
    a = ap.parse_args()

    st = storage.get_storage()
    now = datetime.now(timezone.utc)
    since = datetime.fromisoformat(SHARE_NO_EXPIRY_SINCE.replace("Z", "+00:00"))

    def read_keep(sid: str) -> bool | None:
        try:
            raw = st.get(f"{sid}.json")
            return bool(json.loads(raw.decode("utf-8")).get("keep")) if raw is not None else None
        except Exception:
            return None

    victims, left, shares_left, notes = plan(
        st.list_objects(), now, share_hours=a.older_than_hours, image_hours=a.image_cache_hours,
        search_hours=a.search_cache_hours, upload_hours=a.upload_hours,
        budget_bytes=int(a.budget_gb * 1024 ** 3), read_keep=read_keep, since=since)
    # 残るものを種類ごとに数える（この一覧に相乗りする。別に数えるとClass Aをもう一度払う）
    left_n: Counter[str] = Counter()
    left_bytes: Counter[str] = Counter()
    for key, size, _m in left:
        left_n[bucket_of(key)] += 1
        left_bytes[bucket_of(key)] += size
    day0 = (now - timedelta(days=SHARES_BY_DAY_DAYS)).strftime("%Y-%m-%d")
    shares_by_day: Counter[str] = Counter(
        d for d in (sh.created.astimezone(timezone.utc).strftime("%Y-%m-%d") for sh in shares_left) if d >= day0)
    print(f"保存先: {st.name}  共有を必ず残す期間: {a.older_than_hours:.0f}時間  期限なしにした日時: {SHARE_NO_EXPIRY_SINCE}"
          f"  容量の目安: {a.budget_gb:g} GB" + ("（容量では消さない）" if a.budget_gb <= 0 else ""))
    print(f"削除対象: {len(victims)}件   残す: {sum(left_n.values())}件{sum(left_bytes.values()) / 1024**3:.2f} GB"
          f"（共有{len(shares_left)}件）")
    for k, v in notes.items():
        print(f"  {k}: {v}")
    for k in sorted(left_n, key=lambda x: -left_bytes[x]):
        print(f"  {k:<18} {left_n[k]:>8,}件  {left_bytes[k] / 1024**3:7.3f} GB")

    if not a.apply:
        print("（数えただけ。削除するには --applyを付ける）")
        if a.append:
            write_line(a.append, left_n, left_bytes, deleted=0, applied=False, shares_by_day=shares_by_day)
        return 0
    deleted = st.delete_many(victims)
    print(f"削除: {deleted}件")
    # **ここで一覧を取り直さない**。消した分は上の数えから引けば分かるので、取り直すと
    # 21万件ぶんのClass Aをもう一度払うことになる（2026-09-21に気付いて直した）
    print(f"使用量: {sum(left_bytes.values()) / 1024**3:.2f} GB（消したあと。一覧は取り直さない）")
    if a.append:
        write_line(a.append, left_n, left_bytes, deleted=deleted, applied=True, shares_by_day=shares_by_day)
    return 0


if __name__ == "__main__":
    sys.exit(main())
