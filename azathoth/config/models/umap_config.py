"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于UMAP配置的参数化设置,提供降维可视化的配置选项。

作者: yanguangshun AI助手: 柳诗言
最后修改时间: 2025-09-07
"""

from pydantic import BaseModel, Field

from azathoth.config.defaults import azathoth_config_defaults


class UmapConfig(BaseModel):
    """UMAP配置部分."""

    enabled: bool = Field(
        description="指示是否启用UMAP的标志.",
        default=azathoth_config_defaults.umap.enabled,
    )
