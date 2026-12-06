"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块定义了命名实体协议,为具有名称/标题属性的数据对象提供基础抽象,是数据模型继承体系的重要组成部分.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

from dataclasses import dataclass

from azathoth.data_model.identified import Identified


@dataclass
class Named(Identified):
    """
    命名实体协议,为具有名称/标题属性的项目提供抽象基类.
    
    该类继承自Identified基类,在ID标识的基础上增加了标题属性,
    为社区报告、实体、文档等需要名称标识的数据对象提供统一的基础结构.
    """

    title: str
    """项目的名称/标题,用于人类可读的标识和显示."""
