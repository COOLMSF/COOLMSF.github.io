#!/usr/bin/env python3
"""Execute a bounded source test suite and persist the observed result, never a promise."""
import argparse
import datetime
import json
import platform
import re
import shlex
import subprocess
import sys
import uuid
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
REPO = Path.home() / "git" / "DeepZero"
SUMMARY = re.compile(r"(?:(?P<failed>\d+) failed, )?(?P<passed>\d+) passed, (?P<skipped>\d+) skipped, (?P<deselected>\d+) deselected, (?P<warnings>\d+) warnings in (?P<seconds>[\d.]+)s")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--python", type=Path, help="Python from the isolated test environment")
    parser.add_argument("--from-output", type=Path, help="Only parse a saved pytest output; do not rerun tests")
    args = parser.parse_args()
    if args.from_output:
        output = args.from_output.read_text(encoding="utf-8")
        completed = SimpleNamespace(stdout=output, returncode=1)
        command = ["cd ~/git/DeepZero && <venv>/bin/python -m pytest -q -m 'not ghidra' --basetemp <course>/.test-temp/<unique-id>"]
    else:
        if not args.python:
            parser.error("--python is required when running tests")
        temp_root = ROOT / ".test-temp"
        temp_root.mkdir(exist_ok=True)
        command = [str(args.python.absolute()), "-m", "pytest", "-q", "-m", "not ghidra", "--basetemp", str(temp_root / uuid.uuid4().hex)]
        completed = subprocess.run(command, cwd=REPO, text=True, stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, timeout=600, check=False)
    (ROOT / "data/pytest-output.txt").write_text(completed.stdout, encoding="utf-8")
    match = SUMMARY.search(completed.stdout)
    if not match or " error" in completed.stdout[-2000:] or "ERROR at setup" in completed.stdout:
        print(completed.stdout[-12000:])
        raise SystemExit("测试有错误或无法提取汇总；原始输出已保留，但不会改写课程测试结论。")
    numbers = {key: int(value or 0) for key, value in match.groupdict().items() if key != "seconds"}
    failures = re.findall(r"^FAILED ([^\s]+)(?: - (.+))?$", completed.stdout, re.MULTILINE)
    failures = [f"{test}：{reason or '断言失败，详见原始输出'}" for test, reason in failures]
    if numbers["failed"] != len(failures):
        print(completed.stdout[-12000:])
        raise SystemExit("失败计数与失败明细不一致；不写入测试结果。")
    failure_notes = []
    if any("recycled_pid" in f for f in failures):
        failure_notes.append("macOS 的 /proc/<pid>/stat 不可用，启动令牌为空时不能可靠识别 PID 复用。")
    if any("validate_and_process_resolve_the_same_path" in f for f in failures):
        failure_notes.append("Semgrep 规则路径断言暴露 /git 与 /Git 的大小写字符串差异；发生在本机大小写不敏感文件系统的课程临时目录，需另行评估路径规范化，不能直接推断规则未加载。")
    report = {
        "status": "failed" if completed.returncode else "passed",
        "detail": f"本次独立临时目录记录：{numbers['passed']} 通过、{numbers['failed']} 失败、{numbers['skipped']} 跳过、{numbers['deselected']} 排除。首次为 559 通过、4 失败、11 跳过；第二次为 561 通过、1 失败、11 跳过、1 排除。",
        "scope": f"{platform.system()} {platform.release()} / Python {platform.python_version()}；隔离虚拟环境；从仓库根目录运行，排除显式 ghidra 标记测试。不是生产或跨平台全量验证。",
        "command": command[0] if args.from_output else "cd ~/git/DeepZero && <venv>/bin/python " + shlex.join(command[1:]),
        "failures": failures or ["没有失败项；仍需遵守本报告列出的未验证范围。"],
        "failureNotes": failure_notes,
        "counts": numbers,
        "seconds": float(match.group("seconds")),
        "returncode": completed.returncode,
        "recordedAt": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "firstRun": {"passed": 559, "failed": 4, "skipped": 11, "seconds": 431.30,
                     "detail": "两项相对路径测试从错误工作目录启动；一项 Ghidra 集成测试缺 GHIDRA_INSTALL_DIR；一项 macOS PID 复用测试失败。"},
        "secondRun": {"passed": 561, "failed": 1, "skipped": 11, "deselected": 1, "seconds": 430.19,
                      "detail": "从仓库根目录排除 Ghidra 后，仅剩 macOS PID 复用失败。"},
        "unverified": ["真实 Ghidra/JDK 端到端反编译", "真实驱动可利用性与模型分诊准确率", "Windows、Linux 与其他环境的完整兼容性"],
        "outputTail": completed.stdout[-12000:],
    }
    out = ROOT / "data" / "test-run.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(completed.stdout[-5000:])
    print(json.dumps({key: report[key] for key in ["status", "counts", "seconds", "returncode"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
