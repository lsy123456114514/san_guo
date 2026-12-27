# -*- coding: utf-8 -*-
"""把 gen1/ 里生成的现代立绘处理成游戏用 256x256 圆角头像 -> ASSET/images/heroes/

处理逻辑:
  1. 打开图片, 裁掉底部 10% (防 AI 乱码文字)
  2. 从上部取正方形 (半身像头部在上部)
  3. 缩放 256x256 (LANCZOS)
  4. 圆角半径 24 -> RGBA
  5. 覆盖 ASSET/images/heroes/<pinyin>.png

用法: py apply_gen_portraits.py [pinyin ...]   # 不带参数=处理 gen1 全部
"""
import os
import sys

from PIL import Image, ImageDraw

sys.stdout.reconfigure(encoding="utf-8")

GEN_DIR = r"C:\Users\DELL\Documents\默认项目\san_guo\ASSET\media\incoming\gen1"
OUT_DIR = r"C:\Users\DELL\Documents\默认项目\san_guo\ASSET\images\heroes"
SIZE = 256
RADIUS = 24
BOTTOM_CUT = 0.10  # 裁掉底部 10%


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
    im = im.crop((0, 0, w, int(h * (1 - BOTTOM_CUT))))
    w, h = im.size
    side = min(w, h)
    left = (w - side) // 2
    top = 0 if h >= side else 0
    im = im.crop((left, top, left + side, top + side))
    im = im.resize((SIZE, SIZE), Image.LANCZOS)

    mask = Image.new("L", (SIZE, SIZE), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, SIZE - 1, SIZE - 1],
                                           radius=RADIUS, fill=255)
    out = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    out.paste(im, (0, 0))
    out.putalpha(mask)
    out.save(dst)
    return im.size


def main():
    only = set(sys.argv[1:])
    files = sorted(f for f in os.listdir(GEN_DIR)
                   if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp")))
    done, skip = [], []
    for f in files:
        pinyin = os.path.splitext(f)[0]
        if pinyin.startswith("_"):
            continue
        if only and pinyin not in only:
            continue
        src = os.path.join(GEN_DIR, f)
        dst = os.path.join(OUT_DIR, pinyin + ".png")
        try:
            process(src, dst)
            done.append(pinyin)
        except Exception as e:
            skip.append((pinyin, str(e)[:80]))
    print("processed:", len(done), done)
    if skip:
        print("failed:", skip)


if __name__ == "__main__":
    main()
