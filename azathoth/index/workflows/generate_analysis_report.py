"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于生成详细的分析报告,提供可视化统计图表和综合性能评估,作为index流程的最终报告模块.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import json
import logging
import os
from datetime import datetime
from typing import Any, Dict, List
import asyncio

import pandas as pd

from azathoth.config.models.graph_rag_config import GraphRagConfig
from azathoth.index.typing.context import PipelineRunContext
from azathoth.index.typing.workflow import WorkflowFunctionOutput
from azathoth.utils.storage import load_table_from_storage, storage_has_table


class ProjectPathManager:
    """
    项目路径管理器，统一处理项目相关的路径推断和构建.
    
    解决硬编码问题，提供统一的路径管理接口.
    """
    
    def __init__(self, config: GraphRagConfig = None):
        """
        初始化路径管理器.
        
        参数:
            config (GraphRagConfig, optional): 图形RAG配置对象
        """
        self.config = config
        self._graphrag_root = None
        self._project_name = None
        self._project_root = None
        self._web_backend_root = None
        self._database_path = None
        
        # 初始化路径
        self._initialize_paths()
    
    def _initialize_paths(self):
        """初始化所有相关路径."""
        self._graphrag_root = self._find_graphrag_root()
        self._project_name = self._extract_project_name()
        self._project_root = self._build_project_root()
        self._web_backend_root = self._build_web_backend_root()
        self._database_path = self._build_database_path()
    
    def _find_graphrag_root(self) -> str:
        """
        查找graphrag根目录.
        
        返回:
            str: graphrag根目录的绝对路径
        """
        if self.config and hasattr(self.config, 'root_dir'):
            config_root = self.config.root_dir
            
            # 如果配置的根目录是项目目录，向上查找graphrag根目录
            if '/project/' in config_root:
                # 从项目目录回到graphrag根目录
                project_index = config_root.find('/project/')
                if project_index != -1:
                    return config_root[:project_index]
            
            # 如果配置的根目录已经是graphrag根目录，直接返回
            if os.path.basename(config_root) == 'graphrag':
                return config_root
            
            # 尝试从配置根目录向上查找graphrag目录
            current_dir = config_root
            while current_dir != os.path.dirname(current_dir):  # 避免无限循环
                if os.path.basename(current_dir) == 'graphrag':
                    return current_dir
                current_dir = os.path.dirname(current_dir)
        
        # 回退到基于当前工作目录的推断
        current_dir = os.getcwd()
        
        # 如果当前目录是web/backend，向上查找
        if current_dir.endswith('/web/backend'):
            current_dir = os.path.dirname(os.path.dirname(current_dir))
        
        # 尝试找到graphrag目录
        search_dir = current_dir
        while search_dir != os.path.dirname(search_dir):  # 避免无限循环
            if os.path.basename(search_dir) == 'graphrag':
                return search_dir
            search_dir = os.path.dirname(search_dir)
        
        # 如果都找不到，尝试从当前工作目录向上查找
        working_dir = os.getcwd()
        if working_dir != current_dir:
            search_dir = working_dir
            while search_dir != os.path.dirname(search_dir):
                if os.path.basename(search_dir) == 'graphrag':
                    return search_dir
                search_dir = os.path.dirname(search_dir)
        
        # 如果都找不到，使用当前目录
        return current_dir
    
    def _extract_project_name(self) -> str:
        """
        提取项目名称.
        
        返回:
            str: 项目名称
        """
        if self.config and hasattr(self.config, 'root_dir'):
            config_root = self.config.root_dir
            
            # 从配置的根目录中提取项目名
            if '/project/' in config_root:
                project_part = config_root.split('/project/')[-1]
                # 取第一部分作为项目名
                return project_part.split('/')[0]
            
            # 如果配置根目录是web/backend，优先尝试从当前工作目录推断项目名
            if config_root.endswith('/web/backend') or '/web/backend' in config_root:
                current_dir = os.getcwd()
                if '/project/' in current_dir:
                    parts = current_dir.split('/project/')
                    if len(parts) > 1:
                        project_path_parts = parts[1].split('/')
                        if project_path_parts:
                            return project_path_parts[0]
            
            # 如果配置根目录本身就是项目目录（排除web/backend等特殊目录）
            if (os.path.basename(config_root) and 
                os.path.basename(config_root) != 'graphrag' and
                os.path.basename(config_root) != 'backend' and
                os.path.basename(config_root) != 'web'):
                return os.path.basename(config_root)
        
        # 回退到基于当前工作目录的推断
        current_dir = os.getcwd()
        
        if '/project/' in current_dir:
            parts = current_dir.split('/project/')
            if len(parts) > 1:
                project_path_parts = parts[1].split('/')
                if project_path_parts:
                    return project_path_parts[0]
        
        # 默认值
        return "default_project"
    
    def _build_project_root(self) -> str:
        """
        构建项目根目录路径.
        
        返回:
            str: 项目根目录的绝对路径
        """
        return os.path.join(self._graphrag_root, 'project', self._project_name)
    
    def _build_web_backend_root(self) -> str:
        """
        构建web/backend根目录路径.
        
        返回:
            str: web/backend根目录的绝对路径
        """
        return os.path.join(self._graphrag_root, 'web', 'backend')
    
    def _build_database_path(self) -> str:
        """
        构建数据库文件路径.
        
        返回:
            str: 数据库文件的绝对路径
        """
        return os.path.join(self._web_backend_root, 'data', 'project.db')
    
    @property
    def graphrag_root(self) -> str:
        """获取graphrag根目录."""
        return self._graphrag_root
    
    @property
    def project_name(self) -> str:
        """获取项目名称."""
        return self._project_name
    
    @property
    def project_root(self) -> str:
        """获取项目根目录."""
        return self._project_root
    
    @property
    def web_backend_root(self) -> str:
        """获取web/backend根目录."""
        return self._web_backend_root
    
    @property
    def database_path(self) -> str:
        """获取数据库文件路径."""
        return self._database_path
    
    def get_output_path(self, filename: str) -> str:
        """
        获取输出文件路径.
        
        参数:
            filename (str): 文件名
            
        返回:
            str: 完整的输出文件路径
        """
        return os.path.join(self._project_root, 'output', filename)
    
    def get_static_path(self, filename: str) -> str:
        """
        获取静态文件路径.
        
        参数:
            filename (str): 文件名
            
        返回:
            str: 完整的静态文件路径
        """
        return os.path.join(self._web_backend_root, 'static', filename)
    
    def debug_info(self) -> Dict[str, str]:
        """
        获取调试信息.
        
        返回:
            Dict[str, str]: 包含所有路径信息的字典
        """
        return {
            'current_working_directory': os.getcwd(),
            'config_root_dir': getattr(self.config, 'root_dir', 'N/A') if self.config else 'N/A',
            'graphrag_root': self._graphrag_root,
            'project_name': self._project_name,
            'project_root': self._project_root,
            'web_backend_root': self._web_backend_root,
            'database_path': self._database_path,
            'database_exists': str(os.path.exists(self._database_path))
        }


# 配置专门的报告日志记录器
def setup_report_logger(config: GraphRagConfig):
    """设置专门的报告生成日志记录器."""
    # 构建日志文件路径
    log_dir = os.path.join(config.root_dir, "logs")
    if not os.path.exists(log_dir):
        os.makedirs(log_dir, exist_ok=True)
    
    report_log_file = os.path.join(log_dir, "azathoth-index-report.log")
    
    # 创建专门的报告日志记录器
    report_logger = logging.getLogger("azathoth.index.report")
    report_logger.setLevel(logging.INFO)
    
    # 关键设置：阻止日志传播到父级记录器（避免输出到控制台）
    report_logger.propagate = False
    
    # 清除现有的处理器
    for handler in report_logger.handlers[:]:
        report_logger.removeHandler(handler)
    
    # 创建文件处理器
    file_handler = logging.FileHandler(report_log_file, encoding='utf-8')
    file_handler.setLevel(logging.INFO)
    
    # 创建格式化器
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    file_handler.setFormatter(formatter)
    
    # 添加处理器到日志记录器
    report_logger.addHandler(file_handler)
    
    return report_logger

# 创建统一的日志记录器,同时输出到专门文件和context.callbacks
def create_unified_logger(config: GraphRagConfig, context: PipelineRunContext = None):
    """创建统一的日志记录器,同时输出到专门文件和context.callbacks."""
    report_logger = setup_report_logger(config)
    
    class UnifiedLogger:
        def __init__(self, report_logger, context):
            self.report_logger = report_logger
            self.context = context
        
        def info(self, message):
            # 输出到专门的报告日志文件
            self.report_logger.info(message)
            # 同时输出到context.callbacks（如果存在）
            if self.context and self.context.callbacks:
                self.context.callbacks.log(message)
        
        def error(self, message):
            # 输出到专门的报告日志文件
            self.report_logger.error(message)
            # 同时输出到context.callbacks（如果存在）
            if self.context and self.context.callbacks:
                self.context.callbacks.error(message)
        
        def warning(self, message):
            # 输出到专门的报告日志文件
            self.report_logger.warning(message)
            # 同时输出到context.callbacks（如果存在）
            if self.context and self.context.callbacks:
                self.context.callbacks.warning(message)
    
    return UnifiedLogger(report_logger, context)

logger = logging.getLogger(__name__)


async def run_workflow(
    config: GraphRagConfig,
    context: PipelineRunContext,
) -> WorkflowFunctionOutput:
    """
    执行分析报告生成工作流.
    
    该工作流负责:
    1. 收集所有分析数据和统计信息;
    2. 生成可视化图表数据;
    3. 分析数据质量和性能指标;
    4. 生成综合分析报告;
    5. 保存报告文件到输出目录.
    
    参数:
        config (GraphRagConfig): 图形RAG配置对象,包含项目根目录等配置.
        context (PipelineRunContext): 流水线运行上下文,包含存储、状态等.
    
    返回:
        WorkflowFunctionOutput: 包含分析报告数据的工作流输出.
    """
    # 设置专门的报告日志记录器
    report_logger = setup_report_logger(config)
    report_logger.info("=== 开始生成分析报告 ===")
    report_logger.info(f"项目根目录: {config.root_dir}")
    report_logger.info(f"工作流开始时间: {datetime.now().isoformat()}")
    
    # 创建日志拦截器,让所有context.callbacks.log都同时输出到专门的报告日志文件
    original_log = context.callbacks.log
    original_error = context.callbacks.error
    original_warning = context.callbacks.warning
    
    def intercepted_log(message):
        # 只输出到专门的报告日志文件,不再输出到原始日志系统
        report_logger.info(message)
    
    def intercepted_error(message, error=None, stack=None, details=None):
        # 只输出到专门的报告日志文件,不再输出到原始日志系统
        if error:
            report_logger.error(f"{message}: {error}")
            if stack:
                report_logger.error(f"Stack trace: {stack}")
        else:
            report_logger.error(message)
    
    def intercepted_warning(message):
        # 只输出到专门的报告日志文件,不再输出到原始日志系统
        report_logger.warning(message)
    
    # 替换日志方法
    context.callbacks.log = intercepted_log
    context.callbacks.error = intercepted_error
    context.callbacks.warning = intercepted_warning
    
    context.callbacks.log("开始生成分析报告")
    
    try:
        # 收集基础统计数据
        stats = await collect_comprehensive_statistics(config, context)
        
        # 分析数据质量
        quality_metrics = await analyze_data_quality(context, stats)
        
        # 生成图表数据
        chart_data = await generate_chart_data(context, stats)
        
        # 生成性能分析
        performance_analysis = await generate_performance_analysis(context, stats)
        
        # 收集社区和实体数据
        communities_data = await collect_communities_data(context)
        entities_data = await collect_entities_data(context)
        
        # 调试日志：检查收集到的数据
        if report_logger:
            report_logger.info(f"=== 数据收集结果 ===")
            report_logger.info(f"社区数据数量: {len(communities_data) if communities_data else 0}")
            report_logger.info(f"实体数据数量: {len(entities_data) if entities_data else 0}")
            
            if communities_data:
                for i, comm in enumerate(communities_data[:3]):  # 显示前3个社区
                    report_logger.info(f"社区 {i+1}: title='{comm.get('title', 'N/A')}', level={comm.get('level', 'N/A')}, size={comm.get('size', 'N/A')}")
            else:
                report_logger.warning("社区数据为空！")
        
        # 构建综合报告
        report = await build_comprehensive_report(
            stats, quality_metrics, chart_data, performance_analysis, communities_data, entities_data, config, context, report_logger
        )
        
        # 保存报告文件
        await save_analysis_report(config, report, context, report_logger)
        
        # 记录完成日志
        report_logger.info("=== 分析报告生成完成 ===")
        report_logger.info(f"工作流完成时间: {datetime.now().isoformat()}")
        report_logger.info("报告生成成功,所有文件已保存到输出目录")
        
        context.callbacks.log("分析报告生成完成")
        return WorkflowFunctionOutput(result=report)
        
    except Exception as e:
        # 记录错误日志
        report_logger.error(f"=== 分析报告生成失败 ===")
        report_logger.error(f"错误时间: {datetime.now().isoformat()}")
        report_logger.error(f"错误详情: {str(e)}")
        report_logger.error(f"错误类型: {type(e).__name__}")
        
        context.callbacks.error(f"分析报告生成失败: {e}")
        return WorkflowFunctionOutput(result={"error": str(e)})


async def collect_comprehensive_statistics(
    config: GraphRagConfig, 
    context: PipelineRunContext
) -> Dict[str, Any]:
    """
    收集全面的统计数据.
    
    包括基础统计、分布统计、关联统计等.
    
    参数:
        config (GraphRagConfig): 图形RAG配置对象.
        context (PipelineRunContext): 流水线运行上下文.
    
    返回:
        Dict[str, Any]: 包含全面统计数据的字典.
    """
    stats = {
        "basic": {},
        "distributions": {},
        "relationships": {},
        "communities": {},
        "quality": {},
        "timestamp": datetime.now().isoformat()
    }
    
    # 基础统计
    basic_stats = {}
    
    # 实体统计
    if await storage_has_table("entities", context.storage):
        entities_df = await load_table_from_storage("entities", context.storage)
        basic_stats["entities"] = {
            "total": len(entities_df),
            "unique_types": len(entities_df['type'].unique()) if 'type' in entities_df.columns else 0,
            "avg_description_length": entities_df['description'].str.len().mean() if 'description' in entities_df.columns else 0
        }
        
        # 实体类型分布
        if 'type' in entities_df.columns:
            type_dist = entities_df['type'].value_counts().to_dict()
            stats["distributions"]["entity_types"] = type_dist
    
    # 关系统计
    if await storage_has_table("relationships", context.storage):
        relationships_df = await load_table_from_storage("relationships", context.storage)
        basic_stats["relationships"] = {
            "total": len(relationships_df),
            "unique_types": len(relationships_df['type'].unique()) if 'type' in relationships_df.columns else 0,
            "avg_weight": relationships_df['weight'].mean() if 'weight' in relationships_df.columns else 0
        }
        
        # 关系类型分布
        if 'type' in relationships_df.columns:
            rel_type_dist = relationships_df['type'].value_counts().to_dict()
            stats["distributions"]["relationship_types"] = rel_type_dist
        
        # 关系权重分布
        if 'weight' in relationships_df.columns:
            weight_ranges = {
                "0.0-0.2": len(relationships_df[(relationships_df['weight'] >= 0.0) & (relationships_df['weight'] < 0.2)]),
                "0.2-0.4": len(relationships_df[(relationships_df['weight'] >= 0.2) & (relationships_df['weight'] < 0.4)]),
                "0.4-0.6": len(relationships_df[(relationships_df['weight'] >= 0.4) & (relationships_df['weight'] < 0.6)]),
                "0.6-0.8": len(relationships_df[(relationships_df['weight'] >= 0.6) & (relationships_df['weight'] < 0.8)]),
                "0.8-1.0": len(relationships_df[(relationships_df['weight'] >= 0.8) & (relationships_df['weight'] <= 1.0)])
            }
            stats["distributions"]["relationship_weights"] = weight_ranges
    
    # 社区统计
    if await storage_has_table("communities", context.storage):
        communities_df = await load_table_from_storage("communities", context.storage)
        basic_stats["communities"] = {
            "total": len(communities_df),
            "levels": len(communities_df['level'].unique()) if 'level' in communities_df.columns else 1
        }
        
        # 社区层级分布
        if 'level' in communities_df.columns:
            level_dist = communities_df['level'].value_counts().sort_index().to_dict()
            stats["distributions"]["community_levels"] = level_dist
        
        # 社区大小分布 (如果有size字段)
        if 'size' in communities_df.columns:
            size_ranges = {
                "1-10": len(communities_df[(communities_df['size'] >= 1) & (communities_df['size'] <= 10)]),
                "11-50": len(communities_df[(communities_df['size'] >= 11) & (communities_df['size'] <= 50)]),
                "51-100": len(communities_df[(communities_df['size'] >= 51) & (communities_df['size'] <= 100)]),
                "100+": len(communities_df[communities_df['size'] > 100])
            }
            stats["distributions"]["community_sizes"] = size_ranges
    
    # 文档统计
    if await storage_has_table("documents", context.storage):
        documents_df = await load_table_from_storage("documents", context.storage)
        basic_stats["documents"] = {
            "total": len(documents_df),
            "avg_token_count": documents_df['token_count'].mean() if 'token_count' in documents_df.columns else 0
        }
    
    # 文本单元统计
    if await storage_has_table("text_units", context.storage):
        text_units_df = await load_table_from_storage("text_units", context.storage)
        basic_stats["text_units"] = {
            "total": len(text_units_df),
            "avg_token_count": text_units_df['token_count'].mean() if 'token_count' in text_units_df.columns else 0
        }
    
    stats["basic"] = basic_stats
    return stats


async def analyze_data_quality(
    context: PipelineRunContext, 
    stats: Dict[str, Any]
) -> Dict[str, Any]:
    """
    分析数据质量指标.
    
    参数:
        context (PipelineRunContext): 流水线运行上下文.
        stats (Dict[str, Any]): 基础统计数据.
    
    返回:
        Dict[str, Any]: 数据质量分析结果.
    """
    quality_metrics = {
        "completeness": {},
        "consistency": {},
        "accuracy": {},
        "overall_score": 0.0
    }
    
    scores = []
    
    # 完整性检查
    if await storage_has_table("entities", context.storage):
        entities_df = await load_table_from_storage("entities", context.storage)
        
        # 检查必要字段的完整性
        if 'description' in entities_df.columns:
            description_completeness = (entities_df['description'].notna().sum() / len(entities_df)) * 100
            quality_metrics["completeness"]["entity_descriptions"] = description_completeness
            scores.append(description_completeness)
        
        if 'type' in entities_df.columns:
            type_completeness = (entities_df['type'].notna().sum() / len(entities_df)) * 100
            quality_metrics["completeness"]["entity_types"] = type_completeness
            scores.append(type_completeness)
    
    # 一致性检查
    if await storage_has_table("relationships", context.storage):
        relationships_df = await load_table_from_storage("relationships", context.storage)
        
        # 检查关系权重的合理性
        if 'weight' in relationships_df.columns:
            valid_weights = relationships_df[
                (relationships_df['weight'] >= 0) & (relationships_df['weight'] <= 1)
            ]
            weight_consistency = (len(valid_weights) / len(relationships_df)) * 100
            quality_metrics["consistency"]["relationship_weights"] = weight_consistency
            scores.append(weight_consistency)
    
    # 准确性评估 (基于数据分布的合理性)
    entity_count = stats["basic"].get("entities", {}).get("total", 0)
    relationship_count = stats["basic"].get("relationships", {}).get("total", 0)
    
    if entity_count > 0 and relationship_count > 0:
        # 关系密度分析 (关系数/实体数的比例是否合理)
        relationship_density = relationship_count / entity_count
        if 0.5 <= relationship_density <= 10:  # 合理范围
            density_score = 100
        elif relationship_density < 0.5:
            density_score = max(0, relationship_density * 200)  # 线性衰减
        else:  # > 10
            density_score = max(0, 100 - (relationship_density - 10) * 5)  # 线性衰减
        
        quality_metrics["accuracy"]["relationship_density"] = {
            "value": relationship_density,
            "score": density_score
        }
        scores.append(density_score)
    
    # 计算总体质量分数
    if scores:
        quality_metrics["overall_score"] = sum(scores) / len(scores)
    
    return quality_metrics


async def generate_chart_data(
    context: PipelineRunContext, 
    stats: Dict[str, Any]
) -> Dict[str, Any]:
    """
    生成图表数据.
    
    参数:
        context (PipelineRunContext): 流水线运行上下文.
        stats (Dict[str, Any]): 基础统计数据.
    
    返回:
        Dict[str, Any]: 图表数据.
    """
    charts = {
        "pie_charts": {},
        "bar_charts": {},
        "line_charts": {},
        "network_stats": {}
    }
    
    # 实体类型饼图数据
    if "entity_types" in stats["distributions"]:
        entity_types = stats["distributions"]["entity_types"]
        charts["pie_charts"]["entity_types"] = {
            "title": "实体类型分布",
            "data": [{"name": k, "value": v} for k, v in entity_types.items()]
        }
    
    # 关系类型饼图数据
    if "relationship_types" in stats["distributions"]:
        rel_types = stats["distributions"]["relationship_types"]
        charts["pie_charts"]["relationship_types"] = {
            "title": "关系类型分布", 
            "data": [{"name": k, "value": v} for k, v in rel_types.items()]
        }
    
    # 社区层级柱状图数据
    if "community_levels" in stats["distributions"]:
        community_levels = stats["distributions"]["community_levels"]
        charts["bar_charts"]["community_levels"] = {
            "title": "社区层级分布",
            "data": [{"level": f"Level {k}", "count": v} for k, v in community_levels.items()]
        }
    
    # 关系权重分布柱状图数据
    if "relationship_weights" in stats["distributions"]:
        weight_ranges = stats["distributions"]["relationship_weights"]
        charts["bar_charts"]["relationship_weights"] = {
            "title": "关系权重分布",
            "data": [{"range": k, "count": v} for k, v in weight_ranges.items()]
        }
    
    # 网络统计
    entity_count = stats["basic"].get("entities", {}).get("total", 0)
    relationship_count = stats["basic"].get("relationships", {}).get("total", 0)
    community_count = stats["basic"].get("communities", {}).get("total", 0)
    
    charts["network_stats"] = {
        "density": relationship_count / max(entity_count, 1),
        "clustering": community_count / max(entity_count, 1),
        "connectivity": relationship_count / max(entity_count * (entity_count - 1) / 2, 1) if entity_count > 1 else 0
    }
    
    return charts


async def generate_performance_analysis(
    context: PipelineRunContext, 
    stats: Dict[str, Any]
) -> Dict[str, Any]:
    """
    生成性能分析报告.
    
    参数:
        context (PipelineRunContext): 流水线运行上下文.
        stats (Dict[str, Any]): 基础统计数据.
    
    返回:
        Dict[str, Any]: 性能分析结果.
    """
    performance = {
        "scale_analysis": {},
        "efficiency_metrics": {},
        "recommendations": []
    }
    
    # 规模分析
    entity_count = stats["basic"].get("entities", {}).get("total", 0)
    relationship_count = stats["basic"].get("relationships", {}).get("total", 0)
    community_count = stats["basic"].get("communities", {}).get("total", 0)
    
    performance["scale_analysis"] = {
        "size_category": _categorize_graph_size(entity_count),
        "complexity_level": _assess_complexity(entity_count, relationship_count, community_count),
        "scalability_score": _calculate_scalability_score(entity_count, relationship_count)
    }
    
    # 效率指标
    performance["efficiency_metrics"] = {
        "entity_relationship_ratio": relationship_count / max(entity_count, 1),
        "community_coverage": community_count / max(entity_count, 1),
        "information_density": _calculate_information_density(stats)
    }
    
    # 生成建议
    recommendations = []
    
    if entity_count < 100:
        recommendations.append("图谱规模较小,可考虑增加更多数据源或降低过滤阈值")
    elif entity_count > 10000:
        recommendations.append("图谱规模较大,建议优化查询性能和存储效率")
    
    if relationship_count / max(entity_count, 1) < 1:
        recommendations.append("关系密度较低,可检查实体抽取和关系识别的准确性")
    elif relationship_count / max(entity_count, 1) > 5:
        recommendations.append("关系密度较高,可考虑增加关系过滤条件")
    
    if community_count < entity_count * 0.1:
        recommendations.append("社区数量较少,可调整社区检测算法参数")
    
    performance["recommendations"] = recommendations
    
    return performance


async def collect_communities_data(context: PipelineRunContext) -> list:
    """收集社区数据,包括根层级社区详细信息,优先从community_reports.parquet获取完整信息."""
    try:
        communities = []
        community_reports_map = {}
        
        # 首先从community_reports.parquet获取完整社区报告信息
        if await storage_has_table("community_reports", context.storage):
            try:
                community_reports_df = await load_table_from_storage("community_reports", context.storage)
                if context and context.callbacks:
                    context.callbacks.log(f"成功加载community_reports数据: {len(community_reports_df)} 行")
                    context.callbacks.log(f"community_reports表列名: {list(community_reports_df.columns)}")
                    context.callbacks.log(f"community_reports前3行数据预览:")
                    for i, (_, row) in enumerate(community_reports_df.head(3).iterrows()):
                        context.callbacks.log(f"  行 {i+1}: {dict(row)}")
                
                # 创建完整的社区报告映射 - 包含所有详细信息
                def safe_convert_reports(value, default_type=str):
                    """安全转换数据类型,确保可JSON序列化."""
                    import numpy as np
                    
                    if value is None:
                        return default_type() if default_type == str else (0 if default_type in [int, float] else "")
                    
                    # 处理numpy数组和pandas对象
                    try:
                        if hasattr(value, 'item') and np.isscalar(value):  # numpy scalar
                            return value.item()
                        elif hasattr(value, 'tolist'):  # numpy array
                            converted = value.tolist()
                            # 如果是复杂对象的列表,转换为字符串表示
                            if isinstance(converted, list) and len(converted) > 0:
                                if isinstance(converted[0], dict):
                                    # 对于findings这样的字典数组,转换为JSON字符串
                                    import json
                                    return json.dumps(converted, ensure_ascii=False)
                                else:
                                    return converted
                            else:
                                return converted
                        elif hasattr(value, 'iloc'):  # pandas series
                            return str(value)
                        else:
                            # 尝试直接转换
                            if default_type == str:
                                return str(value)
                            elif default_type == int:
                                return int(value) if isinstance(value, (int, float)) else 0
                            elif default_type == float:
                                return float(value) if isinstance(value, (int, float)) else 0.0
                            else:
                                return default_type(value)
                    except Exception as e:
                        # 如果转换失败,回退到字符串表示
                        if context and context.callbacks:
                            context.callbacks.log(f"数据转换警告: {e}, 值: {type(value)}, 使用字符串表示")
                        return str(value) if default_type == str else (0 if default_type in [int, float] else "")
                
                for _, row in community_reports_df.iterrows():
                    community_num = safe_convert_reports(row.get('community', ''), str)  # 使用community字段
                    if community_num != '':
                        community_reports_map[community_num] = {
                            'title': safe_convert_reports(row.get('title', ''), str),
                            'full_content': safe_convert_reports(row.get('full_content', ''), str),
                            'summary': safe_convert_reports(row.get('summary', ''), str),
                            'findings': safe_convert_reports(row.get('findings', ''), str),
                            'rank': safe_convert_reports(row.get('rank', 0), int),
                            'rank_explanation': safe_convert_reports(row.get('rank_explanation', ''), str),
                            'rating': safe_convert_reports(row.get('rating', 0.0), float),
                            'rating_explanation': safe_convert_reports(row.get('rating_explanation', ''), str)
                        }
                        if context and context.callbacks:
                            context.callbacks.log(f"收集community_reports详细信息: community='{community_num}', title='{safe_convert_reports(row.get('title', ''), str)}', content_length={len(str(safe_convert_reports(row.get('full_content', ''), str)))}")
                
                if context and context.callbacks:
                    context.callbacks.log(f"成功创建社区报告映射: {len(community_reports_map)} 个社区")
                    
            except Exception as e:
                if context and context.callbacks:
                    context.callbacks.warning(f"加载community_reports失败: {e}")
                community_reports_map = {}
        else:
            if context and context.callbacks:
                context.callbacks.warning("community_reports表不存在")
            community_reports_map = {}
        
        # 从communities表获取基础结构信息
        if await storage_has_table("communities", context.storage):
            communities_df = await load_table_from_storage("communities", context.storage)
            
            if context and context.callbacks:
                context.callbacks.log(f"成功加载communities表: {len(communities_df)} 行")
                context.callbacks.log(f"communities表列名: {list(communities_df.columns)}")
                context.callbacks.log(f"前3行数据预览:")
                for i, (_, row) in enumerate(communities_df.head(3).iterrows()):
                    context.callbacks.log(f"  行 {i+1}: {dict(row)}")
            
            # 收集所有社区信息,优先使用community_reports的详细数据
            for _, row in communities_df.iterrows():
                community_num = row.get('community', '')  # 使用community字段进行关联
                community_id = row.get('id', '')
                
                # 确保community_num为字符串类型以匹配映射键
                community_num_str = str(community_num)
                
                # 从community_reports获取详细信息
                detailed_info = community_reports_map.get(community_num_str, {})
                
                # 调试日志：检查数据关联
                if context and context.callbacks:
                    context.callbacks.log(f"数据关联调试: community={community_num}({type(community_num).__name__}) -> '{community_num_str}'(str), 映射键={list(community_reports_map.keys())}, 找到详细信息={bool(detailed_info)}")
                    if detailed_info:
                        context.callbacks.log(f"详细信息内容: title='{detailed_info.get('title', 'N/A')}', summary长度={len(str(detailed_info.get('summary', '')))}")
                
                # 构建社区信息,优先使用detailed_info的数据,确保数据类型可JSON序列化
                def safe_convert(value, default_type=str):
                    """安全转换数据类型,确保可JSON序列化."""
                    import numpy as np
                    
                    if value is None:
                        return default_type() if default_type == str else (0 if default_type in [int, float] else "")
                    
                    # 处理numpy数组和pandas对象
                    try:
                        if hasattr(value, 'item') and np.isscalar(value):  # numpy scalar
                            return value.item()
                        elif hasattr(value, 'tolist'):  # numpy array
                            converted = value.tolist()
                            # 如果是复杂对象的列表,转换为字符串表示
                            if isinstance(converted, list) and len(converted) > 0:
                                if isinstance(converted[0], dict):
                                    # 对于复杂字典数组,转换为JSON字符串
                                    import json
                                    return json.dumps(converted, ensure_ascii=False)
                                else:
                                    return converted
                            else:
                                return converted
                        elif hasattr(value, 'iloc'):  # pandas series
                            return str(value)
                        else:
                            # 尝试直接转换
                            if default_type == str:
                                return str(value)
                            elif default_type == int:
                                return int(value) if isinstance(value, (int, float)) else 0
                            elif default_type == float:
                                return float(value) if isinstance(value, (int, float)) else 0.0
                            else:
                                return default_type(value)
                    except Exception as e:
                        # 如果转换失败,回退到字符串表示
                        if context and context.callbacks:
                            context.callbacks.log(f"数据转换警告: {e}, 值: {type(value)}, 使用字符串表示")
                        return str(value) if default_type == str else (0 if default_type in [int, float] else "")
                
                community = {
                    'community_id': safe_convert(community_num, str),
                    'title': safe_convert(detailed_info.get('title') or row.get('title', f'社区 {community_num}'), str),
                    'size': safe_convert(row.get('size', 0), int),
                    'level': safe_convert(row.get('level', 0), int),
                    'full_content': safe_convert(detailed_info.get('full_content') or row.get('full_content', ''), str),
                    'summary': safe_convert(detailed_info.get('summary', ''), str),
                    'findings': safe_convert(detailed_info.get('findings', ''), str),
                    'rank': safe_convert(detailed_info.get('rank', 0), int),
                    'rank_explanation': safe_convert(detailed_info.get('rank_explanation', ''), str),
                    'rating': safe_convert(detailed_info.get('rating', 0.0), float),
                    'rating_explanation': safe_convert(detailed_info.get('rating_explanation', ''), str),
                    # 保留原有字段以兼容性
                    'keywords': safe_convert(row.get('keywords', ''), str),
                    'description': safe_convert(row.get('description', ''), str)
                }
                communities.append(community)
                
                if context and context.callbacks:
                    context.callbacks.log(f"处理社区: community={community_num}, id={community_id}, title='{community['title']}', has_detailed_content={bool(detailed_info)}")
                    context.callbacks.log(f"最终社区数据: title='{community['title']}', summary长度={len(str(community.get('summary', '')))}, full_content长度={len(str(community.get('full_content', '')))}")
            
            # 按重要性排序：先按rank,再按size
            communities = sorted(communities, key=lambda x: (x.get('rank', 0), x.get('size', 0)), reverse=True)
            
            # 记录日志
            if context and context.callbacks:
                context.callbacks.log(f"成功收集社区数据: {len(communities)} 个社区")
                root_communities = [c for c in communities if c.get('level', 0) == 0]
                context.callbacks.log(f"根层级社区数量: {len(root_communities)}")
                for i, comm in enumerate(root_communities[:3]):  # 显示前3个根社区
                    context.callbacks.log(f"根社区 {i+1}: {comm['title']} (成员数: {comm['size']}, 评级: {comm.get('rank', 'N/A')})")
            
            return communities
        else:
            if context and context.callbacks:
                context.callbacks.warning("communities表不存在")
            return []
            
    except Exception as e:
        if context and context.callbacks:
            context.callbacks.warning(f"收集社区数据失败: {e}")
    return []


async def _get_project_subject_direct(config: GraphRagConfig, context: PipelineRunContext, report_logger = None) -> str:
    """直接获取项目分析领域,使用和项目名称获取完全相同的逻辑."""
    try:
        # 尝试从SQLite数据库的project表获取项目分析领域
        import sqlite3
        
        # 使用路径管理器构建数据库路径
        path_manager = ProjectPathManager(config)
        db_path = path_manager.database_path
        
        if report_logger:
            report_logger.info(f"使用路径管理器获取数据库路径: {db_path}")
        else:
            context.callbacks.log(f"使用路径管理器获取数据库路径: {db_path}")
        
        if os.path.exists(db_path):
            if report_logger:
                report_logger.info(f"找到数据库文件: {db_path}")
            else:
                context.callbacks.log(f"找到数据库文件: {db_path}")
            
            # 连接数据库
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            try:
                # 查询项目分析领域
                cursor.execute("SELECT subject FROM project WHERE storage_name=?", (os.path.basename(config.root_dir),))
                result = cursor.fetchone()
                
                if result and result[0]:
                    subject = result[0]
                    if report_logger:
                        report_logger.info(f"成功从数据库获取项目分析领域: '{subject}'")
                    else:
                        context.callbacks.log(f"成功从数据库获取项目分析领域: '{subject}'")
                    return subject
                else:
                    if report_logger:
                        report_logger.warning(f"数据库中未找到项目: {os.path.basename(config.root_dir)}")
                    else:
                        context.callbacks.warning(f"数据库中未找到项目: {os.path.basename(config.root_dir)}")
                    # 尝试从info.json获取
                    info_path = os.path.join(config.root_dir, "info.json")
                    if os.path.exists(info_path):
                        with open(info_path, 'r', encoding='utf-8') as f:
                            info_data = json.load(f)
                            subject = info_data.get('basicInfo', {}).get('data', {}).get('subject', '')
                            if not subject or subject.strip() == '':
                                subject = "未指定"
                            else:
                                if report_logger:
                                    report_logger.info(f"从info.json获取项目分析领域: '{subject}'")
                                else:
                                    context.callbacks.log(f"从info.json获取项目分析领域: '{subject}'")
                            return subject
                    else:
                        return "未指定"
            finally:
                conn.close()
                if report_logger:
                    report_logger.info("数据库连接已关闭")
                else:
                    context.callbacks.log("数据库连接已关闭")
        else:
            if report_logger:
                report_logger.warning(f"数据库文件不存在: {db_path}")
            else:
                context.callbacks.warning(f"数据库文件不存在: {db_path}")
            # 尝试从info.json获取
            info_path = os.path.join(config.root_dir, "info.json")
            if os.path.exists(info_path):
                with open(info_path, 'r', encoding='utf-8') as f:
                    info_data = json.load(f)
                    subject = info_data.get('basicInfo', {}).get('data', {}).get('subject', '')
                    if not subject or subject.strip() == '':
                        subject = "未指定"
                    else:
                        if report_logger:
                            report_logger.info(f"从info.json获取项目分析领域: '{subject}'")
                        else:
                            context.callbacks.log(f"从info.json获取项目分析领域: '{subject}'")
                    return subject
            else:
                return "未指定"
    except Exception as e:
        if report_logger:
            report_logger.warning(f"获取项目分析领域失败: {e}")
        else:
            context.callbacks.warning(f"获取项目分析领域失败: {e}")
        return "未指定"


async def calculate_total_word_count_safe(context: PipelineRunContext) -> str:
    """安全地计算总字数统计."""
    try:
        context.callbacks.log("开始计算总字数统计...")
        result = await calculate_total_word_count(context)
        context.callbacks.log(f"成功计算总字数统计: {result}")
        return result
    except Exception as e:
        context.callbacks.error(f"计算总字数统计失败: {e}")
        return "N/A"


async def collect_file_list_safe(context: PipelineRunContext) -> list:
    """安全地收集文件清单信息."""
    try:
        context.callbacks.log("开始收集文件清单信息...")
        result = await collect_file_list(context)
        context.callbacks.log(f"成功收集文件清单信息: {len(result)} 个文件")
        return result
    except Exception as e:
        context.callbacks.error(f"收集文件清单信息失败: {e}")
        return []


async def get_project_subject(config: GraphRagConfig, context: PipelineRunContext) -> str:
    """获取项目分析领域."""
    try:
        import sqlite3
        
        # 使用路径管理器构建数据库路径
        path_manager = ProjectPathManager(config)
        db_path = path_manager.database_path
        
        if os.path.exists(db_path):
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            try:
                cursor.execute("SELECT subject FROM project WHERE storage_name=?", (os.path.basename(config.root_dir),))
                result = cursor.fetchone()
                
                if result and result[0]:
                    return result[0]
            finally:
                conn.close()
    except Exception as e:
        context.callbacks.warning(f"获取项目领域失败: {e}")
    
    return "未指定"


async def calculate_total_word_count(context: PipelineRunContext) -> str:
    """计算总字数统计."""
    try:
        if await storage_has_table("text_units", context.storage):
            text_units_df = await load_table_from_storage("text_units", context.storage)
            if not text_units_df.empty and 'text' in text_units_df.columns:
                total_chars = sum(len(str(text)) for text in text_units_df['text'] if text)
                # 估算字数（中文字符）
                word_count = total_chars
                if word_count < 1000:
                    return f"{word_count} 字"
                elif word_count < 10000:
                    return f"{word_count/1000:.1f}K 字"
                else:
                    return f"{word_count/10000:.1f}万 字"
    except Exception as e:
        context.callbacks.warning(f"计算总字数失败: {e}")
    
    return "N/A"


async def collect_file_list(context: PipelineRunContext) -> list:
    """收集文件清单信息."""
    try:
        if await storage_has_table("documents", context.storage):
            documents_df = await load_table_from_storage("documents", context.storage)
            file_list = []
            
            for _, row in documents_df.iterrows():
                filename = row.get('title', '未知文件')
                text_content = row.get('text', '')
                
                # 计算文件大小（文本长度）
                file_size = len(text_content.encode('utf-8'))
                
                # 计算字数
                word_count = len(text_content)
                
                file_list.append({
                    'filename': filename,
                    'size': file_size,
                    'word_count': word_count
                })
            
            return file_list
    except Exception as e:
        context.callbacks.warning(f"收集文件清单失败: {e}")
    
    return []


async def generate_community_structure_diagram(communities: list, context: PipelineRunContext = None) -> Dict[str, Any]:
    """生成社区结构示意图数据."""
    try:
        if context and context.callbacks:
            context.callbacks.log("开始生成社区结构示意图数据...")
        
        # 按层级分组社区
        level_groups = {}
        for community in communities:
            level = community.get('level', 0)
            if level not in level_groups:
                level_groups[level] = []
            level_groups[level].append(community)
        
        # 生成层级结构数据
        structure_data = {
            'levels': [],
            'connections': [],
            'root_communities': [],
            'total_levels': len(level_groups)
        }
        
        # 处理每个层级
        for level in sorted(level_groups.keys()):
            level_communities = level_groups[level]
            level_data = {
                'level': level,
                'community_count': len(level_communities),
                'communities': []
            }
            
            for comm in level_communities:
                comm_data = {
                    'id': f"level_{level}_{comm['title'][:10]}",  # 生成唯一ID
                    'title': comm['title'],
                    'size': comm['size'],
                    'level': level,
                    'keywords': comm.get('keywords', ''),
                    'description': comm.get('description', '')
                }
                level_data['communities'].append(comm_data)
                
                # 如果是根层级,添加到根社区列表
                if level == 0:
                    structure_data['root_communities'].append(comm_data)
            
            structure_data['levels'].append(level_data)
        
        # 生成层级间连接关系（简化版）
        for i in range(len(structure_data['levels']) - 1):
            current_level = structure_data['levels'][i]
            next_level = structure_data['levels'][i + 1]
            
            # 为每个层级创建连接
            for curr_comm in current_level['communities']:
                for next_comm in next_level['communities']:
                    structure_data['connections'].append({
                        'from': curr_comm['id'],
                        'to': next_comm['id'],
                        'type': 'hierarchy'
                    })
        
        if context and context.callbacks:
            context.callbacks.log(f"社区结构示意图生成完成: {len(structure_data['levels'])} 个层级, {len(structure_data['connections'])} 个连接")
            context.callbacks.log(f"根社区数量: {len(structure_data['root_communities'])}")
        
        return structure_data
        
    except Exception as e:
        if context and context.callbacks:
            context.callbacks.error(f"生成社区结构示意图失败: {e}")
        return {}

async def collect_entities_data(context: PipelineRunContext) -> list:
    """收集实体数据,包含更多字段信息."""
    try:
        if await storage_has_table("entities", context.storage):
            entities_df = await load_table_from_storage("entities", context.storage)
            entities = []
            
            # 打印可用字段用于调试
            if context and context.callbacks:
                context.callbacks.log(f"实体表可用字段: {list(entities_df.columns)}")
                context.callbacks.log(f"实体表行数: {len(entities_df)}")
            
            for _, row in entities_df.iterrows():
                entity_data = {
                    'title': row.get('title', ''),
                    'type': row.get('type', ''),
                    'description': row.get('description', '')
                }
                
                # 尝试获取 degree 和 frequency 字段
                if 'degree' in entities_df.columns:
                    entity_data['degree'] = row.get('degree', 0)
                if 'frequency' in entities_df.columns:
                    entity_data['frequency'] = row.get('frequency', 0)
                
                # 尝试获取其他可能的字段
                for col in ['rank', 'weight', 'importance_score', 'graph_embedding']:
                    if col in entities_df.columns:
                        entity_data[col] = row.get(col, 0)
                
                entities.append(entity_data)
            
            return entities
    except Exception as e:
        context.callbacks.warning(f"收集实体数据失败: {e}")
    return []


async def build_comprehensive_report(
    stats: Dict[str, Any],
    quality_metrics: Dict[str, Any], 
    chart_data: Dict[str, Any],
    performance_analysis: Dict[str, Any],
    communities_data: list = None,
    entities_data: list = None,
    config: GraphRagConfig = None,
    context: PipelineRunContext = None,
    report_logger = None
) -> Dict[str, Any]:
    """
    构建综合分析报告.
    
    参数:
        stats (Dict[str, Any]): 基础统计数据.
        quality_metrics (Dict[str, Any]): 数据质量指标.
        chart_data (Dict[str, Any]): 图表数据.
        performance_analysis (Dict[str, Any]): 性能分析.
        communities_data (list, optional): 社区数据列表.
        entities_data (list, optional): 实体数据列表.
        config (GraphRagConfig, optional): 图形RAG配置对象.
        context (PipelineRunContext, optional): 管道运行上下文.
    
    返回:
        Dict[str, Any]: 综合分析报告.
    """
    report = {
        "metadata": {
            "generated_at": datetime.now().isoformat(),
            "report_version": "1.0",
            "report_type": "comprehensive_analysis"
        },
        "project_info": {
            "analysis_direction": await _get_project_subject_direct(config, context, report_logger)
        },
        "file_info": {
            "total_text_length": f"{stats.get('basic', {}).get('text_units', {}).get('total', 0)} 个文本块",
            "total_word_count": await calculate_total_word_count_safe(context),
            "total_documents": stats.get('basic', {}).get('documents', {}).get('total', 0)
        },
        "file_list": await collect_file_list_safe(context),
        "community_info": {
            "top_level_communities": len([c for c in (communities_data or []) if c.get('level', 0) == 0]),
            "community_structure": await generate_community_structure_diagram(communities_data, context) if communities_data else {},
            "root_communities_detail": [c for c in (communities_data or []) if c.get('level', 0) == 0]
        },
        "executive_summary": _generate_executive_summary(stats, quality_metrics, performance_analysis),
        "statistics": stats,
        "quality_assessment": quality_metrics,
        "visualizations": chart_data,
        "performance_analysis": performance_analysis,
        "communities": communities_data or [],
        "entities": entities_data or [],
        "relationships": await collect_graph_data_safe(context, report_logger, config)
    }
    
    # 添加调试日志
    if report_logger:
        report_logger.info(f"build_comprehensive_report: 构建的报告包含以下键: {list(report.keys())}")
        report_logger.info(f"build_comprehensive_report: relationships 数据数量: {len(report.get('relationships', []))}")
        report_logger.info(f"build_comprehensive_report: entities 数据数量: {len(report.get('entities', []))}")
        report_logger.info(f"build_comprehensive_report: communities 数据数量: {len(report.get('communities', []))}")
    
    return report


async def save_analysis_report(config: GraphRagConfig, report: Dict[str, Any], context: PipelineRunContext, report_logger = None) -> None:
    """
    保存分析报告到文件.
    
    参数:
        config (GraphRagConfig): 图形RAG配置对象.
        report (Dict[str, Any]): 分析报告数据.
        context (PipelineRunContext): 管道运行上下文,用于访问数据库.
    """
    try:
        # 使用专门的报告日志记录器
        if report_logger:
            report_logger.info("=== 开始保存分析报告 ===")
            report_logger.info(f"项目根目录: {config.root_dir}")
            
            # 创建输出目录
            output_dir = os.path.join(config.root_dir, "output")
            report_logger.info(f"输出目录: {output_dir}")
            
            if not os.path.exists(output_dir):
                report_logger.info(f"创建输出目录: {output_dir}")
                os.makedirs(output_dir, exist_ok=True)
            
            # 检查目录权限
            if not os.access(output_dir, os.W_OK):
                report_logger.error(f"输出目录无写入权限: {output_dir}")
                raise PermissionError(f"无法写入输出目录: {output_dir}")
            
            report_logger.info(f"输出目录权限检查通过,可写: {output_dir}")
            
            # 保存完整的JSON报告
            report_path = os.path.join(output_dir, "analysis_report.json")
            report_logger.info(f"JSON报告路径: {report_path}")
            
            try:
                with open(report_path, 'w', encoding='utf-8') as f:
                    json.dump(report, f, ensure_ascii=False, indent=2)
                report_logger.info(f"JSON报告写入完成: {report_path}")
                
                # 验证JSON文件
                if os.path.exists(report_path):
                    json_size = os.path.getsize(report_path)
                    report_logger.info(f"JSON文件验证成功: {report_path}, 大小: {json_size} 字节")
                else:
                    report_logger.error(f"JSON文件写入失败: {report_path} 不存在")
                    raise FileNotFoundError(f"JSON文件写入失败: {report_path}")
            except Exception as e:
                report_logger.error(f"JSON报告保存失败: {e}")
                raise
        else:
            # 如果没有report_logger,回退到原始方法
            context.callbacks.log("=== 开始保存分析报告 ===")
            context.callbacks.log(f"项目根目录: {config.root_dir}")
            
            # 创建输出目录
            output_dir = os.path.join(config.root_dir, "output")
            context.callbacks.log(f"输出目录: {output_dir}")
            
            if not os.path.exists(output_dir):
                context.callbacks.log(f"创建输出目录: {output_dir}")
                os.makedirs(output_dir, exist_ok=True)
            
            # 检查目录权限
            if not os.access(output_dir, os.W_OK):
                context.callbacks.error(f"输出目录无写入权限: {output_dir}")
                raise PermissionError(f"无法写入输出目录: {output_dir}")
            
            context.callbacks.log(f"输出目录权限检查通过,可写: {output_dir}")
            
            # 保存完整的JSON报告
            report_path = os.path.join(output_dir, "analysis_report.json")
            context.callbacks.log(f"JSON报告路径: {report_path}")
            
            try:
                with open(report_path, 'w', encoding='utf-8') as f:
                    json.dump(report, f, ensure_ascii=False, indent=2)
                context.callbacks.log(f"JSON报告写入完成: {report_path}")
                
                # 验证JSON文件
                if os.path.exists(report_path):
                    json_size = os.path.getsize(report_path)
                    context.callbacks.log(f"JSON文件验证成功: {report_path}, 大小: {json_size} 字节")
                else:
                    context.callbacks.error(f"JSON文件写入失败: {report_path} 不存在")
                    raise FileNotFoundError(f"JSON文件写入失败: {report_path}")
            except Exception as e:
                context.callbacks.error(f"JSON报告保存失败: {e}")
                raise
        
        # 保存简化的HTML报告(用于可视化)
        html_report_path = os.path.join(output_dir, "analysis_report.html")
        if report_logger:
            report_logger.info(f"HTML报告路径: {html_report_path}")
        else:
            context.callbacks.log(f"HTML报告路径: {html_report_path}")
        
        # 从数据库中获取项目名称
        project_name = "<项目名称>"
        try:
            # 尝试从SQLite数据库的project表获取项目名称
            import sqlite3
            
            # 使用路径管理器构建数据库路径
            path_manager = ProjectPathManager(config)
            db_path = path_manager.database_path
            
            if os.path.exists(db_path):
                if report_logger:
                    report_logger.info(f"找到数据库文件: {db_path}")
                else:
                    context.callbacks.log(f"找到数据库文件: {db_path}")
                
                # 连接数据库
                conn = sqlite3.connect(db_path)
                cursor = conn.cursor()
                
                try:
                    # 查询项目名称
                    cursor.execute("SELECT name FROM project WHERE storage_name=?", (os.path.basename(config.root_dir),))
                    result = cursor.fetchone()
                    
                    if result:
                        project_name = result[0]
                        if report_logger:
                            report_logger.info(f"成功从数据库获取项目名称: '{project_name}'")
                        else:
                            context.callbacks.log(f"成功从数据库获取项目名称: '{project_name}'")
                    else:
                        if report_logger:
                            report_logger.warning(f"数据库中未找到项目: {os.path.basename(config.root_dir)}")
                        else:
                            context.callbacks.warning(f"数据库中未找到项目: {os.path.basename(config.root_dir)}")
                        # 尝试从info.json获取
                        info_path = os.path.join(config.root_dir, "info.json")
                        if os.path.exists(info_path):
                            with open(info_path, 'r', encoding='utf-8') as f:
                                info_data = json.load(f)
                                project_name = info_data.get('basicInfo', {}).get('data', {}).get('name', '')
                                if not project_name or project_name.strip() == '':
                                    project_name = "<项目名称>"
                                else:
                                    if report_logger:
                                        report_logger.info(f"从info.json获取项目名称: '{project_name}'")
                                    else:
                                        context.callbacks.log(f"从info.json获取项目名称: '{project_name}'")
                        else:
                            project_name = "<项目名称>"
                finally:
                    conn.close()
                    if report_logger:
                        report_logger.info("数据库连接已关闭")
                    else:
                        context.callbacks.log("数据库连接已关闭")
            else:
                if report_logger:
                    report_logger.warning(f"数据库文件不存在: {db_path}")
                else:
                    context.callbacks.warning(f"数据库文件不存在: {db_path}")
                # 尝试从info.json获取
                info_path = os.path.join(config.root_dir, "info.json")
                if os.path.exists(info_path):
                    with open(info_path, 'r', encoding='utf-8') as f:
                        info_data = json.load(f)
                        project_name = info_data.get('basicInfo', {}).get('data', {}).get('name', '')
                        if not project_name or project_name.strip() == '':
                            project_name = "<项目名称>"
                        else:
                            if report_logger:
                                report_logger.info(f"从info.json获取项目名称: '{project_name}'")
                            else:
                                context.callbacks.log(f"从info.json获取项目名称: '{project_name}'")
                else:
                    project_name = "<项目名称>"
        except Exception as e:
            if report_logger:
                report_logger.warning(f"获取项目名称失败: {e}")
            else:
                context.callbacks.warning(f"获取项目名称失败: {e}")
            project_name = "<项目名称>"
        
        if report_logger:
            report_logger.info(f"=== 开始生成HTML报告 ===")
            report_logger.info(f"项目名称: '{project_name}'")
            report_logger.info(f"报告数据结构键: {list(report.keys())}")
        else:
            context.callbacks.log(f"=== 开始生成HTML报告 ===")
            context.callbacks.log(f"项目名称: '{project_name}'")
            context.callbacks.log(f"报告数据结构键: {list(report.keys())}")
        
        # 检查报告数据完整性
        if not report.get("executive_summary"):
            if report_logger:
                report_logger.warning("报告缺少executive_summary部分")
            else:
                context.callbacks.warning("报告缺少executive_summary部分")
        if not report.get("communities"):
            if report_logger:
                report_logger.warning("报告缺少communities部分")
            else:
                context.callbacks.warning("报告缺少communities部分")
        if not report.get("entities"):
            if report_logger:
                report_logger.warning("报告缺少entities部分")
            else:
                context.callbacks.warning("报告缺少entities部分")
        
        # 验证报告时间
        metadata = report.get('metadata', {})
        generated_at = metadata.get('generated_at', '')
        if report_logger:
            report_logger.info(f"报告生成时间: {generated_at}")
        else:
            context.callbacks.log(f"报告生成时间: {generated_at}")
        
        if generated_at:
            try:
                from datetime import datetime
                parsed_time = datetime.fromisoformat(generated_at)
                current_time = datetime.now()
                time_diff = (current_time - parsed_time).total_seconds()
                if report_logger:
                    report_logger.info(f"时间解析成功: {parsed_time}")
                    report_logger.info(f"当前时间: {current_time}")
                    report_logger.info(f"时间差: {time_diff:.2f} 秒")
                else:
                    context.callbacks.log(f"时间解析成功: {parsed_time}")
                    context.callbacks.log(f"当前时间: {current_time}")
                    context.callbacks.log(f"时间差: {time_diff:.2f} 秒")
                
                if time_diff > 300:  # 5分钟
                    if report_logger:
                        report_logger.warning(f"报告时间与当前时间相差较大: {time_diff:.2f} 秒")
                    else:
                        context.callbacks.warning(f"报告时间与当前时间相差较大: {time_diff:.2f} 秒")
            except Exception as e:
                if report_logger:
                    report_logger.warning(f"时间验证失败: {e}")
                else:
                    context.callbacks.warning(f"时间验证失败: {e}")
        else:
            if report_logger:
                report_logger.warning("报告元数据中缺少生成时间")
            else:
                context.callbacks.warning("报告元数据中缺少生成时间")
        
        # 生成HTML内容
        html_content = _generate_html_report(report, project_name, context, report_logger, config)
        if report_logger:
            report_logger.info(f"HTML内容生成完成,长度: {len(html_content)} 字符")
        else:
            context.callbacks.log(f"HTML内容生成完成,长度: {len(html_content)} 字符")
        
        # 检查HTML内容是否为空或异常
        if len(html_content) < 100:
            if report_logger:
                report_logger.error(f"HTML内容异常短: {len(html_content)} 字符")
                report_logger.error(f"HTML内容前100字符: {html_content[:100]}")
            else:
                context.callbacks.error(f"HTML内容异常短: {len(html_content)} 字符")
                context.callbacks.error(f"HTML内容前100字符: {html_content[:100]}")
            raise ValueError("HTML内容生成异常")
        
        # 检查HTML内容是否包含基本结构
        if "<!DOCTYPE html>" not in html_content:
            if report_logger:
                report_logger.error("HTML内容缺少DOCTYPE声明")
            else:
                context.callbacks.error("HTML内容缺少DOCTYPE声明")
            raise ValueError("HTML内容格式异常")
        
        if "<html" not in html_content:
            if report_logger:
                report_logger.error("HTML内容缺少html标签")
            else:
                context.callbacks.error("HTML内容缺少html标签")
            raise ValueError("HTML内容格式异常")
        
        if report_logger:
            report_logger.info("HTML内容格式验证通过")
        else:
            context.callbacks.log("HTML内容格式验证通过")
        
        # 如果存在旧的HTML文件,先删除
        if os.path.exists(html_report_path):
            old_size = os.path.getsize(html_report_path)
            if report_logger:
                report_logger.info(f"发现旧HTML文件,大小: {old_size} 字节,准备覆盖")
            else:
                context.callbacks.log(f"发现旧HTML文件,大小: {old_size} 字节,准备覆盖")
            try:
                os.remove(html_report_path)
                if report_logger:
                    report_logger.info(f"旧HTML文件删除成功: {html_report_path}")
                else:
                    context.callbacks.log(f"旧HTML文件删除成功: {html_report_path}")
            except Exception as e:
                if report_logger:
                    report_logger.warning(f"删除旧HTML文件失败: {e}")
                else:
                    context.callbacks.warning(f"删除旧HTML文件失败: {e}")
        
        # 写入HTML文件
        if report_logger:
            report_logger.info(f"开始写入HTML文件: {html_report_path}")
        else:
            context.callbacks.log(f"开始写入HTML文件: {html_report_path}")
        try:
            with open(html_report_path, 'w', encoding='utf-8') as f:
                f.write(html_content)
                if report_logger:
                    report_logger.info(f"HTML文件写入完成")
                else:
                    context.callbacks.log(f"HTML文件写入完成")
                
                # 强制刷新文件系统缓存
                if hasattr(os, 'sync'):
                    os.sync()
                    if report_logger:
                        report_logger.info("文件系统缓存已刷新")
                    else:
                        context.callbacks.log("文件系统缓存已刷新")
                
        except Exception as e:
            if report_logger:
                report_logger.error(f"HTML文件写入失败: {e}")
            else:
                context.callbacks.error(f"HTML文件写入失败: {e}")
            raise
        
        # 验证文件是否真的被写入
        if os.path.exists(html_report_path):
            file_size = os.path.getsize(html_report_path)
            if report_logger:
                report_logger.info(f"HTML文件验证成功: {html_report_path}, 大小: {file_size} 字节")
            else:
                context.callbacks.log(f"HTML文件验证成功: {html_report_path}, 大小: {file_size} 字节")
            
            # 检查文件权限
            if os.access(html_report_path, os.R_OK):
                if report_logger:
                    report_logger.info(f"HTML文件可读权限验证通过")
                else:
                    context.callbacks.log(f"HTML文件可读权限验证通过")
            else:
                if report_logger:
                    report_logger.warning(f"HTML文件可读权限验证失败")
                else:
                    context.callbacks.warning(f"HTML文件可读权限验证失败")
            
            # 尝试读取文件内容验证完整性
            try:
                with open(html_report_path, 'r', encoding='utf-8') as f:
                    first_line = f.readline().strip()
                    if first_line.startswith("<!DOCTYPE html>"):
                        if report_logger:
                            report_logger.info("HTML文件内容验证通过,DOCTYPE正确")
                        else:
                            context.callbacks.log("HTML文件内容验证通过,DOCTYPE正确")
                    else:
                        if report_logger:
                            report_logger.warning(f"HTML文件内容验证异常,首行: {first_line}")
                        else:
                            context.callbacks.warning(f"HTML文件内容验证异常,首行: {first_line}")
            except Exception as e:
                if report_logger:
                    report_logger.warning(f"HTML文件内容验证失败: {e}")
                else:
                    context.callbacks.warning(f"HTML文件内容验证失败: {e}")
                
        else:
            if report_logger:
                report_logger.error(f"HTML文件写入失败: {html_report_path} 不存在")
            else:
                context.callbacks.error(f"HTML文件写入失败: {html_report_path} 不存在")
            raise FileNotFoundError(f"HTML文件写入失败: {html_report_path}")
        
        # 检查输出目录中的文件列表
        output_files = os.listdir(output_dir)
        if report_logger:
            report_logger.info(f"输出目录文件列表: {output_files}")
        else:
            context.callbacks.log(f"输出目录文件列表: {output_files}")
        
        # 验证关键文件
        key_files = ['analysis_report.json', 'analysis_report.html']
        for key_file in key_files:
            file_path = os.path.join(output_dir, key_file)
            if os.path.exists(file_path):
                file_size = os.path.getsize(file_path)
                if report_logger:
                    report_logger.info(f"关键文件验证成功: {key_file}, 大小: {file_size} 字节")
                else:
                    context.callbacks.log(f"关键文件验证成功: {key_file}, 大小: {file_size} 字节")
            else:
                if report_logger:
                    report_logger.error(f"关键文件缺失: {key_file}")
                else:
                    context.callbacks.error(f"关键文件缺失: {key_file}")
        
        if report_logger:
            report_logger.info(f"=== 分析报告保存完成 ===")
            report_logger.info(f"JSON报告: {report_path}")
            report_logger.info(f"HTML报告: {html_report_path}")
        else:
            context.callbacks.log(f"=== 分析报告保存完成 ===")
            context.callbacks.log(f"JSON报告: {report_path}")
            context.callbacks.log(f"HTML报告: {html_report_path}")
        
        # 输出文件统计信息
        total_size = sum(os.path.getsize(os.path.join(output_dir, f)) for f in output_files if os.path.isfile(os.path.join(output_dir, f)))
        if report_logger:
            report_logger.info(f"输出目录总大小: {total_size} 字节")
        else:
            context.callbacks.log(f"输出目录总大小: {total_size} 字节")
        
    except Exception as e:
        if report_logger:
            report_logger.error(f"保存分析报告失败: {e}")
            report_logger.error(f"错误类型: {type(e).__name__}")
            report_logger.error(f"错误详情: {str(e)}")
        else:
            context.callbacks.error(f"保存分析报告失败: {e}")
            context.callbacks.error(f"错误类型: {type(e).__name__}")
            context.callbacks.error(f"错误详情: {str(e)}")
        
        # 尝试清理可能损坏的文件
        try:
            if 'html_report_path' in locals() and os.path.exists(html_report_path):
                os.remove(html_report_path)
                if report_logger:
                    report_logger.info(f"已清理损坏的HTML文件: {html_report_path}")
                else:
                    context.callbacks.log(f"已清理损坏的HTML文件: {html_report_path}")
        except Exception as cleanup_error:
            if report_logger:
                report_logger.warning(f"清理损坏文件失败: {cleanup_error}")
            else:
                context.callbacks.warning(f"清理损坏文件失败: {cleanup_error}")
        
        raise


def _categorize_graph_size(entity_count: int) -> str:
    """根据实体数量分类图谱规模."""
    if entity_count < 100:
        return "小型"
    elif entity_count < 1000:
        return "中型"
    elif entity_count < 10000:
        return "大型"
    else:
        return "超大型"


def _assess_complexity(entity_count: int, relationship_count: int, community_count: int) -> str:
    """评估图谱复杂度."""
    density = relationship_count / max(entity_count, 1)
    community_ratio = community_count / max(entity_count, 1)
    
    if density < 1 and community_ratio < 0.1:
        return "简单"
    elif density < 3 and community_ratio < 0.3:
        return "中等"
    else:
        return "复杂"


def _calculate_scalability_score(entity_count: int, relationship_count: int) -> float:
    """计算可扩展性分数."""
    # 基于图谱密度和规模的可扩展性评分
    density = relationship_count / max(entity_count, 1)
    size_factor = min(entity_count / 1000, 1.0)  # 规模因子
    density_factor = max(0, 1 - density / 10)  # 密度因子 (密度越高,可扩展性越低)
    
    return (size_factor + density_factor) / 2 * 100


def _calculate_information_density(stats: Dict[str, Any]) -> float:
    """计算信息密度."""
    basic = stats.get("basic", {})
    entity_count = basic.get("entities", {}).get("total", 0)
    relationship_count = basic.get("relationships", {}).get("total", 0)
    community_count = basic.get("communities", {}).get("total", 0)
    
    if entity_count == 0:
        return 0.0
    
    # 信息密度 = (关系数 + 社区数) / 实体数
    return (relationship_count + community_count) / entity_count


def _generate_executive_summary(
    stats: Dict[str, Any], 
    quality_metrics: Dict[str, Any], 
    performance_analysis: Dict[str, Any]
) -> Dict[str, Any]:
    """生成执行摘要."""
    basic = stats.get("basic", {})
    
    summary = {
        "overview": {
            "total_entities": basic.get("entities", {}).get("total", 0),
            "total_relationships": basic.get("relationships", {}).get("total", 0),
            "total_communities": basic.get("communities", {}).get("total", 0),
            "total_documents": basic.get("documents", {}).get("total", 0)
        },
        "quality_score": quality_metrics.get("overall_score", 0),
        "scale_category": performance_analysis.get("scale_analysis", {}).get("size_category", "未知"),
        "complexity_level": performance_analysis.get("scale_analysis", {}).get("complexity_level", "未知"),
        "key_insights": []
    }
    
    # 生成关键洞察
    insights = []
    
    # 基础数据洞察
    if summary["overview"]["total_entities"] > 0:
        density = summary["overview"]["total_relationships"] / summary["overview"]["total_entities"]
        if density > 2:
            insights.append("图谱具有较高的关系密度,实体间连接紧密")
        elif density < 1:
            insights.append("图谱关系密度较低,可能存在孤立实体")
        else:
            insights.append("图谱关系密度适中,实体间连接平衡")
    else:
        insights.append("图谱中实体数量较少,建议增加数据源")
    
    # 质量评分洞察
    if summary["quality_score"] > 80:
        insights.append("数据质量优秀,信息完整性和一致性良好")
    elif summary["quality_score"] < 60:
        insights.append("数据质量有待提升,建议检查数据完整性")
    else:
        insights.append("数据质量中等,存在一定的改进空间")
    
    # 社区结构洞察
    if summary["overview"]["total_communities"] > 0:
        if summary["overview"]["total_communities"] > 10:
            insights.append("知识网络结构复杂,包含多个知识社区")
        elif summary["overview"]["total_communities"] > 5:
            insights.append("知识网络结构适中,社区划分合理")
        else:
            insights.append("知识网络结构简单,社区数量较少")
    else:
        insights.append("未检测到明显的社区结构,建议优化社区检测算法")
    
    # 文档规模洞察
    if summary["overview"]["total_documents"] > 0:
        if summary["overview"]["total_documents"] > 100:
            insights.append("分析规模较大,覆盖了丰富的文档资源")
        elif summary["overview"]["total_documents"] > 50:
            insights.append("分析规模适中,文档覆盖范围合理")
        else:
            insights.append("分析规模较小,建议增加更多文档数据")
    else:
        insights.append("文档数据缺失,需要补充文档资源")
    
    # 确保至少有一个洞察
    if not insights:
        insights.append("数据基础信息不足,建议完善数据收集和分析流程")
    
    summary["key_insights"] = insights
    
    return summary


def _generate_html_report(report: Dict[str, Any], project_name: str = "", context: PipelineRunContext = None, report_logger = None, config: GraphRagConfig = None) -> str:
    """生成HTML格式的报告."""
    # 优先使用传入的report_logger,确保日志输出到专门的报告日志文件
    if report_logger:
        report_logger.info("=== 开始生成HTML报告内容 ===")
        
        # 获取报告数据
        summary = report.get("executive_summary", {})
        overview = summary.get("overview", {})
        
        report_logger.info(f"报告摘要数据: {summary}")
        report_logger.info(f"概览数据: {overview}")
        
        # 检查关键数据
        total_entities = overview.get('total_entities', 0)
        total_relationships = overview.get('total_relationships', 0)
        total_communities = overview.get('total_communities', 0)
        total_documents = overview.get('total_documents', 0)
        
        report_logger.info(f"数据统计: 实体={total_entities}, 关系={total_relationships}, 社区={total_communities}, 文档={total_documents}")
        
        # 重新设计质量评分系统 - 适合非结构化文本深度分析的评分体系
        
        # 1. 信息挖掘深度评分 (40分) - 评估文本信息提取的丰富程度
        if total_entities > 0:
            # 基于实体数量的对数增长评分，鼓励深度挖掘
            entity_richness = min(40, 10 * (1 + 3 * (1 - 1 / (1 + total_entities / 1000))))
            entity_density_score = entity_richness
        else:
            entity_density_score = 0
        
        # 2. 关系网络质量评分 (30分) - 评估关系发现的有效性
        if total_entities > 0 and total_relationships > 0:
            rel_density = total_relationships / total_entities
            
            # 基于图的连通性评分：关系越丰富，网络越有价值
            if rel_density >= 0.5:  # 良好的连接密度
                # 使用对数函数，避免过度惩罚高密度
                density_factor = min(1.0, 0.3 + 0.7 * (1 - 1 / (1 + rel_density / 2)))
                relationship_density_score = 30 * density_factor
            else:
                # 连接稀疏，线性评分
                relationship_density_score = (rel_density / 0.5) * 30 * 0.7
        else:
            relationship_density_score = 0
            
        # 3. 知识结构复杂度评分 (20分) - 评估知识网络的层次性
        if total_entities > 0 and total_communities > 0:
            # 社区数量应该随实体数量合理增长
            expected_communities = max(1, total_entities ** 0.5 / 10)  # 预期社区数
            community_effectiveness = min(1.0, total_communities / expected_communities)
            
            # 结构复杂度：既要有足够的社区，又不能过于碎片化
            if community_effectiveness <= 2.0:  # 合理范围
                structure_factor = min(1.0, community_effectiveness)
            else:  # 过于碎片化
                structure_factor = max(0.3, 2.0 / community_effectiveness)
                
            community_structure_score = 20 * structure_factor
        else:
            community_structure_score = 0
            
        # 4. 文档覆盖完整性评分 (10分) - 基于数据源的充分性
        if total_documents >= 1:
            # 对单文档深度分析给予认可，多文档给予额外奖励
            base_score = 7  # 单文档基础分
            bonus_score = min(3, (total_documents - 1) * 0.5)  # 多文档奖励分
            data_completeness_score = base_score + bonus_score
        else:
            data_completeness_score = 0
        
        calculated_quality_score = entity_density_score + relationship_density_score + community_structure_score + data_completeness_score
        
        # 质量描述
        if calculated_quality_score >= 80:
            quality_description = "数据质量良好"
        elif calculated_quality_score >= 60:
            quality_description = "数据质量中等"
        else:
            quality_description = "数据质量有待提升"
            
        report_logger.info(f"质量评分计算: 实体密度={entity_density_score:.1f}, 关系密度={relationship_density_score:.1f}, 社区结构={community_structure_score:.1f}, 数据完整性={data_completeness_score:.1f}, 总分={calculated_quality_score:.1f}")
        
        # 检查报告其他部分
        communities = report.get('communities', [])
        entities = report.get('entities', [])
        
        report_logger.info(f"社区数据数量: {len(communities)}")
        report_logger.info(f"实体数据数量: {len(entities)}")
    else:
        # 如果没有report_logger,简单获取数据
        summary = report.get("executive_summary", {})
        overview = summary.get("overview", {})
        
        # 计算质量评分 (为没有logger的情况也提供计算)
        total_entities = overview.get('total_entities', 0)
        total_relationships = overview.get('total_relationships', 0)
        total_communities = overview.get('total_communities', 0)
        total_documents = overview.get('total_documents', 0)
        
        # 重新设计质量评分系统 - 适合非结构化文本深度分析的评分体系
        
        # 1. 信息挖掘深度评分 (40分) - 评估文本信息提取的丰富程度
        if total_entities > 0:
            # 基于实体数量的对数增长评分，鼓励深度挖掘
            entity_richness = min(40, 10 * (1 + 3 * (1 - 1 / (1 + total_entities / 1000))))
            entity_density_score = entity_richness
        else:
            entity_density_score = 0
        
        # 2. 关系网络质量评分 (30分) - 评估关系发现的有效性
        if total_entities > 0 and total_relationships > 0:
            rel_density = total_relationships / total_entities
            
            # 基于图的连通性评分：关系越丰富，网络越有价值
            if rel_density >= 0.5:  # 良好的连接密度
                # 使用对数函数，避免过度惩罚高密度
                density_factor = min(1.0, 0.3 + 0.7 * (1 - 1 / (1 + rel_density / 2)))
                relationship_density_score = 30 * density_factor
            else:
                # 连接稀疏，线性评分
                relationship_density_score = (rel_density / 0.5) * 30 * 0.7
        else:
            relationship_density_score = 0
            
        # 3. 知识结构复杂度评分 (20分) - 评估知识网络的层次性
        if total_entities > 0 and total_communities > 0:
            # 社区数量应该随实体数量合理增长
            expected_communities = max(1, total_entities ** 0.5 / 10)  # 预期社区数
            community_effectiveness = min(1.0, total_communities / expected_communities)
            
            # 结构复杂度：既要有足够的社区，又不能过于碎片化
            if community_effectiveness <= 2.0:  # 合理范围
                structure_factor = min(1.0, community_effectiveness)
            else:  # 过于碎片化
                structure_factor = max(0.3, 2.0 / community_effectiveness)
                
            community_structure_score = 20 * structure_factor
        else:
            community_structure_score = 0
            
        # 4. 文档覆盖完整性评分 (10分) - 基于数据源的充分性
        if total_documents >= 1:
            # 对单文档深度分析给予认可，多文档给予额外奖励
            base_score = 7  # 单文档基础分
            bonus_score = min(3, (total_documents - 1) * 0.5)  # 多文档奖励分
            data_completeness_score = base_score + bonus_score
        else:
            data_completeness_score = 0
        
        calculated_quality_score = entity_density_score + relationship_density_score + community_structure_score + data_completeness_score
        
        # 质量描述
        if calculated_quality_score >= 80:
            quality_description = "数据质量良好"
        elif calculated_quality_score >= 60:
            quality_description = "数据质量中等"
        else:
            quality_description = "数据质量有待提升"
    
    # 生成HTML内容
    html_content = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{project_name} - 分析报告</title>
    <style>
        /* Inter Font - Local */
        @font-face {{
            font-family: 'Inter';
            font-style: normal;
            font-weight: 300;
            font-display: swap;
            src: local('Inter Light'), local('Inter-Light'), url('https://cdn.jsdelivr.net/npm/inter-font@4.0.0/Inter (web)/Inter-Light.woff2') format('woff2');
        }}
        @font-face {{
            font-family: 'Inter';
            font-style: normal;
            font-weight: 400;
            font-display: swap;
            src: local('Inter'), local('Inter-Regular'), url('https://cdn.jsdelivr.net/npm/inter-font@4.0.0/Inter (web)/Inter-Regular.woff2') format('woff2');
        }}
        @font-face {{
            font-family: 'Inter';
            font-style: normal;
            font-weight: 500;
            font-display: swap;
            src: local('Inter Medium'), local('Inter-Medium'), url('https://cdn.jsdelivr.net/npm/inter-font@4.0.0/Inter (web)/Inter-Medium.woff2') format('woff2');
        }}
        @font-face {{
            font-family: 'Inter';
            font-style: normal;
            font-weight: 600;
            font-display: swap;
            src: local('Inter SemiBold'), local('Inter-SemiBold'), url('https://cdn.jsdelivr.net/npm/inter-font@4.0.0/Inter (web)/Inter-SemiBold.woff2') format('woff2');
        }}
        @font-face {{
            font-family: 'Inter';
            font-style: normal;
            font-weight: 700;
            font-display: swap;
            src: local('Inter Bold'), local('Inter-Bold'), url('https://cdn.jsdelivr.net/npm/inter-font@4.0.0/Inter (web)/Inter-Bold.woff2') format('woff2');
        }}
    </style>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #fafbfc;
            color: #1a1a1a;
            line-height: 1.6;
            font-size: 14px;
            letter-spacing: -0.01em;
        }}
        
        .container {{
            max-width: 1120px;
            margin: 0 auto;
            background: white;
            box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
            border: 1px solid #e8ebef;
        }}
        
        .header {{
            background: white;
            color: #1a1a1a;
            padding: 48px 48px 12px;
            border-bottom: 0px solid #e8ebef;
        }}
        
        .header h1 {{
            font-size: 36px;
            font-weight: 700;
            margin-bottom: 12px;
            letter-spacing: -0.02em;
            color: #1a1a1a;
            text-align: center;
        }}
        
        .header-subtitle {{
            font-size: 18px;
            color: #666;
            font-weight: 400;
            margin-bottom: 32px;
            text-align: center;
        }}
        
        .header-actions {{
            position: absolute;
            top: 15px;
            right: 15px;
            z-index: 100;
            display: flex;
            gap: 12px;
        }}
        
        .open-report-btn, .refresh-report-btn {{
            display: inline-flex;
            align-items: center;
            gap: 8px;
            padding: 12px 20px;
            color: white;
            border: none;
            border-radius: 8px;
            font-size: 14px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s ease;
        }}
        
        .open-report-btn {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            box-shadow: 0 4px 12px rgba(102, 126, 234, 0.3);
        }}
        
        .refresh-report-btn {{
            background: linear-gradient(135deg, #48bb78 0%, #38a169 100%);
            box-shadow: 0 4px 12px rgba(72, 187, 120, 0.3);
        }}
        
        .open-report-btn:hover {{
            transform: translateY(-2px);
            box-shadow: 0 6px 20px rgba(102, 126, 234, 0.4);
            background: linear-gradient(135deg, #5a6fd8 0%, #6a4190 100%);
        }}
        
        .refresh-report-btn:hover {{
            transform: translateY(-2px);
            box-shadow: 0 6px 20px rgba(72, 187, 120, 0.4);
            background: linear-gradient(135deg, #38a169 0%, #2f855a 100%);
        }}
        
        .open-report-btn:active, .refresh-report-btn:active {{
            transform: translateY(0);
        }}
        
        .open-report-btn svg, .refresh-report-btn svg {{
            transition: transform 0.3s ease;
        }}
        
        .open-report-btn:hover svg, .refresh-report-btn:hover svg {{
            transform: scale(1.1);
        }}
        
        .refresh-report-btn:disabled {{
            opacity: 0.6;
            cursor: not-allowed;
            transform: none !important;
        }}
        
        .refresh-report-btn:disabled:hover {{
            transform: none !important;
            background: linear-gradient(135deg, #48bb78 0%, #38a169 100%);
            box-shadow: 0 4px 12px rgba(72, 187, 120, 0.3);
        }}
        
        .header-meta {{
            display: flex;
            gap: 32px;
            flex-wrap: wrap;
            justify-content: flex-end;
            margin-bottom: 32px;
        }}
        
        .header-meta-item {{
            display: flex;
            flex-direction: row;
            align-items: center;
            gap: 8px;
        }}
        
        .header-meta-item .label {{
            font-size: 14px;
            color: #666;
            font-weight: 500;
        }}
        
        .header-meta-item .value {{
            font-size: 16px;
            color: #1a1a1a;
            font-weight: 600;
        }}
        
        .quality-score {{
            font-size: 18px;
            font-weight: 700;
            color: #0066cc;
        }}
        
        .content {{
            padding: 32px 48px 48px;
        }}
        
        .metrics {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
            gap: 1px;
            margin-bottom: 48px;
            background: #e8ebef;
            border: 1px solid #e8ebef;
            border-radius: 8px;
            overflow: hidden;
        }}
        
        .metric {{
            background: white;
            padding: 24px;
            text-align: center;
            transition: background-color 0.15s ease;
        }}
        
        .metric:hover {{
            background: #f8f9fa;
        }}
        
        .metric h3 {{
            font-size: 12px;
            font-weight: 500;
            color: #666;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            margin-bottom: 8px;
        }}
        
        .metric .value {{
            font-size: 32px;
            font-weight: 300;
            color: #1a1a1a;
            font-variant-numeric: tabular-nums;
            line-height: 1;
        }}
        
        .section {{
            margin-bottom: 48px;
        }}
        
        .section h2 {{
            font-size: 20px;
            font-weight: 600;
            margin-bottom: 16px;
            color: #1a1a1a;
            letter-spacing: -0.01em;
            padding-bottom: 8px;
            border-bottom: 1px solid #e8ebef;
        }}
        
        .insights-list {{
            margin: 16px 0;
            padding-left: 0;
            list-style: none;
        }}
        
        .insights-list li {{
            margin-bottom: 12px;
            padding: 0;
            font-size: 14px;
            line-height: 1.6;
            position: relative;
            padding-left: 24px;
        }}
        
        .insights-list li:before {{
            content: "•";
            color: #1a1a1a;
            font-weight: bold;
            position: absolute;
            left: 0;
        }}
        
        .empty-state {{
            text-align: center;
            color: #888;
            font-style: italic;
            padding: 48px;
            background: #f8f9fa;
            border-radius: 6px;
            border: 1px dashed #ddd;
            font-size: 14px;
        }}
        
        @media (max-width: 768px) {{
            .header {{ padding: 32px 24px 24px; }}
            .content {{ padding: 24px; }}
            .header h1 {{ font-size: 24px; }}
            .metrics {{ grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); }}
            .metric .value {{ font-size: 28px; }}
        }}
        
        /* 学术表格样式 */
        .academic-table {{
            width: 100%;
            border-collapse: collapse;
            margin: 16px 0;
            font-size: 14px;
            background: white;
        }}
        
        .academic-table th {{
            text-align: left;
            padding: 12px 16px;
            border-bottom: 2px solid #1a1a1a;
            font-weight: 600;
            color: #1a1a1a;
            background: white;
        }}
        
        .academic-table td {{
            padding: 10px 16px;
            border-bottom: 1px solid #e8ebef;
            color: #444;
            vertical-align: top;
        }}
        
        .academic-table tr:hover {{
            background: #f8f9fa;
        }}
        
        .academic-table .label {{
            font-weight: 600;
            color: #666;
            width: 30%;
        }}
        
        .academic-table .value {{
            color: #1a1a1a;
        }}
        
        /* 简化的文件信息样式 */
        .file-info-text {{
            margin: 16px 0;
            padding: 0;
            font-size: 14px;
            line-height: 1.6;
            color: #444;
        }}
        
        /* 文件清单 - 学术风格 */
        .file-list {{
            background: white;
            border: 1px solid #e8ebef;
            padding: 16px;
            font-family: 'SF Mono', Monaco, monospace;
            font-size: 13px;
            line-height: 1.4;
            color: #444;
            margin-top: 8px;
        }}
        
        /* 报告正文 */
        .report-content .subsection {{
            margin-bottom: 24px;
        }}
        
        .report-content .subsection:last-child {{
            margin-bottom: 0;
        }}
        
        .report-content h3 {{
            font-size: 16px;
            font-weight: 600;
            color: #1a1a1a;
            margin-bottom: 8px;
        }}
        
        .report-content p {{
            color: #444;
            line-height: 1.6;
            margin-bottom: 16px;
            text-indent: 2em;  /* 首行缩进2个字符 */
        }}
        
        .report-content ul {{
            margin: 0;
            padding-left: 20px;
            color: #444;
        }}
        
        .report-content li {{
            margin-bottom: 4px;
            line-height: 1.5;
        }}
        
        /* 质量评分公式样式 - 学术格式 */
        .quality-formula h4 {{
            color: #333;
            font-size: 18px;
            font-weight: 600;
            margin: 24px 0 16px 0;
            border-bottom: 1px solid #ddd;
            padding-bottom: 8px;
        }}
        
        /* 文件清单 */
        .file-list-section {{
            margin-top: 20px;
        }}
        
        .file-list-section h3 {{
            font-size: 16px;
            font-weight: 600;
            color: #1a1a1a;
            margin-bottom: 12px;
        }}
        
        .file-list {{
            background: #f8f9fa;
            border: 1px solid #e8ebef;
            border-radius: 6px;
            padding: 16px;
            font-family: 'SF Mono', Monaco, monospace;
            font-size: 13px;
            line-height: 1.4;
            color: #444;
        }}
        
        /* 实体清单 */
        .entity-list {{
            background: #f8f9fa;
            border: 1px solid #e8ebef;
            border-radius: 6px;
            padding: 16px;
            font-family: 'SF Mono', Monaco, monospace;
            font-size: 13px;
            line-height: 1.4;
            color: #444;
        }}
        
        /* 社区结构示意图样式 - 学术报告格式 */
        .mermaid-diagram {{
            text-align: center;
            margin: 24px 0;
            padding: 0;
            background: transparent;
        }}
        
        .mermaid {{
            text-align: center;
            margin: 0;
            font-size: 16px;
            max-width: 100%;
            overflow-x: auto;
        }}
        
        .mermaid .node rect {{
            fill: #2E8B57;
            stroke: #1a5f3a;
            stroke-width: 2px;
            rx: 8px;
            ry: 8px;
        }}
        
        .mermaid .node text {{
            fill: #ffffff;
            font-weight: bold;
            font-size: 16px;
            font-family: Arial, sans-serif;
        }}
        
        .mermaid .edgePath path {{
            stroke: #4CAF50;
            stroke-width: 2px;
        }}
        
        .mermaid .edgeLabel {{
            background-color: #ffffff;
            color: #333333;
            font-size: 12px;
            padding: 2px 6px;
            border-radius: 3px;
            border: 1px solid #e8ebef;
        }}
        
        .diagram-caption {{
            text-align: center;
            font-size: 12px;
            color: #666;
            font-style: italic;
            margin-top: 8px;
            margin-bottom: 0;
        }}
        
        /* 关系图谱概览样式 */
        .relationship-diagram {{
            text-align: center;
            margin: 24px 0;
            padding: 0;
            background: transparent;
        }}
        
        .mermaid-tree-container {{
            background: linear-gradient(135deg, #ffffff 0%, #f8f9fa 100%);
            border-radius: 16px;
            border: 2px solid #e8ebef;
            overflow: hidden;
            padding: 32px;
            box-shadow: 0 8px 32px rgba(0, 0, 0, 0.08);
            transition: all 0.3s ease;
        }}
        
        .mermaid-tree-container:hover {{
            box-shadow: 0 12px 40px rgba(0, 0, 0, 0.12);
            transform: translateY(-2px);
        }}
        
        .mermaid-tree-container h3 {{
            color: #2E8B57;
            margin-bottom: 28px;
            font-size: 22px;
            font-weight: 700;
            text-align: center;
            text-shadow: 0 1px 2px rgba(0, 0, 0, 0.1);
            position: relative;
        }}
        
        .mermaid-tree-container h3::after {{
            content: '';
            position: absolute;
            bottom: -8px;
            left: 50%;
            transform: translateX(-50%);
            width: 60px;
            height: 3px;
            background: linear-gradient(90deg, #2E8B57, #4ECDC4);
            border-radius: 2px;
        }}
        
        .mermaid-wrapper {{
            background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
            border: 2px solid #dee2e6;
            border-radius: 12px;
            padding: 28px;
            text-align: center;
            box-shadow: inset 0 2px 8px rgba(0, 0, 0, 0.05);
        }}
        
        .mermaid {{
            background: white !important;
            border-radius: 12px;
            padding: 24px;
            box-shadow: 0 4px 16px rgba(0, 0, 0, 0.08);
        }}
        
        /* 美化Mermaid节点样式 */
        .mermaid .node rect {{
            fill: #4ECDC4 !important;
            stroke: #2a9d8d !important;
            stroke-width: 3px !important;
            border-radius: 12px !important;
            filter: drop-shadow(0 4px 8px rgba(0, 0, 0, 0.15));
            transition: all 0.3s ease;
        }}
        
        .mermaid .node rect:hover {{
            fill: #45b7aa !important;
            transform: scale(1.02);
            filter: drop-shadow(0 6px 12px rgba(0, 0, 0, 0.2));
        }}
        
        .mermaid .node text {{
            fill: white !important;
            font-weight: 700 !important;
            font-size: 14px !important;
            text-shadow: 0 1px 2px rgba(0, 0, 0, 0.3);
        }}
        
        /* 美化连接线 */
        .mermaid .edgePath path {{
            stroke: #4CAF50 !important;
            stroke-width: 3px !important;
            filter: drop-shadow(0 2px 4px rgba(0, 0, 0, 0.1));
        }}
        
        .mermaid .edgeLabel {{
            background: #4CAF50 !important;
            color: white !important;
            border-radius: 6px !important;
            padding: 6px 10px !important;
            font-weight: 600 !important;
            font-size: 12px !important;
            box-shadow: 0 2px 6px rgba(0, 0, 0, 0.15);
        }}
        
        /* 根社区报告样式 - 学术风格 */
        .root-communities {{
            background: white;
            margin: 24px 0;
        }}
        
        .root-stats {{
            background: white;
            margin-bottom: 24px;
            border-bottom: 1px solid #e8ebef;
            padding-bottom: 16px;
        }}
        
        .root-stats h3 {{
            color: #1a1a1a;
            margin-bottom: 12px;
            font-size: 18px;
            font-weight: 600;
        }}
        
        .root-communities-detail {{
            background: white;
        }}
        
        .root-community-item {{
            margin-bottom: 24px;
            padding-bottom: 16px;
            border-bottom: 1px solid #f0f0f0;
        }}
        
        .root-community-item:last-child {{
            border-bottom: none;
        }}
        
        .root-community-item h4 {{
            color: #1a1a1a;
            margin-bottom: 8px;
            font-size: 16px;
            font-weight: 600;
        }}
        
        .community-metrics-text {{
            font-size: 14px;
            color: #666;
            margin-bottom: 8px;
        }}
        
        .community-details {{
            font-size: 14px;
            line-height: 1.5;
            color: #444;
        }}
        
        .community-details strong {{
            color: #1a1a1a;
            margin-right: 8px;
        }}
    </style>
</head>
<body>
    <div class="container" data-project-dir="{os.path.basename(config.root_dir) if config and hasattr(config, 'root_dir') else 'unknown'}">
        <div class="header">
            <h1>{project_name} 分析报告</h1>
            <div class="header-subtitle">Knowledge Graph Analysis Report</div>
            <div class="header-actions" id="header-actions" style="display: none;">
                <button class="refresh-report-btn" onclick="refreshReport()" id="refresh-btn" style="display: none;" title="重新生成报告">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <polyline points="23 4 23 10 17 10"></polyline>
                        <polyline points="1 20 1 14 7 14"></polyline>
                        <path d="m3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"></path>
                    </svg>
                    刷新报告
                </button>
                <button class="open-report-btn" onclick="openReportInNewWindow()" id="open-btn" style="display: none;">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"></path>
                        <polyline points="15,3 21,3 21,9"></polyline>
                        <line x1="10" y1="14" x2="21" y2="3"></line>
                    </svg>
                    打开报告
                </button>
            </div>
            <div class="header-meta">
                <div class="header-meta-item">
                    <span class="label">生成时间:</span>
                    <span class="value">{report.get('metadata', {}).get('generated_at', '').replace('T', ' ').split('.')[0] if report.get('metadata', {}).get('generated_at') else 'N/A'}</span>
                </div>
                <div class="header-meta-item">
                    <span class="label">质量评分:</span>
                    <span class="value quality-score">{calculated_quality_score:.1f}/100</span>
                </div>
            </div>
        </div>
        
        <div class="content">
            
            <!-- 1. 项目分析概述 -->
            <div class="section">
                <h2>项目分析概述</h2>
                <div class="report-content">
                    <p>本项目专注于{report.get('project_info', {}).get('analysis_direction', '分析')}领域,通过先进的知识图谱构建技术,对相关数据进行深度挖掘和分析。目前项目处理状态已完成,所有核心分析任务均已成功执行。</p>
                    
                    <p>通过深度分析,我们成功识别出 {overview.get('total_entities', 0)} 个实体,建立了 {overview.get('total_relationships', 0)} 个关系连接,并发现了 {overview.get('total_communities', 0)} 个知识社区。其中顶级社区数量为 {report.get('community_info', {}).get('top_level_communities', 'N/A')} 个,这些社区代表了知识网络中的核心模块和重要知识集群。</p>
                    
                    <p>本次分析共处理了 {overview.get('total_documents', 0)} 个文档文件,总文本长度达到 {report.get('file_info', {}).get('total_text_length', 'N/A')},总字数统计为 {report.get('file_info', {}).get('total_word_count', 'N/A')}。所有文件均采用中文语言处理,确保分析的准确性和完整性。具体文件清单包括：</p>
                        <div class="file-list">
                            {_generate_file_list(report.get('file_list', []))}
                    </div>
                </div>
            </div>
            
            <!-- 4. 分析报告正文 -->
            <div class="section">
                <h2>分析报告正文</h2>
                <div class="report-content">
                    <div class="subsection">
                        <h3>数据质量评估</h3>
                        <p>本次分析共处理了 {overview.get('total_documents', 0)} 个文档,成功提取出 {overview.get('total_entities', 0)} 个实体和 {overview.get('total_relationships', 0)} 个关系。质量评分为 {calculated_quality_score:.1f}/100,表明{quality_description}。</p>
                        
                        <!-- 质量评分详情 - 块引用样式 -->
                        <div style="background: linear-gradient(135deg, #e3f2fd 0%, #bbdefb 100%); border-left: 4px solid #1976d2; padding: 16px; border-radius: 8px; margin: 16px 0; color: #1565c0;">
                            <div style="display: flex; align-items: flex-start; margin-bottom: 12px;">
                                <span style="margin-right: 8px; font-size: 16px;">💡</span>
                                <h4 style="margin: 0; color: #1565c0;">质量评分详情</h4>
                            </div>
                            
                            <div style="display: flex; gap: 20px;">
                                <!-- 左侧图表区域 (1/3) -->
                                <div style="flex: 1; min-width: 200px;">
                                    <!-- 总分显示 -->
                                    <div style="text-align: center; margin-bottom: 16px;">
                                        <div style="background: rgba(255,255,255,0.9); border-radius: 50%; width: 120px; height: 120px; margin: 0 auto; display: flex; flex-direction: column; justify-content: center; align-items: center; box-shadow: 0 2px 8px rgba(0,0,0,0.1);">
                                            <div style="font-size: 28px; font-weight: bold; color: #1976d2;">{calculated_quality_score:.1f}</div>
                                            <div style="font-size: 12px; color: #666;">/ 100分</div>
                                        </div>
                                        <div style="margin-top: 8px; font-size: 14px; font-weight: bold;">{quality_description}</div>
                                    </div>
                                    
                                    <!-- 分项得分条形图 -->
                                    <div style="space-y: 8px;">
                                        <div style="margin-bottom: 8px;">
                                            <div style="display: flex; justify-content: space-between; font-size: 11px; margin-bottom: 2px;">
                                                <span>🔍 信息挖掘</span>
                                                <span>{entity_density_score:.1f}/40</span>
                                            </div>
                                            <div style="background: rgba(255,255,255,0.5); height: 6px; border-radius: 3px; overflow: hidden;">
                                                <div style="background: linear-gradient(90deg, #4caf50, #66bb6a); height: 100%; width: {entity_density_score/40*100:.1f}%; border-radius: 3px;"></div>
                                            </div>
                                        </div>
                                        
                                        <div style="margin-bottom: 8px;">
                                            <div style="display: flex; justify-content: space-between; font-size: 11px; margin-bottom: 2px;">
                                                <span>🕸️ 关系网络</span>
                                                <span>{relationship_density_score:.1f}/30</span>
                                            </div>
                                            <div style="background: rgba(255,255,255,0.5); height: 6px; border-radius: 3px; overflow: hidden;">
                                                <div style="background: linear-gradient(90deg, #2196f3, #42a5f5); height: 100%; width: {relationship_density_score/30*100:.1f}%; border-radius: 3px;"></div>
                                            </div>
                                        </div>
                                        
                                        <div style="margin-bottom: 8px;">
                                            <div style="display: flex; justify-content: space-between; font-size: 11px; margin-bottom: 2px;">
                                                <span>🏗️ 知识结构</span>
                                                <span>{community_structure_score:.1f}/20</span>
                                            </div>
                                            <div style="background: rgba(255,255,255,0.5); height: 6px; border-radius: 3px; overflow: hidden;">
                                                <div style="background: linear-gradient(90deg, #ff9800, #ffb74d); height: 100%; width: {community_structure_score/20*100:.1f}%; border-radius: 3px;"></div>
                                            </div>
                                        </div>
                                        
                                        <div style="margin-bottom: 8px;">
                                            <div style="display: flex; justify-content: space-between; font-size: 11px; margin-bottom: 2px;">
                                                <span>📄 文档覆盖</span>
                                                <span>{data_completeness_score:.1f}/10</span>
                                            </div>
                                            <div style="background: rgba(255,255,255,0.5); height: 6px; border-radius: 3px; overflow: hidden;">
                                                <div style="background: linear-gradient(90deg, #9c27b0, #ba68c8); height: 100%; width: {data_completeness_score/10*100:.1f}%; border-radius: 3px;"></div>
                                            </div>
                                        </div>
                                    </div>
                                </div>
                                
                                <!-- 右侧计算逻辑说明 (2/3) -->
                                <div style="flex: 2; font-size: 13px; line-height: 1.6;">
                                    <div style="margin-bottom: 16px;">
                                        <strong>评分策略说明:</strong> 本评分体系专为非结构化文本深度分析场景设计，重点关注信息发现质量而非数量，适合线索挖掘和研究分析应用。
                                    </div>
                                    
                                    <div style="margin-bottom: 12px;">
                                        <strong>🔍 信息挖掘深度评分 (40分):</strong><br/>
                                        • 计算方式: 对数增长函数 min(40, 10×(1+3×(1-1/(1+实体数/1000))))<br/>
                                        • 设计理念: 鼓励深度信息挖掘，实体越多得分越高但增长递减<br/>
                                        • 实体发现: {overview.get('total_entities', 0)}个 → {entity_density_score:.1f}分
                                    </div>
                                    
                                    <div style="margin-bottom: 12px;">
                                        <strong>🕸️ 关系网络质量评分 (30分):</strong><br/>
                                        • 计算方式: 基于关系密度的连通性评分，密度≥0.5时使用对数函数<br/>
                                        • 设计理念: 关系丰富度越高网络价值越大<br/>
                                        • 关系密度: {overview.get('total_relationships', 0) / max(overview.get('total_entities', 1), 1):.2f}个/实体 → {relationship_density_score:.1f}分
                                    </div>
                                    
                                    <div style="margin-bottom: 12px;">
                                        <strong>🏗️ 知识结构复杂度评分 (20分):</strong><br/>
                                        • 计算方式: 社区效果 = 实际社区数/预期社区数(√实体数/10)<br/>
                                        • 设计理念: 评估网络层次性，避免过度碎片化<br/>
                                        • 社区发现: {overview.get('total_communities', 0)}个社区 → {community_structure_score:.1f}分
                                    </div>
                                    
                                    <div>
                                        <strong>📄 文档覆盖完整性评分 (10分):</strong><br/>
                                        • 计算方式: 基础分7分 + 多文档奖励分(最多3分)<br/>
                                        • 设计理念: 认可单文档深度分析，奖励多源数据<br/>
                                        • 数据源: {overview.get('total_documents', 0)}个文档 → {data_completeness_score:.1f}分
                                    </div>
                                </div>
                            </div>
                            
                            <div style="margin-top: 16px; padding-top: 12px; border-top: 1px solid rgba(25,118,210,0.2); text-align: center; font-weight: bold; font-size: 16px;">
                                总评分: {calculated_quality_score:.1f}/100
                            </div>
                        </div>
                    </div>
                    
                    <div class="subsection">
                        <h3>网络结构特征</h3>
                        <p>通过社区检测算法,识别出 {overview.get('total_communities', 0)} 个知识社区,反映了知识网络的模块化结构。实体之间形成了复杂的关联网络,平均每个实体连接到 {(overview.get('total_relationships', 0) * 2 / max(overview.get('total_entities', 1), 1)):.1f} 个其他实体。</p>
                    </div>
                    
                    <div class="subsection">
                        <h3>关键发现</h3>
                        {f'<p>通过深入分析,我们发现了以下关键洞察：{", ".join(summary.get("key_insights", []))}。这些发现为理解知识网络结构和内容特征提供了重要参考。</p>' if summary.get('key_insights') else '<p>暂无关键发现</p>'}
                    </div>
                </div>
            </div>
            
            <!-- 5. 社区结构示意图 -->
            <div class="section">
                <h2>社区结构示意图</h2>
                {_generate_community_structure_diagram(
                    structure_data=report.get('community_info', {}).get('community_structure', {}),
                    output_dir=os.path.join(config.root_dir, "output") if config and hasattr(config, 'root_dir') else None,
                    project_name=project_name or "项目",
                    config=config
                )}
            </div>
            
            <!-- 6. 关系图谱概览 -->
            <div class="section">
                <h2>关系图谱概览</h2>
                <!-- 调试信息 -->
                <!-- DEBUG: entities数量: {len(report.get('entities', []))} -->
                <!-- DEBUG: relationships数量: {len(report.get('relationships', []))} -->
                <!-- DEBUG: relationships键是否存在: {'relationships' in report} -->
                {_generate_relationship_graph_overview(
                    entities=report.get('entities', []), 
                    relationships=report.get('relationships', []),
                    output_dir=os.path.join(config.root_dir, "output") if config and hasattr(config, 'root_dir') else None,
                    project_name=project_name or "项目",
                    config=config
                )}
            </div>
            
            <!-- 7. 根层级社区报告 -->
            <div class="section">
                <h2>根层级社区报告</h2>
                <div class="root-communities">
                    {_generate_root_communities_report(report.get('community_info', {}).get('root_communities_detail', []))}
                </div>
            </div>
            
            <!-- 7. 社区清单 -->
            <div class="section">
                <h2>社区清单</h2>
                <div class="entity-list">
                    {_generate_community_list(report.get('communities', []), config)}
                </div>
            </div>
            
            <!-- 6. 实体清单 -->
            <div class="section">
                <h2>实体清单</h2>
                <div class="entity-list">
                    {_generate_entity_list(report.get('entities', []))}
                </div>
            </div>
            

        </div>
    </div>
    
    <script>
    // 检测页面显示状态并控制按钮显示
    (function() {{
        const headerActions = document.getElementById('header-actions');
        const refreshBtn = document.getElementById('refresh-btn');
        const openBtn = document.getElementById('open-btn');
        
        if (window.parent && window.parent !== window) {{
            // 在iframe中,只显示打开报告按钮
            if (headerActions) {{
                headerActions.style.display = 'block';
            }}
            if (openBtn) {{
                openBtn.style.display = 'inline-flex';
            }}
            if (refreshBtn) {{
                refreshBtn.style.display = 'none';
            }}
        }} else {{
            // 在独立页面中,只显示刷新报告按钮
            if (headerActions) {{
                headerActions.style.display = 'block';
            }}
            if (refreshBtn) {{
                refreshBtn.style.display = 'inline-flex';
            }}
            if (openBtn) {{
                openBtn.style.display = 'none';
            }}
        }}
    }})();
    
    // 刷新报告功能
    async function refreshReport() {{
        const refreshBtn = document.getElementById('refresh-btn');
        
        // 禁用按钮,防止重复点击
        refreshBtn.disabled = true;
        refreshBtn.innerHTML = `
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" class="spinning">
                <polyline points="23 4 23 10 17 10"></polyline>
                <polyline points="1 20 1 14 7 14"></polyline>
                <path d="m3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"></path>
            </svg>
            生成中...
        `;
        
        // 添加旋转动画
        const style = document.createElement('style');
        style.textContent = `
            .spinning {{
                animation: spin 1s linear infinite;
            }}
            @keyframes spin {{
                from {{ transform: rotate(0deg); }}
                to {{ transform: rotate(360deg); }}
            }}
        `;
        document.head.appendChild(style);
        
        try {{
            // 获取实际的项目目录名
            const container = document.querySelector('.container');
            const projectDir = container ? container.getAttribute('data-project-dir') : 'unknown';
            
            // 调用生成报告API
            const response = await fetch(`${{window.location.origin}}/api/projects/generate-analysis-report`, {{
                method: 'POST',
                headers: {{
                    'Content-Type': 'application/json',
                }},
                body: JSON.stringify({{
                    projectName: projectDir
                }})
            }});
            
            if (response.ok) {{
                // 生成成功,刷新当前页面
                window.location.reload();
            }} else {{
                throw new Error(`HTTP ${{response.status}}: ${{response.statusText}}`);
            }}
        }} catch (error) {{
            console.error('刷新报告失败:', error);
            alert('刷新报告失败,请稍后再试。错误信息：' + error.message);
            
            // 恢复按钮状态
            refreshBtn.disabled = false;
            refreshBtn.innerHTML = `
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <polyline points="23 4 23 10 17 10"></polyline>
                    <polyline points="1 20 1 14 7 14"></polyline>
                    <path d="m3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"></path>
                </svg>
                刷新报告
            `;
        }}
    }}
    
    // 实体描述展开/收起功能
    function toggleEntityDesc(element) {{
        const shortDesc = element.previousElementSibling.previousElementSibling;
        const fullDesc = element.previousElementSibling;
        
        if (shortDesc.style.display === 'none') {{
            shortDesc.style.display = 'inline';
            fullDesc.style.display = 'none';
            element.textContent = '展开';
        }} else {{
            shortDesc.style.display = 'none';
            fullDesc.style.display = 'inline';
            element.textContent = '收起';
        }}
    }}
    
    // 关系描述展开/收起功能
    function toggleRelationshipDesc(element) {{
        const shortDesc = element.previousElementSibling.previousElementSibling;
        const fullDesc = element.previousElementSibling;
        
        if (shortDesc.style.display === 'none') {{
            shortDesc.style.display = 'inline';
            fullDesc.style.display = 'none';
            element.textContent = '展开';
        }} else {{
            shortDesc.style.display = 'none';
            fullDesc.style.display = 'inline';
            element.textContent = '收起';
        }}
    }}
    
    // 在新窗口打开报告
    function openReportInNewWindow() {{
        // 获取当前页面的URL
        const currentUrl = window.location.href;
        
        // 如果是iframe中的报告,尝试获取父页面的URL
        if (window.parent && window.parent !== window) {{
            // 在iframe中,尝试从父页面获取项目信息
            try {{
                // 获取实际的项目目录名
                const container = document.querySelector('.container');
                const projectDir = container ? container.getAttribute('data-project-dir') : 'unknown';
                
                // 构建报告URL
                const reportUrl = `${{window.location.origin}}/api/projects/analysis-report?projectName=${{encodeURIComponent(projectDir)}}&t=${{Date.now()}}`;
                
                // 在新窗口打开 - 完整的浏览器窗口
                window.open(reportUrl, '_blank');
            }} catch (e) {{
                // 如果获取失败,直接打开当前页面
                window.open(currentUrl, '_blank');
            }}
        }} else {{
            // 直接在当前页面,打开新窗口
            window.open(currentUrl, '_blank');
        }}
    }}
    
    // 数据引用浮层功能 - 改进版本
    (function() {{
        console.log('🚀 开始初始化数据引用浮层功能...');
        
        // 全局变量定义
        let tooltip, currentActiveRef, hideTooltipTimeout;
        
        // 创建浮层元素 - 修复定位问题
        tooltip = document.createElement('div');
        tooltip.id = 'data-reference-tooltip';
        tooltip.style.cssText = `
            position: fixed;
            background: #fff;
            color: #333;
            border-radius: 10px;
            box-shadow: 0 4px 16px rgba(191, 170, 255, 0.3);
            padding: 18px 22px;
            font-size: 14px;
            min-width: 300px;
            width: auto;
            max-width: 500px;
            max-height: 70vh;
            min-height: 150px;
            z-index: 10000;
            white-space: normal;
            opacity: 0;
            transition: opacity 0.18s;
            overflow-y: auto;
            overflow-x: hidden;
            box-sizing: border-box;
            display: block;
            text-align: left;
            word-break: break-word;
            pointer-events: auto;
            border: 1px solid #e8ebef;
        `;
        document.body.appendChild(tooltip);
        
        // 为浮层添加鼠标事件监听器
        tooltip.addEventListener('mouseenter', function() {{
            // 清除隐藏定时器，保持浮层显示
            if (hideTooltipTimeout) {{
                clearTimeout(hideTooltipTimeout);
                hideTooltipTimeout = null;
            }}
            this.style.opacity = '1';
            this.style.pointerEvents = 'auto';
        }});
        
        tooltip.addEventListener('mouseleave', function() {{
            // 延迟检查，给鼠标移动到引用文字的时间
            hideTooltipTimeout = setTimeout(() => {{
                // 只有当鼠标既不在浮层上也不在引用文字上时，才隐藏浮层
                if (!tooltip.matches(':hover') && (!currentActiveRef || !currentActiveRef.matches(':hover'))) {{
                    tooltip.style.opacity = '0';
                    tooltip.style.pointerEvents = 'none';
                    tooltip.style.left = '-9999px';
                    tooltip.style.top = '-9999px';
                    currentActiveRef = null;
                }}
                hideTooltipTimeout = null;
            }}, 150);
        }});
        
        // 初始化数据引用功能
        function initDataReferences() {{
            
            // 使用更直接的方法：查找所有包含特定文本的元素
            const bodyText = document.body.innerHTML;
            console.log('📄 页面内容长度:', bodyText.length);
            
            // 查找所有包含数据引用的段落
            const paragraphs = document.querySelectorAll('p, li, div, span, td, th');
            let foundCount = 0;
            let processedCount = 0;
            
            paragraphs.forEach((element, index) => {{
                const text = element.textContent || element.innerText || '';
                // 更灵活的检测：支持只有实体、只有关系、或者两者都有的情况
                const hasDataRef = /\\[数据:\\s*[^\\]]*(?:Entities\\s*\\([^)]+\\)|Relationships\\s*\\([^)]+\\))[^\\]]*\\]/.test(text);
                
                if (hasDataRef) {{
                    foundCount++;
                    console.log(`✅ 找到数据引用 ${{foundCount}}:`, text.substring(0, 100) + '...');
                    
                    // 避免重复处理
                    if (!element.querySelector('.data-reference')) {{
                        processElement(element);
                        processedCount++;
                    }}
                }}
            }});
            
            console.log(`📊 统计: 找到 ${{foundCount}} 个包含数据引用的元素，处理了 ${{processedCount}} 个`);
        }}
        
        // 处理单个元素
        function processElement(element) {{
            const html = element.innerHTML;
            // 更灵活的正则：匹配包含 Entities 或 Relationships 的数据引用
            const dataRefRegex = /(\\[数据:\\s*([^\\]]+)\\])/g;
            
            let newHtml = html.replace(dataRefRegex, function(match, fullMatch, content) {{
                // 解析内容中的实体和关系
                let entities = '';
                let relationships = '';
                
                // 匹配实体部分
                const entityMatch = content.match(/Entities\\s*\\(([^)]+)\\)/);
                if (entityMatch) {{
                    entities = entityMatch[1];
                }}
                
                // 匹配关系部分
                const relationshipMatch = content.match(/Relationships\\s*\\(([^)]+)\\)/);
                if (relationshipMatch) {{
                    relationships = relationshipMatch[1];
                }}
                
                // 如果既没有实体也没有关系，跳过处理
                if (!entities && !relationships) {{
                    return match;
                }}
                
                console.log('🔍 数据引用:', fullMatch, '| 实体:', entities, '| 关系:', relationships);
                
                const spanId = 'data-ref-' + Math.random().toString(36).substr(2, 9);
                return `<span class="data-reference" id="${{spanId}}" style="
                    color: #1976d2;
                    cursor: pointer;
                    font-weight: 500;
                    text-decoration: underline;
                    text-decoration-color: #bfaaff;
                    text-underline-offset: 2px;
                    padding: 2px 4px;
                    border-radius: 4px;
                    transition: all 0.2s ease;
                    background: rgba(191, 170, 255, 0.05);
                    border: 1px solid transparent;
                " data-entities="${{entities || ''}}" data-relationships="${{relationships || ''}}">${{fullMatch}}</span>`;
            }});
            
            if (newHtml !== html) {{
                element.innerHTML = newHtml;
                console.log('✨ 更新了元素内容');
                
                // 为新创建的数据引用元素添加事件监听
                element.querySelectorAll('.data-reference').forEach(dataRef => {{
                    addEventListeners(dataRef);
                }});
            }}
        }}
        
        // 初始化全局变量
        currentActiveRef = null;
        hideTooltipTimeout = null;
        
        // 浮层定位函数 - 智能定位，自适应高度
        function positionTooltip(mouseEvent) {{
            const targetElement = mouseEvent.target;
            const rect = targetElement.getBoundingClientRect();
            
            // 获取浮层实际尺寸（为了更精确的定位）
            const tooltipRect = tooltip.getBoundingClientRect();
            const tooltipWidth = Math.min(500, tooltipRect.width || 400);
            const maxTooltipHeight = Math.min(window.innerHeight * 0.7, 600);
            
            // 计算最佳位置
            let x = rect.left;
            let y = rect.top - maxTooltipHeight - 10; // 上方留10px间距
            
            // 水平边界检查
            if (x + tooltipWidth > window.innerWidth - 20) {{
                x = window.innerWidth - tooltipWidth - 20;
            }}
            if (x < 20) x = 20;
            
            // 垂直边界检查 - 更智能的定位策略
            if (y < 20) {{
                // 上方空间不够，尝试下方
                const spaceBelow = window.innerHeight - rect.bottom;
                if (spaceBelow > 200) {{
                    y = rect.bottom + 10; // 显示在下方，留10px间距
                }} else {{
                    // 上下都不够，使用居中策略
                    y = Math.max(20, (window.innerHeight - maxTooltipHeight) / 2);
                }}
            }}
            
            tooltip.style.left = x + 'px';
            tooltip.style.top = y + 'px';
            tooltip.style.maxHeight = maxTooltipHeight + 'px';
        }}
        
        // 显示浮层
        function showTooltip(dataRef) {{
            currentActiveRef = dataRef;
            
            // 清除可能存在的隐藏定时器
            if (hideTooltipTimeout) {{
                clearTimeout(hideTooltipTimeout);
                hideTooltipTimeout = null;
            }}
            
            tooltip.style.opacity = '1';
        }}
        
        // 隐藏浮层
        function hideTooltip() {{
            hideTooltipTimeout = setTimeout(() => {{
                // 再次检查鼠标是否在引用文字或浮层上
                if (!currentActiveRef?.matches(':hover') && !tooltip.matches(':hover')) {{
                    tooltip.style.opacity = '0';
                    tooltip.style.pointerEvents = 'none'; // 隐藏时禁止鼠标事件
                    tooltip.style.left = '-9999px'; // 移出屏幕
                    tooltip.style.top = '-9999px';
                    currentActiveRef = null;
                }}
                hideTooltipTimeout = null;
            }}, 200);
        }}
        
        // 添加事件监听器
        function addEventListeners(dataRef) {{
            
            dataRef.addEventListener('mouseenter', async function(e) {{
                
                // 设置当前活跃的引用文字
                currentActiveRef = this;
                
                // 清除任何隐藏定时器
                if (hideTooltipTimeout) {{
                    clearTimeout(hideTooltipTimeout);
                    hideTooltipTimeout = null;
                }}
                
                // 更新样式
                this.style.backgroundColor = 'rgba(191, 170, 255, 0.15)';
                this.style.color = '#6c4bb6';
                this.style.borderColor = '#bfaaff';
                this.style.transform = 'translateY(-1px)';
                this.style.boxShadow = '0 2px 8px rgba(191, 170, 255, 0.3)';
                
                // 获取数据
                const entities = this.getAttribute('data-entities') || '';
                const relationships = this.getAttribute('data-relationships') || '';
                
                const entitiesList = entities ? entities.split(',').map(s => s.trim()).filter(s => s) : [];
                const relationshipsList = relationships ? relationships.split(',').map(s => s.trim()).filter(s => s) : [];
                
                // 先显示加载状态
                const loadingContent = createLoadingTooltipContent(entitiesList, relationshipsList);
                tooltip.innerHTML = loadingContent;
                
                // 设置浮层位置和状态
                positionTooltip(e);
                tooltip.style.opacity = '1';
                tooltip.style.pointerEvents = 'auto'; // 显示时启用鼠标事件
                
                // 异步获取实际数据
                try {{
                    const [entityDetails, relationshipDetails] = await Promise.all([
                        fetchEntityDetails(entitiesList),
                        fetchRelationshipDetails(relationshipsList)
                    ]);
                    
                    // 创建完整的浮层内容
                    const tooltipContent = createDetailedTooltipContent(entityDetails, relationshipDetails);
                    
                    // 更新浮层内容，但不改变位置
                    tooltip.innerHTML = tooltipContent;
                    // 注意：不重新定位，保持原来位置
                }} catch (error) {{
                    console.error('❌ 获取数据失败:', error);
                    const errorContent = createErrorTooltipContent(entitiesList, relationshipsList, error.message);
                    tooltip.innerHTML = errorContent;
                }}
            }});
            
            dataRef.addEventListener('mouseleave', function() {{
                this.style.backgroundColor = 'rgba(191, 170, 255, 0.05)';
                this.style.color = '#1976d2';
                this.style.borderColor = 'transparent';
                this.style.transform = 'translateY(0)';
                this.style.boxShadow = 'none';
                
                // 延迟检查，给鼠标移动到浮层的时间
                hideTooltipTimeout = setTimeout(() => {{
                    // 只有当鼠标既不在浮层上也不在引用文字上时，才隐藏浮层
                    if (!tooltip.matches(':hover') && (!currentActiveRef || !currentActiveRef.matches(':hover'))) {{
                        tooltip.style.opacity = '0';
                        tooltip.style.pointerEvents = 'none'; // 隐藏时禁止鼠标事件
                        tooltip.style.left = '-9999px'; // 移出屏幕
                        tooltip.style.top = '-9999px';
                        currentActiveRef = null;
                    }}
                    hideTooltipTimeout = null;
                }}, 200);
            }});
        }}
        
        // 获取项目名称
        function getProjectName() {{
            const container = document.querySelector('.container');
            return container ? container.getAttribute('data-project-dir') : 'userchat';
        }}
        
        // 获取实体详情
        async function fetchEntityDetails(entityIds) {{
            if (!entityIds || entityIds.length === 0) return [];
            
            try {{
                const projectName = getProjectName();
                const response = await fetch(`/api/projects/entities-by-ids?projectName=${{projectName}}&ids=${{entityIds.join(',')}}`);
                const result = await response.json();
                
                if (result.success) {{
                    return result.data || [];
                }} else {{
                    console.warn('获取实体详情失败:', result.msg);
                    return [];
                }}
            }} catch (error) {{
                console.error('获取实体详情出错:', error);
                return [];
            }}
        }}
        
        // 获取关系详情
        async function fetchRelationshipDetails(relationshipIds) {{
            if (!relationshipIds || relationshipIds.length === 0) return [];
            
            try {{
                const projectName = getProjectName();
                const response = await fetch(`/api/projects/relationships-by-ids?projectName=${{projectName}}&ids=${{relationshipIds.join(',')}}`);
                const result = await response.json();
                
                if (result.success) {{
                    return result.data || [];
                }} else {{
                    console.warn('获取关系详情失败:', result.msg);
                    return [];
                }}
            }} catch (error) {{
                console.error('获取关系详情出错:', error);
                return [];
            }}
        }}
        
        // 创建加载状态浮层内容
        function createLoadingTooltipContent(entities, relationships) {{
            let content = '';
            content += '<div style="color: #1976d2; font-weight: 700; font-size: 15px; margin-bottom: 12px;">📊 数据源引用</div>';
            content += '<div style="color: #666; font-size: 13px; text-align: center; padding: 20px;">';
            content += '🔄 正在加载详细信息...<br/>';
            content += '<span style="font-size: 11px;">实体: ' + entities.length + '个 | 关系: ' + relationships.length + '个</span>';
            content += '</div>';
            return content;
        }}
        
        // 创建错误状态浮层内容
        function createErrorTooltipContent(entities, relationships, errorMsg) {{
            let content = '';
            content += '<div style="color: #1976d2; font-weight: 700; font-size: 15px; margin-bottom: 12px;">📊 数据源引用</div>';
            content += '<div style="color: #ff4d4f; font-size: 13px; margin-bottom: 8px;">❌ 加载失败: ' + errorMsg + '</div>';
            content += '<div style="color: #666; font-size: 12px;">编号 - 实体: ' + entities.join(', ') + ' | 关系: ' + relationships.join(', ') + '</div>';
            return content;
        }}
        
        // 创建详细浮层内容 - 显示真实的实体和关系信息
        function createDetailedTooltipContent(entityDetails, relationshipDetails) {{
            let content = '';
            
            // 标题
            content += '<div style="color: #1976d2; font-weight: 700; font-size: 15px; margin-bottom: 12px;">📊 数据源引用</div>';
            
            // 实体详情
            if (entityDetails.length > 0) {{
                content += '<div style="margin-bottom: 16px;">';
                content += '<div style="color: #1976d2; font-weight: 600; font-size: 14px; margin-bottom: 8px;">🏷️ 实体 (' + entityDetails.length + '个):</div>';
                
                const maxEntities = Math.min(entityDetails.length, 10); // 增加到最多显示10个
                entityDetails.slice(0, maxEntities).forEach((entity, index) => {{
                    content += '<div style="background: #f8f9fa; padding: 8px; margin-bottom: 6px; border-radius: 4px; border-left: 3px solid #1976d2;">';
                    content += '<div style="font-weight: 600; color: #333; font-size: 13px;">' + (entity.title || entity.name || 'ID:' + entity.human_readable_id) + '</div>';
                    if (entity.type) {{
                        content += '<div style="color: #1976d2; font-size: 11px; margin: 2px 0;">类型: ' + entity.type + '</div>';
                    }}
                    if (entity.description) {{
                        const fullDesc = entity.description;
                        const shortDesc = fullDesc.length > 200 ? fullDesc.substring(0, 200) + '...' : fullDesc;
                        const showFull = fullDesc.length <= 200;
                        
                        content += '<div style="color: #666; font-size: 11px; line-height: 1.4;">';
                        if (showFull) {{
                            content += fullDesc;
                        }} else {{
                            content += '<span class="desc-short">' + shortDesc + '</span>';
                            content += '<span class="desc-full" style="display: none;">' + fullDesc + '</span>';
                            content += '<br/><span style="color: #1976d2; cursor: pointer; font-size: 10px;" onclick="toggleEntityDesc(this)">展开</span>';
                        }}
                        content += '</div>';
                    }}
                    content += '</div>';
                }});
                
                if (entityDetails.length > maxEntities) {{
                    content += '<div style="color: #888; font-size: 11px; font-style: italic; text-align: center;">... 还有 ' + (entityDetails.length - maxEntities) + ' 个实体</div>';
                }}
                content += '</div>';
            }}
            
            // 关系详情
            if (relationshipDetails.length > 0) {{
                content += '<div style="margin-bottom: 16px;">';
                content += '<div style="color: #1976d2; font-weight: 600; font-size: 14px; margin-bottom: 8px;">🔗 关系 (' + relationshipDetails.length + '个):</div>';
                
                const maxRelationships = Math.min(relationshipDetails.length, 10); // 增加到最多显示10个
                relationshipDetails.slice(0, maxRelationships).forEach((relationship, index) => {{
                    content += '<div style="background: #f0f8ff; padding: 8px; margin-bottom: 6px; border-radius: 4px; border-left: 3px solid #52c41a;">';
                    content += '<div style="font-weight: 600; color: #333; font-size: 12px;">';
                    content += (relationship.source || 'Unknown') + ' → ' + (relationship.target || 'Unknown');
                    content += '</div>';
                    if (relationship.description) {{
                        const fullDesc = relationship.description;
                        const shortDesc = fullDesc.length > 150 ? fullDesc.substring(0, 150) + '...' : fullDesc;
                        const showFull = fullDesc.length <= 150;
                        
                        content += '<div style="color: #666; font-size: 11px; line-height: 1.4; margin-top: 2px;">';
                        if (showFull) {{
                            content += fullDesc;
                        }} else {{
                            content += '<span class="desc-short">' + shortDesc + '</span>';
                            content += '<span class="desc-full" style="display: none;">' + fullDesc + '</span>';
                            content += '<br/><span style="color: #52c41a; cursor: pointer; font-size: 10px;" onclick="toggleRelationshipDesc(this)">展开</span>';
                        }}
                        content += '</div>';
                    }}
                    if (relationship.weight) {{
                        content += '<div style="color: #52c41a; font-size: 10px;">权重: ' + relationship.weight + '</div>';
                    }}
                    content += '</div>';
                }});
                
                if (relationshipDetails.length > maxRelationships) {{
                    content += '<div style="color: #888; font-size: 11px; font-style: italic; text-align: center;">... 还有 ' + (relationshipDetails.length - maxRelationships) + ' 个关系</div>';
                }}
                content += '</div>';
            }}
            
            // 底部说明
            content += '<div style="margin-top: 12px; padding-top: 8px; border-top: 1px solid #e8ebef; font-size: 11px; color: #888; text-align: center;">';
            content += '💡 数据来源于知识图谱的结构化分析';
            content += '</div>';
            
            return content;
        }}
        
        
        // 页面加载完成后初始化
        if (document.readyState === 'loading') {{
            document.addEventListener('DOMContentLoaded', function() {{
                console.log('DOMContentLoaded - 初始化数据引用功能');
                initDataReferences();
            }});
        }} else {{
            console.log('页面已加载 - 立即初始化数据引用功能');
            initDataReferences();
        }}
    }})();
    </script>
</body>
</html>
"""
    
    return html_content


def _generate_community_list(communities: list, config: GraphRagConfig = None) -> str:
    """生成简洁的树形社区清单HTML - 直接从community_reports.parquet构建树形结构."""
    try:
        import pandas as pd
        import numpy as np
        import os
        
        # 使用路径管理器获取项目路径
        path_manager = ProjectPathManager(config)
        project_root = path_manager.project_root
        
        # 构建community_reports.parquet文件路径
        community_reports_path = os.path.join(project_root, "output", "community_reports.parquet")
        
        # 调试路径信息 - 增加项目名提取过程的显示
        extracted_project_name = "N/A"
        if config and hasattr(config, 'root_dir'):
            extracted_project_name = os.path.basename(config.root_dir)
        else:
            current_dir = os.getcwd()
            if '/project/' in current_dir:
                parts = current_dir.split('/project/')
                if len(parts) > 1:
                    project_path_parts = parts[1].split('/')
                    if project_path_parts:
                        extracted_project_name = project_path_parts[0]
        
        debug_info_lines = [
            f"当前工作目录: {os.getcwd()}",
            f"config.root_dir: {config.root_dir if config and hasattr(config, 'root_dir') else 'N/A'}",
            f"提取的项目名: {extracted_project_name}",
            f"推断的项目根目录: {project_root}",
            f"目标文件路径: {community_reports_path}",
            f"文件是否存在: {os.path.exists(community_reports_path)}"
        ]
        debug_info = "<br/>".join(debug_info_lines)
        
        if not os.path.exists(community_reports_path):
            return f'''<div class="empty-state">
                <p>社区清单文件不存在</p>
                <details style="margin-top: 12px;">
                    <summary style="cursor: pointer; color: #666; font-size: 12px;">调试信息</summary>
                    <div style="font-size: 11px; color: #888; margin-top: 8px; line-height: 1.4;">
                        {debug_info}
                    </div>
                </details>
            </div>'''
        
        # 读取数据
        try:
            df = pd.read_parquet(community_reports_path)
        except Exception as e:
            return f'''<div class="empty-state">
                <p>社区清单文件读取失败: {str(e)}</p>
                <details style="margin-top: 12px;">
                    <summary style="cursor: pointer; color: #666; font-size: 12px;">调试信息</summary>
                    <div style="font-size: 11px; color: #888; margin-top: 8px; line-height: 1.4;">
                        {debug_info}
                    </div>
                </details>
            </div>'''
        
        # 构建节点映射
        nodes = {}
        for _, row in df.iterrows():
            community_id = row.get('community', '')
            title = row.get('title', f'社区 {community_id}')
            size = row.get('size', 0)
            children_raw = row.get('children', [])
            
            # 处理children字段（numpy数组）
            children_ids = []
            if hasattr(children_raw, 'tolist'):
                children_ids = children_raw.tolist()
            elif isinstance(children_raw, (list, tuple)):
                children_ids = list(children_raw)
            
            nodes[community_id] = {
                'community': community_id,
                'title': title,
                'size': size,
                'children_ids': children_ids,
                'children_nodes': []  # 将在下一步填充
            }
        
        # 构建父子关系 - 将children_ids转换为实际的子节点对象
        for node in nodes.values():
            for child_id in node['children_ids']:
                if child_id in nodes:
                    node['children_nodes'].append(nodes[child_id])
        
        # 找到根节点（没有被任何节点作为子节点的节点）
        all_children_ids = set()
        for node in nodes.values():
            all_children_ids.update(node['children_ids'])
        
        roots = []
        for community_id, node in nodes.items():
            if community_id not in all_children_ids:
                roots.append(node)
        
        # 按size排序
        roots.sort(key=lambda x: x.get('size', 0), reverse=True)
        
        def _render_tree_node(node, indent=""):
            """递归渲染树形节点HTML."""
            title = node.get('title', f"社区 {node.get('community', '')}")
            size = node.get('size', 0)
            children = node.get('children_nodes', [])
            
            # 构建当前节点HTML
            if indent == "":
                # 根节点
                html = f'<div class="tree-node">📁 <strong>{title}</strong> <span style="color: #666; font-size: 12px;">( 成员: {size})</span></div>\n'
            else:
                # 子节点
                html = f'<div class="tree-node">{indent}├── <strong>{title}</strong> <span style="color: #666; font-size: 12px;">( 成员: {size})</span></div>\n'
            
            # 递归渲染子节点
            if children:
                child_indent = indent + "    "  # 增加缩进
                for child in children:
                    html += _render_tree_node(child, child_indent)
            
            return html
        
        # 构建最终HTML - 去掉内层边框,只保留背景和内边距
        html_content = '<div class="community-tree" style="font-family: monospace; white-space: pre-wrap; background: #f9f9f9; padding: 12px;">\n'
        
        if roots:
            for root in roots:
                html_content += _render_tree_node(root, "")
        else:
            html_content += '<div class="empty-state">未找到根社区</div>\n'
        
        html_content += '</div>'
        return html_content
        
    except Exception as e:
        # 出错时显示错误信息,包含更详细的调试信息
        current_dir = os.getcwd()
        extracted_project_name = "N/A"
        if config and hasattr(config, 'root_dir'):
            extracted_project_name = os.path.basename(config.root_dir)
        elif '/project/' in current_dir:
            parts = current_dir.split('/project/')
            if len(parts) > 1:
                project_path_parts = parts[1].split('/')
                if project_path_parts:
                    extracted_project_name = project_path_parts[0]
        
        error_debug_info = f"工作目录: {current_dir}<br/>项目名: {extracted_project_name}<br/>错误: {str(e)}"
        
        return f'''<div class="empty-state">
            <p>构建社区树形结构时出错</p>
            <details style="margin-top: 12px;">
                <summary style="cursor: pointer; color: #666; font-size: 12px;">错误信息</summary>
                <div style="font-size: 11px; color: #888; margin-top: 8px; line-height: 1.4;">
                    {error_debug_info}
                </div>
            </details>
        </div>'''


def _generate_file_list(file_list: list) -> str:
    """生成文件清单HTML."""
    if not file_list:
        return '<div class="empty-state">暂无文件数据</div>'
    
    # 显示所有文件
    file_lines = []
    
    for i, file_info in enumerate(file_list, 1):
        filename = file_info.get('filename', f'文件 {i}')
        file_size = file_info.get('size', 'N/A')
        word_count = file_info.get('word_count', 'N/A')
        
        # 格式化文件大小
        if isinstance(file_size, (int, float)):
            if file_size < 1024:
                size_str = f"{file_size} B"
            elif file_size < 1024 * 1024:
                size_str = f"{file_size / 1024:.1f} KB"
            else:
                size_str = f"{file_size / (1024 * 1024):.1f} MB"
        else:
            size_str = str(file_size)
        
        file_lines.append(f"{i:2d}. {filename} (大小: {size_str}, 字数: {word_count})")
    
    return '<br>'.join(file_lines)


def _generate_text_tree_structure(structure_data: Dict[str, Any]) -> str:
    """生成真正的父子关系树形结构显示."""
    if not structure_data or not structure_data.get('levels'):
        return '<div class="empty-state">暂无社区结构数据</div>'
    
    try:
        # 使用重构后的社区树形图生成器的逻辑来建立父子关系
        from graph.generators import CommunityTreeGenerator
        
        generator = CommunityTreeGenerator()
        tree_data = generator._process_structure_to_tree(structure_data, "项目")
        
        if not tree_data:
            return '<div class="empty-state">无法构建社区树形结构</div>'
        
        # 生成HTML树形显示
        html_parts = []
        html_parts.append('<div class="community-tree-text" style="font-family: monospace; background: #f9f9f9; padding: 16px; border-radius: 8px; line-height: 1.6;">')
        
        # 递归生成树形结构HTML
        html_parts.append(_render_tree_node_html(tree_data, 0))
        
        html_parts.append('</div>')
        
        return ''.join(html_parts)
        
    except Exception as e:
        # 如果新逻辑失败,使用简化版本
        return _generate_simple_text_tree(structure_data)


def _render_tree_node_html(node: Dict[str, Any], depth: int) -> str:
    """递归渲染树形节点的HTML."""
    html_parts = []
    indent = depth * 20
    
    # 根据深度选择图标和颜色
    if depth == 0:
        icon = "🌳"
        color = "#2E8B57"
    elif depth == 1:
        icon = "🏢"
        color = "#4ECDC4"
    elif depth == 2:
        icon = "🔗"
        color = "#87CEEB"
    else:
        icon = "📝"
        color = "#DDA0DD"
    
    # 节点信息
    name = node.get('name', '未知')
    size = node.get('size', 0)
    children = node.get('children', [])
    
    # 生成当前节点
    if depth == 0 and name.endswith('社区结构'):
        # 根节点显示项目名
        html_parts.append(f'<div style="color: {color}; font-weight: bold; margin-bottom: 8px;">{icon} {name}</div>')
    else:
        # 普通节点
        prefix = "├─" if depth > 0 else ""
        html_parts.append(f'<div style="margin-left: {indent}px; color: {color}; margin-bottom: 4px;">{prefix} {icon} {name} <span style="color: #666;">(成员: {size})</span></div>')
    
    # 递归渲染子节点
    for i, child in enumerate(children):
        child_html = _render_tree_node_html(child, depth + 1)
        html_parts.append(child_html)
    
    return ''.join(html_parts)


def _generate_simple_text_tree(structure_data: Dict[str, Any]) -> str:
    """生成简化版本的文本树形结构显示（向后兼容）."""
    levels = structure_data.get('levels', [])
    html_parts = []
    
    html_parts.append('<div class="community-tree-text" style="font-family: monospace; background: #f9f9f9; padding: 16px; border-radius: 8px; line-height: 1.6;">')
    
    # 按层级显示,形成树形结构
    for level_data in levels:
        level_num = level_data.get('level', 0)
        communities = level_data.get('communities', [])
        
        if level_num == 0:
            # 根层级
            html_parts.append(f'<div style="color: #2E8B57; font-weight: bold; margin-bottom: 8px;">📁 根层级 ({len(communities)} 个社区)</div>')
            
            for i, comm in enumerate(communities):
                title = comm.get('title', f'社区{i+1}')
                size = comm.get('size', 0)
                is_last = i == len(communities) - 1
                prefix = "└─" if is_last else "├─"
                html_parts.append(f'<div style="margin-left: 0px; color: #2E8B57;">{prefix} 🏢 {title} <span style="color: #666;">(成员: {size})</span></div>')
        else:
            # 子层级
            indent = level_num * 20
            html_parts.append(f'<div style="color: #4ECDC4; font-weight: bold; margin: 8px 0; margin-left: {indent}px;">📂 第{level_num}层级 ({len(communities)} 个社区)</div>')
            
            for i, comm in enumerate(communities[:5]):  # 最多显示5个
                title = comm.get('title', f'社区{i+1}')
                size = comm.get('size', 0)
                is_last = i == min(len(communities), 5) - 1
                prefix = "└─" if is_last else "├─"
                
                # 根据层级选择不同的图标和颜色
                if level_num == 1:
                    icon = "🔗"
                    color = "#4ECDC4"
                else:
                    icon = "📝"
                    color = "#87CEEB"
                
                html_parts.append(f'<div style="margin-left: {indent + 20}px; color: {color};">{prefix} {icon} {title} <span style="color: #666;">(成员: {size})</span></div>')
            
            if len(communities) > 5:
                html_parts.append(f'<div style="margin-left: {indent + 20}px; color: #999;">└─ ... 还有 {len(communities) - 5} 个社区</div>')
    
    html_parts.append('</div>')
    
    return ''.join(html_parts)


def _generate_community_structure_diagram(structure_data: Dict[str, Any], output_dir: str = None, project_name: str = "项目", config: GraphRagConfig = None) -> str:
    """生成社区结构示意图HTML - 使用优化的PNG图片生成."""
    if not structure_data or not structure_data.get('levels'):
        return '<div class="empty-state">暂无社区结构数据</div>'
    
    # 统计社区信息
    levels = structure_data.get('levels', [])
    total_communities = sum(len(level.get('communities', [])) for level in levels)
    
    html_parts = []
    
    # 添加结构概览
    html_parts.append(f'<p>本次分析识别出 <strong>{len(levels)}</strong> 个层级结构,包含 <strong>{total_communities}</strong> 个社区,形成了层次化的知识网络组织。</p>')
    
    try:
        # 导入重构后的社区树形图生成器
        from graph.generators import CommunityTreeGenerator
        
        # 创建树形图生成器 - 确保使用绝对路径
        abs_output_dir = os.path.abspath(output_dir) if output_dir else None
        generator = CommunityTreeGenerator(output_dir=abs_output_dir)
        
        # 生成社区树形图片 - 4K分辨率垂直布局,优先从parquet读取数据
        image_filename = generator.generate_community_tree(
            structure_data=structure_data,  # 作为备选数据源
            project_name=project_name,
            width=3840,
            height=2160,
            config=config  # 传递config以获取正确的项目路径
        )
        
        if image_filename:
            # 成功生成图片
            project_dir_name = os.path.basename(config.root_dir) if config and hasattr(config, 'root_dir') else "project"
            
            html_parts.append('<div class="community-structure-container" style="margin: 20px 0; height: 600px; overflow-x: auto; overflow-y: hidden; border: 1px solid #ddd; border-radius: 8px; box-shadow: 0 4px 12px rgba(0,0,0,0.1);">')
            html_parts.append(f'<img id="community-tree-img" src="static/{image_filename}?projectName={project_dir_name}&t={project_dir_name}" alt="社区结构树" style="height: 600px; width: auto; min-width: 100%; object-fit: contain; display: block;" />')
            html_parts.append('</div>')
            
            # 添加CSS样式和JavaScript
            html_parts.append('''
            <style>
            .community-structure-container {
                /* 自定义滚动条样式 */
                scrollbar-width: thin;
                scrollbar-color: #8445c8 #f1f1f1;
            }
            
            .community-structure-container::-webkit-scrollbar {
                height: 12px;
            }
            
            .community-structure-container::-webkit-scrollbar-track {
                background: #f1f1f1;
                border-radius: 6px;
            }
            
            .community-structure-container::-webkit-scrollbar-thumb {
                background: linear-gradient(90deg, #8445c8, #c792ea);
                border-radius: 6px;
                border: 2px solid #f1f1f1;
            }
            
            .community-structure-container::-webkit-scrollbar-thumb:hover {
                background: linear-gradient(90deg, #6d2fa7, #9d7cd8);
            }
            
            /* 添加滚动提示 */
            .scroll-hint {
                position: absolute;
                top: 10px;
                right: 20px;
                background: rgba(132, 69, 200, 0.9);
                color: white;
                padding: 4px 8px;
                border-radius: 4px;
                font-size: 12px;
                z-index: 10;
                opacity: 0.8;
                transition: opacity 0.3s;
            }
            
            .community-structure-container:hover .scroll-hint {
                opacity: 0.3;
            }
            </style>
            
            <script>
            (function() {
                const img = document.getElementById('community-tree-img');
                if (img) {
                    const originalSrc = img.src;
                    const separator = originalSrc.includes('?') ? '&' : '?';
                    img.src = originalSrc + separator + 'ct=' + Date.now();
                    
                    // 添加滚动提示
                    const container = img.parentElement;
                    if (container) {
                        const scrollHint = document.createElement('div');
                        scrollHint.className = 'scroll-hint';
                        scrollHint.textContent = '← → 滑动查看完整图谱';
                        container.style.position = 'relative';
                        container.appendChild(scrollHint);
                        
                        // 5秒后隐藏提示
                        setTimeout(() => {
                            scrollHint.style.display = 'none';
                        }, 5000);
                    }
                }
            })();
            </script>''')
            
            # 图片说明
            html_parts.append('<p style="text-align: center; color: #666; font-size: 12px; margin-top: 16px;">图: 社区结构树 - 展示社区的层次化组织关系</p>')
            
        else:
            # PNG生成失败,显示错误信息
            html_parts.append('<div style="text-align: center; padding: 40px; background: #f8f9fa; border-radius: 8px; margin: 20px 0;">')
            html_parts.append('<p style="color: #dc3545; font-size: 16px; margin: 0;">⚠️ 社区结构图生成失败</p>')
            html_parts.append('<p style="color: #666; font-size: 12px; margin: 8px 0 0 0;">可能原因：Node.js环境配置问题或图形渲染超时</p>')
            html_parts.append('</div>')
        
    except Exception as e:
        # 导入或其他错误
        html_parts.append('<div style="text-align: center; padding: 40px; background: #f8f9fa; border-radius: 8px; margin: 20px 0;">')
        html_parts.append(f'<p style="color: #dc3545; font-size: 16px; margin: 0;">❌ 社区结构图生成错误</p>')
        html_parts.append(f'<p style="color: #666; font-size: 12px; margin: 8px 0 0 0;">错误信息: {str(e)}</p>')
        html_parts.append('</div>')
    
    return ''.join(html_parts)


async def collect_graph_data_safe(context: PipelineRunContext, report_logger = None, config: GraphRagConfig = None) -> list:
    """安全地收集图数据,从graph_graph.json文件加载."""
    try:
        if not context:
            if report_logger:
                report_logger.warning("collect_graph_data_safe: context为空")
            return []
        
        # 从context.storage获取项目根目录
        if not hasattr(context, 'storage') or not context.storage:
            if report_logger:
                report_logger.warning("collect_graph_data_safe: context.storage为空")
            return []
        
        # 强制要求config参数，不允许降级方案
        if not config:
            error_msg = "collect_graph_data_safe: config参数为空，无法获取项目路径"
            if report_logger:
                report_logger.error(error_msg)
            raise ValueError(error_msg)
        
        # 使用路径管理器获取项目路径
        path_manager = ProjectPathManager(config)
        project_root = path_manager.project_root
        
        if report_logger:
            report_logger.info(f"collect_graph_data_safe: 项目根目录: {project_root}")
            report_logger.info(f"collect_graph_data_safe: 当前工作目录: {os.getcwd()}")
            report_logger.info(f"collect_graph_data_safe: config参数状态: {config is not None}")
            
            # 添加路径管理器的调试信息
            if config:
                path_manager = ProjectPathManager(config)
                debug_info = path_manager.debug_info()
                report_logger.info(f"collect_graph_data_safe: 路径管理器调试信息: {debug_info}")
        
        if report_logger:
            report_logger.info(f"collect_graph_data_safe: 推断的项目根目录: {project_root}")
        
        # 构建graph_graph.json文件路径
        graph_file_path = os.path.join(
            project_root, 
            "output", 
            "graph_graph.json"
        )
        
        if report_logger:
            report_logger.info(f"collect_graph_data_safe: 图文件路径: {graph_file_path}")
        
        if not os.path.exists(graph_file_path):
            if report_logger:
                report_logger.warning(f"collect_graph_data_safe: 图文件不存在: {graph_file_path}")
            return []
        
        # 读取JSON文件
        with open(graph_file_path, 'r', encoding='utf-8') as f:
            graph_data = json.load(f)
        
        if report_logger:
            report_logger.info(f"collect_graph_data_safe: 成功读取图文件,元素数量: {len(graph_data.get('elements', []))}")
        
        # 提取关系数据
        relationships = []
        for element in graph_data.get('elements', []):
            data = element.get('data', {})
            # 检查是否包含source和target字段（这是关系的标志）
            if 'source' in data and 'target' in data:
                # 这是一个关系
                relationship_data = {
                    "source": data.get("source", ""),
                    "target": data.get("target", ""),
                    "type": data.get("relationship_type", "关联"),
                    "weight": data.get("weight", 0.0),
                    "description": data.get("description", "")
                }
                relationships.append(relationship_data)
        
        if report_logger:
            report_logger.info(f"collect_graph_data_safe: 成功提取关系数据: {len(relationships)} 个关系")
        
        return relationships
        
    except Exception as e:
        if report_logger:
            report_logger.error(f"collect_graph_data_safe: 发生异常: {str(e)}")
        # 如果出错,返回空列表
        return []


def _generate_root_communities_report(root_communities: list) -> str:
    """生成根层级社区报告HTML - 学术风格,展示community_reports.parquet的完整信息."""
    if not root_communities:
        return '<div class="empty-state">暂无根层级社区数据</div>'
    
    html_parts = []
    
    # 添加根社区统计
    total_members = sum(comm.get('size', 0) for comm in root_communities)
    avg_rating = sum(comm.get('rating', 0) for comm in root_communities) / len(root_communities) if root_communities else 0
    html_parts.append(f'<div class="root-stats">')
    html_parts.append(f'<h3>根社区统计概览</h3>')
    html_parts.append(f'<p>根社区数量: <strong>{len(root_communities)}</strong>, 总成员数: <strong>{total_members}</strong>, 平均评级: <strong>{avg_rating:.2f}</strong></p>')
    html_parts.append('</div>')
    
    # 生成每个根社区的详细报告
    html_parts.append('<div class="root-communities-detail">')
    
    for i, comm in enumerate(root_communities, 1):
        html_parts.append(f'<div class="root-community-item">')
        
        # 社区标题和基本信息
        html_parts.append(f'<h4>{i}. {comm["title"]}</h4>')
        
        # 评级和指标信息
        metrics_info = []
        metrics_info.append(f'成员数量: <strong>{comm["size"]}</strong>')
        metrics_info.append(f'当前层级: <strong>{comm["level"]}</strong>')
        if comm.get('rank'):
            metrics_info.append(f'重要性排名得分: <strong>{comm["rank"]}</strong>')
        if comm.get('rating'):
            metrics_info.append(f'评级: <strong>{comm["rating"]:.2f}</strong>')
        
        html_parts.append(f'<div class="community-metrics-text">{" | ".join(metrics_info)}</div>')
        
        # 社区详细内容
        html_parts.append('<div class="community-details">')
        
        # 摘要信息
        if comm.get('summary'):
            html_parts.append(f'<div class="detail-section">')
            html_parts.append(f'<h5>📋 社区摘要</h5>')
            html_parts.append(f'<p class="summary-text">{comm["summary"]}</p>')
            html_parts.append('</div>')
        
        # 主要发现 - 解析JSON格式并显示为简洁的要点列表,只显示summary
        if comm.get('findings'):
            try:
                import json
                findings_data = json.loads(comm['findings']) if isinstance(comm['findings'], str) else comm['findings']
                if isinstance(findings_data, list) and findings_data:
                    html_parts.append(f'<div class="detail-section">')
                    html_parts.append(f'<h5>🔍 关键发现</h5>')
                    html_parts.append('<ul class="findings-list">')
                    for finding in findings_data:
                        if isinstance(finding, dict):
                            summary = finding.get('summary', '发现')
                            if summary and summary != '发现':  # 只显示有效的summary
                                html_parts.append(f'<li>{summary}</li>')
                        else:
                            # 兼容性：如果不是字典格式,直接显示
                            html_parts.append(f'<li>{str(finding)}</li>')
                    html_parts.append('</ul>')
                    html_parts.append('</div>')
            except (json.JSONDecodeError, TypeError):
                # 如果解析失败,使用原有逻辑
                findings_list = comm['findings'].split('\\n') if isinstance(comm['findings'], str) else [str(comm['findings'])]
                html_parts.append(f'<div class="detail-section">')
                html_parts.append(f'<h5>🔍 关键发现</h5>')
                html_parts.append('<ul class="findings-list">')
                for finding in findings_list:
                    if finding.strip():
                        html_parts.append(f'<li>{finding.strip()}</li>')
                html_parts.append('</ul>')
                html_parts.append('</div>')
        
        # 评级说明
        if comm.get('rating_explanation'):
            html_parts.append(f'<div class="detail-section">')
            html_parts.append(f'<h5>⭐ 评级说明</h5>')
            html_parts.append(f'<p class="explanation-text">{comm["rating_explanation"]}</p>')
            html_parts.append('</div>')
        
        # 排名解释
        if comm.get('rank_explanation'):
            html_parts.append(f'<div class="detail-section">')
            html_parts.append(f'<h5>🏆 重要性分析</h5>')
            html_parts.append(f'<p class="explanation-text">{comm["rank_explanation"]}</p>')
            html_parts.append('</div>')
        
        # 完整内容（可折叠）- 只显示可展开部分,取消摘要,支持markdown渲染
        if comm.get('full_content'):
            full_content = comm['full_content']
            
            # 渲染markdown为HTML
            try:
                import markdown
                # 配置markdown扩展,支持表格、代码高亮等
                md = markdown.Markdown(extensions=['markdown.extensions.tables', 
                                                 'markdown.extensions.fenced_code',
                                                 'markdown.extensions.nl2br'])
                rendered_content = md.convert(full_content)
            except ImportError:
                # 如果没有markdown库,使用简单的文本处理
                rendered_content = full_content.replace('\n\n', '</p><p>').replace('\n', '<br>')
                rendered_content = f'<p>{rendered_content}</p>'
            except Exception:
                # 如果渲染失败,回退到原始内容
                rendered_content = full_content.replace('\n', '<br>')
            
            html_parts.append(f'<div class="detail-section">')
            html_parts.append(f'<h5>📄 完整报告内容</h5>')
            html_parts.append(f'<details class="full-content-details">')
            html_parts.append(f'<summary class="expand-button">展开完整内容 ({len(full_content)} 字符)</summary>')
            html_parts.append(f'<div class="full-content-markdown">{rendered_content}</div>')
            html_parts.append('</details>')
            html_parts.append('</div>')
        
        # 兼容性：显示旧版本字段
        legacy_details = []
        if comm.get('keywords'):
            legacy_details.append(f'<strong>关键词:</strong> {comm["keywords"]}')
        if comm.get('description'):
            legacy_details.append(f'<strong>描述:</strong> {comm["description"]}')
        
        if legacy_details:
            html_parts.append(f'<div class="detail-section legacy-info">')
            html_parts.append(f'<h5>📝 补充信息</h5>')
            for detail in legacy_details:
                html_parts.append(f'<p>{detail}</p>')
            html_parts.append('</div>')
        
        html_parts.append('</div>')  # community-details
        html_parts.append('</div>')  # root-community-item
    
    html_parts.append('</div>')  # root-communities-detail
    
    # 添加CSS样式
    html_parts.append('''
    <style>
    .root-community-item {
        margin-bottom: 32px;
        padding: 24px;
        background: #fafbfc;
        border: 1px solid #e8ebef;
        border-radius: 8px;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
    }
    
    .root-community-item h4 {
        color: #1a1a1a;
        margin-bottom: 12px;
        font-size: 18px;
        font-weight: 600;
        border-bottom: 2px solid #e8ebef;
        padding-bottom: 8px;
    }
    
    .community-metrics-text {
        font-size: 14px;
        color: #666;
        margin-bottom: 16px;
        padding: 8px 12px;
        background: white;
        border-radius: 4px;
        border-left: 4px solid #667eea;
    }
    
    .detail-section {
        margin-bottom: 20px;
        border-left: 3px solid #f0f0f0;
        padding-left: 16px;
    }
    
    .detail-section h5 {
        color: #333;
        font-size: 14px;
        font-weight: 600;
        margin-bottom: 8px;
        display: flex;
        align-items: center;
        gap: 8px;
    }
    
    .summary-text, .explanation-text {
        color: #444;
        line-height: 1.6;
        margin-bottom: 0;
        background: white;
        padding: 12px;
        border-radius: 4px;
        border: 1px solid #f0f0f0;
    }
    
    .findings-list {
        margin: 0;
        padding-left: 20px;
        background: white;
        padding: 12px 12px 12px 32px;
        border-radius: 4px;
        border: 1px solid #f0f0f0;
    }
    
    .findings-list li {
        margin-bottom: 6px;
        color: #444;
        line-height: 1.5;
    }
    
    .content-preview {
        background: white;
        border: 1px solid #f0f0f0;
        border-radius: 4px;
        overflow: hidden;
    }
    
    .preview-text {
        color: #444;
        line-height: 1.6;
        margin: 0;
        padding: 12px;
    }
    
    .full-content-details {
        border-top: 1px solid #f0f0f0;
    }
    
    .expand-button {
        background: #f8f9fa;
        color: #667eea;
        padding: 8px 12px;
        cursor: pointer;
        font-weight: 500;
        font-size: 13px;
        border: none;
        outline: none;
    }
    
    .expand-button:hover {
        background: #e9ecef;
        color: #5a6fd8;
    }
    
    .full-content-markdown {
        color: #444;
        line-height: 1.6;
        padding: 16px;
        max-height: 400px;
        overflow-y: auto;
        font-size: 13px;
        background: #fdfdfd;
    }
    
    /* Markdown渲染内容样式 */
    .full-content-markdown h1 {
        font-size: 18px;
        font-weight: 600;
        color: #2d3748;
        margin: 16px 0 12px 0;
        border-bottom: 2px solid #667eea;
        padding-bottom: 6px;
    }
    
    .full-content-markdown h2 {
        font-size: 16px;
        font-weight: 600;
        color: #4a5568;
        margin: 14px 0 10px 0;
        border-bottom: 1px solid #e2e8f0;
        padding-bottom: 4px;
    }
    
    .full-content-markdown h3 {
        font-size: 14px;
        font-weight: 600;
        color: #718096;
        margin: 12px 0 8px 0;
    }
    
    .full-content-markdown p {
        margin: 8px 0;
        text-align: justify;
    }
    
    .full-content-markdown ul, .full-content-markdown ol {
        margin: 8px 0;
        padding-left: 20px;
    }
    
    .full-content-markdown li {
        margin: 4px 0;
        line-height: 1.5;
    }
    
    .full-content-markdown strong {
        font-weight: 600;
        color: #2d3748;
    }
    
    .full-content-markdown em {
        font-style: italic;
        color: #718096;
    }
    
    .full-content-markdown blockquote {
        border-left: 3px solid #667eea;
        padding-left: 12px;
        margin: 12px 0;
        color: #718096;
        background: #f7fafc;
        padding: 8px 12px;
    }
    
    .legacy-info {
        opacity: 0.8;
        font-size: 13px;
    }
    
    .legacy-info h5 {
        color: #888;
    }
    </style>''')
    
    return ''.join(html_parts)


def _generate_entity_list(entities: list) -> str:
    """生成按类型分组的实体清单HTML."""
    if not entities:
        return '<div class="empty-state">暂无实体数据</div>'
    
    # 按类型分组实体
    entity_groups = {}
    for entity in entities:
        entity_type = entity.get('type', '未知类型')
        if entity_type not in entity_groups:
            entity_groups[entity_type] = []
        entity_groups[entity_type].append(entity)
    
    # 按实体数量从多到少排序,未知类型放在最后
    sorted_types = sorted(entity_groups.keys(), key=lambda x: (x == '未知类型', -len(entity_groups[x]), x))
    
    html_parts = []
    html_parts.append('<div class="entity-groups" style="font-family: monospace; white-space: pre-wrap; background: #f9f9f9; padding: 12px;">')
    
    # 添加总体统计
    total_entities = len(entities)
    total_types = len(entity_groups)
    html_parts.append(f'<div class="entity-summary" style="margin-bottom: 16px; font-weight: bold; color: #333;">')
    html_parts.append(f'📊 实体总览: {total_entities} 个实体, {total_types} 种类型')
    html_parts.append('</div>')
    
    # 为每个类型生成分组,总体控制在前50个实体
    max_entities_per_type = 15
    remaining_quota = 50
    
    for entity_type in sorted_types:
        if remaining_quota <= 0:
            # 统计剩余未显示的类型
            remaining_types = len(sorted_types) - sorted_types.index(entity_type)
            if remaining_types > 0:
                html_parts.append(f'<div class="entity-summary" style="margin-top: 12px; font-style: italic; color: #888;">')
                html_parts.append(f'... 还有 {remaining_types} 个类型未显示（已达到50个实体显示限制）')
                html_parts.append('</div>')
            break
        
        entities_in_type = entity_groups[entity_type]
        
        # 计算当前类型可显示的数量
        current_type_limit = min(max_entities_per_type, remaining_quota, len(entities_in_type))
        displayed_entities = entities_in_type[:current_type_limit]
        remaining_quota -= len(displayed_entities)
        
        # 类型标题,显示实体数量
        type_icon = "❓" if entity_type == "未知类型" else "🏷️"
        html_parts.append(f'<div class="entity-type-group" style="margin-bottom: 20px;">')
        html_parts.append(f'<div class="entity-type-header" style="font-weight: bold; color: #2E8B57; margin-bottom: 8px; border-bottom: 1px solid #ddd; padding-bottom: 4px;">')
        html_parts.append(f'{type_icon} {entity_type} ({len(entities_in_type)} 个)')
        html_parts.append('</div>')
        
        for i, entity in enumerate(displayed_entities, 1):
            name = entity.get('title', f'实体 {i}')
            # 如果实体名称太长,进行截断
            if len(name) > 50:
                name = name[:47] + "..."
            
            # 获取 degree 和 frequency 信息
            degree = entity.get('degree', 'N/A')
            frequency = entity.get('frequency', 'N/A')
            
            # 格式化度数和频率显示
            metrics_info = f"度数: {degree}, 频率: {frequency}"
            
            # 获取描述信息
            description = entity.get('description', '')
            
            # 第一行：实体名称 + 度数和频率
            html_parts.append(f'<div class="entity-item" style="margin-left: 16px; margin-bottom: 6px; color: #444;">')
            html_parts.append(f'<div class="entity-main-line" style="margin-bottom: 2px;">')
            html_parts.append(f'{i:2d}. <strong>{name}</strong> <span style="color: #888; font-size: 12px;">({metrics_info})</span>')
            html_parts.append('</div>')
            
            # 第二行：描述信息（如果有的话）
            if description and description.strip():
                # 截取描述的前80个字符
                desc_text = description[:80] + "..." if len(description) > 80 else description
                html_parts.append(f'<div class="entity-desc-line" style="margin-left: 20px; color: #666; font-size: 12px; line-height: 1.3; font-style: italic;">')
                html_parts.append(f'{desc_text}')
                html_parts.append('</div>')
            
            html_parts.append('</div>')  # entity-item
        
        # 如果该类型实体数量超过显示限制,显示省略信息
        if len(entities_in_type) > current_type_limit:
            remaining_count = len(entities_in_type) - current_type_limit
            html_parts.append(f'<div class="entity-item" style="margin-left: 16px; color: #888; font-style: italic;">')
            html_parts.append(f'... 还有 {remaining_count} 个 {entity_type} 实体')
            html_parts.append('</div>')
        
        html_parts.append('</div>')  # entity-type-group
    
    html_parts.append('</div>')  # entity-groups
    
    return ''.join(html_parts)



def _generate_relationship_graph_overview(entities: list, relationships: list, 
                                        output_dir: str = None, project_name: str = "项目", config: GraphRagConfig = None) -> str:
    """生成关系图谱概览HTML - 使用专业的D3.js图片生成."""
    
    if not relationships:
        return '<div class="empty-state">暂无关系图谱数据</div>'
    
    try:
        # 导入重构后的知识图谱生成器
        from graph.generators import KnowledgeGraphGenerator
        from graph.config import GraphConfig
        
        # 创建图谱配置
        graph_config = GraphConfig()
        graph_config.enable_smart_filtering = True
        graph_config.max_isolated_nodes = 0  # 不允许孤立节点
        graph_config.min_connectivity_threshold = 0.05  # 进一步降低连通性阈值
        
        # 创建图谱生成器
        generator = KnowledgeGraphGenerator(output_dir=output_dir, config=graph_config)
        
        # 生成知识图谱图片
        # 使用项目目录名作为文件前缀
        project_dir_name = os.path.basename(config.root_dir) if config and hasattr(config, 'root_dir') else "project"
        image_path = generator.generate_for_report(
            relationships=relationships,
            entities=entities,
            project_name=project_name,
            report_output_dir=output_dir,
            project_dir=project_dir_name
        )
        
        html_parts = []
        
        if image_path and os.path.exists(os.path.join(output_dir or '', image_path)):
            # 成功生成图片
            stats = generator.get_graph_stats(relationships, entities)
            
            # 获取实际生成的知识图谱统计数据
            raw_relationships = stats.get("raw_relationships", len(relationships))
            actual_node_count = stats.get("node_count", 0)  # 实际生成的节点数
            actual_link_count = stats.get("link_count", 0)  # 实际生成的连接数
            
            # 添加图谱说明 - 使用实际统计数据
            html_parts.append(f'<p>本次分析识别出 <strong>{raw_relationships}</strong> 个关系连接,')
            html_parts.append(f'从中提取了权重最高的 <strong>{actual_node_count}</strong> 个核心实体节点,')
            html_parts.append(f'形成了包含 <strong>{actual_link_count}</strong> 条重要关系的知识网络图谱。</p>')
            
            # 添加图片
            html_parts.append('<div class="knowledge-graph-container">')
            # 直接使用config.root_dir的目录名作为项目存储名称
            project_dir_name = os.path.basename(config.root_dir) if config and hasattr(config, 'root_dir') else "项目"
            # 使用JavaScript动态添加时间戳避免缓存
            html_parts.append(f'<img id="knowledge-graph-img" src="static/{os.path.basename(image_path)}?projectName={project_dir_name}" alt="知识图谱" class="knowledge-graph-image" />')
            html_parts.append('</div>')
            
            # 添加JavaScript来动态添加时间戳
            html_parts.append('''
            <script>
            // 动态为知识图谱图片添加时间戳避免缓存
            (function() {
                const img = document.getElementById('knowledge-graph-img');
                if (img) {
                    const originalSrc = img.src;
                    const separator = originalSrc.includes('?') ? '&' : '?';
                    img.src = originalSrc + separator + 't=' + Date.now();
                }
            })();
            </script>''')
            
            # 图片说明
            html_parts.append('<p class="diagram-caption">图2: 知识图谱概览 - 基于D3.js力导向布局的专业可视化</p>')
            
            # 添加CSS样式
            html_parts.append('''
            <style>
            .knowledge-graph-container {
                text-align: center;
                margin: 24px 0;
                padding: 0;
                background: transparent;
            }
            
            .knowledge-graph-image {
                max-width: 100%;
                height: auto;
            }
            </style>''')
            
        else:
            # 图片生成失败,使用简化的文字描述
            html_parts.append('<div class="graph-fallback">')
            html_parts.append(f'<p>知识图谱包含 {len(relationships)} 个关系连接,')
            
            # 统计节点数
            all_nodes = set()
            for rel in relationships:
                if rel.get('source'):
                    all_nodes.add(rel['source'])
                if rel.get('target'):
                    all_nodes.add(rel['target'])
            
            html_parts.append(f'涉及 {len(all_nodes)} 个实体节点。</p>')
            html_parts.append('<p><em>注：图谱图片生成功能需要Node.js环境支持。</em></p>')
            html_parts.append('</div>')
        
        return ''.join(html_parts)
        
    except ImportError:
        return f'<div class="empty-state">知识图谱生成功能不可用,包含 {len(relationships)} 个关系数据</div>'
    
    except Exception as e:
        return f'<div class="empty-state">知识图谱生成失败: {str(e)}</div>'



def _build_knowledge_graph_mermaid_data(top_nodes: list, relationships: list) -> str:
    """构建知识图谱的Mermaid代码."""
    if not top_nodes:
        return "graph TD\n    A[无数据]"
    
    mermaid_lines = ["graph TD"]
    
    # 添加样式定义 - 知识图谱专用样式
    mermaid_lines.append("    %% 知识图谱样式定义")
    mermaid_lines.append("    classDef coreEntity fill:#FF6B6B,stroke:#d63031,stroke-width:3px,color:#fff,font-weight:bold")
    mermaid_lines.append("    classDef highWeightEntity fill:#4ECDC4,stroke:#2a9d8d,stroke-width:2px,color:#fff,font-weight:bold")
    mermaid_lines.append("    classDef mediumWeightEntity fill:#FFE66D,stroke:#f39c12,stroke-width:2px,color:#333")
    mermaid_lines.append("    classDef lowWeightEntity fill:#95E1D3,stroke:#00b894,stroke-width:1px,color:#333")
    mermaid_lines.append("    classDef relationshipEdge stroke:#FF6B6B,stroke-width:2px")
    
    # 创建节点映射
    node_map = {}
    for i, (node_name, weight) in enumerate(top_nodes):
        node_id = f"N{i}"
        node_map[node_name] = node_id
        
        # 根据权重确定节点样式
        if weight >= 50:
            style_class = "coreEntity"
            icon = "🏢"
        elif weight >= 20:
            style_class = "highWeightEntity"
            icon = "🌟"
        elif weight >= 10:
            style_class = "mediumWeightEntity"
            icon = "✨"
        else:
            style_class = "lowWeightEntity"
            icon = "💫"
        
        # 创建节点（限制名称长度,保持可读性）
        display_name = node_name[:12] + "..." if len(node_name) > 12 else node_name
        mermaid_lines.append(f"    {node_id}[{icon} {display_name}<br/>权重: {weight:.1f}]")
        mermaid_lines.append(f"    class {node_id} {style_class}")
    
    # 创建连接关系（只显示前50个最重要的连接）
    connection_count = 0
    max_connections = 50
    
    # 按权重排序关系
    sorted_relationships = sorted(relationships, key=lambda x: x.get('weight', 0), reverse=True)
    
    for rel in sorted_relationships:
        if connection_count >= max_connections:
            break
            
        source = rel.get('source', '')
        target = rel.get('target', '')
        rel_type = rel.get('type', '关联')
        weight = rel.get('weight', 0.0)
        
        if source in node_map and target in node_map:
            source_id = node_map[source]
            target_id = node_map[target]
            
            # 简化关系类型显示
            if len(rel_type) > 8:
                rel_type = rel_type[:6] + "..."
            
            # 根据权重调整连接线样式
            if weight >= 50:
                edge_style = ":::relationshipEdge"
            else:
                edge_style = ""
            
            mermaid_lines.append(f"    {source_id} -->|{rel_type}| {target_id}{edge_style}")
            connection_count += 1
    
    return "\n".join(mermaid_lines)
