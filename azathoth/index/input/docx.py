"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于Word文档格式(.docx)文件的加载和预处理, 提供文本提取、元数据解析和异步文档处理功能.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import logging
from io import BytesIO
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pandas as pd

from azathoth.config.models.input_config import InputConfig
from azathoth.index.input.util import load_files
from azathoth.index.utils.hashing import gen_sha512_hash
from azathoth.logger.base import ProgressLogger
from azathoth.storage.pipeline_storage import PipelineStorage

log = logging.getLogger(__name__)  # 标准Python日志记录器, 用于技术调试信息

if TYPE_CHECKING:
    from docx.document import Document as DocumentType

try:
    from docx import Document
    DOCX_AVAILABLE = True  # Word文档处理库可用标志
except ImportError:
    DOCX_AVAILABLE = False  # Word文档处理库不可用
    log.warning("python-docx library not found. Install with: pip install python-docx")


def extract_text_from_docx(doc: "DocumentType") -> str:
    """
    从Word文档中提取所有文本内容.
    
    该函数遍历Word文档的所有结构元素, 提取文本内容:
    1. 提取所有段落的文本内容;
    2. 提取所有表格的文本内容;
    3. 合并并格式化提取的文本.
    
    参数:
        doc (DocumentType): python-docx Document对象, 已加载的Word文档.
        
    返回:
        str: 提取的完整文本内容, 段落间用双换行符分隔.
    """
    full_text = []
    
    # 提取段落文本, 跳过空段落
    full_text.extend(
        paragraph.text.strip()
        for paragraph in doc.paragraphs
        if paragraph.text.strip()
    )
    
    # 提取表格文本, 按行处理
    for table in doc.tables:
        for row in table.rows:
            # 提取每个单元格的文本
            row_text = [
                cell.text.strip()
                for cell in row.cells
                if cell.text.strip()
            ]
            # 将单元格文本用分隔符连接
            if row_text:
                full_text.append(" | ".join(row_text))
    
    # 将所有文本段落用双换行符连接
    return "\n\n".join(full_text)


def extract_metadata_from_docx(doc: "DocumentType") -> dict[str, Any]:
    """
    从Word文档中提取元数据信息.
    
    该函数从Word文档的核心属性中提取元数据, 包括:
    1. 基本属性: 标题、作者、主题、关键词等;
    2. 时间属性: 创建时间、修改时间、打印时间等;
    3. 统计信息: 版本号、段落数量、表格数量等.
    
    参数:
        doc (DocumentType): python-docx Document对象, 已加载的Word文档.
        
    返回:
        Dict[str, Any]: 包含文档元数据的字典, 键为属性名, 值为对应的属性值.
    """
    core_props = doc.core_properties
    metadata = {}
    
    # 基本属性提取
    if core_props.title:
        metadata["document_title"] = core_props.title
    if core_props.author:
        metadata["author"] = core_props.author
    if core_props.subject:
        metadata["subject"] = core_props.subject
    if core_props.keywords:
        metadata["keywords"] = core_props.keywords
    if core_props.comments:
        metadata["comments"] = core_props.comments
    if core_props.last_modified_by:
        metadata["last_modified_by"] = core_props.last_modified_by
    
    # 时间属性提取, 转换为ISO格式
    if core_props.created:
        metadata["document_created"] = core_props.created.isoformat()
    if core_props.modified:
        metadata["document_modified"] = core_props.modified.isoformat()
    if core_props.last_printed:
        metadata["last_printed"] = core_props.last_printed.isoformat()
    
    # 统计信息提取
    if hasattr(core_props, "revision"):
        metadata["revision"] = core_props.revision
    
    # 文档结构信息统计
    metadata["paragraph_count"] = len(doc.paragraphs)
    metadata["table_count"] = len(doc.tables)
    
    return metadata


async def load_docx(
    config: InputConfig,
    progress: ProgressLogger | None,
    storage: PipelineStorage,
) -> pd.DataFrame:
    """
    从指定目录异步加载Word文档格式的输入文件.
    
    该函数读取配置指定目录下的所有.docx文件, 对每个文件进行以下处理:
    1. 检查python-docx库的可用性;
    2. 异步读取文档文件内容;
    3. 提取文档文本和元数据;
    4. 生成唯一文档ID;
    5. 处理异常情况和错误恢复.
    
    参数:
        config (InputConfig): 输入配置对象, 包含基础目录、文件过滤等设置.
        progress (ProgressLogger | None): 进度日志记录器, 用于显示加载进度(可选).
        storage (PipelineStorage): 流水线存储对象, 用于文件访问和元数据获取.
        
    返回:
        pd.DataFrame: 包含文档内容和元数据的DataFrame, 每行代表一个文档.
        
    异常:
        ImportError: 当python-docx库未安装时抛出.
        ValueError: 当没有找到Word文档文件时抛出.
    """
    # 检查python-docx库的可用性
    if not DOCX_AVAILABLE:
        error_msg = (
            "python-docx library is required for Word document support. "
            "Install with: pip install python-docx"
        )
        raise ImportError(error_msg)
    
    log.info("Loading Word documents from %s", config.base_dir)

    async def load_file(path: str, group: dict | None = None) -> pd.DataFrame:
        """
        异步加载单个Word文档文件的内部函数.
        
        参数:
            path (str): Word文档文件的存储路径.
            group (dict | None): 分组元数据字典, 用于添加额外的标识列(可选).
        
        返回:
            pd.DataFrame: 处理后的文档数据, 包含文本内容和元数据信息.
        """
        # 处理分组元数据, 确保group不为None
        if group is None:
            group = {}
        
        try:
            # 异步获取文件二进制内容
            file_bytes = await storage.get(path, as_bytes=True)
            
            # 使用BytesIO创建文档对象, 避免临时文件
            doc_stream = BytesIO(file_bytes)
            doc = Document(doc_stream)
            
            # 提取文档的完整文本内容
            text_content = extract_text_from_docx(doc)
            
            # 检查文本内容是否为空
            if not text_content.strip():
                log.warning("No text content found in document: %s", path)
                text_content = ""
            
            # 提取文档元数据信息
            doc_metadata = extract_metadata_from_docx(doc)
            
            # 构建数据行, 合并所有信息
            new_item = {
                **group,  # 分组标识信息
                "text": text_content,
                "title": doc_metadata.get("document_title") or str(Path(path).stem),
                "creation_date": await storage.get_creation_date(path),
                **doc_metadata  # 包含所有提取的元数据
            }
            
            # 基于关键字段生成唯一文档ID
            new_item["id"] = gen_sha512_hash(new_item, ["text", "title", "creation_date"])
            
            # 记录成功加载的文档信息
            log.info(
                "Successfully loaded Word document: %s (paragraphs: %d, tables: %d, chars: %d)",
                path,
                doc_metadata.get("paragraph_count", 0),
                doc_metadata.get("table_count", 0),
                len(text_content)
            )
            
            return pd.DataFrame([new_item])
            
        except Exception as e:
            # 记录加载失败的错误信息
            log.exception("Failed to load Word document %s", path)
            # 返回包含错误信息的DataFrame以保持一致性
            error_msg = f"Failed to load: {e!s}"
            return pd.DataFrame([{
                **group,
                "text": "",
                "title": str(Path(path).stem),
                "creation_date": await storage.get_creation_date(path),
                "id": gen_sha512_hash({"path": path}, ["path"]),
                "error": error_msg
            }])

    # 调用通用文件加载器, 传入Word文档加载函数
    return await load_files(load_file, config, storage, progress)