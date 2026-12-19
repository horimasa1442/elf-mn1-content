#!/usr/bin/env python3
"""GLBがELF-MN1ビューアの性能予算内か検査する。

使い方:
  python3 tools/validate_glb.py content/2026-12-19_001/model.glb

予算 (Xperia Pro-I / Snapdragon 888 向け):
  - 三角形: 100,000 以下 (警告), 200,000 超で不合格
  - ファイルサイズ: 15 MB 以下
  - 画像 (テクスチャ): 4 枚以下を目安
  - EXT_texture_webp は glTFast 非対応のため不合格

標準ライブラリのみで動作する (GLBのJSONチャンクを直接読む)。
"""

import json
import os
import struct
import sys

TRI_WARN = 100_000
TRI_FAIL = 200_000
SIZE_FAIL = 15 * 1024 * 1024


def read_glb_json(path: str) -> dict:
    with open(path, "rb") as f:
        data = f.read()
    if len(data) < 20 or data[:4] != b"glTF":
        raise ValueError("GLBヘッダーが不正です")
    json_len, json_type = struct.unpack_from("<I4s", data, 12)
    if json_type != b"JSON":
        raise ValueError("JSONチャンクが見つかりません")
    return json.loads(data[20:20 + json_len].decode("utf-8"))


def count_triangles(gltf: dict) -> int:
    accessors = gltf.get("accessors", [])
    total = 0
    for mesh in gltf.get("meshes", []):
        for prim in mesh.get("primitives", []):
            mode = prim.get("mode", 4)  # 4 = TRIANGLES
            if mode != 4:
                continue
            if "indices" in prim:
                total += accessors[prim["indices"]].get("count", 0) // 3
            elif "POSITION" in prim.get("attributes", {}):
                total += accessors[prim["attributes"]["POSITION"]].get("count", 0) // 3
    return total


def main() -> int:
    if len(sys.argv) < 2:
        print("使い方: validate_glb.py <model.glb>", file=sys.stderr)
        return 2

    path = sys.argv[1]
    gltf = read_glb_json(path)
    size = os.path.getsize(path)
    triangles = count_triangles(gltf)
    images = len(gltf.get("images", []))
    extensions = set(gltf.get("extensionsUsed", [])) | set(gltf.get("extensionsRequired", []))

    print(f"file: {path}")
    print(f"  size: {size / 1024:.1f} KB")
    print(f"  triangles: {triangles:,}")
    print(f"  images: {images}")
    print(f"  extensions: {sorted(extensions) if extensions else '(none)'}")

    ok = True
    if triangles > TRI_FAIL:
        print(f"  NG: 三角形が多すぎます ({TRI_FAIL:,} 超)")
        ok = False
    elif triangles > TRI_WARN:
        print(f"  WARN: 三角形が多めです ({TRI_WARN:,} 超)。削減を検討してください")
    if size > SIZE_FAIL:
        print("  NG: ファイルが大きすぎます (15 MB 超)")
        ok = False
    if images > 4:
        print("  WARN: テクスチャ画像が多めです (4 枚超)")
    if "EXT_texture_webp" in extensions:
        print("  NG: EXT_texture_webp は glTFast 非対応です。PNG/JPEGに変換してください")
        ok = False

    print("  RESULT:", "OK" if ok else "NG")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
