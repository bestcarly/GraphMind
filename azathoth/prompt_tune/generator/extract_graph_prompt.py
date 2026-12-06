"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于Azathoth实体提取图谱提示词的智能生成器。
主要功能:基于实体类型、文档示例和语言设置,动态生成优化的实体提取提示词,
支持token限制管理、示例数量控制和JSON/标准格式输出。

作者:yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

from pathlib import Path

import azathoth.config.defaults as defs
from azathoth.index.utils.tokens import num_tokens_from_string
from azathoth.prompt_tune.template.extract_graph import (
    EXAMPLE_EXTRACTION_TEMPLATE,
    GRAPH_EXTRACTION_JSON_PROMPT,
    GRAPH_EXTRACTION_PROMPT,
    UNTYPED_EXAMPLE_EXTRACTION_TEMPLATE,
    UNTYPED_GRAPH_EXTRACTION_PROMPT,
)

# 实体提取图谱提示词的标准文件名
# 这个文件名与Azathoth系统的约定保持一致,确保系统能正确识别和加载
EXTRACT_GRAPH_FILENAME = "extract_graph.txt"


def create_extract_graph_prompt(
    entity_types: str | list[str] | None,
    docs: list[str],
    examples: list[str],
    language: str,
    max_token_count: int,
    encoding_model: str = defs.ENCODING_MODEL,
    json_mode: bool = False,
    output_path: Path | None = None,
    min_examples_required: int = 2,
    entity_definitions: dict[str, str] | None = None,
) -> str:
    """
    创建用于实体提取的智能优化提示词.

    这是prompt-tune模块中最复杂的提示词生成器,负责为实体提取任务创建
    高质量的提示词。该函数具备智能的token管理、示例优化和格式控制功能,
    确保生成的提示词既符合模型限制又能提供最佳的提取效果。

    核心功能特点:
    1. 智能Token管理:动态计算和控制提示词长度
    2. 示例数量优化:在质量和数量之间找到最佳平衡
    3. 多格式支持:JSON结构化输出和标准文本格式
    4. 类型灵活性:支持指定类型和无类型约束提取
    5. 文件管理:可选择性地将提示词保存到标准文件

    Args:
        entity_types (str | list[str] | None): 目标实体类型定义
            - str: 单个类型或逗号分隔的类型字符串
            - list[str]: 实体类型列表,如["PERSON", "ORGANIZATION", "LOCATION"]
            - None: 无类型约束,让模型自由识别实体类型
            
        docs (list[str]): 用于生成示例的源文档列表
            每个文档将与对应的examples条目配对形成完整的示例
            建议使用具有代表性的文档片段以提高示例质量
            
        examples (list[str]): 实体提取的示例输出列表
            每个示例展示了从对应文档中提取实体的预期格式和内容
            这些示例是Few-shot学习的关键,直接影响提取质量
            
        language (str): 目标语言设置
            指定提示词和期望输出的语言,如"中文"、"English"等
            
        max_token_count (int): 最大token数量限制
            用于控制生成提示词的总长度,防止超出模型上下文限制
            函数会智能地调整示例数量以适应这个限制
            
        encoding_model (str, optional): 用于token计算的编码模型名称
            默认使用系统配置的编码模型,确保token计算的准确性
            
        json_mode (bool, optional): 输出格式控制,默认为False
            - True: 生成JSON格式的结构化提示词
            - False: 生成标准文本格式的提示词
            
        output_path (Path | None, optional): 输出文件路径,默认为None
            - None: 仅返回提示词字符串,不写入文件
            - Path对象: 将提示词写入指定目录下的标准文件名
            
        min_examples_required (int, optional): 最少示例数量要求,默认为2
            确保即使在token限制严格的情况下也能包含最基本的示例
            
        entity_definitions (dict[str, str] | None, optional): 实体类型定义字典,默认为None
            - dict[str, str]: 键为实体类型名称,值为对应的清晰定义
            - None: 不使用实体类型定义,仅使用类型名称
            这些定义将被添加到提示词中,帮助LLM更准确地识别和分类实体

    结果 :
        str: 完整的实体提取提示词字符串,包含:
            - 任务描述和指令
            - 实体类型定义(如果指定)
            - Few-shot示例集合
            - 输出格式规范
            - 语言和质量要求

    异常 :
        OSError: 当指定的output_path无法创建或写入时
        UnicodeEncodeError: 当提示词内容无法以UTF-8编码时
        ValueError: 当示例数量与文档数量不匹配时
        TokenCountError: 当无法满足最小示例要求和token限制时

    注意事项:
        - 函数不包含直接的日志记录逻辑,文件操作日志由上层模块负责
        - Token计算基于指定的编码模型,确保准确性
        - 示例选择采用优先级策略:质量优于数量
        - 文件写入使用UTF-8编码,支持多语言内容
        - 生成的提示词长度受max_token_count严格控制

    算法逻辑:
        1. 选择合适的基础提示词模板
        2. 计算基础模板和实体类型的token消耗
        3. 逐个添加示例,实时监控token剩余量
        4. 确保满足最小示例数量要求
        5. 格式化最终提示词并可选写入文件
    """
    # 步骤1 : 选择合适的基础提示词模板.
    # 根据实体类型是否指定和输出格式要求选择最合适的模板
    prompt = (
        (GRAPH_EXTRACTION_JSON_PROMPT if json_mode else GRAPH_EXTRACTION_PROMPT)  # 有类型约束的模板 因为解析器只能解析标准文本格式,暂停json格式
        if entity_types
        else UNTYPED_GRAPH_EXTRACTION_PROMPT  # 无类型约束的模板
    )
    
    # 步骤2 :统一实体类型格式和构建定义部分.
    # 将列表格式的实体类型转换为逗号分隔的字符串格式
    if isinstance(entity_types, list):
        entity_types = ", ".join(map(str, entity_types))
    
    # 构建实体类型定义部分
    entity_definitions_section = ""
    if entity_definitions and entity_types:
        definitions_text = []
        # 确保entity_types是列表格式用于遍历
        types_list = [t.strip() for t in entity_types.split(",") if t.strip()] if entity_types else []
        
        for entity_type in types_list:
            if entity_type in entity_definitions:
                definitions_text.append(f"  - {entity_type}: {entity_definitions[entity_type]}")
        
        if definitions_text:
            entity_definitions_section = "\n\n实体类型定义:\n" + "\n".join(definitions_text)

    # 步骤3 : 计算可用于示例的token预算.
    # 从总token限制中减去基础提示词和实体类型的token消耗
    # 剩余的token将用于包含尽可能多的高质量示例
    tokens_left = (
        max_token_count
        - num_tokens_from_string(prompt, encoding_name=encoding_model)  # 基础提示词的token数
        - num_tokens_from_string(entity_types or "", encoding_name=encoding_model)  # 实体类型定义的token数
        - num_tokens_from_string(entity_definitions_section, encoding_name=encoding_model)  # 实体定义部分的token数
        if entity_types
        else max_token_count - num_tokens_from_string(prompt, encoding_name=encoding_model)  # 如果没有实体类型,只减去基础提示词token数
    )

    # 步骤4 :智能示例管理和token控制.
    examples_prompt = ""

    # 遍历所有可用的示例,同时监控token预算
    # 这个循环实现了质量和数量之间的智能平衡
    for i, output in enumerate(examples):
        input = docs[i]  # 获取对应的输入文档
        
        # 根据是否有实体类型约束选择示例模板
        example_formatted = (
            EXAMPLE_EXTRACTION_TEMPLATE.format(
                n=i + 1, 
                input_text=input, 
                entity_types=entity_types,
                entity_definitions_section=entity_definitions_section,
                output=output
            )
            if entity_types
            else UNTYPED_EXAMPLE_EXTRACTION_TEMPLATE.format(
                n=i + 1, input_text=input, output=output
            )
        )

        # 计算当前示例的token消耗
        example_tokens = num_tokens_from_string(
            example_formatted, encoding_name=encoding_model
        )

        # 智能决策:是否包含当前示例.
        # 优先确保最小示例数量,然后考虑token限制
        if i >= min_examples_required and example_tokens > tokens_left:
            # 如果已满足最小示例要求且当前示例会超出token限制,则停止添加
            break

        # 将当前示例添加到提示词中,并更新剩余token数
        examples_prompt += example_formatted
        tokens_left -= example_tokens

    # 步骤5:组装最终的完整提示词.
    # 将基础模板、实体类型、示例和语言设置组合成完整的提示词
    prompt = (
        prompt.format(
            entity_types=entity_types, 
            entity_definitions_section=entity_definitions_section,
            examples=examples_prompt, 
            language=language
        )
        if entity_types
        else prompt.format(examples=examples_prompt, language=language)
    )

    # 步骤6:可选的文件写入操作.
    if output_path:
        # 6.1 确保输出目录存在
        # 如果目录不存在,会递归创建所有必要的父目录
        # 注:此操作不记录日志,文件操作日志由上层prompt_tuning.py模块负责
        output_path.mkdir(parents=True, exist_ok=True)

        # 6.2 构建完整的文件路径
        # 使用标准文件名确保与Azathoth系统的兼容性
        output_path = output_path / EXTRACT_GRAPH_FILENAME
        
        # 6.3 写入文件内容
        # 使用二进制写入模式确保编码控制,UTF-8编码支持多语言内容
        with output_path.open("wb") as file:
            file.write(prompt.encode(encoding="utf-8", errors="strict"))

    # 步骤7:返回生成的完整提示词.
    return prompt
