"""工作流命令组。"""

import asyncio
import sys
from pathlib import Path

import click

# 添加项目根目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.engines import get_registry
from src.services.engine_service import EngineService
from src.db.session import get_session


class ExitCode:
    """CLI 退出码。"""
    SUCCESS = 0
    GENERAL_ERROR = 1
    INVALID_ARGUMENT = 2
    ENGINE_FAILURE = 3
    DATABASE_ERROR = 4
    AUTH_ERROR = 5


# 预定义工作流
PREDEFINED_WORKFLOWS = {
    "basic": {
        "name": "基础创作流程",
        "description": "从项目定位到章节生成的完整流程",
        "engines": [
            "engine.project-positioning",
            "engine.story-theme",
            "engine.world-rules",
            "engine.cultivation-system",
            "engine.golden-finger",
            "engine.artifacts",
            "engine.faction",
            "engine.timeline",
            "engine.volume-structure",
            "engine.character-state",
            "engine.foreshadowing",
        ],
    },
    "structure-only": {
        "name": "仅结构规划",
        "description": "只执行结构规划引擎",
        "engines": [
            "engine.timeline",
            "engine.volume-structure",
            "engine.character-state",
            "engine.foreshadowing",
            "engine.chapter-spec",
        ],
    },
    "full": {
        "name": "完整创作流程",
        "description": "包括所有 M01-M14 引擎",
        "engines": [
            "engine.project-positioning",
            "engine.story-theme",
            "engine.world-rules",
            "engine.cultivation-system",
            "engine.golden-finger",
            "engine.artifacts",
            "engine.faction",
            "engine.timeline",
            "engine.volume-structure",
            "engine.character-state",
            "engine.foreshadowing",
            "engine.chapter-spec",
            "engine.chapter-generation",
            "engine.quality-review",
        ],
    },
}


@click.group()
def workflow_cli():
    """工作流管理命令。"""
    pass


@workflow_cli.command("list")
def list_workflows():
    """列出所有可用的工作流。"""
    click.echo("\n=== 可用工作流 ===\n")

    for wf_id, wf_info in PREDEFINED_WORKFLOWS.items():
        click.echo(f"ID: {wf_id}")
        click.echo(f"  名称: {wf_info['name']}")
        click.echo(f"  描述: {wf_info['description']}")
        click.echo(f"  引擎数量: {len(wf_info['engines'])}")
        click.echo()

    return ExitCode.SUCCESS


@workflow_cli.command("info")
@click.argument("workflow_id")
def workflow_info(workflow_id: str):
    """显示工作流详细信息。"""
    if workflow_id not in PREDEFINED_WORKFLOWS:
        click.echo(f"错误: 未找到工作流 '{workflow_id}'", err=True)
        return ExitCode.INVALID_ARGUMENT

    wf_info = PREDEFINED_WORKFLOWS[workflow_id]

    click.echo(f"\n=== 工作流: {wf_info['name']} ===\n")
    click.echo(f"ID: {workflow_id}")
    click.echo(f"描述: {wf_info['description']}")
    click.echo(f"\n包含引擎:")
    for i, engine_id in enumerate(wf_info['engines'], 1):
        click.echo(f"  {i}. {engine_id}")
    click.echo()

    return ExitCode.SUCCESS


@workflow_cli.command("execute")
@click.option("--project-id", "-p", required=True, help="项目 ID")
@click.option("--workflow", "-w", default="basic", help="工作流 ID（默认: basic）")
@click.option("--dry-run", "-d", is_flag=True, help="干跑模式：显示将要执行的引擎")
@click.option("--stop-on-error", "-s", is_flag=True, help="遇到错误时停止")
def execute_workflow(
    project_id: str,
    workflow: str = "basic",
    dry_run: bool = False,
    stop_on_error: bool = False,
):
    """执行指定工作流。"""
    if workflow not in PREDEFINED_WORKFLOWS:
        click.echo(f"错误: 未找到工作流 '{workflow}'", err=True)
        return ExitCode.INVALID_ARGUMENT

    wf_info = PREDEFINED_WORKFLOWS[workflow]
    engines = wf_info['engines']

    click.echo(f"\n=== 工作流: {wf_info['name']} ===")
    click.echo(f"项目 ID: {project_id}")
    click.echo(f"引擎数量: {len(engines)}")
    click.echo()

    if dry_run:
        click.echo("=== 干跑模式（工作流） ===")
        click.echo(f"工作流: {wf_info['name']}")
        click.echo(f"引擎数量: {len(engines)}")

        # 执行批量干跑分析（需要异步）
        async def run_dry_run():
            try:
                from cli.utils.dry_run import perform_dry_run, format_dry_run_result

                click.echo("\n--- 引擎分析 ---\n")

                all_valid = True
                for i, engine_id in enumerate(engines, 1):
                    click.echo(f"[{i}/{len(engines)}] {engine_id}")
                    try:
                        result = await perform_dry_run(
                            engine_id,
                            project_id,
                            {},  # 工作流使用默认输入
                            {},  # 工作流使用默认模型配置
                        )
                        if not result.is_valid:
                            all_valid = False

                        # 简化显示
                        status = "✓" if result.is_valid else "✗"
                        click.echo(f"  状态: {status}")

                        if result.estimated_tokens:
                            click.echo(f"  Token: ~{result.estimated_tokens['total']:,}")

                        if result.estimated_cost:
                            click.echo(f"  成本: ¥{result.estimated_cost['estimated_cost']:.4f}")

                        if result.warnings:
                            click.echo(f"  警告: {len(result.warnings)} 条")

                        click.echo()

                    except Exception as e:
                        click.echo(f"  ✗ 分析失败: {e}\n")
                        all_valid = False

                click.echo("\n--- 汇总 ---")
                click.echo(f"引擎总数: {len(engines)}")

                # 估算总成本
                total_cost = 0
                total_tokens = 0
                for engine_id in engines:
                    try:
                        result = await perform_dry_run(engine_id, project_id, {}, {})
                        if result.estimated_cost:
                            total_cost += result.estimated_cost["estimated_cost"]
                        if result.estimated_tokens:
                            total_tokens += result.estimated_tokens["total"]
                    except Exception:
                        pass

                click.echo(f"预计总 Token: ~{total_tokens:,}")
                click.echo(f"预计总成本: ¥{total_cost:.4f}")
                click.echo(f"状态: {'✓ 全部通过' if all_valid else '✗ 存在问题'}")
                click.echo("\n提示: 移除 --dry-run 选项以实际执行工作流")

                return ExitCode.SUCCESS if all_valid else ExitCode.INVALID_ARGUMENT

            except Exception as e:
                click.echo(f"\n错误: 干跑分析失败 - {e}", err=True)
                return ExitCode.GENERAL_ERROR

        return asyncio.run(run_dry_run())

    async def run_workflow():
        try:
            async for db in get_session():
                service = EngineService(db)
                registry = get_registry()

                results = {
                    "success": [],
                    "failed": [],
                    "skipped": [],
                }

                for i, engine_id in enumerate(engines, 1):
                    click.echo(f"\n[{i}/{len(engines)}] 执行: {engine_id}")

                    if not registry.exists(engine_id):
                        click.echo(f"  ✗ 引擎不存在，跳过", err=True)
                        results["skipped"].append(engine_id)
                        if stop_on_error:
                            return ExitCode.ENGINE_FAILURE
                        continue

                    if not registry.validate_dependencies(engine_id):
                        deps = registry.get_dependencies(engine_id)
                        missing = [d for d in deps if not registry.exists(d)]
                        click.echo(f"  ✗ 缺少依赖: {', '.join(missing)}，跳过", err=True)
                        results["skipped"].append(engine_id)
                        if stop_on_error:
                            return ExitCode.ENGINE_FAILURE
                        continue

                    try:
                        task_id = await service.execute(
                            project_id,
                            engine_id,
                            {"input": {}, "model_config": {}}
                        )
                        click.echo(f"  ✓ 任务已提交: {task_id}")
                        results["success"].append(engine_id)

                        from datetime import datetime, timedelta
                        start_time = datetime.now()
                        timeout = timedelta(minutes=30)

                        while datetime.now() - start_time < timeout:
                            trace = await service.get_trace_by_task_id(task_id)
                            if trace and trace.status in ["success", "error", "canceled"]:
                                break
                            await asyncio.sleep(1)

                        if trace and trace.status == "success":
                            click.echo(f"  ✓ 执行完成")
                        else:
                            err_msg = trace.error_message if trace else "Unknown error"
                            click.echo(f"  ✗ 执行失败: {err_msg}", err=True)
                            results["failed"].append(engine_id)
                            if stop_on_error:
                                return ExitCode.ENGINE_FAILURE

                    except Exception as e:
                        click.echo(f"  ✗ 错误: {e}", err=True)
                        results["failed"].append(engine_id)
                        if stop_on_error:
                            return ExitCode.ENGINE_FAILURE

                click.echo(f"\n=== 执行汇总 ===")
                click.echo(f"成功: {len(results['success'])}")
                click.echo(f"失败: {len(results['failed'])}")
                click.echo(f"跳过: {len(results['skipped'])}")

                if results['failed']:
                    click.echo(f"\n失败的引擎:")
                    for engine_id in results['failed']:
                        click.echo(f"  - {engine_id}")
                    return ExitCode.ENGINE_FAILURE

                return ExitCode.SUCCESS

        except Exception as e:
            click.echo(f"\n错误: {e}", err=True)
            return ExitCode.DATABASE_ERROR

    return asyncio.run(run_workflow())
