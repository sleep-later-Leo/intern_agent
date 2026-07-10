#!/usr/bin/env python3
"""
测试执行与报告生成器
负责：执行 pytest → 解析输出 → 输出结构化 JSON 报告
用法：python scripts/test_runner.py tests/test_xxx.py
      python scripts/test_runner.py tests/            # 跑整个目录
"""
import subprocess
import sys
import json
import re
from pathlib import Path


def run_pytest(target: str) -> dict:
    """
    执行 pytest 并返回结构化结果
    """
    # 确保从项目根目录执行（config/tools.yaml 的相对路径依赖）
    project_root = Path(__file__).resolve().parent.parent

    cmd = [
        sys.executable, "-m", "pytest",
        target,
        "-v",                      # 详细输出（每个测试一行）
        "--tb=short",              # 简短回溯
        "--no-header",             # 不显示 pytest 版本头
        "-p", "no:warnings",       # 减少干扰输出
    ]

    try:
        result = subprocess.run(
            cmd,
            cwd=str(project_root),
            capture_output=True,
            text=True,
            timeout=120,           # 单次测试最长 2 分钟
        )
    except subprocess.TimeoutExpired:
        return {
            "status": "error",
            "error": "测试执行超时（超过 120 秒）",
            "total": 0, "passed": 0, "failed": 0, "skipped": 0,
            "details": []
        }
    except FileNotFoundError:
        return {
            "status": "error",
            "error": "pytest 未安装，请执行: pip install pytest pytest-asyncio",
            "total": 0, "passed": 0, "failed": 0, "skipped": 0,
            "details": []
        }

    stdout = result.stdout
    stderr = result.stderr

    # 解析 pytest 输出
    parsed = _parse_pytest_output(stdout)

    # 如果 pytest 本身崩溃（非测试失败），附上 stderr
    if result.returncode != 0 and parsed["total"] == 0 and stderr.strip():
        parsed["error"] = stderr.strip()[:500]

    parsed["exit_code"] = result.returncode
    parsed["status"] = "ok"

    return parsed


def _parse_pytest_output(stdout: str) -> dict:
    """从 pytest -v 输出中提取测试统计信息"""
    details = []
    passed = 0
    failed = 0
    skipped = 0

    # 匹配每行测试结果：PASSED / FAILED / SKIPPED
    # 格式：tests/test_xxx.py::TestClass::test_name PASSED [XX%]
    test_line = re.compile(
        r'^(?P<file>[^\s]+)::(?P<name>[^\s]+)\s+(?P<result>PASSED|FAILED|SKIPPED|ERROR|XFAIL|XPASS)'
    )

    for line in stdout.split("\n"):
        match = test_line.match(line.strip())
        if match:
            result_type = match.group("result")
            test_name = match.group("name")
            if result_type == "PASSED":
                passed += 1
                details.append({"name": test_name, "result": "PASSED"})
            elif result_type == "FAILED":
                failed += 1
                details.append({"name": test_name, "result": "FAILED"})
            elif result_type in ("SKIPPED", "XFAIL", "XPASS"):
                skipped += 1
                details.append({"name": test_name, "result": result_type})

    # 解析失败详情：每个 FAILURES 段落下的断言信息
    # 在 FAILED 测试后紧跟的 "AssertionError" 或 "assert" 行
    failure_pattern = re.compile(
        r'(?P<test>[^\s]+)\s+FAILED.*\n.*?\n.*?(?P<error>E\s+.+?)(?=\n|$)', re.MULTILINE
    )

    # 更简单的方式：找 "FAILED" 和紧随的 E   行
    current_failed = None
    for line in stdout.split("\n"):
        failed_match = re.match(r'^(.+?::.+?)\s+FAILED', line)
        if failed_match:
            current_failed = failed_match.group(1)
            continue
        if current_failed and line.startswith("E   "):
            for detail in details:
                if detail["name"] in current_failed and detail["result"] == "FAILED":
                    detail["error"] = line.strip()[4:]  # 去掉 "E   " 前缀
                    break
            current_failed = None

    # 提取汇总行
    total = passed + failed + skipped
    summary_match = re.search(r'(\d+)\s+passed', stdout)
    if summary_match:
        # 尝试从末尾汇总行重新取值（更可靠）
        final = {}
        for key in ["passed", "failed", "skipped"]:
            m = re.search(rf'(\d+)\s+{key}', stdout)
            if m:
                final[key] = int(m.group(1))
        if final:
            passed = final.get("passed", passed)
            failed = final.get("failed", failed)
            skipped = final.get("skipped", skipped)
            total = passed + failed + skipped

    return {
        "total": total,
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "details": details,
    }


def main():
    if len(sys.argv) < 2:
        print(json.dumps({
            "status": "error",
            "error": "用法: python scripts/test_runner.py <测试文件或目录>",
        }, ensure_ascii=False, indent=2))
        sys.exit(1)

    target = sys.argv[1]
    report = run_pytest(target)

    # 添加通过率
    if report["total"] > 0:
        report["pass_rate"] = round(report["passed"] / report["total"] * 100, 1)
    else:
        report["pass_rate"] = 0.0

    print(json.dumps(report, ensure_ascii=False, indent=2))

    # 以退出码反映测试结果（给 CI 用）
    if report["failed"] > 0:
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
