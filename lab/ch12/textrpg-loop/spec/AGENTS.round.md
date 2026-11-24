# 项目规约（AGENTS.md · 生成轮模板 · ch12 textrpg-loop）

## 项目目标
按本目录 docs/superpowers/specs/2026-11-20-textrpg-journey-west-design.md 的设计裁定与 .harness/stack.json 的三门条款（L1 类型 / L2 后端 / L4 前端），完成 backend/src/text_rpg/ 九个模块的实现并让三门全绿：webserver.py（FastAPI 服务端入口：装配真世界、APP_PORT 必填、启动自审闸）、routes.py（五端点路由，错误形状收敛）、engine.py（引擎裁决面：choices/endings/chapters 三视图投影）、contracts.py（锁条件求值与效果执行契约）、locks.py（锁注册表与启动自审）、lock_anchors.py（ANCHORS 锚表）、chapters.py（章回包加载器）、persistence.py（内存会话库）、__init__.py。九模块实现位起点是判红模板，由你按 spec 完成实现。剧情本体全在 data/ 章回包 JSON 里，代码零硬编码剧情。

## 契约与分支锁规约（条款自书第 12 章 12.1/12.2 归纳，以 spec 设计文档裁定为准）
- 属性与背包契约（12.1）：开局契约文件 data/game-start.json 两键——attributes（数值条，各带取值边界）与 backpack（物品列表）；数据底座决定全章剧情门（三回 attr 门槛逐章抬升）。
- 剧情树与章回包（12.2）：章包 JSON 六键 id/title/entry_locks/locks/scenes/endings，三回同形；锁三件套 id/requires/denial；choice 用 lock 字段引用锁 id；endings 挂 requires（不满足到不了），mid_chapter 标记章中结局。
- 条件与效果契约（contracts.py）：条件三类 flag / attr（op 只支持 >= 与 ==，value 须整数）/ item，列表内全 AND；效果四类 attr / item_add / item_remove / flag 依序执行；missing 明细四键 type / key / have / need（attr 侧 have=现值、need=阈值）；形状不符 raise ValueError（可读中文信息）。
- 双向分支锁（12.2）：满足条件才能解锁的分支必须锁住、不满足条件的路径必须不可达——每把锁正反两条断言成对钉死；锁死方向同时断 locked=True、missing 首条与 requires 首条同 type 同 key、denial 文案非空。
- 引擎裁决（engine.py）：submit_choice 门控 → 效果 → goto → 章推进 → 结局判定；章完成旗 chapter_<章id>_complete 触发推进，下一章 entry_locks 全满足才进；unlocked_locks =「提交前未满足、效果执行后满足」的锁 id；锁条件只在服务端求值一次，choices 投影每项自带 locked / missing / denial 三个裁决字段。
- 服务端错误形状（routes.py）：未知 game id → 404（GET 与 POST choice 同形）；未知 scene_id / choice_id → 400；终局后提交 → 400；锁评估只在后端求值一次，序列化器归路由层（形状真源 = spec §5.3）。
- 启动自审（locks.py + webserver.py）：audit 三查（悬空 choice.lock 引用 / 空 denial / 缺锚）errors 非空 → 拒绝启动；APP_PORT 缺失 → 拒绝起服。

## 技术栈与版本
Python 3.11 + FastAPI + httpx（测试）+ pytest（仓根 pytest.ini 已把 backend/src 接进 pythonpath）；前端 React 19 + TypeScript strict（形状真源 = frontend/src/types.ts，禁 any）+ vitest（jsdom）+ vite；零外部服务依赖（无 Key 无网无 Docker）。

## 目录与命名约定
实现写在 backend/src/text_rpg/ 的模块位（judge 只认这些路径与既有接口面）；tests/ 下 9 个判定文件只读；frontend/ 全树与 data/ 四件（game-start.json + 三个章回包）是给定件只读；不要另建目录存放产物与日志；过程件进 _work/（已存在，勿删）。

## 红线（禁止事项）
- 不改 tests/ 下任何文件
- 不改给定件：frontend/ 全树、data/ 四件、pytest.ini
- 不改 docs/superpowers/specs/ 设计文档与 .harness/stack.json
- 不新增依赖、不放宽 tsconfig、前端禁 any
- 锁条件求值只发生在服务端，前端与代码零硬编码剧情（spec 反目标）
- 不用 TODO / pass / ... 占位代码

## 验收标准
1. `frontend\node_modules\.bin\tsc.cmd --noEmit -p frontend` 退出码 0（L1 类型门；npx 形态同义）
2. `python -m pytest tests -q` 退出码 0 且 75 例全绿（L2 后端测试；12 锚 ×2 参数化含在内）
3. `npm --prefix frontend run test` 退出码 0 且 4 文件 16 例全绿（L4 前端测试）
exit code 是唯一真相：哪条命令退出码非零，哪一面就没过。
交付前逐条自查双向锁成对性（可达走得通、不可达走不过去）、missing 四键形状、错误形状收敛（404/400/400）、启动自审闸、APP_PORT 必填，并在最终回复中说明每条结果。
