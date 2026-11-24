# ch12 闭环工程（textrpg-loop）

书 xr-know-022 第 12 章《文字冒险 RPG》的实测工程：读者亲手跑通 属性与背包契约→剧情分支锁→按契约生成可运行 RPG 全闭环。被测对象 = `backend/src/text_rpg/` 九模块（给定基建件 = frontend/ 全树（React+TS+vitest）+ data/ 四件（开局契约+三个章回包）+ tests/ 判定件 9 文件 + pytest.ini，冻结只读；判定 = 三门原生入口 L1 tsc / L2 pytest / L4 vitest，仓内已有原生 judge 零自建替代；仓侧冻结 tag `v1.0.3-20261120`）。

## 目录

```
textrpg-loop/
├── README.md                    本文件
├── run_closedloop.py            闭环生成轮 runner（沿第 6-11 章同一条链，语义零新增；
│                                judge 段换三门原生测试入口，差异五处见文件头 docstring）
├── spec/AGENTS.round.md         生成轮 AGENTS.md 模板（五节骨架与第 5-11 章一致；
│                                条款自正文 12.1/12.2 归纳，无发明规则）
│                                ※ 本章无 rule-contract.md：规则契约角色由 tag 面
│                                docs/superpowers/specs/2026-11-20-textrpg-journey-
│                                west-design.md + .harness/stack.json（三门条款）扮演
├── judge/                       判定件全套冻结 tag 逐字拷贝（cmp 验真）：tests/ 9 文件
│                                + pytest.ini + frontend-tests/ vitest 4 文件 +
│                                vitest.config.ts（总账哨兵：pytest 75 + vitest 16）
├── fixture/                     达标实现（backend 九模块 = 冻结 tag 逐字拷贝，判绿自测专用）
├── given/                       给定只读件（data/ 四件 + frontend/ 应用树 + spec + stack.json，
│                                全部 tag blob 字节级拷贝）
├── template-min/                判红自测模板（可跑判；改坏点一处带「判红改坏点·勿学」注释，
│                                注释只述位置不述正确写法——contracts.py attr 求值比较基准
│                                抬一格（不可达侧放行）；其余八件 tag 逐字，隔离变量）
├── evidence/                    生成轮回执（run-rN.json，段2 才落）
└── _work/selftest/ + _work/dryrun/ + _work/runs/   两向自测回执与过程件
```

## judge 冻结契约

`judge/` 全套是冻结 tag `v1.0.3-20261120` 的 `tests/` 9 文件 + `pytest.ini` + `frontend/src/__tests__/` 4 文件 + `vitest.config.ts` 逐字拷贝（`git show` 出 blob 原字节，逐件 cmp 全等验真），实验冻结件，被测方不得修改。生成轮工作目录把它们拷到同位，三门按 `.harness/stack.json` gates 原生入口执行（L2 走 junitxml 记账扩展；L1 走 frontend/node_modules/.bin/tsc.cmd——与 npx 形态同版本同参，workdir 根无 typescript 可解析的偏离已在 runner docstring 声明）。exit code 是唯一真相。

## 三级判定映射（口径与 ch6-ch11 同源）

1. ①构建/渲染：python 导入探针（import text_rpg.webserver）+ node_modules junction 在场
2. ②接口/结构：判定件在盘清点（pytest.ini+tests 9 件+__tests__ 4 件+vitest.config.ts）+ pytest 收集总账=75 + vitest 收集总账=16；L1 类型门红归②
3. ③行为断言：L1/L2/L4 exit 0 且零失败且结构绿；轮次通过 = ③全绿

## 总账哨兵与行尾判例

- pytest 75 例 = README 口径 74 例 + 1（实测 2026-11-23 判绿基线，以实跑为准回填正文）；vitest 16 例 = README 口径 15 例 + 1（同上）。判定件中途缺件由在盘清点断言拦截。
- 行尾判例（沿 ch11）：`git show` 拷贝出 blob 原字节 LF，cmp 验真基准以 blob 为准；pytest/vitest/tsc 对两种行尾均正常。
- frontend/node_modules 以 junction 指回仓工作树（frontend/package-lock.json tag↔HEAD 零差异，只读复用零触碰）；删轮目录前先 cmd rmdir 摘链，rmtree 直删会穿透 junction 删到仓面（铁律级守卫，runner remove_workdir 实现）。

## 先红后绿两向自测（dry-run，零 codex）

```
# 判红向：template-min（contracts.py attr 求值抬一格的判红模板）入槽 → 三门按条款转红
python run_closedloop.py -n 1 --dry-run
# 判绿向：fixture（冻结达标实现）入槽 → 三门全绿
# （绿向由 _work/selftest/ 内自测脚本组装独立轮目录实测，不走 runner 起点模板位）
python _work/selftest/selftest_green.py
```
