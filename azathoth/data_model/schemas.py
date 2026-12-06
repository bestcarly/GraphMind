

"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块定义了数据框架的通用字段名称常量,为Azathoth知识图谱系统提供标准化的列名定义和数据模型输出格式规范.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

# 基础通用字段名常量
ID = "id"  # 唯一标识符字段名
SHORT_ID = "human_readable_id"  # 人类可读短ID字段名
TITLE = "title"  # 标题字段名
DESCRIPTION = "description"  # 描述字段名

TYPE = "type"  # 类型字段名

# 节点表模式定义,预处理后
NODE_DEGREE = "degree"  # 节点度数字段名
NODE_FREQUENCY = "frequency"  # 节点频次字段名
NODE_DETAILS = "node_details"  # 节点详细信息字段名
NODE_X = "x"  # 节点X坐标字段名
NODE_Y = "y"  # 节点Y坐标字段名

# 边表模式定义,预处理后
EDGE_SOURCE = "source"  # 边的源节点字段名
EDGE_TARGET = "target"  # 边的目标节点字段名
EDGE_DEGREE = "combined_degree"  # 边的组合度数字段名
EDGE_DETAILS = "edge_details"  # 边详细信息字段名
EDGE_WEIGHT = "weight"  # 边权重字段名

# 声明表模式定义,预处理后
CLAIM_SUBJECT = "subject_id"  # 声明主体ID字段名
CLAIM_STATUS = "status"  # 声明状态字段名
CLAIM_DETAILS = "claim_details"  # 声明详细信息字段名

# 社区层次结构表模式定义
SUB_COMMUNITY = "sub_community"  # 子社区字段名

# 社区上下文表模式定义
ALL_CONTEXT = "all_context"  # 全部上下文字段名
CONTEXT_STRING = "context_string"  # 上下文字符串字段名
CONTEXT_SIZE = "context_size"  # 上下文大小字段名
CONTEXT_EXCEED_FLAG = "context_exceed_limit"  # 上下文超限标志字段名

# 社区报告表模式定义
COMMUNITY_ID = "community"  # 社区ID字段名
COMMUNITY_LEVEL = "level"  # 社区层级字段名
COMMUNITY_PARENT = "parent"  # 父社区字段名
COMMUNITY_CHILDREN = "children"  # 子社区列表字段名
TITLE = "title"  # 标题字段名(重复定义,与基础字段一致)
SUMMARY = "summary"  # 摘要字段名
FINDINGS = "findings"  # 发现字段名
RATING = "rank"  # 评级字段名
EXPLANATION = "rating_explanation"  # 评级说明字段名
FULL_CONTENT = "full_content"  # 完整内容字段名
FULL_CONTENT_JSON = "full_content_json"  # 完整内容JSON字段名

# 关联ID字段名定义
ENTITY_IDS = "entity_ids"  # 实体ID列表字段名
RELATIONSHIP_IDS = "relationship_ids"  # 关系ID列表字段名
TEXT_UNIT_IDS = "text_unit_ids"  # 文本单元ID列表字段名
COVARIATE_IDS = "covariate_ids"  # 协变量ID列表字段名
DOCUMENT_IDS = "document_ids"  # 文档ID列表字段名

# 时间和大小字段名定义
PERIOD = "period"  # 时期字段名
SIZE = "size"  # 大小字段名

# 文本单元字段名定义
ENTITY_DEGREE = "entity_degree"  # 实体度数字段名
ALL_DETAILS = "all_details"  # 全部详细信息字段名
TEXT = "text"  # 文本内容字段名
N_TOKENS = "n_tokens"  # 令牌数量字段名

# 元数据字段名定义
CREATION_DATE = "creation_date"  # 创建日期字段名
METADATA = "metadata"  # 元数据字段名

# 以下列表定义了数据模型Parquet输出文件的最终列内容和排序

# 实体表最终列定义
ENTITIES_FINAL_COLUMNS = [
    ID,
    SHORT_ID,
    TITLE,
    TYPE,
    DESCRIPTION,
    TEXT_UNIT_IDS,
    NODE_FREQUENCY,
    NODE_DEGREE,
    NODE_X,
    NODE_Y,
]

# 关系表最终列定义
RELATIONSHIPS_FINAL_COLUMNS = [
    ID,
    SHORT_ID,
    EDGE_SOURCE,
    EDGE_TARGET,
    DESCRIPTION,
    EDGE_WEIGHT,
    EDGE_DEGREE,
    TEXT_UNIT_IDS,
]

# 社区表最终列定义
COMMUNITIES_FINAL_COLUMNS = [
    ID,
    SHORT_ID,
    COMMUNITY_ID,
    COMMUNITY_LEVEL,
    COMMUNITY_PARENT,
    COMMUNITY_CHILDREN,
    TITLE,
    ENTITY_IDS,
    RELATIONSHIP_IDS,
    TEXT_UNIT_IDS,
    PERIOD,
    SIZE,
]

# 社区报告表最终列定义
COMMUNITY_REPORTS_FINAL_COLUMNS = [
    ID,
    SHORT_ID,
    COMMUNITY_ID,
    COMMUNITY_LEVEL,
    COMMUNITY_PARENT,
    COMMUNITY_CHILDREN,
    TITLE,
    SUMMARY,
    FULL_CONTENT,
    RATING,
    EXPLANATION,
    FINDINGS,
    FULL_CONTENT_JSON,
    PERIOD,
    SIZE,
]

# 协变量表最终列定义
COVARIATES_FINAL_COLUMNS = [
    ID,
    SHORT_ID,
    "covariate_type",
    TYPE,
    DESCRIPTION,
    "subject_id",
    "object_id",
    "status",
    "start_date",
    "end_date",
    "source_text",
    "text_unit_id",
]

# 文本单元表最终列定义
TEXT_UNITS_FINAL_COLUMNS = [
    ID,
    SHORT_ID,
    TEXT,
    N_TOKENS,
    DOCUMENT_IDS,
    ENTITY_IDS,
    RELATIONSHIP_IDS,
    COVARIATE_IDS,
]

# 文档表最终列定义
DOCUMENTS_FINAL_COLUMNS = [
    ID,
    SHORT_ID,
    TITLE,
    TEXT,
    TEXT_UNIT_IDS,
    CREATION_DATE,
    METADATA,
]
