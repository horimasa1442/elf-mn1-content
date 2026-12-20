# elf-mn1-content

ELF-MN1 ビューアが同期するコンテンツ置き場。GitHub Pages で公開する。

## セットアップ (最初に1回だけ)

1. GitHub で公開リポジトリ `elf-mn1-content` を作る (Public)
2. このフォルダの中身をリポジトリのルートに置いて push する

   ```bash
   git init
   git add .
   git commit -m "initial content"
   git branch -M main
   git remote add origin https://github.com/YOUR-USERNAME/elf-mn1-content.git
   git push -u origin main
   ```

3. GitHub のリポジトリ設定で Pages を有効化する
   - Settings → Pages → Build and deployment → Source: **Deploy from a branch**
   - Branch: **main** / **(root)** → Save
4. 数分後、以下が開けることを確認する

   ```
   https://YOUR-USERNAME.github.io/elf-mn1-content/manifest.json
   ```

5. Unity 側の `ViewerConfig.manifestUrl` にこのURLを設定する

## 新しいコンテンツを公開する

```bash
python3 tools/validate_glb.py path/to/model.glb
python3 tools/publish.py --glb path/to/model.glb --title "今日のモデル" --push
```

`publish.py` が `content/{日付}_{連番}/model.glb` を作り、ハッシュを計算して
`manifest.json` を差し替える。スマホ側は最大5分以内 (または「今すぐ同期」ボタン) で
新しいコンテンツに切り替わる。

## 構成

```
.nojekyll                     Jekyllビルドを迂回してそのまま配信する (消さない)
manifest.json                 現在のコンテンツと履歴
content/{id}/model.glb        GLB本体 (不変。差し替えは新しいIDで)
content/{id}/preview.png      プレビュー画像 (任意)
tools/publish.py              公開スクリプト
tools/validate_glb.py         性能予算チェック
```

GLBの `glbUrl` は manifest からの相対パスで書くので、ユーザー名を
manifest に埋め込む必要はない。
