


"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块定义了文档数据模型,用于表示知识图谱系统中的原始文档,包含文档内容、类型、文本单元关联等信息.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

from dataclasses import dataclass, field
from typing import Any

from azathoth.data_model.named import Named


@dataclass
class Document(Named):
    """
    文档数据类,表示知识图谱系统中的文档对象.
    
    该类继承自Named基类,用于封装文档的完整信息:
    1. 文档基本信息(ID、标题、类型);
    2. 原始文本内容;
    3. 关联的文本单元ID列表;
    4. 结构化属性和元数据.
    
    文档是知识图谱构建的原始输入,经过分块处理后形成文本单元,
    进而抽取出实体和关系,构建知识图谱.
    """

    type: str = "text"
    """文档类型,默认为"text",可以是PDF、Word、HTML等格式标识."""

    text_unit_ids: list[str] = field(default_factory=list)
    """文档包含的文本单元ID列表,记录文档分块后产生的所有文本单元."""

    text: str = ""
    """文档的原始文本内容,未经处理的完整文本."""

    attributes: dict[str, Any] | None = None
    """文档的结构化属性字典,如作者、创建时间、来源等元数据信息(可选)."""

    @classmethod
    def from_dict(
        cls,
        d: dict[str, Any],
        id_key: str = "id",
        short_id_key: str = "human_readable_id",
        title_key: str = "title",
        type_key: str = "type",
        text_key: str = "text",
        text_units_key: str = "text_units",
        attributes_key: str = "attributes",
    ) -> "Document":
        """
        从字典数据创建新的文档实例.
        
        该类方法支持灵活的键名映射,允许从不同格式的字典数据构建Document对象.
        支持自定义字段名称映射,适应各种数据源格式.
        
        参数:
            d (dict[str, Any]): 包含文档数据的字典.
            id_key (str): 字典中ID字段的键名,默认为"id".
            short_id_key (str): 字典中短ID字段的键名,默认为"human_readable_id".
            title_key (str): 字典中标题字段的键名,默认为"title".
            type_key (str): 字典中类型字段的键名,默认为"type".
            text_key (str): 字典中文本内容字段的键名,默认为"text".
            text_units_key (str): 字典中文本单元ID列表字段的键名,默认为"text_units".
            attributes_key (str): 字典中属性字段的键名,默认为"attributes".
        
        返回:
            Document: 根据字典数据创建的文档实例.
        """
        return Document(
            id=d[id_key],
            short_id=d.get(short_id_key),
            title=d[title_key],
            type=d.get(type_key, "text"),
            text=d[text_key],
            text_unit_ids=d.get(text_units_key, []),
            attributes=d.get(attributes_key),
        )
