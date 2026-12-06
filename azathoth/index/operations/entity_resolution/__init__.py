"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块提供智能实体解析功能，用于识别和合并一物多名的实体。

作者: yanguangshun
最后修改时间: 2025-09-07
"""

from azathoth.index.operations.entity_resolution.entity_resolver import (
    EntityResolver,
    EntityResolutionConfig,
    resolve_entities,
)

__all__ = [
    "EntityResolver",
    "EntityResolutionConfig",
    "resolve_entities",
] 