


"""A module containing create_community_reports and load_strategy methods definition."""

import logging
from collections.abc import Callable

import pandas as pd

import azathoth.data_model.schemas as schemas
from azathoth.cache.pipeline_cache import PipelineCache
from azathoth.callbacks.noop_workflow_callbacks import NoopWorkflowCallbacks
from azathoth.callbacks.workflow_callbacks import WorkflowCallbacks
from azathoth.config.enums import AsyncType
from azathoth.index.operations.summarize_communities.typing import (
    CommunityReport,
    CommunityReportsStrategy,
    CreateCommunityReportsStrategyType,
)
from azathoth.index.operations.summarize_communities.utils import (
    get_levels,
)
from azathoth.index.utils.derive_from_rows import derive_from_rows
from azathoth.logger.progress import progress_ticker

log = logging.getLogger(__name__)


async def summarize_communities(
    nodes: pd.DataFrame,
    communities: pd.DataFrame,
    local_contexts,
    level_context_builder: Callable,
    callbacks: WorkflowCallbacks,
    cache: PipelineCache,
    strategy: dict,
    max_input_length: int,
    async_mode: AsyncType = AsyncType.AsyncIO,
    num_threads: int = 4,
    business_logger=None,  # 新增BusinessLogger支持
):
    """Generate community summaries."""
    # BusinessLogger 增强日志记录
    if business_logger:
        business_logger.log_data_processing(f"开始社区摘要生成: {len(communities)} 个社区")
        business_logger.log_technical_detail(f"摘要策略: {strategy.get('type', 'unknown')}")
        business_logger.log_technical_detail(f"最大输入长度: {max_input_length}, 线程数: {num_threads}")
        
        # 设置LLM调用进度跟踪 (基于local_contexts数量)
        business_logger.set_llm_progress(
            total_count=len(local_contexts),
            operation_name="社区摘要生成"
        )
    reports: list[CommunityReport | None] = []
    tick = progress_ticker(callbacks.progress, len(local_contexts))
    strategy_exec = load_strategy(strategy["type"])
    strategy_config = {**strategy}

    community_hierarchy = (
        communities.explode("children")
        .rename({"children": "sub_community"}, axis=1)
        .loc[:, ["community", "level", "sub_community"]]
    ).dropna()

    levels = get_levels(nodes)
    
    if business_logger:
        business_logger.log_technical_detail(f"社区层级结构: {len(levels)} 个层级 - {levels}")

    level_contexts = []
    for level in levels:
        level_context = level_context_builder(
            pd.DataFrame(reports),
            community_hierarchy_df=community_hierarchy,
            local_context_df=local_contexts,
            level=level,
            max_context_tokens=max_input_length,
        )
        level_contexts.append(level_context)

    for level_idx, level_context in enumerate(level_contexts):
        
        if business_logger:
            business_logger.log_data_processing(f"处理层级 {level_idx + 1}/{len(level_contexts)}: {len(level_context)} 个社区")

        async def run_generate(record):
            try:
                result = await _generate_report(
                    strategy_exec,
                    community_id=record[schemas.COMMUNITY_ID],
                    community_level=record[schemas.COMMUNITY_LEVEL],
                    community_context=record[schemas.CONTEXT_STRING],
                    callbacks=callbacks,
                    cache=cache,
                    strategy=strategy_config,
                )
                tick()
                return result
            except Exception as e:
                log.warning(f"[跳过异常] summarize_communities id={record[schemas.COMMUNITY_ID]}: {e}")
                if business_logger:
                    business_logger.error(f"社区 {record[schemas.COMMUNITY_ID]} 摘要生成失败: {str(e)}")
                tick()
                return None

        local_reports = await derive_from_rows(
            level_context,
            run_generate,
            callbacks=NoopWorkflowCallbacks(),
            num_threads=num_threads,
            async_type=async_mode,
        )
        successful_reports = [lr for lr in local_reports if lr is not None]
        reports.extend(successful_reports)
        
        if business_logger:
            business_logger.log_technical_detail(f"层级 {level_idx + 1} 完成: 成功生成 {len(successful_reports)}/{len(level_context)} 个社区摘要")

    if business_logger:
        business_logger.log_data_processing(f"✓ 社区摘要生成完成: 总共生成 {len(reports)} 个社区摘要")
        
        # 清除LLM调用进度跟踪
        business_logger.clear_llm_progress()

    return pd.DataFrame(reports)


async def _generate_report(
    runner: CommunityReportsStrategy,
    callbacks: WorkflowCallbacks,
    cache: PipelineCache,
    strategy: dict,
    community_id: int,
    community_level: int,
    community_context: str,
) -> CommunityReport | None:
    """Generate a report for a single community."""
    return await runner(
        community_id,
        community_context,
        community_level,
        callbacks,
        cache,
        strategy,
    )


def load_strategy(
    strategy: CreateCommunityReportsStrategyType,
) -> CommunityReportsStrategy:
    """Load strategy method definition."""
    match strategy:
        case CreateCommunityReportsStrategyType.graph_intelligence:
            from azathoth.index.operations.summarize_communities.strategies import (
                run_graph_intelligence,
            )

            return run_graph_intelligence
        case _:
            msg = f"Unknown strategy: {strategy}"
            raise ValueError(msg)
