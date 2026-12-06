"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于验证配置文件的正确性,特别是LLM部署名称和连接参数的验证,确保索引引擎能够正常连接到语言模型服务.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import asyncio
import sys

from azathoth.callbacks.noop_workflow_callbacks import NoopWorkflowCallbacks
from azathoth.config.models.graph_rag_config import GraphRagConfig
from azathoth.language_model.manager import ModelManager
from azathoth.logger.print_progress import ProgressLogger


def validate_config_names(logger: ProgressLogger, parameters: GraphRagConfig) -> None:
    """
    验证配置文件中的LLM部署名称和连接参数.
    
    该函数会:
    1. 验证聊天LLM配置,测试连接和基本对话功能;
    2. 验证嵌入LLM配置,测试向量化功能;
    3. 如果验证失败,会记录错误并退出程序.
    
    参数:
        logger (ProgressLogger): 进度日志记录器,用于输出验证结果.
        parameters (GraphRagConfig): 图形RAG配置对象,包含LLM相关配置.
    
    返回:
        None
    
    异常:
        当LLM配置验证失败时,会记录错误信息并调用sys.exit(1)退出程序.
    """
    # 验证聊天LLM配置
    # TODO: 将default_chat_model替换为模型选择方式
    default_llm_settings = parameters.get_language_model_config("default_chat_model")

    llm = ModelManager().register_chat(
        name="test-llm",
        model_type=default_llm_settings.type,
        config=default_llm_settings,
        callbacks=NoopWorkflowCallbacks(),
        cache=None,
    )

    try:
        asyncio.run(llm.achat("这是一个大模型服务测试,请回复:人间大炮,准备发射"))
        logger.success("大模型服务参数已验证")
    except Exception as e:  # noqa: BLE001
        logger.error(f"大模型参数配置测试未通过,停止后续流程……\n{e}")  # noqa
        sys.exit(1)

    # 验证嵌入LLM配置
    embedding_llm_settings = parameters.get_language_model_config(
        parameters.embed_text.model_id
    )

    embed_llm = ModelManager().register_embedding(
        name="test-embed-llm",
        model_type=embedding_llm_settings.type,
        config=embedding_llm_settings,
        callbacks=NoopWorkflowCallbacks(),
        cache=None,
    )

    try:
        asyncio.run(embed_llm.aembed_batch(["这是一个大模型向量化测试,请回答:人间大炮目标确认."]))
        logger.success("大模型向量化参数已验证")
    except Exception as e:  # noqa: BLE001
        logger.error(f"大模型向量化参数配置测试未通过,停止后续流程……\n{e}")  # noqa
        sys.exit(1)
