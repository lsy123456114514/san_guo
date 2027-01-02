# -*- coding: utf-8 -*-
"""Pollinations.ai 批量生成 49 武将立绘 -> san_guo/ASSET/media/incoming/gen1/<pinyin>.jpg

用法:
  py gen_pollinations.py               # 生成缺失的
  py gen_pollinations.py guan_yu       # 只生成指定
  py gen_pollinations.py --force       # 全部重生成
"""
import json
import os
import random
import sys
import time
import urllib.parse
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")

# 可用 SG_MANIFEST / SG_OUT 覆盖 (v3 用): SG_MANIFEST=prompts_manifest_v3.json SG_OUT=...gen2
# 默认路径以脚本位置为根 (仓库已迁移到 E:\san_guo, 自动适配)
_MEDIA = os.path.dirname(os.path.abspath(__file__))
MANIFEST = os.path.join(os.environ["TEMP"],
                        os.environ.get("SG_MANIFEST", "prompts_manifest.json"))
OUT_DIR = os.environ.get("SG_OUT", os.path.join(_MEDIA, "incoming", "gen1"))
LOG = os.path.join(OUT_DIR, "_progress.log")
BASE = "https://image.pollinations.ai/prompt/"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36"
DELAY = int(os.environ.get("SG_DELAY", "50"))  # 秒, 匿名免费限速 45s/张 (FREE_LIMIT), 留余量
# 走系统代理 (换出口 IP 可绕过 FREE_LIMIT 402); 设 SG_PROXY= 空则直连
PROXY = os.environ.get("SG_PROXY", "http://127.0.0.1:32182")
_opener = (urllib.request.build_opener(
    urllib.request.ProxyHandler({"http": PROXY, "https": PROXY}))
    if PROXY else urllib.request.build_opener())


def log(msg):
    line = "[%s] %s" % (time.strftime("%H:%M:%S"), msg)
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def gen_one(pinyin, prompt, seed, tries=None):
    tries = tries or int(os.environ.get("SG_TRIES", "6"))
    url = (BASE + urllib.parse.quote(prompt)
           + "?width=1024&height=1024&nologo=true&model=flux&seed=%d" % seed)
    for t in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with _opener.open(req, timeout=180) as r:
                body = r.read()
            if len(body) < 10000:
                raise RuntimeError("too small %d" % len(body))
            if not body[:3] in (b"\xff\xd8\xff", b"\x89PN"):
                raise RuntimeError("not image: %r" % body[:30])
            return body
        except Exception as e:
            msg = str(e)[:120]
            log("    try%d fail: %s" % (t + 1, msg))
            # 402/503 是限流/过载, 等待更久
            wait = 50 if ("402" in msg or "503" in msg) else 15
            time.sleep(wait)
    return None


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    items = json.load(open(MANIFEST, encoding="utf-8"))
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    force = "--force" in sys.argv
    only = set(args)
    todo = [it for it in items
            if (not only or it["pinyin"] in only)
            and (force or not os.path.exists(
                os.path.join(OUT_DIR, it["pinyin"] + ".jpg")))]
    log("total=%d todo=%d" % (len(items), len(todo)))
    fails = []
    for i, it in enumerate(todo, 1):
        pinyin, name, prompt = it["pinyin"], it["name"], it["prompt"]
        log("(%d/%d) %s %s ..." % (i, len(todo), name, pinyin))
        body = gen_one(pinyin, prompt, seed=random.randint(1, 999999))
        if body:
            dest = os.path.join(OUT_DIR, pinyin + ".jpg")
            open(dest, "wb").write(body)
            log("    OK %d bytes" % len(body))
        else:
            fails.append(pinyin)
            log("    FAILED")
        if i < len(todo):
            time.sleep(DELAY)
    log("done. fails=%s" % (fails if fails else "none"))


if __name__ == "__main__":
    main()
