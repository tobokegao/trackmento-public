"""書き出し画像の曲名リストの番号に使うフォントを作る（2026-12-31）。

    PYTHONUTF8=1 .venv/Scripts/python scripts/build_num_font.py

Pixelify Sans（可変フォント）の太さ400から数字だけを取り出し、「1」の字幅をほかの数字にそろえる。
- 元の「1」は字幅が404で、ほかの数字（586）より狭い。番号の後ろに曲名を置くので、そのままだと
  「01」「11」の行だけ曲名の頭が左へ寄る。字幅を586にそろえる
- 「1」は形も描き替える（同日、利用者の指摘「曲がる部分が変に見える」）。元は頭の1ドットが縦棒より左にあり、
  縦棒と斜めにつながっていた。縦棒を升目の真ん中に通し、頭の左下に1ドットの爪を付けた形にする
- 元の「5」は上が「0」と同じ丸い形で閉じていて、Sに見える（利用者の指摘）。上を横棒・左を縦棒にした形に描き替える
- 「2」「4」「7」も描き替える（同日、利用者の求め）。2は下が丸く閉じていたのを横棒に、4は縦棒が右端にあったのを
  1ドット内へ入れて横棒を突き抜けさせ、7は上の丸みと左上の爪をやめて横棒から斜めに下ろす
- **字形を変えたら、frontend/index.htmlの `TMNum-Regular.woff2?v=N` とbackend/main.pyの同じ字を1つ上げる**
  （ファイル名が変わらないので、上げないとブラウザが古い字を1日持ち続け、サーバー描画と字の形がずれる）
- 数字のほかは使わないので落とす（woff2で1KBほどになる）

Pixelify SansはSIL OFL 1.1（Reserved Font Nameなし）。手を入れたものは別名（TM Num）にして、
元のPixelify Sansと取り違えないようにする。ライセンス文はfonts/OFL-PixelifySans.txtをそのまま同梱する。
描くのは `backend/render.py` の `font("num", …)` とfrontendの `fontNum`（`docs/layout.md` の「曲名リストの番号の字」）。
"""
from __future__ import annotations

import pathlib

from fontTools import subset
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "fonts" / "PixelifySans-VF.ttf"
OUT = ROOT / "fonts" / "TMNum-Regular"
FAMILY = "TM Num"
DOT = 91          # Pixelify Sansの1ドット（unitsPerEm 1000）
DIGITS = "0123456789"

# 描き替える字（横5ドット × 縦7ドット。上の行がいちばん上、"#" が塗り）
REDRAW = {
    "1": ["..#..",
          ".##..",
          "..#..",
          "..#..",
          "..#..",
          "..#..",
          "..#.."],
    "2": [".###.",
          "#...#",
          "....#",
          ".###.",
          "#....",
          "#....",
          "#####"],
    "4": ["...#.",
          "..##.",
          ".#.#.",
          "#..#.",
          "#####",
          "...#.",
          "...#."],
    "7": ["#####",
          "....#",
          "...#.",
          "..#..",
          "..#..",
          "..#..",
          "..#.."],
    "5": ["#####",
          "#....",
          "####.",
          "....#",
          "....#",
          "#...#",
          ".###."],
}
# ドットの境目（元の字の輪郭に合わせる。左端60・右端525、下端-12・上端631）
XS = [60, 153, 246, 339, 432, 525]
YS = [-12, 80, 172, 264, 356, 447, 539, 631]


def draw(rows: list[str]):
    """行ごとに、つながった塗りを1つの四角にして描く（scripts/build_logo_font.pyのdraw_mと同じやり方）"""
    pen = TTGlyphPen(None)
    h = len(rows)
    for r, line in enumerate(rows):
        y0, y1 = YS[h - 1 - r], YS[h - r]
        c = 0
        while c < len(line):
            if line[c] != "#":
                c += 1
                continue
            start = c
            while c < len(line) and line[c] == "#":
                c += 1
            x0, x1 = XS[start], XS[c]
            pen.moveTo((x0, y0))   # TrueTypeの外側の輪郭は時計回り
            pen.lineTo((x0, y1))
            pen.lineTo((x1, y1))
            pen.lineTo((x1, y0))
            pen.closePath()
    return pen.glyph()


def main() -> int:
    f = instancer.instantiateVariableFont(TTFont(SRC), {"wght": 400})
    opt = subset.Options()
    opt.layout_features = []          # 数字に効く置き換えは使わない（PILとCanvasで同じ字形にする）
    opt.name_IDs = [0, 1, 2, 3, 4, 5, 6, 13, 14]
    opt.notdef_outline = True
    sub = subset.Subsetter(opt)
    sub.populate(text=DIGITS + " ")
    sub.subset(f)

    cmap, hmtx, glyf = f.getBestCmap(), f["hmtx"], f["glyf"]
    wide = hmtx[cmap[ord("0")]][0]
    for ch, rows in REDRAW.items():
        name = cmap[ord(ch)]
        glyf[name] = draw(rows)
        glyf[name].recalcBounds(glyf)
        hmtx[name] = (wide, glyf[name].xMin)   # 描き替えた字は5ドットの升目に描くので、字幅は「0」と同じにする
        print(f"「{ch}」: 描き替え")
    for ch in DIGITS:
        name = cmap[ord(ch)]
        adv, lsb = hmtx[name]
        if adv == wide:
            continue
        dx = round((wide - adv) / 2 / DOT) * DOT   # ドットの升目に乗せたまま真ん中へ
        g = glyf[name]
        g.coordinates.translate((dx, 0))
        g.recalcBounds(glyf)
        hmtx[name] = (wide, lsb + dx)
        print(f"「{ch}」: 字幅{adv} → {wide}（{dx}右へ）")
    assert {hmtx[cmap[ord(c)]][0] for c in DIGITS} == {wide}

    for rec in f["name"].names:
        if rec.nameID in (1, 16):
            rec.string = FAMILY
        elif rec.nameID in (4,):
            rec.string = f"{FAMILY} Regular"
        elif rec.nameID == 6:
            rec.string = "TMNum-Regular"
        elif rec.nameID == 3:
            rec.string = "TMNum-Regular;Pixelify Sans 400 digits"
    f.save(str(OUT) + ".ttf")
    f.flavor = "woff2"
    f.save(str(OUT) + ".woff2")
    for ext in (".ttf", ".woff2"):
        print(f"{OUT.name}{ext}: {OUT.with_name(OUT.name + ext).stat().st_size} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
