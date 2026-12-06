


"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块定义了社区数据模型,用于表示知识图谱中的社区结构,包含层次关系、成员实体、关联关系等详细信息.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

from dataclasses import dataclass
from typing import Any

from azathoth.data_model.named import Named


@dataclass
class Community(Named):
    """
    社区数据类,表示知识图谱系统中的社区对象.
    
    该类继承自Named基类,用于封装社区的完整信息:
    1. 社区层次结构(层级、父子关系);
    2. 社区成员信息(实体、关系、文本单元);
    3. 协变量和扩展属性;
    4. 社区规模和时期信息.
    
    社区是知识图谱中具有紧密联系的实体和关系的聚合,
    通过层次化聚类算法发现的语义相关的概念组合.
    """

    level: str
    """社区层级,表示社区在层次结构中的深度或级别."""

    parent: str
    """父社区ID,标识此社区的上级社区节点."""

    children: list[str]
    """子社区ID列表,包含此社区的所有下级社区节点."""

    entity_ids: list[str] | None = None
    """与社区相关的实体ID列表,包含社区内的所有实体成员(可选)."""

    relationship_ids: list[str] | None = None
    """与社区相关的关系ID列表,包含社区内实体间的所有关系(可选)."""

    text_unit_ids: list[str] | None = None
    """与社区相关的文本单元ID列表,记录社区信息的文本来源(可选)."""

    covariate_ids: dict[str, list[str]] | None = None
    """与社区相关的不同类型协变量字典,如声明、事实等结构化信息(可选)."""

    attributes: dict[str, Any] | None = None
    """与社区关联的额外属性字典,用于存储自定义元数据,会包含在搜索提示中(可选)."""

    size: int | None = None
    """社区大小,表示社区包含的文本单元数量."""

    period: str | None = None
    """社区所属时期,用于时间维度的社区管理和版本控制(可选)."""

    @classmethod
    def from_dict(
        cls,
        d: dict[str, Any],
        id_key: str = "id",
        title_key: str = "title",
        short_id_key: str = "human_readable_id",
        level_key: str = "level",
        entities_key: str = "entity_ids",
        relationships_key: str = "relationship_ids",
        text_units_key: str = "text_unit_ids",
        covariates_key: str = "covariate_ids",
        parent_key: str = "parent",
        children_key: str = "children",
        attributes_key: str = "attributes",
        size_key: str = "size",
        period_key: str = "period",
    ) -> "Community":
        """
        从字典数据创建新的社区实例.
        
        该类方法支持灵活的键名映射,允许从不同格式的字典数据构建Community对象.
        支持自定义字段名称映射,适应各种数据源格式.
        
        参数:
            d (dict[str, Any]): 包含社区数据的字典.
            id_key (str): 字典中ID字段的键名,默认为"id".
            title_key (str): 字典中标题字段的键名,默认为"title".
            short_id_key (str): 字典中短ID字段的键名,默认为"human_readable_id".
            level_key (str): 字典中层级字段的键名,默认为"level".
            entities_key (str): 字典中实体ID列表字段的键名,默认为"entity_ids".
            relationships_key (str): 字典中关系ID列表字段的键名,默认为"relationship_ids".
            text_units_key (str): 字典中文本单元ID列表字段的键名,默认为"text_unit_ids".
            covariates_key (str): 字典中协变量字段的键名,默认为"covariate_ids".
            parent_key (str): 字典中父社区字段的键名,默认为"parent".
            children_key (str): 字典中子社区列表字段的键名,默认为"children".
            attributes_key (str): 字典中属性字段的键名,默认为"attributes".
            size_key (str): 字典中大小字段的键名,默认为"size".
            period_key (str): 字典中时期字段的键名,默认为"period".
        
        返回:
            Community: 根据字典数据创建的社区实例.
        """
        return Community(
            id=d[id_key],
            title=d[title_key],
            level=d[level_key],
            parent=d[parent_key],
            children=d[children_key],
            short_id=d.get(short_id_key),
            entity_ids=d.get(entities_key),
            relationship_ids=d.get(relationships_key),
            text_unit_ids=d.get(text_units_key),
            covariate_ids=d.get(covariates_key),
            attributes=d.get(attributes_key),
            size=d.get(size_key),
            period=d.get(period_key),
        )
