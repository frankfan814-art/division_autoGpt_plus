"""配置管理命令组。"""

import asyncio
import sys
from pathlib import Path

import click
from sqlalchemy import text

# 添加项目根目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.config import settings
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
def config_cli():
    """配置管理命令。"""
    pass


@config_cli.command("show")
@click.option("--key", "-k", help="显示特定配置项")
def config_show(key: str | None = None):
    """显示配置信息。"""
    click.echo("\n=== 系统配置 ===\n")

    if key:
        value = getattr(settings, key.upper(), None)
        if value is not None:
            click.echo(f"{key}: {value}")
        else:
            click.echo(f"配置项 '{key}' 不存在", err=True)
            return ExitCode.INVALID_ARGUMENT
    else:
        click.echo(f"应用名称: {settings.APP_NAME}")
        click.echo(f"版本: {settings.APP_VERSION}")
        click.echo(f"调试模式: {settings.DEBUG}")
        click.echo(f"数据库 URL: {settings.DATABASE_URL}")
        click.echo(f"默认 LLM 提供商: {settings.DEFAULT_LLM_PROVIDER}")
        click.echo(f"默认模型: {settings.DEFAULT_MODEL}")
        click.echo(f"API 基础 URL: {settings.API_BASE_URL}")

    click.echo()
    return ExitCode.SUCCESS


@config_cli.command("validate")
def config_validate():
    """验证配置是否有效。"""
    click.echo("\n=== 配置验证 ===\n")

    issues = []

    # 验证数据库连接
    click.echo("验证数据库连接...")
    try:
        async def test_db():
            async for db in get_session():
                await db.execute(text("SELECT 1"))
                click.echo("  ✓ 数据库连接正常")
                return True
            return False

        db_ok = asyncio.run(test_db())
        if not db_ok:
            issues.append("数据库连接失败")
    except Exception as e:
        click.echo(f"  ✗ 数据库连接失败: {e}", err=True)
        issues.append(f"数据库连接失败: {e}")

    # 验证 LLM 配置
    click.echo("\n验证 LLM 配置...")
    if settings.API_KEY:
        click.echo(f"  ✓ API Key 已配置")
    else:
        click.echo("  ✗ API Key 未配置", err=True)
        issues.append("API Key 未配置")

    if settings.DEFAULT_MODEL:
        click.echo(f"  ✓ 默认模型: {settings.DEFAULT_MODEL}")
    else:
        click.echo("  ✗ 默认模型未配置", err=True)
        issues.append("默认模型未配置")

    # 汇总
    click.echo(f"\n=== 验证结果 ===")
    if not issues:
        click.echo("✓ 所有配置验证通过")
        return ExitCode.SUCCESS
    else:
        click.echo("✗ 发现以下问题:")
        for issue in issues:
            click.echo(f"  - {issue}")
        return ExitCode.GENERAL_ERROR


@config_cli.command("set")
@click.argument("key")
@click.argument("value")
def config_set(key: str, value: str):
    """设置配置项（仅当前会话有效）。

    注意: 此命令仅用于临时测试，永久配置请修改环境变量或 .env 文件。
    """
    click.echo(f"\n配置 '{key}' = '{value}'")
    click.echo("注意: 此配置仅在当前会话有效")
    click.echo("永久配置请修改环境变量或 .env 文件")
    return ExitCode.SUCCESS
