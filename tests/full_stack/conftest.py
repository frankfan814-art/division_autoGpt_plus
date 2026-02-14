"""全量测试 Pytest 配置文件。

此配置文件为全量测试提供基础设施，包括：
- 数据库连接（真实 PostgreSQL，非 mock）
- Redis 连接（真实 Redis，非 mock）
- HTTP 客户端（用于 API 测试）
- 测试报告生成器
- 测试用户认证

注意：所有连接均为真实连接，不使用任何 mock。
"""

import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import AsyncGenerator
from uuid import uuid4

import pytest
import redis.asyncio as redis
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

# 添加项目根目录到 sys.path
project_root = Path(__file__).parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

# 导入项目模块
from src.config import settings
from src.db.session import AsyncSessionWrapper
from src.main import app
from src.models.base import Base
from src.models.user import User
from src.utils.security import get_password_hash, create_access_token

# 测试报告目录
TEST_REPORTS_DIR = Path(__file__).parent / "reports"
TEST_REPORTS_DIR.mkdir(parents=True, exist_ok=True)


# ========== Event Loop Fixture ==========

@pytest.fixture(scope="session")
def event_loop():
    """创建会话级别的事件循环。"""
    policy = asyncio.get_event_loop_policy()
    loop = policy.new_event_loop()
    yield loop
    loop.close()


# ========== 测试用户和认证 Fixtures ==========

@pytest.fixture(scope="session")
async def test_user_token() -> dict:
    """创建测试用户 token（会话级别）。

    Returns:
        包含 user_id, username, token 的字典
    """
    from src.db.session import get_session_factory

    session_factory = get_session_factory()
    sync_session = session_factory()
    async_session = AsyncSessionWrapper(sync_session)

    try:
        user_id = str(uuid4())
        username = f"testuser_{user_id[:8]}"

        # 创建测试用户
        user = User(
            id=user_id,
            username=username,
            email=f"{username}@test.example.com",
            hashed_password=get_password_hash("testpassword123"),
            full_name="Test User",
            is_active=True,
            is_superuser=False,
        )
        async_session.add(user)
        await async_session.commit()

        # 生成 token
        # 注意：payload 中的 user_id 字段必须与 get_current_user 中的检查一致
        token = create_access_token(
            {"sub": user.username, "user_id": str(user.id)}
        )

        yield {
            "user_id": str(user.id),
            "username": username,
            "token": token,
            "Authorization": f"Bearer {token}",
        }
    finally:
        await async_session.close()


# ========== HTTP 客户端 Fixture ==========

@pytest.fixture
async def client(test_user_token) -> AsyncGenerator[AsyncClient, None]:
    """创建异步 HTTP 客户端，自动携带认证头。

    Args:
        test_user_token: 测试用户 token fixture

    Yields:
        配置好认证的 AsyncClient 实例
    """
    from src.api.dependencies import get_db
    from src.db.session import get_session_factory

    # 获取会话工厂并创建会话
    session_factory = get_session_factory()
    sync_session = session_factory()
    async_session = AsyncSessionWrapper(sync_session)

    def override_get_db():
        yield async_session

    # 覆盖依赖
    app.dependency_overrides[get_db] = override_get_db

    # 创建客户端
    transport = ASGITransport(app=app)
    headers = {"Authorization": test_user_token["Authorization"]}

    async with AsyncClient(
        transport=transport,
        base_url="http://test",
        headers=headers,
        timeout=60.0
    ) as async_client:
        yield async_client

    # 清理
    app.dependency_overrides.clear()
    await async_session.close()


# ========== 数据库会话 Fixture ==========

@pytest.fixture
async def db_session() -> AsyncGenerator[AsyncSessionWrapper, None]:
    """创建数据库会话。

    使用真实 PostgreSQL 连接，非 mock。

    Yields:
        AsyncSessionWrapper 实例
    """
    from src.db.session import get_session_factory

    session_factory = get_session_factory()
    sync_session = session_factory()
    async_wrapper = AsyncSessionWrapper(sync_session)

    try:
        yield async_wrapper
        await async_wrapper.commit()
    except Exception:
        await async_wrapper.rollback()
        raise
    finally:
        await async_wrapper.close()


# ========== Redis 客户端 Fixture ==========

@pytest.fixture
async def redis_client() -> AsyncGenerator[redis.Redis, None]:
    """创建 Redis 客户端。

    使用真实 Redis 连接，非 mock。

    Yields:
        redis.Redis 实例
    """
    client = redis.from_url(settings.REDIS_URL, decode_responses=True)

    try:
        # 验证连接
        await client.ping()
        yield client
    finally:
        await client.close()


# ========== 测试报告器 ==========

class TestReporter:
    """测试报告记录器。

    用于记录测试结果并生成 JSON 格式的报告。

    Attributes:
        results: 测试结果列表
        start_time: 报告开始时间
        report_file: 报告文件路径
    """

    def __init__(self, report_name: str = "test_report"):
        """初始化报告器。

        Args:
            report_name: 报告名称
        """
        self.results: list[dict] = []
        self.start_time = datetime.now()
        self.report_name = report_name
        self.report_file = TEST_REPORTS_DIR / f"{report_name}.json"

    def record(
        self,
        test_name: str,
        status: str,
        duration_ms: float = 0,
        error: str | None = None,
        details: dict | None = None
    ) -> None:
        """记录单个测试结果。

        Args:
            test_name: 测试名称
            status: 测试状态 (passed/failed/skipped)
            duration_ms: 执行时长（毫秒）
            error: 错误信息（失败时）
            details: 额外详情
        """
        self.results.append({
            "test_name": test_name,
            "status": status,
            "duration_ms": duration_ms,
            "error": error,
            "details": details or {},
            "timestamp": datetime.now().isoformat(),
        })

    def generate_report(self) -> dict:
        """生成测试报告。

        Returns:
            包含汇总信息的报告字典
        """
        end_time = datetime.now()
        total_duration = (end_time - self.start_time).total_seconds()

        passed = sum(1 for r in self.results if r["status"] == "passed")
        failed = sum(1 for r in self.results if r["status"] == "failed")
        skipped = sum(1 for r in self.results if r["status"] == "skipped")

        report = {
            "report_name": self.report_name,
            "start_time": self.start_time.isoformat(),
            "end_time": end_time.isoformat(),
            "total_duration_seconds": total_duration,
            "summary": {
                "total": len(self.results),
                "passed": passed,
                "failed": failed,
                "skipped": skipped,
                "pass_rate": f"{(passed / len(self.results) * 100):.2f}%" if self.results else "0%",
            },
            "results": self.results,
        }

        return report

    def save_report(self) -> Path:
        """保存报告到 JSON 文件。

        Returns:
            报告文件路径
        """
        report = self.generate_report()

        with open(self.report_file, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)

        return self.report_file

    def print_summary(self) -> None:
        """打印测试摘要到控制台。"""
        report = self.generate_report()
        summary = report["summary"]

        print("\n" + "=" * 60)
        print(f"测试报告: {self.report_name}")
        print("=" * 60)
        print(f"总计: {summary['total']} 测试")
        print(f"通过: {summary['passed']} | 失败: {summary['failed']} | 跳过: {summary['skipped']}")
        print(f"通过率: {summary['pass_rate']}")
        print(f"总耗时: {report['total_duration_seconds']:.2f} 秒")
        print(f"报告文件: {self.report_file}")
        print("=" * 60 + "\n")


@pytest.fixture
def reporter() -> TestReporter:
    """创建测试报告器 fixture。

    Yields:
        TestReporter 实例
    """
    report_name = f"full_stack_test_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    reporter_instance = TestReporter(report_name)

    yield reporter_instance

    # 测试结束后保存并打印报告
    reporter_instance.save_report()
    reporter_instance.print_summary()


# ========== 辅助函数 ==========

async def wait_for_services(timeout: int = 30) -> bool:
    """等待数据库和 Redis 服务就绪。

    Args:
        timeout: 超时时间（秒）

    Returns:
        服务是否就绪
    """
    import asyncio

    async def check_db():
        """检查数据库连接。"""
        from src.db.session import get_engine
        try:
            engine = get_engine()
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return True
        except Exception:
            return False

    async def check_redis():
        """检查 Redis 连接。"""
        try:
            client = redis.from_url(settings.REDIS_URL)
            await client.ping()
            await client.close()
            return True
        except Exception:
            return False

    start = asyncio.get_event_loop().time()
    while asyncio.get_event_loop().time() - start < timeout:
        db_ok, redis_ok = await asyncio.gather(check_db(), check_redis())
        if db_ok and redis_ok:
            return True
        await asyncio.sleep(1)

    return False


# ========== Pytest 钩子 ==========

def pytest_configure(config):
    """配置 pytest 标记。"""
    config.addinivalue_line(
        "markers",
        "full_stack: mark test as full stack test (requires real DB/Redis)",
    )
    config.addinivalue_line(
        "markers",
        "slow: mark test as slow running test",
    )
    config.addinivalue_line(
        "markers",
        "database: mark test as database test",
    )
    config.addinivalue_line(
        "markers",
        "api: mark test as API test",
    )
    config.addinivalue_line(
        "markers",
        "integration: mark test as integration test",
    )


@pytest.fixture(scope="session", autouse=True)
async def setup_full_stack_tests():
    """全量测试会话级别初始化。

    自动验证服务可用性。
    """
    print("\n正在验证服务连接...")

    services_ok = await wait_for_services(timeout=10)

    if not services_ok:
        print("警告: 数据库或 Redis 连接失败，部分测试可能无法运行")
    else:
        print("服务连接验证通过")

    yield

    print("\n全量测试会话结束")
