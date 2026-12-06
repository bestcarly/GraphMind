


"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块提供文本分割功能的核心实现, 包括Tokenizer、TextSplitter、NoopTextSplitter和TokenTextSplitter等模型.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-12-19
"""

import logging
from abc import ABC, abstractmethod
from collections.abc import Callable, Collection, Iterable
from dataclasses import dataclass
from typing import Any, Literal, cast

import pandas as pd
import tiktoken

import azathoth.config.defaults as defs
from azathoth.index.operations.chunk_text.typing import TextChunk
from azathoth.logger.progress import ProgressTicker

# 类型别名定义
EncodedText = list[int]  # 编码后的文本(token ID列表)
DecodeFn = Callable[[EncodedText], str]  # 解码函数类型
EncodeFn = Callable[[str], EncodedText]  # 编码函数类型
LengthFn = Callable[[str], int]  # 长度计算函数类型

log = logging.getLogger(__name__)  # 标准Python日志记录器, 用于技术调试信息


@dataclass(frozen=True)
class Tokenizer:
    """
    分词器数据类, 封装文本编码和解码的核心功能.
    
    该类定义了文本分割所需的基本参数和函数:
    1. 块重叠大小: 控制相邻文本块之间的重叠程度;
    2. 每块token数量: 限制每个文本块的最大token数;
    3. 解码函数: 将token ID列表转换回文本字符串;
    4. 编码函数: 将文本字符串转换为token ID列表.
    """

    chunk_overlap: int
    """块重叠大小, 控制相邻文本块之间的重叠token数量."""

    tokens_per_chunk: int
    """每块最大token数量, 限制每个文本块的大小."""

    decode: DecodeFn
    """解码函数, 将token ID列表转换为文本字符串."""

    encode: EncodeFn
    """编码函数, 将文本字符串转换为token ID列表."""


class TextSplitter(ABC):
    """
    文本分割器抽象基类, 定义文本分割的标准接口.
    
    该类提供了文本分割的通用配置和抽象方法:
    1. 块大小和重叠控制: 管理文本块的大小和连续性;
    2. 长度计算函数: 支持不同的文本长度度量方式;
    3. 分隔符处理: 控制是否保留分隔符;
    4. 索引和空白处理: 提供额外的文本处理选项.
    
    基于text-ada-002-embedding的最大输入缓冲区长度设计:
    https://platform.openai.com/docs/guides/embeddings/second-generation-models
    """

    _chunk_size: int
    _chunk_overlap: int
    _length_function: LengthFn
    _keep_separator: bool
    _add_start_index: bool
    _strip_whitespace: bool

    def __init__(
        self,
        # 基于text-ada-002-embedding的最大输入缓冲区长度
        # https://platform.openai.com/docs/guides/embeddings/second-generation-models
        chunk_size: int = 8191,
        chunk_overlap: int = 100,
        length_function: LengthFn = len,
        keep_separator: bool = False,
        add_start_index: bool = False,
        strip_whitespace: bool = True,
    ):
        """
        初始化文本分割器.
        
        参数:
            chunk_size (int): 每个文本块的最大大小, 默认为8191.
            chunk_overlap (int): 相邻文本块之间的重叠大小, 默认为100.
            length_function (LengthFn): 文本长度计算函数, 默认为len.
            keep_separator (bool): 是否保留分隔符, 默认为False.
            add_start_index (bool): 是否添加起始索引, 默认为False.
            strip_whitespace (bool): 是否去除空白字符, 默认为True.
        """
        self._chunk_size = chunk_size
        self._chunk_overlap = chunk_overlap
        self._length_function = length_function
        self._keep_separator = keep_separator
        self._add_start_index = add_start_index
        self._strip_whitespace = strip_whitespace

    @abstractmethod
    def split_text(self, text: str | list[str]) -> Iterable[str]:
        """
        分割文本的抽象方法.
        
        参数:
            text (str | list[str]): 要分割的文本, 可以是字符串或字符串列表.
            
        返回:
            Iterable[str]: 分割后的文本块迭代器.
        """


class NoopTextSplitter(TextSplitter):
    """
    空操作文本分割器, 不进行实际分割操作.
    
    该类用于需要保持文本完整性的场景, 直接返回原始文本:
    1. 适用于短文本或不需要分割的场景;
    2. 保持文本的原始结构和完整性;
    3. 作为其他分割器的对比基准.
    """

    def split_text(self, text: str | list[str]) -> Iterable[str]:
        """
        空操作分割方法, 直接返回原始文本.
        
        参数:
            text (str | list[str]): 要处理的文本.
            
        返回:
            Iterable[str]: 原始文本的迭代器, 不进行任何分割.
        """
        return [text] if isinstance(text, str) else text


class TokenTextSplitter(TextSplitter):
    """
    基于token的文本分割器, 使用tiktoken进行智能文本分割.
    
    该类提供了基于token的精确文本分割功能:
    1. 支持多种编码模型和特殊token处理;
    2. 基于token数量进行精确分割;
    3. 保持语义完整性和上下文连续性;
    4. 适用于LLM处理和嵌入生成.
    """

    _allowed_special: Literal["all"] | set[str]
    _disallowed_special: Literal["all"] | Collection[str]

    def __init__(
        self,
        encoding_name: str = defs.ENCODING_MODEL,
        model_name: str | None = None,
        allowed_special: Literal["all"] | set[str] | None = None,
        disallowed_special: Literal["all"] | Collection[str] = "all",
        **kwargs: Any,
    ):
        """
        初始化基于token的文本分割器.
        
        参数:
            encoding_name (str): 编码模型名称, 默认为配置的默认模型.
            model_name (str | None): 模型名称, 用于获取对应的编码器.
            allowed_special (Literal["all"] | set[str] | None): 允许的特殊token.
            disallowed_special (Literal["all"] | Collection[str]): 禁止的特殊token.
            **kwargs: 传递给父类的其他参数.
        """
        super().__init__(**kwargs)
        
        # 根据模型名称获取编码器
        if model_name is not None:
            try:
                enc = tiktoken.encoding_for_model(model_name)
            except KeyError:
                log.exception("模型 %s 未找到, 使用 %s", model_name, encoding_name)
                enc = tiktoken.get_encoding(encoding_name)
        else:
            enc = tiktoken.get_encoding(encoding_name)
        
        self._tokenizer = enc
        self._allowed_special = allowed_special or set()
        self._disallowed_special = disallowed_special

    def encode(self, text: str) -> list[int]:
        """
        将给定文本编码为整数向量.
        
        参数:
            text (str): 要编码的文本.
            
        返回:
            list[int]: 编码后的token ID列表.
        """
        return self._tokenizer.encode(
            text,
            allowed_special=self._allowed_special,
            disallowed_special=self._disallowed_special,
        )

    def num_tokens(self, text: str) -> int:
        """
        返回字符串中的token数量.
        
        参数:
            text (str): 要计算token数量的文本.
            
        返回:
            int: 文本中的token数量.
        """
        return len(self.encode(text))

    def split_text(self, text: str | list[str]) -> list[str]:
        """
        基于token分割文本.
        
        参数:
            text (str | list[str]): 要分割的文本.
            
        返回:
            list[str]: 分割后的文本块列表.
            
        异常:
            TypeError: 当输入不是字符串类型时抛出.
        """
        # 处理列表输入, 将其合并为单个字符串
        if isinstance(text, list):
            text = " ".join(text)
        # 处理空值或空字符串
        elif cast("bool", pd.isna(text)) or text == "":
            return []
        # 类型检查
        if not isinstance(text, str):
            msg = f"尝试分割非字符串值, 实际类型是 {type(text)}"
            raise TypeError(msg)

        # 创建分词器实例
        tokenizer = Tokenizer(
            chunk_overlap=self._chunk_overlap,
            tokens_per_chunk=self._chunk_size,
            decode=self._tokenizer.decode,
            encode=lambda text: self.encode(text),
        )

        return split_single_text_on_tokens(text=text, tokenizer=tokenizer)


def split_single_text_on_tokens(text: str, tokenizer: Tokenizer) -> list[str]:
    """
    使用分词器分割单个文本并返回文本块.
    
    该函数实现了基于token的滑动窗口分割算法:
    1. 将文本编码为token ID序列;
    2. 使用滑动窗口提取固定大小的token块;
    3. 保持块之间的重叠以维持上下文连续性;
    4. 将token块解码回文本字符串.
    
    参数:
        text (str): 要分割的文本.
        tokenizer (Tokenizer): 分词器实例, 包含编码解码函数和分割参数.
        
    返回:
        list[str]: 分割后的文本块列表.
    """
    result = []
    # 将文本编码为token ID序列
    input_ids = tokenizer.encode(text)

    # 初始化滑动窗口
    start_idx = 0
    cur_idx = min(start_idx + tokenizer.tokens_per_chunk, len(input_ids))
    chunk_ids = input_ids[start_idx:cur_idx]

    # 使用滑动窗口算法分割文本
    while start_idx < len(input_ids):
        # 将当前token块解码为文本
        chunk_text = tokenizer.decode(list(chunk_ids))
        result.append(chunk_text)  # 将分割后的文本作为字符串添加
        
        # 检查是否到达文本末尾
        if cur_idx == len(input_ids):
            break
        
        # 移动滑动窗口, 保持重叠
        start_idx += tokenizer.tokens_per_chunk - tokenizer.chunk_overlap
        cur_idx = min(start_idx + tokenizer.tokens_per_chunk, len(input_ids))
        chunk_ids = input_ids[start_idx:cur_idx]

    return result


# 改编自 - https://github.com/langchain-ai/langchain/blob/77b359edf5df0d37ef0d539f678cf64f5557cb54/libs/langchain/langchain/text_splitter.py#L471
# 以便更好地控制分块过程
def split_multiple_texts_on_tokens(
    texts: list[str], tokenizer: Tokenizer, tick: ProgressTicker
) -> list[TextChunk]:
    """
    使用分词器分割多个文本并返回带有元数据的文本块.
    
    该函数实现了跨文档的token分割算法:
    1. 将所有文本编码为token ID序列;
    2. 保持文档来源的映射关系;
    3. 使用滑动窗口算法进行跨文档分割;
    4. 生成包含元数据的文本块对象.
    
    参数:
        texts (list[str]): 要分割的文本列表.
        tokenizer (Tokenizer): 分词器实例.
        tick (ProgressTicker): 进度回调函数.
        
    返回:
        list[TextChunk]: 包含元数据的文本块列表.
    """
    result = []
    mapped_ids = []

    # 编码所有文本并保持文档索引映射
    for source_doc_idx, text in enumerate(texts):
        encoded = tokenizer.encode(text)
        if tick:
            tick(1)  # 如果提供了进度回调, 则跟踪进度
        mapped_ids.append((source_doc_idx, encoded))

    # 展平所有token ID并保持文档索引
    input_ids = [
        (source_doc_idx, id) for source_doc_idx, ids in mapped_ids for id in ids
    ]

    # 初始化滑动窗口
    start_idx = 0
    cur_idx = min(start_idx + tokenizer.tokens_per_chunk, len(input_ids))
    chunk_ids = input_ids[start_idx:cur_idx]

    # 使用滑动窗口算法进行跨文档分割
    while start_idx < len(input_ids):
        # 解码当前token块为文本
        chunk_text = tokenizer.decode([id for _, id in chunk_ids])
        # 提取文档索引信息
        doc_indices = list({doc_idx for doc_idx, _ in chunk_ids})
        # 创建包含元数据的文本块
        result.append(TextChunk(chunk_text, doc_indices, len(chunk_ids)))
        
        # 检查是否到达文本末尾
        if cur_idx == len(input_ids):
            break
        
        # 移动滑动窗口, 保持重叠
        start_idx += tokenizer.tokens_per_chunk - tokenizer.chunk_overlap
        cur_idx = min(start_idx + tokenizer.tokens_per_chunk, len(input_ids))
        chunk_ids = input_ids[start_idx:cur_idx]

    return result
