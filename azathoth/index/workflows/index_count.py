"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于索引统计数据收集的工作流实现,负责统计分析结果中的节点、边、社区数量等指标,并更新项目的info.json文件.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import json
import logging
import os
from datetime import datetime
from typing import Any, Dict

import pandas as pd

from azathoth.config.models.graph_rag_config import GraphRagConfig
from azathoth.index.typing.context import PipelineRunContext
from azathoth.index.typing.workflow import WorkflowFunctionOutput
from azathoth.utils.storage import load_table_from_storage, storage_has_table

logger = logging.getLogger(__name__)


async def run_workflow(
    config: GraphRagConfig,
    context: PipelineRunContext,
) -> WorkflowFunctionOutput:
    """
    执行索引统计数据收集工作流.
    
    该工作流负责:
    1. 从存储中加载各类分析结果数据(实体、关系、社区等);
    2. 统计节点、边、社区数量等关键指标;
    3. 收集日志文件路径和其他元数据;
    4. 更新项目info.json文件中的analysis.data内容.
    
    参数:
        config (GraphRagConfig): 图形RAG配置对象,包含项目根目录等配置.
        context (PipelineRunContext): 流水线运行上下文,包含存储、状态等.
    
    返回:
        WorkflowFunctionOutput: 包含统计数据的工作流输出.
    """
    logger.info("开始执行索引统计数据收集")
    
    try:
        # 收集统计数据
        stats = await collect_index_statistics(config, context)
        
        # 更新info.json文件
        await update_project_info_json(config, stats)
        
        logger.info("索引统计数据收集完成")
        return WorkflowFunctionOutput(result=stats)
        
    except Exception as e:
        logger.error(f"索引统计数据收集失败: {e}")
        # 即使统计失败，也不应该中断整个流水线
        return WorkflowFunctionOutput(result={"error": str(e)})


async def collect_index_statistics(
    config: GraphRagConfig, 
    context: PipelineRunContext
) -> Dict[str, Any]:
    """
    收集索引分析的统计数据.
    
    统计包括:
    - 节点数量 (实体数量)
    - 边数量 (关系数量)  
    - 社区数量
    - 文档数量
    - 文本单元数量
    - 日志文件路径
    - 输出文件路径
    
    参数:
        config (GraphRagConfig): 图形RAG配置对象.
        context (PipelineRunContext): 流水线运行上下文.
    
    返回:
        Dict[str, Any]: 包含各项统计数据的字典.
    """
    stats = {
        "nodeCount": 0,
        "edgeCount": 0, 
        "communityCount": 0,
        "topLevelCommunityCount": 0,
        "documentCount": 0,
        "textUnitCount": 0,
        "analysisTime": datetime.now().isoformat(),
        "resultPath": "",
        "log": "",
        "outputFiles": {},
        "metrics": {
            "nodeCount": 0,
            "edgeCount": 0,
            "communityCount": 0,
            "topLevelCommunityCount": 0
        }
    }
    
    # 统计实体数量 (节点)
    if await storage_has_table("entities", context.storage):
        entities_df = await load_table_from_storage("entities", context.storage)
        stats["nodeCount"] = len(entities_df)
        stats["metrics"]["nodeCount"] = len(entities_df)
        logger.info(f"统计到实体数量: {len(entities_df)}")
    
    # 统计关系数量 (边)
    if await storage_has_table("relationships", context.storage):
        relationships_df = await load_table_from_storage("relationships", context.storage)
        stats["edgeCount"] = len(relationships_df)
        stats["metrics"]["edgeCount"] = len(relationships_df)
        logger.info(f"统计到关系数量: {len(relationships_df)}")
    
    # 统计社区数量（分层级统计）
    if await storage_has_table("communities", context.storage):
        communities_df = await load_table_from_storage("communities", context.storage)
        total_communities = len(communities_df)
        
        # 统计顶层社区数量（Level 0 是最顶层）
        top_level_communities = 0
        if 'level' in communities_df.columns:
            # Level 0 是最顶层
            top_level_communities = len(communities_df[communities_df['level'] == 0])
            logger.info(f"统计到社区层级分布:")
            level_counts = communities_df['level'].value_counts().sort_index()
            for level, count in level_counts.items():
                logger.info(f"  Level {level}: {count} 个社区")
            logger.info(f"最顶层 (Level 0): {top_level_communities} 个")
        else:
            # 如果没有level列，则顶层社区数量等于总数
            top_level_communities = total_communities
            logger.info(f"社区数据无层级信息，统计总数: {total_communities}")
        
        stats["communityCount"] = total_communities
        stats["topLevelCommunityCount"] = top_level_communities
        stats["metrics"]["communityCount"] = total_communities
        stats["metrics"]["topLevelCommunityCount"] = top_level_communities
        logger.info(f"统计到社区数量 - 全部: {total_communities}, 顶层: {top_level_communities}")
    
    # 统计社区报告数量
    community_reports_count = 0
    if await storage_has_table("community_reports", context.storage):
        community_reports_df = await load_table_from_storage("community_reports", context.storage)
        community_reports_count = len(community_reports_df)
        logger.info(f"统计到社区报告数量: {community_reports_count}")
    
    # 统计文档数量
    if await storage_has_table("documents", context.storage):
        documents_df = await load_table_from_storage("documents", context.storage)
        stats["documentCount"] = len(documents_df)
        logger.info(f"统计到文档数量: {len(documents_df)}")
    
    # 统计文本单元数量
    if await storage_has_table("text_units", context.storage):
        text_units_df = await load_table_from_storage("text_units", context.storage)
        stats["textUnitCount"] = len(text_units_df)
        logger.info(f"统计到文本单元数量: {len(text_units_df)}")
    
    # 为后续的result数据更新准备统计数据
    stats["communityReportsCount"] = community_reports_count
    
    # 构建输出文件路径信息
    output_dir = os.path.join(config.root_dir, "output")
    stats["resultPath"] = output_dir
    
    # 收集输出文件信息
    output_files = {}
    key_files = [
        "entities.parquet",
        "relationships.parquet", 
        "communities.parquet",
        "community_reports.parquet",
        "documents.parquet",
        "text_units.parquet",
        "embeddings.parquet"
    ]
    
    for file_name in key_files:
        file_path = os.path.join(output_dir, file_name)
        if os.path.exists(file_path):
            output_files[file_name] = file_path
            
    stats["outputFiles"] = output_files
    
    # 收集日志信息 (从context.state获取)
    if hasattr(context, 'state') and context.state:
        log_messages = []
        # 尝试从state中获取之前的日志信息
        if 'log_messages' in context.state:
            log_messages = context.state['log_messages']
        elif 'workflow_logs' in context.state:
            log_messages = context.state['workflow_logs']
        
        if log_messages:
            stats["log"] = "\n".join(log_messages)
        else:
            stats["log"] = f"索引分析完成时间: {stats['analysisTime']}"
    else:
        stats["log"] = f"索引分析完成时间: {stats['analysisTime']}"
    
    return stats


async def update_project_info_json(config: GraphRagConfig, stats: Dict[str, Any]) -> None:
    """
    更新项目的info.json文件中的analysis数据.
    
    参数:
        config (GraphRagConfig): 图形RAG配置对象,包含项目根目录.
        stats (Dict[str, Any]): 统计数据字典.
    """
    try:
        info_json_path = os.path.join(config.root_dir, "info.json")
        
        # 读取现有的info.json文件
        info_data = {}
        if os.path.exists(info_json_path):
            try:
                with open(info_json_path, 'r', encoding='utf-8') as f:
                    info_data = json.load(f)
            except json.JSONDecodeError:
                logger.warning(f"无法解析info.json文件: {info_json_path}")
                info_data = {}
        
        # 确保analysis步骤结构存在
        if "analysis" not in info_data:
            info_data["analysis"] = {
                "status": "done",
                "data": {}
            }
        elif "data" not in info_data["analysis"]:
            info_data["analysis"]["data"] = {}
        
        # 更新analysis.data内容
        analysis_data = info_data["analysis"]["data"]
        analysis_data.update({
            "analysisStatus": "done",
            "analysisTime": stats["analysisTime"],
            "resultPath": stats["resultPath"],
            "log": stats["log"],
            "metrics": stats["metrics"],
            "outputFiles": stats["outputFiles"],
            "documentCount": stats["documentCount"],
            "textUnitCount": stats["textUnitCount"]
        })
        
        # 更新analysis步骤状态为完成
        info_data["analysis"]["status"] = "done"
        
        # 确保result步骤结构存在
        if "result" not in info_data:
            info_data["result"] = {
                "status": "ready",
                "data": {}
            }
        elif "data" not in info_data["result"]:
            info_data["result"]["data"] = {}
        
        # 更新result步骤的统计数据（前端实际读取的数据）
        result_data = info_data["result"]["data"]
        result_data.update({
            "reportStats": {
                "communityReports": stats["communityReportsCount"],  # 社区报告总数
                "entityReports": stats["nodeCount"],  # 实体报告数量等于实体数量
                "topLevelCommunities": stats["topLevelCommunityCount"],  # 顶层社区数量
                "totalCommunities": stats["communityCount"]  # 全部社区数量
            },
            "graphStats": {
                "entityCount": stats["nodeCount"], 
                "relationCount": stats["edgeCount"],
                "communityCount": stats["communityCount"],  # 社区总数
                "topLevelCommunityCount": stats["topLevelCommunityCount"]  # 顶层社区数
            },
            "graphPath": stats["outputFiles"].get("graph.json", ""),
            "graphmlPath": stats["outputFiles"].get("graph.graphml", "")
        })
        
        # 更新result步骤状态为完成
        info_data["result"]["status"] = "done"
        
        # 写回info.json文件
        with open(info_json_path, 'w', encoding='utf-8') as f:
            json.dump(info_data, f, ensure_ascii=False, indent=2)
        
        logger.info(f"已更新info.json文件: {info_json_path}")
        
    except Exception as e:
        logger.error(f"更新info.json文件失败: {e}")
        # 不抛出异常，避免影响主流程
