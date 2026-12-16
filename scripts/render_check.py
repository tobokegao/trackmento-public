"""Renderのログ・イベント・メトリクスをAPIで取り、直近の状態を要約する（定期点検用）。

使い方:
  .venv/Scripts/python scripts/render_check.py [--hours 2] [--until "2026-09-28 16:40"] [--strict] [--out summary.md] [--json]

  --untilは窓の終わり（既定は今）。タイムゾーンが無ければJST。点検が飛んだ時間を後から埋めるときに使う。
  --appendと一緒なら、記録は終わりの時刻の位置に差し込む（図は時刻の順に並んでいる前提なので）。
  --fill-gapsは、--appendの記録で覆われていない時間（Renderのログが残っている約6.5日ぶん）を
  2時間前後の窓に割って古い順に点検し、最後に今の窓を見る。定期点検はこれで回す（2026-11-28）。
  GitHubのcronは1日2〜3回しか起動しないことがあり、固定の「直近2時間」だと残りが穴になっていた。
  これなら7日に1回でも起動すれば記録は欠けない。

  RENDER_API_KEY（必須）を環境変数か .envから読む。サービスはRENDER_SERVICE_NAME（既定trackmento）で探す。
  --strictは異常があれば終了コード2（GitHub Actionsで失敗扱いにして通知を出す）。

見るもの:
  - イベント: デプロイ、再起動（server_failed / server_restarted）、停止（service_suspended）
  - ログ: [stats]（経路ごとの件数・5xx）、[ua]（経路ごとのUA種別）、[src]（`?src=` の内訳）、[health] rss、[error]／Traceback、[loop] lag、[share] budget／quota、共有数の復元
  - メトリクス: 帯域（1時間ごと）、メモリ・CPUの最大
判定の閾値は環境変数で変えられる（CHECK_BW_GB_PER_HOURなど。下のTHRESHOLDS参照）。
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict, Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

API = "https://api.render.com/v1"
ROOT = Path(__file__).resolve().parent.parent
JST = timezone(timedelta(hours=9))

# インスタンスの種類 → (vCPU, メモリMB)。メモリの閾値はここから出すので、種類を変えたら点検も自動で追随する。
# APIが返すのは "1c_2g"（1 vCPU / 2GB）のような形式で、これは _PLAN_REで解く。下は名前で返る分。
PLAN_SPECS = {
    "free": (0.1, 512), "starter": (0.5, 512), "standard": (1.0, 2048),
    "pro": (2.0, 4096), "pro_plus": (4.0, 8192), "pro_max": (4.0, 16384), "pro_ultra": (8.0, 32768),
}
# "1c_2g" / "0_5c_512m" のような形式。cの前がvCPU、その後ろがg(GB) かm(MB)
_PLAN_RE = re.compile(r"^(\d+)(?:_(\d+))?c_(\d+)([gm])$")
_FALLBACK_MEM_MB = 512   # 種類が取れなかったときに使う（いちばん小さい構成に合わせて、見逃すより誤検知する側に倒す）


def spec_of(plan: str) -> tuple[float | None, int]:
    """インスタンスの種類 → (vCPU, メモリMB)。読めなければ (None, 512)。"""
    if plan in PLAN_SPECS:
        return PLAN_SPECS[plan]
    m = _PLAN_RE.match(plan)
    if not m:
        return None, _FALLBACK_MEM_MB
    cpu = float(f"{m.group(1)}.{m.group(2)}") if m.group(2) else float(m.group(1))
    mem = int(m.group(3)) * (1024 if m.group(4) == "g" else 1)
    return cpu, mem

WATCH_AS_MB = int(os.getenv("CHECK_WATCH_AS_MB", "512"))   # メモリ系の閾値をこの上限の分で見る（0で実際の種類どおり）

THRESHOLDS = {
    "bw_gb_per_hour": float(os.getenv("CHECK_BW_GB_PER_HOUR", "1.0")),   # 1時間の転送量がこれを超えたら異常
    "rss_mb": float(os.getenv("CHECK_RSS_MB", "0")) or 0.0,               # [health] rssの最大。0なら種類から出す
    "memory_gb": float(os.getenv("CHECK_MEMORY_GB", "0")) or 0.0,         # メトリクスのメモリ最大。0なら種類から出す
    "5xx_total": int(os.getenv("CHECK_5XX_TOTAL", "20")),                 # 期間内の5xx合計
    "5xx_share": int(os.getenv("CHECK_5XX_SHARE", "5")),                  # /shareと /share/uploadの5xx合計
    # /image-proxyの5xxは**配信元都合**（消えた画像の404）が大半で、こちらでは直せない。
    # 合計に混ぜると「異常あり」のメールがそればかりになって、直すべきものが埋もれる。
    # 別枠にして、要求のうち何割かで見る（うちのバグで全部404になるような壊れ方は拾える）
    "5xx_proxy_ratio": float(os.getenv("CHECK_5XX_PROXY_RATIO", "0.10")),
    "5xx_proxy_min": int(os.getenv("CHECK_5XX_PROXY_MIN", "50")),
    "errors": int(os.getenv("CHECK_ERRORS", "10")),                       # [error]／Tracebackの行数
    "lag_lines": int(os.getenv("CHECK_LAG_LINES", "5")),                  # 2秒以上の [loop] lagの行数（1秒前後は描画の待ちで普段から出る）
}


def _load_dotenv() -> None:
    p = ROOT / ".env"
    if not p.is_file():
        return
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        k, v = k.strip(), v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v


# RenderのAPIは経路ごとにレート制限がある（`/logs` は30回/分。応答のRatelimit-* に出る）。
# **こちらから間隔を空けて出す**（2026-09-20）。長い窓（`--hours 12`）だとページ数が増えて上限に当たり、
# 点検そのものが「異常あり」で落ちていた。上限に当たってから待つだけでは足りない（下の429の扱いも直した）
_RATE_WINDOW = 60.0
_RATE_MAX = 28          # 30のうち2件は余裕として残す
_calls: dict[str, list[float]] = {}


def _pace(path: str) -> None:
    """同じ経路への要求が1分に `_RATE_MAX` を超えないように、必要なら待つ"""
    now = time.time()
    hist = [t for t in _calls.get(path, []) if now - t < _RATE_WINDOW]
    if len(hist) >= _RATE_MAX:
        wait = _RATE_WINDOW - (now - hist[0]) + 0.5
        if wait > 0:
            time.sleep(wait)
            now = time.time()
            hist = [t for t in hist if now - t < _RATE_WINDOW]
    hist.append(now)
    _calls[path] = hist


def _get(path: str, params: dict | None = None, key: str = "") -> object:
    qs = urllib.parse.urlencode({k: v for k, v in (params or {}).items() if v is not None}, doseq=True)
    url = f"{API}{path}" + (f"?{qs}" if qs else "")
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {key}", "Accept": "application/json"})
    _pace(path)
    timeouts = 0
    for attempt in range(8):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 7:
                # /logsは30回/分。**Ratelimit-Resetは「あと何秒か」で返る**（UTCの時刻ではない。
                # 時刻として読んでいたため `float(reset) - time.time()` が大きな負になり、毎回1秒しか
                # 待たずに6回とも429で落ちていた。2026-09-19 21:14の点検がこれで「異常あり」になった）。
                # 大きい値なら時刻として解釈する（仕様が変わっても壊れないように）
                reset = e.headers.get("Ratelimit-Reset") or e.headers.get("RateLimit-Reset")
                if reset and reset.isdigit():
                    n = float(reset)
                    wait = n - time.time() + 1 if n > 10 ** 9 else n + 1
                else:
                    wait = float(e.headers.get("Retry-After") or 5 * (attempt + 1))
                wait = min(max(wait, 1.0), 90.0)
                print(f"[warn] 429 {path}: limit={e.headers.get('Ratelimit-Limit')} remaining={e.headers.get('Ratelimit-Remaining')} → {wait:.0f}秒待つ", file=sys.stderr)
                time.sleep(wait)
                continue
            body = e.read().decode("utf-8", "replace")[:300]
            raise RuntimeError(f"Render API {e.code} {path}: {body}") from e
        except (TimeoutError, urllib.error.URLError) as e:
            # 時間切れは待ってから2回まで試し直す。09:07 JSTごろの回でRenderのAPIが30秒以内に
            # 返さず、点検ごと「異常あり」になっていた（12/03・12/07・12/11・12/16。次の回では
            # 同じ窓が問題なく取れていたので一時的な遅れ）。2026-12-17。
            # HTTPErrorはURLErrorの子だが、上のexceptが先に受けるのでここには来ない
            is_timeout = isinstance(e, TimeoutError) or isinstance(getattr(e, "reason", None), TimeoutError)
            if not is_timeout or timeouts >= 2:
                raise
            timeouts += 1
            wait = 15 * timeouts
            print(f"[warn] 時間切れ {path} → {wait}秒待って試し直す（{timeouts}/2）", file=sys.stderr)
            time.sleep(wait)
    raise RuntimeError(f"Render API 429が続く: {path}")


def _iso(t: datetime) -> str:
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


RESTART_WINDOW_S = 300   # この秒数内に続くuptimeの戻りは、同じ入れ替え（新旧の並走）とみなす

# Render側の保守の入れ替え（終わりの方だけ数える。1回の保守で1つ）と、要約で「その他」に出さない種類
UPKEEP_EVENTS = ("maintenance_ended", "zero_downtime_redeploy_ended")
KNOWN_EVENTS = {"deploy_started", "deploy_ended", "build_started", "build_ended", "server_available",
                "maintenance_started", "zero_downtime_redeploy_started", *UPKEEP_EVENTS}


def _dt(s: str) -> datetime | None:
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except Exception:
        return None


def _jst(s: str) -> str:
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone(timedelta(hours=9))).strftime("%m/%d %H:%M")
    except Exception:
        return s


# ---- 取得 ----

def plan_of(svc: dict) -> str:
    """サービスのインスタンス種類（free / starter / standard …）。取れなければ空文字。"""
    d = svc.get("serviceDetails") or {}
    raw = d.get("plan") or svc.get("plan") or ""
    return str(raw).strip().lower().replace(" ", "_").replace("-", "_")


def thresholds_for(plan: str) -> tuple[dict, float | None, int]:
    """インスタンスの種類に合わせた閾値と (vCPU, メモリMB) を返す。

    メモリ系の閾値は種類から出す（環境変数で指定があればそちら）。FreeとStandardでは
    上限が512MBと2GBで4倍違うので、固定値のままだと種類を変えた後に誤検知が続く。
    """
    cpu_alloc, mem_mb = spec_of(plan)
    T = dict(THRESHOLDS)
    # 実際の上限がWATCH_AS_MBより大きいときは、WATCH_AS_MB（Starterの512MB）の上限として見張る（2026-10-18）。
    # Starterに下げる前にStandardのまま確かめるための上限だった（2026-10-31にStarterへ下げたので、今は実際の種類と同じ）。0で実際の種類どおりに戻る
    watch_mb = min(mem_mb, WATCH_AS_MB) if WATCH_AS_MB > 0 else mem_mb
    T["memory_gb"] = T["memory_gb"] or watch_mb * 0.90 / 1024   # 上限の90%
    T["rss_mb"] = T["rss_mb"] or watch_mb * 0.78                # 上限の78%（残りは描画中の一時的な山に充てる）
    return T, cpu_alloc, mem_mb


def find_service(key: str, name: str) -> dict:
    items = _get("/services", {"name": name, "limit": 20}, key)
    svcs = [it["service"] for it in items if it.get("service", {}).get("name") == name]
    if not svcs:
        raise RuntimeError(f"サービス '{name}' が見つかりません（RENDER_SERVICE_NAMEを確認）")
    web = [s for s in svcs if s.get("type") == "web_service"]
    return (web or svcs)[0]


def fetch_events(key: str, sid: str, start: datetime, end: datetime) -> list[dict]:
    items = _get(f"/services/{sid}/events", {"startTime": _iso(start), "endTime": _iso(end), "limit": 100}, key)
    return [it["event"] for it in items]


LOG_TEXT = ["[stats]*", "[ua]*", "[src]*", "[ref]*", "[health]*", "[error]*", "[5xx]*", "[loop]*", "[share]*", "[search]*", "[srch]*", "[out]*", "[vocadb]*", "[client]*", "[img]*", "[upload]*", "[mem]*", "Traceback*", "ERROR:*"]


# 1時間あたりに読むページ数の見込み（1ページ100行）。印付きの行は実測で1時間600〜800行ほど
# （[stats] と [ua] が経路ごとに60秒おき、[health] も60秒おき）。多めに見積もり、読み切れなければ要約に出す
PAGES_PER_HOUR = 12
MAX_PAGES = 600          # 50時間ぶん。/logsは30回/分なので、これで20分ほど


def fetch_logs(key: str, owner: str, sid: str, start: datetime, end: datetime,
               max_pages: int | None = None) -> tuple[list[dict], str | None]:
    """古い順に読む（100行ずつ。hasMoreの間nextStartTime/nextEndTimeで続きを取る）。
    /logsは30回/分の制限があるので、要約に使う印付きの行だけtextで絞る（トレースバックの本文は取らない）。
    **ページ数の上限は窓の長さから決める**（2026-09-19）。以前は25ページ（2,500行）固定で、10時間の点検だと
    窓の前半しか集計していなかった。それでも読み切れなければ、どこまで読んだか（最後の行の時刻）を返す"""
    if max_pages is None:
        hours = (end - start).total_seconds() / 3600
        max_pages = min(MAX_PAGES, max(25, math.ceil(hours * PAGES_PER_HOUR)))
    out: list[dict] = []
    s, e = _iso(start), _iso(end)
    for _ in range(max_pages):
        page = _get("/logs", {"ownerId": owner, "resource": sid, "startTime": s, "endTime": e, "limit": 100, "direction": "forward", "text": LOG_TEXT}, key)
        out.extend(page.get("logs", []))
        if not page.get("hasMore"):
            return out, None
        s, e = page.get("nextStartTime") or s, page.get("nextEndTime") or e
    return out, (out[-1].get("timestamp") if out else s)


def fetch_tracebacks(key: str, owner: str, sid: str, at: list[str], most: int = 3) -> list[tuple[str, list[str]]]:
    """Tracebackの本文を取り直す。ふだんは印付きの行だけtextで絞って読むので、本文（`File …` の行や
    例外の名前）が取れず、「Tracebackが5件」としか分からなかった（2026-09-19）。
    時刻の近いものは1つにまとめ、最初の `most` 件だけ、その時刻から3秒ぶんを絞らずに読む"""
    out: list[tuple[str, list[str]]] = []
    last = None
    for ts in at:
        t = _dt(ts)
        if t is None or (last is not None and (t - last).total_seconds() < 5):
            continue
        last = t
        try:
            page = _get("/logs", {"ownerId": owner, "resource": sid, "startTime": _iso(t), "endTime": _iso(t + timedelta(seconds=3)),
                                  "limit": 60, "direction": "forward"}, key)
        except RuntimeError as ex:
            out.append((ts, [f"（取れなかった: {ex}）"]))
        else:
            body = [(it.get("message") or "")[:200] for it in page.get("logs", [])]
            body = [b for b in body if not b.startswith(("[stats]", "[ua]", "[health]", "[src]", "[ref]", "[mem]"))]
            # 頭（何の例外か）と尻（例外の名前と中身）だけ残す。間の `File …` の行はライブラリの奥が大半
            out.append((ts, body if len(body) <= 12 else body[:3] + ["…"] + body[-8:]))
        if len(out) >= most:
            break
    return out


def fetch_metric(key: str, kind: str, sid: str, start: datetime, end: datetime, resolution: int, method: str | None = None) -> tuple[str, list[tuple[str, float]]]:
    """(unit, [(timestamp, value), …])。unitはAPIが返すもの（bytes / MB / GBなど。空なら不明）。"""
    params = {"resource": sid, "startTime": _iso(start), "endTime": _iso(end), "resolutionSeconds": resolution}
    if method:
        params["aggregationMethod"] = method
    try:
        series = _get(f"/metrics/{kind}", params, key)
    except RuntimeError as ex:
        print(f"[warn] metrics/{kind}: {ex}", file=sys.stderr)
        return "", []
    unit = ""
    vals: list[tuple[str, float]] = []
    for ts in series or []:
        unit = unit or str(ts.get("unit") or "")
        for v in ts.get("values", []):
            unit = unit or str(v.get("unit") or "")
            vals.append((v.get("timestamp", ""), float(v.get("value") or 0)))
    return unit, vals


def fetch_bw_sources(key: str, sid: str, start: datetime, end: datetime) -> dict[str, float]:
    """帯域の経路別の合計（GB）。

    `/metrics/bandwidth`（`gb`）はすでにこの合計（http＋nat…）に当たる。2026-10-21に実機で確かめた
    （合計6.9MB＝gb 0.007）。ここで取るのは請求画面の内訳（HTTP応答 / サービス発）と並べて読むための内訳だけ。
    返すのは `{"http": …, "nat": …, "privatelink": …, "websocket": …}`。取れなければ空（点検は止めない）"""
    params = {"resource": sid, "startTime": _iso(start), "endTime": _iso(end), "resolutionSeconds": 3600}
    try:
        resp = _get("/metrics/bandwidth-sources", params, key)
    except RuntimeError as ex:
        print(f"[warn] metrics/bandwidth-sources: {ex}", file=sys.stderr)
        return {}
    out: dict[str, float] = {}
    try:
        series = resp.get("data") if isinstance(resp, dict) else resp
        for ts in series or []:
            # labelsは [{"field": "trafficSource", "value": "http"}, …] の並び。単位は系列ごとに付く（mb）
            labels = {x.get("field"): x.get("value") for x in ts.get("labels") or []}
            src = str(labels.get("trafficSource") or "")
            if not src or src == "total":
                continue
            out[src] = out.get(src, 0.0) + _to_gb(sum(float(v.get("value") or 0) for v in ts.get("values", [])), str(ts.get("unit") or ""))
    except (AttributeError, TypeError, ValueError) as ex:   # 形が想定と違っても点検は止めない。生の形を残して直す手掛かりにする
        print(f"[warn] metrics/bandwidth-sources: 形が読めない（{type(ex).__name__}: {ex}）: {json.dumps(resp, ensure_ascii=False)[:600]}", file=sys.stderr)
        return {}
    return out


def _to_gb(value: float, unit: str) -> float:
    """APIのunitを見てGBに直す（bytes / KB / MB / GB / bytes per secondなど）。不明ならbytesとみなす。"""
    u = (unit or "").lower()
    if u.startswith("gb") or u.startswith("gib"):
        return value
    if u.startswith("mb") or u.startswith("mib"):
        return value / 1024
    if u.startswith("kb") or u.startswith("kib"):
        return value / 1024 ** 2
    return value / 1024 ** 3


# ---- ログの読み取り ----

STATS_RE = re.compile(r"(\S+?):(\d+)件/([\d.]+)s/max([\d.]+)s(?:/5xx(\d+))?(?:/h([\d.]+))?")
# 待ち時間の区切り（秒）。backend/loadstats.pyのLAT_BUCKETSと同じ。[stats] と [srch] の `/h` は区切りごとの件数
LAT_BUCKETS = (0.25, 0.5, 1, 2, 5, 10, 20)
ALWAYS_PATHS = ("/share/upload", "/share", "/from-url", "/from-playlist", "/hiccup")
# [srch] vocadb:db3/r2/net5/fail1/max8.0s/h… の1ソースぶん（ソースごとの検索。backend/loadstats.pyの _srch_stats）
SRCH_RE = re.compile(r"(\S+?):db(\d+)/r2(\d+)/net(\d+)/fail(\d+)/max([\d.]+)s/h([\d.]+)")


def _add_hist(acc: list[int], h: str) -> None:
    for i, n in enumerate(h.split(".")[: len(acc)]):
        acc[i] += int(n or 0)


def _pct(hist: list[int], q: float) -> str:
    """区切りごとの件数から「qの割合がこれ以内」を出す（区切りの上端で答える。「≤ 2秒」の形）"""
    total = sum(hist)
    if not total:
        return "—"
    run = 0
    for i, n in enumerate(hist):
        run += n
        if run >= total * q:
            return f"≤ {LAT_BUCKETS[i]:g}秒" if i < len(LAT_BUCKETS) else f"> {LAT_BUCKETS[-1]:g}秒"
    return "—"
# [ua] /s/*:人=60,プレビュー=80 /image-proxy:人=300 … の1経路ぶん
UA_RE = re.compile(r"(\S+?):((?:[^\s=,]+=\d+)(?:,[^\s=,]+=\d+)*)")
HEALTH_RE = re.compile(r"\[health\] rss=(\d+)MB uptime=(\d+)s")
LAG_RE = re.compile(r"\[loop\] lag=([\d.]+)s")
# [mem] rss=337>330MB blocks=… img_index=… … [objs=… top=dict:…,list:…]。10分ごとのgc＋malloc_trimの前後（2026-10-06）
MEM_RSS_RE = re.compile(r"rss=(\d+)>(\d+)MB")
RESTORE_RE = re.compile(r"本日の共有数を復元: (\d+) ?件")
# [5xx] <件数> <status> <パス種別> <理由>。HTTPExceptionで返した5xxの内訳。
# backend/main.pyの _log_5xxが理由ごとに数え、_load_monitorが [stats] と同じ60秒窓で出す
FIVEXX_RE = re.compile(r"^\[5xx\] (\d+) (\d{3}) (\S+) (.*)$")


def analyze_logs(logs: list[dict]) -> dict:
    per_path: dict[str, dict] = defaultdict(lambda: {"count": 0, "5xx": 0, "max_s": 0.0, "peak_per_min": 0,
                                                     "hist": [0] * (len(LAT_BUCKETS) + 1)})
    per_src: dict[str, dict] = defaultdict(lambda: {"db": 0, "r2": 0, "net": 0, "fail": 0, "max_s": 0.0,
                                                    "hist": [0] * (len(LAT_BUCKETS) + 1)})
    client: Counter[str] = Counter()   # [client] ブラウザ側で起きた失敗の種類 → 件数
    img: Counter[str] = Counter()      # [img] imgcacheの当たり外れ（hit/miss/put/stale）
    vocadb: Counter[str] = Counter()   # [vocadb] VocaDBへ聞いた回数と、覚えていて聞かずに済んだ回数
    out: Counter[str] = Counter()      # [out] 外へ出した要求のホスト → 件数
    upload = {"n": 0, "recv_max": 0.0, "save_max": 0.0, "cut": 0, "busy": 0, "kb": [],
              "recv_h": [0] * (len(LAT_BUCKETS) + 1)}   # [upload] 共有の送信の内訳
    ua_by_path: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    rss: list[tuple[str, int]] = []
    mem: list[dict] = []     # [mem] の1行ずつ（trim前後のRSSと中身の数）
    errors: list[str] = []
    fivexx: dict[str, int] = defaultdict(int)   # "statusパス種別 理由" → 件数（省略分を含む）
    lags: list[float] = []
    budget_lines: list[str] = []
    search_fail = 0
    tb_at: list[str] = []    # Tracebackの時刻（本文を取り直すため）
    search_fail_by: dict[str, int] = defaultdict(int)   # "ソース 理由" → 件数（省略分を含む）
    restored: list[tuple[str, int]] = []
    uptime_resets = 0        # 入れ替え単位にまとめた回数（判定に使う）
    uptime_reset_lines = 0   # 生の「戻り」行数（並走で膨らむ）
    uptime_reset_at: list[str] = []
    last_reset_at = None
    last_uptime = None
    src_counts: Counter[str] = Counter()
    ref_counts: Counter[str] = Counter()   # Refererのホスト名
    for lg in logs:
        m, ts = lg.get("message", ""), lg.get("timestamp", "")
        if m.startswith("[stats]"):
            for path, cnt, total, mx, e5, h in STATS_RE.findall(m):
                p = per_path[path]
                p["count"] += int(cnt)
                p["5xx"] += int(e5 or 0)
                p["max_s"] = max(p["max_s"], float(mx))
                p["peak_per_min"] = max(p["peak_per_min"], int(cnt))
                if h:
                    _add_hist(p["hist"], h)
        elif m.startswith("[srch]"):
            for src, db, r2, net, fail, mx, h in SRCH_RE.findall(m):
                p = per_src[src]
                for k, v in (("db", db), ("r2", r2), ("net", net), ("fail", fail)):
                    p[k] += int(v)
                p["max_s"] = max(p["max_s"], float(mx))
                _add_hist(p["hist"], h)
        elif m.startswith("[upload]"):
            kv = dict(x.split("=", 1) for x in m[len("[upload]"):].split() if "=" in x)
            upload["n"] += int(kv.get("n", 0))
            upload["recv_max"] = max(upload["recv_max"], float(kv.get("recv_max", "0s").rstrip("s")))
            upload["save_max"] = max(upload["save_max"], float(kv.get("save_max", "0s").rstrip("s")))
            upload["cut"] += int(kv.get("cut", 0))
            upload["busy"] += int(kv.get("busy", 0))
            if kv.get("kb_med"):
                upload["kb"].append(float(kv["kb_med"]))
            if kv.get("recv_h"):
                _add_hist(upload["recv_h"], kv["recv_h"])
        elif m.startswith("[img]"):
            for pair in m[len("[img]"):].split():
                k, _, n = pair.rpartition("=")
                if k and n.isdigit():
                    img[k] += int(n)
        elif m.startswith("[client]"):
            for pair in m[len("[client]"):].split():
                k, _, n = pair.rpartition("=")
                if k and n.isdigit():
                    client[k] += int(n)
        elif m.startswith("[out]"):
            for pair in m[len("[out]"):].split():
                k, _, n = pair.rpartition("=")
                if k and n.isdigit():
                    out[k] += int(n)
        elif m.startswith("[vocadb]"):
            for pair in m[len("[vocadb]"):].split():
                k, _, n = pair.rpartition("=")
                if k and n.isdigit():
                    vocadb[k] += int(n)
        elif m.startswith("[ref]"):
            for pair in m[len("[ref]"):].split():
                k, _, n = pair.rpartition("=")
                if k and n.isdigit():
                    ref_counts[k] += int(n)
        elif m.startswith("[src]"):
            # どこから来たか（`?src=…`）。貼る側が付けた印を数えるだけ
            for pair in m[len("[src]"):].split():
                name, _, n = pair.partition("=")
                if n.isdigit():
                    src_counts[name] += int(n)
        elif m.startswith("[ua]"):
            for path, kinds in UA_RE.findall(m[len("[ua]"):]):
                for pair in kinds.split(","):
                    kind, _, n = pair.partition("=")
                    ua_by_path[path][kind] += int(n)
        elif m.startswith("[mem]"):
            kv = dict(x.split("=", 1) for x in m[len("[mem]"):].split() if "=" in x)
            if (mr := MEM_RSS_RE.search(m)):
                kv["before"], kv["after"] = int(mr.group(1)), int(mr.group(2))
            kv.pop("rss", None)
            mem.append(kv)
        elif (h := HEALTH_RE.search(m)):
            r, up = int(h.group(1)), int(h.group(2))
            rss.append((ts, r))
            if last_uptime is not None and up < last_uptime:
                # 入れ替え中は新旧のプロセスが並走し、両方の [health] が交互に出るので
                # 1回の入れ替えが2〜3行の「戻り」として現れる。近い時刻のものは1回にまとめる
                t = _dt(ts)
                if last_reset_at is None or t is None or (t - last_reset_at).total_seconds() > RESTART_WINDOW_S:
                    uptime_resets += 1
                    if len(uptime_reset_at) < 8:
                        uptime_reset_at.append(f"{_jst(ts)} {last_uptime}→{up}s")
                uptime_reset_lines += 1
                last_reset_at = t or last_reset_at
            last_uptime = up
        elif (lm := LAG_RE.search(m)):
            lags.append(float(lm.group(1)))
        elif (fm := FIVEXX_RE.match(m)):
            fivexx[f"{fm.group(2)} {fm.group(3)} {fm.group(4)}"] += int(fm.group(1))
        elif m.startswith("[error]") or m.startswith("Traceback") or m.startswith("ERROR:"):
            errors.append(f"{_jst(ts)} {m[:160]}")
            if m.startswith("Traceback"):
                tb_at.append(ts)
        elif "[share] budget" in m or "[share] quota" in m:
            budget_lines.append(f"{_jst(ts)} {m[:160]}")
        elif "[search]" in m and "failed" in m:
            # 「[search] vocadb failed: TimeoutError（ほか3件を省略）」。どのソースが何で落ちたかを数える
            sm = re.search(r"\[search\] (\S+) failed: (.*?)(?:（ほか ?(\d+) ?件を省略）)?$", m)
            n = 1 + int(sm.group(3) or 0) if sm else 1
            search_fail += n
            if sm:
                search_fail_by[f"{sm.group(1)} {sm.group(2)[:80]}"] += n
        elif (rm := RESTORE_RE.search(m)):
            restored.append((ts, int(rm.group(1))))
    return {
        "lines": len(logs),
        "per_path": dict(per_path),
        "per_src": dict(per_src),
        "client": dict(client),
        "img": dict(img),
        "vocadb": dict(vocadb),
        "out": dict(out),
        "upload": upload,
        "ua_by_path": {k: dict(v) for k, v in ua_by_path.items()},
        "src_counts": dict(src_counts),
        "ref_counts": dict(ref_counts),
        "rss": rss,
        "mem": mem,
        "errors": errors,
        "fivexx": dict(fivexx),
        "lags": lags,
        "budget_lines": budget_lines,
        "search_fail": search_fail,
        "search_fail_by": dict(search_fail_by),
        "tb_at": tb_at,
        "restored": restored,
        "uptime_resets": uptime_resets,
        "uptime_reset_lines": uptime_reset_lines,
        "uptime_reset_at": uptime_reset_at,
    }


# ---- 要約 ----

def summarize(svc: dict, hours: float, events: list[dict], la: dict, bw: tuple[str, list], mem: tuple[str, list], cpu: tuple[str, list],
              until: datetime | None = None, bws: dict[str, float] | None = None) -> tuple[str, list[str]]:
    plan = plan_of(svc)
    T, cpu_alloc, mem_mb = thresholds_for(plan)
    problems: list[str] = []
    lines: list[str] = []
    if until:
        s_jst = (until - timedelta(hours=hours)).astimezone(JST).strftime("%Y-%m-%d %H:%M")
        lines.append(f"## Render点検: {svc.get('name')}（{s_jst}〜{until.astimezone(JST):%H:%M} JSTの{hours:g}時間、後から埋めた分）")
    else:
        now_jst = datetime.now(JST).strftime("%Y-%m-%d %H:%M JST")
        lines.append(f"## Render点検: {svc.get('name')}（直近{hours:g}時間、{now_jst}）")
    lines.append(f"- インスタンス: {plan or '不明'}"
                 + (f"（{cpu_alloc:g} vCPU / {mem_mb} MB）" if cpu_alloc else f"（種類が読めないので{mem_mb} MBとして判定）")
                 + (f"。メモリの閾値は{WATCH_AS_MB} MB上限の分（rss {T['rss_mb']:.0f} / 全体 {T['memory_gb'] * 1024:.0f} MB）で見ている"
                    if 0 < WATCH_AS_MB < mem_mb else ""))

    # イベント
    ev_counts: dict[str, int] = defaultdict(int)
    for ev in events:
        ev_counts[ev.get("type", "?")] += 1
    bad_ev = {k: v for k, v in ev_counts.items() if k in ("server_failed", "server_restarted", "server_hardware_failure", "service_suspended")}
    deploys = ev_counts.get("deploy_ended", 0)
    # Render側の無停止の入れ替え（2026-12-12）。ダッシュボードでは「Maintenance deploy started/finished」と出る。
    # 12/12 07:38 JSTにこれでuptimeが戻り、「想定外の再起動」で赤になった（障害ではない。新旧の並走も出ていた）。
    # APIでは `zero_downtime_redeploy_started/ended` で来る（12/12に実物で確認。startedのtriggerは
    # 「Triggered by Render as part of routine infrastructure maintenance」、1回の保守でendedは1つ）。
    # 資料にある `maintenance_ended` も念のため数え、見知らぬ種類は下の「その他」に名前を出す。利用者が入れるメンテナンスモード（maintenance_mode_*）は別物で、数えない
    upkeep = sum(ev_counts.get(k, 0) for k in UPKEEP_EVENTS)
    other_ev = {k: v for k, v in ev_counts.items() if k not in KNOWN_EVENTS and k not in bad_ev}
    lines.append(f"- イベント: デプロイ{deploys}回（窓の20分前から数える）"
                 + (f"、Renderの保守{upkeep}回" if upkeep else "")
                 + (f"、**再起動・障害{sum(bad_ev.values())}回**（{', '.join(f'{k} {v}' for k, v in bad_ev.items())}）" if bad_ev else "、再起動・障害なし")
                 + (f"（その他: {', '.join(f'{k} {v}' for k, v in sorted(other_ev.items()))}）" if other_ev else ""))
    if bad_ev:
        problems.append(f"再起動・障害イベント{sum(bad_ev.values())}回: {', '.join(f'{k} {v}' for k, v in bad_ev.items())}")
    if la["uptime_resets"]:
        detail = "、".join(la["uptime_reset_at"]) + ("…" if la["uptime_resets"] > len(la["uptime_reset_at"]) else "")
        lines.append(f"- [health] uptimeのリセット: {la['uptime_resets']}回"
                     + (f"（戻りの行は{la['uptime_reset_lines']}。入れ替え中の新旧並走を1回にまとめた）" if la["uptime_reset_lines"] > la["uptime_resets"] else "")
                     + f": {detail}")
    if la["uptime_resets"] > deploys + upkeep:
        problems.append(f"uptimeのリセットがデプロイと保守の回数より多い（{la['uptime_resets']}回 > デプロイ{deploys}回＋保守{upkeep}回）→ 想定外の再起動")

    # 帯域（1時間刻み。値の単位はAPIのunitに従ってGB/時 に換算）
    bw_unit, bw_vals = bw
    if bw_vals:
        per_hour = [(ts, _to_gb(v, bw_unit)) for ts, v in bw_vals]
        mx = max(per_hour, key=lambda x: x[1])
        total = sum(v for _, v in per_hour)
        lines.append(f"- 帯域: 合計{total:.2f} GB、最大{mx[1]:.2f} GB/時（{_jst(mx[0])}、APIの単位: {bw_unit or '不明'}）")
        if bws:   # 請求の対象は経路の合計（HTTP応答＋サービス発）。上の数字との突き合わせ用に並べる
            lines.append("- 帯域の経路別: " + "、".join(f"{k} {v:.3f} GB" for k, v in sorted(bws.items())))
        if mx[1] > T["bw_gb_per_hour"]:
            problems.append(f"帯域{mx[1]:.2f} GB/時 が閾値{T['bw_gb_per_hour']} GB/時 を超過（{_jst(mx[0])}）")
    else:
        lines.append("- 帯域: 取得できず")

    # メモリ・CPU
    mem_unit, mem_vals = mem
    if mem_vals:
        mmax = _to_gb(max(v for _, v in mem_vals), mem_unit)
        lines.append(f"- メモリ（メトリクス）: 最大{mmax * 1024:.0f} MB（APIの単位: {mem_unit or '不明'}）")
        if mmax > T["memory_gb"]:
            problems.append(f"メモリ最大{mmax * 1024:.0f} MBが閾値{T['memory_gb'] * 1024:.0f} MBを超過")
    cpu_unit, cpu_vals = cpu
    if cpu_vals:
        alloc = f"割当は{cpu_alloc} vCPU" if cpu_alloc else "割当は不明"
        lines.append(f"- CPU: 最大{max(v for _, v in cpu_vals):.3f}（単位: {cpu_unit or '不明'}。{alloc}）")
    if la["rss"]:
        rs = [r for _, r in la["rss"]]
        lines.append(f"- [health] rss: 最小{min(rs)} / 最大{max(rs)} / 最新{rs[-1]} MB（{len(rs)}点）")
        if max(rs) > T["rss_mb"]:
            problems.append(f"[health] rss最大{max(rs)} MBが閾値{T['rss_mb']:.0f} MBを超過")
    if la.get("mem"):
        ms = la["mem"]
        drop = max((m.get("before", 0) - m.get("after", 0) for m in ms), default=0)
        f, l = ms[0], ms[-1]
        peak = max((m.get("before", 0) for m in ms), default=0)   # trimの前のRSS（窓の山）
        if peak > T["rss_mb"]:
            problems.append(f"[mem] trim前のrss最大{peak} MBが閾値{T['rss_mb']:.0f} MBを超過")
        lines.append(f"- [mem] trim後のrss: {f.get('after')}→{l.get('after')} MB（trimで減った最大{drop} MB、{len(ms)}点）"
                     f" / blocks {f.get('blocks')}→{l.get('blocks')} / img_index {l.get('img_index')}"
                     f" / search_index {l.get('search_index')} / listed {l.get('listed')} / tasks {l.get('tasks')}")
        if (d := next((m for m in reversed(ms) if m.get("top")), None)):
            lines.append(f"- [mem] 入れ物の数: objs {d.get('objs')} / 上位{d.get('top')}")

    # 経路
    pp = la["per_path"]
    # **`/image-proxy` は合計から外す**（配信元都合の404が大半。下で別に見る）
    total_5xx = sum(p["5xx"] for k, p in pp.items() if k != "/image-proxy")
    share_5xx = sum(p["5xx"] for k, p in pp.items() if k in ("/share", "/share/upload"))
    proxy = pp.get("/image-proxy") or {"count": 0, "5xx": 0}
    top = sorted(pp.items(), key=lambda kv: kv[1]["count"], reverse=True)[:8]
    # 件数が少なくても必ず出す経路（共有とURLからの取得。件数順の上位8に入らず見落としていた。2026-09-19）
    for k in ALWAYS_PATHS:
        if k in pp and all(k != t for t, _ in top):
            top.append((k, pp[k]))
    if la.get("cut_at"):
        # 読み切れなかったことを黙らない（件数・最大値・5xxはここまでの分しか入っていない）
        lines.append(f"- **ログを読み切れなかった**: {_jst(la['cut_at'])}までの{la['lines']}行で集計"
                     f"（上限{MAX_PAGES}ページ。窓を短くするかPAGES_PER_HOURを見直す）")
    lines.append(f"- 要求（ログ{la['lines']}行から集計）: 5xx合計{total_5xx}"
                 f"（`/image-proxy` を除く）、共有の5xx {share_5xx}"
                 + (f"、`/image-proxy` の5xx {proxy['5xx']}／{proxy['count']}件"
                    f"（{proxy['5xx'] / proxy['count'] * 100:.1f}%）" if proxy["count"] else ""))
    for k, p in top:
        # p50 / p95は区切りごとの件数から出す（入れる前のログには無いので、その窓では「—」）
        lat = f"、半分が{_pct(p['hist'], 0.5)}・95% が{_pct(p['hist'], 0.95)}" if sum(p["hist"]) else ""
        lines.append(f"  - `{k}` {p['count']}件、最大{p['max_s']:.1f}秒{lat}、ピーク{p['peak_per_min']}件/分" + (f"、5xx {p['5xx']}" if p["5xx"] else ""))
    fx = la.get("fivexx") or {}
    if fx:
        lines.append("  - 5xxの内訳（[5xx] 行。HTTPExceptionで返したもの）:")
        for k, n in sorted(fx.items(), key=lambda kv: -kv[1])[:6]:
            lines.append(f"    - {n}件 `{k}`")
    if proxy["count"] and proxy["5xx"] >= T["5xx_proxy_min"] and proxy["5xx"] / proxy["count"] > T["5xx_proxy_ratio"]:
        problems.append(f"`/image-proxy` の5xxが{proxy['5xx']}件（要求の "
                        f"{proxy['5xx'] / proxy['count'] * 100:.1f}%）。配信元都合ではなく、"
                        f"こちらの組み立てが壊れている可能性がある")
    if total_5xx > T["5xx_total"]:
        problems.append(f"5xx合計{total_5xx}が閾値{T['5xx_total']}を超過")
    if share_5xx > T["5xx_share"]:
        problems.append(f"共有の5xx {share_5xx}が閾値{T['5xx_share']}を超過")

    # User-Agentの内訳（robots.txtで減らせるぶんと、減らしてはいけないぶんを分けて見る）
    ua = la.get("ua_by_path") or {}
    if ua:
        total: dict[str, int] = {}
        for kinds in ua.values():
            for k, n in kinds.items():
                total[k] = total.get(k, 0) + n
        grand = sum(total.values()) or 1
        lines.append("- User-Agent: " + "、".join(
            f"{k} {n}件（{n * 100 // grand}%）" for k, n in sorted(total.items(), key=lambda kv: -kv[1])))
        for path, kinds in sorted(ua.items(), key=lambda kv: -sum(kv[1].values()))[:5]:
            sub = sum(kinds.values()) or 1
            human = kinds.get("人", 0) + kinds.get("不明", 0)
            lines.append(f"  - `{path}` " + "、".join(
                f"{k} {n}" for k, n in sorted(kinds.items(), key=lambda kv: -kv[1]))
                + f"（人以外{(sub - human) * 100 // sub}%）")

    # どこから来たか（`?src=…`）。投稿に貼ったリンクの印を数えるだけで、人は特定しない
    ref = la.get("ref_counts") or {}
    if ref:
        lines.append("- どこから来たか（Refererのホスト）: " + "、".join(
            f"{k} {n}件" for k, n in sorted(ref.items(), key=lambda kv: -kv[1])[:10]))
    src = la.get("src_counts") or {}
    if src:
        lines.append("- 流入の印（`?src=`）: " + "、".join(
            f"{k} {n}件" for k, n in sorted(src.items(), key=lambda kv: -kv[1])))

    # エラー・lag・予算
    lines.append(f"- エラー行: {len(la['errors'])}、[loop] lag: {len(la['lags'])}行（最大{max(la['lags']) if la['lags'] else 0:.1f}秒）、検索失敗: {la['search_fail']}")
    for e in la["errors"][:5]:
        lines.append(f"  - {e}")
    for k, n in sorted((la.get("search_fail_by") or {}).items(), key=lambda kv: -kv[1])[:8]:
        lines.append(f"  - 検索失敗{n}件 `{k}`")
    # ソースごとの検索（覚えていた / 外へ聞いた / 失敗 と、外へ聞いた時間）
    for src, p in sorted((la.get("per_src") or {}).items(), key=lambda kv: -(kv[1]["db"] + kv[1]["r2"] + kv[1]["net"] + kv[1]["fail"])):
        n = p["db"] + p["r2"] + p["net"] + p["fail"]
        hit = (p["db"] + p["r2"]) / n * 100 if n else 0
        lines.append(f"  - 検索 `{src}` {n}回: 覚えていた{p['db'] + p['r2']}（うちR2の控え{p['r2']}、{hit:.0f}%）、"
                     f"外へ{p['net']}、失敗{p['fail']}。外へ聞いた時間は半分が{_pct(p['hist'], 0.5)}・"
                     f"95% が{_pct(p['hist'], 0.95)}・最大{p['max_s']:.1f}秒")
    up = la.get("upload") or {}
    if up.get("n") or up.get("cut") or up.get("busy"):
        kb = sorted(up["kb"])[len(up["kb"]) // 2] if up["kb"] else 0
        lines.append(f"- 共有の送信の内訳: {up['n']}件。本文の受け取りは半分が{_pct(up['recv_h'], 0.5)}・95% が "
                     f"{_pct(up['recv_h'], 0.95)}・最大{up['recv_max']:.1f}秒、検査と保存は最大{up['save_max']:.1f}秒、"
                     f"大きさはおよそ{kb:.0f}KB、途中で切れた{up['cut']}、混雑で断った{up['busy']}")
    ob = la.get("out") or {}
    if ob:
        # 外へ出した要求（ホストごと）。各サービスの規約の上限（1分・1日）と見比べるための数字
        rows = sorted(ob.items(), key=lambda kv: -kv[1])
        lines.append(f"- 外へ出した要求: 合計{sum(ob.values())}件（1日に直すと約 {sum(ob.values()) / max(hours, 0.01) * 24:,.0f}）")
        for h, n in rows[:12]:
            lines.append(f"  - `{h}` {n}件（1日約{n / max(hours, 0.01) * 24:,.0f}、1分あたり平均{n / max(hours * 60, 0.01):.1f}）")
    vd = la.get("vocadb") or {}
    if vd:
        # VocaDBへ聞いた回数（種類ごと）。「1日数千件には事前の許可が要る」とされているので、窓の長さから1日に直して出す
        net = sum(n for k, n in vd.items() if k in ("search", "pv", "title"))
        kept = sum(n for k, n in vd.items() if k.endswith(("_mem", "_r2")))
        per_day = net / max(hours, 0.01) * 24
        lines.append(f"- VocaDBへ聞いた回数: {net}（1日に直すと約{per_day:.0f}）。覚えていて聞かずに済んだ{kept}。"
                     + "内訳 " + "、".join(f"`{k}` {n}" for k, n in sorted(vd.items(), key=lambda kv: -kv[1])))
    im = la.get("img") or {}
    if im:
        hit, miss, put, stale = (im.get(k, 0) for k in ("hit", "miss", "put", "stale"))
        rate = 100 * hit / (hit + miss) if (hit + miss) else 0.0
        # 42% が損益分岐。キャッシュが無いと37KBの画像1枚で「取り直す」＋「返す」の2回ぶん（$0.0000106）を
        # 食い、PutObject 1回は $0.0000045。下回り続けるならR2に置かないほうが安い
        note = "置き続けてよい" if rate >= 42 else "**42% を下回っている（置かないほうが安いかもしれない）**"
        lines.append(f"- 画像キャッシュ: 当たり{hit}／外れ{miss}（当たり{rate:.0f}%、分岐点42% → {note}）、"
                     f"R2に置いた{put}" + (f"（うち期限切れの取り直し{stale}）" if stale else ""))
    cl = la.get("client") or {}
    if cl:
        # ブラウザ側で起きた失敗（画面が /hiccupに送る種類と回数）。サーバーのログには他に何も残らない
        lines.append("- ブラウザ側の失敗: " + "、".join(f"`{k}` {n}" for k, n in sorted(cl.items(), key=lambda kv: -kv[1])))
    for at, body in (la.get("tb_body") or [])[:3]:
        lines.append(f"  - Tracebackの本文（{_jst(at)}）:")
        lines.append("    ```")
        lines.extend(f"    {b}" for b in body)
        lines.append("    ```")
    if len(la["errors"]) > T["errors"]:
        problems.append(f"エラー行{len(la['errors'])}が閾値{T['errors']}を超過")
    slow = [l for l in la["lags"] if l >= 2.0]
    if len(slow) > T["lag_lines"]:
        problems.append(f"[loop] lag 2秒以上が{len(slow)}行（閾値{T['lag_lines']}、最大{max(slow):.1f}秒）→ イベントループの停止（ヘルスチェック落ちの前兆）")
    if la["budget_lines"]:
        problems.append(f"[share] budget／quotaが{len(la['budget_lines'])}行（容量上限か回数上限に到達）")
        for b in la["budget_lines"][:3]:
            lines.append(f"  - {b}")
    if la["restored"]:
        ts, n = la["restored"][-1]
        lines.append(f"- 本日の共有数（最後の復元値）: {n}件（{_jst(ts)}）")

    lines.append("")
    lines.append("### 判定: " + ("**異常あり**" if problems else "正常"))
    for p in problems:
        lines.append(f"- {p}")
    return "\n".join(lines), problems


# ---- 推移の記録（2026-09-20）----
# 点検の数字はログからしか取れず、Renderのログは日が経つと消える。**点検のたびに1行残す**ようにして、
# あとから推移の図を描けるようにする（`outputs/note/series.json` は手で作っていたので09-17で止まっていた）。
# 1行1回分のJSON Lines。**語やURLは入れない**（ホスト名と件数だけ。`[out]` と同じ方針）

def _append_record(path: str, hours: float, la: dict, bw, mem, cpu, problems: list[str], end: datetime,
                   bws: dict[str, float] | None = None) -> None:
    """点検1回分をJSON Linesで書き足す。読みやすさより機械で読める形を優先する。
    `jst` は窓の終わり。`--until` で過去を埋めた回は、時刻の順になる位置に差し込む（2026-09-30）"""
    gb = sum(_to_gb(v, bw[0]) for _, v in (bw[1] or []))   # APIの単位はmbのことがある（生の値を足さない）
    rss = [v for _, v in (la.get("rss") or [])]   # (時刻, MB) の並び
    rec = {
        "jst": end.astimezone(JST).strftime("%Y-%m-%d %H:%M"),
        "hours": round(hours, 2),
        "req": sum(v["count"] for v in (la.get("per_path") or {}).values()),
        "gb": round(gb, 3),
        # 経路別の内訳（http / nat=サービス発 / privatelink / websocket）。`gb` はこの合計（2026-10-21）
        **({"gb_src": {k: round(v, 3) for k, v in sorted(bws.items())}} if bws else {}),
        "fivexx": sum(v["5xx"] for v in (la.get("per_path") or {}).values()),
        "rss": round(max(rss), 1) if rss else None,
        "cpu": round(max((v for _, v in (cpu[1] or [])), default=0.0), 3),
        "mem_mb": round(_to_mb(mem), 1) if mem[1] else None,
        "shares": (la.get("restored") or [(None, None)])[-1][1],
        "out": dict(sorted((la.get("out") or {}).items(), key=lambda kv: -kv[1])[:12]),
        "srch": {k: [v["db"], v["r2"], v["net"], v["fail"]] for k, v in (la.get("per_src") or {}).items()},
        "vocadb": la.get("vocadb") or {},
        "client": la.get("client") or {},
        "img": la.get("img") or {},
        # trim後のrss・Pythonのブロック数・入れ物の数（窓の最後の [mem]）。RSSの積み上がりの原因を探すため（2026-10-06）
        "mem": ({k: (int(v) if str(v).isdigit() else v) for k, v in la["mem"][-1].items() if k != "top"}
                if la.get("mem") else {}),
        "ng": len(problems),
    }
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(rec, ensure_ascii=False) + chr(10)
    old = p.read_text(encoding="utf-8").splitlines(keepends=True) if p.exists() else []
    # 末尾より前の時刻なら差し込む。jstは "YYYY-MM-DD HH:MM" なので文字列の比較で順が決まる
    at = len(old)
    while at and json.loads(old[at - 1])["jst"] > rec["jst"]:
        at -= 1
    if at == len(old):
        with p.open("a", encoding="utf-8") as f:
            f.write(line)
        print(f"[append] {p}に1行足した（{rec['jst']} JST）")
    else:
        p.write_text("".join(old[:at] + [line] + old[at:]), encoding="utf-8")
        print(f"[append] {p}の{at + 1}行目に差し込んだ（{rec['jst']} JST）")


def _to_mb(metric) -> float:
    """メモリの系列から最大値をMBで返す。単位の解釈は帯域と同じ `_to_gb` に任せる"""
    unit, series = metric
    top = max((v for _, v in (series or [])), default=0.0)
    return _to_gb(top, unit) * 1024


def check_window(key: str, name: str, svc: dict | None, start: datetime, end: datetime, hours: float,
                 until: datetime | None) -> tuple[str, list[str], dict]:
    """窓1つぶんを点検して (要約, 異常の一覧, 記録の材料) を返す。失敗しても例外は投げない"""
    ok = True
    try:
        svc = svc or find_service(key, name)
        sid, owner = svc["id"], svc["ownerId"]
        # **イベントは窓の20分前から取る**。デプロイの直後にプロセスが入れ替わるので、
        # 窓の開始直前に終わったデプロイだと「uptimeのリセットはあるのにデプロイが無い」ことになり、
        # 想定外の再起動として誤検知する（2026-09-14 23:30の点検で実際に出た）
        events = fetch_events(key, sid, start - timedelta(minutes=20), end)
        logs, cut_at = fetch_logs(key, owner, sid, start, end)
        la = analyze_logs(logs)
        la["cut_at"] = cut_at
        la["tb_body"] = fetch_tracebacks(key, owner, sid, la.get("tb_at") or [])
        bw_from = start.replace(minute=0, second=0, microsecond=0)
        bw = fetch_metric(key, "bandwidth", sid, bw_from, end, 3600)
        bws = fetch_bw_sources(key, sid, bw_from, end)
        mem = fetch_metric(key, "memory", sid, start, end, 300, "MAX")
        cpu = fetch_metric(key, "cpu", sid, start, end, 300, "MAX")
        text, problems = summarize(svc, hours, events, la, bw, mem, cpu, until, bws)
    except Exception as ex:
        ok = False   # API側の失敗も「異常」として要約に残す（点検が黙って止まらないように）
        problems = [f"点検自体が失敗: {type(ex).__name__}: {ex}"]
        text = "\n".join([f"## Render点検: {name}（直近{hours:g}時間）", "", "### 判定: **異常あり**", f"- {problems[0]}"])
        la = {"per_path": {}, "rss": []}
        events = []
        bw = mem = cpu = ("", [])
        bws = {}
    return text, problems, {"la": la, "events": events, "bw": bw, "mem": mem, "cpu": cpu, "bws": bws, "ok": ok,
                            "svc": svc if ok else None}


# ---- 記録の切れ目を埋める（2026-11-28）----
# Renderのログは約7日で消える。保持の端ぎりぎりは取りこぼすことがあるので6.5日にする
LOG_KEEP_H = 6.5 * 24
GAP_MIN_H = 1.0           # これより短い切れ目は埋めない。ボードの図は2時間に直して描くので、
                          # 20分の窓だと6倍に引き伸ばされて山に見える。1時間未満の取りこぼしは受け入れる
WIN_H = 2.0               # 埋める窓の目安。切れ目を等分して、どの窓も1〜3時間に収める


def find_gaps(path: str, now: datetime, keep_h: float = LOG_KEEP_H) -> list[tuple[datetime, datetime]]:
    """記録（窓の終わり `jst` と長さ `hours`）で覆われていない時間を、古い順に (始め, 終わり) で返す。
    見るのはログが残っている範囲だけ。最後の記録から今までも切れ目に入る"""
    floor = now - timedelta(hours=keep_h)
    spans = []
    p = Path(path)
    for line in (p.read_text(encoding="utf-8").splitlines() if p.exists() else []):
        if not line.strip():
            continue
        r = json.loads(line)
        e = datetime.strptime(r["jst"], "%Y-%m-%d %H:%M").replace(tzinfo=JST).astimezone(timezone.utc)
        h = float(r.get("hours") or 2)
        if e > floor:
            spans.append((e - timedelta(hours=h), e))
    spans.sort()
    gaps, cur = [], floor
    for s0, e0 in spans:
        if s0 > cur and (s0 - cur).total_seconds() / 3600 >= GAP_MIN_H:
            gaps.append((cur, s0))
        cur = max(cur, e0)
    if (now - cur).total_seconds() / 3600 >= GAP_MIN_H:
        gaps.append((cur, now))
    return gaps


def split_gap(a: datetime, b: datetime, win_h: float = WIN_H) -> list[tuple[datetime, datetime]]:
    """切れ目を等分する。端数の短い窓を作らない（2時間に直す図で山に見えるので）"""
    total = (b - a).total_seconds() / 3600
    n = max(1, round(total / win_h))
    step = (b - a) / n
    return [(a + step * k, a + step * (k + 1)) for k in range(n)]


def plan_windows(path: str, now: datetime, max_windows: int) -> tuple[list[tuple[datetime, datetime, bool]], int]:
    """点検する窓を (始め, 終わり, 記録するか) で古い順に返す。**最後は必ず今で終わる窓**。
    最後の記録から1時間未満なら、今の窓は見るだけで記録しない（前の行と重なるので）。
    上限を超えたら古いほうから max_windows-1 窓と今の窓。2つ目の値はあふれた窓の数"""
    fill = [w for g in find_gaps(path, now) for w in split_gap(*g)]
    if fill and fill[-1][1] == now:
        cur = (*fill.pop(), True)
    else:
        cur = (now - timedelta(hours=WIN_H), now, False)
    over = max(0, len(fill) - (max_windows - 1))
    return [(a, b, True) for a, b in fill[:max_windows - 1]] + [cur], over


def fill_gaps(key: str, name: str, args) -> int:
    """切れ目を古い順に埋め、最後に今の窓を見る。**req=0の窓と失敗した窓は記録しない**
    （記録すると「覆われた」ことになり、次の回で埋め直せなくなる）。
    埋める窓が1つ失敗したら残りは打ち切って今の窓だけ見る（APIが落ちているとき60窓ぶん失敗を並べない）"""
    now = datetime.now(timezone.utc)
    wins, over = plan_windows(args.append, now, args.max_windows)
    svc, results, skipped, cut = None, [], [], 0
    for k, (a, b, record) in enumerate(wins):
        is_now = k == len(wins) - 1
        if cut and not is_now:
            continue
        h = round((b - a).total_seconds() / 3600, 2)
        text, problems, rec = check_window(key, name, svc, a, b, h, None if is_now else b)
        svc = rec["svc"] or svc
        req = sum(v["count"] for v in (rec["la"].get("per_path") or {}).values())
        when = b.astimezone(JST).strftime("%m-%d %H:%M")
        if rec["ok"] and req > 0 and record:
            _append_record(args.append, h, rec["la"], rec["bw"], rec["mem"], rec["cpu"], problems, b, rec["bws"])
        elif record:
            skipped.append(f"{when}（{'点検が失敗' if not rec['ok'] else 'ログが0件'}）")
        if not rec["ok"] and not is_now:
            cut = len(wins) - 1 - k - 1
        results.append((when, h, text, problems))
    latest = results[-1][2]
    bad = [(w, h, p) for w, h, _, p in results if p]
    lines = [latest, "", f"### 記録の切れ目の埋め: {len(results)}窓（{results[0][0]}〜{results[-1][0]} JST）"]
    if over:
        lines.append(f"- 上限{args.max_windows}窓を超えた。残り{over}窓は次の回で埋める")
    if cut:
        lines.append(f"- 点検が失敗したので、残り{cut}窓は打ち切った（次の回でまた試す）")
    if not wins[-1][2]:
        lines.append("- 最後の記録から1時間たっていないので、今の窓は見ただけで記録していない")
    if skipped:
        lines.append("- 記録しなかった窓（次の回でまた試す）: " + "、".join(skipped))
    for w, h, _, p in results[:-1]:   # 今の窓の異常は上の要約に出ている
        if p:
            lines.append(f"- {w}（{h:g}時間）: " + " / ".join(p))
    text = "\n".join(lines)
    print(text)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    problems = [x for _, _, p in bad for x in p]
    return 2 if (problems and args.strict) else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hours", type=float, default=2.0, help="さかのぼる時間（既定2）")
    ap.add_argument("--until", help="窓の終わり（既定は今）。例 \"2026-09-28 16:40\"。タイムゾーンが無ければJST")
    ap.add_argument("--strict", action="store_true", help="異常があれば終了コード2")
    ap.add_argument("--out", help="要約（Markdown）を書き出すファイル")
    ap.add_argument("--json", action="store_true", help="集計結果をJSONでも標準出力に出す")
    ap.add_argument("--append", metavar="PATH", help="1行1回分の記録（JSON Lines）を書き足す。推移の図はこれを元に描く")
    ap.add_argument("--fill-gaps", action="store_true",
                    help="--appendの記録の切れ目（ログが残っている範囲）を古い順に埋めてから今の窓を見る")
    ap.add_argument("--max-windows", type=int, default=60, help="--fill-gapsで1回に点検する窓の上限（既定60）")
    args = ap.parse_args()

    _load_dotenv()
    key = os.getenv("RENDER_API_KEY", "").strip()
    if not key:
        print("RENDER_API_KEYがありません（.envか環境変数に設定）", file=sys.stderr)
        return 1
    name = os.getenv("RENDER_SERVICE_NAME", "trackmento").strip()

    until = None
    if args.until:
        try:
            until = datetime.fromisoformat(args.until.strip().replace("Z", "+00:00"))
        except ValueError:
            print(f"--untilが読めません: {args.until}（例 \"2026-09-28 16:40\"）", file=sys.stderr)
            return 1
        if until.tzinfo is None:
            until = until.replace(tzinfo=JST)
        until = until.astimezone(timezone.utc)
        if until > datetime.now(timezone.utc):
            print(f"--untilが未来です: {args.until}", file=sys.stderr)
            return 1
    if args.fill_gaps:
        if not args.append or until:
            print("--fill-gapsは--appendと一緒に、--untilなしで使う", file=sys.stderr)
            return 1
        return fill_gaps(key, name, args)
    end = until or datetime.now(timezone.utc)
    text, problems, rec = check_window(key, name, None, end - timedelta(hours=args.hours), end, args.hours, until)
    print(text)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    if args.json:
        la, events = rec["la"], rec["events"]
        print(json.dumps({"problems": problems, "per_path": la["per_path"], "rss": la["rss"][-5:], "events": [e.get("type") for e in events]}, ensure_ascii=False))
    if args.append:
        _append_record(args.append, args.hours, rec["la"], rec["bw"], rec["mem"], rec["cpu"], problems, end, rec["bws"])
    return 2 if (problems and args.strict) else 0


if __name__ == "__main__":
    sys.exit(main())
