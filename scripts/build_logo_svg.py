"""ロゴ（ドット絵）を、画面（index.html）と共有・文章ページ（backend/logo_svg.py）に埋め込むSVGにする（2026-12-20）。

    PYTHONUTF8=1 .venv/Scripts/python scripts/build_logo_svg.py          # index.htmlとbackend/logo_svg.pyを書き換える
    PYTHONUTF8=1 .venv/Scripts/python scripts/build_logo_svg.py --check  # ずれていたら1で終わる

元の絵は scripts/logo/logo_color.png（105×24ドット、等倍）。mghcさん（X @mghc0）に頼んで描いてもらったもの
（著作権は制作者に残る。商用利用・拡大縮小・配色に合わせた色の置き換えは了承済み）。
納品データのうち、白い窓と青い帯のあいだの線だけ純黒 #000000 だったので、サイトの黒 #12171b に寄せてある
（利用者の指定。納品データそのものはリポジトリの外に置いている）。

色はサイトの8色だけで描かれているので、**色ごとに1本のpathにまとめ、塗りはクラス（l0〜l7）で当てる**。
クラスの色はCSSの --logo-0〜7 で、JSの applyPalette が配色の組の8色（地・黒・装飾の6色）を入れる。
こうすると、組を替えるとロゴも組の色で描き直される（ナイトでは白と黒が入れ替わる）。
共有ページと文章ページ（backend/share.py・pages.py）は配色の組を持たないので、同じSVGを backend/logo_svg.py に書き、
色はリソの8色（下の COLORS）で固定して当てる。

**ツールバーのロゴは動く**（2026-12-20、利用者の指定: 開いたときに1周、マウスを重ねている間は繰り返す。ツールバーだけ）。
コマは納品データのおまけのアニメーション（scripts/logo/anim/01〜10.png、105×24ドット・1コマ0.2秒。純黒は #12171b に寄せた）。
各コマを「1ドット1字（0〜7＝上のクラスの番号）」の文字列にして、index.html のJSの LOGO_FRAMES（印 logo-frames の行のあいだ）に書く。
JSがその文字列から、静止画と同じ形（色ごとに1本のpath）を組んで差し替える。
"""
from __future__ import annotations

import argparse
import pathlib
import sys

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "scripts" / "logo" / "logo_color.png"
HTML = ROOT / "frontend" / "index.html"
PY = ROOT / "backend" / "logo_svg.py"
BEGIN, END = "<!-- logo:begin -->", "<!-- logo:end -->"
FBEGIN, FEND = "// logo-frames:begin\n", "  // logo-frames:end"
ANIM = ROOT / "scripts" / "logo" / "anim"

# 並びはJSの BUILTIN_PALETTES の keys と同じ（地・黒・マスタード・セルリアン・朱赤・ラベンダー・ミント・ピンク）
COLORS = ["f6f5f3", "12171b", "e6b731", "008bc7", "e5462c", "af9ee4", "80e2b9", "f594c3"]


INDEX = {tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)): n for n, c in enumerate(COLORS)}


def frame_codes(path: pathlib.Path) -> str:
    """1コマを、左上から1ドット1字（色の番号）の文字列にする。"""
    im = Image.open(path).convert("RGBA")
    if im.size != (105, 24):
        sys.exit(f"{path.name} の大きさが105×24ではない: {im.size}")
    out = []
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = im.getpixel((x, y))
            if a != 255 or (r, g, b) not in INDEX:
                sys.exit(f"{path.name} に8色以外か半透明のドットがある: ({x},{y})")
            out.append(str(INDEX[(r, g, b)]))
    return "".join(out)


def frames_js() -> str:
    files = sorted(ANIM.glob("*.png"))
    body = "".join(f'    "{frame_codes(f)}",\n' for f in files)
    return f"  const LOGO_FRAMES = [\n{body}  ];\n"


def build() -> str:
    im = Image.open(SRC).convert("RGBA")
    w, h = im.size
    px = im.load()
    index = INDEX
    paths: list[list[str]] = [[] for _ in COLORS]
    for y in range(h):
        x = 0
        while x < w:
            r, g, b, a = px[x, y]
            if a != 255 or (r, g, b) not in index:
                sys.exit(f"8色以外か半透明のドットがある: ({x},{y}) = {px[x, y]}")
            n = index[(r, g, b)]
            run = 1
            while x + run < w and px[x + run, y][:3] == (r, g, b) and px[x + run, y][3] == 255:
                run += 1
            paths[n].append(f"M{x} {y}h{run}v1h-{run}z")
            x += run
    body = "".join(f'<path class="l{n}" d="{"".join(p)}"/>' for n, p in enumerate(paths) if p)
    return (f'<svg class="logo-art" viewBox="0 0 {w} {h}" shape-rendering="crispEdges" '
            f'aria-hidden="true" focusable="false">{body}</svg>')


def py_module(svg: str) -> str:
    css = " ".join(f".logo-art .l{n} {{ fill: #{c}; }}" for n, c in enumerate(COLORS))
    return ('"""ロゴ（ドット絵）のSVG。**scripts/build_logo_svg.py が書く。手で直さない**。\n\n'
            '共有ページ・文章ページの見出しで使う（画面のツールバーは frontend/index.html に同じものが埋めてある）。"""\n'
            f"LOGO_SVG = {svg!r}\n"
            "# 共有ページ・文章ページは配色の組を持たないので、リソの8色で塗る\n"
            f"LOGO_CSS = {css!r}\n")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    svg = build()
    html = HTML.read_text(encoding="utf-8")
    # 印はちょうど1つずつ（コメントなどに同じ字があると、その間を丸ごと消してしまう）
    if html.count(BEGIN) != 1 or html.count(END) != 1:
        sys.exit(f"index.html の {BEGIN} / {END} が1つずつではない")
    i, j = html.index(BEGIN) + len(BEGIN), html.index(END)
    new = html[:i] + svg + html[j:]
    if new.count(FBEGIN) != 1 or new.count(FEND) != 1:
        sys.exit("index.html の logo-frames の印が1つずつではない")
    i, j = new.index(FBEGIN) + len(FBEGIN), new.index(FEND)
    new = new[:i] + frames_js() + new[j:]
    py = py_module(svg)
    old_py = PY.read_text(encoding="utf-8") if PY.exists() else ""
    if args.check:
        sys.exit(0 if (new == html and py == old_py) else
                 "ロゴが scripts/logo/logo_color.png と違う。build_logo_svg.py を回す")
    if new != html:
        HTML.write_text(new, encoding="utf-8")
        print("index.html のロゴを書き換えた")
    if py != old_py:
        PY.write_text(py, encoding="utf-8", newline="\n")
        print("backend/logo_svg.py を書き換えた")


if __name__ == "__main__":
    main()
