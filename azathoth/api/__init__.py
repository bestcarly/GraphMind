"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块提供Azathoth系统的API接口,包括项目初始化、查询、索引等功能.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

from azathoth.api.index import build_index
from azathoth.api.init import (
    check_project_status_with_core,
    init_project_with_core,
)
from azathoth.api.query import (
    basic_search,
    basic_search_streaming,
    drift_search,
    drift_search_streaming,
    global_search,
    global_search_streaming,
    local_search,
    local_search_streaming,
    multi_index_basic_search,
    multi_index_drift_search,
    multi_index_global_search,
    multi_index_local_search,
)
from azathoth.prompt_tune.types import DocSelectionType

__all__ = [  # noqa: RUF022
    # index API
    "build_index",
    # init API
    "init_project_with_core",
    "check_project_status_with_core",
    # query API
    "global_search",
    "global_search_streaming",
    "local_search",
    "local_search_streaming",
    "drift_search",
    "drift_search_streaming",
    "basic_search",
    "basic_search_streaming",
    "multi_index_basic_search",
    "multi_index_drift_search",
    "multi_index_global_search",
    "multi_index_local_search",
    # prompt tuning types
    "DocSelectionType",
]
