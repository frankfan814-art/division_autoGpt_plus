"""RAG 自动索引服务 - 自动触发 RAG 索引更新。

此服务在设定/事实/章节/伏笔更新时自动触发索引更新，
确保 RAG 检索的时效性。

使用场景：
- 设定保存后索引项目设定（M01-M07）
- 事实库更新后索引事实
- 章节生成后索引章节正文
- 伏笔更新后索引伏笔数据
"""

import logging
from typing import Any
from sqlalchemy.ext.asyncio import AsyncSession

from src.rag import IndexManager, maintain_rag_for_chapter

logger = logging.getLogger(__name__)


class RAGIndexService:
    """
    RAG 自动索引服务。

    在数据变更时自动触发向量索引更新。
    """

    def __init__(self, db: AsyncSession) -> None:
        """
        初始化 RAG 索引服务。

        Args:
            db: 数据库会话
        """
        self.db = db
        self.index_manager = IndexManager(db=db)

    async def index_project_settings(
        self,
        project_id: str,
        setting_type: str | None = None,
    ) -> dict[str, Any]:
        """
        索引项目设定（通常在 M01-M07 引擎执行后调用）。

        Args:
            project_id: 项目 ID
            setting_type: 设定类型（可选，如 world/cultivation/faction）

        Returns:
            索引结果
        """
        try:
            count = await self.index_manager.index_project_settings(project_id)
            logger.info(
                f"索引项目设定完成: project_id={project_id}, "
                f"setting_type={setting_type}, count={count}"
            )
            return {
                "success": True,
                "project_id": project_id,
                "setting_type": setting_type,
                "indexed_count": count,
            }
        except Exception as e:
            logger.error(f"索引项目设定失败: {e}")
            return {
                "success": False,
                "project_id": project_id,
                "error": str(e),
            }

    async def index_facts(
        self,
        project_id: str,
        chapter_number: int | None = None,
    ) -> dict[str, Any]:
        """
        索引事实库（通常在章节生成/审核后调用）。

        Args:
            project_id: 项目 ID
            chapter_number: 章节号（可选，为 None 时索引所有事实）

        Returns:
            索引结果
        """
        try:
            count = await self.index_manager.index_facts(project_id, chapter_number)
            logger.info(
                f"索引事实库完成: project_id={project_id}, "
                f"chapter_number={chapter_number}, count={count}"
            )
            return {
                "success": True,
                "project_id": project_id,
                "chapter_number": chapter_number,
                "indexed_count": count,
            }
        except Exception as e:
            logger.error(f"索引事实库失败: {e}")
            return {
                "success": False,
                "project_id": project_id,
                "error": str(e),
            }

    async def index_chapter(
        self,
        project_id: str,
        chapter_number: int,
    ) -> dict[str, Any]:
        """
        索引章节正文（通常在 M13 生成后调用）。

        Args:
            project_id: 项目 ID
            chapter_number: 章节号

        Returns:
            索引结果
        """
        try:
            count = await self.index_manager.index_chapter_content(
                project_id, chapter_number
            )
            logger.info(
                f"索引章节正文完成: project_id={project_id}, "
                f"chapter_number={chapter_number}, count={count}"
            )
            return {
                "success": True,
                "project_id": project_id,
                "chapter_number": chapter_number,
                "indexed_count": count,
            }
        except Exception as e:
            logger.error(f"索引章节正文失败: {e}")
            return {
                "success": False,
                "project_id": project_id,
                "chapter_number": chapter_number,
                "error": str(e),
            }

    async def index_foreshadowings(
        self,
        project_id: str,
        chapter_number: int | None = None,
    ) -> dict[str, Any]:
        """
        索引伏笔数据（通常在伏笔更新后调用）。

        Args:
            project_id: 项目 ID
            chapter_number: 章节号（可选，用于过滤回收章节）

        Returns:
            索引结果
        """
        try:
            count = await self.index_manager.index_foreshadowings(
                project_id, chapter_number
            )
            logger.info(
                f"索引伏笔数据完成: project_id={project_id}, "
                f"chapter_number={chapter_number}, count={count}"
            )
            return {
                "success": True,
                "project_id": project_id,
                "chapter_number": chapter_number,
                "indexed_count": count,
            }
        except Exception as e:
            logger.error(f"索引伏笔数据失败: {e}")
            return {
                "success": False,
                "project_id": project_id,
                "error": str(e),
            }

    async def maintain_chapter_rag(
        self,
        project_id: str,
        chapter_number: int,
    ) -> dict[str, Any]:
        """
        执行章节 RAG 维护（完整流程）。

        包括事实衰减、合并、里程碑校验和索引更新。
        通常在章节生成流水线完成后调用。

        Args:
            project_id: 项目 ID
            chapter_number: 章节号

        Returns:
            维护结果
        """
        try:
            result = await maintain_rag_for_chapter(project_id, chapter_number, self.db)
            logger.info(
                f"章节 RAG 维护完成: project_id={project_id}, "
                f"chapter_number={chapter_number}"
            )
            return {
                "success": True,
                "project_id": project_id,
                "chapter_number": chapter_number,
                "result": result,
            }
        except Exception as e:
            logger.error(f"章节 RAG 维护失败: {e}")
            return {
                "success": False,
                "project_id": project_id,
                "chapter_number": chapter_number,
                "error": str(e),
            }

    async def index_all_for_chapter(
        self,
        project_id: str,
        chapter_number: int,
    ) -> dict[str, Any]:
        """
        为单个章节索引所有相关数据。

        包括：章节正文、该章节的事实、相关伏笔。

        Args:
            project_id: 项目 ID
            chapter_number: 章节号

        Returns:
            索引结果汇总
        """
        results = {
            "project_id": project_id,
            "chapter_number": chapter_number,
            "chapter": None,
            "facts": None,
            "foreshadowings": None,
        }

        # 索引章节正文
        results["chapter"] = await self.index_chapter(project_id, chapter_number)

        # 索引该章节的事实
        results["facts"] = await self.index_facts(project_id, chapter_number)

        # 索引相关伏笔（回收章节为当前章的伏笔）
        results["foreshadowings"] = await self.index_foreshadowings(
            project_id, chapter_number
        )

        return results


# 便捷函数

async def auto_index_project_settings(
    project_id: str,
    setting_type: str | None = None,
    db: AsyncSession | None = None,
) -> dict[str, Any]:
    """
    自动索引项目设定。

    在 M01-M07 引擎执行完成后调用。

    Args:
        project_id: 项目 ID
        setting_type: 设定类型（可选）
        db: 数据库会话（可选，内部会获取新会话）

    Returns:
        索引结果
    """
    from src.db.session import get_session

    if db is None:
        async for session in get_session():
            service = RAGIndexService(session)
            return await service.index_project_settings(project_id, setting_type)
    else:
        service = RAGIndexService(db)
        return await service.index_project_settings(project_id, setting_type)


async def auto_index_facts(
    project_id: str,
    chapter_number: int | None = None,
    db: AsyncSession | None = None,
) -> dict[str, Any]:
    """
    自动索引事实库。

    在事实更新后调用。

    Args:
        project_id: 项目 ID
        chapter_number: 章节号（可选）
        db: 数据库会话（可选）

    Returns:
        索引结果
    """
    from src.db.session import get_session

    if db is None:
        async for session in get_session():
            service = RAGIndexService(session)
            return await service.index_facts(project_id, chapter_number)
    else:
        service = RAGIndexService(db)
        return await service.index_facts(project_id, chapter_number)


async def auto_index_chapter(
    project_id: str,
    chapter_number: int,
    db: AsyncSession | None = None,
) -> dict[str, Any]:
    """
    自动索引章节正文。

    在 M13 生成完成后调用。

    Args:
        project_id: 项目 ID
        chapter_number: 章节号
        db: 数据库会话（可选）

    Returns:
        索引结果
    """
    from src.db.session import get_session

    if db is None:
        async for session in get_session():
            service = RAGIndexService(session)
            return await service.index_chapter(project_id, chapter_number)
    else:
        service = RAGIndexService(db)
        return await service.index_chapter(project_id, chapter_number)


async def auto_index_foreshadowings(
    project_id: str,
    chapter_number: int | None = None,
    db: AsyncSession | None = None,
) -> dict[str, Any]:
    """
    自动索引伏笔数据。

    在伏笔更新后调用。

    Args:
        project_id: 项目 ID
        chapter_number: 章节号（可选）
        db: 数据库会话（可选）

    Returns:
        索引结果
    """
    from src.db.session import get_session

    if db is None:
        async for session in get_session():
            service = RAGIndexService(session)
            return await service.index_foreshadowings(project_id, chapter_number)
    else:
        service = RAGIndexService(db)
        return await service.index_foreshadowings(project_id, chapter_number)


async def auto_maintain_chapter_rag(
    project_id: str,
    chapter_number: int,
    db: AsyncSession | None = None,
) -> dict[str, Any]:
    """
    自动执行章节 RAG 维护。

    在章节生成流水线完成后调用。

    Args:
        project_id: 项目 ID
        chapter_number: 章节号
        db: 数据库会话（可选）

    Returns:
        维护结果
    """
    from src.db.session import get_session

    if db is None:
        async for session in get_session():
            return await maintain_rag_for_chapter(project_id, chapter_number, session)
    else:
        return await maintain_rag_for_chapter(project_id, chapter_number, db)
