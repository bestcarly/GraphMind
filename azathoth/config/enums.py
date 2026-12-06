"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于配置枚举类型的定义,包括缓存类型、输入输出类型、模型类型等。

作者: yanguangshun AI助手: 柳诗言
最后修改时间: 2025-12-19
"""

from __future__ import annotations

from enum import Enum


class CacheType(str, Enum):
    """管道的缓存配置类型."""

    file = "file"
    """文件缓存配置类型."""
    memory = "memory"
    """内存缓存配置类型."""
    none = "none"
    """无缓存配置类型."""


    def __repr__(self):
        """Get a string representation."""
        return f'"{self.value}"'


class InputFileType(str, Enum):
    """管道的输入文件类型."""

    csv = "csv"
    """CSV输入类型."""
    text = "text"
    """文本输入类型."""
    json = "json"
    """JSON输入类型."""
    docx = "docx"
    """Word文档输入类型."""
    pdf = "pdf"
    """PDF文档输入类型."""

    def __repr__(self):
        """获取字符串表示."""
        return f'"{self.value}"'


class InputType(str, Enum):
    """管道的输入类型."""

    file = "file"
    """文件存储类型."""


    def __repr__(self):
        """获取字符串表示."""
        return f'"{self.value}"'


class OutputType(str, Enum):
    """管道的输出类型."""

    file = "file"
    """文件输出类型."""
    memory = "memory"
    """内存输出类型."""


    def __repr__(self):
        """获取字符串表示."""
        return f'"{self.value}"'


class ReportingType(str, Enum):
    """管道的报告配置类型."""

    file = "file"
    """文件报告配置类型."""
    console = "console"
    """控制台报告配置类型."""


    def __repr__(self):
        """获取字符串表示."""
        return f'"{self.value}"'


class ModelType(str, Enum):
    """LLM类型枚举类定义."""

    # Embeddings
    OpenAIEmbedding = "openai_embedding"

    # Chat Completion
    OpenAIChat = "openai_chat"

    # Debug
    MockChat = "mock_chat"
    MockEmbedding = "mock_embedding"

    def __repr__(self):
        """获取字符串表示."""
        return f'"{self.value}"'


class AuthType(str, Enum):
    """认证类型枚举类定义."""

    APIKey = "api_key"


class AsyncType(str, Enum):
    """异步类型枚举类定义."""

    AsyncIO = "asyncio"
    Threaded = "threaded"


class ChunkStrategyType(str, Enum):
    """ChunkStrategy类定义."""

    tokens = "tokens"
    sentence = "sentence"

    def __repr__(self):
        """获取字符串表示."""
        return f'"{self.value}"'


class SearchMethod(Enum):
    """搜索方法枚举类定义."""

    LOCAL = "local"
    GLOBAL = "global"
    DRIFT = "drift"
    BASIC = "basic"

    def __str__(self):
        """返回枚举值的字符串表示."""
        return self.value


class IndexingMethod(str, Enum):
    """索引方法枚举类定义."""

    Standard = "standard"
    """传统的Azathoth索引,使用语言模型进行所有图构造和总结."""
    Fast = "fast"
    """快速索引,使用NLP进行图构造和语言模型总结."""


class NounPhraseExtractorType(str, Enum):
    """名词短语提取器类型枚举类定义."""

    RegexEnglish = "regex_english"
    """标准提取器,使用正则表达式.最快,但仅限于英语."""
    Syntactic = "syntactic_parser"
    """基于依赖解析和NER使用SpaCy的Noun短语提取器."""
    CFG = "cfg"
    """基于CFG的Noun短语提取器,结合Noun短语提取和NER."""


class ModularityMetric(str, Enum):
    """模块化度量类型枚举类定义."""

    Graph = "graph"
    """图模块化度量."""

    LCC = "lcc"

    WeightedComponents = "weighted_components"
    """加权组件模块化度量."""
