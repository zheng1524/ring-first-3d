"""Crop and arrange previously published panels; no research stages are run."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parents[1]
WT = Path("/home/liu/.config/superpowers/worktrees/ring_first_3d_workspace")
SOURCES = {
    "hero": WT / "TASK-019/experiments/TASK-019-FROZEN-HERO-SOLID-FIT/run/Ip20_R10_005/figures/SIX_VIEW_COMPARISON.png",
    "section": WT / "TASK-019/experiments/TASK-019-FROZEN-HERO-SOLID-FIT/run/Ip20_R10_005/figures/SECTION.png",
    "detail": WT / "TASK-021/experiments/TASK-021-MULTI-HERO-HEAD-REFINEMENT/figures/Ip20_R10_005_DETAIL.png",
    "holdout": WT / "TASK-021/experiments/TASK-021-MULTI-HERO-HEAD-REFINEMENT/figures/OTHER_FOUR_OVERVIEW.png",
    "gt": WT / "TASK-022/experiments/TASK-023B-FAST-STAGED-UPDATE/evaluation/Is48_R5_THREE_VIEWS.png",
    "metrics": WT / "TASK-022/experiments/TASK-023B-FAST-STAGED-UPDATE/ALL_16_METRICS.csv",
}
COMMITS = {
    "hero": "9faf5a7c12ab4e9780acc1de0e07b2fcbbe3975c",
    "section": "9faf5a7c12ab4e9780acc1de0e07b2fcbbe3975c",
    "detail": "b1bd5e8958f74cfb7227988b6b9823a5affee008",
    "holdout": "b1bd5e8958f74cfb7227988b6b9823a5affee008",
    "gt": "e9aa6d18020447e1febfe37b7162b5905b1594b5",
    "metrics": "e9aa6d18020447e1febfe37b7162b5905b1594b5",
}
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
INK = "#152b37"
MUTED = "#49606e"
BLUE = "#0c91c1"
ORANGE = "#ed8728"
GREEN = "#248b74"
RED = "#d94752"
LIGHT = "#edf5f7"


def f(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT, size)


def title(draw: ImageDraw.ImageDraw, number: str, heading: str, subtitle: str, width: int) -> None:
    draw.text((90, 42), number, font=f(38), fill=BLUE)
    draw.text((90, 97), heading, font=f(64), fill=INK)
    draw.text((92, 180), subtitle, font=f(30), fill=MUTED)
    draw.line((90, 236, width - 90, 236), fill="#cbdde4", width=3)


def crop(key: str, box: tuple[int, int, int, int]) -> Image.Image:
    image = Image.open(SOURCES[key]).convert("RGB")
    assert 0 <= box[0] < box[2] <= image.width
    assert 0 <= box[1] < box[3] <= image.height
    return image.crop(box)


def paste_fit(canvas: Image.Image, panel: Image.Image, box: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
    x0, y0, x1, y1 = box
    ratio = min((x1 - x0) / panel.width, (y1 - y0) / panel.height)
    w = round(panel.width * ratio)
    h = round(panel.height * ratio)
    x = x0 + (x1 - x0 - w) // 2
    y = y0 + (y1 - y0 - h) // 2
    canvas.paste(panel.resize((w, h), Image.Resampling.LANCZOS), (x, y))
    return (x, y, x + w, y + h)


def card(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int]) -> None:
    draw.rounded_rectangle(box, radius=28, fill="white", outline="#d9e7ec", width=3)


def figure_one() -> None:
    canvas = Image.new("RGB", (3200, 1800), "#f7fafb")
    draw = ImageDraw.Draw(canvas)
    title(draw, "01 / 表面观测 → 实体", "两片 HERO 只约束可见表面", "Ip20 · R10 / 005  |  冻结 A/B 曲面与 TASK-019 初始主体", 3200)
    card(draw, (90, 285, 1000, 1660))
    card(draw, (1040, 285, 3110, 1660))
    draw.text((145, 329), "冻结 HERO A + B", font=f(43), fill=INK)
    draw.ellipse((147, 408, 177, 438), fill=BLUE)
    draw.text((192, 397), "A：蓝", font=f(33), fill=MUTED)
    draw.ellipse((420, 408, 450, 438), fill=ORANGE)
    draw.text((465, 397), "B：橙", font=f(33), fill=MUTED)
    source = crop("hero", (420, 332, 770, 734))
    paste_fit(canvas, source, (150, 500, 945, 1250))
    draw.text((145, 1290), "两片只看到局部外表", font=f(37), fill=INK)
    draw.text((145, 1350), "未观测的背面和基底", font=f(32), fill=MUTED)
    draw.text((145, 1401), "由形状先验补全", font=f(32), fill=MUTED)
    draw.text((1100, 329), "真实网格剖面：观测曲线与拟合体", font=f(43), fill=INK)
    section = crop("section", (355, 105, 1515, 1350))
    paste_fit(canvas, section, (1090, 390, 3060, 1600))
    draw.text((1110, 1597), "青 / 橙：A / B 切线    浅绿：拟合实体    紫：GT 仅作形状参照    虚线：基底 0 mm", font=f(29), fill=MUTED)
    draw.text((90, 1705), "提示：TASK-019 初始主体偏厚；GT 摆位未知，此剖面仅用于展示形状差异。", font=f(29), fill=MUTED)
    canvas.save(HERE / "figures/01_HERO_TO_SOLID.png", optimize=True)


def figure_two() -> None:
    canvas = Image.new("RGB", (2600, 1900), "#f7fafb")
    draw = ImageDraw.Draw(canvas)
    title(draw, "02 / 多视角二维约束", "两帧轮廓共同调整同一个主体", "Ip20 · 更新前 AB_BASE → 更新后 AB_2D  |  真实视角夹角 23.23°", 2600)
    xs = [(90, 1250), (1350, 2510)]
    ys = [(292, 1027), (1067, 1802)]
    for yy in ys:
        for xx in xs:
            card(draw, (xx[0], yy[0], xx[1], yy[1]))
    draw.text((133, 315), "005 / raw_000281 · 更新前", font=f(34), fill=INK)
    draw.text((1393, 315), "005 / raw_000281 · 更新后", font=f(34), fill=INK)
    draw.text((133, 1090), "005 / raw_000703 · 更新前", font=f(34), fill=INK)
    draw.text((1393, 1090), "005 / raw_000703 · 更新后", font=f(34), fill=INK)
    panels = [
        crop("detail", (180, 855, 600, 1355)),
        crop("detail", (875, 855, 1295, 1355)),
        crop("detail", (1550, 855, 2010, 1355)),
        crop("detail", (2245, 855, 2705, 1355)),
    ]
    places = [
        (128, 375, 790, 980),
        (1388, 375, 2050, 980),
        (128, 1150, 790, 1755),
        (1388, 1150, 2050, 1755),
    ]
    for panel, box in zip(panels, places):
        paste_fit(canvas, panel, box)
    # The source panel reports foreground coverage and background overflow per view.
    for x, y, fg, bg in [
        (817, 590, "25256/29151", "207 px"),
        (2077, 590, "25615/29151", "169 px"),
        (817, 1365, "20458/22448", "100 px"),
        (2077, 1365, "20647/22448", "64 px"),
    ]:
        draw.text((x, y), "前景覆盖", font=f(28), fill=MUTED)
        draw.text((x, y + 45), fg, font=f(33), fill=INK)
        draw.text((x, y + 110), "背景越界", font=f(28), fill=MUTED)
        draw.text((x, y + 155), bg, font=f(37), fill=RED if bg in {"207 px", "100 px"} else GREEN)
    # One arrow points to the upper-right contour where the later view has visible overflow.
    draw.line((850, 1225, 675, 1295), fill=RED, width=8)
    draw.polygon([(675, 1295), (704, 1265), (710, 1296)], fill=RED)
    draw.text((805, 1172), "此处越界减少", font=f(29), fill=RED)
    draw.text((100, 1833), "青：入选真实头缘  ·  绿 / 蓝灰：主体投影  ·  黄：Ring  ·  红：背景越界；同一行底图、裁剪与比例一致。", font=f(27), fill=MUTED)
    canvas.save(HERE / "figures/02_TWO_VIEWS_BEFORE_AFTER.png", optimize=True)


def figure_three() -> None:
    canvas = Image.new("RGB", (3000, 1700), "#f7fafb")
    draw = ImageDraw.Draw(canvas)
    title(draw, "03 / 轮廓吻合 ≠ 厚度准确", "留出帧轮廓吻合，三维主体仍明显过薄", "Is4.8 · R5 / JOINT  |  保留主体 AB_BASE；未执行二维头缘更新", 3000)
    card(draw, (90, 288, 1395, 1415))
    card(draw, (1430, 288, 2910, 1415))
    draw.text((148, 330), "真实留出帧 · 005 / raw_000615", font=f(39), fill=INK)
    draw.text((1490, 330), "最终体侧视 · 蓝：重建 / 灰：GT", font=f(39), fill=INK)
    photo = crop("holdout", (3060, 785, 3560, 1205))
    paste_fit(canvas, photo, (165, 425, 1315, 1330))
    side = crop("gt", (1880, 192, 2670, 1090))
    paste_fit(canvas, side, (1470, 410, 2855, 1350))
    draw.rounded_rectangle((90, 1460, 2910, 1638), radius=23, fill=LIGHT)
    draw.text((140, 1492), "4 张留出帧组级前景覆盖：100%", font=f(39), fill=INK)
    draw.text((1080, 1492), "高度：重建 0.67 mm / GT 1.80 mm", font=f(39), fill=INK)
    draw.text((2220, 1492), "实体 IoU 0.334", font=f(39), fill=INK)
    draw.text((98, 1652), "GT 为评估对齐的形状参照；部署位姿未知。左侧单帧不代表组级 100% 的分母。", font=f(25), fill=MUTED)
    canvas.save(HERE / "figures/03_GOOD_SILHOUETTE_THIN_SOLID.png", optimize=True)


def main() -> None:
    (HERE / "figures").mkdir(parents=True, exist_ok=True)
    source_manifest = {}
    for key, path in SOURCES.items():
        source_manifest[key] = {
            "local_path": str(path),
            "source_commit": COMMITS[key],
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }
    (HERE / "SOURCE_MANIFEST.json").write_text(
        json.dumps(source_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    figure_one()
    figure_two()
    figure_three()


if __name__ == "__main__":
    main()
