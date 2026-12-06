


"""A module containing 'CommunityReportsResult' and 'CommunityReportsExtractor' models."""

import json
import logging
import traceback
from dataclasses import dataclass
from typing import Any, Dict, List

from pydantic import BaseModel, Field, ValidationError

from azathoth.index.typing.error_handler import ErrorHandlerFn
from azathoth.language_model.protocol.base import ChatModel
from azathoth.prompts.index.community_report import COMMUNITY_REPORT_PROMPT

log = logging.getLogger(__name__)

# these tokens are used in the prompt
INPUT_TEXT_KEY = "input_text"
MAX_LENGTH_KEY = "max_report_length"


class FindingModel(BaseModel):
    """A model for the expected LLM response shape."""

    summary: str = Field(description="The summary of the finding.")
    explanation: str = Field(description="An explanation of the finding.")


class CommunityReportResponse(BaseModel):
    """A model for the expected LLM response shape."""

    title: str = Field(description="The title of the report.")
    summary: str = Field(description="A summary of the report.")
    findings: list[FindingModel] = Field(
        description="A list of findings in the report."
    )
    rating: float = Field(description="The rating of the report.")
    rating_explanation: str = Field(description="An explanation of the rating.")


@dataclass
class CommunityReportsResult:
    """Community reports result class definition."""

    output: str
    structured_output: CommunityReportResponse | None


class CommunityReportsExtractor:
    """Community reports extractor class definition."""

    _model: ChatModel
    _extraction_prompt: str
    _output_formatter_prompt: str
    _on_error: ErrorHandlerFn
    _max_report_length: int

    def __init__(
        self,
        model_invoker: ChatModel,
        extraction_prompt: str | None = None,
        on_error: ErrorHandlerFn | None = None,
        max_report_length: int | None = None,
    ):
        """Init method definition."""
        self._model = model_invoker
        self._extraction_prompt = extraction_prompt or COMMUNITY_REPORT_PROMPT
        self._on_error = on_error or (lambda _e, _s, _d: None)
        self._max_report_length = max_report_length or 1500

    def _preprocess_json_response(self, response_str: str) -> Dict[str, Any]:
        """预处理 JSON 响应，确保其符合模型要求。"""
        try:
            data = json.loads(response_str)
            findings = data.get("findings", [])
            if not isinstance(findings, list):
                findings = []
            normalized_findings = []
            for finding in findings:
                if not isinstance(finding, dict):
                    continue
                # 收集所有可能的候选字段
                candidates = [
                    finding.get("summary"),
                    finding.get("title"),
                    finding.get("description"),
                    finding.get("text"),
                    finding.get("explanation"),
                ]
                # 去除None和空字符串
                candidates = [c for c in candidates if c and isinstance(c, str) and c.strip()]
                if not candidates:
                    summary = "无具体摘要"
                    explanation = "无特别见解"
                elif len(candidates) == 1:
                    summary = candidates[0]
                    explanation = candidates[0]
                else:
                    # summary取最短，explanation取最长
                    sorted_candidates = sorted(candidates, key=lambda x: len(x))
                    summary = sorted_candidates[0]
                    explanation = sorted_candidates[-1]
                    # 若summary和explanation内容完全一致，explanation补默认
                    if summary == explanation:
                        explanation = explanation
                normalized_findings.append({
                    "summary": summary,
                    "explanation": explanation
                })
            # findings 至少有一个
            if not normalized_findings:
                normalized_findings = [{"summary": "无具体摘要", "explanation": "无特别见解"}]
            data["findings"] = normalized_findings
            # 其他主字段补全
            data.setdefault("title", "无标题")
            data.setdefault("summary", "无摘要")
            data.setdefault("rating", 0.0)
            data.setdefault("rating_explanation", "无评分说明")
            return data
        except Exception as e:
            log.error(f"JSON 解析错误: {e}")
            log.error(f"response_str: {response_str}")
            return {
                "title": "json解析错误",
                "summary": "无摘要",
                "findings": [{"summary": "无具体摘要", "explanation": "无特别见解"}],
                "rating": 0.0,
                "rating_explanation": "无评分说明"
            }

    async def __call__(self, input_text: str):
        """Call method definition."""
        output = None
        try:
            prompt = self._extraction_prompt.format(**{
                INPUT_TEXT_KEY: input_text,
                MAX_LENGTH_KEY: str(self._max_report_length),
            })
            
            # 获取原始响应
            response = await self._model.achat(
                prompt,
                json=True,
                name="create_community_report",
                json_model=CommunityReportResponse,
            )
            
            # 预处理响应
            if hasattr(response, "raw_response"):
                preprocessed_data = self._preprocess_json_response(response.raw_response)
                try:
                    # 使用预处理后的数据创建模型实例
                    output = CommunityReportResponse(**preprocessed_data)
                except ValidationError as e:
                    log.error(f"模型验证错误: {e}")
                    # 使用默认值创建模型实例
                    output = CommunityReportResponse(
                        title="json解析错误",
                        summary="无摘要",
                        findings=[FindingModel(summary="无具体摘要", explanation="无特别见解")],
                        rating=0.0,
                        rating_explanation="无评分说明"
                    )
            else:
                output = response.parsed_response
                
        except Exception as e:
            log.exception("error generating community report")
            self._on_error(e, traceback.format_exc(), None)
            # 使用默认值创建模型实例
            output = CommunityReportResponse(
                title="json解析错误",
                summary="无摘要",
                findings=[FindingModel(summary="无具体摘要", explanation="无特别见解")],
                rating=0.0,
                rating_explanation="无评分说明"
            )

        text_output = self._get_text_output(output) if output else ""
        return CommunityReportsResult(
            structured_output=output,
            output=text_output,
        )

    def _get_text_output(self, report: CommunityReportResponse) -> str:
        report_sections = "\n\n".join(
            f"## {f.summary}\n\n{f.explanation}" for f in report.findings
        )
        return f"# {report.title}\n\n{report.summary}\n\n{report_sections}"
