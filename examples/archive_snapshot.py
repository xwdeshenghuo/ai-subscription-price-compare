#!/usr/bin/env python3
"""Archive.org存档备包:默认dry-run只列URL,不自动提交。"""
URLS = ["https://shukaplanet.com/", "https://shukaplanet.com/faq/", "https://shukaplanet.com/guide/error-codes/"]
if __name__ == "__main__":
    for u in URLS:
        print("dry-run would save:", "https://web.archive.org/save/" + u)
