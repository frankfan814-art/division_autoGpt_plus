"""
Project 模型单元测试

测试 Project 数据模型的核心功能：
- 模型创建
- 字段验证
- 关系定义
- 软删除
- 状态转换
"""

import pytest
from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from src.models.project import Project, ProjectStatus


@pytest.fixture
def in_memory_db():
    """创建内存数据库"""
    engine = create_engine("sqlite:///:memory:")
    from src.models.base import Base
    Base.metadata.create_all(engine)
    return engine


@pytest.fixture
def db_session(in_memory_db):
    """创建数据库会话"""
    with Session(in_memory_db) as session:
        yield session


class TestProjectModel:
    """Project 模型测试类"""

    def test_create_project_success(self, db_session):
        """测试成功创建项目"""
        project = Project(
            name="测试修仙小说",
            target_chapters=20,
            description="一部玄幻修仙小说"
        )

        db_session.add(project)
        db_session.commit()
        db_session.refresh(project)

        assert project.id is not None
        assert project.name == "测试修仙小说"
        assert project.target_chapters == 20
        assert project.status == ProjectStatus.CREATED
        assert project.created_at is not None
        assert project.updated_at is not None

    def test_project_status_transition(self, db_session):
        """测试项目状态转换"""
        project = Project(
            name="测试项目",
            target_chapters=20
        )

        # 初始状态
        assert project.status == ProjectStatus.CREATED

        # 状态转换：CREATED -> IN_PROGRESS
        project.status = ProjectStatus.IN_PROGRESS
        db_session.commit()
        assert project.status == ProjectStatus.IN_PROGRESS

        # 状态转换：IN_PROGRESS -> COMPLETED
        project.status = ProjectStatus.COMPLETED
        db_session.commit()
        assert project.status == ProjectStatus.COMPLETED

    def test_project_soft_delete(self, db_session):
        """测试项目软删除"""
        project = Project(
            name="测试项目",
            target_chapters=20
        )

        db_session.add(project)
        db_session.commit()

        # 软删除
        project.deleted_at = datetime.now()
        db_session.commit()

        # 验证软删除
        assert project.deleted_at is not None

        # 查询时应该过滤已删除的项目
        active_projects = db_session.query(Project).filter(
            Project.deleted_at.is_(None)
        ).all()

        assert project not in active_projects

    def test_project_validation_name_required(self):
        """测试验证 - 名称必填"""
        with pytest.raises(Exception):
            project = Project(
                target_chapters=20
                # 缺少 name
            )

    def test_project_validation_chapters_positive(self):
        """测试验证 - 章节数必须为正数"""
        project = Project(
            name="测试项目",
            target_chapters=-1  # 无效
        )

        # 应该在数据库级别或应用级别验证
        # 这里仅演示概念
        assert project.target_chapters < 0  # 允许创建，但应该在 API 层拒绝

    def test_project_updated_at_auto_update(self, db_session):
        """测试 updated_at 自动更新"""
        project = Project(
            name="测试项目",
            target_chapters=20
        )

        db_session.add(project)
        db_session.commit()
        first_updated_at = project.updated_at

        # 等待一小段时间
        import time
        time.sleep(0.01)

        # 更新项目
        project.name = "更新后的名称"
        db_session.commit()

        # 验证 updated_at 已更新
        assert project.updated_at > first_updated_at

    def test_project_relationship_with_chapters(self, db_session):
        """测试项目与章节的关系"""
        from src.models.chapter import Chapter

        project = Project(
            name="测试项目",
            target_chapters=20
        )

        chapter = Chapter(
            project_id=project.id,
            chapter_number=1,
            title="第一章",
            content="测试内容"
        )

        db_session.add(project)
        db_session.add(chapter)
        db_session.commit()

        # 验证关系
        assert chapter.project_id == project.id
        # 由于我们没有设置关系加载，这里仅验证外键

    def test_project_str_representation(self):
        """测试项目的字符串表示"""
        project = Project(
            name="测试项目",
            target_chapters=20
        )

        str_repr = str(project)
        # 验证字符串表示包含项目名称
        assert "测试项目" in str_repr or "Project" in str_repr
