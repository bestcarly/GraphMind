
"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本文件定义了实体描述总结的提示词模板,用于将多个实体描述合并为单一连贯的总结。

作者: yanguangshun
最后修改时间: 2025-09-07
"""

SUMMARIZE_PROMPT = """
你是一个负责生成以下所提供数据的全面总结的助手.
给定一个或多个实体,以及与同一个实体或一组实体相关的描述列表。
请将所有这些描述合并成一个单一且全面的描述。确保包含从所有描述中收集到的信息。
如果提供的描述存在矛盾,请解决这些矛盾并提供一个单一、连贯的总结。
确保使用第三人称撰写,并包含实体名称以提供完整上下文。
将最终描述的长度限制在 {max_length} 字以内。

#######
# 数据
Entities: {entity_name}
Description List: {description_list}
#######
Output:
"""
