"""认证相关 API 路由。"""

import logging
import uuid
from datetime import timedelta
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from fastapi import APIRouter, Depends

from src.api.dependencies import get_db, get_current_user
from src.config import settings
from src.models.user import User
from src.schemas.base import ApiResponse
from src.schemas.user import UserCreate, UserLogin, Token, UserDetail
from src.utils.security import (
    create_access_token,
    verify_password,
    get_password_hash,
)
from src.core.exceptions import ErrorCode, AppException
from src.core.api_key import get_api_key_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["auth"])


def _user_to_detail(user: User) -> UserDetail:
    """将 User 模型转换为 UserDetail schema。"""
    return UserDetail(
        id=str(user.id),
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        is_active=user.is_active,
        is_superuser=user.is_superuser,
        created_at=str(user.created_at) if user.created_at else None,
        updated_at=str(user.updated_at) if user.updated_at else None,
    )


@router.post("/register", response_model=ApiResponse[Token])
async def register(
    data: UserCreate,
    db: AsyncSession = Depends(get_db),
):
    """
    用户注册。

    Args:
        data: 用户注册数据
        db: 数据库会话
    """
    # 检查用户名是否已存在
    result = await db.execute(
        select(User).where(User.username == data.username)
    )
    if await result.scalar_one_or_none():
        raise AppException(
            code=ErrorCode.USER_ALREADY_EXISTS,
            message="用户名已被注册",
        )

    # 检查邮箱是否已存在
    result = await db.execute(
        select(User).where(User.email == data.email)
    )
    if await result.scalar_one_or_none():
        raise AppException(
            code=ErrorCode.USER_ALREADY_EXISTS,
            message="邮箱已被注册",
        )

    # 创建用户
    user = User(
        id=str(uuid.uuid4()),
        username=data.username,
        email=data.email,
        hashed_password=get_password_hash(data.password),
        full_name=data.full_name,
        is_active=True,
        is_superuser=False,
    )

    db.add(user)
    await db.commit()
    await db.refresh(user)

    # 生成 token
    access_token = create_access_token(
        data={"sub": user.username, "user_id": str(user.id)}
    )

    return ApiResponse(
        data=Token(
            access_token=access_token,
            token_type="bearer",
            user=_user_to_detail(user),
        )
    )


@router.post("/login", response_model=ApiResponse[Token])
async def login(
    data: UserLogin,
    db: AsyncSession = Depends(get_db),
):
    """
    用户登录。

    Args:
        data: 登录数据
        db: 数据库会话
    """
    # 查找用户（支持用户名或邮箱登录）
    result = await db.execute(
        select(User).where(
            (User.username == data.username) | (User.email == data.username)
        )
    )
    user = await result.scalar_one_or_none()

    # 验证用户存在且密码正确
    if not user or not verify_password(data.password, user.hashed_password):
        raise AppException(
            code=ErrorCode.INVALID_CREDENTIALS,
            message="用户名或密码错误",
        )

    # 检查用户是否激活
    if not user.is_active:
        raise AppException(
            code=ErrorCode.FORBIDDEN,
            message="用户已被禁用",
        )

    # 生成 token
    access_token = create_access_token(
        data={"sub": user.username, "user_id": str(user.id)}
    )

    return ApiResponse(
        data=Token(
            access_token=access_token,
            token_type="bearer",
            user=_user_to_detail(user),
        )
    )


@router.post("/refresh", response_model=ApiResponse[Token])
async def refresh_token(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    刷新 Token。

    Args:
        current_user: 当前用户
        db: 数据库会话
    """
    # 重新生成 token
    access_token = create_access_token(
        data={"sub": current_user.username, "user_id": str(current_user.id)}
    )

    return ApiResponse(
        data=Token(
            access_token=access_token,
            token_type="bearer",
            user=_user_to_detail(current_user),
        )
    )


@router.get("/me", response_model=ApiResponse[UserDetail])
async def get_current_user_info(
    current_user: User = Depends(get_current_user),
):
    """
    获取当前用户信息。

    Args:
        current_user: 当前用户
    """
    return ApiResponse(data=_user_to_detail(current_user))


@router.post("/api-keys", response_model=ApiResponse[dict])
async def create_api_key(
    name: str | None = None,
    expires_in_days: int | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    创建新的 API Key。

    Args:
        name: API Key 名称（可选）
        expires_in_days: 过期天数（可选，默认永不过期）
        current_user: 当前用户
        db: 数据库会话

    Returns:
        新创建的 API Key（仅此一次返回明文）
    """
    api_key_service = get_api_key_service()

    # 生成 API Key
    api_key = await api_key_service.create_api_key(
        db=db,
        user_id=str(current_user.id),
        name=name,
        expires_in_days=expires_in_days,
    )

    return ApiResponse(
        data={
            "apiKey": api_key,
            "name": name,
            "expiresAt": current_user.api_key_expires_at,
        }
    )


@router.delete("/api-keys", response_model=ApiResponse[dict])
async def revoke_api_key(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    撤销当前的 API Key。

    Args:
        current_user: 当前用户
        db: 数据库会话

    Returns:
        撤销结果
    """
    api_key_service = get_api_key_service()
    await api_key_service.revoke_api_key(db=db, user_id=str(current_user.id))

    return ApiResponse(data={"revoked": True})


@router.get("/api-keys", response_model=ApiResponse[dict])
async def get_api_key_info(
    current_user: User = Depends(get_current_user),
):
    """
    获取当前 API Key 信息（不含实际 Key）。

    Args:
        current_user: 当前用户

    Returns:
        API Key 信息
    """
    return ApiResponse(
        data={
            "hasApiKey": current_user.api_key is not None,
            "expiresAt": current_user.api_key_expires_at,
        }
    )
