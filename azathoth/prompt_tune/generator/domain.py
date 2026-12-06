"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于Azathoth领域识别提示词的生成。

作者:yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

from azathoth.language_model.protocol.base import ChatModel
from azathoth.prompt_tune.prompt.domain import GENERATE_DOMAIN_PROMPT


async def generate_domain(model: ChatModel, docs: str | list[str]) -> str:
    """
    生成基于文档内容的领域分类标签.
    
    本函数使用LLM分析输入文档的内容特征,自动识别并返回最匹配的领域类别。
    支持多种预定义领域,如社会研究、算法分析、医学科学、商业分析等。

    参数
    ----------
    model : ChatModel
        用于领域检测的语言模型实例
    docs : str | list[str]
        待分析的文档内容,可以是单个文档字符串或文档列表

    返回
    -------
    str
        检测到的领域标签,如"犯罪信息调查"、"文学作品分析"等
    
    """
    docs_str = " ".join(docs) if isinstance(docs, list) else docs
    domain_prompt = GENERATE_DOMAIN_PROMPT.format(input_text=docs_str)

    response = await model.achat(domain_prompt)

    return str(response.output.content)
