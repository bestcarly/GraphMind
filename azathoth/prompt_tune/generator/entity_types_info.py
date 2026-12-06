"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于为实体类型生成清晰定义的生成器.
主要功能: 基于已生成的实体类型列表, 通过LLM为每个实体类型生成准确的定义,
以便在后续的图抽取模板中使用.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import json
from typing import Dict

from pydantic import BaseModel

from azathoth.language_model.protocol.base import ChatModel
from azathoth.prompt_tune.defaults import DEFAULT_TASK
from azathoth.prompt_tune.prompt.entity_types_info import (
    ENTITY_TYPES_DEFINITION_PROMPT,
    ENTITY_TYPES_DEFINITION_PROMPT_DETAILED,
    ENTITY_TYPES_SIMPLE_DEFINITION_PROMPT,
)


class EntityDefinitionsResponse(BaseModel):
    """
    实体类型定义响应的数据模型.
    
    用于JSON模式下的结构化响应解析, 确保LLM返回的实体类型定义
    符合预期的数据格式和类型约束.
    
    Attributes:
        entity_definitions (Dict[str, str]): 实体类型定义字典, 键为实体类型名称, 值为对应的定义
    """

    entity_definitions: Dict[str, str]


async def generate_entity_definitions(
    model: ChatModel,
    entity_types: list[str],
    task: str = DEFAULT_TASK,
    domain: str = "",
    persona: str = "你是一个专业的知识图谱分析师, 擅长为实体类型提供准确清晰的定义.",
    language: str = "简体中文",
    detailed: bool = False
) -> Dict[str, str]:
    """
    为给定的实体类型列表生成清晰的定义.

    这个函数接收已经生成的实体类型列表, 通过LLM为每个实体类型
    生成准确、清晰的定义. 这些定义将用于指导后续的实体抽取过程,
    帮助提高实体识别的准确性.

    功能特点:
    1. 支持批量为多个实体类型生成定义
    2. 结合任务上下文生成相关的定义
    3. 提供简洁和详细两种定义模式
    4. 输出结构化的字典格式便于使用

    Args:
        model (ChatModel): 用于生成实体定义的聊天模型实例
            支持异步调用和JSON模式响应解析
            
        entity_types (list[str]): 需要生成定义的实体类型列表
            例如: ["组织", "人物", "概念", "地点"]
            
        task (str, optional): 任务描述, 用于提供上下文背景
            帮助LLM理解实体类型在特定任务中的含义
            
        domain (str, optional): 领域信息, 用于生成领域相关的定义
            例如: "军事情报", "医疗健康"等
            
        persona (str, optional): 系统专家角色设定, 默认为知识图谱分析师
            定义LLM的专业背景和分析视角
            
        language (str, optional): 定义语言, 默认为"简体中文"
        
        detailed (bool, optional): 是否生成详细定义, 默认为False
            - True: 生成包含识别标准、典型例子等详细信息
            - False: 生成简洁的核心定义

    Returns:
        Dict[str, str]: 实体类型定义字典
            键为实体类型名称, 值为对应的定义文本
            例如: {"组织": "指公司、机构、团体等有组织结构的集体实体...", ...}

    Raises:
        ModelError: 当LLM调用失败时
        ValidationError: 当JSON响应解析失败时
        ValueError: 当输入参数格式错误时

    注意事项:
        - 生成的定义质量依赖于输入的实体类型质量和任务描述的准确性
        - 建议实体类型列表不要过长, 避免超出模型处理能力
        - 生成的定义会考虑任务上下文, 相同实体类型在不同任务中可能有不同的定义

    示例输出:
        {
            "组织": "指公司、机构、团体等有组织结构的集体实体, 包括商业公司、政府部门、学术机构等.",
            "人物": "指文本中提及的具体个人, 包括真实人物和虚构角色, 通常有具体的姓名或身份描述.",
            "概念": "指抽象的思想、理论、原则或观念, 通常表现为学术术语、理论体系等形式."
        }
    """
    # 验证输入参数
    if not entity_types:
        return {}
    
    # 格式化实体类型列表为字符串
    entity_types_str = ", ".join(entity_types)
    
    # 选择合适的提示词模板
    if detailed:
        # 详细模式使用详细的prompt模板
        prompt_template = ENTITY_TYPES_DEFINITION_PROMPT_DETAILED
    else:
        # 简单模式使用基础prompt模板，这个模板的格式与Pydantic模型匹配
        prompt_template = ENTITY_TYPES_DEFINITION_PROMPT
    
    # 格式化提示词
    formatted_prompt = prompt_template.format(
        task=task,
        entity_types=entity_types_str,
        language=language,
        entity_type_1=entity_types[0] if entity_types else "实体类型1",
        entity_type_2=entity_types[1] if len(entity_types) > 1 else "实体类型2"
    )
    
    # 构建对话历史
    history = [{"role": "system", "content": persona}]
    
    # 执行LLM调用
    response = await model.achat(
        formatted_prompt,
        history=history,
        json=True,
        json_model=EntityDefinitionsResponse,
    )
    
    # 解析响应
    parsed_model = response.parsed_response
    if parsed_model and parsed_model.entity_definitions:
        return parsed_model.entity_definitions
    else:
        # 如果结构化解析失败, 尝试直接解析JSON字符串
        try:
            content = str(response.output.content)
            # 尝试从内容中提取JSON
            if "{" in content and "}" in content:
                start_idx = content.find("{")
                end_idx = content.rfind("}") + 1
                json_str = content[start_idx:end_idx]
                definitions = json.loads(json_str)
                
                # 检查是否是直接的字典格式（没有entity_definitions字段）
                if isinstance(definitions, dict):
                    # 如果有entity_definitions字段，直接返回其值
                    if "entity_definitions" in definitions:
                        return definitions["entity_definitions"]
                    # 如果没有，假设整个字典就是实体定义
                    else:
                        return definitions
                        
        except (json.JSONDecodeError, AttributeError):
            pass
        
        # 如果都失败了, 返回空字典
        return {}


async def generate_entity_definitions_with_context(
    model: ChatModel,
    entity_types: list[str],
    domain: str,
    task: str,
    sample_texts: list[str] = None,
    language: str = "简体中文"
) -> Dict[str, str]:
    """
    结合具体文本上下文为实体类型生成定义.
    
    这个函数在基础定义生成的基础上, 额外考虑了具体的文本样本,
    能够生成更贴合实际使用场景的实体定义.

    Args:
        model (ChatModel): 聊天模型实例
        entity_types (list[str]): 实体类型列表
        domain (str): 领域信息
        task (str): 任务描述
        sample_texts (list[str], optional): 样本文本列表, 用于提供上下文
        language (str, optional): 定义语言

    Returns:
        Dict[str, str]: 实体类型定义字典
    """
    # 构建增强的任务描述
    enhanced_task = f"{task}\n\n领域: {domain}"
    
    # 如果提供了样本文本, 添加到任务描述中
    if sample_texts:
        sample_text = "\n".join(sample_texts[:3])  # 只使用前3个样本避免过长
        enhanced_task += f"\n\n参考文本样本:\n{sample_text}"
    
    # 使用基础生成函数
    return await generate_entity_definitions(
        model=model,
        entity_types=entity_types,
        task=enhanced_task,
        domain=domain,
        language=language
    )
