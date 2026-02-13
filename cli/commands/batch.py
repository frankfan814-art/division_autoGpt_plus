"""批量执行命令组。"""

import asyncio
import sys
from datetime import datetime, timedelta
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


@click.group()
def batch_cli():
    """批量执行命令。"""
    pass


@batch_cli.command("run")
@click.option("--project-id", "-p", required=True, help="项目 ID")
@click.option("--engines", "-e", required=True, help="逗号分隔的引擎 ID 列表")
@click.option("--dry-run", "-d", is_flag=True, help="干跑模式")
@click.option("--parallel", is_flag=True, help="并行执行")
def batch_run(
    project_id: str,
    engines: str,
    dry_run: bool = False,
    parallel: bool = False,
):
    """批量执行多个引擎。"""
    engine_list = [e.strip() for e in engines.split(",")]

    click.echo(f"\n=== 批量执行 ===")
    click.echo(f"项目 ID: {project_id}")
    click.echo(f"引擎数量: {len(engine_list)}")
    click.echo(f"执行模式: {'并行' if parallel else '串行'}")

    if dry_run:
        click.echo("\n=== 干跑模式（批量） ===")

        async def run_batch_dry_run():
            try:
                from cli.utils.dry_run import perform_dry_run

                click.echo("\n--- 引擎分析 ---\n")

                all_valid = True
                total_cost = 0
                total_tokens = 0

                for i, engine_id in enumerate(engine_list, 1):
                    click.echo(f"[{i}/{len(engine_list)}] {engine_id}")
                    try:
                        result = await perform_dry_run(
                            engine_id,
                            project_id,
                            {},
                            {},
                        )
                        if not result.is_valid:
                            all_valid = False

                        status = "✓" if result.is_valid else "✗"
                        click.echo(f"  状态: {status}")

                        if result.estimated_tokens:
                            click.echo(f"  Token: ~{result.estimated_tokens['total']:,}")
                            total_tokens += result.estimated_tokens['total']

                        if result.estimated_cost:
                            click.echo(f"  成本: ¥{result.estimated_cost['estimated_cost']:.4f}")
                            total_cost += result.estimated_cost['estimated_cost']

                        if result.warnings:
                            click.echo(f"  警告: {len(result.warnings)} 条")

                        click.echo()

                    except Exception as e:
                        click.echo(f"  ✗ 分析失败: {e}\n")
                        all_valid = False

                click.echo("--- 汇总 ---")
                click.echo(f"引擎总数: {len(engine_list)}")
                click.echo(f"执行模式: {'并行' if parallel else '串行'}")
                click.echo(f"预计总 Token: ~{total_tokens:,}")
                click.echo(f"预计总成本: ¥{total_cost:.4f}")
                click.echo(f"状态: {'✓ 全部通过' if all_valid else '✗ 存在问题'}")
                click.echo("\n提示: 移除 --dry-run 选项以实际执行")

                return ExitCode.SUCCESS if all_valid else ExitCode.INVALID_ARGUMENT

            except Exception as e:
                click.echo(f"\n错误: 干跑分析失败 - {e}", err=True)
                return ExitCode.GENERAL_ERROR

        return asyncio.run(run_batch_dry_run())

    async def run_batch():
        try:
            async for db in get_session():
                service = EngineService(db)
                registry = get_registry()

                results = {
                    "success": [],
                    "failed": [],
                }

                async def execute_single(engine_id: str) -> tuple[str, bool]:
                    if not registry.exists(engine_id):
                        click.echo(f"✗ {engine_id}: 引擎不存在", err=True)
                        return (engine_id, False)

                    try:
                        task_id = await service.execute(
                            project_id,
                            engine_id,
                            {"input": {}, "model_config": {}}
                        )

                        start_time = datetime.now()
                        timeout = timedelta(minutes=30)

                        while datetime.now() - start_time < timeout:
                            trace = await service.get_trace_by_task_id(task_id)
                            if trace and trace.status in ["success", "error", "canceled"]:
                                break
                            await asyncio.sleep(1)

                        if trace and trace.status == "success":
                            click.echo(f"✓ {engine_id}: 完成")
                            return (engine_id, True)
                        else:
                            err_msg = trace.error_message if trace else "Failed"
                            click.echo(f"✗ {engine_id}: {err_msg}", err=True)
                            return (engine_id, False)

                    except Exception as e:
                        click.echo(f"✗ {engine_id}: {e}", err=True)
                        return (engine_id, False)

                if parallel:
                    tasks = [execute_single(eid) for eid in engine_list]
                    execution_results = await asyncio.gather(*tasks)

                    for engine_id, success in execution_results:
                        if success:
                            results["success"].append(engine_id)
                        else:
                            results["failed"].append(engine_id)
                else:
                    for i, engine_id in enumerate(engine_list, 1):
                        click.echo(f"[{i}/{len(engine_list)}] {engine_id}")
                        engine_id, success = await execute_single(engine_id)
                        if success:
                            results["success"].append(engine_id)
                        else:
                            results["failed"].append(engine_id)

                click.echo(f"\n=== 执行汇总 ===")
                click.echo(f"成功: {len(results['success'])}")
                click.echo(f"失败: {len(results['failed'])}")

                if results['failed']:
                    return ExitCode.ENGINE_FAILURE
                return ExitCode.SUCCESS

        except Exception as e:
            click.echo(f"\n错误: {e}", err=True)
            return ExitCode.DATABASE_ERROR

    return asyncio.run(run_batch())


@batch_cli.command("chapters")
@click.option("--project-id", "-p", required=True, help="项目 ID")
@click.option("--chapters", "-c", required=True, help="章节范围，如 1-10 或 1,3,5")
@click.option("--include-quality", is_flag=True, help="包含质量审核")
def batch_chapters(
    project_id: str,
    chapters: str,
    include_quality: bool = False,
):
    """批量生成多个章节。"""
    chapter_numbers = []
    if "-" in chapters:
        start, end = chapters.split("-")
        chapter_numbers = list(range(int(start), int(end) + 1))
    else:
        chapter_numbers = [int(c.strip()) for c in chapters.split(",")]

    click.echo(f"\n=== 批量生成章节 ===")
    click.echo(f"项目 ID: {project_id}")
    click.echo(f"章节: {chapter_numbers}")
    click.echo(f"包含质量审核: {'是' if include_quality else '否'}")

    async def run_batch_chapters():
        try:
            async for db in get_session():
                service = EngineService(db)

                results = {
                    "success": [],
                    "failed": [],
                }

                for chapter_num in chapter_numbers:
                    click.echo(f"\n--- 生成章节 {chapter_num} ---")

                    try:
                        task_id = await service.execute(
                            project_id,
                            "engine.chapter-generation",
                            {"input": {"chapter_number": chapter_num}, "model_config": {}}
                        )

                        start_time = datetime.now()
                        timeout = timedelta(minutes=30)

                        while datetime.now() - start_time < timeout:
                            trace = await service.get_trace_by_task_id(task_id)
                            if trace and trace.status in ["success", "error", "canceled"]:
                                break
                            await asyncio.sleep(1)

                        if trace and trace.status == "success":
                            click.echo(f"✓ 章节 {chapter_num} 生成完成")
                            results["success"].append(chapter_num)

                            if include_quality:
                                click.echo(f"  执行质量审核...")
                                quality_task_id = await service.execute(
                                    project_id,
                                    "engine.quality-review",
                                    {"input": {"chapter_number": chapter_num}, "model_config": {}}
                                )

                                while datetime.now() - start_time < timeout:
                                    quality_trace = await service.get_trace_by_task_id(quality_task_id)
                                    if quality_trace and quality_trace.status in ["success", "error", "canceled"]:
                                        break
                                    await asyncio.sleep(1)

                                if quality_trace and quality_trace.status == "success":
                                    click.echo(f"  ✓ 质量审核完成")
                                else:
                                    click.echo(f"  ✗ 质量审核失败", err=True)

                        else:
                            click.echo(f"✗ 章节 {chapter_num} 生成失败", err=True)
                            results["failed"].append(chapter_num)

                    except Exception as e:
                        click.echo(f"✗ 章节 {chapter_num} 错误: {e}", err=True)
                        results["failed"].append(chapter_num)

                click.echo(f"\n=== 执行汇总 ===")
                click.echo(f"成功: {len(results['success'])}")
                click.echo(f"失败: {len(results['failed'])}")

                if results['failed']:
                    return ExitCode.ENGINE_FAILURE
                return ExitCode.SUCCESS

        except Exception as e:
            click.echo(f"\n错误: {e}", err=True)
            return ExitCode.DATABASE_ERROR

    return asyncio.run(run_batch_chapters())
