"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于Azathoth提示调优输入数据加载与分块处理。
主要功能包括：文档加载、文本分块、文档采样和嵌入向量处理。

作者:yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import numpy as np
import pandas as pd

from azathoth.cache.noop_pipeline_cache import NoopPipelineCache
from azathoth.callbacks.noop_workflow_callbacks import NoopWorkflowCallbacks
from azathoth.config.models.graph_rag_config import GraphRagConfig
from azathoth.index.input.factory import create_input
from azathoth.index.operations.embed_text.strategies.openai import (
    run as run_embed_text,
)
from azathoth.index.workflows.create_base_text_units import create_base_text_units
from azathoth.logger.base import ProgressLogger
from azathoth.prompt_tune.defaults import (
    LIMIT,
    N_SUBSET_MAX,
    K,
)
from azathoth.prompt_tune.types import DocSelectionType


def _sample_chunks_from_embeddings(
    text_chunks: pd.DataFrame,
    embeddings: np.ndarray[float, np.dtype[np.float_]],
    k: int = K,
) -> pd.DataFrame:
    """
    基于嵌入向量的相似度从文本块中智能采样。
    
    该函数使用向量空间中的距离计算来选择最具代表性的文本块：
    1. 计算所有嵌入向量的中心点（质心）
    2. 计算每个文本块到中心点的欧氏距离
    3. 选择距离最近的 k 个文本块作为代表性样本
    
    这种方法确保选择的文本块能够代表整个文档集合的语义特征，
    而不是随机选择，从而提高后续提示词生成的质量。
    
    Args:
        text_chunks (pd.DataFrame): 包含文本块数据的DataFrame，必须包含'text'列
        embeddings (np.ndarray): 对应文本块的嵌入向量数组，形状为[n_chunks, embedding_dim]
        k (int, optional): 要采样的文本块数量，默认为K常量值
    
    Returns:
        pd.DataFrame: 采样后的文本块DataFrame，包含最具代表性的k个文本块
    
    Raises:
        ValueError: 当k大于可用文本块数量时
        IndexError: 当embeddings数组长度与text_chunks不匹配时
    """
    # 计算所有嵌入向量的中心点（质心）
    # 这个中心点代表了文档集合的"平均"语义位置
    center = np.mean(embeddings, axis=0)
    
    # 计算每个嵌入向量到中心点的欧氏距离
    # 距离越小，表示该文本块越接近整体的语义中心
    distances = np.linalg.norm(embeddings - center, axis=1)
    
    # 按距离升序排序，获取距离中心点最近的k个文本块的索引
    # 这些文本块最能代表整个文档集合的语义特征
    nearest_indices = np.argsort(distances)[:k]

    # 返回采样后的文本块
    return text_chunks.iloc[nearest_indices]


async def load_docs_in_chunks(
    root: str,
    config: GraphRagConfig,
    select_method: DocSelectionType,
    limit: int,
    logger: ProgressLogger,
    chunk_size: int,
    overlap: int,
    n_subset_max: int = N_SUBSET_MAX,
    k: int = K,
) -> list[str]:
    """
    加载文档并将其分块处理，用于提示词生成的数据准备。
    
    这是 prompt-tune 模块的核心数据处理函数，完成以下主要任务：
    1. 从项目根目录加载原始文档数据
    2. 将文档切分为指定大小的文本块
    3. 根据选择方法对文本块进行采样
    4. 为自动选择方法生成嵌入向量并进行智能筛选
    5. 格式化输出以防止解析错误
    
    支持三种文档选择策略：
    - TOP: 选择前N个文本块（按原始顺序）
    - RANDOM: 随机选择N个文本块
    - AUTO: 基于嵌入向量相似度智能选择最具代表性的文本块
    
    Args:
        root (str): 项目根目录路径，包含input目录和配置文件
        config (GraphRagConfig): Azathoth配置对象，包含分块、嵌入等配置参数
        select_method (DocSelectionType): 文档选择方法枚举值
            - TOP: 选择前limit个文档
            - RANDOM: 随机选择limit个文档  
            - AUTO: 基于嵌入向量智能选择
        limit (int): 最大文档数量限制，用于控制处理的文本块数量
        logger (ProgressLogger): 进度日志记录器，用于输出处理状态
        chunk_size (int): 单个文本块的目标大小（以token为单位）
        overlap (int): 相邻文本块之间的重叠token数量，确保语义连续性
        n_subset_max (int, optional): AUTO方法中用于生成嵌入的最大文本块数量，
                                     默认为N_SUBSET_MAX，用于控制计算成本
        k (int, optional): AUTO方法中最终选择的文本块数量，默认为K常量值
    
    Returns:
        list[str]: 处理后的文本块列表，每个元素为一个文本块字符串。
                  文本中的花括号已被转义，防止str.format()解析LaTeX时出错
    
    Raises:
        ValueError: 当AUTO方法中k值无效时（k <= 0）
        ConfigError: 当配置文件缺失或格式错误时
        IOError: 当无法读取输入文件时
    """
    # 获取嵌入模型的配置设置
    # 这些设置将用于AUTO选择方法中的向量嵌入生成
    embeddings_llm_settings = config.get_language_model_config(
        config.embed_text.model_id
    )
    
    # 从项目根目录加载原始文档数据
    # create_input会根据配置自动识别并加载各种格式的输入文件
    dataset = await create_input(config.input, logger, root)
    
    # 获取文本分块的配置参数
    chunk_config = config.chunks
    
    # 将原始文档切分为文本块
    # 这是文档处理的核心步骤，将长文档分解为可管理的小块
    chunks_df = create_base_text_units(
        documents=dataset,  # 输入的原始文档数据
        callbacks=NoopWorkflowCallbacks(),  # 空回调，不执行额外操作
        group_by_columns=chunk_config.group_by_columns,  # 分组列，用于保持相关内容在一起
        size=chunk_size,  # 每个文本块的目标大小（token数）
        overlap=overlap,  # 相邻文本块的重叠量，确保语义连续性
        encoding_model=chunk_config.encoding_model,  # 用于token计算的编码模型
        strategy=chunk_config.strategy,  # 分块策略（如按句子、段落等）
        prepend_metadata=chunk_config.prepend_metadata,  # 是否在文本块前添加元数据
        chunk_size_includes_metadata=chunk_config.chunk_size_includes_metadata,  # 大小计算是否包含元数据
    )

    # 验证并调整限制参数
    # 确保limit在合理范围内，防止超出可用文档数量
    if limit <= 0 or limit > len(chunks_df):
        logger.warning(f"Limit out of range, using default number of chunks: {LIMIT}")  # noqa: G004
        limit = LIMIT

    # 根据选择方法对文本块进行采样
    if select_method == DocSelectionType.TOP:
        # TOP方法：选择前limit个文本块
        # 适用于文档按重要性或时间排序的情况
        chunks_df = chunks_df[:limit]
        
    elif select_method == DocSelectionType.RANDOM:
        # RANDOM方法：随机选择limit个文本块
        # 适用于需要文档多样性的情况
        chunks_df = chunks_df.sample(n=limit)
        
    elif select_method == DocSelectionType.AUTO:
        # AUTO方法：基于嵌入向量的智能选择
        # 这是最复杂但也最有效的选择方法
        
        # 验证k参数的有效性
        if k is None or k <= 0:
            msg = "k must be an integer > 0"
            raise ValueError(msg)

        # 第一步：从所有文本块中随机采样用于生成嵌入
        # 限制为n_subset_max个以控制计算成本
        sampled_text_chunks = chunks_df.sample(n=min(n_subset_max, len(chunks_df)))[
            "text"
        ].tolist()

        # 第二步：为采样的文本块生成嵌入向量
        # 嵌入向量将文本转换为高维数值表示，便于计算语义相似度
        embedding_results = await run_embed_text(
            sampled_text_chunks,  # 要嵌入的文本块列表
            callbacks=NoopWorkflowCallbacks(),  # 空回调
            cache=NoopPipelineCache(),  # 空缓存，不缓存结果
            args={
                "llm": embeddings_llm_settings.model_dump(),  # LLM模型配置
                "num_threads": embeddings_llm_settings.concurrent_requests,  # 并发请求数
                "batch_size": config.embed_text.batch_size,  # 批处理大小
                "batch_max_tokens": config.embed_text.batch_max_tokens,  # 批处理最大token数
            },
        )
        
        # 第三步：将嵌入结果转换为numpy数组以便进行数值计算
        embeddings = np.array(embedding_results.embeddings)
        
        # 第四步：基于嵌入向量的相似度选择最具代表性的文本块
        chunks_df = _sample_chunks_from_embeddings(chunks_df, embeddings, k=k)

    # 最后处理：将DataFrame转换为字符串列表，并进行格式化
    # 这是为了防止后续使用str.format()时LaTeX语法引起的解析错误
    return [
        # 转义花括号：{ -> {{, } -> }}
        # 这样做是为了防止在markdown文件中的LaTeX公式导致str.format()函数中断
        # 例如：原始文本 "公式 {x^2 + y^2 = z^2}" 会变成 "公式 {{x^2 + y^2 = z^2}}"
        i.replace("{", "{{").replace("}", "}}")
        for i in chunks_df["text"]  # 提取所有文本块的文本内容
    ]
