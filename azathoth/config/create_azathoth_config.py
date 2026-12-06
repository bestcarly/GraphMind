"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于从字典创建Azathoth配置对象,支持业务模型映射。

作者: yanguangshun
最后修改时间: 2025-12-25
"""

from pathlib import Path
from typing import Any

from azathoth.config.models.graph_rag_config import GraphRagConfig


def _process_business_models_mapping(values: dict[str, Any]) -> dict[str, Any]:
    """处理业务模型映射并将其合并到模型配置中.

    该函数处理新的配置结构,其中业务模型
    (如 default_chat_model)被映射到实际的提供者模型(如 tongyi_chat_model)。

    参数:
        values: 配置字典

    返回:
        已解析业务模型的处理后的配置字典
    """
    if "business_models" not in values:
        return values
    
    business_models = values.get("business_models", {})
    models = values.get("models", {})
    
    # 创建一个副本以避免修改原始内容
    processed_values = values.copy()
    processed_models = models.copy()
    
    # 对于每个业务模型映射,在模型部分创建一个别名
    for business_model_name, provider_model_name in business_models.items():
        if isinstance(provider_model_name, str) and provider_model_name in models:
            # 复制提供者模型配置到业务模型名称
            processed_models[business_model_name] = models[provider_model_name].copy()
    
    processed_values["models"] = processed_models
    return processed_values


def create_azathoth_config(
    values: dict[str, Any] | None = None,
    root_dir: str | None = None,
) -> GraphRagConfig:
    """从字典加载配置参数.

    参数:
        values: 配置字典
        root_dir: 项目根目录

    返回:
    GraphRagConfig
        配置对象

    异常:
    ValidationError
        如果配置值不满足pydantic验证,则抛出此异常
    """
    values = values or {}
    
    # 在创建配置之前处理业务模型映射
    values = _process_business_models_mapping(values)
    
    if root_dir:
        root_path = Path(root_dir).resolve()
        values["root_dir"] = str(root_path)
    
    return GraphRagConfig(**values)
