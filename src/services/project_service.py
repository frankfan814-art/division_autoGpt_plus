"""项目服务 - 项目管理业务逻辑。"""

import logging
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.project import Project
from src.schemas.project import ProjectCreate, ProjectUpdate, ProjectDetail

logger = logging.getLogger(__name__)


class ProjectService:
    """项目服务类。"""

    def __init__(self, db: AsyncSession) -> None:
        """
        初始化项目服务。

        Args:
            db: 数据库会话
        """
        self.db = db

    async def create(self, data: ProjectCreate, owner_id: str | None = None) -> Project:
        """
        创建项目。

        Args:
            data: 项目创建数据
            owner_id: 所有者 ID

        Returns:
            创建的项目
        """
        project = Project(
            id=str(uuid.uuid4()),
            name=data.name,
            description=data.description,
            genre=data.genre,
            target_chapters=data.target_chapters,
            target_words_per_chapter=data.target_words_per_chapter,
            target_total_words=data.target_chapters * data.target_words_per_chapter,
            owner_id=owner_id,
            status="draft",
        )

        self.db.add(project)
        await self.db.flush()

        logger.info(f"项目创建成功: id={project.id}, name={project.name}")
        return project

    async def get(self, project_id: str) -> Project | None:
        """
        获取项目。

        Args:
            project_id: 项目 ID

        Returns:
            项目对象，不存在返回 None
        """
        result = await self.db.execute(
            select(Project).where(Project.id == project_id)
        )
        return await result.scalar_one_or_none()

    async def update(self, project_id: str, data: ProjectUpdate) -> Project | None:
        """
        更新项目。

        Args:
            project_id: 项目 ID
            data: 更新数据

        Returns:
            更新后的项目，不存在返回 None
        """
        project = await self.get(project_id)
        if not project:
            return None

        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(project, field, value)

        project.updated_at = datetime.utcnow()
        await self.db.flush()

        logger.info(f"项目更新成功: id={project_id}")
        return project

    async def delete(self, project_id: str) -> bool:
        """
        删除项目（软删除）。

        Args:
            project_id: 项目 ID

        Returns:
            删除成功返回 True
        """
        project = await self.get(project_id)
        if not project:
            return False

        project.deleted_at = datetime.utcnow()
        await self.db.flush()

        logger.info(f"项目删除成功: id={project_id}")
        return True

    async def list_by_owner(
        self,
        owner_id: str,
        skip: int = 0,
        limit: int = 100,
    ) -> list[Project]:
        """
        获取用户的项目列表。

        Args:
            owner_id: 所有者 ID
            skip: 跳过数量
            limit: 返回数量限制

        Returns:
            项目列表
        """
        result = await self.db.execute(
            select(Project)
            .where(Project.owner_id == owner_id)
            .where(Project.deleted_at.is_(None))
            .order_by(Project.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        scalars_result = await result.scalars()
        return list(await scalars_result.all())

    async def to_detail(self, project: Project) -> ProjectDetail:
        """
        转换为项目详情 DTO。

        Args:
            project: 项目实体

        Returns:
            项目详情 DTO
        """
        return ProjectDetail(
            id=str(project.id),
            name=project.name,
            description=project.description,
            genre=project.genre,
            target_chapters=project.target_chapters,
            target_words_per_chapter=project.target_words_per_chapter,
            status=project.status,
            owner_id=str(project.owner_id) if project.owner_id else None,
            created_at=project.created_at,
            updated_at=project.updated_at,
            target_audience=project.target_audience,
            scale=project.scale_config,
            restrictions=project.restrictions,
            style=project.style_config,
            audience_age_range=project.audience_age_range,
            audience_gender=project.audience_gender,
            theme_main=project.theme_main,
            world_overview=project.world_overview,
            golden_finger_type=project.golden_finger_type,
            actual_chapters=project.actual_chapters,
            actual_words=project.actual_words,
            completion_percentage=project.completion_percentage,
            engine_status=project.engine_status,
        )
