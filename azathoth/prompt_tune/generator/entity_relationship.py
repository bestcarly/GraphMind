"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于Azathoth实体关系示例生成器。
主要功能：基于输入文档和实体类型，生成实体-关系提取的示例数据，
支持JSON格式和tuple_delimiter格式两种输出形式。

作者:yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import asyncio

from azathoth.language_model.protocol.base import ChatModel
from azathoth.prompt_tune.prompt.entity_relationship import (
    ENTITY_RELATIONSHIPS_GENERATION_JSON_PROMPT,
    ENTITY_RELATIONSHIPS_GENERATION_PROMPT,
    UNTYPED_ENTITY_RELATIONSHIPS_GENERATION_PROMPT,
)

# 最大示例数量限制，防止过多的并发请求导致API限制或性能问题
MAX_EXAMPLES = 5


async def generate_entity_relationship_examples(
    model: ChatModel,
    persona: str,
    entity_types: str | list[str] | None,
    docs: str | list[str],
    language: str,
    json_mode: bool = False,
) -> list[str]:
    """
    生成用于实体关系提取的示例数据列表。

    这是prompt-tune模块中的核心生成器函数，用于创建实体-关系提取的训练示例。
    函数会基于提供的文档内容和实体类型，通过LLM生成标准化的实体关系示例，
    这些示例将用于后续的提示词优化和模型训练。

    支持两种输出格式：
    1. JSON格式：结构化的JSON对象，便于程序处理
    2. tuple_delimiter格式：Azathoth标准的元组分隔符格式

    Args:
        model (ChatModel): 用于生成示例的聊天模型实例，支持异步调用
        persona (str): 系统角色设定，定义LLM的行为模式和专业背景，
                      例如"你是一个专业的知识图谱构建专家"
        entity_types (str | list[str] | None): 目标实体类型定义
            - str: 单个实体类型或逗号分隔的类型字符串
            - list[str]: 实体类型列表，如["PERSON", "ORGANIZATION", "LOCATION"]
            - None: 不指定实体类型，让模型自动识别
        docs (str | list[str]): 输入文档内容
            - str: 单个文档文本
            - list[str]: 多个文档文本列表
        language (str): 目标语言代码，如"中文"、"English"等，
                       用于指定生成示例的语言
        json_mode (bool, optional): 输出格式控制标志，默认为False
            - True: 返回JSON格式的结构化数据（仅在有指定entity_types时生效）
            - False: 返回Azathoth标准的tuple_delimiter格式
            注意：当entity_types为空时，会自动强制设置为False以确保兼容性

    Returns:
        list[str]: 生成的实体关系示例列表，每个元素为一个完整的示例字符串
                  格式取决于json_mode参数：
                  - JSON模式：每个元素为JSON格式字符串
                  - 标准模式：每个元素为tuple_delimiter分隔的实体关系数据

    Raises:
        ModelError: 当LLM调用失败时
        ValueError: 当输入参数格式错误时
        AsyncioError: 当异步任务执行失败时

    注意事项：
        - 函数使用异步并发处理多个文档，提高生成效率
        - 示例数量被限制为MAX_EXAMPLES，防止API过载
        - 不包含直接的日志记录逻辑，日志由上层调用模块负责
        - 生成的示例质量依赖于输入文档的质量和persona设定的准确性
    """
    # 步骤1：统一文档格式为列表
    # 将单个文档字符串转换为列表格式，确保后续处理的一致性
    docs_list = [docs] if isinstance(docs, str) else docs
    
    # 步骤2：智能调整JSON模式设置
    # 当entity_types为空时，自动禁用JSON模式，因为UNTYPED模板不支持JSON格式
    # 这样可以避免API调用错误，确保功能正常运行
    if not entity_types:
        json_mode = False
    
    # 步骤3：构建系统对话历史
    # 设置LLM的角色背景，这将影响生成示例的专业性和风格
    # 注：此处不记录日志，日志记录由上层prompt_tuning.py模块负责
    history = [{"content": persona, "role": "system"}]

    # 步骤4：根据实体类型构建提示消息
    if entity_types:
        # 情况A：指定了实体类型
        # 统一实体类型格式为字符串（逗号分隔）
        entity_types_str = (
            entity_types
            if isinstance(entity_types, str)
            else ", ".join(map(str, entity_types))
        )

        # 为每个文档构建带实体类型的提示消息
        # 根据json_mode选择不同的提示模板
        messages = [
            (
                ENTITY_RELATIONSHIPS_GENERATION_JSON_PROMPT  # JSON格式提示模板
                if json_mode
                else ENTITY_RELATIONSHIPS_GENERATION_PROMPT  # 标准格式提示模板
            ).format(entity_types=entity_types_str, input_text=doc, language=language)
            for doc in docs_list
        ]
    else:
        # 情况B：未指定实体类型
        # 使用无类型约束的提示模板，让模型自由识别实体类型
        messages = [
            UNTYPED_ENTITY_RELATIONSHIPS_GENERATION_PROMPT.format(
                input_text=doc, language=language
            )
            for doc in docs_list
        ]

    # 步骤5：限制处理的消息数量
    # 防止过多的并发请求导致API限制或性能问题
    # 注：此限制不会记录到日志，但上层模块会记录实际处理的文档数量
    messages = messages[:MAX_EXAMPLES]

    # 步骤6：创建异步任务列表
    # 为每个消息创建一个异步LLM调用任务
    # 所有任务将并发执行，显著提高处理效率
    tasks = [
        model.achat(message, history=history, json=json_mode) for message in messages
    ]

    # 步骤7：并发执行所有LLM调用
    # 使用asyncio.gather并发等待所有任务完成
    # 注：LLM调用的详细日志由language_model模块的BusinessLogger处理
    #     包括请求时间、token消耗、响应状态等信息
    responses = await asyncio.gather(*tasks)

    # 步骤8：提取并返回生成的内容
    # 将LLM响应对象转换为字符串列表
    # 每个响应包含一个完整的实体关系示例
    return [str(response.output.content) for response in responses]
