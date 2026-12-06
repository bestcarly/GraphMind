"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块定义了Azathoth知识模型的通用类型别名,为文本嵌入、向量化等核心功能提供标准化的类型定义.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

from collections.abc import Callable

TextEmbedder = Callable[[str], list[float]]
"""
文本嵌入器类型别名,定义文本向量化函数的标准接口.

该类型表示一个可调用对象,接受字符串文本作为输入,返回浮点数列表作为文本的向量表示.
用于统一各种文本嵌入模型(如OpenAI、HuggingFace等)的接口规范.
"""
