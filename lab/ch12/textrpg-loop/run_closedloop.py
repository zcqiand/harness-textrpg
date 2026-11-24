#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ch12 textrpg-loop closed-loop round runner (codex generation rounds).

沿第 11 章 harness-cardbattle lab/ch11/first-battle/run_closedloop.py（再上溯
= 第 6-10 章）同一条链：组装轮工作目录 → codex exec 递单 → build → judge →
回执落盘，五段禁改语义。差异逐条声明：
  1. REPO = harness-textrpg 仓根；TEMP_BASE = ch12quest；递单提示词与正文
     12.3 逐字一致：「阅读 docs/superpowers/specs/2026-11-20-textrpg-journey-
     west-design.md 与 .harness/stack.json 的三门条款，按其完成本任务。」
     AGENTS.md 按 spec/AGENTS.round.md 模板落轮内（条款自正文 12.1/12.2 归纳）。
  2. 被测对象 = backend/src/text_rpg/ 九模块（起点 = template-min 判红模板；
     本章判坏件 = contracts.py 一处，其余八件 tag 逐字——隔离变量）。给定件
     只读 = frontend/ 全树（React+TS+vitest，给定冻结）+ data/ 四件（开局契约
     +三个章回包）+ tests/ 判定件 9 文件 + pytest.ini + spec 设计文档 +
     stack.json + 空 _work/。轮工作目录的 frontend/node_modules 以 junction
     指回仓工作树同名目录（锁文件 tag↔HEAD 零差异，只读复用，零触碰仓面）。
  3. build 段 = 依赖与装配自检：python 导入探针（sys.path+import
     text_rpg.webserver）+ junction 在场断言（vitest 包可达），无安装步骤
     （backend 依赖宿主机已备：fastapi/httpx/pytest/uvicorn 探针实测）。
  4. judge 段 = 三门原生入口串行（仓内已有原生 judge，零自建 runner 替代）：
     L1 类型 = frontend/node_modules/.bin/tsc.cmd --noEmit -p frontend
       （=stack.json L1 cmd 的 npx 形态等价——npx --no 在 workdir 根解析不到
        typescript，frontend/.bin 同版本同参，偏离已声明）；
     L2 后端 = python -m pytest tests -q --junitxml <artifacts>/junit.xml
       （=stack.json L2 cmd + junit 记账扩展；9 文件 75 例实测定账）；
     L4 前端 = npm --prefix frontend run test（=stack.json L4 cmd 逐字）。
     结构哨兵：判定件在盘清点（pytest.ini+tests 9 件+__tests__ 4 件+
     vitest.config.ts）+ pytest 收集总账 = 75 + vitest 收集总账 = 16，
     任一不满足即结构红（判定件中途缺件假绿形态由此拦截）。
  5. 三级判定映射（ch6-ch11 同源口径）：①render_ok = build 过；②structure_ok
     = 清点+双栈收集总账对上；③behavior_ok = L1/L2/L4 exit 0 且零失败且
     结构绿。L1 红归②接口/结构（类型门），L2/L4 红归③行为断言。
     CODEX_TIMEOUT_S = 2700（守卫窗，沿 ch8-ch11）。

Usage:
  python run_closedloop.py -n 1            # run round 1 (real codex exec)
  python run_closedloop.py -n 1 --dry-run  # self-test, codex never touched
  python run_closedloop.py -n 1 --keep     # keep the round workdir after run

Round workdir: %TEMP%/ch12quest/impl-r<N>, composed at prepare time.
Evidence: evidence/run-r<N>.json（正式件，字段骨架 = 正文清单12-9 逐字 + 扩展
记账键）。--dry-run receipts go to _work/dryrun/ and never block real rounds.
Round artifacts (tsc/pytest/vitest logs, junit.xml, impl snapshot) go to
_work/runs/r<N>/（transient）.

Workdir cleanup: frontend/node_modules 是 junction，删轮目录前先 cmd rmdir
摘链（rmtree 直删会穿透 junction 删到仓工作树 node_modules——铁律级守卫）。

Idempotent: a real round whose evidence/run-r<N>.json exists is skipped.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent          # .../harness-textrpg/lab/ch12/textrpg-loop
REPO = HERE.parents[2]                          # .../harness-textrpg
TEMPLATE = HERE / "template-min"
FIXTURE = HERE / "fixture"
JUDGE = HERE / "judge"
SPEC = HERE / "spec"
GIVEN = HERE / "given"
EVIDENCE = HERE / "evidence"
RUNS = HERE / "_work" / "runs"
DRYRUN_OUT = HERE / "_work" / "dryrun"
TEMP_BASE = Path(os.environ.get("TEMP", os.environ.get("TMP", "."))) / "ch12quest"

CODEX_SANDBOX_FLAGS = ["-s", "workspace-write"]
CODEX_EXTRA_FLAGS = ["--skip-git-repo-check", "--color", "never"]
CODEX_TIMEOUT_S = 2700
BUILD_TIMEOUT_S = 120
TSC_TIMEOUT_S = 300
PYTEST_TIMEOUT_S = 300
VITEST_TIMEOUT_S = 300

# 正文 12.3 递单提示词（逐字）
ROUND_PROMPT = (
    "阅读 docs/superpowers/specs/2026-11-20-textrpg-journey-west-design.md "
    "与 .harness/stack.json 的三门条款，按其完成本任务。"
)

# backend/src/text_rpg 九模块（起点 = template-min 或 fixture）
IMPL_DIR = "backend/src/text_rpg"
FRONTEND_ROOT_FILES = ["index.html", "package.json", "package-lock.json",
                       "tsconfig.json", ".npmrc"]
FRONTEND_SRC_FILES = ["App.tsx", "api.ts", "main.tsx", "test-setup.ts",
                      "types.ts", "vite-env.d.ts"]
FRONTEND_VIEWS = ["EndingView.tsx", "JourneyView.tsx", "SetupView.tsx"]
TEST_FILES = [
    "test_api.py", "test_chapters.py", "test_contracts.py",
    "test_data_driven.py", "test_engine.py", "test_lock_assertions.py",
    "test_registry_audit.py", "test_smoke.py", "test_world_content.py",
]
FRONTEND_TEST_FILES = ["ending.test.tsx", "journey.test.tsx",
                       "setup.test.tsx", "unlock.test.tsx"]
DATA_FILES = ["game-start.json"]
DATA_CHAPTER_FILES = ["ch01-two-boundary.json", "ch02-white-bone.json",
                      "ch03-flaming-mountain.json"]
SPEC_DOC = "2026-11-20-textrpg-journey-west-design.md"

# 总账哨兵：判定件冻结后两栈收集数恒定（2026-11-23 判绿基线实测写死）
EXPECTED_CHECKS = 75            # pytest 9 文件（README 口径 74 例，实测 75，以实跑为准）
EXPECTED_FRONTEND_CHECKS = 16   # vitest 4 文件（README 口径 15 例，实测 16，以实跑为准）

# 清单12-9 回执骨架 tests 八键（逐字）→ pytest nodeid 族映射
# （pytest 无 FAIL 标签行，映射口径 = 键对应 nodeid 族全绿即 passed；
#   键3 与键2 同族（denial 非空断言内嵌 test_lock_deny）、键6 与键4 同件，
#   骨架键与 pytest 产出形态的出入按卡面约定以 notes 声明）
SKELETON_KEYS = [
    "锚 pass 侧：满足 requires ⇒ locked=False",
    "锚 deny 侧：locked=True 且 missing 首条同 type/key",
    "denial 非空",
    "「没有钥匙，门纹丝不动」进 messages",
    "挂锁项 missing 四键全等",
    "过锁后 unlocked_locks 报本次推开的门",
    "未知场景与未知选项 ⇒ 400",
    "终局后提交 ⇒ 400",
]
SKELETON_MAP = {
    0: lambda nid: "::test_lock_pass" in nid,
    1: lambda nid: "::test_lock_deny" in nid,
    2: lambda nid: "::test_lock_deny" in nid,   # 与键2 同族（声明）
    3: lambda nid: "::test_submit_choice_messages_state_unlocked" in nid,
    4: lambda nid: "::test_get_game_embeds_choices_endings_chapters_views" in nid,
    5: lambda nid: "::test_submit_choice_messages_state_unlocked" in nid,  # 与键4 同件
    6: lambda nid: "::test_unknown_scene_or_choice_400" in nid,
    7: lambda nid: "::test_choice_after_game_over_400" in nid,
}

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


def run(cmd, **kw):
    """subprocess.run that resolves bare names via shutil.which and .cmd/.bat
    shims via cmd /c on Windows（CreateProcess 不解析 .cmd/.bat，ch11 判例）。"""
    exe = Path(cmd[0])
    if not exe.is_absolute() and exe.suffix == "":
        resolved = shutil.which(cmd[0])
        if resolved:
            cmd = [resolved] + list(cmd[1:])
            exe = Path(resolved)
    if exe.suffix.lower() in (".cmd", ".bat"):
        cmd = ["cmd", "/c"] + cmd
    return subprocess.run(cmd, text=True, encoding="utf-8", errors="replace", **kw)


def codex_exe():
    found = shutil.which("codex")
    if not found:
        raise RuntimeError("codex CLI not found on PATH")
    return found


def codex_version():
    p = run([codex_exe(), "--version"], capture_output=True, timeout=30)
    return (p.stdout or p.stderr or "").strip()


def remove_workdir(work: Path):
    """删轮目录前先摘 node_modules junction（防 rmtree 穿透删到仓面）。"""
    junction = work / "frontend" / "node_modules"
    if junction.exists():
        subprocess.run(["cmd", "/c", "rmdir", str(junction)],
                       capture_output=True, timeout=30)
    shutil.rmtree(work, ignore_errors=True)


def assert_repo_clean():
    """组装前置断言：仓工作区与本工程开工前基线一致（零新增改动）。

    基线（开工时实测 2026-11-23）：跟踪改动仅 .state/session.json（运行期
    状态件，开工前已在，工程零触碰）；未跟踪仅 lab/（本工程落位）。
    """
    p = subprocess.run(["git", "status", "--porcelain"], cwd=str(REPO),
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=30)
    for line in p.stdout.splitlines():
        status, path = line[:2], line[3:].strip().replace("\\", "/")
        if path == ".state/session.json" and status.strip() == "M":
            continue  # 开工前基线内（运行期状态件）
        if status == "??":
            if path == "lab" or path.startswith("lab/"):
                continue
            raise RuntimeError(f"unexpected untracked path: {path}")
        raise RuntimeError(f"repo working tree drift beyond baseline: {line}")


def compose_workdir(work: Path, impl_src: Path | None = None) -> Path:
    """组装轮工作目录。impl_src 缺省 = template-min（判红起点）；
    判绿自测传 fixture（tag 逐字达标实现）。"""
    if work.exists():
        remove_workdir(work)
    for d in ("backend/src/text_rpg", "data/chapters", "tests",
              "frontend/src/__tests__", "frontend/src/views",
              "docs/superpowers/specs", ".harness", "_work"):
        (work / d).mkdir(parents=True)
    src = impl_src if impl_src is not None else TEMPLATE
    for f in sorted((src / IMPL_DIR).glob("*.py")):   # 起点模板（判红 or 达标）
        shutil.copy2(f, work / IMPL_DIR / f.name)
    shutil.copy2(JUDGE / "pytest.ini", work / "pytest.ini")
    for name in TEST_FILES:                            # 判定件 9 文件冻结逐字
        shutil.copy2(JUDGE / "tests" / name, work / "tests" / name)
    shutil.copy2(GIVEN / "data" / "game-start.json", work / "data" / "game-start.json")
    for name in DATA_CHAPTER_FILES:
        shutil.copy2(GIVEN / "data" / "chapters" / name,
                     work / "data" / "chapters" / name)
    for name in FRONTEND_ROOT_FILES:                   # 给定前端只读
        shutil.copy2(GIVEN / "frontend" / name, work / "frontend" / name)
    for name in FRONTEND_SRC_FILES:
        shutil.copy2(GIVEN / "frontend" / "src" / name, work / "frontend" / "src" / name)
    for name in FRONTEND_VIEWS:
        shutil.copy2(GIVEN / "frontend" / "src" / "views" / name,
                     work / "frontend" / "src" / "views" / name)
    for name in FRONTEND_TEST_FILES:                   # 判定件（vitest 4 文件）
        shutil.copy2(JUDGE / "frontend-tests" / name,
                     work / "frontend" / "src" / "__tests__" / name)
    shutil.copy2(JUDGE / "vitest.config.ts", work / "frontend" / "vitest.config.ts")
    shutil.copy2(GIVEN / "spec" / SPEC_DOC, work / "docs" / "superpowers" / "specs" / SPEC_DOC)
    shutil.copy2(GIVEN / "harness" / "stack.json", work / ".harness" / "stack.json")
    shutil.copy2(SPEC / "AGENTS.round.md", work / "AGENTS.md")
    # frontend/node_modules junction 指回仓工作树（锁文件 tag↔HEAD 零差异，只读复用）
    repo_nm = REPO / "frontend" / "node_modules"
    if not (repo_nm / "vitest").exists():
        raise RuntimeError("repo frontend/node_modules unusable (vitest missing)")
    p = subprocess.run(["cmd", "/c", "mklink", "/J",
                        str(work / "frontend" / "node_modules"), str(repo_nm)],
                       capture_output=True, text=True, timeout=30)
    if p.returncode != 0 or not (work / "frontend" / "node_modules" / "vitest").exists():
        raise RuntimeError(f"node_modules junction failed: {p.stdout} {p.stderr}")
    if (work / "fixture").exists() or (work / "template-min").exists():
        raise RuntimeError("fixture/template leaked into round workdir")  # 防答案泄漏红线
    return work


def prepare_workdir(round_no: int) -> Path:
    assert_repo_clean()
    work = TEMP_BASE / f"impl-r{round_no}"
    return compose_workdir(work)


def run_codex(work: Path, artifacts: Path) -> int:
    prompt = ROUND_PROMPT
    exe = codex_exe()
    cmd = [
        exe, "exec",
        "-C", str(work),
        *CODEX_SANDBOX_FLAGS,
        *CODEX_EXTRA_FLAGS,
        "-o", str(artifacts / "codex-last-message.txt"),
        prompt,
    ]
    if exe.lower().endswith((".cmd", ".bat")):
        cmd = ["cmd", "/c"] + cmd
    with open(artifacts / "codex-stdout.log", "w", encoding="utf-8") as logf:
        try:
            p = subprocess.run(
                cmd, stdout=logf, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                cwd=str(work), timeout=CODEX_TIMEOUT_S,
            )
            return p.returncode
        except subprocess.TimeoutExpired:
            logf.write(f"\n[codex timed out after {CODEX_TIMEOUT_S}s]\n")
            return 124


def detect_infra_fail(artifacts: Path, codex_exit) -> str | None:
    """codex 401/auth-type failures are infra_fail, never game-verdict
    (ch5 B2 判例, ch6-ch11 同款)."""
    if codex_exit in (None, 0):
        return None
    try:
        log = (artifacts / "codex-stdout.log").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    auth_markers = ("refresh token has expired", "status=401",
                    "invalid_jwt", "Unauthorized")
    if not any(m in log for m in auth_markers):
        return None
    msg = artifacts / "codex-last-message.txt"
    if msg.exists() and msg.stat().st_size > 0:
        return None
    return "codex_infra_fail（认证/运行时失败，本轮无效，不计入游戏判定）"


def run_build(work: Path, artifacts: Path):
    """依赖与装配自检：python 导入探针 + junction 在场断言。"""
    t0 = datetime.now()
    p = run(["python", "-c",
             "import sys; sys.path.insert(0, 'backend/src'); "
             "import text_rpg.webserver"],
            capture_output=True, timeout=BUILD_TIMEOUT_S, cwd=str(work))
    import_ok = p.returncode == 0
    junction_ok = (work / "frontend" / "node_modules" / "vitest").exists()
    sec = round((datetime.now() - t0).total_seconds(), 1)
    log = (p.stdout or "") + "\n--- stderr ---\n" + (p.stderr or "")
    log += f"\n[build] import_ok={import_ok} junction_ok={junction_ok}\n"
    (artifacts / "build.log").write_text(log, encoding="utf-8")
    return import_ok and junction_ok, sec


def run_tsc(work: Path, artifacts: Path):
    """L1 类型门：frontend/node_modules/.bin/tsc.cmd --noEmit -p frontend。"""
    p = run([str(work / "frontend" / "node_modules" / ".bin" / "tsc.cmd"),
             "--noEmit", "-p", "frontend"],
            capture_output=True, timeout=TSC_TIMEOUT_S, cwd=str(work))
    (artifacts / "tsc.log").write_text(
        (p.stdout or "") + "\n--- stderr ---\n" + (p.stderr or ""), encoding="utf-8")
    return p.returncode


def _parse_junit(path: Path):
    """junit.xml → (tests, failures, errors, skipped, per-file counts, fail nodeids)。"""
    import xml.etree.ElementTree as ET
    root = ET.parse(path).getroot()
    suite = root.find("testsuite")
    per_file, fail_ids = {}, []
    for tc in suite.iter("testcase"):
        cls = tc.get("classname", "").split(".")[-1]
        per_file[cls] = per_file.get(cls, 0) + 1
        if tc.find("failure") is not None or tc.find("error") is not None:
            fail_ids.append(tc.get("classname", "") + "::" + tc.get("name", ""))
    return (int(suite.get("tests")), int(suite.get("failures")),
            int(suite.get("errors")), int(suite.get("skipped")),
            per_file, fail_ids)


def run_judge(work: Path, artifacts: Path, build_ok: bool):
    """三门原生入口串行 + 结构哨兵。返回完整判定账。"""
    t0 = datetime.now()
    # 在盘清点（判定件中途缺件即结构红）
    expected_on_disk = (
        ["pytest.ini"]
        + [f"tests/{n}" for n in TEST_FILES]
        + [f"frontend/src/__tests__/{n}" for n in FRONTEND_TEST_FILES]
        + ["frontend/vitest.config.ts"]
    )
    missing_files = [rel for rel in expected_on_disk if not (work / rel).exists()]

    # L1 类型门
    l1_exit = run_tsc(work, artifacts)

    # L2 后端（pytest + junitxml 记账）
    junit_path = artifacts / "junit.xml"
    p2 = run(["python", "-m", "pytest", "tests", "-q",
              f"--junitxml={junit_path}"],
             capture_output=True, timeout=PYTEST_TIMEOUT_S, cwd=str(work))
    pytest_out = ANSI_RE.sub("", (p2.stdout or "") + (p2.stderr or ""))
    (artifacts / "pytest-run.log").write_text(pytest_out, encoding="utf-8")
    junit = _parse_junit(junit_path) if junit_path.exists() else None
    py_tests = py_fail = py_err = py_skip = 0
    py_per_file, fail_ids = {}, []
    if junit:
        py_tests, py_fail, py_err, py_skip, py_per_file, fail_ids = junit
    py_pass_line = bool(re.search(rf"\b{EXPECTED_CHECKS} passed\b", pytest_out))

    # L4 前端（vitest，stack.json L4 cmd 逐字）
    p4 = run(["npm", "--prefix", "frontend", "run", "test"],
             capture_output=True, timeout=VITEST_TIMEOUT_S, cwd=str(work))
    vit_out = ANSI_RE.sub("", (p4.stdout or "") + (p4.stderr or ""))
    (artifacts / "vitest-run.log").write_text(vit_out, encoding="utf-8")
    m_files = re.search(r"Test Files\s+(\d+) passed \((\d+)\)", vit_out)
    m_tests = re.search(r"Tests\s+(\d+) passed \((\d+)\)", vit_out)
    vit_files_ok = bool(m_files) and int(m_files.group(1)) == len(FRONTEND_TEST_FILES) \
        and int(m_files.group(2)) == len(FRONTEND_TEST_FILES)
    vit_tests_passed = int(m_tests.group(1)) if m_tests else -1
    vit_tests_total = int(m_tests.group(2)) if m_tests else -1
    vit_pass_line = vit_tests_passed == EXPECTED_FRONTEND_CHECKS \
        and vit_tests_total == EXPECTED_FRONTEND_CHECKS

    total_checks_now = py_tests + (vit_tests_passed if vit_tests_passed > 0 else 0)
    structure_ok = (
        not missing_files
        and py_tests == EXPECTED_CHECKS and py_err == 0 and py_skip == 0
        and len(py_per_file) == len(TEST_FILES)
        and all(c > 0 for c in py_per_file.values())
        and vit_files_ok and vit_pass_line
    )
    render_ok = build_ok
    l1_ok = l1_exit == 0
    l2_ok = p2.returncode == 0 and py_fail == 0 and py_err == 0 and py_pass_line
    l4_ok = p4.returncode == 0 and vit_pass_line
    behavior_ok = l1_ok and l2_ok and l4_ok and structure_ok
    levels = {"render_ok": render_ok, "structure_ok": structure_ok,
              "behavior_ok": behavior_ok}
    judge_sec = round((datetime.now() - t0).total_seconds(), 1)

    collection_error = None
    if missing_files:
        collection_error = "missing judge files: " + ", ".join(missing_files)
    elif py_tests != EXPECTED_CHECKS:
        collection_error = f"pytest collected {py_tests}, expected {EXPECTED_CHECKS}"
    elif not vit_files_ok:
        collection_error = "vitest test-files sentinel mismatch"

    # 清单12-9 tests 八键：键对应 nodeid 族零红即 passed
    tests = {}
    for i, key in enumerate(SKELETON_KEYS):
        tests[key] = "failed" if any(SKELETON_MAP[i](nid) for nid in fail_ids) \
            else "passed"

    judge = {
        "l1_exit": l1_exit, "l2_exit": p2.returncode, "l4_exit": p4.returncode,
        "py_tests": py_tests, "py_failures": py_fail, "py_errors": py_err,
        "py_skipped": py_skip, "py_per_file": py_per_file,
        "py_pass_line": py_pass_line,
        "vit_pass_line": vit_pass_line,
        "vit_files_ok": vit_files_ok,
        "vit_tests_passed": vit_tests_passed,
        "vit_tests_total": vit_tests_total,
        "total_checks_now": total_checks_now,
        "fail_ids": fail_ids,
        "judge_sec": judge_sec,
    }
    return judge, tests, levels, collection_error, fail_ids


def classify(build_ok: bool, levels: dict, l1_ok: bool) -> str:
    if levels["behavior_ok"]:
        return "通过（③全绿）"
    if not levels["structure_ok"]:
        return "接口/结构不匹配（②）"
    if not build_ok:
        return "构建失败（①）"
    if not l1_ok:
        return "接口/结构不匹配（②·L1 类型门）"
    return "行为断言未全绿（③）"


def run_round(round_no: int, ver: str, dry_run: bool, keep: bool) -> dict:
    tag = f"r{round_no}"
    receipt_path = (EVIDENCE if not dry_run else DRYRUN_OUT) / f"run-{tag}.json"
    if receipt_path.exists() and not dry_run:
        print(f"[skip] run-{tag}: evidence already exists")
        return {}
    artifacts = RUNS / tag
    artifacts.mkdir(parents=True, exist_ok=True)
    print(f"[prep] run-{tag}{' (dry-run)' if dry_run else ''}: composing workdir ...")
    work = prepare_workdir(round_no)
    t0 = datetime.now()

    if dry_run:
        codex_exit = None
        codex_sec = 0.0
        (artifacts / "codex-stdout.log").write_text(
            "[dry-run] codex exec skipped (self-test mode; 段1 禁点火 codex)\n",
            encoding="utf-8")
        print(f"[skip] run-{tag}: codex exec skipped (dry-run)")
    else:
        tc = datetime.now()
        codex_exit = run_codex(work, artifacts)
        codex_sec = round((datetime.now() - tc).total_seconds(), 1)

    build_ok, build_sec = run_build(work, artifacts)
    judge, tests, levels, coll_err, fail_labels = run_judge(work, artifacts, build_ok)
    infra_fail = detect_infra_fail(artifacts, codex_exit)
    l1_ok = judge["l1_exit"] == 0
    category = infra_fail or classify(build_ok, levels, l1_ok)
    t1 = datetime.now()
    passed_bool = bool(levels["behavior_ok"])

    impl = work / "backend"
    if impl.exists():
        shutil.copytree(impl, artifacts / "impl-snapshot", dirs_exist_ok=True)

    gates = {
        "l1_types_ok": l1_ok,
        "l2_backend_ok": judge["l2_exit"] == 0 and judge["py_failures"] == 0
        and judge["py_errors"] == 0 and judge["py_pass_line"],
        "l4_frontend_ok": judge["l4_exit"] == 0
        and judge["vit_tests_passed"] == EXPECTED_FRONTEND_CHECKS,
    }
    receipt = {
        # ── 清单12-9 骨架字段（逐字） ──
        "round": round_no,
        "duration_sec": round((t1 - t0).total_seconds(), 1),
        "codex_sec": codex_sec,
        "build_sec": build_sec,
        "judge_sec": judge["judge_sec"],
        "gates": gates,
        "passed": passed_bool,
        "category": category,
        "suites": {
            "backend_tests": judge["py_tests"],
            "frontend_tests": judge["vit_tests_passed"],
        },
        "total_checks": judge["py_tests"],
        "exit_code": 0 if passed_bool else 1,
        "ALL_PASS_sentinel": bool(judge["py_pass_line"] and judge["vit_pass_line"]),
        "fail_labels": fail_labels,
        "tests": tests,
        # ── 扩展记账键（ch6-ch11 同款） ──
        "dry_run": dry_run,
        "codex_skipped": dry_run,
        "infra_fail": infra_fail is not None,
        "workdir": str(work),
        "workdir_kept": bool(keep or infra_fail),
        "start": t0.isoformat(timespec="seconds"),
        "end": t1.isoformat(timespec="seconds"),
        "codex_exit": codex_exit,
        "codex_version": ver,
        "build_ok": build_ok,
        "levels": levels,
        "judge_collection_error": coll_err,
        "py_per_file": judge["py_per_file"],
        "vit_tests_total": judge["vit_tests_total"],
        "l1_exit": judge["l1_exit"],
        "l2_exit": judge["l2_exit"],
        "l4_exit": judge["l4_exit"],
        "expected_checks_backend": EXPECTED_CHECKS,
        "expected_checks_frontend": EXPECTED_FRONTEND_CHECKS,
    }
    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    receipt_path.write_text(
        json.dumps(receipt, ensure_ascii=False, indent=2), encoding="utf-8")

    if keep or infra_fail:
        print(f"[keep] run-{tag}: workdir kept at {work}")
    else:
        remove_workdir(work)
    print(f"[done] run-{tag}{' (dry-run)' if dry_run else ''}: "
          f"build={build_ok} structure={levels['structure_ok']} "
          f"behavior={levels['behavior_ok']} -> {category}")
    print(f"       pytest={judge['py_tests']}/{EXPECTED_CHECKS} "
          f"(fail={judge['py_failures']}) vitest={judge['vit_tests_passed']} "
          f"tsc_exit={judge['l1_exit']} fail_labels={len(fail_labels)} "
          f"evidence: {receipt_path}")
    return receipt


def main():
    ap = argparse.ArgumentParser(description="ch12 textrpg-loop closed-loop round runner")
    ap.add_argument("-n", "--rounds", type=int, default=1)
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--dry-run", action="store_true",
                    help="self-test mode: compose workdir + build/judge chain only, "
                         "codex is never invoked (no exec, no --version)")
    args = ap.parse_args()

    if args.dry_run:
        ver = "dry-run (codex not touched)"
    else:
        ver = codex_version()
    print(f"codex: {ver}  repo: {REPO}  temp base: {TEMP_BASE}")
    for i in range(1, args.rounds + 1):
        run_round(i, ver, args.dry_run, args.keep)


if __name__ == "__main__":
    main()
