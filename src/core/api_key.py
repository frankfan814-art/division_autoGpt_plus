"""API Key 认证模块。"""

import secrets
import logging
from datetime import datetime, timedelta
from typing import AsyncGenerator

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import Header, HTTPException, status

from src.models.user import User
from src.core.exceptions import ErrorCode, UnauthorizedException, ForbiddenException
from src.config import settings

logger = logging.getLogger(__name__)


class APIKeyService:
    """API Key 服务。"""

    @staticmethod
    def generate_api_key() -> str:
        """
        生成新的 API Key。

        Returns:
            API Key 字符串（格式: ak_<random>）
        """
        random_bytes = secrets.token_bytes(32)
        key_suffix = secrets.token_urlsafe(32)
        return f"ak_{key_suffix}"

    @staticmethod
    def hash_api_key(api_key: str) -> str:
        """
        对 API Key 进行哈希（用于存储）。

        Args:
            api_key: API Key

        Returns:
            哈希后的 API Key
        """
        import hashlib

        return hashlib.sha256(api_key.encode()).hexdigest()

    async def create_api_key(
        self,
        db: AsyncSession,
        user_id: str,
        name: str | None = None,
        expires_in_days: int | None = None,
    ) -> str:
        """
        为用户创建 API Key。

        Args:
            db: 数据库会话
            user_id: 用户 ID
            name: API Key 名称（可选）
            expires_in_days: 过期天数（可选，默认永不过期）

        Returns:
            新生成的 API Key（仅此一次可返回明文）
        """
        # 生成 API Key
        api_key = self.generate_api_key()
        hashed_key = self.hash_api_key(api_key)

        # 计算过期时间
        expires_at = None
        if expires_in_days:
            expires_at = datetime.utcnow() + timedelta(days=expires_in_days)

        # 更新用户记录
        result = await db.execute(
            select(User).where(User.id == user_id)
        )
        user = await result.scalar_one_or_none()

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        user.api_key = hashed_key
        user.api_key_expires_at = expires_at  # 现在直接存储 datetime 对象

        await db.commit()

        logger.info(f"Created API key for user {user_id}")

        return api_key

    async def revoke_api_key(
        self,
        db: AsyncSession,
        user_id: str,
    ) -> None:
        """
        撤销用户的 API Key。

        Args:
            db: 数据库会话
            user_id: 用户 ID
        """
        result = await db.execute(
            select(User).where(User.id == user_id)
        )
        user = await result.scalar_one_or_none()

        if user:
            user.api_key = None
            user.api_key_expires_at = None
            await db.commit()
            logger.info(f"Revoked API key for user {user_id}")

    async def validate_api_key(
        self,
        db: AsyncSession,
        api_key: str,
    ) -> User | None:
        """
        验证 API Key 并返回用户。

        Args:
            db: 数据库会话
            api_key: API Key

        Returns:
            用户对象，验证失败返回 None
        """
        if not api_key:
            return None

        # 检查格式
        if not api_key.startswith("ak_"):
            return None

        # 哈希后查询
        hashed_key = self.hash_api_key(api_key)

        result = await db.execute(
            select(User).where(User.api_key == hashed_key)
        )
        user = await result.scalar_one_or_none()

        if not user:
            return None

        # 检查是否过期
        if user.api_key_expires_at:
            # api_key_expires_at 现在是 DateTime 类型，直接比较
            if datetime.utcnow() > user.api_key_expires_at:
                logger.warning(f"API key expired for user {user.id}")
                return None

        # 检查用户是否激活
        if not user.is_active:
            return None

        return user

    def rotate_api_key(self, old_key: str) -> str:
        """
        轮换 API Key（撤销旧的，生成新的）。

        Args:
            old_key: 旧的 API Key

        Returns:
            新的 API Key
        """
        # 生成新 key
        new_key = self.generate_api_key()
        logger.info("Rotated API key")
        return new_key


# 全局服务实例
_api_key_service: APIKeyService | None = None


def get_api_key_service() -> APIKeyService:
    """获取 API Key 服务实例。"""
    global _api_key_service
    if _api_key_service is None:
        _api_key_service = APIKeyService()
    return _api_key_service


async def get_current_user_by_api_key(
    x_api_key: str | None = Header(None, description="API Key"),
    authorization: str | None = Header(None, description="Bearer Token"),
    db: AsyncSession = None,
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
    if db is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database session not available",
        )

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
        from src.api.dependencies import get_current_user

        user = await get_current_user(authorization=authorization, db=db)
        if user:
            return user

    raise UnauthorizedException(
        message="Authentication required",
        details={"auth_methods": ["api_key", "bearer_token"]},
    )
