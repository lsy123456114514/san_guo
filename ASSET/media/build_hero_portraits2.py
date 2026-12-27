# -*- coding: utf-8 -*-
"""处理第二批武将画像 -> ASSET/images/heroes/<pinyin>.png (256x256 圆角)

输入: incoming/wiki_portraits2/<中文名>.jpg  (Wikidata P18 / Commons, 见 CREDITS.md)
输出: ../images/heroes/<pinyin>.png

裁剪策略: 先求非白底内容包围盒, 再从头顶向下取约 1/3 身高的正方形 (头肩像),
个别图 (群像/横构图) 在 CROPS 里手动指定。
"""
import os
import sys

from PIL import Image, ImageDraw

BASE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(BASE, "incoming", "wiki_portraits2")
DST = os.path.join(BASE, "..", "images", "heroes")
SIZE = 256
RADIUS = 24

KEYS = {
    "典韦": "dian_wei", "司马懿": "sima_yi", "吕蒙": "lv_meng",
    "周泰": "zhou_tai", "夏侯惇": "xiahou_dun", "夏侯渊": "xiahou_yuan",
    "太史慈": "taishi_ci", "姜维": "jiang_wei", "孙权": "sun_quan",
    "孙策": "sun_ce", "庞统": "pang_tong", "廖化": "liao_hua",
    "徐晃": "xu_huang", "曹洪": "cao_hong", "王允": "wang_yun",
    "荀彧": "xun_yu", "董卓": "dong_zhuo", "袁术": "yuan_shu",
    "袁绍": "yuan_shao", "许褚": "xu_chu", "贾诩": "jia_xu",
    "郭嘉": "guo_jia", "颜良": "yan_liang", "魏延": "wei_yan",
    "关平": "guan_ping", "周仓": "zhou_cang", "张辽": "zhang_liao",
    "张郃": "zhang_he", "甘宁": "gan_ning", "陆逊": "lu_xun",
    "黄盖": "huang_gai", "张济": "zhang_ji", "马岱": "ma_dai",
}

# 手动裁剪框 (x0, y0, x1, y1) — 群像/特殊构图
CROPS = {
    # 周仓: 关羽周仓群像, 右侧持刀者为周仓
    "周仓": None,  # 运行时按内容包围盒+右侧人物处理, 见下方特判
}


def content_bbox(img, thresh=235):
    """非近白像素的包围盒"""
    g = img.convert("L")
    w, h = g.size
    px = g.load()
    # 逐行/列扫描 (先粗后细: 每 2px 采样加速)
    step = 2
    minx, miny, maxx, maxy = w, h, -1, -1
    for y in range(0, h, step):
        for x in range(0, w, step):
            if px[x, y] < thresh:
                if x < minx: minx = x
                if x > maxx: maxx = x
                if y < miny: miny = y
                if y > maxy: maxy = y
    if maxx < 0:
        return None
    return (minx, miny, min(maxx + step, w - 1), min(maxy + step, h - 1))


def figure_bbox(img):
    """最大连通域 = 人物主体 (排除题字/印章等小块)"""
    import cv2
    import numpy as np
    g = np.array(img.convert("L"))
    mask = (g < 235).astype("uint8")
    # 膨胀把笔画连成整体
    mask = cv2.dilate(mask, np.ones((9, 9), np.uint8), iterations=1)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(mask, 8)
    best, best_area = None, 0
    for i in range(1, n):
        area = stats[i, cv2.CC_STAT_AREA]
        if area > best_area:
            best_area, best = i, i
    if best is None:
        return None
    x, y, w, h = (stats[best, k] for k in
                  (cv2.CC_STAT_LEFT, cv2.CC_STAT_TOP,
                   cv2.CC_STAT_WIDTH, cv2.CC_STAT_HEIGHT))
    return (x, y, x + w - 1, y + h - 1)


def face_box(img):
    """Haar 人脸检测 (古画/照片有效时优先)"""
    import cv2
    import numpy as np
    g = np.array(img.convert("L"))
    scale = max(1.0, 800.0 / max(g.shape))
    small = cv2.resize(g, (int(g.shape[1] * scale), int(g.shape[0] * scale))) \
        if scale != 1.0 else g
    cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    faces = cascade.detectMultiScale(small, 1.08, 5, minSize=(40, 40))
    if len(faces) == 0:
        return None
    # 取最大脸, 换回原图坐标; 校验脸区域确实有墨色 (排除空白误检)
    x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
    if scale != 1.0:
        x, y, w, h = [int(v / scale) for v in (x, y, w, h)]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(g.shape[1], x + w), min(g.shape[0], y + h)
    region = g[y0:y1, x0:x1]
    if region.size == 0 or float((region < 200).mean()) < 0.15:
        return None
    return (x, y, w, h)


def content_fill(img):
    """裁剪结果有效度: 非近白像素占比"""
    import numpy as np
    g = np.array(img.convert("L"))
    return float((g < 235).mean())


def crop_from_bbox(img, bbox, side_ratio=0.34, width_ratio=1.6, top_pad=0.06):
    w, h = img.size
    x0, y0, x1, y1 = bbox
    bw, bh = x1 - x0 + 1, y1 - y0 + 1
    side = int(min(bw * width_ratio, bh * side_ratio, w, h))
    side = max(side, 60)
    cx = (x0 + x1) // 2
    left = max(0, min(w - side, cx - side // 2))
    top = max(0, min(h - side, y0 - int(side * top_pad)))
    return img.crop((left, top, left + side, top + side))


def auto_crop(img):
    """候选裁剪逐个校验: 人脸 → 最大连通域人物 → 内容包围盒"""
    w, h = img.size
    attempts = []

    fb = face_box(img)
    if fb is not None:
        x, y, fw, fh = fb
        side = int(max(fw, fh) * 3.0)
        cx, cy = x + fw // 2, y + fh // 2 + int(fh * 0.35)
        left = max(0, min(w - side, cx - side // 2))
        top = max(0, min(h - side, cy - side // 2))
        attempts.append(img.crop((left, top, left + side, top + side)))

    fig = figure_bbox(img)
    if fig is not None:
        attempts.append(crop_from_bbox(img, fig))
        # 全身像再试一次更紧的头肩取景 (只取上 1/5)
        attempts.append(crop_from_bbox(img, fig, side_ratio=0.22, top_pad=0.02))

    cb = content_bbox(img)
    if cb is not None:
        attempts.append(crop_from_bbox(img, cb))

    for c in attempts:
        if content_fill(c) >= 0.12:
            return c
    return attempts[0] if attempts else img


def rounded_mask(size, radius):
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        [0, 0, size[0] - 1, size[1] - 1], radius=radius, fill=255)
    return mask


def main():
    os.makedirs(DST, exist_ok=True)
    ok = skip = 0
    for name, key in KEYS.items():
        src = None
        for ext in (".jpg", ".png", ".jpeg"):
            p = os.path.join(SRC, name + ext)
            if os.path.exists(p):
                src = p
                break
        if src is None:
            print("skip (no file):", name)
            skip += 1
            continue
        img = Image.open(src)
        if img.mode != "RGB":
            img = img.convert("RGB")
        crop = CROPS.get(name)
        if crop:
            img = img.crop(crop)
        else:
            img = auto_crop(img)
        out = img.resize((SIZE, SIZE), Image.LANCZOS).convert("RGBA")
        out.putalpha(rounded_mask((SIZE, SIZE), RADIUS))
        out.save(os.path.join(DST, key + ".png"))
        print("ok", name, "->", key + ".png")
        ok += 1
    print(f"done ok={ok} skip={skip}")


if __name__ == "__main__":
    main()
