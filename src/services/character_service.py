"""人物服务 - CRUD 与状态查询。"""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import AppException, ErrorCode
from src.models.character import Character
from src.models.character_state import CharacterState


class CharacterService:
    """人物服务。"""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def list_characters(
        self,
        project_id: str,
        role: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> list[Character]:
        query = (
            select(Character)
            .where(Character.project_id == project_id)
            .where(Character.deleted_at.is_(None))
        )
        if role:
            query = query.where(Character.role == role)
        query = query.offset(skip).limit(limit)
        result = await self.db.execute(query)
        scalars_result = await result.scalars()
        return list(await scalars_result.all())

    async def get_character(self, character_id: str) -> Character | None:
        result = await self.db.execute(
            select(Character)
            .where(Character.id == character_id)
            .where(Character.deleted_at.is_(None))
        )
        return await result.scalar_one_or_none()

    async def create_character(self, project_id: str, data: dict[str, Any]) -> Character:
        character = Character(
            id=str(uuid.uuid4()),
            project_id=project_id,
            name=data.get("name"),
            description=data.get("description"),
            role=data.get("role", "supporting"),
            personality=data.get("personality"),
            background=data.get("background"),
            first_appearance_chapter=data.get("first_appearance_chapter"),
        )
        self.db.add(character)
        await self.db.commit()
        await self.db.refresh(character)
        return character

    async def update_character(self, character_id: str, data: dict[str, Any]) -> Character:
        character = await self.get_character(character_id)
        if not character:
            raise AppException(ErrorCode.CHARACTER_NOT_FOUND, "人物不存在")

        for field, value in data.items():
            if hasattr(character, field):
                setattr(character, field, value)
        character.updated_at = datetime.utcnow()
        await self.db.commit()
        await self.db.refresh(character)
        return character

    async def delete_character(self, character_id: str) -> None:
        character = await self.get_character(character_id)
        if not character:
            raise AppException(ErrorCode.CHARACTER_NOT_FOUND, "人物不存在")
        character.deleted_at = datetime.utcnow()
        await self.db.commit()

    async def get_character_state(
        self,
        character_id: str,
        chapter_number: int | None = None,
    ) -> CharacterState | None:
        query = select(CharacterState).where(CharacterState.character_id == character_id)
        if chapter_number:
            query = query.where(CharacterState.last_appeared_chapter == chapter_number)
        query = query.order_by(CharacterState.created_at.desc())
        result = await self.db.execute(query)
        return await result.scalar_one_or_none()
