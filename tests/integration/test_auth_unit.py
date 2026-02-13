"""认证模块单元测试。"""

import pytest
from datetime import datetime, timedelta
from uuid import uuid4

from src.utils.security import (
    verify_password,
    get_password_hash,
    create_access_token,
    decode_access_token,
)
from src.models.user import User, APIKey
from src.api.dependencies import get_current_user, require_auth, require_active_user, get_current_user_by_api_key
from src.core.api_key import APIKeyService
from src.config import settings


class TestPasswordSecurity:
    """密码安全测试。"""

    def test_password_hashing(self):
        """测试密码哈希。"""
        password = "test_password_123"
        hashed = get_password_hash(password)

        assert hashed != password
        assert len(hashed) > 50  # bcrypt 哈希应该很长

    def test_password_verification_success(self):
        """测试密码验证成功。"""
        password = "correct_password"
        hashed = get_password_hash(password)

        assert verify_password(password, hashed) is True

    def test_password_verification_failure(self):
        """测试密码验证失败。"""
        password = "correct_password"
        wrong_password = "wrong_password"
        hashed = get_password_hash(password)

        assert verify_password(wrong_password, hashed) is False

    def test_different_passwords_different_hashes(self):
        """测试不同密码产生不同哈希（salt）。"""
        password1 = "password123"
        password2 = "password456"

        hash1 = get_password_hash(password1)
        hash2 = get_password_hash(password2)

        assert hash1 != hash2

    def test_same_password_different_hashes(self):
        """测试相同密码产生不同哈希（每次哈希都不同）。"""
        password = "same_password"

        hash1 = get_password_hash(password)
        hash2 = get_password_hash(password)

        # bcrypt 每次生成不同的 salt
        assert hash1 != hash2
        # 但都应该能验证
        assert verify_password(password, hash1)
        assert verify_password(password, hash2)


class TestTokenSecurity:
    """Token 安全测试。"""

    def test_create_token(self):
        """测试创建 Token。"""
        data = {"sub": "testuser", "userId": str(uuid4())}
        token = create_access_token(data)

        assert isinstance(token, str)
        assert len(token) > 100  # JWT token 应该很长

    def test_create_token_with_expiration(self):
        """测试创建带过期时间的 Token。"""
        data = {"sub": "testuser"}
        expires = timedelta(hours=2)
        token = create_access_token(data, expires)

        assert isinstance(token, str)

    def test_decode_valid_token(self):
        """测试解码有效 Token。"""
        data = {"sub": "testuser", "userId": str(uuid4())}
        token = create_access_token(data)

        payload = decode_access_token(token)

        assert payload is not None
        assert payload["sub"] == "testuser"
        assert "userId" in payload
        assert "exp" in payload

    def test_decode_invalid_token(self):
        """测试解码无效 Token。"""
        invalid_token = "invalid.token.string"

        payload = decode_access_token(invalid_token)

        assert payload is None

    def test_decode_empty_token(self):
        """测试解码空 Token。"""
        payload = decode_access_token("")

        assert payload is None

    def test_token_expiration(self):
        """测试 Token 过期。"""
        # 创建一个已过期的 token
        data = {"sub": "testuser"}
        expires = timedelta(seconds=-1)  # 已经过期
        token = create_access_token(data, expires)

        payload = decode_access_token(token)

        # 过期的 token 应该解码失败
        assert payload is None


class TestUserModel:
    """用户模型测试。"""

    def test_user_creation(self):
        """测试用户创建。"""
        user = User(
            id=str(uuid4()),
            username="testuser",
            email="test@example.com",
            hashed_password=get_password_hash("password123"),
            is_active=True,
            is_superuser=False,
        )

        assert user.username == "testuser"
        assert user.email == "test@example.com"
        assert user.is_active is True
        assert user.is_superuser is False

    def test_user_default_values(self):
        """测试用户默认值。"""
        user_id = str(uuid4())
        user = User(
            id=user_id,
            username="testuser",
            email="test@example.com",
            hashed_password=get_password_hash("password123"),
        )

        assert user.is_active is True  # 默认激活
        assert user.is_superuser is False  # 默认普通用户

    def test_superuser_flag(self):
        """测试超级用户标识。"""
        admin = User(
            id=str(uuid4()),
            username="admin",
            email="admin@example.com",
            hashed_password=get_password_hash("admin123"),
            is_superuser=True,
        )

        assert admin.is_superuser is True


@pytest.mark.asyncio
class TestAuthDependencies:
    """认证依赖测试。"""

    async def test_get_current_user_without_auth(self, db_session):
        """测试无认证时获取当前用户。"""
        from fastapi import Request

        # 没有 Authorization header
        request = Request(
            scope={
                "type": "http",
                "headers": [],
            }
        )

        user = await get_current_user(
            authorization=None,
            db=db_session,
        )

        assert user is None

    async def test_get_current_user_with_invalid_token(self, db_session):
        """测试使用无效 Token 获取当前用户。"""
        user = await get_current_user(
            authorization="Bearer invalid_token",
            db=db_session,
        )

        assert user is None

    async def test_get_current_user_with_valid_token(self, db_session):
        """测试使用有效 Token 获取当前用户。"""
        # 创建测试用户
        user_id = str(uuid4())
        user = User(
            id=user_id,
            username="testuser",
            email="test@example.com",
            hashed_password=get_password_hash("password123"),
            is_active=True,
        )
        db_session.add(user)
        await db_session.commit()

        # 创建 token
        token = create_access_token(
            {"sub": "testuser", "userId": user_id}
        )

        # 验证用户
        result = await get_current_user(
            authorization=f"Bearer {token}",
            db=db_session,
        )

        assert result is not None
        assert result.id == user_id
        assert result.username == "testuser"

    async def test_require_auth_without_user(self, db_session):
        """测试无用户时要求认证。"""
        from fastapi import HTTPException

        with pytest.raises(HTTPException) as exc_info:
            await require_auth(user=None)

        assert exc_info.value.status_code == 401

    async def test_require_auth_with_user(self, db_session):
        """测试有用户时要求认证。"""
        user = User(
            id=str(uuid4()),
            username="testuser",
            email="test@example.com",
            hashed_password=get_password_hash("password123"),
            is_active=True,
        )

        result = await require_auth(user=user)

        assert result is not None
        assert result.username == "testuser"

    async def test_require_active_user_with_inactive(self, db_session):
        """测试非激活用户要求激活。"""
        from fastapi import HTTPException

        user = User(
            id=str(uuid4()),
            username="inactive_user",
            email="inactive@example.com",
            hashed_password=get_password_hash("password123"),
            is_active=False,  # 非激活
        )

        with pytest.raises(HTTPException) as exc_info:
            await require_active_user(user=user)

        assert exc_info.value.status_code == 403

    async def test_require_active_user_with_active(self, db_session):
        """测试激活用户通过验证。"""
        user = User(
            id=str(uuid4()),
            username="active_user",
            email="active@example.com",
            hashed_password=get_password_hash("password123"),
            is_active=True,
        )

        result = await require_active_user(user=user)

        assert result is not None
        assert result.username == "active_user"


class TestAuthSchemas:
    """认证 Schema 测试。"""

    def test_user_create_schema(self):
        """测试用户创建 Schema。"""
        from src.schemas.user import UserCreate

        data = UserCreate(
            username="testuser",
            email="test@example.com",
            password="password123",
            full_name="Test User",
        )

        assert data.username == "testuser"
        assert data.email == "test@example.com"

    def test_user_login_schema(self):
        """测试用户登录 Schema。"""
        from src.schemas.user import UserLogin

        data = UserLogin(
            username="testuser",
            password="password123",
        )

        assert data.username == "testuser"

    def test_token_schema(self):
        """测试 Token Schema。"""
        from src.schemas.user import Token, UserDetail

        user_detail = UserDetail(
            id=str(uuid4()),
            username="testuser",
            email="test@example.com",
            is_active=True,
            is_superuser=False,
        )

        token = Token(
            access_token="test_token",
            token_type="bearer",
            user=user_detail,
        )

        assert token.access_token == "test_token"
        assert token.token_type == "bearer"
        assert token.user.username == "testuser"


@pytest.mark.asyncio
class TestAPIKeyAuth:
    """API Key 认证测试。"""

    async def test_api_key_generation(self):
        """测试 API Key 生成。"""
        service = APIKeyService()
        api_key = service.generate_api_key()

        assert api_key.startswith("ak_")
        assert len(api_key) > 40

    async def test_api_key_hashing(self):
        """测试 API Key 哈希。"""
        service = APIKeyService()
        api_key = "ak_test123456789"
        hashed = service.hash_api_key(api_key)

        assert hashed != api_key
        assert len(hashed) == 64  # SHA256 hex length

    async def test_create_api_key(self, db_session):
        """测试创建 API Key。"""
        # 创建用户
        user_id = str(uuid4())
        user = User(
            id=user_id,
            username="testuser",
            email="test@example.com",
            hashed_password=get_password_hash("password123"),
            is_active=True,
        )
        db_session.add(user)
        await db_session.commit()

        # 创建 API Key
        service = APIKeyService()
        api_key, key_record = await service.create_api_key(
            db=db_session,
            user_id=user_id,
            name="测试 Key",
        )

        assert api_key.startswith("ak_")
        assert key_record.user_id == user_id
        assert key_record.name == "测试 Key"
        assert key_record.is_active is True

    async def test_validate_api_key(self, db_session):
        """测试验证 API Key。"""
        # 创建用户
        user_id = str(uuid4())
        user = User(
            id=user_id,
            username="testuser",
            email="test@example.com",
            hashed_password=get_password_hash("password123"),
            is_active=True,
        )
        db_session.add(user)
        await db_session.commit()

        # 创建 API Key
        service = APIKeyService()
        api_key, _ = await service.create_api_key(
            db=db_session,
            user_id=user_id,
            name="测试 Key",
        )

        # 验证 API Key
        validated_user = await service.validate_api_key(db_session, api_key)

        assert validated_user is not None
        assert validated_user.id == user_id

    async def test_validate_invalid_api_key(self, db_session):
        """测试验证无效 API Key。"""
        service = APIKeyService()

        result = await service.validate_api_key(
            db_session,
            "ak_invalid_key_12345"
        )

        assert result is None

    async def test_revoke_api_key(self, db_session):
        """测试撤销 API Key。"""
        # 创建用户
        user_id = str(uuid4())
        user = User(
            id=user_id,
            username="testuser",
            email="test@example.com",
            hashed_password=get_password_hash("password123"),
            is_active=True,
        )
        db_session.add(user)
        await db_session.commit()

        # 创建 API Key
        service = APIKeyService()
        api_key, key_record = await service.create_api_key(
            db=db_session,
            user_id=user_id,
            name="测试 Key",
        )

        # 撤销
        await service.revoke_api_key(db_session, key_record.id)

        # 验证已撤销
        validated_user = await service.validate_api_key(db_session, api_key)
        assert validated_user is None

    async def test_get_current_user_by_api_key(self, db_session):
        """测试通过 API Key 获取用户。"""
        # 创建用户
        user_id = str(uuid4())
        user = User(
            id=user_id,
            username="testuser",
            email="test@example.com",
            hashed_password=get_password_hash("password123"),
            is_active=True,
        )
        db_session.add(user)
        await db_session.commit()

        # 创建 API Key
        service = APIKeyService()
        api_key, _ = await service.create_api_key(
            db=db_session,
            user_id=user_id,
            name="测试 Key",
        )

        # 验证
        result = await get_current_user_by_api_key(
            api_key=api_key,
            db=db_session,
        )

        assert result is not None
        assert result.id == user_id

    async def test_api_key_expiration(self, db_session):
        """测试 API Key 过期。"""
        from datetime import datetime, timedelta

        # 创建用户
        user_id = str(uuid4())
        user = User(
            id=user_id,
            username="testuser",
            email="test@example.com",
            hashed_password=get_password_hash("password123"),
            is_active=True,
        )
        db_session.add(user)
        await db_session.commit()

        # 创建已过期的 API Key
        service = APIKeyService()
        api_key, key_record = await service.create_api_key(
            db=db_session,
            user_id=user_id,
            name="过期 Key",
            expires_at=datetime.utcnow() - timedelta(days=1),
        )

        # 验证应该失败
        validated_user = await service.validate_api_key(db_session, api_key)
        assert validated_user is None

    async def test_api_key_last_used(self, db_session):
        """测试 API Key 最后使用时间更新。"""
        # 创建用户
        user_id = str(uuid4())
        user = User(
            id=user_id,
            username="testuser",
            email="test@example.com",
            hashed_password=get_password_hash("password123"),
            is_active=True,
        )
        db_session.add(user)
        await db_session.commit()

        # 创建 API Key
        service = APIKeyService()
        api_key, key_record = await service.create_api_key(
            db=db_session,
            user_id=user_id,
            name="测试 Key",
        )

        # 验证（会更新 last_used_at）
        await service.validate_api_key(db_session, api_key)
        await db_session.refresh(key_record)

        assert key_record.last_used_at is not None
