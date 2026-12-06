"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于语言检测的提示词模板。

作者:yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

"""微调用于语言检测的提示词."""

DETECT_LANGUAGE_PROMPT = """
你是一个智能助手,协助人类分析文本文档中的信息。
给定一个示例文本,帮助用户确定提供的文本的主要语言。
示例包括: "English", "Spanish", "Japanese", "Portuguese" , "简体中文" 等。仅回复语言名称。

Text: {input_text}
Language:"""
