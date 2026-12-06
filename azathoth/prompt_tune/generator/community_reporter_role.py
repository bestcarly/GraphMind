


"""创建一个“社区报告员”的角色，用于对社区内容进行总结与归纳。"""

from azathoth.language_model.protocol.base import ChatModel
from azathoth.prompt_tune.prompt.community_reporter_role import (
    GENERATE_COMMUNITY_REPORTER_ROLE_PROMPT,
)


async def generate_community_reporter_role(
    model: ChatModel, domain: str, persona: str, docs: str | list[str]
) -> str:
    """用于生成一个对社区内容进行总结归纳的社区报告员的角色.

    参数
    ----------
    - llm (CompletionLLM): 用于生成的LLM
    - domain (str): 要为其生成角色的领域
    - persona (str): 要为其生成角色的角色身份
    - docs (str | list[str]): 用于为角色提供上下文的文档

    返回
    -------
    - str: 生成的社区报告员角色描述文本
    """
    docs_str = " ".join(docs) if isinstance(docs, list) else docs
    domain_prompt = GENERATE_COMMUNITY_REPORTER_ROLE_PROMPT.format(
        domain=domain, persona=persona, input_text=docs_str
    )

    response = await model.achat(domain_prompt)

    return str(response.output.content)
