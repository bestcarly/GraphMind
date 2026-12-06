


"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块定义了实体数据模型,用于表示知识图谱中的实体对象,包含实体类型、描述、嵌入向量、社区归属等详细信息.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

from dataclasses import dataclass
from typing import Any

from azathoth.data_model.named import Named


@dataclass
class Entity(Named):
    """
    实体数据类,表示知识图谱系统中的实体对象.
    
    该类继承自Named基类,用于封装实体的完整信息:
    1. 实体基本信息(ID、标题、类型、描述);
    2. 语义嵌入向量(名称嵌入、描述嵌入);
    3. 社区归属和文本来源;
    4. 重要性排名和度量指标;
    5. 扩展属性和元数据.
    
    实体是知识图谱的核心节点,代表现实世界中的人、事、物等概念.
    """

    type: str | None = None
    """实体类型,可以是任意字符串,如"人物"、"组织"、"地点"等(可选)."""

    description: str | None = None
    """实体的文本描述,详细说明实体的特征和属性(可选)."""

    description_embedding: list[float] | None = None
    """实体描述的语义嵌入向量,用于相似性搜索和检索(可选)."""

    name_embedding: list[float] | None = None
    """实体名称的语义嵌入向量,用于名称相似性匹配(可选)."""

    community_ids: list[str] | None = None
    """实体所属的社区ID列表,表示实体在图谱中的聚类归属(可选)."""

    text_unit_ids: list[str] | None = None
    """包含此实体的文本单元ID列表,记录实体的文本来源(可选)."""

    rank: int | None = 1
    """实体排名,用于排序的重要性指标,数值越高表示实体越重要,可基于中心性或其他度量指标(可选)."""

    attributes: dict[str, Any] | None = None
    """与实体关联的额外属性字典,如开始时间、结束时间等,会包含在搜索提示中(可选)."""

    @classmethod
    def from_dict(
        cls,
        d: dict[str, Any],
        id_key: str = "id",
        short_id_key: str = "human_readable_id",
        title_key: str = "title",
        type_key: str = "type",
        description_key: str = "description",
        description_embedding_key: str = "description_embedding",
        name_embedding_key: str = "name_embedding",
        community_key: str = "community",
        text_unit_ids_key: str = "text_unit_ids",
        rank_key: str = "degree",
        attributes_key: str = "attributes",
    ) -> "Entity":
        """
        从字典数据创建新的实体实例.
        
        该类方法支持灵活的键名映射,允许从不同格式的字典数据构建Entity对象.
        支持自定义字段名称映射,适应各种数据源格式.
        
        参数:
            d (dict[str, Any]): 包含实体数据的字典.
            id_key (str): 字典中ID字段的键名,默认为"id".
            short_id_key (str): 字典中短ID字段的键名,默认为"human_readable_id".
            title_key (str): 字典中标题字段的键名,默认为"title".
            type_key (str): 字典中类型字段的键名,默认为"type".
            description_key (str): 字典中描述字段的键名,默认为"description".
            description_embedding_key (str): 字典中描述嵌入字段的键名,默认为"description_embedding".
            name_embedding_key (str): 字典中名称嵌入字段的键名,默认为"name_embedding".
            community_key (str): 字典中社区ID字段的键名,默认为"community".
            text_unit_ids_key (str): 字典中文本单元ID列表字段的键名,默认为"text_unit_ids".
            rank_key (str): 字典中排名字段的键名,默认为"degree".
            attributes_key (str): 字典中属性字段的键名,默认为"attributes".
        
        返回:
            Entity: 根据字典数据创建的实体实例.
        """
        return Entity(
            id=d[id_key],
            title=d[title_key],
            short_id=d.get(short_id_key),
            type=d.get(type_key),
            description=d.get(description_key),
            name_embedding=d.get(name_embedding_key),
            description_embedding=d.get(description_embedding_key),
            community_ids=d.get(community_key),
            rank=d.get(rank_key, 1),
            text_unit_ids=d.get(text_unit_ids_key),
            attributes=d.get(attributes_key),
        )
