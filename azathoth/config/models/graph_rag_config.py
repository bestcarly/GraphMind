"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块定义了Azathoth系统的核心配置类,包含所有子模块的配置参数和验证逻辑。

作者: yanguangshun AI助手: 柳诗言
最后修改时间: 2025-09-07
"""



from dataclasses import asdict
from pathlib import Path

from devtools import pformat
from pydantic import BaseModel, Field, model_validator

import azathoth.config.defaults as defs
from azathoth.config.defaults import azathoth_config_defaults
from azathoth.config.errors import LanguageModelConfigMissingError
from azathoth.config.models.basic_search_config import BasicSearchConfig
from azathoth.config.models.cache_config import CacheConfig
from azathoth.config.models.chunking_config import ChunkingConfig
from azathoth.config.models.cluster_graph_config import ClusterGraphConfig
from azathoth.config.models.community_reports_config import CommunityReportsConfig
from azathoth.config.models.drift_search_config import DRIFTSearchConfig
from azathoth.config.models.embed_graph_config import EmbedGraphConfig
from azathoth.config.models.extract_claims_config import ClaimExtractionConfig
from azathoth.config.models.extract_graph_config import ExtractGraphConfig
from azathoth.config.models.extract_graph_nlp_config import ExtractGraphNLPConfig
from azathoth.config.models.global_search_config import GlobalSearchConfig
from azathoth.config.models.input_config import InputConfig
from azathoth.config.models.language_model_config import LanguageModelConfig
from azathoth.config.models.local_search_config import LocalSearchConfig
from azathoth.config.models.output_config import OutputConfig
from azathoth.config.models.prune_graph_config import PruneGraphConfig
from azathoth.config.models.reporting_config import ReportingConfig
from azathoth.config.models.snapshots_config import SnapshotsConfig
from azathoth.config.models.summarize_descriptions_config import (
    SummarizeDescriptionsConfig,
)
from azathoth.config.models.text_embedding_config import TextEmbeddingConfig
from azathoth.config.models.umap_config import UmapConfig
from azathoth.config.models.vector_store_config import VectorStoreConfig
from azathoth.vector_stores.factory import VectorStoreType


class GraphRagConfig(BaseModel):
    """
    Azathoth系统的主配置类,包含所有子模块的配置参数.
    
    该类负责:
    - 整合所有子模块的配置
    - 提供配置验证逻辑
    - 管理模型和向量存储的配置
    - 处理路径和目录的验证
    """

    def __repr__(self) -> str:
        """获取配置的字符串表示."""
        return pformat(self, highlight=False)

    def __str__(self):
        """获取配置的JSON字符串表示."""
        return self.model_dump_json(indent=4)

    root_dir: str = Field(
        description="配置的根目录路径.",
        default=azathoth_config_defaults.root_dir,
    )

    def _validate_root_dir(self) -> None:
        """
        验证根目录配置.
        
        确保根目录存在且有效,如果为空则使用当前工作目录.
        """
        if self.root_dir.strip() == "":
            self.root_dir = str(Path.cwd())

        root_dir = Path(self.root_dir).resolve()
        if not root_dir.is_dir():
            msg = f"无效的根目录: {self.root_dir} 不是一个目录."
            raise FileNotFoundError(msg)
        self.root_dir = str(root_dir)

    models: dict[str, LanguageModelConfig] = Field(
        description="可用的语言模型配置.",
        default=azathoth_config_defaults.models,
    )

    def _validate_models(self) -> None:
        """
        验证模型配置.
        
        确保默认的聊天模型和嵌入模型都已定义.
        其他模型也可以定义,但默认模型是必需的,
        因为代码中的某些地方会回退到默认模型配置.
        
        TODO: 不要在代码的其他地方回退到默认模型.
        强制代码指定要使用的模型,并允许模型配置使用任何名称.
        """
        if defs.DEFAULT_CHAT_MODEL_ID not in self.models:
            raise LanguageModelConfigMissingError(defs.DEFAULT_CHAT_MODEL_ID)
        if defs.DEFAULT_EMBEDDING_MODEL_ID not in self.models:
            raise LanguageModelConfigMissingError(defs.DEFAULT_EMBEDDING_MODEL_ID)

    input: InputConfig = Field(
        description="输入配置.", default=InputConfig()
    )
    """输入配置."""

    def _validate_input_pattern(self) -> None:
        """
        根据指定的文件类型验证输入文件模式.
        
        如果文件模式为空,则根据文件类型设置默认模式.
        """
        if len(self.input.file_pattern) == 0:
            if self.input.file_type == defs.InputFileType.text:
                self.input.file_pattern = ".*\\.txt$"
            else:
                self.input.file_pattern = f".*\\.{self.input.file_type.value}$"

    chunks: ChunkingConfig = Field(
        description="要使用的文本分块配置.",
        default=ChunkingConfig(),
    )
    """文本分块配置."""

    output: OutputConfig = Field(
        description="输出配置.",
        default=OutputConfig(),
    )
    """输出配置."""

    def _validate_output_base_dir(self) -> None:
        """
        验证输出基础目录.
        
        对于文件输出类型,必须指定基础目录.
        """
        if self.output.type == defs.OutputType.file:
            if self.output.base_dir.strip() == "":
                msg = "文件输出需要指定输出基础目录. 请重新运行 `azathoth init` 并设置输出配置."
                raise ValueError(msg)
            self.output.base_dir = str(
                (Path(self.root_dir) / self.output.base_dir).resolve()
            )

    outputs: dict[str, OutputConfig] | None = Field(
        description="用于多索引查询的输出配置列表.",
        default=azathoth_config_defaults.outputs,
    )

    def _validate_multi_output_base_dirs(self) -> None:
        """
        验证多输出配置的基础目录.
        
        确保所有文件输出类型都指定了有效的基础目录.
        """
        if self.outputs:
            for output in self.outputs.values():
                if output.type == defs.OutputType.file:
                    if output.base_dir.strip() == "":
                        msg = "文件输出需要指定输出基础目录. 请重新运行 `azathoth init` 并设置输出配置."
                        raise ValueError(msg)
                    output.base_dir = str(
                        (Path(self.root_dir) / output.base_dir).resolve()
                    )

    update_index_output: OutputConfig = Field(
        description="更新索引的输出配置.",
        default=OutputConfig(
            type=azathoth_config_defaults.update_index_output.type,
            base_dir=azathoth_config_defaults.update_index_output.base_dir,
        ),
    )
    """更新索引的输出配置."""

    def _validate_update_index_output_base_dir(self) -> None:
        """
        验证更新索引输出基础目录.
        
        确保更新索引的文件输出指定了有效的基础目录.
        """
        if self.update_index_output.type == defs.OutputType.file:
            if self.update_index_output.base_dir.strip() == "":
                msg = "更新索引输出需要指定基础目录. 请重新运行 `azathoth init` 并设置更新索引输出配置."
                raise ValueError(msg)
            self.update_index_output.base_dir = str(
                (Path(self.root_dir) / self.update_index_output.base_dir).resolve()
            )

    cache: CacheConfig = Field(
        description="缓存配置.", default=CacheConfig()
    )
    """缓存配置."""

    reporting: ReportingConfig = Field(
        description="报告配置.", default=ReportingConfig()
    )
    """报告配置."""

    def _validate_reporting_base_dir(self) -> None:
        """
        验证报告基础目录.
        
        对于文件报告类型,必须指定基础目录.
        """
        if self.reporting.type == defs.ReportingType.file:
            if self.reporting.base_dir.strip() == "":
                msg = "文件报告需要指定报告基础目录. 请重新运行 `azathoth init` 并设置报告配置."
                raise ValueError(msg)
            self.reporting.base_dir = str(
                (Path(self.root_dir) / self.reporting.base_dir).resolve()
            )

    vector_store: dict[str, VectorStoreConfig] = Field(
        description="向量存储配置.",
        default_factory=lambda: {
            k: VectorStoreConfig(**asdict(v))
            for k, v in azathoth_config_defaults.vector_store.items()
        },
    )
    """向量存储配置."""

    workflows: list[str] | None = Field(
        description="要运行的工作流列表,按执行顺序排列. 这会覆盖任何内置的工作流方法.",
        default=azathoth_config_defaults.workflows,
    )
    """要运行的工作流列表."""

    embed_text: TextEmbeddingConfig = Field(
        description="文本嵌入配置.",
        default=TextEmbeddingConfig(),
    )
    """文本嵌入配置."""

    extract_graph: ExtractGraphConfig = Field(
        description="要使用的实体提取配置.",
        default=ExtractGraphConfig(),
    )
    """实体提取配置."""

    summarize_descriptions: SummarizeDescriptionsConfig = Field(
        description="要使用的描述摘要配置.",
        default=SummarizeDescriptionsConfig(),
    )
    """描述摘要配置."""

    extract_graph_nlp: ExtractGraphNLPConfig = Field(
        description="要使用的基于NLP的图提取配置.",
        default=ExtractGraphNLPConfig(),
    )
    """基于NLP的图提取配置."""

    prune_graph: PruneGraphConfig = Field(
        description="要使用的图剪枝配置.",
        default=PruneGraphConfig(),
    )
    """图剪枝配置."""

    cluster_graph: ClusterGraphConfig = Field(
        description="要使用的图聚类配置.",
        default=ClusterGraphConfig(),
    )
    """图聚类配置."""

    extract_claims: ClaimExtractionConfig = Field(
        description="要使用的主张提取配置.",
        default=ClaimExtractionConfig(
            enabled=azathoth_config_defaults.extract_claims.enabled,
        ),
    )
    """主张提取配置."""

    community_reports: CommunityReportsConfig = Field(
        description="要使用的社区报告配置.",
        default=CommunityReportsConfig(),
    )
    """社区报告配置."""

    embed_graph: EmbedGraphConfig = Field(
        description="图嵌入配置.",
        default=EmbedGraphConfig(),
    )
    """图嵌入配置."""

    umap: UmapConfig = Field(
        description="要使用的UMAP配置.", default=UmapConfig()
    )
    """UMAP配置."""

    snapshots: SnapshotsConfig = Field(
        description="要使用的快照配置.",
        default=SnapshotsConfig(),
    )
    """快照配置."""

    local_search: LocalSearchConfig = Field(
        description="本地搜索配置.", default=LocalSearchConfig()
    )
    """本地搜索配置."""

    global_search: GlobalSearchConfig = Field(
        description="全局搜索配置.", default=GlobalSearchConfig()
    )
    """全局搜索配置."""

    drift_search: DRIFTSearchConfig = Field(
        description="漂移搜索配置.", default=DRIFTSearchConfig()
    )
    """漂移搜索配置."""

    basic_search: BasicSearchConfig = Field(
        description="基础搜索配置.", default=BasicSearchConfig()
    )
    """基础搜索配置."""

    def _validate_vector_store_db_uri(self) -> None:
        """
        验证向量存储配置.
        
        确保LanceDB类型的向量存储指定了有效的数据库URI.
        """
        for store in self.vector_store.values():
            if store.type == VectorStoreType.LanceDB:
                if not store.db_uri or store.db_uri.strip == "":
                    msg = "LanceDB需要指定向量存储URI. 请重新运行 `azathoth init` 并设置向量存储配置."
                    raise ValueError(msg)
                store.db_uri = str((Path(self.root_dir) / store.db_uri).resolve())

    def get_language_model_config(self, model_id: str) -> LanguageModelConfig:
        """
        根据ID获取模型配置.

        Parameters
        ----------
        model_id : str
            要获取的模型ID. 应该匹配models列表中的ID.

        Returns
        -------
        LanguageModelConfig
            如果找到则返回模型配置.

        Raises
        ------
        ValueError
            如果在配置中找不到模型ID.
        """
        if model_id not in self.models:
            err_msg = f"在配置中找不到模型ID {model_id}. 请重新运行 `azathoth init` 并设置模型配置."
            raise ValueError(err_msg)

        return self.models[model_id]

    def get_vector_store_config(self, vector_store_id: str) -> VectorStoreConfig:
        """
        根据ID获取向量存储配置.

        Parameters
        ----------
        vector_store_id : str
            要获取的向量存储ID. 应该匹配vector_store列表中的ID.

        Returns
        -------
        VectorStoreConfig
            如果找到则返回向量存储配置.

        Raises
        ------
        ValueError
            如果在配置中找不到向量存储ID.
        """
        if vector_store_id not in self.vector_store:
            err_msg = f"在配置中找不到向量存储ID {vector_store_id}. 请重新运行 `azathoth init` 并设置向量存储配置."
            raise ValueError(err_msg)

        return self.vector_store[vector_store_id]

    @model_validator(mode="after")
    def _validate_model(self):
        """
        验证模型配置.
        
        执行所有配置验证方法,确保配置的完整性和正确性.
        """
        self._validate_root_dir()
        self._validate_models()
        self._validate_input_pattern()
        self._validate_reporting_base_dir()
        self._validate_output_base_dir()
        self._validate_multi_output_base_dirs()
        self._validate_update_index_output_base_dir()
        self._validate_vector_store_db_uri()
        return self
