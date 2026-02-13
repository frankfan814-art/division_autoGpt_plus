"""人物相关 API 路由。"""

import logging

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_db
from src.schemas.base import ApiResponse, PaginatedResponse
from src.core.exceptions import ErrorCode, AppException
from src.services.character_service import CharacterService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/characters", tags=["characters"])


from pydantic import BaseModel


class CharacterCreate(BaseModel):
    """人物创建请求。"""

    name: str
    description: str | None = None
    role: str = "supporting"  # 主角/配角/反派
    personality: dict | None = None
    background: str | None = None


class CharacterDetail(BaseModel):
    """人物详情。"""

    id: str
    project_id: str
    name: str
    description: str | None
    role: str
    personality: dict | None
    background: str | None
    first_appearance_chapter: int | None
    created_at: str
    updated_at: str


@router.get("/projects/{project_id}", response_model=PaginatedResponse[CharacterDetail])
async def list_characters(
    project_id: str,
    role: str | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """
    获取项目的人物列表。

    Args:
        project_id: 项目 ID
        role: 角色过滤（可选）
        skip: 跳过数量
        limit: 返回数量限制
    """
    service = CharacterService(db)
    items = await service.list_characters(project_id, role, skip, limit)
    return PaginatedResponse(
        items=[
            CharacterDetail(
                id=c.id,
                project_id=c.project_id,
                name=c.name,
                description=c.description,
                role=c.role,
                personality=c.personality,
                background=c.background,
                first_appearance_chapter=c.first_appearance_chapter,
                created_at=str(c.created_at) if c.created_at else None,
                updated_at=str(c.updated_at) if c.updated_at else None,
            )
            for c in items
        ],
        total=len(items),
        page=skip // limit + 1,
        page_size=limit,
    )


@router.get("/{character_id}", response_model=ApiResponse[CharacterDetail])
async def get_character(
    character_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    获取人物详情。

    Args:
        character_id: 人物 ID
    """
    service = CharacterService(db)
    character = await service.get_character(character_id)
    if not character:
        raise AppException(
            code=ErrorCode.CHARACTER_NOT_FOUND,
            message="人物不存在",
        )
    return ApiResponse(
        data=CharacterDetail(
            id=character.id,
            project_id=character.project_id,
            name=character.name,
            description=character.description,
            role=character.role,
            personality=character.personality,
            background=character.background,
            first_appearance_chapter=character.first_appearance_chapter,
            created_at=str(character.created_at) if character.created_at else None,
            updated_at=str(character.updated_at) if character.updated_at else None,
        )
    )


@router.post("/projects/{project_id}")
async def create_character(
    project_id: str,
    data: CharacterCreate,
    db: AsyncSession = Depends(get_db),
):
    """
    创建新人物。

    Args:
        project_id: 项目 ID
        data: 人物创建数据
    """
    service = CharacterService(db)
    character = await service.create_character(project_id, data.model_dump())
    return ApiResponse(
        data=CharacterDetail(
            id=character.id,
            project_id=character.project_id,
            name=character.name,
            description=character.description,
            role=character.role,
            personality=character.personality,
            background=character.background,
            first_appearance_chapter=character.first_appearance_chapter,
            created_at=str(character.created_at) if character.created_at else None,
            updated_at=str(character.updated_at) if character.updated_at else None,
        )
    )


@router.put("/{character_id}")
async def update_character(
    character_id: str,
    data: dict,
    db: AsyncSession = Depends(get_db),
):
    """
    更新人物信息。

    Args:
        character_id: 人物 ID
        data: 更新数据
    """
    service = CharacterService(db)
    character = await service.update_character(character_id, data)
    return ApiResponse(
        data=CharacterDetail(
            id=character.id,
            project_id=character.project_id,
            name=character.name,
            description=character.description,
            role=character.role,
            personality=character.personality,
            background=character.background,
            first_appearance_chapter=character.first_appearance_chapter,
            created_at=str(character.created_at) if character.created_at else None,
            updated_at=str(character.updated_at) if character.updated_at else None,
        )
    )


@router.delete("/{character_id}")
async def delete_character(
    character_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    删除人物（软删除）。

    Args:
        character_id: 人物 ID
    """
    service = CharacterService(db)
    await service.delete_character(character_id)
    return ApiResponse(success=True, data={"deleted": True})


@router.get("/{character_id}/state")
async def get_character_state(
    character_id: str,
    chapter_number: int | None = None,
    db: AsyncSession = Depends(get_db),
):
    """
    获取人物状态（特定章节或最新）。

    Args:
        character_id: 人物 ID
        chapter_number: 章节号（可选，不传则获取最新）
    """
    service = CharacterService(db)
    state = await service.get_character_state(character_id, chapter_number)
    if not state:
        raise AppException(
            code=ErrorCode.NOT_FOUND,
            message="人物状态不存在",
        )
    return ApiResponse(
        data={
            "id": state.id,
            "character_id": state.character_id,
            "name": state.name,
            "realm": state.realm,
            "sub_realm": state.sub_realm,
            "location": state.location,
            "health_status": state.health_status,
            "techniques": state.techniques,
            "inventory": state.inventory,
            "last_appeared_chapter": state.last_appeared_chapter,
        }
    )
