"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于Azathoth实体类型发现与自动生成器。
主要功能：基于输入文档和领域信息,通过LLM自动识别和生成适合的实体类型列表,
支持JSON结构化输出和文本输出两种模式。

作者:yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

from pydantic import BaseModel

from azathoth.language_model.protocol.base import ChatModel
from azathoth.prompt_tune.defaults import DEFAULT_TASK
from azathoth.prompt_tune.prompt.entity_types import (
    ENTITY_TYPE_GENERATION_JSON_PROMPT,
    ENTITY_TYPE_GENERATION_PROMPT,
)


class EntityTypesResponse(BaseModel):
    """
    实体类型响应的数据模型。
    
    用于JSON模式下的结构化响应解析,确保LLM返回的实体类型列表
    符合预期的数据格式和类型约束。
    
    Attributes:
        entity_types (list[str]): 识别出的实体类型列表,每个元素为字符串类型的实体类别
    """

    entity_types: list[str]


async def generate_entity_types(
    model: ChatModel,
    domain: str,
    persona: str,
    docs: str | list[str],
    task: str = DEFAULT_TASK,
    json_mode: bool = False,
    language: str = "简体中文"
) -> str | list[str]:
    """
    基于文档内容自动生成实体类型分类列表。

    这是prompt-tune模块中的核心智能分析功能,用于从给定的文档集合中
    自动识别和提取适合该领域的实体类型。这些实体类型将用于后续的
    实体提取和知识图谱构建过程。

    功能特点：
    1. 自动分析文档内容识别实体模式
    2. 结合领域背景生成相关的实体类型
    3. 支持结构化JSON输出和文本输出
    4. 提供可定制的任务描述和专家角色

    Args:
        model (ChatModel): 用于生成实体类型的聊天模型实例
            支持异步调用和JSON模式响应解析
            
        domain (str): 目标分析领域,用于生成领域相关的实体类型
            例如: "军事情报"、"医疗健康"、"金融投资"等
            这个领域信息将被注入到任务描述中,指导LLM生成相关的实体类型
            
        persona (str): 系统专家角色设定,定义LLM的专业背景和分析视角
            例如: "你是一个专业的知识图谱分析师,擅长识别和分类实体类型"
            角色设定直接影响生成的实体类型的专业性和准确性
            
        docs (str | list[str]): 用于分析的文档内容
            - str: 单个文档文本
            - list[str]: 多个文档文本列表,会被合并处理
            
        task (str, optional): 任务描述模板,默认为DEFAULT_TASK
            模板中应包含{domain}占位符,用于注入具体的领域信息
            
        json_mode (bool, optional): 输出格式控制,默认为False
            - True: 返回结构化的list[str]格式,便于程序处理
            - False: 返回原始的文本字符串格式
        language (str, optional): 实体类型语言,默认为"中文"
    Returns:
        str | list[str]: 生成的实体类型数据,格式取决于json_mode参数
            - json_mode=True: 返回list[str],包含解析后的实体类型列表
            - json_mode=False: 返回str,包含LLM生成的原始文本内容

    Raises:
        ModelError: 当LLM调用失败时
        ValidationError: 当JSON模式下响应解析失败时
        ValueError: 当输入参数格式错误时

    注意事项：
        - 函数不包含直接的日志记录逻辑,日志由上层模块负责
        - JSON模式提供更好的程序兼容性,但对LLM要求更高
        - 文档内容会被合并处理,建议控制总长度避免超出模型限制
        - 生成的实体类型质量依赖于文档质量和领域描述的准确性

    示例输出：
        JSON模式: ['military unit', 'organization', 'person', 'location', 'event', 'date', 'equipment']
        文本模式: "识别的实体类型包括：军事单位、组织机构、人员、地点、事件、日期、装备等"
    """
    # 步骤1：格式化任务描述
    # 将领域信息注入到任务模板中,生成具体的任务描述
    # 这确保了LLM能够理解当前分析的具体领域背景
    formatted_task = task.format(domain=domain, language=language)

    # 步骤2：统一文档格式为字符串
    # 如果输入是文档列表,则用换行符连接成单个字符串
    # 这样便于LLM统一处理和分析整个文档集合的内容
    docs_str = "\n".join(docs) if isinstance(docs, list) else docs

    # 步骤3：选择合适的提示词模板
    # 根据json_mode参数选择对应的提示词模板
    # JSON模式的模板会指导LLM返回结构化的数据格式
    entity_types_prompt = (
        ENTITY_TYPE_GENERATION_JSON_PROMPT  # JSON结构化输出模板
        if json_mode
        else ENTITY_TYPE_GENERATION_PROMPT  # 标准文本输出模板
    ).format(task=formatted_task, input_text=docs_str, language=language)
 
    
    # 步骤4：构建对话历史
    # 设置系统角色,这将影响LLM的分析角度和专业水平
    # 注：此处不记录日志,日志记录由上层prompt_tuning.py模块负责
    history = [{"role": "system", "content": persona}]

    # 步骤5：执行LLM调用并处理响应
    if json_mode:
        # JSON模式：使用结构化响应解析
        # 这种模式提供更好的程序兼容性和数据类型安全性
        # 注：LLM调用的详细日志由language_model模块的BusinessLogger处理
        response = await model.achat(
            entity_types_prompt,
            history=history,
            json=json_mode,
            json_model=EntityTypesResponse,  # 指定响应数据模型
        )
        
        # 解析JSON响应并提取实体类型列表
        parsed_model = response.parsed_response
        return parsed_model.entity_types if parsed_model else []
    else:
        # 文本模式：返回原始LLM输出
        # 适用于需要更灵活的文本格式或处理复杂输出的场景
        response = await model.achat(entity_types_prompt, history=history, json=json_mode)
        return str(response.output.content)
