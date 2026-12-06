


"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块定义了协变量数据模型,用于表示与主体(如实体)关联的元数据信息,包含声明、事实等结构化数据.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

from dataclasses import dataclass
from typing import Any

from azathoth.data_model.identified import Identified


@dataclass
class Covariate(Identified):
    """
    协变量数据类,表示知识图谱系统中的协变量对象.
    
    协变量是与主体相关联的元数据信息,如实体声明、事实断言等.
    每个主体(如实体)可以关联多种类型的协变量,提供额外的结构化信息.
    
    该类继承自Identified基类,用于封装协变量的完整信息:
    1. 协变量基本信息(ID、类型);
    2. 关联的主体信息(主体ID、主体类型);
    3. 文本来源和属性信息.
    
    协变量为知识图谱提供了丰富的语义信息和上下文数据.
    """

    subject_id: str
    """关联的主体ID,标识此协变量所属的主体对象."""

    subject_type: str = "entity"
    """主体类型,默认为"entity",表示协变量所属主体的类别."""

    covariate_type: str = "claim"
    """协变量类型,默认为"claim"(声明),可以是事实、断言、声明等类型."""

    text_unit_ids: list[str] | None = None
    """包含此协变量信息的文本单元ID列表,记录协变量的文本来源(可选)."""

    attributes: dict[str, Any] | None = None
    """与协变量关联的额外属性字典,用于存储自定义元数据(可选)."""

    @classmethod
    def from_dict(
        cls,
        d: dict[str, Any],
        id_key: str = "id",
        subject_id_key: str = "subject_id",
        covariate_type_key: str = "covariate_type",
        short_id_key: str = "human_readable_id",
        text_unit_ids_key: str = "text_unit_ids",
        attributes_key: str = "attributes",
    ) -> "Covariate":
        """
        从字典数据创建新的协变量实例.
        
        该类方法支持灵活的键名映射,允许从不同格式的字典数据构建Covariate对象.
        支持自定义字段名称映射,适应各种数据源格式.
        
        参数:
            d (dict[str, Any]): 包含协变量数据的字典.
            id_key (str): 字典中ID字段的键名,默认为"id".
            subject_id_key (str): 字典中主体ID字段的键名,默认为"subject_id".
            covariate_type_key (str): 字典中协变量类型字段的键名,默认为"covariate_type".
            short_id_key (str): 字典中短ID字段的键名,默认为"human_readable_id".
            text_unit_ids_key (str): 字典中文本单元ID列表字段的键名,默认为"text_unit_ids".
            attributes_key (str): 字典中属性字段的键名,默认为"attributes".
        
        返回:
            Covariate: 根据字典数据创建的协变量实例.
        """
        return Covariate(
            id=d[id_key],
            short_id=d.get(short_id_key),
            subject_id=d[subject_id_key],
            covariate_type=d.get(covariate_type_key, "claim"),
            text_unit_ids=d.get(text_unit_ids_key),
            attributes=d.get(attributes_key),
        )
