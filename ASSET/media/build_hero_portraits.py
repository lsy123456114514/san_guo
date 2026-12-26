# -*- coding: utf-8 -*-
"""将维基共享资源下载的公有领域三国古画处理成游戏用圆角武将头像。

输入: incoming/wiki_portraits/<key>.jpg  (公有领域古画, 见 CREDITS.md)
输出: ../images/heroes/<key>.png         (256x256 RGBA 圆角头像)

用法: python build_hero_portraits.py
"""
import os

from PIL import Image, ImageDraw

BASE = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(BASE, 'incoming', 'wiki_portraits')
DST_DIR = os.path.join(BASE, '..', 'images', 'heroes')
SIZE = 256
RADIUS = 24

# 个别武将指定源文件 (默认取 <key>.jpg)
SOURCES = {
    'zhang_fei': 'cand_zhangfei1.jpg',   # 清 南薰殿张飞画像 (故宫本, 彩绘)
    'guan_yu': 'gy1.png',                # 明 三才图会 关云长像 (木刻线描)
}

# 需要生成头像的武将 (源文件在 SRC_DIR 下以 <key>.jpg/.png 命名)
HERO_KEYS = [
    'zhao_yun', 'guan_yu', 'zhang_fei', 'zhuge_liang', 'cao_cao', 'lu_bu',
    'diao_chan', 'huang_zhong', 'ma_chao', 'zhou_yu', 'hua_tuo', 'liu_bei',
]

# 个别武将指定裁剪框 (x0, y0, x1, y1); 未指定则默认取顶部正方形
CROPS = {
    'zhuge_liang': (88, 1392, 1488, 2792),  # 明 张风诸葛亮像: 人物在画卷下部, 按头部定位
    'guan_yu': (30, 95, 460, 525),          # 跳过顶部 "关云长像" 题字
}


def find_source(key):
    if key in SOURCES:
        return os.path.join(SRC_DIR, SOURCES[key])
    for ext in ('.jpg', '.jpeg', '.png'):
        path = os.path.join(SRC_DIR, key + ext)
        if os.path.exists(path):
            return path
    return None


def make_rounded_mask(size, radius):
    mask = Image.new('L', size, 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle([0, 0, size[0] - 1, size[1] - 1],
                           radius=radius, fill=255)
    return mask


def process(key, dst_path):
    src_path = find_source(key)
    if src_path is None:
        print('skip (no source):', key)
        return False
    img = Image.open(src_path)
    if img.mode != 'RGB':
        img = img.convert('RGB')
    if key in CROPS:
        img = img.crop(CROPS[key])
    else:
        # 古画为全身立像, 脸部位于画面顶部, 取顶部约 45% 高度的正方形
        w, h = img.size
        side = min(w, int(h * 0.45))
        left = (w - side) // 2
        img = img.crop((left, 0, left + side, side))
    img = img.resize((SIZE, SIZE), Image.LANCZOS).convert('RGBA')
    img.putalpha(make_rounded_mask((SIZE, SIZE), RADIUS))
    img.save(dst_path)
    return True


def main():
    os.makedirs(DST_DIR, exist_ok=True)
    count = 0
    for name in sorted(os.listdir(SRC_DIR)):
        if not name.lower().endswith(('.jpg', '.jpeg', '.png')):
            continue
        key = os.path.splitext(name)[0]
        if key not in HERO_KEYS:
            continue
        if process(key, os.path.join(DST_DIR, key + '.png')):
            print('ok', key)
            count += 1
    print('done,', count, 'portraits ->', os.path.abspath(DST_DIR))


if __name__ == '__main__':
    main()
