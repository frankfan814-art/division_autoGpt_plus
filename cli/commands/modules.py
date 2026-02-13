"""模块管理命令组。"""

import sys
from pathlib import Path

import click

# 添加项目根目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.engines import get_registry
from src.core.exceptions import AppError


class ExitCode:
    """CLI 退出码。"""
    SUCCESS = 0
    GENERAL_ERROR = 1
    INVALID_ARGUMENT = 2
    ENGINE_FAILURE = 3
    DATABASE_ERROR = 4
    AUTH_ERROR = 5


@click.group()
def modules_cli():
    """模块管理命令。"""
    pass


@modules_cli.command("list")
def list_modules():
    """列出所有可用引擎模块。"""
    registry = get_registry()
    engines = registry.list_engines()

    if not engines:
        click.echo("暂无已注册的引擎模块")
        return ExitCode.SUCCESS

    click.echo("\n=== 已注册的引擎模块 ===\n")

    for engine in engines:
        dependency_str = ", ".join(engine.get("dependencies", []))
        if not dependency_str:
            dependency_str = "无"

        click.echo(f"引擎 ID: {engine['engine_id']}")
        click.echo(f"  名称: {engine['engine_name']}")
        click.echo(f"  描述: {engine['engine_description']}")
        click.echo(f"  依赖: {dependency_str}")
        click.echo(f"  模型: {engine.get('default_model', 'N/A')}")
        click.echo()

    return ExitCode.SUCCESS


@modules_cli.command("info")
@click.argument("engine_id")
def module_info(engine_id: str):
    """显示引擎详细信息。"""
    registry = get_registry()
    info = registry.get_metadata(engine_id)

    if not info:
        click.echo(f"错误: 未找到引擎 '{engine_id}'", err=True)
        return ExitCode.INVALID_ARGUMENT

    click.echo(f"\n=== 引擎信息: {engine_id} ===\n")
    click.echo(f"名称: {info['engine_name']}")
    click.echo(f"版本: {info['engine_version']}")
    click.echo(f"描述: {info['engine_description']}")
    click.echo(f"默认模型: {info['default_model']}")
    click.echo(f"默认温度: {info['default_temperature']}")
    click.echo(f"最大 Token: {info['default_max_tokens']}")
    click.echo(f"依赖: {', '.join(info['dependencies']) if info['dependencies'] else '无'}")
    click.echo()

    return ExitCode.SUCCESS
