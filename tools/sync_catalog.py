#!/usr/bin/env python3
"""打包后同步清单的 sha256/size，并核对 chfs 兜底文件是否齐全。

用法（在任意目录运行都行）：
    python tools/sync_catalog.py --sync           # 按本地 APK 回填 catalog.json 的哈希/大小
    python tools/sync_catalog.py --check-chfs     # 核对 chfs 上标准/G/lite 的兜底文件名是否齐全
    python tools/sync_catalog.py --sync --check-chfs

设计要点：
- 哈希和大小必须从实际 APK 算，绝不手填。2.0.4 那次就是清单哈希没跟着重打包更新，
  导致四个源下下来的正确包全被校验丢掉，最后退到 chfs 还 404。
- chfs 兜底用的是 ASCII 别名（standard/guard: clTV-<版本>[-G].apk；lite: clzm-<版本>-l.apk），
  和 netdisk 上的中文名是同一个文件。这里直接查 chfs 的公开列表页。
"""

import argparse
import hashlib
import json
import os
import re
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG = os.path.join(ROOT, "catalog.json")
CHFS_LIST = "https://chfs.abai.eu.org/"
NETDISK = "I:/ucpanshare"

# 桌面三件套在网盘上的文件名模板；版本从 catalog 里读。
APK_TEMPLATES = {
    "standard": "{netdisk}/橙龙TV-{version}.apk",
    "guard": "{netdisk}/橙龙TV-{version}-G.apk",
    "lite": "{netdisk}/橙龙TV-Lite-{version}.apk",
}
# chfs 兜底别名：lite 仍是老规则 clzm-<版本>-l.apk，标准/G 是 clTV-<版本>[-G].apk。
CHFS_ALIASES = {
    "standard": "clTV-{version}.apk",
    "guard": "clTV-{version}-G.apk",
    "lite": "clzm-{version}-l.apk",
}


def plain_version(version_name):
    return version_name.replace("-guard", "").replace("-lite", "").strip()


def read_catalog():
    with open(CATALOG, encoding="utf-8") as f:
        return json.load(f)


def write_catalog(data):
    with open(CATALOG, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def desktop_variants(data):
    for app in data.get("apps", []):
        if app.get("key") == "desktop":
            return app.get("variants", {})
    return {}


def sync_hashes(data):
    variants = desktop_variants(data)
    if not variants:
        print("清单里没有 desktop 变体，跳过")
        return 0
    changed = 0
    for variant, value in variants.items():
        version = plain_version(value.get("versionName", ""))
        if not version or variant not in APK_TEMPLATES:
            continue
        apk = APK_TEMPLATES[variant].format(netdisk=NETDISK, version=version)
        if not os.path.isfile(apk):
            print(f"[{variant}] 跳过：本地没有 {apk}")
            continue
        h = hashlib.sha256()
        with open(apk, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        digest, size = h.hexdigest(), os.path.getsize(apk)
        old = (value.get("sha256", ""), value.get("size", 0))
        value["sha256"], value["size"] = digest, size
        nested = value.get("file")
        if isinstance(nested, dict):
            nested["sha256"], nested["size"] = digest, size
        if old != (digest, size):
            changed += 1
            print(f"[{variant}] {version}: {old[0][:12]}/{old[1]} -> {digest[:12]}/{size}")
        else:
            print(f"[{variant}] {version}: 哈希一致，无需改动")
    if changed:
        write_catalog(data)
        print(f"已回填 {changed} 处，记得提交并推到 GitHub/Gitee 两端")
    return changed


def fetch_chfs_names():
    req = urllib.request.Request(CHFS_LIST, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        html = resp.read().decode("utf-8", "replace")
    # chfs 列表页把文件名放进 JS 字符串，ASCII 别名形如 /clTV-2.0.4-G.apk
    return set(re.findall(r"[A-Za-z0-9_.+-]+\.apk", html))


def check_chfs(data):
    variants = desktop_variants(data)
    names = fetch_chfs_names()
    missing = []
    for variant, value in variants.items():
        version = plain_version(value.get("versionName", ""))
        if not version or variant not in CHFS_ALIASES:
            continue
        alias = CHFS_ALIASES[variant].format(version=version)
        ok = alias in names
        print(f"[{variant}] {version}: chfs {'OK' if ok else '缺失'} ({alias})")
        if not ok:
            missing.append(alias)
    if missing:
        print("chfs 缺少：" + ", ".join(missing))
        print("请用 ASCII 临时名上传后远端改名，别直接传中文名")
        return 1
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sync", action="store_true", help="按本地 APK 回填 sha256/size")
    parser.add_argument("--check-chfs", action="store_true", help="核对 chfs 兜底文件")
    args = parser.parse_args()
    if not args.sync and not args.check_chfs:
        parser.print_help()
        return 2
    data = read_catalog()
    rc = 0
    if args.sync:
        sync_hashes(data)
    if args.check_chfs:
        rc = check_chfs(data)
    return rc


if __name__ == "__main__":
    sys.exit(main())
