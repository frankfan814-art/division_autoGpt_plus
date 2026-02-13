"""安全工具模块。

安全修复:
- 强制使用 argon2 密码哈希算法
- 如果 argon2 不可用则抛出错误，而不是降级到不安全的算法
- argon2 是目前最安全的密码哈希算法，抗 GPU/ASIC 破解
"""

from jose import jwt
from datetime import datetime, timedelta
from typing import Any

from passlib.context import CryptContext

from src.config import settings

# 安全修复: 强制使用 argon2，不安全的降级已被移除
# argon2 是 Password Hashing Competition 的获胜者
# 安装: pip install argon2-cffi
_ARGON2_AVAILABLE = False
try:
    import argon2  # noqa: F401
    _ARGON2_AVAILABLE = True
except ImportError:
    pass

if not _ARGON2_AVAILABLE:
    # 检查环境，生产环境必须安装 argon2
    if settings.APP_ENV in ("prod", "production", "staging"):
        raise RuntimeError(
            "生产环境必须安装 argon2-cffi 包！\n"
            "请执行: pip install argon2-cffi\n"
            "argon2 是目前最安全的密码哈希算法。"
        )
    else:
        # 开发环境给出警告，但允许启动
        import warnings
        warnings.warn(
            "\n"
            "========================================\n"
            "安全警告: argon2-cffi 未安装！\n"
            "========================================\n"
            "密码将使用 bcrypt 进行哈希（安全性较低）。\n"
            "生产环境请务必安装 argon2-cffi:\n"
            "  pip install argon2-cffi\n"
            "========================================\n",
            UserWarning,
        )
        # 开发环境降级到 bcrypt（比 sha256_crypt 更安全）
        pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
else:
    pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    验证密码。

    Args:
        plain_password: 明文密码
        hashed_password: 哈希密码

    Returns:
        密码匹配返回 True
    """
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """
    获取密码哈希。

    Args:
        password: 明文密码

    Returns:
        哈希密码
    """
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    """
    创建访问 Token。

    Args:
        data: Token 数据
        expires_delta: 过期时间增量

    Returns:
        JWT Token 字符串
    """
    to_encode = data.copy()

    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(hours=settings.JWT_EXPIRE_HOURS)

    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(
        to_encode,
        settings.JWT_SECRET,
        algorithm=settings.JWT_ALGORITHM,
    )
    return encoded_jwt


def decode_access_token(token: str) -> dict | None:
    """
    解码访问 Token。

    Args:
        token: JWT Token 字符串

    Returns:
        Token 数据，解码失败返回 None
    """
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET,
            algorithms=[settings.JWT_ALGORITHM],
        )
        return payload
    except jwt.JWTError:
        return None
