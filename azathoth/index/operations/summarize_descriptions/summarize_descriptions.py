


"""A module containing the summarize_descriptions verb."""

import asyncio
import logging
from typing import Any

import pandas as pd

from azathoth.cache.pipeline_cache import PipelineCache
from azathoth.callbacks.workflow_callbacks import WorkflowCallbacks
from azathoth.index.operations.summarize_descriptions.typing import (
    SummarizationStrategy,
    SummarizeStrategyType,
)
from azathoth.logger.progress import ProgressTicker, progress_ticker

log = logging.getLogger(__name__)


async def summarize_descriptions(
    entities_df: pd.DataFrame,
    relationships_df: pd.DataFrame,
    callbacks: WorkflowCallbacks,
    cache: PipelineCache,
    strategy: dict[str, Any] | None = None,
    num_threads: int = 4,
    business_logger=None,  # 新增BusinessLogger支持
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Summarize entity and relationship descriptions from an entity graph, using a language model."""
    log.debug("summarize_descriptions strategy=%s", strategy)
    strategy = strategy or {}
    strategy_exec = load_strategy(
        strategy.get("type", SummarizeStrategyType.graph_intelligence)
    )
    strategy_config = {**strategy}
    
    # BusinessLogger 增强日志记录
    if business_logger:
        total_entities = len(entities_df) if not entities_df.empty else 0
        total_relationships = len(relationships_df) if not relationships_df.empty else 0
        total_items = total_entities + total_relationships
        business_logger.log_data_processing(f"开始描述摘要生成: {total_entities} 个实体, {total_relationships} 个关系")
        business_logger.log_technical_detail(f"摘要策略: {strategy.get('type', 'graph_intelligence')}")
        business_logger.log_technical_detail(f"线程数: {num_threads}")
        
        # 设置LLM调用进度跟踪 (基于需要LLM处理的实体和关系数量)
        if total_items > 0:
            # 估算需要LLM处理的实体数量（有多个描述的实体）
            entities_with_multiple_descriptions = 0
            if not entities_df.empty and 'description' in entities_df.columns:
                entities_with_multiple_descriptions = sum(
                    1 for desc in entities_df['description'] 
                    if isinstance(desc, list) and len(desc) > 1
                )
            
            # 估算需要LLM处理的关系数量（有多个描述的关系）
            relationships_with_multiple_descriptions = 0
            if not relationships_df.empty and 'description' in relationships_df.columns:
                relationships_with_multiple_descriptions = sum(
                    1 for desc in relationships_df['description'] 
                    if isinstance(desc, list) and len(desc) > 1
                )
            
            # 实际需要LLM调用的数量
            actual_llm_calls = entities_with_multiple_descriptions + relationships_with_multiple_descriptions
            
            business_logger.set_llm_progress(
                total_count=actual_llm_calls,
                operation_name="描述摘要生成"
            )
            
            business_logger.log_technical_detail(f"需要LLM处理的实体: {entities_with_multiple_descriptions}, 关系: {relationships_with_multiple_descriptions}")

    def _flatten_description_list(description):
        """
        扁平化描述列表，处理可能的嵌套列表结构
        
        Args:
            description: 可能是字符串、列表或嵌套列表
            
        Returns:
            扁平化后的字符串列表
        """
        if isinstance(description, str):
            return [description]
        elif isinstance(description, list):
            flattened = []
            for item in description:
                if isinstance(item, list):
                    flattened.extend(_flatten_description_list(item))
                else:
                    flattened.append(str(item))
            return flattened
        else:
            return [str(description)]

    async def get_summarized(
        nodes: pd.DataFrame, edges: pd.DataFrame, semaphore: asyncio.Semaphore
    ):
        # 检查节点DataFrame是否有必要的列
        if len(nodes) > 0:
            required_node_columns = ["title", "description"]
            missing_columns = [col for col in required_node_columns if col not in nodes.columns]
            if missing_columns:
                log.error(f"节点DataFrame缺少必要的列: {missing_columns}, 现有列: {list(nodes.columns)}")
                raise ValueError(f"节点数据缺少必要的列: {missing_columns}")
        
        # 检查边DataFrame是否有必要的列
        if len(edges) > 0:
            required_edge_columns = ["source", "target", "description"]
            missing_columns = [col for col in required_edge_columns if col not in edges.columns]
            if missing_columns:
                log.error(f"边DataFrame缺少必要的列: {missing_columns}, 现有列: {list(edges.columns)}")
                raise ValueError(f"边数据缺少必要的列: {missing_columns}")
        
        ticker_length = len(nodes) + len(edges)

        ticker = progress_ticker(callbacks.progress, ticker_length)

        node_futures = [
            safe_do_summarize_descriptions(
                str(row.title),  # type: ignore
                sorted(set(_flatten_description_list(row.description))),  # type: ignore
                ticker,
                semaphore,
            )
            for row in nodes.itertuples(index=False)
        ]

        node_results = await asyncio.gather(*node_futures)

        node_descriptions = [
            {
                "title": result.id,
                "description": result.description,
            }
            for result in node_results if result is not None
        ]

        edge_futures = [
            safe_do_summarize_descriptions(
                (str(row.source), str(row.target)),  # type: ignore
                sorted(set(_flatten_description_list(row.description))),  # type: ignore
                ticker,
                semaphore,
            )
            for row in edges.itertuples(index=False)
        ]

        edge_results = await asyncio.gather(*edge_futures)

        edge_descriptions = [
            {
                "source": result.id[0],
                "target": result.id[1],
                "description": result.description,
            }
            for result in edge_results if result is not None
        ]

        entity_descriptions = pd.DataFrame(node_descriptions)
        relationship_descriptions = pd.DataFrame(edge_descriptions)
        return entity_descriptions, relationship_descriptions

    async def do_summarize_descriptions(
        id: str | tuple[str, str],
        descriptions: list[str],
        ticker: ProgressTicker,
        semaphore: asyncio.Semaphore,
    ):
        async with semaphore:
            # 添加1.2秒请求间隔以避免速率限制
            await asyncio.sleep(1.2)
            results = await strategy_exec(
                id, descriptions, callbacks, cache, strategy_config
            )
            ticker(1)
        return results

    async def safe_do_summarize_descriptions(
        id: str | tuple[str, str],
        descriptions: list[str],
        ticker: ProgressTicker,
        semaphore: asyncio.Semaphore,
    ):
        try:
            return await do_summarize_descriptions(id, descriptions, ticker, semaphore)
        except Exception as e:
            log.warning(f"[跳过异常] summarize_descriptions id={id}: {e}")
            return None

    semaphore = asyncio.Semaphore(num_threads)

    result = await get_summarized(entities_df, relationships_df, semaphore)
    
    # 完成日志记录
    if business_logger:
        business_logger.log_data_processing(f"✓ 描述摘要生成完成")
        
        # 清除LLM调用进度跟踪
        business_logger.clear_llm_progress()
    
    return result


def load_strategy(strategy_type: SummarizeStrategyType) -> SummarizationStrategy:
    """Load strategy method definition."""
    match strategy_type:
        case SummarizeStrategyType.graph_intelligence:
            from azathoth.index.operations.summarize_descriptions.graph_intelligence_strategy import (
                run_graph_intelligence,
            )

            return run_graph_intelligence
        case _:
            msg = f"Unknown strategy: {strategy_type}"
            raise ValueError(msg)
