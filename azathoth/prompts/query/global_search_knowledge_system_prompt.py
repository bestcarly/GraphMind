"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块定义了全局搜索知识增强系统的提示词模板，用于在搜索结果中集成外部知识。

作者: yanguangshun
最后修改时间: 2025-09-07
"""

"""Global Search system prompts."""

GENERAL_KNOWLEDGE_INSTRUCTION = """
响应可能还包括数据集之外的相关现实世界知识,但必须使用验证标签[LLM: verify]明确标注。例如:
"这是一个有现实世界知识支持的例句 [LLM: verify]。"
"""
