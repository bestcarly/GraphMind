"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块提供系统配置相关的API接口，包括用户管理和系统配置管理。

作者: yanguangshun AI助手: 柳诗言
最后修改时间: 2025-09-07
"""

import logging
from datetime import datetime
from typing import List, Optional

from fastapi import Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from auth import get_password_hash, verify_password
from database import SessionLocal
from models import User, SystemConfig

logger = logging.getLogger(__name__)

# 数据库依赖
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Pydantic模型
class UserResponse(BaseModel):
    id: int
    username: str
    is_active: bool
    created_at: str
    updated_at: str

class UserUpdate(BaseModel):
    username: Optional[str] = None
    current_password: Optional[str] = None
    new_password: Optional[str] = None

class SystemConfigItem(BaseModel):
    config_key: str
    config_value: Optional[str] = None
    config_description: Optional[str] = None

class SystemConfigUpdate(BaseModel):
    configs: List[SystemConfigItem]

class SystemConfigResponse(BaseModel):
    id: int
    config_key: str
    config_value: Optional[str]
    config_description: Optional[str]
    created_at: str
    updated_at: str

# 用户管理服务
class UserService:
    @staticmethod
    def get_user_by_username(db: Session, username: str) -> Optional[User]:
        """根据用户名获取用户"""
        return db.query(User).filter(User.username == username).first()
    
    @staticmethod
    def get_user_by_id(db: Session, user_id: int) -> Optional[User]:
        """根据ID获取用户"""
        return db.query(User).filter(User.id == user_id).first()
    
    @staticmethod
    def create_user(db: Session, username: str, hashed_password: str) -> bool:
        """创建新用户"""
        try:
            user = User(
                username=username,
                hashed_password=hashed_password,
                is_active=True,
                created_at=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                updated_at=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            )
            db.add(user)
            db.commit()
            db.refresh(user)
            return True
        except Exception as e:
            logger.exception("创建用户失败: %s", str(e))
            db.rollback()
            return False
    
    @staticmethod
    def update_user_password(db: Session, user_id: int, current_password: str, new_password: str) -> bool:
        """更新用户密码"""
        user = UserService.get_user_by_id(db, user_id)
        if not user:
            return False
        
        # 验证当前密码
        if not verify_password(current_password, user.hashed_password):
            return False
        
        # 更新密码
        user.hashed_password = get_password_hash(new_password)
        user.updated_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        try:
            db.commit()
            return True
        except Exception as e:
            logger.exception("更新用户密码失败: %s", str(e))
            db.rollback()
            return False
    
    @staticmethod
    def update_username(db: Session, user_id: int, new_username: str) -> bool:
        """更新用户名"""
        user = UserService.get_user_by_id(db, user_id)
        if not user:
            return False
        
        # 检查用户名是否已存在
        existing_user = UserService.get_user_by_username(db, new_username)
        if existing_user and existing_user.id != user_id:
            return False
        
        user.username = new_username
        user.updated_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        try:
            db.commit()
            return True
        except Exception as e:
            logger.exception("更新用户名失败: %s", str(e))
            db.rollback()
            return False

# 系统配置管理服务
class SystemConfigService:
    @staticmethod
    def get_all_configs(db: Session) -> List[SystemConfig]:
        """获取所有系统配置"""
        return db.query(SystemConfig).all()
    
    @staticmethod
    def get_config_by_key(db: Session, config_key: str) -> Optional[SystemConfig]:
        """根据键获取配置"""
        return db.query(SystemConfig).filter(SystemConfig.config_key == config_key).first()
    
    @staticmethod
    def update_config(db: Session, config_key: str, config_value: str) -> bool:
        """更新配置值"""
        config = SystemConfigService.get_config_by_key(db, config_key)
        if not config:
            return False
        
        config.config_value = config_value
        config.updated_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        try:
            db.commit()
            return True
        except Exception as e:
            logger.exception("更新系统配置失败: %s", str(e))
            db.rollback()
            return False
    
    @staticmethod
    def create_config(db: Session, config_key: str, config_value: str, description: str = None) -> bool:
        """创建新配置"""
        current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        config = SystemConfig(
            config_key=config_key,
            config_value=config_value,
            config_description=description,
            created_at=current_time,
            updated_at=current_time
        )
        
        try:
            db.add(config)
            db.commit()
            return True
        except Exception as e:
            logger.exception("创建系统配置失败: %s", str(e))
            db.rollback()
            return False
    
    @staticmethod
    def batch_update_configs(db: Session, configs: List[SystemConfigItem]) -> bool:
        """批量更新配置"""
        try:
            for config_item in configs:
                config = SystemConfigService.get_config_by_key(db, config_item.config_key)
                if config:
                    config.config_value = config_item.config_value
                    config.updated_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                else:
                    # 如果配置不存在，创建新配置
                    SystemConfigService.create_config(
                        db, 
                        config_item.config_key, 
                        config_item.config_value or '', 
                        config_item.config_description
                    )
            
            db.commit()
            return True
        except Exception as e:
            logger.exception("批量更新系统配置失败: %s", str(e))
            db.rollback()
            return False

# 数据库验证用户函数（替代原有的JSON文件验证）
def verify_user_db(username: str, password: str, db: Session) -> Optional[User]:
    """从数据库验证用户凭据"""
    user = UserService.get_user_by_username(db, username)
    if not user or not user.is_active:
        return None
    
    if verify_password(password, user.hashed_password):
        return user
    
    return None
