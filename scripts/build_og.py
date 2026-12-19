"""サイトのリンクカード（frontend/og.png、1200×630）を描く。

    PYTHONUTF8=1 .venv/Scripts/python scripts/build_og.py

**2026-12-20に組み直した**（利用者が3案の見本から選んだ「案A」、字は枠つきの6倍）。
- 左: ロゴのアイコン（市松の地つき、scripts/logo/icon01.png）を14倍（336×336px）。左端は64px、上下は真ん中
- 右: キャッチ（見出し2行＋説明2行）と、その下にロゴの字（枠と青い帯つき、scripts/logo/text03.png）を6倍（486×144px）。
  キャッチと字の塊は、アイコンの右端と右の枠のあいだで左右の真ん中、カードの上下の真ん中にそろえる。字はキャッチの真ん中に合わせる
- 外枠は黒6px、地はリソのクリーム。それまでの絵（2026-09-10の色のマスの図）は使わないので、毎回まっさらから描く
ロゴの部品はmghcさん（X @mghc0）の納品データの分割版。text03は窓と帯のあいだの線が純黒 #000000 だったので、サイトの黒 #12171b に寄せてある。
ドット絵はすべて最近傍の整数倍で拡大する（ドットを潰さない）。

キャッチは2026-12-19に、利用者が縮めたトップのキャッチに替えたもの。書体はJFドットM+ 12を整数倍
（見出し5倍・説明4倍）で描く。Osakaに近いものを、と頼まれたが手元に無いので、画面の操作部品と同じこの書体にした。
12pxで描いてから最近傍で拡大する。

絵を変えたら、backend/config.pyのOG_IMAGEとindex.htmlのog:imageの ?v= を変える（Xは同じURLの画像を覚えているため）。
"""
from __future__ import annotations

import pathlib

from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
OG = ROOT / "frontend" / "og.png"
LOGO_DIR = ROOT / "scripts" / "logo"
W, H, FRAME = 1200, 630, 6

PAPER = (246, 245, 243)
INK = (18, 23, 27)
SUB_INK = (83, 89, 95)

ICON, ICON_K, ICON_LEFT = "icon01.png", 14, 64
TEXT, TEXT_K, TEXT_GAP = "text03.png", 6, 40   # TEXT_GAP: キャッチの下端から字の上端まで

DOT = ROOT / "fonts" / "JF-Dot-MPlus12.ttf"
CATCH_HEAD = ["あの頃の音MADも、", "いま聴いてるこの曲も。"]   # 5倍（1行10字まで）
CATCH_SUB = ["それでは一緒に、", "並べてみましょう。"]          # 4倍
HEAD_K, SUB_K, GAP = 5, 4, 24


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


def _catch() -> Image.Image:
    """キャッチの塊（透過、字面の左端から右端まで）。"""
    rows = [(_dot_line(t, HEAD_K), INK) for t in CATCH_HEAD] + [None] + [(_dot_line(t, SUB_K), SUB_INK) for t in CATCH_SUB]
    boxes = [r[0][0].getbbox() for r in rows if r]
    ink_l, ink_r = min(b[0] for b in boxes), max(b[2] for b in boxes)
    blk = Image.new("RGBA", (ink_r - ink_l, sum(r[0][1] for r in rows if r) + GAP), (0, 0, 0, 0))
    y = 0
    for r in rows:
        if r is None:
            y += GAP
            continue
        (mask, step), ink = r
        blk.paste(Image.new("RGBA", mask.size, ink + (255,)), (-ink_l, y), mask)
        y += step
    return blk


def _part(name: str, k: int) -> Image.Image:
    im = Image.open(LOGO_DIR / name).convert("RGBA")
    return im.resize((im.width * k, im.height * k), Image.NEAREST)


def main() -> int:
    im = Image.new("RGB", (W, H), INK)
    ImageDraw.Draw(im).rectangle((FRAME, FRAME, W - FRAME - 1, H - FRAME - 1), fill=PAPER)
    icon = _part(ICON, ICON_K)
    im.paste(icon, (ICON_LEFT, (H - icon.height) // 2), icon)
    catch, text = _catch(), _part(TEXT, TEXT_K)
    left, right = ICON_LEFT + icon.width, W - FRAME   # 右の塊を置く幅（アイコンの右端から右の枠の内側まで）
    total = catch.height + TEXT_GAP + text.height
    y = (H - total) // 2
    cx = left + (right - left - catch.width) // 2
    im.paste(catch, (cx, y), catch)
    tx = cx + (catch.width - text.width) // 2
    im.paste(text, (tx, y + catch.height + TEXT_GAP), text)
    if cx + catch.width > right - 24 or y < FRAME + 24:
        raise SystemExit("キャッチが枠に近すぎる")
    im.save(OG, optimize=True)
    print(f"書き出し: {OG.relative_to(ROOT)}（アイコン{icon.size}・キャッチ{cx},{y}・字{tx},{y + catch.height + TEXT_GAP}）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
