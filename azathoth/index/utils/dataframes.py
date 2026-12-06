"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块提供DataFrame数据处理的核心工具函数, 包括列操作、过滤、连接、转换等功能.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-12-19
"""

from collections.abc import Callable
from typing import Any, cast

import pandas as pd
from pandas._typing import MergeHow


def drop_columns(df: pd.DataFrame, *column: str) -> pd.DataFrame:
    """
    从DataFrame中删除指定的列.
    
    该函数提供了便捷的列删除功能, 支持删除多个列:
    1. 支持可变参数, 可以一次删除多个列;
    2. 返回新的DataFrame, 不修改原始数据;
    3. 使用pandas的drop方法进行安全删除.
    
    参数:
        df (pd.DataFrame): 要处理的DataFrame.
        *column (str): 要删除的列名, 支持多个列名.
        
    返回:
        pd.DataFrame: 删除指定列后的新DataFrame.
        
    
    """
    return df.drop(list(column), axis=1)


def where_column_equals(df: pd.DataFrame, column: str, value: Any) -> pd.DataFrame:
    """
    根据列值等于指定条件过滤DataFrame.
    
    该函数提供了基于列值相等条件的过滤功能:
    1. 支持任意类型的值比较;
    2. 返回满足条件的行子集;
    3. 保持原始DataFrame的索引结构.
    
    参数:
        df (pd.DataFrame): 要过滤的DataFrame.
        column (str): 用于过滤的列名.
        value (Any): 要匹配的值.
        
    返回:
        pd.DataFrame: 过滤后的DataFrame, 只包含指定列等于给定值的行.
        
    """
    return cast("pd.DataFrame", df[df[column] == value])


def antijoin(df: pd.DataFrame, exclude: pd.DataFrame, column: str) -> pd.DataFrame:
    """
    执行反连接操作, 从DataFrame中排除指定行.
    
    该函数实现了类似SQL的ANTI JOIN功能:
    1. 基于指定列的值进行排除操作;
    2. 返回不在排除列表中的行;
    3. 保持原始DataFrame的列结构.
    
    参数:
        df (pd.DataFrame): 要应用排除操作的DataFrame.
        exclude (pd.DataFrame): 包含要排除行的DataFrame.
        column (str): 用于连接和排除的列名.
        
    返回:
        pd.DataFrame: 排除指定行后的DataFrame.

    """
    return df.loc[~df.loc[:, column].isin(exclude.loc[:, column])]


def transform_series(series: pd.Series, fn: Callable[[Any], Any]) -> pd.Series:
    """
    对Series应用转换函数.
    
    该函数提供了Series数据转换的通用接口:
    1. 支持任意转换函数;
    2. 保持Series的索引结构;
    3. 返回转换后的新Series.
    
    参数:
        series (pd.Series): 要转换的Series.
        fn (Callable[[Any], Any]): 转换函数, 接受单个值并返回转换后的值.
        
    返回:
        pd.Series: 转换后的新Series.
    
    """
    return cast("pd.Series", series.apply(fn))


def join(
    left: pd.DataFrame, right: pd.DataFrame, key: str, strategy: MergeHow = "left"
) -> pd.DataFrame:
    """
    执行表连接操作.
    
    该函数封装了pandas的merge功能, 提供便捷的表连接操作:
    1. 支持多种连接策略(left, right, inner, outer);
    2. 基于指定键进行连接;
    3. 自动处理重复列名.
    
    参数:
        left (pd.DataFrame): 左表DataFrame.
        right (pd.DataFrame): 右表DataFrame.
        key (str): 用于连接的键列名.
        strategy (MergeHow): 连接策略, 默认为"left".
            - "left": 左连接, 保留左表所有行;
            - "right": 右连接, 保留右表所有行;
            - "inner": 内连接, 只保留两表都有的行;
            - "outer": 外连接, 保留所有行.
            
    返回:
        pd.DataFrame: 连接后的DataFrame.
        
   
    """
    return left.merge(right, on=key, how=strategy)


def union(*frames: pd.DataFrame) -> pd.DataFrame:
    """
    对给定的DataFrame集合执行并集操作.
    
    该函数实现了DataFrame的垂直合并功能:
    1. 支持多个DataFrame的合并;
    2. 自动处理索引重置;
    3. 保持列结构一致性.
    
    参数:
        *frames (pd.DataFrame): 要合并的DataFrame列表.
        
    返回:
        pd.DataFrame: 合并后的DataFrame.
        
    
    """
    return pd.concat(list(frames))


def select(df: pd.DataFrame, *columns: str) -> pd.DataFrame:
    """
    从DataFrame中选择指定的列.
    
    该函数提供了便捷的列选择功能:
    1. 支持选择多个列;
    2. 保持原始数据的索引结构;
    3. 返回只包含指定列的新DataFrame.
    
    参数:
        df (pd.DataFrame): 要选择的DataFrame.
        *columns (str): 要选择的列名, 支持多个列名.
        
    返回:
        pd.DataFrame: 只包含指定列的新DataFrame.
        
    
    """
    return cast("pd.DataFrame", df[list(columns)])
