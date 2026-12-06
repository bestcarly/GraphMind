"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于定义嵌入向量的配置和集合名称生成逻辑。

作者: yanguangshun AI助手: 柳诗言
最后修改时间: 2025-12-19
"""

"""包含嵌入向量值的模块."""

# 实体标题嵌入向量
entity_title_embedding = "entity.title"
# 实体描述嵌入向量
entity_description_embedding = "entity.description"
# 关系描述嵌入向量
relationship_description_embedding = "relationship.description"
# 文档文本嵌入向量
document_text_embedding = "document.text"
# 社区标题嵌入向量
community_title_embedding = "community.title"
# 社区摘要嵌入向量
community_summary_embedding = "community.summary"
# 社区完整内容嵌入向量
community_full_content_embedding = "community.full_content"
# 文本单元嵌入向量
text_unit_text_embedding = "text_unit.text"

# 所有可用的嵌入向量类型集合
all_embeddings: set[str] = {
    entity_title_embedding,
    entity_description_embedding,
    relationship_description_embedding,
    document_text_embedding,
    community_title_embedding,
    community_summary_embedding,
    community_full_content_embedding,
    text_unit_text_embedding,
}

# 默认使用的嵌入向量类型列表
default_embeddings: list[str] = [
    entity_description_embedding,
    community_full_content_embedding,
    text_unit_text_embedding,
]


def create_collection_name(
    container_name: str, embedding_name: str, validate: bool = True
) -> str:
    """
    为嵌入向量存储创建集合名称.
    
    在任何给定的向量存储中,我们可以有多个嵌入向量集合按项目进行组织.
    `container` 参数用于这种分区,并作为前缀添加到集合名称中以进行区分.
    
    嵌入向量名称是固定的,可用列表在 azathoth.index.config.embeddings 中定义.
    
    注意: 我们在名称中使用点表示法,但许多向量存储不支持这一点 - 因此我们转换为破折号.
    
    Args:
        container_name (str): 容器名称,用于项目分区
        embedding_name (str): 嵌入向量名称
        validate (bool): 是否验证嵌入向量名称的有效性
        
    Returns :
        str: 生成的集合名称
        
    Raises :
        KeyError: 当嵌入向量名称无效时抛出
    """
    if validate and embedding_name not in all_embeddings:
        msg = f"无效的嵌入向量名称: {embedding_name}"
        raise KeyError(msg)
    return f"{container_name}-{embedding_name}".replace(".", "-")
