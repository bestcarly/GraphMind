"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于Azathoth社区报告摘要提示词的生成。

作者:yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

from pathlib import Path

from azathoth.prompt_tune.template.community_report_summarization import (
    COMMUNITY_REPORT_SUMMARIZATION_PROMPT,
)

COMMUNITY_SUMMARIZATION_FILENAME = "community_report_graph.txt"


def create_community_summarization_prompt(
    persona: str,
    role: str,
    report_rating_description: str,
    language: str,
    output_path: Path | None = None,
) -> str:
    """创建一个用于社区总结的提示。如果提供了output_path,则将提示写入文件.

    参数
    ----------
    - persona (str): 用于社区总结提示的角色身份
    - role (str): 用于社区总结提示的角色
    - language (str): 用于社区总结提示的语言
    - output_path (Path | None): 提示写入的路径。默认为None。如果为None,则不将提示写入文件。默认为None。

    返回
    -------
    - str: 社区总结提示文本
    """
    prompt = COMMUNITY_REPORT_SUMMARIZATION_PROMPT.format(
        persona=persona,
        role=role,
        report_rating_description=report_rating_description,
        language=language,
    )

    if output_path:
        output_path.mkdir(parents=True, exist_ok=True)

        output_path = output_path / COMMUNITY_SUMMARIZATION_FILENAME
        # Write file to output path
        with output_path.open("wb") as file:
            file.write(prompt.encode(encoding="utf-8", errors="strict"))

    return prompt
