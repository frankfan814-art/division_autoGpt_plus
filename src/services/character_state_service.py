"""人物状态服务 - M10 人物状态引擎的数据库集成。"""

import logging
import uuid
from typing import Any
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.session import SessionLocal
from src.models.character import Character
from src.models.character_state import CharacterState, CharacterStateSnapshot

logger = logging.getLogger(__name__)


class CharacterStateService:
    """
    人物状态服务。

    功能：
    - 保存人物状态引擎的输出
    - 查询角色当前状态
    - 更新角色状态
    - 获取已知角色列表
    """

    def __init__(self, session: AsyncSession | None = None) -> None:
        """
        初始化服务。

        Args:
            session: 数据库会话
        """
        self.session = session

    async def save_character_state(
        self,
        project_id: str,
        engine_output: dict[str, Any],
    ) -> dict[str, Any]:
        """
        保存人物状态引擎的输出。

        Args:
            project_id: 项目 ID
            engine_output: M10 引擎输出

        Returns:
            保存的角色状态摘要
        """
        async with SessionLocal() as session:
            data = engine_output.get("data", {})
            characters = data.get("characters", [])

            results = []

            for char_data in characters:
                # 1. 创建或更新 Character
                character_id = char_data.get("id") or str(uuid.uuid4())

                character = await session.get(Character, character_id)
                if not character:
                    character = Character(
                        id=character_id,
                        project_id=project_id,
                        name=char_data.get("name", ""),
                        role=char_data.get("role", "supporting"),
                    )

                # 更新基本信息
                character.personality = char_data.get("personality")
                character.background = char_data.get("background")
                character.appearance = char_data.get("appearance")
                character.cultivation_level = char_data.get("initial_state", {}).get("realm")
                character.relationships = {"matrix": char_data.get("relationship_matrix", {})}

                session.add(character)

                # 2. 创建或更新 CharacterState
                state_id = f"state_{project_id}_{character_id}"
                state = await session.get(CharacterState, state_id)

                initial_state = char_data.get("initial_state", {})
                attributes = initial_state.get("attributes", {})

                if not state:
                    state = CharacterState(
                        id=state_id,
                        project_id=project_id,
                        character_id=character_id,
                        name=char_data.get("name", ""),
                        realm=initial_state.get("realm"),
                        sub_realm=initial_state.get("sub_realm"),
                        location=initial_state.get("location"),
                        health_status=initial_state.get("health_status", "alive"),
                        techniques=initial_state.get("techniques", []),
                        inventory=initial_state.get("inventory", []),
                    )
                else:
                    # 更新状态
                    state.realm = initial_state.get("realm")
                    state.sub_realm = initial_state.get("sub_realm")
                    state.location = initial_state.get("location")
                    state.health_status = initial_state.get("health_status", "alive")
                    state.techniques = initial_state.get("techniques", [])
                    state.inventory = initial_state.get("inventory", [])

                session.add(state)

                results.append({
                    "character_id": character_id,
                    "state_id": state_id,
                    "name": character.name,
                    "realm": state.realm,
                })

            await session.commit()

            logger.info(f"保存人物状态: project_id={project_id}, characters={len(results)}")

            return {
                "project_id": project_id,
                "state_set_id": data.get("state_set_id"),
                "characters": results,
                "total": len(results),
            }

    async def get_character_state(
        self,
        project_id: str,
        character_name: str,
    ) -> dict[str, Any] | None:
        """
        获取角色当前状态。

        Args:
            project_id: 项目 ID
            character_name: 角色名称

        Returns:
            角色状态数据
        """
        async with SessionLocal() as session:
            stmt = select(CharacterState).where(
                CharacterState.project_id == project_id,
                CharacterState.name == character_name,
            )
            result = await session.execute(stmt)
            state = await result.scalar_one_or_none()

            if not state:
                return None

            return {
                "id": state.id,
                "name": state.name,
                "realm": state.realm,
                "sub_realm": state.sub_realm,
                "location": state.location,
                "health_status": state.health_status,
                "techniques": state.techniques or [],
                "inventory": state.inventory or [],
                "last_appeared_chapter": state.last_appeared_chapter,
            }

    async def get_known_characters(
        self,
        project_id: str,
    ) -> list[str]:
        """
        获取项目中的已知角色列表。

        Args:
            project_id: 项目 ID

        Returns:
            角色名称列表
        """
        async with SessionLocal() as session:
            stmt = select(CharacterState.name).where(
                CharacterState.project_id == project_id
            ).distinct()
            result = await session.execute(stmt)
            return [row[0] for row in await result.all()]

    async def get_known_items(
        self,
        project_id: str,
    ) -> list[str]:
        """
        获取项目中的已知物品列表。

        Args:
            project_id: 项目 ID

        Returns:
            物品名称列表
        """
        async with SessionLocal() as session:
            stmt = select(CharacterState).where(
                CharacterState.project_id == project_id
            )
            result = await session.execute(stmt)
            scalars_result = await result.scalars()

            states = await scalars_result.all()

            items = set()
            for state in states:
                if state.inventory:
                    items.update(state.inventory)

            return sorted(items)

    async def update_character_state(
        self,
        project_id: str,
        character_name: str,
        updates: dict[str, Any],
    ) -> bool:
        """
        更新角色状态。

        Args:
            project_id: 项目 ID
            character_name: 角色名称
            updates: 更新内容

        Returns:
            是否成功
        """
        async with SessionLocal() as session:
            stmt = select(CharacterState).where(
                CharacterState.project_id == project_id,
                CharacterState.name == character_name,
            )
            result = await session.execute(stmt)
            state = await result.scalar_one_or_none()

            if not state:
                return False

            # 更新字段
            if "realm" in updates:
                state.realm = updates["realm"]
            if "sub_realm" in updates:
                state.sub_realm = updates["sub_realm"]
            if "location" in updates:
                state.location = updates["location"]
            if "health_status" in updates:
                state.health_status = updates["health_status"]
            if "techniques" in updates:
                state.techniques = updates["techniques"]
            if "inventory" in updates:
                state.inventory = updates["inventory"]
            if "last_appeared_chapter" in updates:
                state.last_appeared_chapter = updates["last_appeared_chapter"]

            await session.commit()
            return True

    async def get_all_character_states(
        self,
        project_id: str,
    ) -> list[dict[str, Any]]:
        """
        获取项目中所有角色状态。

        Args:
            project_id: 项目 ID

        Returns:
            所有角色状态列表
        """
        async with SessionLocal() as session:
            stmt = select(CharacterState).where(
                CharacterState.project_id == project_id
            )
            result = await session.execute(stmt)
            scalars_result = await result.scalars()

            states = await scalars_result.all()

            return [
                {
                    "id": state.id,
                    "name": state.name,
                    "realm": state.realm,
                    "sub_realm": state.sub_realm,
                    "location": state.location,
                    "health_status": state.health_status,
                    "techniques": state.techniques or [],
                    "inventory": state.inventory or [],
                    "last_appeared_chapter": state.last_appeared_chapter,
                }
                for state in states
            ]


# 全局服务实例（用于从其他模块调用）
def get_character_state_service() -> CharacterStateService:
    """获取人物状态服务实例。"""
    return CharacterStateService()


# ==================== 状态快照与历史查询功能 ====================

class CharacterStateSnapshotService:
    """角色状态快照服务 - 支持历史查询与状态回溯。"""

    def __init__(self, session: AsyncSession | None = None) -> None:
        self.session = session

    async def create_snapshot(
        self,
        project_id: str,
        character_id: str,
        character_name: str,
        chapter_number: int,
        state_data: dict[str, Any],
        changes: dict[str, Any] | None = None,
    ) -> CharacterStateSnapshot:
        """
        创建角色状态快照。

        Args:
            project_id: 项目 ID
            character_id: 角色 ID
            character_name: 角色名称
            chapter_number: 章节号
            state_data: 状态数据（包含 realm, location, techniques 等）
            changes: 状态变化记录

        Returns:
            创建的快照对象
        """
        async with SessionLocal() as session:
            snapshot = CharacterStateSnapshot(
                id=str(uuid.uuid4()),
                project_id=project_id,
                character_id=character_id,
                character_name=character_name,
                chapter_number=chapter_number,
                realm=state_data.get("realm"),
                sub_realm=state_data.get("sub_realm"),
                location=state_data.get("location"),
                health_status=state_data.get("health_status", "alive"),
                techniques=state_data.get("techniques", []),
                inventory=state_data.get("inventory", []),
                changes=changes,
            )

            session.add(snapshot)
            await session.commit()
            await session.refresh(snapshot)

            logger.info(
                f"创建状态快照: project_id={project_id}, "
                f"character={character_name}, chapter={chapter_number}"
            )

            return snapshot

    async def get_character_snapshots(
        self,
        project_id: str,
        character_id: str | None = None,
        character_name: str | None = None,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """
        获取角色的历史快照列表。

        Args:
            project_id: 项目 ID
            character_id: 角色 ID（可选）
            character_name: 角色名称（可选）
            limit: 返回数量限制

        Returns:
            历史快照列表
        """
        async with SessionLocal() as session:
            query = select(CharacterStateSnapshot).where(
                CharacterStateSnapshot.project_id == project_id
            )

            if character_id:
                query = query.where(CharacterStateSnapshot.character_id == character_id)
            if character_name:
                query = query.where(CharacterStateSnapshot.character_name == character_name)

            query = query.order_by(CharacterStateSnapshot.chapter_number.desc()).limit(limit)
            result = await session.execute(query)
            scalars_result = await result.scalars()

            snapshots = await scalars_result.all()

            return [
                {
                    "id": s.id,
                    "character_id": s.character_id,
                    "character_name": s.character_name,
                    "chapter_number": s.chapter_number,
                    "realm": s.realm,
                    "location": s.location,
                    "health_status": s.health_status,
                    "changes": s.changes,
                    "created_at": s.created_at.isoformat() if s.created_at else None,
                }
                for s in snapshots
            ]

    async def get_state_at_chapter(
        self,
        project_id: str,
        character_name: str,
        chapter_number: int,
    ) -> dict[str, Any] | None:
        """
        获取角色在指定章节的状态。

        Args:
            project_id: 项目 ID
            character_name: 角色名称
            chapter_number: 章节号

        Returns:
            角色状态数据
        """
        async with SessionLocal() as session:
            # 查找最接近但不大于目标章节的快照
            stmt = select(CharacterStateSnapshot).where(
                CharacterStateSnapshot.project_id == project_id,
                CharacterStateSnapshot.character_name == character_name,
                CharacterStateSnapshot.chapter_number <= chapter_number,
            ).order_by(CharacterStateSnapshot.chapter_number.desc()).limit(1)

            result = await session.execute(stmt)
            snapshot = await result.scalar_one_or_none()

            if not snapshot:
                return None

            return {
                "character_id": snapshot.character_id,
                "character_name": snapshot.character_name,
                "chapter_number": snapshot.chapter_number,
                "realm": snapshot.realm,
                "sub_realm": snapshot.sub_realm,
                "location": snapshot.location,
                "health_status": snapshot.health_status,
                "techniques": snapshot.techniques or [],
                "inventory": snapshot.inventory or [],
                "changes": snapshot.changes,
            }

    async def get_state_trajectory(
        self,
        project_id: str,
        character_name: str,
        start_chapter: int | None = None,
        end_chapter: int | None = None,
    ) -> list[dict[str, Any]]:
        """
        获取角色状态变化轨迹。

        Args:
            project_id: 项目 ID
            character_name: 角色名称
            start_chapter: 起始章节号（可选）
            end_chapter: 结束章节号（可选）

        Returns:
            状态变化轨迹列表
        """
        async with SessionLocal() as session:
            query = select(CharacterStateSnapshot).where(
                CharacterStateSnapshot.project_id == project_id,
                CharacterStateSnapshot.character_name == character_name,
            )

            if start_chapter is not None:
                query = query.where(CharacterStateSnapshot.chapter_number >= start_chapter)
            if end_chapter is not None:
                query = query.where(CharacterStateSnapshot.chapter_number <= end_chapter)

            query = query.order_by(CharacterStateSnapshot.chapter_number.asc())
            result = await session.execute(query)
            scalars_result = await result.scalars()

            snapshots = await scalars_result.all()

            trajectory = []
            for s in snapshots:
                trajectory.append({
                    "chapter_number": s.chapter_number,
                    "realm": s.realm,
                    "location": s.location,
                    "health_status": s.health_status,
                    "changes": s.changes,
                    "created_at": s.created_at.isoformat() if s.created_at else None,
                })

            return trajectory

    async def get_relationship_graph(
        self,
        project_id: str,
        chapter_number: int | None = None,
    ) -> dict[str, Any]:
        """
        获取角色关系图。

        Args:
            project_id: 项目 ID
            chapter_number: 章节号（可选，用于获取历史关系图）

        Returns:
            关系图数据（包含 nodes 和 edges）
        """
        async with SessionLocal() as session:
            # 获取所有角色快照
            query = select(CharacterStateSnapshot).where(
                CharacterStateSnapshot.project_id == project_id
            )

            if chapter_number is not None:
                query = query.where(CharacterStateSnapshot.chapter_number <= chapter_number)
                # 获取每个角色的最新快照
                subquery = query.order_by(
                    CharacterStateSnapshot.character_id,
                    CharacterStateSnapshot.chapter_number.desc()
                ).distinct(CharacterStateSnapshot.character_id)
            else:
                # 获取最新快照
                subquery = query.order_by(
                    CharacterStateSnapshot.character_id,
                    CharacterStateSnapshot.chapter_number.desc()
                ).distinct(CharacterStateSnapshot.character_id)

            result = await session.execute(subquery)
            scalars_result = await result.scalars()

            snapshots = await scalars_result.all()

            # 构建节点
            nodes = [
                {
                    "id": s.character_id,
                    "name": s.character_name,
                    "realm": s.realm,
                    "location": s.location,
                    "health_status": s.health_status,
                }
                for s in snapshots
            ]

            # 构建边（关系）- 从 changes 中提取
            edges = []
            for s in snapshots:
                if s.changes and "relationships" in s.changes:
                    relationships = s.changes["relationships"]
                    if isinstance(relationships, dict):
                        for target_id, rel_info in relationships.items():
                            edges.append({
                                "source": s.character_id,
                                "target": target_id,
                                "type": rel_info.get("type", "unknown"),
                                "description": rel_info.get("description", ""),
                            })

            return {
                "nodes": nodes,
                "edges": edges,
                "chapter_number": chapter_number,
                "timestamp": datetime.utcnow().isoformat(),
            }
