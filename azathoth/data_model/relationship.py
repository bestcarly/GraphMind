


"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块定义了关系数据模型,用于表示实体间的关系连接,包含关系描述、权重、排名、语义嵌入等详细信息.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

from dataclasses import dataclass
from typing import Any

from azathoth.data_model.identified import Identified


@dataclass
class Relationship(Identified):
    """
    关系数据类,表示两个实体之间的关系连接.
    
    该类继承自Identified基类,用于封装实体间关系的完整信息:
    1. 关系的源实体和目标实体;
    2. 关系权重和重要性排名;
    3. 关系的文本描述和语义嵌入;
    4. 关系出现的文本单元关联;
    5. 扩展属性和元数据.
    
    这是一个通用关系模型,可用于表示任意两个实体之间的任何类型关系.
    """

    source: str
    """源实体名称,表示关系的起始实体."""

    target: str
    """目标实体名称,表示关系的指向实体."""

    weight: float | None = 1.0
    """边权重,表示关系的强度或重要性,默认为1.0."""

    description: str | None = None
    """关系的文本描述,解释实体间的具体关系内容(可选)."""

    description_embedding: list[float] | None = None
    """关系描述的语义嵌入向量,用于相似性搜索和检索(可选)."""

    text_unit_ids: list[str] | None = None
    """包含此关系的文本单元ID列表,记录关系的文本来源(可选)."""

    rank: int | None = 1
    """关系排名,用于排序的重要性指标,数值越高表示关系越重要,可基于中心性或其他度量指标(可选)."""

    attributes: dict[str, Any] | None = None
    """与关系关联的额外属性字典,用于存储自定义元数据,会包含在搜索提示中(可选)."""

    @classmethod
    def from_dict(
        cls,
        d: dict[str, Any],
        id_key: str = "id",
        short_id_key: str = "human_readable_id",
        source_key: str = "source",
        target_key: str = "target",
        description_key: str = "description",
        description_embedding_key: str = "description_embedding",
        rank_key: str = "rank",
        weight_key: str = "weight",
        text_unit_ids_key: str = "text_unit_ids",
        attributes_key: str = "attributes",
    ) -> "Relationship":
        """
        从字典数据创建新的关系实例.
        
        该类方法支持灵活的键名映射,允许从不同格式的字典数据构建Relationship对象.
        支持自定义字段名称映射,适应各种数据源格式.
        
        参数:
            d (dict[str, Any]): 包含关系数据的字典.
            id_key (str): 字典中ID字段的键名,默认为"id".
            short_id_key (str): 字典中短ID字段的键名,默认为"human_readable_id".
            source_key (str): 字典中源实体字段的键名,默认为"source".
            target_key (str): 字典中目标实体字段的键名,默认为"target".
            description_key (str): 字典中描述字段的键名,默认为"description".
            description_embedding_key (str): 字典中描述嵌入向量字段的键名,默认为"description_embedding".
            rank_key (str): 字典中排名字段的键名,默认为"rank".
            weight_key (str): 字典中权重字段的键名,默认为"weight".
            text_unit_ids_key (str): 字典中文本单元ID列表字段的键名,默认为"text_unit_ids".
            attributes_key (str): 字典中属性字段的键名,默认为"attributes".
        
        返回:
            Relationship: 根据字典数据创建的关系实例.
        """
        return Relationship(
            id=d[id_key],
            short_id=d.get(short_id_key),
            source=d[source_key],
            target=d[target_key],
            rank=d.get(rank_key, 1),
            description=d.get(description_key),
            description_embedding=d.get(description_embedding_key),
            weight=d.get(weight_key, 1.0),
            text_unit_ids=d.get(text_unit_ids_key),
            attributes=d.get(attributes_key),
        )
