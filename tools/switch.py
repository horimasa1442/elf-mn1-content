#!/usr/bin/env python3
"""配置済みコンテンツへ manifest の current を切り替える。

使い方:
  # 冬至のランタンへ切り替え (火曜 12/22)
  python3 tools/switch.py --id 2026-12-22_001 --title "冬至のランタン" --animation sway --speed 8 --amplitude 0.002 --push

  # 雪だるまへ戻す (同期テストの往復確認)
  python3 tools/switch.py --id 2026-12-19_001 --title "サンプル雪だるま" --animation rotateBob --speed 14 --amplitude 0.003 --push

content/{id}/model.glb が既にある前提で、コピーはせず manifest だけを
差し替える。SHA-256 とサイズは実ファイルから再計算するので、
manifest と実ファイルの食い違いが起きない。標準ライブラリのみで動作する。
"""

import argparse
import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST_PATH = os.path.join(REPO_ROOT, "manifest.json")
HISTORY_LIMIT = 5


def main() -> int:
    parser = argparse.ArgumentParser(description="Switch current content to an existing content id")
    parser.add_argument("--id", required=True, help="切り替え先のコンテンツID (content/{id}/model.glb が必要)")
    parser.add_argument("--title", required=True, help="スマホUIに表示するタイトル")
    parser.add_argument("--animation", default="rotate", choices=["none", "rotate", "bob", "sway", "rotateBob"])
    parser.add_argument("--speed", type=float, default=12.0)
    parser.add_argument("--amplitude", type=float, default=0.004)
    parser.add_argument("--scale", type=float, default=1.0)
    parser.add_argument("--rotation-y", type=float, default=0.0)
    parser.add_argument("--offset-z", type=float, default=0.0,
                        help="奥行きオフセット (メートル)。マイナスで奥へ、プラスで手前へ")
    parser.add_argument("--push", action="store_true", help="git commit/push まで実行する")
    args = parser.parse_args()

    glb_path = os.path.join(REPO_ROOT, "content", args.id, "model.glb")
    if not os.path.isfile(glb_path):
        print(f"GLBが見つかりません: content/{args.id}/model.glb", file=sys.stderr)
        return 1

    data = open(glb_path, "rb").read()
    sha256 = hashlib.sha256(data).hexdigest()

    entry = {
        "id": args.id,
        "title": args.title,
        "glbUrl": f"content/{args.id}/model.glb",
        "sha256": sha256,
        "sizeBytes": len(data),
        "scale": args.scale,
        "rotationY": args.rotation_y,
        "offsetY": 0,
        "offsetZ": args.offset_z,
        "animation": {
            "type": args.animation,
            "speed": args.speed,
            "amplitude": args.amplitude,
        },
    }

    if os.path.exists(MANIFEST_PATH):
        with open(MANIFEST_PATH, encoding="utf-8") as f:
            manifest = json.load(f)
    else:
        manifest = {"schemaVersion": 1, "updatedAt": "", "current": None, "history": []}

    old_current = manifest.get("current")
    if old_current and old_current.get("id") == args.id:
        print(f"already current: {args.id} (manifestは変更しません)")
        return 0

    history = manifest.get("history") or []
    if old_current:
        history = [old_current] + [h for h in history if h.get("id") not in (old_current.get("id"), entry["id"])]
    manifest["current"] = entry
    manifest["history"] = history[:HISTORY_LIMIT]
    manifest["updatedAt"] = datetime.now().astimezone().isoformat(timespec="seconds")

    # manifest は最後に書く (公開の確定操作)。
    with open(MANIFEST_PATH, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    print(f"switched: {args.id} ({len(data)} bytes, sha256={sha256[:12]}...)")

    if args.push:
        subprocess.run(["git", "-C", REPO_ROOT, "add", "manifest.json"], check=True)
        subprocess.run(["git", "-C", REPO_ROOT, "commit", "-m", f"switch to {args.id}: {args.title}"], check=True)
        subprocess.run(["git", "-C", REPO_ROOT, "push"], check=True)
        print("pushed to remote")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
