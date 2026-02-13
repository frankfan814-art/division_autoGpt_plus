"""API 依赖注入模块。"""

import logging
from typing import AsyncGenerator
from sqlalchemy import select

from fastapi import Depends, Header

from src.db.session import get_session, AsyncSessionWrapper
from src.models.user import User
from src.services.project_service import ProjectService
from src.services.engine_service import EngineService
from src.utils.security import decode_access_token
from src.core.api_key import get_api_key_service
from src.core.exceptions import (
    UnauthorizedException,
    ForbiddenException,
    AppException,
    ErrorCode,
)

logger = logging.getLogger(__name__)


async def get_db() -> AsyncGenerator[AsyncSessionWrapper, None]:
    """
    获取数据库会话。

    用于 FastAPI 依赖注入，自动管理会话生命周期。
    """
    async with get_session() as session:
        try:
            yield session
        except Exception:
            # 让异常向上传播，会话会在 get_session 的 async with 块结束时自动清理
            raise
        finally:
            # 确保会话在使用后正确关闭
            # 注意：实际的会话关闭由 get_session() 中的 async with 处理
            pass


async def get_current_user(
    authorization: str | None = Header(None),
    db: AsyncSessionWrapper = Depends(get_db),
) -> User | None:
    """
    获取当前认证用户（JWT Token）。

    Args:
        authorization: Authorization header (Bearer token)
        db: 数据库会话

    Returns:
        User 实例，未认证返回 None
    """
    if authorization is None:
        return None

    if not authorization.startswith("Bearer "):
        return None

    token = authorization[7:]

    # 解码 JWT token
    payload = decode_access_token(token)
    if payload is None:
        return None

    username: str | None = payload.get("sub")
    user_id: str | None = payload.get("user_id")

    if username is None or user_id is None:
        return None

    # 从数据库获取用户
    result = await db.execute(
        select(User).where(User.id == user_id)
    )
    user = await result.scalar_one_or_none()
    return user


async def get_current_user_by_api_key(
    x_api_key: str | None = Header(None, description="API Key"),
    authorization: str | None = Header(None, description="Bearer Token"),
    db: AsyncSessionWrapper = Depends(get_db),
) -> User:
    """
    通过 API Key 或 JWT Token 获取当前用户。

    优先级: API Key > JWT Token

    Args:
        x_api_key: X-API-Key header
        authorization: Authorization header (Bearer token)
        db: 数据库会话

    Returns:
        当前用户

    Raises:
        UnauthorizedException: 认证失败
    """
    # 优先尝试 API Key 认证
    if x_api_key:
        api_key_service = get_api_key_service()
        user = await api_key_service.validate_api_key(db, x_api_key)
        if user:
            return user
        else:
            raise UnauthorizedException(
                message="Invalid or expired API Key",
                details={"auth_method": "api_key"},
            )

    # 回退到 JWT Token 认证
    if authorization and authorization.startswith("Bearer "):
        user = await get_current_user(authorization=authorization, db=db)
        if user:
            return user

    raise UnauthorizedException(
        message="Authentication required",
        details={"auth_methods": ["api_key", "bearer_token"]},
    )


async def require_auth(
    user: User | None = Depends(get_current_user),
) -> User:
    """
    要求用户认证（仅 JWT）。

    Raises:
        UnauthorizedException: 用户未认证时抛出 401

    Returns:
        User 实例
    """
    if user is None:
        raise UnauthorizedException(
            message="需要认证访问此资源",
            details={"auth_type": "bearer_token"},
        )
    return user


async def require_auth_any(
    user: User = Depends(get_current_user_by_api_key),
) -> User:
    """
    要求用户认证（API Key 或 JWT）。

    Raises:
        UnauthorizedException: 用户未认证时抛出 401

    Returns:
        User 实例
    """
    return user


async def require_active_user(
    user: User = Depends(require_auth_any),
) -> User:
    """
    要求用户已激活。

    Raises:
        ForbiddenException: 用户未激活时抛出 403

    Returns:
        User 实例
    """
    if not user.is_active:
        raise ForbiddenException(
            message="用户已被禁用",
            details={"user_id": str(user.id)},
        )
    return user


async def require_superuser(
    user: User = Depends(require_active_user),
) -> User:
    """
    要求超级用户权限。

    Raises:
        ForbiddenException: 非超级用户时抛出 403

    Returns:
        User 实例
    """
    if not user.is_superuser:
        raise ForbiddenException(
            message="需要超级用户权限",
            details={"user_id": str(user.id)},
        )
    return user


async def get_project_service(
    db: AsyncSessionWrapper = Depends(get_db),
) -> ProjectService:
    """获取项目服务实例。"""
    return ProjectService(db)


async def get_engine_service(
    db: AsyncSessionWrapper = Depends(get_db),
) -> EngineService:
    """获取引擎服务实例。"""
    return EngineService(db)


async def get_optional_current_user(
    authorization: str | None = Header(None),
    x_api_key: str | None = Header(None),
    db: AsyncSessionWrapper = Depends(get_db),
) -> User | None:
    """
    获取当前用户（可选）。

    支持两种认证方式：
    1. X-API-Key header
    2. Authorization: Bearer <token> header

    Args:
        authorization: Authorization header
        x_api_key: API Key header
        db: 数据库会话

    Returns:
        User 实例，未认证返回 None
    """
    # 先尝试 API Key
    if x_api_key:
        api_key_service = get_api_key_service()
        try:
            user = await api_key_service.validate_api_key(db, x_api_key)
            if user:
                return user
        except Exception as e:
            # API Key 验证失败，记录日志但不中断，继续尝试 JWT
            logger.debug(f"API Key validation failed: {e}")

    # 再尝试 JWT
    if authorization:
        return await get_current_user(authorization=authorization, db=db)

    return None


async def verify_project_ownership(
    project_id: str,
    user: User = Depends(require_active_user),
    db: AsyncSessionWrapper = Depends(get_db),
) -> str:
    """
    验证用户是否有权访问指定项目，返回 project_id。

    权限规则：
    1. 超级用户可以访问所有项目
    2. 普通用户只能访问自己创建的项目（owner_id 匹配）

    Args:
        project_id: 项目 ID
        user: 当前用户
        db: 数据库会话

    Returns:
        验证通过的项目 ID

    Raises:
        NotFoundException: 项目不存在
        ForbiddenException: 无权访问该项目
    """
    from src.models.project import Project

    # 查询项目
    result = await db.execute(
        select(Project).where(Project.id == project_id)
    )
    project = await result.scalar_one_or_none()

    if project is None:
        raise AppException(
            code=ErrorCode.PROJECT_NOT_FOUND,
            message="项目不存在",
            details={"project_id": project_id},
        )

    # 超级用户可以访问所有项目
    if user.is_superuser:
        return project_id

    # 普通用户检查所有权
    if project.owner_id is None or str(project.owner_id) != str(user.id):
        raise ForbiddenException(
            message="无权访问此项目",
            details={
                "project_id": project_id,
                "user_id": str(user.id),
            },
        )

    return project_id


async def verify_project_ownership_or_superuser(
    project_id: str,
    user: User = Depends(require_active_user),
    db: AsyncSessionWrapper = Depends(get_db),
) -> str:
    """
    验证用户是否有权访问指定项目（超级用户或项目所有者）。

    这是 verify_project_ownership 的别名，用于代码可读性。

    Args:
        project_id: 项目 ID
        user: 当前用户
        db: 数据库会话

    Returns:
        验证通过的项目 ID

    Raises:
        NotFoundException: 项目不存在
        ForbiddenException: 无权访问该项目
    """
    return await verify_project_ownership(project_id, user, db)


def create_project_ownership_dependency():
    """
    创建项目所有权验证的依赖工厂函数。

    用于需要验证项目访问权限的路由。

    使用方法:
        @router.get("/{project_id}")
        async def get_project(
            project_id: str = Depends(create_project_ownership_dependency()),
            db: AsyncSession = Depends(get_db),
        ):
            ...
    """
    return Depends(verify_project_ownership)
