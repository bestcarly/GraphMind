"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块定义了标识实体协议,为具有唯一标识符的数据对象提供基础抽象,是整个数据模型继承体系的根基类.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

from dataclasses import dataclass


@dataclass
class Identified:
    """
    标识实体协议,为具有唯一标识符的项目提供抽象基类.
    
    该类是数据模型继承体系的根基类,定义了所有可标识对象的基本属性:
    1. 系统内部使用的唯一ID;
    2. 面向用户显示的人类可读短ID.
    
    所有需要唯一标识的数据对象都应继承此类.
    """

    id: str
    """项目的唯一标识符,用于系统内部的对象识别和引用."""

    short_id: str | None
    """人类可读的短ID,用于在提示文本或用户界面中引用此项目,如报告文本中的社区标识(可选)."""
