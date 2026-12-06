"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于Azathoth实体摘要提示词的生成器。
主要功能：基于角色设定和语言配置，生成用于实体描述摘要的标准化提示词模板，
支持直接返回提示词内容或写入指定文件路径。

作者:yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

from pathlib import Path

from azathoth.prompt_tune.template.entity_summarization import (
    ENTITY_SUMMARIZATION_PROMPT,
)

# 实体摘要提示词的标准文件名
# 这个文件名与Azathoth系统的约定保持一致，确保系统能正确识别和加载
ENTITY_SUMMARIZATION_FILENAME = "summarize_descriptions.txt"


def create_entity_summarization_prompt(
    persona: str,
    language: str,
    output_path: Path | None = None,
) -> str:
    """
    创建用于实体摘要任务的标准化提示词。

    这个函数是prompt-tune模块中专门负责实体摘要提示词生成的工具函数。
    它基于预定义的模板，结合用户指定的角色设定和语言配置，
    生成符合Azathoth系统要求的实体摘要提示词。

    实体摘要的作用：
    1. 将多个相关的实体描述合并为一个简洁的摘要
    2. 提取实体的核心特征和关键信息
    3. 消除重复和冗余的描述内容
    4. 为知识图谱构建提供高质量的实体表示

    Args:
        persona (str): 系统角色设定，定义AI助手的专业背景和行为模式
            例如: "你是一个专业的知识图谱分析师，擅长提取和总结实体的核心特征"
            这个角色设定将直接影响生成摘要的专业性和风格
            
        language (str): 目标语言设置，指定提示词和生成内容的语言
            例如: "中文"、"English"、"日本語" 等
            确保AI生成的摘要符合指定语言的表达习惯
            
        output_path (Path | None, optional): 输出文件路径，默认为None
            - None: 仅返回提示词字符串，不写入文件
            - Path对象: 将生成的提示词写入指定目录下的标准文件名
            
    Returns:
        str: 格式化后的完整提示词字符串，包含：
            - 角色设定部分
            - 任务描述部分  
            - 语言要求部分
            - 输出格式规范
            - 示例参考（如果模板中包含）

    Raises:
        OSError: 当指定的output_path无法创建或写入时
        UnicodeEncodeError: 当提示词内容无法以UTF-8编码时
        PermissionError: 当没有文件写入权限时

    注意事项：
        - 函数不包含直接的日志记录逻辑，文件操作日志由上层模块负责
        - 生成的文件使用UTF-8编码，确保多语言内容的正确存储
        - 如果输出目录不存在，会自动创建（包括父目录）
        - 文件名固定为ENTITY_SUMMARIZATION_FILENAME常量值

    """
    # 步骤1：基于模板生成格式化的提示词
    # 使用预定义的ENTITY_SUMMARIZATION_PROMPT模板，
    # 将persona和language参数插入到模板的占位符中
    # 这确保了提示词格式的一致性和标准化
    prompt = ENTITY_SUMMARIZATION_PROMPT.format(persona=persona, language=language)

    # 步骤2：可选的文件写入操作
    if output_path:
        # 2.1 确保输出目录存在
        # 如果目录不存在，会递归创建所有必要的父目录
        # exist_ok=True 表示如果目录已存在不会抛出异常
        # 注：此操作不记录日志，文件操作日志由上层prompt_tuning.py模块负责
        output_path.mkdir(parents=True, exist_ok=True)

        # 2.2 构建完整的文件路径
        # 使用标准文件名确保与Azathoth系统的兼容性
        output_path = output_path / ENTITY_SUMMARIZATION_FILENAME
        
        # 2.3 写入文件内容
        # 使用二进制写入模式 ("wb") 确保编码的精确控制
        # UTF-8编码支持所有Unicode字符，适合多语言内容
        # errors="strict" 确保编码错误时立即抛出异常
        with output_path.open("wb") as file:
            file.write(prompt.encode(encoding="utf-8", errors="strict"))

    # 步骤3：返回生成的提示词内容
    # 无论是否写入文件，都返回完整的提示词字符串
    # 调用方可以进一步处理或直接使用这个提示词
    return prompt
