"""引擎执行命令组。"""

import asyncio
import sys
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import UUID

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
def engines_cli():
    """引擎执行命令。"""
    pass


@engines_cli.command()
@click.argument("engine_id")
@click.option("--project-id", "-p", required=True, help="项目 ID")
@click.option("--input", "-i", help="输入数据（JSON 格式或文件路径）")
@click.option("--input-file", "-f", type=click.Path(exists=True), help="输入数据文件路径")
@click.option("--model", "-m", help="覆盖使用的模型")
@click.option("--temperature", "-t", type=float, help="覆盖温度参数")
@click.option("--wait", "-w", is_flag=True, help="等待执行完成")
@click.option("--dry-run", "-d", is_flag=True, help="干跑模式：验证但不实际执行")
def run(
    engine_id: str,
    project_id: str,
    input: str | None = None,
    input_file: str | None = None,
    model: str | None = None,
    temperature: float | None = None,
    wait: bool = False,
    dry_run: bool = False,
):
    """运行指定引擎。

    干跑模式下会验证引擎依赖和输入数据，但不会实际执行 LLM 调用。
    """
    registry = get_registry()

    # 验证引擎存在
    if not registry.exists(engine_id):
        click.echo(f"错误: 未找到引擎 '{engine_id}'", err=True)
        return ExitCode.INVALID_ARGUMENT

    # 获取引擎元数据
    metadata = registry.get_metadata(engine_id)
    click.echo(f"\n=== 引擎信息 ===")
    click.echo(f"ID: {engine_id}")
    click.echo(f"名称: {metadata['engine_name']}")
    click.echo(f"版本: {metadata['engine_version']}")
    click.echo(f"描述: {metadata['engine_description']}")

    # 检查依赖
    deps = registry.get_dependencies(engine_id)
    if deps:
        click.echo(f"\n依赖引擎: {', '.join(deps)}")
        missing = [d for d in deps if not registry.exists(d)]
        if missing:
            click.echo(f"错误: 缺少依赖引擎: {', '.join(missing)}", err=True)
            return ExitCode.ENGINE_FAILURE
        else:
            click.echo("✓ 所有依赖已满足")
    else:
        click.echo("\n依赖: 无")

    # 解析输入数据
    input_data = {}
    if input_file:
        try:
            with open(input_file, 'r', encoding='utf-8') as f:
                input_data = json.load(f)
            click.echo(f"\n输入文件: {input_file}")
        except Exception as e:
            click.echo(f"错误: 读取输入文件失败: {e}", err=True)
            return ExitCode.INVALID_ARGUMENT
    elif input:
        try:
            input_data = json.loads(input)
            click.echo(f"\n输入数据: {json.dumps(input_data, indent=2, ensure_ascii=False)}")
        except json.JSONDecodeError:
            try:
                with open(input, 'r', encoding='utf-8') as f:
                    input_data = json.load(f)
                click.echo(f"\n输入文件: {input}")
            except Exception:
                click.echo(f"错误: 输入数据必须是有效的 JSON 格式或文件路径", err=True)
                return ExitCode.INVALID_ARGUMENT

    # 构建模型配置
    model_config = {}
    if model:
        model_config["model"] = model
        click.echo(f"\n模型: {model}")
    else:
        click.echo(f"\n模型: {metadata.get('default_model', 'N/A')}")

    if temperature is not None:
        model_config["temperature"] = temperature
        click.echo(f"温度: {temperature}")
    else:
        click.echo(f"温度: {metadata.get('default_temperature', 0.7)}")

    # 干跑模式（增强版）
    if dry_run:
        click.echo("\n=== 干跑模式（增强版）===")
        try:
            from cli.utils.dry_run import perform_dry_run, format_dry_run_result

            # 执行干跑分析
            result = await perform_dry_run(
                engine_id,
                project_id,
                input_data,
                model_config,
            )

            # 显示格式化结果
            click.echo(format_dry_run_result(result))

            return ExitCode.SUCCESS if result.is_valid else ExitCode.INVALID_ARGUMENT

        except Exception as e:
            click.echo(f"\n错误: 干跑分析失败 - {e}", err=True)
            return ExitCode.GENERAL_ERROR

    # 执行引擎
    async def execute():
        try:
            async for db in get_session():
                service = EngineService(db)
                click.echo("\n=== 执行中 ===")
                task_id = await service.execute(
                    project_id,
                    engine_id,
                    {"input": input_data, "model_config": model_config}
                )
                click.echo(f"✓ 任务已提交: {task_id}")

                if wait:
                    click.echo("等待执行完成...")
                    start_time = datetime.now()
                    timeout = timedelta(minutes=30)

                    while datetime.now() - start_time < timeout:
                        trace = await service.get_trace_by_task_id(task_id)
                        if trace and trace.status in ["success", "error", "canceled"]:
                            break
                        await asyncio.sleep(2)

                    trace = await service.get_trace_by_task_id(task_id)
                    if trace and trace.status == "success":
                        click.echo(f"\n✓ 执行完成")
                        output = trace.output_data or {}
                        if output:
                            click.echo(f"\n输出:\n{json.dumps(output, indent=2, ensure_ascii=False)}")
                        return ExitCode.SUCCESS
                    else:
                        error_msg = trace.error_message if trace else "Unknown error"
                        click.echo(f"\n✗ 执行失败: {error_msg}", err=True)
                        return ExitCode.ENGINE_FAILURE
                else:
                    click.echo("提示: 使用 --wait 等待执行完成")
                    return ExitCode.SUCCESS

        except Exception as e:
            click.echo(f"\n错误: {e}", err=True)
            return ExitCode.DATABASE_ERROR

    return asyncio.run(execute())


@engines_cli.command()
@click.argument("project_id", required=False)
@click.option("--task-id", help="任务 ID（可选）")
@click.option("--engine", "-e", help="过滤特定引擎")
@click.option("--limit", "-l", default=20, help="返回数量限制")
@click.option("--output", "-o", type=click.Path(), help="输出到文件")
def logs(
    project_id: str | None = None,
    task_id: str | None = None,
    engine: str | None = None,
    limit: int = 20,
    output: str | None = None
):
    """查看执行日志。"""
    async def get_logs():
        try:
            async for db in get_session():
                service = EngineService(db)
                if task_id:
                    trace = await service.get_trace_by_task_id(task_id)
                    traces = [trace] if trace else []
                else:
                    if not project_id:
                        click.echo("错误: 必须提供 project_id 或 task_id", err=True)
                        return ExitCode.INVALID_ARGUMENT
                    traces = await service.list_traces(project_id, engine, limit)

                log_lines = []
                title = f"任务: {task_id}" if task_id else f"项目: {project_id}"
                log_lines.append(f"=== 执行日志 - {title} ===\n")

                for trace in traces:
                    if trace is None:
                        continue
                    status_icon = "✓" if trace.status == "success" else "✗"
                    log_lines.append(
                        f"{status_icon} [{trace.created_at}] {trace.engine_id}: {trace.status}"
                    )
                    if trace.error_message:
                        log_lines.append(f"  错误: {trace.error_message}")

                log_output = "\n".join(log_lines)

                if output:
                    with open(output, 'w', encoding='utf-8') as f:
                        f.write(log_output)
                    click.echo(f"日志已保存到: {output}")
                else:
                    click.echo(log_output)

                return ExitCode.SUCCESS

        except Exception as e:
            click.echo(f"错误: {e}", err=True)
            return ExitCode.DATABASE_ERROR

    return asyncio.run(get_logs())
