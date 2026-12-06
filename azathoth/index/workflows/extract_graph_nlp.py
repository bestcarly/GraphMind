


"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于基于自然语言处理的图抽取工作流,通过名词短语识别和关系构建创建基础实体图,为知识图谱构建提供初始的图结构.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import pandas as pd

from azathoth.cache.pipeline_cache import PipelineCache
from azathoth.config.models.extract_graph_nlp_config import ExtractGraphNLPConfig
from azathoth.config.models.graph_rag_config import GraphRagConfig
from azathoth.index.operations.build_noun_graph.build_noun_graph import build_noun_graph
from azathoth.index.operations.build_noun_graph.np_extractors.factory import (
    create_noun_phrase_extractor,
)
from azathoth.index.typing.context import PipelineRunContext
from azathoth.index.typing.workflow import WorkflowFunctionOutput
from azathoth.utils.storage import load_table_from_storage, write_table_to_storage


async def run_workflow(
    config: GraphRagConfig,
    context: PipelineRunContext,
) -> WorkflowFunctionOutput:
    """
    执行基于NLP的图抽取工作流.
    
    该函数使用自然语言处理技术从文本单元中提取名词短语,构建初始的实体图结构.
    这是一种轻量级的图构建方法,相比于LLM方法更快但精度较低,适用于快速原型或资源有限的场景.
    
    参数:
        config (GraphRagConfig): 图RAG配置对象,包含NLP图抽取配置.
        context (PipelineRunContext): 流水线运行上下文.
    
    返回:
        WorkflowFunctionOutput: 包含提取的实体和关系DataFrame的工作流输出.
    """
    # 加载文本单元数据
    text_units = await load_table_from_storage("text_units", context.storage)

    # 执行NLP图抽取,获取实体和关系
    entities, relationships = await extract_graph_nlp(
        text_units,
        context.cache,
        extraction_config=config.extract_graph_nlp,
    )

    # 将提取的实体和关系数据写入存储
    await write_table_to_storage(entities, "entities", context.storage)
    await write_table_to_storage(relationships, "relationships", context.storage)

    # 返回包含实体和关系的工作流结果
    return WorkflowFunctionOutput(
        result={
            "entities": entities,
            "relationships": relationships,
        }
    )


async def extract_graph_nlp(
    text_units: pd.DataFrame,
    cache: PipelineCache,
    extraction_config: ExtractGraphNLPConfig,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    基于自然语言处理技术提取实体图.
    
    该函数使用配置的文本分析器(如CFG解析器、spaCy等)从文本中识别名词短语,
    构建名词图并转换为实体-关系结构.这是一种轻量级的图抽取方法.
    
    参数:
        text_units (pd.DataFrame): 包含文本内容的文本单元数据表.
        cache (PipelineCache): 流水线缓存对象.
        extraction_config (ExtractGraphNLPConfig): NLP图抽取配置对象.
    
    返回:
        tuple[pd.DataFrame, pd.DataFrame]: 返回(实体DataFrame, 关系DataFrame)的元组.
    """
    # 获取文本分析器配置
    text_analyzer_config = extraction_config.text_analyzer
    # 创建名词短语提取器
    text_analyzer = create_noun_phrase_extractor(text_analyzer_config)
    
    # 构建名词图,提取节点和边
    extracted_nodes, extracted_edges = await build_noun_graph(
        text_units,
        text_analyzer=text_analyzer,
        normalize_edge_weights=extraction_config.normalize_edge_weights,
        num_threads=extraction_config.concurrent_requests,
        cache=cache,
    )

    # 为下游工作流添加必需的列字段
    extracted_nodes["type"] = "NOUN PHRASE"  # 设置实体类型为名词短语
    extracted_nodes["description"] = ""  # 初始化空描述字段
    extracted_edges["description"] = ""  # 初始化关系描述字段

    return (extracted_nodes, extracted_edges)
