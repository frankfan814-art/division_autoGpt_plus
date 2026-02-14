#!/usr/bin/env python3
"""
全量测试主运行器 - Agent Teams 模式

模拟多 Agent 协作进行全量测试:
- Database Agent: 数据库连接和迁移测试
- Backend Agent: 后端 API 测试
- Engine Agent: 引擎单元测试
- Frontend Agent: 前端构建和类型检查

使用方法:
    python tests/full_stack/run_full_test.py
    python tests/full_stack/run_full_test.py --skip-frontend
    python tests/full_stack/run_full_test.py --only database,backend
"""

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any


# ============================================================================
# 颜色输出类
# ============================================================================

class Colors:
    """终端颜色输出常量"""
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'


# ============================================================================
# 日志函数
# ============================================================================

def log(message: str, color: str = Colors.OKCYAN) -> None:
    """带颜色输出日志"""
    print(f"{color}{message}{Colors.ENDC}")


def log_step(step: str, color: str = Colors.OKBLUE) -> None:
    """输出步骤"""
    print(f"\n{color}{'='*60}{Colors.ENDC}")
    print(f"{color}  {step}{Colors.ENDC}")
    print(f"{color}{'='*60}{Colors.ENDC}\n")


def log_success(message: str) -> None:
    """输出成功信息（绿色）"""
    print(f"{Colors.OKGREEN}✓ {message}{Colors.ENDC}")


def log_error(message: str) -> None:
    """输出错误信息（红色）"""
    print(f"{Colors.FAIL}✗ {message}{Colors.ENDC}")


def log_warning(message: str) -> None:
    """输出警告信息（黄色）"""
    print(f"{Colors.WARNING}⚠ {message}{Colors.ENDC}")


def log_info(message: str) -> None:
    """输出信息（蓝色）"""
    print(f"{Colors.OKBLUE}ℹ {message}{Colors.ENDC}")


# ============================================================================
# 命令执行函数
# ============================================================================

def run_command(cmd: list[str], cwd: str | Path | None = None) -> tuple[int, str, str]:
    """
    运行命令并返回结果

    Args:
        cmd: 命令及参数列表
        cwd: 工作目录

    Returns:
        (returncode, stdout, stderr)
    """
    try:
        result = subprocess.run(
            cmd,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=300  # 5分钟超时
        )
        return result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return -1, "", "Command timed out after 300 seconds"
    except FileNotFoundError:
        return -1, "", f"Command not found: {cmd[0]}"
    except Exception as e:
        return -1, "", str(e)


# ============================================================================
# Docker 服务检查
# ============================================================================

def check_docker_services() -> bool:
    """
    检查 PostgreSQL 和 Redis 容器状态，如未运行则启动

    Returns:
        bool: 服务是否可用
    """
    log_step("阶段 0: 环境检查 (Team Leader)", Colors.HEADER)

    # 检查 Docker 是否可用
    returncode, _, _ = run_command(["docker", "--version"])
    if returncode != 0:
        log_warning("Docker 未安装或不可用，跳过容器检查")
        return True  # 可能使用本地服务

    # 检查 docker compose 是否可用
    returncode, _, _ = run_command(["docker", "compose", "version"])
    if returncode != 0:
        log_warning("Docker Compose 未安装或不可用")
        return False

    project_root = Path(__file__).parent.parent.parent
    compose_file = project_root / "docker-compose.yml"
    compose_file_alt = project_root / "docker-compose.yaml"

    if not compose_file.exists() and not compose_file_alt.exists():
        log_warning("未找到 docker-compose.yml 文件，跳过容器检查")
        return True

    # 需要检查的服务
    required_services = ["postgres", "redis"]
    all_running = True

    for service in required_services:
        returncode, stdout, stderr = run_command(
            ["docker", "compose", "ps", "-q", service],
            cwd=project_root
        )

        if returncode != 0 or not stdout.strip():
            log_info(f"服务 {service} 未运行，尝试启动...")
            all_running = False
        else:
            log_success(f"服务 {service} 已运行")

    if not all_running:
        log_info("启动 Docker 服务...")
        returncode, stdout, stderr = run_command(
            ["docker", "compose", "up", "-d", "postgres", "redis"],
            cwd=project_root
        )

        if returncode != 0:
            log_error(f"启动 Docker 服务失败: {stderr}")
            return False

        log_success("Docker 服务启动成功")

        # 等待服务就绪
        log_info("等待服务就绪...")
        import time
        time.sleep(5)

    return True


# ============================================================================
# Pytest 运行器
# ============================================================================

def run_pytest(
    test_file: str,
    extra_args: list[str] | None = None,
    cwd: str | Path | None = None
) -> dict[str, Any]:
    """
    运行 pytest 并返回结果字典

    Args:
        test_file: 测试文件路径
        extra_args: 额外的 pytest 参数
        cwd: 工作目录

    Returns:
        结果字典，包含:
        - success: 是否成功
        - returncode: 返回码
        - stdout: 标准输出
        - stderr: 标准错误
        - passed: 通过数量
        - failed: 失败数量
        - skipped: 跳过数量
        - errors: 错误数量
        - duration: 耗时（秒）
    """
    if cwd is None:
        cwd = Path(__file__).parent.parent.parent

    cmd = [
        sys.executable, "-m", "pytest",
        test_file,
        "-v",
        "--tb=short",
        "--no-header",
    ]

    if extra_args:
        cmd.extend(extra_args)

    start_time = datetime.now()
    returncode, stdout, stderr = run_command(cmd, cwd)
    end_time = datetime.now()
    duration = (end_time - start_time).total_seconds()

    # 解析测试结果
    passed = 0
    failed = 0
    skipped = 0
    errors = 0

    # 从输出中提取统计信息
    # 格式: "X passed, Y failed, Z skipped"
    summary_pattern = r'(\d+)\s+passed'
    failed_pattern = r'(\d+)\s+failed'
    skipped_pattern = r'(\d+)\s+skipped'
    error_pattern = r'(\d+)\s+error'

    passed_match = re.search(summary_pattern, stdout)
    failed_match = re.search(failed_pattern, stdout)
    skipped_match = re.search(skipped_pattern, stdout)
    error_match = re.search(error_pattern, stdout)

    if passed_match:
        passed = int(passed_match.group(1))
    if failed_match:
        failed = int(failed_match.group(1))
    if skipped_match:
        skipped = int(skipped_match.group(1))
    if error_match:
        errors = int(error_match.group(1))

    success = returncode == 0 and failed == 0 and errors == 0

    return {
        "success": success,
        "returncode": returncode,
        "stdout": stdout,
        "stderr": stderr,
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "errors": errors,
        "duration": duration,
    }


# ============================================================================
# 各 Agent 测试运行器
# ============================================================================

def run_database_tests() -> dict[str, Any]:
    """
    运行数据库测试 (Database Agent)

    Returns:
        测试结果字典
    """
    log_step("阶段 1: 数据库测试 (Database Agent)", Colors.OKBLUE)

    test_file = "tests/full_stack/test_01_database.py"
    result = run_pytest(test_file)

    if result["success"]:
        log_success(f"数据库测试通过 ({result['passed']} passed)")
    else:
        log_error(f"数据库测试失败 ({result['failed']} failed, {result['errors']} errors)")
        if result["stdout"]:
            print(result["stdout"][-2000:])  # 输出最后2000字符

    result["agent"] = "Database Agent"
    result["test_file"] = test_file
    return result


def run_backend_api_tests() -> dict[str, Any]:
    """
    运行后端 API 测试 (Backend Agent)

    Returns:
        测试结果字典
    """
    log_step("阶段 2: 后端 API 测试 (Backend Agent)", Colors.OKCYAN)

    test_file = "tests/full_stack/test_02_backend_api.py"
    result = run_pytest(test_file)

    if result["success"]:
        log_success(f"后端 API 测试通过 ({result['passed']} passed)")
    else:
        log_error(f"后端 API 测试失败 ({result['failed']} failed, {result['errors']} errors)")
        if result["stdout"]:
            print(result["stdout"][-2000:])  # 输出最后2000字符

    result["agent"] = "Backend Agent"
    result["test_file"] = test_file
    return result


def run_engine_tests() -> dict[str, Any]:
    """
    运行引擎测试 (Engine Agent)

    Returns:
        测试结果字典
    """
    log_step("阶段 3: 引擎测试 (Engine Agent)", Colors.WARNING)

    test_file = "tests/full_stack/test_03_engines.py"
    result = run_pytest(test_file)

    if result["success"]:
        log_success(f"引擎测试通过 ({result['passed']} passed)")
    else:
        log_error(f"引擎测试失败 ({result['failed']} failed, {result['errors']} errors)")
        if result["stdout"]:
            print(result["stdout"][-2000:])  # 输出最后2000字符

    result["agent"] = "Engine Agent"
    result["test_file"] = test_file
    return result


def run_frontend_tests() -> dict[str, Any]:
    """
    运行前端测试 (Frontend Agent)

    Returns:
        测试结果字典
    """
    log_step("阶段 4: 前端测试 (Frontend Agent)", Colors.HEADER)

    project_root = Path(__file__).parent.parent.parent
    frontend_dir = project_root / "frontend"
    result = {
        "agent": "Frontend Agent",
        "test_file": "frontend/",
        "success": True,
        "passed": 0,
        "failed": 0,
        "skipped": 0,
        "errors": 0,
        "duration": 0,
        "stdout": "",
        "stderr": "",
    }

    if not frontend_dir.exists():
        log_warning("前端目录不存在，跳过前端测试")
        result["skipped"] = 1
        return result

    # 检查 package.json 是否存在
    package_json = frontend_dir / "package.json"
    if not package_json.exists():
        log_warning("package.json 不存在，跳过前端测试")
        result["skipped"] = 1
        return result

    # 1. 类型检查
    log_info("运行 TypeScript 类型检查...")
    start_time = datetime.now()
    returncode, stdout, stderr = run_command(
        ["pnpm", "type-check"],
        cwd=frontend_dir
    )
    type_check_duration = (datetime.now() - start_time).total_seconds()

    if returncode == 0:
        log_success("TypeScript 类型检查通过")
        result["passed"] += 1
    else:
        # 如果命令不存在，尝试 npm
        if "not found" in stderr.lower() or returncode == -1:
            returncode, stdout, stderr = run_command(
                ["npm", "run", "type-check"],
                cwd=frontend_dir
            )
            if returncode == 0:
                log_success("TypeScript 类型检查通过")
                result["passed"] += 1
            else:
                log_error("TypeScript 类型检查失败")
                result["failed"] += 1
                result["stderr"] += stderr
        else:
            log_error("TypeScript 类型检查失败")
            result["failed"] += 1
            result["stderr"] += stderr

    result["duration"] += type_check_duration

    # 2. 代码检查 (Lint)
    log_info("运行 ESLint 检查...")
    start_time = datetime.now()
    returncode, stdout, stderr = run_command(
        ["pnpm", "lint"],
        cwd=frontend_dir
    )
    lint_duration = (datetime.now() - start_time).total_seconds()

    if returncode == 0:
        log_success("ESLint 检查通过")
        result["passed"] += 1
    else:
        # 如果命令不存在，尝试 npm
        if "not found" in stderr.lower() or returncode == -1:
            returncode, stdout, stderr = run_command(
                ["npm", "run", "lint"],
                cwd=frontend_dir
            )
            if returncode == 0:
                log_success("ESLint 检查通过")
                result["passed"] += 1
            else:
                log_warning("ESLint 检查有警告（不阻塞）")
                result["passed"] += 1  # Lint 警告不阻塞
        else:
            log_warning("ESLint 检查有警告（不阻塞）")
            result["passed"] += 1  # Lint 警告不阻塞

    result["duration"] += lint_duration

    # 3. 构建测试
    log_info("运行前端构建...")
    start_time = datetime.now()
    returncode, stdout, stderr = run_command(
        ["pnpm", "build"],
        cwd=frontend_dir
    )
    build_duration = (datetime.now() - start_time).total_seconds()

    if returncode == 0:
        log_success("前端构建成功")
        result["passed"] += 1
    else:
        # 如果 pnpm 不存在，尝试 npm
        if "not found" in stderr.lower() or returncode == -1:
            returncode, stdout, stderr = run_command(
                ["npm", "run", "build"],
                cwd=frontend_dir
            )
            if returncode == 0:
                log_success("前端构建成功")
                result["passed"] += 1
            else:
                log_error("前端构建失败")
                result["failed"] += 1
                result["stderr"] += stderr
        else:
            log_error("前端构建失败")
            result["failed"] += 1
            result["stderr"] += stderr

    result["duration"] += build_duration

    # 计算总成功状态
    result["success"] = result["failed"] == 0

    return result


# ============================================================================
# 报告生成器
# ============================================================================

def generate_report(results: list[dict[str, Any]]) -> str:
    """
    生成 JSON 测试报告到 reports/ 目录

    Args:
        results: 所有测试结果列表

    Returns:
        报告文件路径
    """
    reports_dir = Path(__file__).parent / "reports"
    reports_dir.mkdir(exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_file = reports_dir / f"test_report_{timestamp}.json"

    # 计算总体统计
    total_passed = sum(r.get("passed", 0) for r in results)
    total_failed = sum(r.get("failed", 0) for r in results)
    total_skipped = sum(r.get("skipped", 0) for r in results)
    total_errors = sum(r.get("errors", 0) for r in results)
    total_duration = sum(r.get("duration", 0) for r in results)
    overall_success = all(r.get("success", False) for r in results)

    report = {
        "timestamp": datetime.now().isoformat(),
        "overall_success": overall_success,
        "summary": {
            "total_passed": total_passed,
            "total_failed": total_failed,
            "total_skipped": total_skipped,
            "total_errors": total_errors,
            "total_duration_seconds": round(total_duration, 2),
        },
        "agents": results,
    }

    with open(report_file, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    return str(report_file)


# ============================================================================
# 主函数
# ============================================================================

def main() -> int:
    """
    主函数 - Team Leader 协调各 Agent 执行测试

    Returns:
        退出码 (0=成功, 1=失败)
    """
    parser = argparse.ArgumentParser(
        description="全量测试主运行器 - Agent Teams 模式"
    )
    parser.add_argument(
        "--skip-frontend",
        action="store_true",
        help="跳过前端测试"
    )
    parser.add_argument(
        "--only",
        type=str,
        help="只运行指定测试，逗号分隔 (database,backend,engine,frontend)"
    )
    parser.add_argument(
        "--no-docker",
        action="store_true",
        help="跳过 Docker 服务检查"
    )
    args = parser.parse_args()

    # 解析 --only 参数
    only_tests = None
    if args.only:
        only_tests = [t.strip().lower() for t in args.only.split(",")]

    log(f"\n{Colors.BOLD}{'='*60}{Colors.ENDC}", Colors.HEADER)
    log(f"{Colors.BOLD}  全量测试 - Agent Teams 模式{Colors.ENDC}", Colors.HEADER)
    log(f"{Colors.BOLD}  启动时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}{Colors.ENDC}", Colors.HEADER)
    log(f"{Colors.BOLD}{'='*60}{Colors.ENDC}\n", Colors.HEADER)

    results: list[dict[str, Any]] = []

    # 阶段 0: 环境检查
    if not args.no_docker:
        if not check_docker_services():
            log_error("环境检查失败，请确保 Docker 服务可用")
            return 1
    else:
        log_step("阶段 0: 环境检查 (已跳过)", Colors.HEADER)

    # 阶段 1: 数据库测试
    if only_tests is None or "database" in only_tests:
        results.append(run_database_tests())
    else:
        log_info("跳过数据库测试")

    # 阶段 2: 后端 API 测试
    if only_tests is None or "backend" in only_tests:
        results.append(run_backend_api_tests())
    else:
        log_info("跳过后端 API 测试")

    # 阶段 3: 引擎测试
    if only_tests is None or "engine" in only_tests:
        results.append(run_engine_tests())
    else:
        log_info("跳过引擎测试")

    # 阶段 4: 前端测试
    if args.skip_frontend:
        log_info("跳过前端测试 (--skip-frontend)")
    elif only_tests is None or "frontend" in only_tests:
        results.append(run_frontend_tests())
    else:
        log_info("跳过前端测试")

    # 生成报告
    log_step("生成测试报告", Colors.HEADER)
    report_file = generate_report(results)
    log_success(f"测试报告已生成: {report_file}")

    # 输出总结
    log_step("测试总结 (Team Leader)", Colors.BOLD)

    total_passed = sum(r.get("passed", 0) for r in results)
    total_failed = sum(r.get("failed", 0) for r in results)
    total_skipped = sum(r.get("skipped", 0) for r in results)
    total_errors = sum(r.get("errors", 0) for r in results)
    total_duration = sum(r.get("duration", 0) for r in results)
    overall_success = all(r.get("success", False) for r in results)

    print(f"\n{Colors.BOLD}总体统计:{Colors.ENDC}")
    print(f"  通过: {Colors.OKGREEN}{total_passed}{Colors.ENDC}")
    print(f"  失败: {Colors.FAIL}{total_failed}{Colors.ENDC}")
    print(f"  跳过: {Colors.WARNING}{total_skipped}{Colors.ENDC}")
    print(f"  错误: {Colors.FAIL}{total_errors}{Colors.ENDC}")
    print(f"  耗时: {total_duration:.2f} 秒")

    print(f"\n{Colors.BOLD}各 Agent 状态:{Colors.ENDC}")
    for r in results:
        agent = r.get("agent", "Unknown")
        success = r.get("success", False)
        status_color = Colors.OKGREEN if success else Colors.FAIL
        status_text = "✓ 通过" if success else "✗ 失败"
        print(f"  {agent}: {status_color}{status_text}{Colors.ENDC}")

    print(f"\n{Colors.BOLD}{'='*60}{Colors.ENDC}")
    if overall_success:
        log_success("所有测试通过!")
        print(f"{Colors.BOLD}{'='*60}{Colors.ENDC}\n")
        return 0
    else:
        log_error("部分测试失败!")
        print(f"{Colors.BOLD}{'='*60}{Colors.ENDC}\n")
        return 1


if __name__ == "__main__":
    sys.exit(main())
