"""CLI 主入口 - M15 CLI 工具（模块化版本）。

使用方法:
    # 基础命令
    python -m cli.main modules list
    python -m cli.main modules info engine.project-position
    python -m cli.main engines run engine.project-position -p PROJECT_ID

    # 工作流执行
    python -m cli.main workflow execute -p PROJECT_ID -w basic
    python -m cli.main workflow list

    # 批量执行
    python -m cli.main batch run -p PROJECT_ID --engines engine.chapter-generation,engine.quality-review

    # 项目管理
    python -m cli.main projects status -p PROJECT_ID
    python -m cli.main projects export -p PROJECT_ID -f markdown -o novel.md

    # 配置管理
    python -m cli.main config show
    python -m cli.main config validate

退出码:
    0: 成功
    1: 一般错误
    2: 参数错误
    3: 引擎执行失败
    4: 数据库错误
    5: 认证错误
"""

import sys
from pathlib import Path

import click

# 添加项目根目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent.parent))

# 导入命令组
from cli.commands import (
    modules_cli,
    engines_cli,
    projects_cli,
    workflow_cli,
    batch_cli,
    config_cli,
)


class ExitCode:
    """CLI 退出码。"""
    SUCCESS = 0
    GENERAL_ERROR = 1
    INVALID_ARGUMENT = 2
    ENGINE_FAILURE = 3
    DATABASE_ERROR = 4
    AUTH_ERROR = 5


@click.group()
@click.version_option(version="0.1.0")
def cli():
    """AI 长篇玄幻小说创作系统 - CLI 工具（模块化版本）。

    使用 'python -m cli.main COMMAND --help' 查看具体命令的帮助。
    """
    pass


# 注册命令组
cli.add_command(modules_cli, name="modules")
cli.add_command(engines_cli, name="engines")
cli.add_command(projects_cli, name="projects")
cli.add_command(workflow_cli, name="workflow")
cli.add_command(batch_cli, name="batch")
cli.add_command(config_cli, name="config")


# 便捷命令别名
@cli.command()
@click.option("--host", "-h", default="0.0.0.0", help="绑定地址")
@click.option("--port", "-p", type=int, default=8000, help="端口号")
@click.option("--reload", is_flag=True, help="自动重载")
def serve(host: str = "0.0.0.0", port: int = 8000, reload: bool = False):
    """启动 API 服务。"""
    import uvicorn

    click.echo(f"启动服务: {host}:{port}")
    if reload:
        click.echo("自动重载: 已启用")

    try:
        uvicorn.run(
            "src.main:app",
            host=host,
            port=port,
            reload=reload,
        )
        return ExitCode.SUCCESS
    except KeyboardInterrupt:
        click.echo("\n服务已停止")
        return ExitCode.SUCCESS
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        return ExitCode.GENERAL_ERROR


def main():
    """CLI 主入口。"""
    exit_code = cli()
    sys.exit(exit_code if exit_code is not None else 0)


if __name__ == "__main__":
    main()
