"""サイトのリンクカード（frontend/og.png）のキャッチとワードマークを描き直す。

    PYTHONUTF8=1 .venv/Scripts/python scripts/build_og.py

og.pngの図は2026-09-10に作ったものをそのまま使い、右上のキャッチと、右下のワードマーク・下の色帯を消して描き直す
（何度回しても同じ絵になる）。
キャッチは2026-12-19に、利用者が縮めたトップのキャッチ（見出し2行＋説明2行）に替えた。それまでの
「曲単位でジャケットのグリッド画像を作成。…」はAIっぽく読めるとのこと。書体はJFドットM+ 12を整数倍
（見出し5倍・説明4倍）で描く。Osakaに近いものを、と頼まれたが、手元にOsakaは無い（Mac100%の書体にも
漢字の入るものが無い）ので、画面の操作部品と同じこの書体にした。ドットが潰れないよう、12pxで描いてから
最近傍で拡大する。字の塊は左の色のマス（上端64・下端418）の高さの真ん中にそろえ、横は色のマスの右端と
右の枠のあいだの真ん中に置く（左右の余白を同じにする。2026-12-19、利用者の指摘）。位置は元の絵から測った値: 字面の右端1124px・上端482px、84px、
色帯は字面から左右に11pxはみ出し、上端550px・高さ17px。
**2026-12-20から、右下はドット絵のロゴ**（mghcさんに描いてもらったもの。scripts/logo/logo_color.png）。
6倍（630×144px）の最近傍拡大で、横はキャッチと同じく色のマスの右端と右の枠のあいだの真ん中、
縦はそれまでのワードマーク（字面482px〜色帯の下端567px）の真ん中にそろえる。
ロゴの絵を変えたらこれも回し、backend/config.pyのOG_IMAGEとindex.htmlのog:imageの ?v= を変える。
"""
from __future__ import annotations

import pathlib

from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
OG = ROOT / "frontend" / "og.png"
LOGO = ROOT / "scripts" / "logo" / "logo_color.png"
LOGO_K = 6
LOGO_MID_Y = (482 + 567) // 2   # それまでのワードマークの塊の縦の真ん中

PAPER = (246, 245, 243)
INK = (18, 23, 27)
CLEAR = (340, 444, 1160, 600)    # 消す範囲（図と説明文にはかからない）

DOT = ROOT / "fonts" / "JF-Dot-MPlus12.ttf"
SUB_INK = (83, 89, 95)
CATCH_HEAD = ["あの頃の音MADも、", "いま聴いてるこの曲も。"]   # 5倍（1行10字まで）
CATCH_SUB = ["それでは一緒に、", "並べてみましょう。"]          # 4倍
HEAD_K, SUB_K, GAP = 5, 4, 24
GRID_RIGHT, FRAME_INNER, GRID_TOP, GRID_BOTTOM = 418, 1194, 64, 418   # 色のマスの右端の次・右の枠の内側・マスの上端と下端
CATCH_CLEAR = (530, 50, 1180, 440)   # 消す範囲（図とワードマークにはかからない）


def _dot_line(text: str, k: int) -> tuple[Image.Image, int]:
    """12pxのドット書体で1行描き、k倍に最近傍で拡大した字面（L）と行送りを返す。"""
    f = ImageFont.truetype(str(DOT), 12)
    w, h = int(f.getlength(text)) + 4, 12 + 6
    im = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(im)
    d.fontmode = "1"   # 中間調を作らない（ドットのまま）
    d.text((0, 0), text, font=f, fill=255)
    im = im.crop((0, 0, im.getbbox()[2], h))
    return im.resize((im.width * k, im.height * k), Image.NEAREST), 15 * k


def _catch(im: Image.Image) -> None:
    ImageDraw.Draw(im).rectangle(CATCH_CLEAR, fill=PAPER)
    rows = [(_dot_line(t, HEAD_K), INK) for t in CATCH_HEAD] + [None] + [(_dot_line(t, SUB_K), SUB_INK) for t in CATCH_SUB]
    total = sum(r[0][1] for r in rows if r) + GAP
    y = GRID_TOP + (GRID_BOTTOM - GRID_TOP - total) // 2
    # 字面（インクのある所）の左端と右端で測って、左右の余白をそろえる
    boxes = [r[0][0].getbbox() for r in rows if r]
    ink_l, ink_r = min(b[0] for b in boxes), max(b[2] for b in boxes)
    x = GRID_RIGHT + (FRAME_INNER - GRID_RIGHT - (ink_r - ink_l)) // 2 - ink_l
    for r in rows:
        if r is None:
            y += GAP
            continue
        (mask, step), ink = r
        if x + mask.width > FRAME_INNER - 24:
            raise SystemExit(f"キャッチが右の枠に近すぎる: {mask.width}px")
        im.paste(Image.new("RGB", mask.size, ink), (x, y), mask)
        y += step


def main() -> int:
    im = Image.open(OG).convert("RGB")
    _catch(im)
    ImageDraw.Draw(im).rectangle(CLEAR, fill=PAPER)
    logo = Image.open(LOGO).convert("RGB")
    logo = logo.resize((logo.width * LOGO_K, logo.height * LOGO_K), Image.NEAREST)
    x = GRID_RIGHT + (FRAME_INNER - GRID_RIGHT - logo.width) // 2
    y = LOGO_MID_Y - logo.height // 2
    if not (CLEAR[0] <= x and x + logo.width <= CLEAR[2] and CLEAR[1] <= y and y + logo.height <= CLEAR[3]):
        raise SystemExit(f"ロゴが消した範囲からはみ出す: {x},{y} {logo.size}")
    im.paste(logo, (x, y))
    im.save(OG, optimize=True)
    print(f"書き出し: {OG.relative_to(ROOT)}（ロゴ {x}〜{x + logo.width}px × {y}〜{y + logo.height}px）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
