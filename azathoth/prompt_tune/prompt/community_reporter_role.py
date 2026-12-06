"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于社区报告员角色生成的提示词模板。

作者:yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

"""微调用于社区报告员角色生成的提示."""

GENERATE_COMMUNITY_REPORTER_ROLE_PROMPT = """
{persona}
给定一个示例文本,帮助用户创建一个角色定义,该角色将被分配给社区进行分析、总结与归纳的任务。
查看这个示例,确定其关键部分,并使用提供的领域和您的专业知识,为提供的输入创建一个新的角色定义,遵循与示例相同的模式。
记住,您的输出应该与提供的示例在结构和内容上完全一致。

# 示例
一个技术报告员,正在分析Kevin Scott的"Behind the Tech Podcast",给定一个属于社区的实体列表,以及它们的关系和可选的关联声明。
报告将用于向决策者通报与社区相关的线索及重要发展和其潜在影响。


Domain: {domain}
Text: {input_text}
Role:"""
