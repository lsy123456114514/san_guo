# -*- coding: utf-8 -*-
"""构建宠物与宠物蛋图片 -> ASSET/images/pets, ASSET/images/eggs

来源 (详见 CREDITS.md):
  - pets/cat, dog, rabbit, mouse: OpenGameArt "Animals pack" (CC-BY 3.0)
  - pets/bird:   Kenney Animal Pack Remastered (CC0) 小鸡
  - eggs:        OpenGameArt/kenney CC0 卵素材; egg_gold 由 egg_red 色相旋转生成
"""
import os
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
INCOMING = os.path.join(HERE, "incoming")
OUT_PETS = os.path.join(HERE, "..", "images", "pets")
OUT_EGGS = os.path.join(HERE, "..", "images", "eggs")
os.makedirs(OUT_PETS, exist_ok=True)
os.makedirs(OUT_EGGS, exist_ok=True)

SIZE = 128


def contain_fit(im: Image.Image, size: int) -> Image.Image:
    """等比缩放并居中放置到 size x size 透明画布"""
    im = im.convert("RGBA")
    w, h = im.size
    scale = min(size / w, size / h)
    nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
    im = im.resize((nw, nh), Image.LANCZOS)
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    canvas.paste(im, ((size - nw) // 2, (size - nh) // 2), im)
    return canvas


def build_pets() -> None:
    pack = os.path.join(INCOMING, "animals_pack")
    mapping = {
        "cat.png": "cat.png",
        "dog.png": "dog.png",
        "rabbit.png": "rabbit.png",
        "rat.png": "mouse.png",
    }
    for src, dst in mapping.items():
        im = Image.open(os.path.join(pack, src))
        contain_fit(im, SIZE).save(os.path.join(OUT_PETS, dst))
        print(f"pets/{dst} <- animals_pack/{src}")

    chick = os.path.join(INCOMING, "animal_pack_remastered", "PNG", "Round", "chick.png")
    im = Image.open(chick)
    contain_fit(im, SIZE).save(os.path.join(OUT_PETS, "bird.png"))
    print("pets/bird.png <- kenney chick.png")


def tint(im: Image.Image, color: tuple[int, int, int]) -> Image.Image:
    """把白卵按目标颜色乘算上色 (保留明暗)"""
    im = im.convert("RGBA")
    r0, g0, b0, a0 = im.split()
    tr, tg, tb = color
    r0 = r0.point(lambda v: int(v * tr / 255))
    g0 = g0.point(lambda v: int(v * tg / 255))
    b0 = b0.point(lambda v: int(v * tb / 255))
    out = Image.merge("RGBA", (r0, g0, b0, a0))
    return out


def build_eggs() -> None:
    # 原始素材为 64x192 三帧条, 取第 0 帧 (闭合蛋) 并按品级上色
    src = Image.open(os.path.join(INCOMING, "egg_green64.png")).convert("RGBA")
    frame = src.crop((0, 0, 64, 64))
    tiers = {
        "egg_green.png": (120, 220, 120),   # 普通
        "egg_blue.png": (100, 160, 255),    # 稀有
        "egg_red.png": (245, 110, 110),     # 史诗
        "egg_gold.png": (255, 205, 70),     # 传说
    }
    for name, color in tiers.items():
        tint(frame, color).save(os.path.join(OUT_EGGS, name))
        print(f"eggs/{name} tinted {color}")


if __name__ == "__main__":
    build_pets()
    build_eggs()
    print("done")
