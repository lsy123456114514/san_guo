# -*- coding: utf-8 -*-
"""合并处理两路素材 -> ASSET/images/heroes/<pinyin>.png (256x256 圆角 RGBA)

优先级: gen2/ (v2 统一风格立绘) > gen_ccby/ (CC-BY-4.0 半身像) > gen1/ (Pollinations AI 立绘)
处理: 裁底部 10% (防 AI 水印/乱码) -> 取上部正方形 -> LANCZOS 256 -> 圆角24

用法: py apply_all_portraits.py            # 全量
      py apply_all_portraits.py --force    # 忽略已有输出强制重建
"""
import os
import sys

from PIL import Image, ImageDraw

sys.stdout.reconfigure(encoding="utf-8")

# 仓库已迁移: 以本脚本所在位置为根 (自动适配任意盘符/目录)
_MEDIA = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(_MEDIA, "incoming")
GEN_CCBY = os.path.join(BASE, "gen_ccby")
GEN_AI = os.path.join(BASE, "gen1")
GEN_V2 = os.path.join(BASE, "gen2")
OUT_DIR = os.path.join(os.path.dirname(_MEDIA), "images", "heroes")
SIZE = 256
RADIUS = 24
BOTTOM_CUT = 0.10


def process(src, dst):
    im = Image.open(src)
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
        bg.alpha_composite(im)
        im = bg.convert("RGB")
    else:
        im = im.convert("RGB")
    w, h = im.size
    im = im.crop((0, 0, w, int(h * (1 - BOTTOM_CUT))))  # 裁底部防水印
    w, h = im.size
    side = min(w, h)
    left = (w - side) // 2
    im = im.crop((left, 0, left + side, side))          # 取上部正方形(头部)
    im = im.resize((SIZE, SIZE), Image.LANCZOS)
    mask = Image.new("L", (SIZE, SIZE), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, SIZE - 1, SIZE - 1],
                                           radius=RADIUS, fill=255)
    out = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    out.paste(im, (0, 0))
    out.putalpha(mask)
    out.save(dst)


def collect(folder):
    """pinyin -> 源文件路径"""
    d = {}
    if not os.path.isdir(folder):
        return d
    for f in os.listdir(folder):
        if f.startswith("_"):
            continue
        if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
            d[os.path.splitext(f)[0]] = os.path.join(folder, f)
    return d


def main():
    force = "--force" in sys.argv
    os.makedirs(OUT_DIR, exist_ok=True)
    ccby = collect(GEN_CCBY)
    ai = collect(GEN_AI)
    v2 = collect(GEN_V2)
    # 优先级: gen2 (v2 统一风格) > CC-BY > gen1
    plan = dict(ai)
    plan.update(ccby)
    plan.update(v2)
    done, skip = [], []
    for py, src in sorted(plan.items()):
        dst = os.path.join(OUT_DIR, py + ".png")
        if not force and os.path.exists(dst):
            # 已有输出: 高优先级来源(gen2/ccby)变化时重建
            if py not in v2 and py not in ccby:
                skip.append(py)
                continue
        try:
            process(src, dst)
            done.append(py)
        except Exception as e:
            skip.append("%s:%s" % (py, str(e)[:50]))
    srcs = "v2=%d ccby=%d ai=%d" % (len(v2), len(ccby), len(ai))
    print("sources:", srcs)
    print("processed:", len(done))
    print("skipped(existing AI-only):", len([s for s in skip if ':' not in s]))
    if any(":" in s for s in skip):
        print("failed:", [s for s in skip if ":" in s])
    # 报告缺口: manifest 49 将里没有输出的
    import json
    mf = json.load(open(os.path.join(os.environ["TEMP"], "prompts_manifest.json"),
                        encoding="utf-8"))
    missing = [x["pinyin"] for x in mf
               if not os.path.exists(os.path.join(OUT_DIR, x["pinyin"] + ".png"))]
    print("missing heroes:", missing if missing else "none")


if __name__ == "__main__":
    main()
