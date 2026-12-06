"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于实体摘要的提示词模板。

作者:yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

"""微调用于实体总结的提示词."""

ENTITY_SUMMARIZATION_PROMPT = """
{persona}
使用你的专业知识,你被要求生成以下数据的全面总结。
给定一个或两个实体,以及一个描述列表,所有描述都与同一个实体或一组实体相关。
请将所有这些拼接成一个简洁的描述,用{language}语言。确保包括从所有描述中收集的信息。
如果提供的描述有矛盾,请解决矛盾并提供一个连贯的总结。
确保以第三人称撰写,并包含实体名称,以便我们拥有完整上下文。
尽可能丰富它,从附近文本中获取相关信息,这一点非常重要。
如果无法回答,或描述为空,只传达文本中提供的信息。
#######
-Data-
Entities: {{entity_name}}
Description List: {{description_list}}
#######
Output:"""
