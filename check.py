#!/usr/bin/env python3
"""momo PS5 補貨追蹤（GitHub Actions 雲端版）：每次執行檢查一次，有貨就推播到 ntfy。"""

import base64
import os
import re
import sys
import urllib.request

# 要追蹤的商品：商品編號（網址 /product/ 後面的數字）: 名稱
PRODUCTS = {
    "14881502": "PS5 Slim 光碟版 (CFI-2118A01)",
    "14882040": "PS5 Slim 數位版 (CFI-2118B01)",
}

NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "").strip()
URL = "https://www.momoshop.com.tw/product/{}"
HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"),
    "Accept-Language": "zh-TW,zh;q=0.9",
}


def check(code):
    req = urllib.request.Request(URL.format(code), headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as r:
        html = r.read().decode("utf-8", errors="ignore")
    m = re.search(r'product:availability"\s+content="([^"]+)"', html)
    p = re.search(r'product:price:amount"\s+content="([^"]+)"', html)
    return (m.group(1).strip().lower() if m else "unknown"), (p.group(1) if p else "?")


def push(title, message, url):
    if not NTFY_TOPIC:
        print("沒有設定 NTFY_TOPIC，略過推播")
        return
    req = urllib.request.Request(
        f"https://ntfy.sh/{NTFY_TOPIC}",
        data=message.encode("utf-8"),
        headers={
            "Title": "=?UTF-8?B?" + base64.b64encode(title.encode()).decode() + "?=",
            "Priority": "urgent",
            "Tags": "video_game",
            "Click": url,
        },
    )
    urllib.request.urlopen(req, timeout=15)


def main():
    if "--test" in sys.argv:
        push("測試通知", "收到這則代表雲端追蹤設定成功 🎉", URL.format(next(iter(PRODUCTS))))
        print("已送出測試通知")

    failed = 0
    for code, name in PRODUCTS.items():
        try:
            status, price = check(code)
        except Exception as e:
            print(f"{name}：讀取失敗（{e}）")
            failed += 1
            continue
        print(f"{name}：{status}（{price} 元）")
        if status == "in stock":
            push("momo 補貨了！", f"{name} 有貨，{price} 元，點我去買", URL.format(code))
        elif status == "unknown":
            failed += 1

    # 全部都讀不到（例如被 momo 擋）就標成失敗，GitHub 會寄信通知
    if failed == len(PRODUCTS):
        sys.exit(1)


if __name__ == "__main__":
    main()
