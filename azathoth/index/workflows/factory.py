"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块封装了流水线构建和选择功能,为索引引擎提供工作流注册、管理和动态组装能力,支持标准模式、快速模式和增量更新模式.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

from typing import ClassVar

from azathoth.config.enums import IndexingMethod
from azathoth.config.models.graph_rag_config import GraphRagConfig
from azathoth.index.typing.pipeline import Pipeline
from azathoth.index.typing.workflow import WorkflowFunction


class PipelineFactory:
    """
    流水线工厂类,用于工作流管道的创建和管理.
    
    该类提供:
    1. 工作流注册机制,支持自定义工作流的动态注册;
    2. 流水线创建功能,根据配置和索引方法自动组装工作流序列;
    3. 多种索引模式支持,包括标准模式、快速模式和增量更新.
    """

    workflows: ClassVar[dict[str, WorkflowFunction]] = {}

    @classmethod
    def register(cls, name: str, workflow: WorkflowFunction):
        """
        注册自定义工作流函数.
        
        参数:
            name (str): 工作流的唯一标识名称.
            workflow (WorkflowFunction): 工作流函数对象.
        
        返回:
            None
        """
        cls.workflows[name] = workflow

    @classmethod
    def register_all(cls, workflows: dict[str, WorkflowFunction]):
        """
        批量注册工作流函数字典.
        
        参数:
            workflows (dict[str, WorkflowFunction]): 工作流名称到函数的映射字典.
        
        返回:
            None
        """
        for name, workflow in workflows.items():
            cls.register(name, workflow)

    @classmethod
    def create_pipeline(
        cls,
        config: GraphRagConfig,
        method: IndexingMethod = IndexingMethod.Standard,
        is_update_run: bool = False,
    ) -> Pipeline:
        """
        创建流水线生成器.
        
        参数:
            config (GraphRagConfig): 图形RAG配置对象,包含索引相关的所有配置.
            method (IndexingMethod): 索引方法,默认为标准模式.
            is_update_run (bool): 是否为增量更新运行,默认为False.
        
        返回:
            Pipeline: 组装好的流水线对象,包含按序排列的工作流.
        """
        workflows = _get_workflows_list(config, method, is_update_run)
        return Pipeline([(name, cls.workflows[name]) for name in workflows])


def _get_workflows_list(
    config: GraphRagConfig,
    method: IndexingMethod = IndexingMethod.Standard,
    is_update_run: bool = False,
) -> list[str]:
    """
    返回索引流水线的工作流列表.
    
    根据配置、索引方法和运行模式,动态组装最适合的工作流序列.
    
    参数:
        config (GraphRagConfig): 图形RAG配置对象.
        method (IndexingMethod): 索引方法(标准/快速).
        is_update_run (bool): 是否为增量更新运行.
    
    返回:
        list[str]: 工作流名称的有序列表.
    """
    # 增量更新工作流定义
    update_workflows = [
        "更新最终文档",          # update_final_documents - 更新最终文档
        "更新实体关系",          # update_entities_relationships - 更新实体和关系
        "更新文本单元",          # update_text_units - 更新文本单元
        "更新协变量",            # update_covariates - 更新协变量
        "更新社区",              # update_communities - 更新社区
        "更新社区报告",          # update_community_reports - 更新社区报告
        "更新文本嵌入",          # update_text_embeddings - 更新文本嵌入
        "更新清理状态",          # update_clean_state - 更新清理状态
        "索引统计",              # index_count - 统计数据收集
    ]
    
    # 如果配置中指定了自定义工作流,直接返回
    if config.workflows:
        return config.workflows

    match method:
        case IndexingMethod.Standard:
            # 标准索引模式工作流
            return [
                "创建基础文本单元",      # create_base_text_units - 创建基础文本单元
                "创建最终文档",          # create_final_documents - 创建最终文档
                "抽取知识图谱",          # extract_graph - 抽取图谱
                "完善知识图谱",          # finalize_graph - 完成图谱构建
                *(["抽取协变量"] if config.extract_claims.enabled else []),  # extract_covariates - 可选的协变量抽取
                "创建社区",              # create_communities - 创建社区
                "创建最终文本单元",      # create_final_text_units - 创建最终文本单元
                "创建社区报告",          # create_community_reports - 创建社区报告
                "生成文本嵌入",          # generate_text_embeddings - 生成文本嵌入
                *(update_workflows if is_update_run else []),  # 增量更新工作流(可选)
                "索引统计",              # index_count - 统计数据收集
                "生成分析报告",          # generate_analysis_report - 生成详细分析报告
            ]
        case IndexingMethod.Fast:
            # 快速索引模式工作流
            return [
                "创建基础文本单元",      # create_base_text_units - 创建基础文本单元
                "创建最终文档",          # create_final_documents - 创建最终文档
                "NLP图谱抽取",           # extract_graph_nlp - NLP快速图谱抽取
                "图谱剪枝",              # prune_graph - 图谱剪枝
                "完善知识图谱",          # finalize_graph - 完成图谱构建
                "创建社区",              # create_communities - 创建社区
                "创建最终文本单元",      # create_final_text_units - 创建最终文本单元
                "创建文本社区报告",      # create_community_reports_text - 创建文本社区报告
                "生成文本嵌入",          # generate_text_embeddings - 生成文本嵌入
                *(update_workflows if is_update_run else []),  # 增量更新工作流(可选)
                "索引统计",              # index_count - 统计数据收集
                "生成分析报告",          # generate_analysis_report - 生成详细分析报告
            ]
