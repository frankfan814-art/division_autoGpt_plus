"""项目管理命令组。"""

import asyncio
import sys
from pathlib import Path

import click
from sqlalchemy import select, func

# 添加项目根目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.db.session import get_session
from src.models.project import Project
from src.models.chapter import Chapter
from src.services.engine_service import EngineService


class ExitCode:
    """CLI 退出码。"""
    SUCCESS = 0
    GENERAL_ERROR = 1
    INVALID_ARGUMENT = 2
    ENGINE_FAILURE = 3
    DATABASE_ERROR = 4
    AUTH_ERROR = 5


@click.group()
def projects_cli():
    """项目管理命令。"""
    pass


@projects_cli.command()
@click.argument("project_id", required=False)
@click.option("--task-id", help="任务 ID（可选）")
def status(project_id: str | None = None, task_id: str | None = None):
    """显示系统或项目状态。"""
    async def show_status():
        try:
            async for db in get_session():
                if task_id:
                    service = EngineService(db)
                    trace = await service.get_trace_by_task_id(task_id)
                    if not trace:
                        click.echo(f"✗ 任务不存在: {task_id}", err=True)
                        return ExitCode.INVALID_ARGUMENT

                    click.echo(f"\n=== 任务状态 ===\n")
                    click.echo(f"Task ID: {trace.task_id}")
                    click.echo(f"Engine ID: {trace.engine_id}")
                    click.echo(f"状态: {trace.status}")
                    click.echo(f"创建时间: {trace.created_at}")
                    if trace.duration_ms is not None:
                        click.echo(f"耗时: {trace.duration_ms} ms")
                    return ExitCode.SUCCESS

                if project_id:
                    result = await db.execute(
                        select(Project).where(Project.id == project_id)
                    )
                    project = result.scalar_one_or_none()

                    if not project:
                        click.echo(f"✗ 项目不存在: {project_id}", err=True)
                        return ExitCode.INVALID_ARGUMENT

                    click.echo(f"\n=== 项目状态: {project.name} ===\n")
                    click.echo(f"ID: {project.id}")
                    click.echo(f"类型: {project.genre}")
                    click.echo(f"状态: {project.status}")
                    click.echo(f"目标章节: {project.target_chapters}")
                    click.echo(f"已完成章节: {project.actual_chapters}")
                    click.echo(f"完成进度: {project.completion_percentage:.1f}%")

                    if project.engine_status:
                        click.echo("\n引擎状态:")
                        for engine_id, engine_state in project.engine_status.items():
                            status_icon = "✓" if engine_state.get("status") == "completed" else "○"
                            click.echo(f"  {status_icon} {engine_id}: {engine_state.get('status', 'unknown')}")

                    chapter_result = await db.execute(
                        select(func.count(Chapter.id)).where(
                            Chapter.project_id == project_id,
                            Chapter.deleted_at.is_(None)
                        )
                    )
                    chapter_count = chapter_result.scalar_one() or 0
                    click.echo(f"\n章节数: {chapter_count}")

                    return ExitCode.SUCCESS

            return ExitCode.SUCCESS

        except Exception as e:
            click.echo(f"错误: {e}", err=True)
            return ExitCode.DATABASE_ERROR

    return asyncio.run(show_status())


@projects_cli.command()
@click.argument("project_id")
@click.option("--format", "-f", type=click.Choice(["json", "markdown", "txt"]), default="txt", help="导出格式")
@click.option("--output", "-o", help="输出文件路径")
def export(project_id: str, format: str = "txt", output: str | None = None):
    """导出项目数据。"""
    async def do_export():
        try:
            async for db in get_session():
                result = await db.execute(
                    select(Project).where(Project.id == project_id)
                )
                project = result.scalar_one_or_none()

                if not project:
                    click.echo(f"✗ 项目不存在: {project_id}", err=True)
                    return ExitCode.INVALID_ARGUMENT

                chapters_result = await db.execute(
                    select(Chapter)
                    .where(Chapter.project_id == project_id)
                    .where(Chapter.deleted_at.is_(None))
                    .order_by(Chapter.chapter_number)
                )
                chapters = chapters_result.scalars().all()

                if format == "json":
                    data = {
                        "project": {
                            "id": project.id,
                            "name": project.name,
                            "description": project.description,
                            "genre": project.genre,
                        },
                        "chapters": [
                            {
                                "chapter_number": ch.chapter_number,
                                "title": ch.title,
                                "content": ch.content,
                            }
                            for ch in chapters
                        ]
                    }
                    output_data = json.dumps(data, indent=2, ensure_ascii=False)
                elif format == "markdown":
                    lines = [
                        f"# {project.name}",
                        f"",
                        f"**类型**: {project.genre}",
                        f"",
                        f"## 章节",
                        f"",
                    ]
                    for ch in chapters:
                        lines.extend([
                            f"### {ch.title}",
                            f"",
                            ch.content or "（内容为空）",
                            f"",
                        ])
                    output_data = "\n".join(lines)
                else:
                    lines = [
                        f"项目: {project.name}",
                        f"类型: {project.genre}",
                        f"",
                        f"{'='*50}",
                        f"",
                    ]
                    for ch in chapters:
                        lines.extend([
                            f"第{ch.chapter_number}章: {ch.title}",
                            f"{'-'*30}",
                            ch.content or "（内容为空）",
                            f"",
                        ])
                    output_data = "\n".join(lines)

                if output:
                    with open(output, 'w', encoding='utf-8') as f:
                        f.write(output_data)
                    click.echo(f"✓ 已导出到: {output}")
                else:
                    click.echo(output_data)

                return ExitCode.SUCCESS

        except Exception as e:
            click.echo(f"错误: {e}", err=True)
            return ExitCode.DATABASE_ERROR

    return asyncio.run(do_export())


@projects_cli.command()
@click.argument("project_id")
def metrics(project_id: str):
    """显示项目统计指标。"""
    async def show_metrics():
        try:
            async for db in get_session():
                result = await db.execute(
                    select(Project).where(Project.id == project_id)
                )
                project = result.scalar_one_or_none()

                if not project:
                    click.echo(f"✗ 项目不存在: {project_id}", err=True)
                    return ExitCode.INVALID_ARGUMENT

                chapter_result = await db.execute(
                    select(func.count(Chapter.id)).where(
                        Chapter.project_id == project_id,
                        Chapter.deleted_at.is_(None)
                    )
                )
                chapter_count = chapter_result.scalar_one() or 0

                word_result = await db.execute(
                    select(func.sum(Chapter.word_count)).where(
                        Chapter.project_id == project_id,
                        Chapter.deleted_at.is_(None)
                    )
                )
                total_words = word_result.scalar_one() or 0

                click.echo(f"\n=== 项目指标: {project.name} ===\n")
                click.echo(f"目标章节: {project.target_chapters}")
                click.echo(f"已完成: {chapter_count} ({chapter_count/project.target_chapters*100:.1f}%)")
                click.echo(f"已完成字数: {total_words:,}")
                click.echo(f"平均字数/章: {total_words/chapter_count if chapter_count > 0 else 0:,.0f}")
                click.echo()

                return ExitCode.SUCCESS

        except Exception as e:
            click.echo(f"错误: {e}", err=True)
            return ExitCode.DATABASE_ERROR

    return asyncio.run(show_metrics())
