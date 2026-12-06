


"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块定义了文本单元数据模型,用于表示文档切分后的文本块,包含文本内容、关联实体、关系、协变量等详细信息.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

from dataclasses import dataclass
from typing import Any

from azathoth.data_model.identified import Identified


@dataclass
class TextUnit(Identified):
    """
    文本单元数据类,表示文档数据库中的文本单元项目.
    
    该类继承自Identified基类,用于封装文档切分后的文本块信息:
    1. 文本内容和token统计;
    2. 关联的实体和关系ID列表;
    3. 协变量和声明信息;
    4. 所属文档的关联关系;
    5. 扩展属性和元数据.
    
    文本单元是知识图谱构建的基础单位,连接原始文档与抽取的知识结构.
    """

    text: str
    """文本单元的具体内容,即从原始文档中切分出的文本块."""

    entity_ids: list[str] | None = None
    """与此文本单元相关的实体ID列表,记录从该文本块中抽取的实体(可选)."""

    relationship_ids: list[str] | None = None
    """与此文本单元相关的关系ID列表,记录从该文本块中抽取的实体关系(可选)."""

    covariate_ids: dict[str, list[str]] | None = None
    """与此文本单元相关的不同类型协变量字典,如声明、事实等结构化信息(可选)."""

    n_tokens: int | None = None
    """文本中的token数量,用于LLM处理和成本估算(可选)."""

    document_ids: list[str] | None = None
    """包含此文本单元的文档ID列表,支持跨文档的文本块关联(可选)."""

    attributes: dict[str, Any] | None = None
    """与文本单元关联的额外属性字典,用于存储自定义元数据(可选)."""

    @classmethod
    def from_dict(
        cls,
        d: dict[str, Any],
        id_key: str = "id",
        short_id_key: str = "human_readable_id",
        text_key: str = "text",
        entities_key: str = "entity_ids",
        relationships_key: str = "relationship_ids",
        covariates_key: str = "covariate_ids",
        n_tokens_key: str = "n_tokens",
        document_ids_key: str = "document_ids",
        attributes_key: str = "attributes",
    ) -> "TextUnit":
        """
        从字典数据创建新的文本单元实例.
        
        该类方法支持灵活的键名映射,允许从不同格式的字典数据构建TextUnit对象.
        支持自定义字段名称映射,适应各种数据源格式.
        
        参数:
            d (dict[str, Any]): 包含文本单元数据的字典.
            id_key (str): 字典中ID字段的键名,默认为"id".
            short_id_key (str): 字典中短ID字段的键名,默认为"human_readable_id".
            text_key (str): 字典中文本内容字段的键名,默认为"text".
            entities_key (str): 字典中实体ID列表字段的键名,默认为"entity_ids".
            relationships_key (str): 字典中关系ID列表字段的键名,默认为"relationship_ids".
            covariates_key (str): 字典中协变量字段的键名,默认为"covariate_ids".
            n_tokens_key (str): 字典中token数量字段的键名,默认为"n_tokens".
            document_ids_key (str): 字典中文档ID列表字段的键名,默认为"document_ids".
            attributes_key (str): 字典中属性字段的键名,默认为"attributes".
        
        返回:
            TextUnit: 根据字典数据创建的文本单元实例.
        """
        return TextUnit(
            id=d[id_key],
            short_id=d.get(short_id_key),
            text=d[text_key],
            entity_ids=d.get(entities_key),
            relationship_ids=d.get(relationships_key),
            covariate_ids=d.get(covariates_key),
            n_tokens=d.get(n_tokens_key),
            document_ids=d.get(document_ids_key),
            attributes=d.get(attributes_key),
        )
