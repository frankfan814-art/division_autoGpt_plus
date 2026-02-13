"""M01引擎执行诊断脚本"""

import asyncio
import sys
from pathlib import Path

# 添加项目根目录到Python路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from src.models.base import Base
from src.models.user import User
from src.models.project import Project
from src.utils.security import get_password_hash, create_access_token
from src.services.foundation_service import FoundationService
from uuid import uuid4

TEST_DB_PATH = "/tmp/debug_m01_test.db"
TEST_DATABASE_URL = f"sqlite+aiosqlite:///{TEST_DB_PATH}"


async def main():
    print("=" * 60)
    print("M01引擎执行诊断")
    print("=" * 60)

    # 1. 创建数据库引擎
    print("\n[1] 初始化数据库...")
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    async_session_maker = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with async_session_maker() as db:
        # 2. 创建测试用户
        print("[2] 创建测试用户...")
        user_id = str(uuid4())
        username = "debug_test_user"
        user = User(
            id=user_id,
            username=username,
            email=f"{username}@example.com",
            hashed_password=get_password_hash("Test123456!"),
            full_name="调试测试用户",
            is_active=True,
        )
        db.add(user)
        await db.commit()

        # 3. 创建测试项目
        print("[3] 创建测试项目...")
        project = Project(
            id=str(uuid4()),
            name="调试测试项目",
            description="测试M01引擎执行",
            genre="东方玄幻",
            owner_id=user_id,
            status="draft",
            target_chapters=20,
            target_words_per_chapter=3000,
        )
        db.add(project)
        await db.commit()
        await db.refresh(project)

        print(f"    项目ID: {project.id}")
        print(f"    项目名称: {project.name}")

        # 4. 测试FoundationService
        print("\n[4] 执行M01引擎...")
        try:
            service = FoundationService(db)

            print("    调用 service.generate()...")
            result = await service.generate(
                project_id=project.id,
                engine_id="engine.project-positioning",
                input_data={},
            )

            print(f"    ✓ 引擎执行成功!")
            print(f"    trace_id: {result.get('trace_id')}")
            print(f"    engine_id: {result.get('engineId')}")
            print(f"    output keys: {list(result.get('output', {}).keys())}")

        except Exception as e:
            print(f"    ✗ 引擎执行失败: {e}")
            import traceback
            traceback.print_exc()

        # 5. 查询数据库状态
        print("\n[5] 查询数据库状态...")
        from sqlalchemy import select
        from src.models.engine_trace import EngineTrace

        result = await db.execute(
            select(EngineTrace).where(EngineTrace.project_id == project.id)
        )
        traces = result.scalars().all()

        print(f"    EngineTrace 记录数: {len(traces)}")
        for trace in traces:
            print(f"    - {trace.engine_id}: {trace.status}")
            if trace.error_message:
                print(f"      错误: {trace.error_message}")

    await engine.dispose()
    print(f"\n数据库文件: {TEST_DB_PATH}")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
