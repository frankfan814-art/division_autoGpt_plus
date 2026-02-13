"""CLI 命令模块。"""

# 导入所有命令组
from .modules import modules_cli
from .engines import engines_cli
from .projects import projects_cli
from .workflow import workflow_cli
from .batch import batch_cli
from .config import config_cli

__all__ = [
    "modules_cli",
    "engines_cli",
    "projects_cli",
    "workflow_cli",
    "batch_cli",
    "config_cli",
]
