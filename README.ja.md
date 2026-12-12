# harness-textrpg —— 西遊記章回式テキストアドベンチャー

[English](README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | 日本語

書籍3の第7ケースリポジトリ：西遊記章回式テキストアドベンチャーRPG（3章回：両界山の手前／三打白骨精／火焔山。ハイライト＝ストーリー分岐ロック）。
FastAPIエンジン + React 4状態フロントエンド（セッション構築／探索／結末マップ／解放ハイライト）+ デプロイ5点セット（web+api デュアルコンテナ、ファミリー初）。
ストーリーは完全にデータ駆動：3章回／12ロック／4結末のすべては `data/chapters/*.json` 由来で、コードにストーリーは一切ハードコードしていません。

## クイックスタート

バックエンド（Python 3.11+。pytest は Keyなし・ネットワークなし・Dockerなしで全グリーン）：

```bash
pip install -e ./backend
pytest -q                # 74件全グリーン（12アンカー ×2 パラメータ化を含む）

APP_PORT=8806 python -c "from text_rpg.webserver import main; main()"
# APP_PORT は必須・fail-fast（欠落時は RuntimeError。デフォルトポートのフォールバックなし）
# スモークテスト：curl http://127.0.0.1:8806/api/health → {"ok":true,"mode":"mock"}（mode は LLM_MODE に追従：mock/live）
# 注意：`uvicorn text_rpg.webserver:app`（CLI 形式）は APP_PORT を消費せず、uvicorn 既定の 8000 にバインドされます——
# APP_PORT は webserver.main() の中でのみ読まれるため、起動・スモークは必ず上記の main() 入口から行ってください。
```

フロントエンド（Node ≥20。npm 依存は一律 npmmirror 経由。リポジトリ内 `frontend/.npmrc` に `registry=https://registry.npmmirror.com` を固定済み）：

```bash
cd frontend
npm ci
npm run build            # tsc strict + vite build
npm run test             # vitest、15件全グリーン
```

依存のバージョン固定：Python 側は `version-lock.json` と `backend/pyproject.toml`（両者同一 commit）、フロントエンドは `frontend/package-lock.json` を正とします。

## ハイライト：ストーリー分岐ロック

本リポジトリの核心はストーリーテキストではなく、ロック機構のテスト可能性にあります。各分岐の選択にはロックを1つ挂けられ（`data/chapters/*.json` の `lock` フィールド）、ロック条件は3種類をサポートし（flag 旗標／attr 属性しきい値／item アイテム。リストは全体 AND）、条件未充足時はバックエンドが構造化された `missing` 明細（type/key/have/need）と人間可読な `denial` 文言を返します。ロック評価はバックエンドで1回だけ行われます。これを取り巻く4層の保障：

1. **ロックレジストリ**（`backend/src/text_rpg/locks.py`）——各章パック locks の和集合。サーバ全体で唯一のロック辞書。
2. **起動時自己監査**——サービス起動前に3点を検査：未解決の `choice.lock` 参照、空の `denial` 文言、テストアンカー欠落。いずれか1つでも error になれば起動を拒否（`webserver.py::_audit_gate`）。壊れたデータはそもそもサーバを起動できません。
3. **ANCHORS アサーションフレームワーク**（`backend/src/text_rpg/lock_anchors.py`）——登録済みの各ロックはアンカー表に正負2件の pytest ケースidを登録。`tests/test_lock_assertions.py` が12アンカー ×2 パラメータ化で各ロックの通過と封鎖をアサートし、アンカー網羅が不完全ならテストは赤のままです。
4. **データ駆動の実証**（`tests/test_data_driven.py`）——`data/` を一時ディレクトリへコピーし、章パック JSON の1箇所だけ変更（`lock_ch03_fan_gate` の requires を存在しない key に差し替え）。同一ロックの同一状態への裁定が通過から封鎖へ反転し、`missing` が変更された key を直接指名——ロック挙動が完全にデータ駆動であり、テストもエンジンもロックロジックを一切ハードコードしていないことの証明です。

機能仕様（受け入れ基準が1件ごとに実テストを指名）は `docs/功能规格.md` を参照。

## 関連書籍と章マッピング

> 同一ケースリポジトリが今後ほかの書籍に接続する際は、この節の下に書籍小節を追加します。

### 書籍1『Harnessエンジニアリング：Codex AIゲーム開発入門』

- 書稿ポジション：xr-know-022。第12・14・17章の本文コードブロックに本リポジトリの `source=` アンカーを付与
- 連動バージョン：`v3.0.0-20261121`（registry凍結タグ。コードはこれを正とする）

| 章 | 章題 | 対応ソースファイル |
| :--- | :--- | :--- |
| 12 | テキストアドベンチャーRPG | `backend/src/text_rpg/routes.py` + `backend/src/text_rpg/engine.py` + `backend/src/text_rpg/chapters.py` + `frontend/src/views/SetupView.tsx` + `frontend/src/views/JourneyView.tsx` + `frontend/src/views/EndingView.tsx` |
| 14 | 記憶を持つNPC | `backend/src/text_rpg/routes.py` + `backend/src/text_rpg/contracts.py` + `backend/src/text_rpg/locks.py` + `backend/src/text_rpg/lock_anchors.py` + `backend/src/text_rpg/persistence.py` |
| 17 | 総合プロジェクト | `backend/src/text_rpg/routes.py` + `backend/src/text_rpg/engine.py` + `backend/src/text_rpg/chapters.py` + `frontend/src/views/EndingView.tsx` |
