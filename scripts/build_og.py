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
ロゴのMを変えたらscripts/build_logo_font.py → これ、の順に回す。
"""
from __future__ import annotations

import pathlib

from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
OG = ROOT / "frontend" / "og.png"
FONT = ROOT / "fonts" / "TrackmentoMark-Bold.ttf"

PAPER = (246, 245, 243)
INK = (18, 23, 27)
STRIPE = [(230, 183, 49), (0, 139, 199), (229, 70, 44), (175, 158, 228), (128, 226, 185), (245, 148, 195)]

SIZE = 84
RIGHT, TOP = 1124, 482          # 字面の右端・上端
BAND_OVER, BAND_TOP, BAND_H = 11, 550, 17
LEAD_W, LEAD_GAP = 15, 6         # 線の頭に離して置く小さな四角（線の太さの0.88倍・すき間0.35倍。2026-09-19、利用者が気に入った形）
CLEAR = (340, 460, 1160, 590)    # 消す範囲（図と説明文にはかからない）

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
    d = ImageDraw.Draw(im)
    d.rectangle(CLEAR, fill=PAPER)
    f = ImageFont.truetype(str(FONT), SIZE)
    # getbboxは送り幅まで含むので、実際に描いた字面で測る
    probe = Image.new("L", (2000, 300), 0)
    ImageDraw.Draw(probe).text((0, 0), "TRACKMENTO", font=f, fill=255)
    x0, y0, x1, y1 = probe.point(lambda v: 255 if v >= 128 else 0).getbbox()
    ox, oy = RIGHT - x1, TOP - y0
    d.text((ox, oy), "TRACKMENTO", font=f, fill=INK)
    left, right = ox + x0 - BAND_OVER, RIGHT + BAND_OVER
    d.rectangle((left - LEAD_GAP - LEAD_W, BAND_TOP, left - LEAD_GAP - 1, BAND_TOP + BAND_H - 1), fill=STRIPE[0])
    w = (right - left) / len(STRIPE)
    for i, c in enumerate(STRIPE):
        d.rectangle((round(left + i * w), BAND_TOP, round(left + (i + 1) * w) - 1, BAND_TOP + BAND_H - 1), fill=c)
    im.save(OG, optimize=True)
    print(f"書き出し: {OG.relative_to(ROOT)}（字面{ox + x0}〜{RIGHT}px × {oy + y0}〜{oy + y1}px）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
