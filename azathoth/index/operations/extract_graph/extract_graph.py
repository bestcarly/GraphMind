


"""A module containing entity_extract methods."""

import logging
from typing import Any

import pandas as pd

from azathoth.cache.pipeline_cache import PipelineCache
from azathoth.callbacks.workflow_callbacks import WorkflowCallbacks
from azathoth.config.enums import AsyncType
from azathoth.index.operations.extract_graph.typing import (
    Document,
    EntityExtractStrategy,
    ExtractEntityStrategyType,
)
from azathoth.index.utils.derive_from_rows import derive_from_rows

log = logging.getLogger(__name__)


DEFAULT_ENTITY_TYPES = ["organization", "person", "geo", "event"]


async def extract_graph(
    text_units: pd.DataFrame,
    callbacks: WorkflowCallbacks,
    cache: PipelineCache,
    text_column: str,
    id_column: str,
    strategy: dict[str, Any] | None,
    async_mode: AsyncType = AsyncType.AsyncIO,
    entity_types=DEFAULT_ENTITY_TYPES,
    num_threads: int = 4,
    business_logger=None,  # 新增BusinessLogger支持
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Extract a graph from a piece of text using a language model."""
    # BusinessLogger 增强日志记录
    if business_logger:
        business_logger.debug(f"entity_extract strategy={strategy}")
    else:
        log.debug("entity_extract strategy=%s", strategy)
    
    # BusinessLogger 增强日志记录
    if business_logger:
        business_logger.log_data_processing(f"开始实体图提取: {len(text_units)} 个文本单元")
        business_logger.log_technical_detail(f"提取策略: {strategy.get('type', 'graph_intelligence') if strategy else 'graph_intelligence'}")
        business_logger.log_technical_detail(f"实体类型: {entity_types}, 线程数: {num_threads}")
        
        # 设置LLM调用进度跟踪 (估算: 每个文本单元需要多次LLM调用)
        # 计算公式: 1(初始调用) + max_gleanings(继续调用)
        max_gleanings = strategy.get('max_gleanings', 1) if strategy else 1
        estimated_calls = len(text_units) * (1 + max_gleanings)
        business_logger.set_llm_progress(
            total_count=estimated_calls,
            operation_name="实体图提取"
        )
    
    if entity_types is None:
        entity_types = DEFAULT_ENTITY_TYPES
    strategy = strategy or {}
    strategy_exec = _load_strategy(
        strategy.get("type", ExtractEntityStrategyType.graph_intelligence)
    )
    strategy_config = {**strategy}

    num_started = 0

    async def run_strategy(row):
        nonlocal num_started
        text = row[text_column]
        id = row[id_column]
        try:
            result = await strategy_exec(
                [Document(text=text, id=id)],
                entity_types,
                callbacks,
                cache,
                strategy_config,
            )
            num_started += 1
            return [result.entities, result.relationships, result.graph]
        except Exception as e:
            if business_logger:
                business_logger.warning(f"[跳过异常] extract_graph id={id}: {e}")
            else:
                log.warning(f"[跳过异常] extract_graph id={id}: {e}")
            if business_logger:
                business_logger.error(f"文本单元 {id} 提取失败: {str(e)}")
            return None

    if business_logger:
        business_logger.log_data_processing("开始并行处理文本单元...")
    
    results = await derive_from_rows(
        text_units,
        run_strategy,
        callbacks,
        async_type=async_mode,
        num_threads=num_threads,
    )

    if business_logger:
        business_logger.log_data_processing("文本单元处理完成，开始合并结果...")

    entity_dfs = []
    relationship_dfs = []
    successful_results = 0
    for result in results:
        if result:
            entity_dfs.append(pd.DataFrame(result[0]))
            relationship_dfs.append(pd.DataFrame(result[1]))
            successful_results += 1

    entities = _merge_entities(entity_dfs)
    relationships = _merge_relationships(relationship_dfs)

    if business_logger:
        business_logger.log_data_processing(f"✓ 实体图提取完成: 成功处理 {successful_results}/{len(text_units)} 个文本单元")
        business_logger.log_technical_detail(f"提取结果: {len(entities)} 个实体, {len(relationships)} 个关系")
        
        # 清除LLM调用进度跟踪
        business_logger.clear_llm_progress()

    return (entities, relationships)


def _load_strategy(strategy_type: ExtractEntityStrategyType) -> EntityExtractStrategy:
    """Load strategy method definition."""
    match strategy_type:
        case ExtractEntityStrategyType.graph_intelligence:
            from azathoth.index.operations.extract_graph.graph_intelligence_strategy import (
                run_graph_intelligence,
            )

            return run_graph_intelligence

        case _:
            msg = f"Unknown strategy: {strategy_type}"
            raise ValueError(msg)


def _merge_entities(entity_dfs) -> pd.DataFrame:
    # 检查是否有有效的实体数据
    if not entity_dfs:
        if business_logger:
            business_logger.warning("没有成功提取的实体数据,返回空DataFrame")
        else:
            log.warning("没有成功提取的实体数据,返回空DataFrame")
        # 返回具有正确列结构的空DataFrame
        return pd.DataFrame(columns=["title", "type", "description", "text_unit_ids", "frequency"])
    
    all_entities = pd.concat(entity_dfs, ignore_index=True)
    
    # 检查必要的列是否存在
    required_columns = ["title", "type"]
    missing_columns = [col for col in required_columns if col not in all_entities.columns]
    if missing_columns:
        if business_logger:
            business_logger.error(f"实体DataFrame缺少必要的列: {missing_columns}, 现有列: {list(all_entities.columns)}")
        else:
            log.error(f"实体DataFrame缺少必要的列: {missing_columns}, 现有列: {list(all_entities.columns)}")
        raise ValueError(f"实体数据缺少必要的列: {missing_columns}")
    
    return (
        all_entities.groupby(["title", "type"], sort=False)
        .agg(
            description=("description", list),
            text_unit_ids=("source_id", list),
            frequency=("source_id", "count"),
        )
        .reset_index()
    )


def _merge_relationships(relationship_dfs) -> pd.DataFrame:
    all_relationships = pd.concat(relationship_dfs, ignore_index=False)
    return (
        all_relationships.groupby(["source", "target"], sort=False)
        .agg(
            description=("description", list),
            text_unit_ids=("source_id", list),
            weight=("weight", "sum"),
        )
        .reset_index()
    )


async def _merge_entities_with_deduplication(
    entity_dfs, 
    relationship_dfs, 
    model=None, 
    output_dir=None,
    enable_deduplication: bool = True,
    language: str = "简体中文"
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    使用智能实体消歧进行实体和关系合并
    
    Args:
        entity_dfs: 实体DataFrame列表
        relationship_dfs: 关系DataFrame列表
        model: 大语言模型（用于实体消歧）
        output_dir: 输出目录
        enable_deduplication: 是否启用实体消歧
        language: 语言设置
        
    Returns:
        合并后的实体和关系DataFrame
    """
    # 第一步：基础合并
    basic_entities = _merge_entities(entity_dfs)
    basic_relationships = _merge_relationships(relationship_dfs)
    
    # 如果没有启用消歧或没有模型，返回基础合并结果
    if not enable_deduplication or model is None:
        if business_logger:
            business_logger.log_technical_detail("跳过实体消歧，使用基础合并结果")
        else:
            log.info("跳过实体消歧，使用基础合并结果")
        return basic_entities, basic_relationships
    
    # 如果没有实体或关系数据，返回空结果
    if basic_entities.empty or basic_relationships.empty:
        if business_logger:
            business_logger.warning("实体或关系数据为空，跳过实体消歧")
        else:
            log.warning("实体或关系数据为空，跳过实体消歧")
        return basic_entities, basic_relationships
    
    try:
        # 导入实体消歧器
        from azathoth.index.operations.entity_deduplication.entity_deduplicator import EntityDeduplicator
        
        # 创建消歧器
        deduplicator = EntityDeduplicator(output_dir=output_dir)
        
        # 执行完整的消歧流程
        if business_logger:
            business_logger.log_technical_detail("开始执行智能实体消歧流程")
        else:
            log.info("开始执行智能实体消歧流程")
        final_entities, final_relationships = await deduplicator.run_full_deduplication(
            entities_df=basic_entities,
            relationships_df=basic_relationships,
            model=model,
            language=language
        )
        
        if business_logger:
            business_logger.log_technical_detail(f"实体消歧完成：{len(basic_entities)} -> {len(final_entities)} 个实体")
        else:
            log.info(f"实体消歧完成：{len(basic_entities)} -> {len(final_entities)} 个实体")
        if business_logger:
            business_logger.log_technical_detail(f"关系消歧完成：{len(basic_relationships)} -> {len(final_relationships)} 个关系")
        else:
            log.info(f"关系消歧完成：{len(basic_relationships)} -> {len(final_relationships)} 个关系")
        
        return final_entities, final_relationships
        
    except Exception as e:
        if business_logger:
            business_logger.error(f"实体消歧失败: {str(e)}，使用基础合并结果")
        else:
            log.error(f"实体消歧失败: {str(e)}，使用基础合并结果")
        return basic_entities, basic_relationships
