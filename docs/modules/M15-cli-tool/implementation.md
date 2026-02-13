# M15 - CLI 工具 - 实现指南

## 1.1 技术选型

| 组件 | 技术选型 | 版本 |
|------|----------|------|
| 语言 | Python | 3.11+ |
| CLI 框架 | Typer + Rich | Typer 0.9+, Rich 13+ |
| HTTP 客户端 | httpx (async) | 0.27+ |
| 数据验证 | Pydantic | 2.0+ |
| 输出格式化 | Rich Table / JSON | - |
| 测试 | pytest + typer.testing | - |

---

## 1.2 目录结构

```
cli/
├── __init__.py
├── main.py              # Typer app 入口
├── commands/
│   ├── __init__.py
│   ├── modules.py       # modules list
│   ├── run.py           # run（触发单模块执行）
│   ├── status.py        # status（查询任务状态）
│   ├── logs.py          # logs（获取任务日志）
│   ├── queue.py         # queue list / clear
│   ├── retry.py         # retry
│   ├── cancel.py        # cancel
│   ├── metrics.py       # metrics
│   └── export.py        # export
├── client.py            # API Gateway HTTP 客户端封装
├── config.py            # CLI 全局配置（endpoint, timeout, auth）
├── models.py            # Pydantic 模型（请求/响应）
├── formatters.py        # JSON / Table 输出格式化
├── errors.py            # 统一错误处理与退出码映射
└── tests/
    ├── __init__.py
    ├── test_commands.py
    ├── test_client.py
    ├── test_formatters.py
    └── test_errors.py
```

---

## 1.3 核心类设计

### CLI 入口（main.py）

```python
import typer
from cli.commands import modules, run, status, logs, queue, retry, cancel, metrics, export

app = typer.Typer(
    name="novel-cli",
    help="AI长篇玄幻小说创作系统 CLI 工具",
    add_completion=False,
)

app.add_typer(modules.app, name="modules")
app.command("run")(run.run_module)
app.command("status")(status.get_status)
app.command("logs")(logs.get_logs)
app.add_typer(queue.app, name="queue")
app.command("retry")(retry.retry_task)
app.command("cancel")(cancel.cancel_task)
app.command("metrics")(metrics.get_metrics)
app.command("export")(export.export_report)

if __name__ == "__main__":
    app()
```

### API 客户端封装（client.py）

```python
import httpx
from cli.config import CliConfig
from cli.errors import handle_api_error

class ApiClient:
    """统一 API Gateway 客户端"""

    def __init__(self, config: CliConfig):
        self.config = config
        self.client = httpx.AsyncClient(
            base_url=config.api_base_url,
            timeout=config.timeout,
            headers={"Authorization": f"Bearer {config.api_key}"},
        )

    async def post(self, path: str, payload: dict) -> dict:
        resp = await self.client.post(path, json=payload)
        if not resp.is_success:
            handle_api_error(resp)
        return resp.json()

    async def get(self, path: str, params: dict = None) -> dict:
        resp = await self.client.get(path, params=params)
        if not resp.is_success:
            handle_api_error(resp)
        return resp.json()

    async def close(self):
        await self.client.aclose()
```

### 错误处理与退出码映射（errors.py）

```python
import sys
import typer

# 退出码约定（与 api.md 一致）
EXIT_SUCCESS = 0
EXIT_ARG_ERROR = 2
EXIT_NOT_FOUND = 3
EXIT_RUNTIME_ERROR = 4
EXIT_TIMEOUT = 5

class CliError(Exception):
    def __init__(self, message: str, exit_code: int = EXIT_RUNTIME_ERROR):
        self.message = message
        self.exit_code = exit_code

def handle_api_error(resp):
    """将 HTTP 错误映射为 CLI 退出码"""
    status = resp.status_code
    body = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {}
    msg = body.get("error", {}).get("message", resp.text)

    if status == 404:
        raise CliError(msg, EXIT_NOT_FOUND)
    elif status == 422:
        raise CliError(msg, EXIT_ARG_ERROR)
    elif status == 504:
        raise CliError(msg, EXIT_TIMEOUT)
    else:
        raise CliError(msg, EXIT_RUNTIME_ERROR)

def cli_error_handler(func):
    """命令级统一异常拦截装饰器"""
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except CliError as e:
            typer.echo(f"Error: {e.message}", err=True)
            raise typer.Exit(code=e.exit_code)
        except Exception as e:
            typer.echo(f"Unexpected error: {e}", err=True)
            raise typer.Exit(code=EXIT_RUNTIME_ERROR)
    return wrapper
```

### 输出格式化（formatters.py）

```python
import json
from rich.console import Console
from rich.table import Table

console = Console()

def output(data: dict | list, fmt: str = "json"):
    """统一输出：json 或 table"""
    if fmt == "json":
        console.print_json(json.dumps(data, ensure_ascii=False, indent=2))
    elif fmt == "table":
        if isinstance(data, list) and len(data) > 0:
            table = Table()
            for key in data[0].keys():
                table.add_column(key)
            for row in data:
                table.add_row(*[str(v) for v in row.values()])
            console.print(table)
        else:
            console.print(data)
```

---

## 1.4 命令实现示例

### run 命令

```python
import asyncio
import typer
from cli.client import ApiClient
from cli.config import load_config
from cli.formatters import output
from cli.errors import cli_error_handler, EXIT_ARG_ERROR, CliError

@cli_error_handler
def run_module(
    module: str = typer.Option(..., "--module", help="模块ID，如 M02"),
    input_file: str = typer.Option(..., "--input", help="输入JSON文件路径"),
    project_id: str = typer.Option(..., "--project-id", help="项目ID"),
    dry_run: bool = typer.Option(False, "--dry-run", help="仅验证不执行"),
    fmt: str = typer.Option("json", "--format", help="输出格式 json|table"),
):
    """触发单模块执行"""
    import json as json_lib
    from pathlib import Path

    input_path = Path(input_file)
    if not input_path.exists():
        raise CliError(f"Input file not found: {input_file}", EXIT_ARG_ERROR)

    input_data = json_lib.loads(input_path.read_text())

    config = load_config()
    client = ApiClient(config)

    async def _run():
        payload = {
            "moduleId": module,
            "projectId": project_id,
            "input": input_data,
            "dryRun": dry_run,
        }
        result = await client.post("/api/v1/engines/execute", payload)
        await client.close()
        return result

    result = asyncio.run(_run())
    output(result, fmt)
```

### status 命令

```python
import asyncio
import typer
from cli.client import ApiClient
from cli.config import load_config
from cli.formatters import output
from cli.errors import cli_error_handler

@cli_error_handler
def get_status(
    task_id: str = typer.Option(..., "--task-id", help="任务ID"),
    fmt: str = typer.Option("json", "--format", help="输出格式 json|table"),
):
    """查询任务状态"""
    config = load_config()
    client = ApiClient(config)

    async def _query():
        result = await client.get(f"/api/v1/tasks/{task_id}")
        await client.close()
        return result

    result = asyncio.run(_query())
    output(result, fmt)
```

---

## 1.5 配置管理

```python
from pydantic import BaseModel, Field

class CliConfig(BaseModel):
    api_base_url: str = Field(default="http://localhost:8000", env="NOVEL_API_URL")
    api_key: str = Field(default="", env="NOVEL_API_KEY")
    timeout: float = Field(default=60.0, env="NOVEL_CLI_TIMEOUT")

def load_config() -> CliConfig:
    """从环境变量加载配置"""
    import os
    return CliConfig(
        api_base_url=os.getenv("NOVEL_API_URL", "http://localhost:8000"),
        api_key=os.getenv("NOVEL_API_KEY", ""),
        timeout=float(os.getenv("NOVEL_CLI_TIMEOUT", "60")),
    )
```

---

## 1.6 dry-run 机制

- `--dry-run` 参数在 `run` 命令中生效
- 当 `dryRun=True` 时，API Gateway 仅做参数校验与模块存在性检查，不创建真实任务
- 返回结构与正常执行一致，`status` 字段为 `"dry-run"`
- 日志中记录 `dry_run=True`

---

## 1.7 错误处理策略

| 错误场景 | 映射退出码 | 处理方式 |
|----------|-----------|----------|
| 参数缺失 / 文件不存在 | 2 | Typer 自动校验 + CliError |
| 任务 / 资源不存在（404） | 3 | handle_api_error |
| API 运行时错误（5xx） | 4 | handle_api_error |
| 请求超时（504） | 5 | handle_api_error |
| 网络不可达 | 4 | httpx.ConnectError → CliError |

---

## 1.8 性能优化

| 优化项 | 优化方法 | 效果 |
|--------|----------|------|
| 连接复用 | httpx.AsyncClient 长连接 | 减少握手开销 |
| 流式日志 | SSE / WebSocket 流式获取 | 实时查看日志 |
| 输出缓冲 | Rich Console 分页 | 大量日志不卡终端 |

---

## 1.9 安装与入口

```toml
# pyproject.toml
[project.scripts]
novel-cli = "cli.main:app"
```

安装后可直接使用：
```bash
novel-cli modules list
novel-cli run --module M02 --input input.json --project-id proj-001
novel-cli status --task-id task-123
novel-cli export --project-id proj-001 --type quality --format csv
```
