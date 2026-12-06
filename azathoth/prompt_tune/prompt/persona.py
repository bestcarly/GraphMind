"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于Azathoth专家角色(persona)提示词模板。

作者:yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

"""微调用于生成专家角色的提示词."""

GENERATE_PERSONA_PROMPT = """
你是一个智能助手,协助人类分析文本文档中的信息。
给定一个特定类型的任务和示例文本,帮助用户生成一个3到4句描述专家的描述,该专家可以帮助解决该问题。
使用以下格式:
你是一个{{role}}方面的专家。你擅长{{relevant skills}}。你擅长帮助人们解决{{specific task}}。

task: {sample_task}
persona description:"""
