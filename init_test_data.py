#!/usr/bin/env python3
"""创建数据库表和测试项目。"""

import asyncio
import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from src.models.base import Base
from src.models.project import Project
from src.config import settings


async def create_tables_and_project():
    """创建表和测试项目。"""

    # 创建异步引擎
    engine = create_async_engine(settings.DATABASE_URL, echo=True)

    print("创建数据库表...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("✓ 表创建完成")

    # 创建会话
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        try:
            # 检查项目是否已存在
            from sqlalchemy import select
            result = await session.execute(
                select(Project).where(Project.id == "test-project-20chapters")
            )
            existing = result.scalar_one_or_none()

            if existing:
                print("✓ 测试项目已存在")
            else:
                # 创建测试项目
                project = Project(
                    id="test-project-20chapters",
                    name="测试项目 - 20章玄幻小说",
                    description="用于测试系统功能的20章玄幻小说项目，包含完整的世界观、人物体系和剧情规划。",
                    genre="玄幻",
                    sub_genre="修仙",
                    target_chapters=20,
                    target_words_per_chapter=3000,
                    target_total_words=60000,
                )
                session.add(project)
                await session.commit()
                print("✓ 测试项目创建成功")
                print(f"\n项目 ID: {project.id}")
                print(f"项目名称: {project.name}")
        except Exception as e:
            print(f"✗ 错误: {e}")
            await session.rollback()

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(create_tables_and_project())
