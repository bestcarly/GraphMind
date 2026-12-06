"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于创建基础文本单元的工作流实现,负责将原始文档按照指定策略分块处理,为后续的实体抽取和图谱构建奠定基础.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import json
from typing import Any, cast

import pandas as pd

from azathoth.callbacks.workflow_callbacks import WorkflowCallbacks
from azathoth.config.models.chunking_config import ChunkStrategyType
from azathoth.config.models.graph_rag_config import GraphRagConfig
from azathoth.index.operations.chunk_text.chunk_text import chunk_text
from azathoth.index.operations.chunk_text.strategies import get_encoding_fn
from azathoth.index.typing.context import PipelineRunContext
from azathoth.index.typing.workflow import WorkflowFunctionOutput
from azathoth.index.utils.hashing import gen_sha512_hash
from azathoth.logger.progress import Progress
from azathoth.utils.storage import load_table_from_storage, write_table_to_storage


async def run_workflow(
    config: GraphRagConfig,
    context: PipelineRunContext,
) -> WorkflowFunctionOutput:
    """
    转换基础文本单元的所有步骤.
    
    该工作流负责:
    1. 从存储中加载原始文档数据;
    2. 根据配置的分块策略对文档进行切分;
    3. 生成基础文本单元并保存到存储.
    
    参数:
        config (GraphRagConfig): 图形RAG配置对象,包含分块相关配置.
        context (PipelineRunContext): 流水线运行上下文,包含存储、回调等.
    
    返回:
        WorkflowFunctionOutput: 包含处理后的文本单元数据的工作流输出.
    """
    documents = await load_table_from_storage("documents", context.storage)

    chunks = config.chunks

    output = create_base_text_units(
        documents,
        context.callbacks,
        chunks.group_by_columns,
        chunks.size,
        chunks.overlap,
        chunks.encoding_model,
        strategy=chunks.strategy,
        prepend_metadata=chunks.prepend_metadata,
        chunk_size_includes_metadata=chunks.chunk_size_includes_metadata,
    )

    await write_table_to_storage(output, "text_units", context.storage)

    return WorkflowFunctionOutput(result=output)


def create_base_text_units(
    documents: pd.DataFrame,
    callbacks: WorkflowCallbacks,
    group_by_columns: list[str],
    size: int,
    overlap: int,
    encoding_model: str,
    strategy: ChunkStrategyType,
    prepend_metadata: bool = False,
    chunk_size_includes_metadata: bool = False,
) -> pd.DataFrame:
    """
    创建基础文本单元的核心处理函数.
    
    该函数执行以下步骤:
    1. 按ID排序文档数据;
    2. 根据分组列对文档进行聚合;
    3. 对每个分组的文本进行分块处理;
    4. 处理元数据预添加(可选);
    5. 生成唯一ID和token计数;
    6. 返回处理后的文本单元DataFrame.
    
    参数:
        documents (pd.DataFrame): 原始文档数据框,包含id、text等列.
        callbacks (WorkflowCallbacks): 工作流回调对象,用于进度报告.
        group_by_columns (list[str]): 用于分组的列名列表.
        size (int): 每个文本块的最大token数量.
        overlap (int): 相邻文本块之间的重叠token数量.
        encoding_model (str): 用于token计算的编码模型名称.
        strategy (ChunkStrategyType): 文本分块策略类型.
        prepend_metadata (bool): 是否在每个块前添加元数据,默认False.
        chunk_size_includes_metadata (bool): 块大小是否包含元数据token,默认False.
    
    返回:
        pd.DataFrame: 包含分块后文本单元的数据框,包含document_ids、text、n_tokens等列.
    """
    # 按ID排序文档
    sort = documents.sort_values(by=["id"], ascending=[True])

    # 创建文本与ID的组合列
    sort["text_with_ids"] = list(
        zip(*[sort[col] for col in ["id", "text"]], strict=True)
    )

    # 初始化进度报告
    callbacks.progress(Progress(percent=0))

    # 设置聚合字典
    agg_dict = {"text_with_ids": list}
    if "metadata" in documents:
        agg_dict["metadata"] = "first"  # type: ignore

    # 按指定列分组聚合
    aggregated = (
        (
            sort.groupby(group_by_columns, sort=False)
            if len(group_by_columns) > 0
            else sort.groupby(lambda _x: True)
        )
        .agg(agg_dict)
        .reset_index()
    )
    aggregated.rename(columns={"text_with_ids": "texts"}, inplace=True)

    def chunker(row: dict[str, Any]) -> Any:
        """
        对单行数据进行分块处理的内部函数.
        
        处理元数据预添加、分块、token计算等操作.
        """
        line_delimiter = ".\n"
        metadata_str = ""
        metadata_tokens = 0

        # 处理元数据预添加
        if prepend_metadata and "metadata" in row:
            metadata = row["metadata"]
            if isinstance(metadata, str):
                metadata = json.loads(metadata)
            if isinstance(metadata, dict):
                metadata_str = (
                    line_delimiter.join(f"{k}: {v}" for k, v in metadata.items())
                    + line_delimiter
                )

            # 计算元数据token数量
            if chunk_size_includes_metadata:
                encode, _ = get_encoding_fn(encoding_model)
                metadata_tokens = len(encode(metadata_str))
                if metadata_tokens >= size:
                    message = "元数据标记超过了每个块的最大标记数。请增加每个块的标记数。"
                    raise ValueError(message)

        # 执行文本分块
        chunked = chunk_text(
            pd.DataFrame([row]).reset_index(drop=True),
            column="texts",
            size=size - metadata_tokens,
            overlap=overlap,
            encoding_model=encoding_model,
            strategy=strategy,
            callbacks=callbacks,
        )[0]

        # 在每个块前添加元数据,如果启用.
        if prepend_metadata:
            for index, chunk in enumerate(chunked):
                if isinstance(chunk, str):
                    chunked[index] = metadata_str + chunk
                else:
                    chunked[index] = (
                        (chunk[0], metadata_str + chunk[1], chunk[2]) if chunk else None
                    )

        row["chunks"] = chunked
        return row

    # 应用分块函数到每一行
    aggregated = aggregated.apply(lambda row: chunker(row), axis=1)

    # 展开chunks列,每个chunk成为单独的行
    aggregated = cast("pd.DataFrame", aggregated[[*group_by_columns, "chunks"]])
    aggregated = aggregated.explode("chunks")
    aggregated.rename(
        columns={
            "chunks": "chunk",
        },
        inplace=True,
    )
    
    # 生成唯一ID
    aggregated["id"] = aggregated.apply(
        lambda row: gen_sha512_hash(row, ["chunk"]), axis=1
    )
    
    # 解析chunk数据到单独的列
    aggregated[["document_ids", "chunk", "n_tokens"]] = pd.DataFrame(
        aggregated["chunk"].tolist(), index=aggregated.index
    )
    
    # 重命名列以便下游使用
    aggregated.rename(columns={"chunk": "text"}, inplace=True)

    # 过滤掉空文本并重置索引
    return cast(
        "pd.DataFrame", aggregated[aggregated["text"].notna()].reset_index(drop=True)
    )
