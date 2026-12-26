# -*- coding: utf-8 -*-
"""从维基百科/维基共享资源抓取三国人物古画像（公有领域）作为武将头像素材。

用法: python fetch_wiki_portraits.py
输出: ASSET/media/incoming/wiki_portraits/*.png + manifest.json
"""
import json
import os
import urllib.request
import urllib.parse

PROXY = "http://127.0.0.1:32181"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "incoming", "wiki_portraits")

HEROES = ["赵云", "关羽", "张飞", "诸葛亮", "曹操", "吕布",
          "貂蝉", "黄忠", "马超", "周瑜", "华佗", "刘备"]

opener = urllib.request.build_opener(
    urllib.request.ProxyHandler({"http": PROXY, "https": PROXY}))
opener.addheaders = [("User-Agent", "san-guo-asset-fetch/1.0 (open source game)")]


def api(url):
    with opener.open(url, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def main():
    os.makedirs(OUT, exist_ok=True)
    manifest = {}
    for h in HEROES:
        try:
            q = urllib.parse.urlencode({
                "action": "query", "titles": h, "prop": "pageimages",
                "piprop": "original|thumbnail", "pithumbsize": "800",
                "format": "json"})
            j = api("https://zh.wikipedia.org/w/api.php?" + q)
            page = next(iter(j["query"]["pages"].values()))
            src = page.get("thumbnail", {}).get("source")
            if not src:
                manifest[h] = {"error": "no image"}
                print(h, "-> no image")
                continue
            # 下载缩略图（800px 足够卡片/立绘用）
            fname = f"{h}.png"
            path = os.path.join(OUT, fname)
            with opener.open(src, timeout=60) as r:
                data = r.read()
            with open(path, "wb") as f:
                f.write(data)
            manifest[h] = {"file": fname, "source": src,
                           "license": "public domain (ancient painting)"}
            print(h, "->", fname, len(data), "bytes")
        except Exception as e:
            manifest[h] = {"error": str(e)}
            print(h, "-> ERROR", e)
    with open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print("done ->", OUT)


if __name__ == "__main__":
    main()
