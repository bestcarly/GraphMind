"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于Azathoth社区报告评级描述的生成。

作者:yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

"""生成社区报告评级的评级描述."""




from azathoth.language_model.protocol.base import ChatModel
from azathoth.prompt_tune.prompt.community_report_rating import (
    GENERATE_REPORT_RATING_PROMPT,
)


async def generate_community_report_rating(
    model: ChatModel, domain: str, persona: str, docs: str | list[str]
) -> str:
    """生成特定领域及角色视角下的相关文本的社区报告评级描述。

    参数
    ----------
    - llm (CompletionLLM): 用于生成的LLM
    - domain (str): 要为其生成评分的领域
    - persona (str): 要为其生成评分的人格
    - docs (str | list[str]): 用于为评分提供上下文的文档

    返回
    -------
    - str: 生成的评分描述提示响应。
    """
    
    docs_str = " ".join(docs) if isinstance(docs, list) else docs
    domain_prompt = GENERATE_REPORT_RATING_PROMPT.format(
        domain=domain, persona=persona, input_text=docs_str
    )

    response = await model.achat(domain_prompt)

    return str(response.output.content).strip()
