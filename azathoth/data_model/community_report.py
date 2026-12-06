"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块定义了社区报告数据模型,用于封装LLM生成的社区摘要报告,包含报告内容、排名、嵌入向量等详细信息.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

from dataclasses import dataclass
from typing import Any

from azathoth.data_model.named import Named


@dataclass
class CommunityReport(Named):
    """
    社区报告数据类,定义LLM生成的社区摘要报告结构.
    
    该类继承自Named基类,包含社区报告的完整信息:
    1. 基本标识信息(ID、标题等);
    2. 报告内容(摘要、完整内容);
    3. 排名和重要性指标;
    4. 语义嵌入向量;
    5. 扩展属性和元数据.
    """

    community_id: str
    """关联的社区ID,标识此报告所属的社区."""

    summary: str = ""
    """报告摘要,简要概述社区的核心信息."""

    full_content: str = ""
    """报告完整内容,包含社区的详细描述和分析."""

    rank: float | None = 1.0
    """报告排名,用于排序的权重值,数值越高表示重要性越大."""

    full_content_embedding: list[float] | None = None
    """完整报告内容的语义嵌入向量,用于相似性搜索和检索."""

    attributes: dict[str, Any] | None = None
    """与报告关联的额外属性字典,用于存储自定义元数据."""

    size: int | None = None
    """报告大小,表示包含的文本单元数量."""

    period: str | None = None
    """报告所属时期,用于时间维度的报告管理."""

    @classmethod
    def from_dict(
        cls,
        d: dict[str, Any],
        id_key: str = "id",
        title_key: str = "title",
        community_id_key: str = "community",
        short_id_key: str = "human_readable_id",
        summary_key: str = "summary",
        full_content_key: str = "full_content",
        rank_key: str = "rank",
        attributes_key: str = "attributes",
        size_key: str = "size",
        period_key: str = "period",
    ) -> "CommunityReport":
        """
        从字典数据创建新的社区报告实例.
        
        该类方法支持灵活的键名映射,允许从不同格式的字典数据构建CommunityReport对象.
        支持自定义字段名称映射,适应各种数据源格式.
        
        参数:
            d (dict[str, Any]): 包含报告数据的字典.
            id_key (str): 字典中ID字段的键名,默认为"id".
            title_key (str): 字典中标题字段的键名,默认为"title".
            community_id_key (str): 字典中社区ID字段的键名,默认为"community".
            short_id_key (str): 字典中短ID字段的键名,默认为"human_readable_id".
            summary_key (str): 字典中摘要字段的键名,默认为"summary".
            full_content_key (str): 字典中完整内容字段的键名,默认为"full_content".
            rank_key (str): 字典中排名字段的键名,默认为"rank".
            attributes_key (str): 字典中属性字段的键名,默认为"attributes".
            size_key (str): 字典中大小字段的键名,默认为"size".
            period_key (str): 字典中时期字段的键名,默认为"period".
        
        返回:
            CommunityReport: 根据字典数据创建的社区报告实例.
        """
        return CommunityReport(
            id=d[id_key],
            title=d[title_key],
            community_id=d[community_id_key],
            short_id=d.get(short_id_key),
            summary=d[summary_key],
            full_content=d[full_content_key],
            rank=d[rank_key],
            attributes=d.get(attributes_key),
            size=d.get(size_key),
            period=d.get(period_key),
        )
