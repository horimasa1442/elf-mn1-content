#!/usr/bin/env python3
"""新しいGLBコンテンツを公開する。

使い方:
  python3 tools/publish.py --glb path/to/model.glb --title "今日のモデル"
  python3 tools/publish.py --glb model.glb --title "今日のモデル" --push

やること:
  1. content/{id}/model.glb にコピー (id は日付+連番で自動生成)
  2. SHA-256 とサイズを計算
  3. manifest.json の current を差し替え、旧 current を history 先頭へ
  4. --push 指定時は git add/commit/push まで実行

標準ライブラリのみで動作する。
"""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST_PATH = os.path.join(REPO_ROOT, "manifest.json")
HISTORY_LIMIT = 5


def next_content_id() -> str:
    today = datetime.now().strftime("%Y-%m-%d")
    content_dir = os.path.join(REPO_ROOT, "content")
    seq = 1
    while os.path.exists(os.path.join(content_dir, f"{today}_{seq:03d}")):
        seq += 1
    return f"{today}_{seq:03d}"


def load_manifest() -> dict:
    if os.path.exists(MANIFEST_PATH):
        with open(MANIFEST_PATH, encoding="utf-8") as f:
            return json.load(f)
    return {"schemaVersion": 1, "updatedAt": "", "current": None, "history": []}


def main() -> int:
    parser = argparse.ArgumentParser(description="Publish a GLB content item")
    parser.add_argument("--glb", required=True, help="公開するGLBファイル")
    parser.add_argument("--title", required=True, help="スマホUIに表示するタイトル")
    parser.add_argument("--id", default="", help="コンテンツID (省略時は日付+連番)")
    parser.add_argument("--animation", default="rotate", choices=["none", "rotate", "bob", "sway", "rotateBob"])
    parser.add_argument("--speed", type=float, default=12.0)
    parser.add_argument("--amplitude", type=float, default=0.004)
    parser.add_argument("--scale", type=float, default=1.0)
    parser.add_argument("--rotation-y", type=float, default=0.0)
    parser.add_argument("--offset-z", type=float, default=0.0,
                        help="奥行きオフセット (メートル)。マイナスで奥へ、プラスで手前へ")
    parser.add_argument("--push", action="store_true", help="git commit/push まで実行する")
    args = parser.parse_args()

    if not os.path.isfile(args.glb):
        print(f"GLBが見つかりません: {args.glb}", file=sys.stderr)
        return 1

    content_id = args.id or next_content_id()
    dest_dir = os.path.join(REPO_ROOT, "content", content_id)
    os.makedirs(dest_dir, exist_ok=True)
    dest_glb = os.path.join(dest_dir, "model.glb")
    # 既に配置済みのGLBを同じIDで公開し直す場合はコピーを省く
    # (SameFileError で止まらないようにする)。
    if os.path.abspath(args.glb) != os.path.abspath(dest_glb):
        shutil.copyfile(args.glb, dest_glb)

    data = open(dest_glb, "rb").read()
    sha256 = hashlib.sha256(data).hexdigest()

    entry = {
        "id": content_id,
        "title": args.title,
        "glbUrl": f"content/{content_id}/model.glb",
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

    manifest = load_manifest()
    old_current = manifest.get("current")
    history = manifest.get("history") or []
    if old_current and old_current.get("id") != content_id:
        history = [old_current] + [h for h in history if h.get("id") != old_current.get("id")]
    manifest["current"] = entry
    manifest["history"] = history[:HISTORY_LIMIT]
    manifest["updatedAt"] = datetime.now().astimezone().isoformat(timespec="seconds")

    # manifest は最後に書く (公開の確定操作)。
    with open(MANIFEST_PATH, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    print(f"published: {content_id} ({len(data)} bytes, sha256={sha256[:12]}...)")

    if args.push:
        subprocess.run(["git", "-C", REPO_ROOT, "add", "manifest.json", f"content/{content_id}"], check=True)
        subprocess.run(["git", "-C", REPO_ROOT, "commit", "-m", f"publish {content_id}: {args.title}"], check=True)
        subprocess.run(["git", "-C", REPO_ROOT, "push"], check=True)
        print("pushed to remote")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
