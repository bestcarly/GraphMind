"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于定义系统配置的默认值,包括各种组件的默认配置参数。

作者: yanguangshun AI助手: 柳诗言
最后修改时间: 2025-12-19
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from azathoth.config.embeddings import default_embeddings
from azathoth.config.enums import (
    AsyncType,
    AuthType,
    CacheType,
    ChunkStrategyType,
    InputFileType,
    InputType,
    ModelType,
    NounPhraseExtractorType,
    OutputType,
    ReportingType,
)
from azathoth.index.operations.build_noun_graph.np_extractors.stop_words import (
    EN_STOP_WORDS,
)
from azathoth.vector_stores.factory import VectorStoreType

# 系统默认配置常量
DEFAULT_OUTPUT_BASE_DIR = "output"                    # 默认输出基础目录
DEFAULT_CHAT_MODEL_ID = "default_chat_model"          # 默认聊天模型ID
DEFAULT_CHAT_MODEL_TYPE = ModelType.OpenAIChat        # 默认聊天模型类型
DEFAULT_CHAT_MODEL = "qwen-plus"                      # 默认聊天模型名称
DEFAULT_CHAT_MODEL_AUTH_TYPE = AuthType.APIKey        # 默认聊天模型认证类型
DEFAULT_EMBEDDING_MODEL_ID = "default_embedding_model"  # 默认嵌入模型ID
DEFAULT_EMBEDDING_MODEL_TYPE = ModelType.OpenAIEmbedding  # 默认嵌入模型类型
DEFAULT_EMBEDDING_MODEL = "text-embedding-3-small"    # 默认嵌入模型名称
DEFAULT_EMBEDDING_MODEL_AUTH_TYPE = AuthType.APIKey   # 默认嵌入模型认证类型
DEFAULT_VECTOR_STORE_ID = "default_vector_store"      # 默认向量存储ID

# 编码和认证相关常量
ENCODING_MODEL = "cl100k_base"                        # 编码模型名称


@dataclass
class BasicSearchDefaults:
    """基础搜索的默认值."""

    prompt: None = None                               # 搜索提示词
    k: int = 10                                       # 返回结果数量
    max_context_tokens: int = 12_000                  # 最大上下文令牌数
    chat_model_id: str = DEFAULT_CHAT_MODEL_ID        # 聊天模型ID
    embedding_model_id: str = DEFAULT_EMBEDDING_MODEL_ID  # 嵌入模型ID


@dataclass
class CacheDefaults:
    """缓存的默认值."""

    type = CacheType.file                             # 缓存类型
    base_dir: str = "cache"                           # 缓存基础目录


@dataclass
class ChunksDefaults:
    """文本分块的默认值."""

    size: int = 1200                                  # 分块大小
    overlap: int = 100                                # 重叠大小
    group_by_columns: list[str] = field(default_factory=lambda: ["id"])  # 分组列
    strategy = ChunkStrategyType.tokens               # 分块策略
    encoding_model: str = "cl100k_base"               # 编码模型
    prepend_metadata: bool = False                    # 是否前置元数据
    chunk_size_includes_metadata: bool = False        # 分块大小是否包含元数据


@dataclass
class ClusterGraphDefaults:
    """图聚类的默认值."""

    max_cluster_size: int = 5                        # 最大聚类大小
    use_lcc: bool = True                              # 是否使用最大连通分量
    seed: int = 0xDEADBEEF                            # 随机种子


@dataclass
class CommunityReportDefaults:
    """社区报告的默认值."""

    graph_prompt: None = None                         # 图提示词
    text_prompt: None = None                          # 文本提示词
    max_length: int = 2000                            # 最大长度
    max_input_length: int = 8000                      # 最大输入长度
    strategy: None = None                             # 策略
    model_id: str = DEFAULT_CHAT_MODEL_ID             # 模型ID


@dataclass
class DriftSearchDefaults:
    """漂移搜索的默认值."""

    prompt: None = None                               # 搜索提示词
    reduce_prompt: None = None                        # 归约提示词
    data_max_tokens: int = 12_000                     # 数据最大令牌数
    reduce_max_tokens: None = None                    # 归约最大令牌数
    reduce_temperature: float = 0                     # 归约温度
    reduce_max_completion_tokens: None = None         # 归约最大完成令牌数
    concurrency: int = 32                             # 并发数
    drift_k_followups: int = 20                       # 漂移K后续
    primer_folds: int = 5                             # 引物折叠数
    primer_llm_max_tokens: int = 12_000               # 引物LLM最大令牌数
    n_depth: int = 3                                  # 深度
    local_search_text_unit_prop: float = 0.9          # 本地搜索文本单元比例
    local_search_community_prop: float = 0.1          # 本地搜索社区比例
    local_search_top_k_mapped_entities: int = 10      # 本地搜索前K映射实体
    local_search_top_k_relationships: int = 10        # 本地搜索前K关系
    local_search_max_data_tokens: int = 12_000        # 本地搜索最大数据令牌数
    local_search_temperature: float = 0               # 本地搜索温度
    local_search_top_p: float = 1                     # 本地搜索top_p
    local_search_n: int = 1                           # 本地搜索n
    local_search_llm_max_gen_tokens = None            # 本地搜索LLM最大生成令牌数
    local_search_llm_max_gen_completion_tokens = None # 本地搜索LLM最大生成完成令牌数
    chat_model_id: str = DEFAULT_CHAT_MODEL_ID        # 聊天模型ID
    embedding_model_id: str = DEFAULT_EMBEDDING_MODEL_ID  # 嵌入模型ID


@dataclass
class EmbedGraphDefaults:
    """图嵌入的默认值."""

    enabled: bool = False                             # 是否启用
    dimensions: int = 1536                            # 维度
    num_walks: int = 10                               # 游走次数
    walk_length: int = 40                             # 游走长度
    window_size: int = 2                              # 窗口大小
    iterations: int = 3                               # 迭代次数
    random_seed: int = 597832                         # 随机种子
    use_lcc: bool = True                              # 是否使用最大连通分量


@dataclass
class EmbedTextDefaults:
    """文本嵌入的默认值."""

    model: str = "text-embedding-3-small"             # 模型名称
    batch_size: int = 8                               # 批处理大小,设为8以兼容大多数嵌入模型的限制
    batch_max_tokens: int = 8191                      # 批处理最大令牌数
    model_id: str = DEFAULT_EMBEDDING_MODEL_ID        # 模型ID
    names: list[str] = field(default_factory=lambda: default_embeddings)  # 嵌入名称列表
    strategy: None = None                             # 策略
    vector_store_id: str = DEFAULT_VECTOR_STORE_ID    # 向量存储ID


@dataclass
class ExtractClaimsDefaults:
    """声明提取的默认值."""

    enabled: bool = False                             # 是否启用
    prompt: None = None                               # 提示词
    description: str = (
        "任何可能与信息发现相关的主张或事实。."
    )                                                 # 描述
    max_gleanings: int = 1                            # 最大提取数
    strategy: None = None                             # 策略
    model_id: str = DEFAULT_CHAT_MODEL_ID             # 模型ID


@dataclass
class ExtractGraphDefaults:
    """图提取的默认值."""

    prompt: None = None                               # 提示词
    entity_types: list[str] = field(
        default_factory=lambda: ["organization", "person", "geo", "event"]
    )                                                 # 实体类型列表
    max_gleanings: int = 1                            # 最大提取数
    strategy: None = None                             # 策略
    model_id: str = DEFAULT_CHAT_MODEL_ID             # 模型ID
    enable_entity_deduplication: bool = True         # 启用实体消歧
    deduplication_model_id: None = None               # 消歧模型ID
    deduplication_language: str = "简体中文"          # 消歧语言
    deduplication_num_threads: int = 30                # 消歧并发线程数


@dataclass
class TextAnalyzerDefaults:
    """文本分析器的默认值."""

    extractor_type = NounPhraseExtractorType.RegexEnglish  # 提取器类型
    model_name: str = "en_core_web_md"               # 模型名称
    max_word_length: int = 15                         # 最大词长度
    word_delimiter: str = " "                         # 词分隔符
    include_named_entities: bool = True               # 是否包含命名实体
    exclude_nouns: list[str] = field(default_factory=lambda: EN_STOP_WORDS)  # 排除名词列表
    exclude_entity_tags: list[str] = field(default_factory=lambda: ["DATE"])  # 排除实体标签
    exclude_pos_tags: list[str] = field(
        default_factory=lambda: ["DET", "PRON", "INTJ", "X"]
    )                                                 # 排除词性标签
    noun_phrase_tags: list[str] = field(default_factory=lambda: ["PROPN", "NOUNS"])  # 名词短语标签
    noun_phrase_grammars: dict[str, str] = field(
        default_factory=lambda: {
            "PROPN,PROPN": "PROPN",
            "NOUN,NOUN": "NOUNS",
            "NOUNS,NOUN": "NOUNS",
            "ADJ,ADJ": "ADJ",
            "ADJ,NOUN": "NOUNS",
        }
    )                                                 # 名词短语语法规则


@dataclass
class ExtractGraphNLPDefaults:
    """NLP图提取的默认值."""

    normalize_edge_weights: bool = True               # 是否标准化边权重
    text_analyzer: TextAnalyzerDefaults = field(default_factory=TextAnalyzerDefaults)  # 文本分析器
    concurrent_requests: int = 25                     # 并发请求数


@dataclass
class GlobalSearchDefaults:
    """全局搜索的默认值."""

    map_prompt: None = None                           # 映射提示词
    reduce_prompt: None = None                        # 归约提示词
    knowledge_prompt: None = None                     # 知识提示词
    max_context_tokens: int = 12_000                  # 最大上下文令牌数
    data_max_tokens: int = 12_000                     # 数据最大令牌数
    map_max_length: int = 1000                        # 映射最大长度
    reduce_max_length: int = 2000                     # 归约最大长度
    dynamic_search_threshold: int = 1                 # 动态搜索阈值
    dynamic_search_keep_parent: bool = False          # 动态搜索是否保留父级
    dynamic_search_num_repeats: int = 1               # 动态搜索重复次数
    dynamic_search_use_summary: bool = False          # 动态搜索是否使用摘要
    dynamic_search_max_level: int = 2                 # 动态搜索最大层级
    chat_model_id: str = DEFAULT_CHAT_MODEL_ID        # 聊天模型ID


@dataclass
class InputDefaults:
    """输入的默认值."""

    type = InputType.file                             # 输入类型
    file_type = InputFileType.text                   # 文件类型
    base_dir: str = "input"                           # 基础目录
    encoding: str = "utf-8"                           # 编码
    file_pattern: str = ""                            # 文件模式
    file_filter: None = None                          # 文件过滤器
    text_column: str = "text"                         # 文本列
    title_column: None = None                         # 标题列
    metadata: None = None                             # 元数据


@dataclass
class LanguageModelDefaults:
    """语言模型的默认值."""

    api_key: None = None                              # API密钥
    auth_type = AuthType.APIKey                       # 认证类型
    encoding_model: str = ""                          # 编码模型
    max_tokens: int | None = None                     # 最大令牌数
    temperature: float = 0                            # 温度
    max_completion_tokens: int | None = None          # 最大完成令牌数
    reasoning_effort: str | None = None               # 推理努力程度
    top_p: float = 1                                  # top_p
    n: int = 1                                        # n值
    frequency_penalty: float = 0.0                    # 频率惩罚
    presence_penalty: float = 0.0                     # 存在惩罚
    request_timeout: float = 180.0                    # 请求超时
    api_base: None = None                             # API基础URL
    api_version: None = None                          # API版本
    deployment_name: None = None                      # 部署名称
    organization: None = None                         # 组织
    proxy: None = None                                # 代理
    audience: None = None                             # 受众
    model_supports_json: None = None                  # 模型是否支持JSON
    tokens_per_minute: Literal["auto"] = "auto"       # 每分钟令牌数
    requests_per_minute: Literal["auto"] = "auto"     # 每分钟请求数
    retry_strategy: str = "native"                    # 重试策略
    max_retries: int = 10                             # 最大重试次数
    max_retry_wait: float = 10.0                      # 最大重试等待时间
    concurrent_requests: int = 30                     # 并发请求数
    responses: None = None                            # 响应
    async_mode: AsyncType = AsyncType.AsyncIO         # 异步模式,使用AsyncIO模式提供更好的异步性能


@dataclass
class LocalSearchDefaults:
    """本地搜索的默认值."""

    prompt: None = None                               # 提示词
    text_unit_prop: float = 0.5                       # 文本单元比例
    community_prop: float = 0.15                      # 社区比例
    conversation_history_max_turns: int = 5           # 对话历史最大轮数
    top_k_entities: int = 10                          # 前K实体
    top_k_relationships: int = 10                     # 前K关系
    max_context_tokens: int = 12_000                  # 最大上下文令牌数
    chat_model_id: str = DEFAULT_CHAT_MODEL_ID        # 聊天模型ID
    embedding_model_id: str = DEFAULT_EMBEDDING_MODEL_ID  # 嵌入模型ID


@dataclass
class OutputDefaults:
    """输出的默认值."""

    type = OutputType.file                            # 输出类型
    base_dir: str = DEFAULT_OUTPUT_BASE_DIR           # 基础目录


@dataclass
class PruneGraphDefaults:
    """图剪枝的默认值."""

    min_node_freq: int = 2                            # 最小节点频率
    max_node_freq_std: None = None                    # 最大节点频率标准差
    min_node_degree: int = 1                          # 最小节点度数
    max_node_degree_std: None = None                  # 最大节点度数标准差
    min_edge_weight_pct: float = 40.0                 # 最小边权重百分比
    remove_ego_nodes: bool = True                     # 是否移除自我节点
    lcc_only: bool = False                            # 是否仅使用最大连通分量


@dataclass
class ReportingDefaults:
    """报告的默认值."""

    type = ReportingType.file                         # 报告类型
    base_dir: str = "logs"                            # 基础目录


@dataclass
class SnapshotsDefaults:
    """快照的默认值."""

    embeddings: bool = False                          # 是否保存嵌入向量
    graphml: bool = False                             # 是否保存GraphML
    raw_graph: bool = False                           # 是否保存原始图


@dataclass
class SummarizeDescriptionsDefaults:
    """描述摘要的默认值."""

    prompt: None = None                               # 提示词
    max_length: int = 500                             # 最大长度
    max_input_tokens: int = 4_000                     # 最大输入令牌数
    strategy: None = None                             # 策略
    model_id: str = DEFAULT_CHAT_MODEL_ID             # 模型ID


@dataclass
class UmapDefaults:
    """UMAP的默认值."""

    enabled: bool = False                             # 是否启用


@dataclass
class UpdateIndexOutputDefaults:
    """更新索引输出的默认值."""

    type = OutputType.file                            # 输出类型
    base_dir: str = "update_output"                   # 基础目录


@dataclass
class VectorStoreDefaults:
    """向量存储的默认值."""

    type = VectorStoreType.LanceDB.value              # 向量存储类型
    db_uri: str = str(Path(DEFAULT_OUTPUT_BASE_DIR) / "lancedb")  # 数据库URI
    container_name: str = "default"                   # 容器名称
    overwrite: bool = True                            # 是否覆盖
    url: None = None                                  # URL
    api_key: None = None                              # API密钥
    audience: None = None                             # 受众
    database_name: None = None                        # 数据库名称


@dataclass
class GraphRagConfigDefaults:
    """Azathoth的默认值."""

    root_dir: str = ""                                # 根目录
    models: dict = field(default_factory=dict)        # 模型配置
    reporting: ReportingDefaults = field(default_factory=ReportingDefaults)  # 报告配置
    output: OutputDefaults = field(default_factory=OutputDefaults)  # 输出配置
    outputs: None = None                              # 输出配置
    update_index_output: UpdateIndexOutputDefaults = field(
        default_factory=UpdateIndexOutputDefaults
    )                                                 # 更新索引输出配置
    cache: CacheDefaults = field(default_factory=CacheDefaults)  # 缓存配置
    input: InputDefaults = field(default_factory=InputDefaults)  # 输入配置
    embed_graph: EmbedGraphDefaults = field(default_factory=EmbedGraphDefaults)  # 图嵌入配置
    embed_text: EmbedTextDefaults = field(default_factory=EmbedTextDefaults)  # 文本嵌入配置
    chunks: ChunksDefaults = field(default_factory=ChunksDefaults)  # 分块配置
    snapshots: SnapshotsDefaults = field(default_factory=SnapshotsDefaults)  # 快照配置
    extract_graph: ExtractGraphDefaults = field(default_factory=ExtractGraphDefaults)  # 图提取配置
    extract_graph_nlp: ExtractGraphNLPDefaults = field(
        default_factory=ExtractGraphNLPDefaults
    )                                                 # NLP图提取配置
    summarize_descriptions: SummarizeDescriptionsDefaults = field(
        default_factory=SummarizeDescriptionsDefaults
    )                                                 # 描述摘要配置
    community_reports: CommunityReportDefaults = field(
        default_factory=CommunityReportDefaults
    )                                                 # 社区报告配置
    extract_claims: ExtractClaimsDefaults = field(default_factory=ExtractClaimsDefaults)  # 声明提取配置
    prune_graph: PruneGraphDefaults = field(default_factory=PruneGraphDefaults)  # 图剪枝配置
    cluster_graph: ClusterGraphDefaults = field(default_factory=ClusterGraphDefaults)  # 图聚类配置
    umap: UmapDefaults = field(default_factory=UmapDefaults)  # UMAP配置
    local_search: LocalSearchDefaults = field(default_factory=LocalSearchDefaults)  # 本地搜索配置
    global_search: GlobalSearchDefaults = field(default_factory=GlobalSearchDefaults)  # 全局搜索配置
    drift_search: DriftSearchDefaults = field(default_factory=DriftSearchDefaults)  # 漂移搜索配置
    basic_search: BasicSearchDefaults = field(default_factory=BasicSearchDefaults)  # 基础搜索配置
    vector_store: dict[str, VectorStoreDefaults] = field(
        default_factory=lambda: {DEFAULT_VECTOR_STORE_ID: VectorStoreDefaults()}
    )                                                 # 向量存储配置
    workflows: None = None                            # 工作流配置


# 全局默认配置实例
language_model_defaults = LanguageModelDefaults()     # 语言模型默认配置实例
vector_store_defaults = VectorStoreDefaults()         # 向量存储默认配置实例
azathoth_config_defaults = GraphRagConfigDefaults()   # Azathoth默认配置实例
