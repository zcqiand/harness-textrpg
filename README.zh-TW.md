# harness-textrpg — 西遊記章回文字冒險

[English](README.md) | [简体中文](README.zh-CN.md) | 繁體中文 | [日本語](README.ja.md)

書三第 7 案例倉：西遊記章回文字冒險 RPG（3 回：兩界山前 / 三打白骨精 / 火焰山，突出點 = 劇情分支鎖）。
FastAPI 引擎 + React 四態前端（建局 / 探索 / 結局圖 / 解鎖高亮）+ 部署五件套（web+api 雙容器，家族首例）。
劇情資料驅動：3 章回 / 12 把鎖 / 4 個結局全部出自 `data/chapters/*.json`，程式碼零硬編碼劇情。

## 快速開始

後端（Python 3.11+，pytest 無 Key 無網無 Docker 全綠）：

```bash
pip install -e ./backend
pytest -q                # 74 例全绿（含 12 锚 ×2 参数化）

APP_PORT=8806 python -c "from text_rpg.webserver import main; main()"
# APP_PORT 必填 fail-fast（缺省即 RuntimeError，无默认端口兜底）
# 冒烟：curl http://127.0.0.1:8806/api/health → {"ok":true,"mode":"mock"}（mode 随 LLM_MODE：mock/live）
# 注意：`uvicorn text_rpg.webserver:app`（CLI 形状）不消费 APP_PORT，会绑 uvicorn 默认 8000——
# APP_PORT 只在 webserver.main() 里读，起服/冒烟一律走上面 main() 入口。
```

前端（Node ≥20；npm 依賴一律走 npmmirror，倉內 `frontend/.npmrc` 已釘 `registry=https://registry.npmmirror.com`）：

```bash
cd frontend
npm ci
npm run build            # tsc strict + vite build
npm run test             # vitest，15 例全绿
```

依賴釘版：Python 側見 `version-lock.json` 與 `backend/pyproject.toml`（兩處同 commit），前端以 `frontend/package-lock.json` 為準。

## 突出點：劇情分支鎖

本倉的核心不是劇情文字，而是鎖機制的可測試性。每條分支抉擇可掛一把鎖（`data/chapters/*.json` 的 `lock` 欄位），鎖條件支援三類（flag 旗標 / attr 屬性閾值 / item 物品，列表全 AND），條件不滿足時後端返回結構化 `missing` 明細（type/key/have/need）與人讀 `denial` 文案，鎖評估只在後端求值一次。圍繞它有四層保障：

1. **鎖登錄檔**（`backend/src/text_rpg/locks.py`）——各章包 locks 的並集，全服唯一的鎖字典；
2. **啟動自審**——服務起來先查三件事：懸空 `choice.lock` 引用、空 denial 文案、缺測試錨，任何一條成 error 即拒絕啟動（`webserver.py::_audit_gate`），壞資料根本起不了服；
3. **ANCHORS 斷言框架**（`backend/src/text_rpg/lock_anchors.py`）——每把註冊鎖在錨表登記正反兩條 pytest 用例 id，`tests/test_lock_assertions.py` 按 12 錨 ×2 引數化逐鎖斷言放行與鎖死，錨覆蓋不全測試保持紅；
4. **資料驅動實證**（`tests/test_data_driven.py`）——把 `data/` 複製進臨時目錄、只改一處章包 JSON（`lock_ch03_fan_gate` 的 requires 換成不存在的 key），同一把鎖對同一狀態的裁決即從放行翻成鎖死、missing 直接點名被改的 key——證明鎖行為完全由資料驅動，測試與引擎未硬編碼任何鎖邏輯。

功能規格（逐條驗收標準點名真實測試）見 `docs/功能规格.md`。

## 配套書籍及章節對映

> 同一案例倉後續接入其他書籍時，在此節下新增書籍小節。

### 書一《Harness 工程：Codex 智慧遊戲開發入門》

- 書稿定位：xr-know-022，第 12、14、17 章正文程式碼塊掛本倉 `source=` 錨點
- 配套版本：`v3.0.0-20261121`（registry 凍結 tag，程式碼以此為準）

| 章 | 章題 | 對應原始檔 |
| :--- | :--- | :--- |
| 12 | 文字冒險 RPG | `backend/src/text_rpg/routes.py` + `backend/src/text_rpg/engine.py` + `backend/src/text_rpg/chapters.py` + `frontend/src/views/SetupView.tsx` + `frontend/src/views/JourneyView.tsx` + `frontend/src/views/EndingView.tsx` |
| 14 | 帶記憶的 NPC | `backend/src/text_rpg/routes.py` + `backend/src/text_rpg/contracts.py` + `backend/src/text_rpg/locks.py` + `backend/src/text_rpg/lock_anchors.py` + `backend/src/text_rpg/persistence.py` |
| 17 | 綜合專案 | `backend/src/text_rpg/routes.py` + `backend/src/text_rpg/engine.py` + `backend/src/text_rpg/chapters.py` + `frontend/src/views/EndingView.tsx` |

