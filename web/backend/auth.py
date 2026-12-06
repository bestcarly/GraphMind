"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于处理用户认证相关的功能, 包括密码加密、JWT令牌生成和验证等.

Author: yanguangshun
Last modified: 2025-03-19
"""

# 标准库导入
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

# 第三方库导入
from fastapi import HTTPException, status
from jose import JWTError, jwt
from passlib.context import CryptContext

# 配置常量
# 密码加密上下文
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT配置
# 签名密钥由部署环境提供。
SECRET_KEY = os.environ.get("GRAPHMIND_JWT_SECRET", "")
if len(SECRET_KEY.encode("utf-8")) < 32:
    raise RuntimeError("设置 GRAPHMIND_JWT_SECRET，至少使用 32 字节的随机密钥。")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 180  # 3小时

# 时区配置
DEFAULT_TIMEZONE = ZoneInfo("Asia/Shanghai")  # 默认使用北京时间

# 用户配置文件路径
USER_CONFIG_PATH = Path("user_config.json")


def get_password_hash(password: str) -> str:
    """生成密码哈希值.

    Args:
    ----
        password: 原始密码字符串.

    Returns
    -------
        加密后的密码哈希值.
    """
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证密码是否匹配.

    Args:
    ----
        plain_password: 原始密码.
        hashed_password: 已加密的密码哈希值.

    Returns
    -------
        密码是否匹配的布尔值.
    """
    return pwd_context.verify(plain_password, hashed_password)


def get_current_utc_time() -> datetime:
    """获取当前UTC时间.

    Returns
    -------
        带UTC时区的当前时间.
    """
    return datetime.now(timezone.utc)


def get_current_local_time() -> datetime:
    """获取当前本地时间.

    Returns
    -------
        带本地时区的当前时间.
    """
    return datetime.now(DEFAULT_TIMEZONE)


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    """创建JWT访问令牌.

    Args
    -------
        data: 要编码到令牌中的数据字典.
        expires_delta: 令牌的过期时间增量, 默认为15分钟.

    Returns
    -------
        编码后的JWT令牌字符串.
    """
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def verify_token(token: str) -> dict:
    """验证JWT令牌.

    Args
    -------
        token: 要验证的JWT令牌字符串.

    Returns
    -------
        解码后的令牌数据.

    Raises
    -------
        HTTPException: 当令牌无效或过期时抛出401错误.
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str | None = payload.get("sub")
        if username is None:
            raise HTTPException(
                status_code=401,
                detail="无效的认证凭据",
                headers={"WWW-Authenticate": "Bearer"},
            )
    except JWTError as e:
        raise HTTPException(
            status_code=401,
            detail="无效的认证凭据",
            headers={"WWW-Authenticate": "Bearer"},
        ) from e
    else:
        return payload


def init_user_config(username: str, password: str) -> None:
    """初始化用户配置文件.

    Args:
    ----
        username: 用户名.
        password: 用户密码.

    Note:
    ----
        如果配置文件已存在, 则不会进行任何操作.
    """
    if USER_CONFIG_PATH.exists():
        return

    hashed_password = get_password_hash(password)
    config = {
        "username": username,
        "hashed_password": hashed_password,
        "created_at": get_current_utc_time().isoformat(),  # 记录创建时间
        "timezone": str(DEFAULT_TIMEZONE),  # 记录时区信息
    }

    with open(USER_CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)


def verify_user(username: str, password: str) -> bool:
    """验证用户凭据.

    Args:
    ----
        username: 要验证的用户名.
        password: 要验证的密码.

    Returns
    -------
        验证是否成功的布尔值.
    """
    if not USER_CONFIG_PATH.exists():
        return False

    with open(USER_CONFIG_PATH, encoding="utf-8") as f:
        config = json.load(f)

    if config["username"] != username:
        return False

    return verify_password(password, config["hashed_password"])


def update_user_password(username: str, password: str) -> None:
    """更新用户密码.

    Args
    -------
        username: 用户名.
        password: 新密码.
    """
    config = {
        "username": username,
        "password": get_password_hash(password),
        "last_updated": datetime.now(timezone.utc).isoformat(),
    }

    with open(USER_CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)


def verify_user_password(username: str, password: str) -> bool:
    """验证用户密码.

    Args
    -------
        username: 用户名.
        password: 要验证的密码.

    Returns
    -------
        验证是否成功的布尔值.
    """
    if not USER_CONFIG_PATH.exists():
        return False

    with open(USER_CONFIG_PATH, encoding="utf-8") as f:
        config = json.load(f)

    if config["username"] != username:
        return False

    return verify_password(password, config["hashed_password"])
