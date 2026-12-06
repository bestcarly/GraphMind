"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于PDF文档格式文件的加载和预处理, 提供多库支持的文本提取、元数据解析和异步文档处理功能.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import logging
from io import BytesIO
from pathlib import Path
from typing import Any

import pandas as pd

from azathoth.config.models.input_config import InputConfig
from azathoth.index.input.util import load_files
from azathoth.index.utils.hashing import gen_sha512_hash
from azathoth.logger.base import ProgressLogger
from azathoth.storage.pipeline_storage import PipelineStorage

log = logging.getLogger(__name__)  # 标准Python日志记录器, 用于技术调试信息

# 尝试导入PDF处理库, 按优先级排序
PDF_LIBRARY = None
PDF_AVAILABLE = False

try:
    import pdfplumber
    PDF_LIBRARY = "pdfplumber"
    PDF_AVAILABLE = True
    log.info("Using pdfplumber for PDF processing")
except ImportError:
    try:
        import PyPDF2
        PDF_LIBRARY = "pypdf2"
        PDF_AVAILABLE = True
        log.info("Using PyPDF2 for PDF processing")
    except ImportError:
        try:
            import fitz  # PyMuPDF
            PDF_LIBRARY = "pymupdf"
            PDF_AVAILABLE = True
            log.info("Using PyMuPDF for PDF processing")
        except ImportError:
            PDF_AVAILABLE = False
            log.warning(
                "No PDF library found. Install one of: "
                "pip install pdfplumber (recommended) | "
                "pip install PyPDF2 | "
                "pip install PyMuPDF"
            )

# OCR支持检查
OCR_AVAILABLE = False
try:
    import pytesseract
    from PIL import Image
    OCR_AVAILABLE = True
    log.info("OCR support available via pytesseract")
except ImportError:
    log.info("OCR not available. Install with: pip install pytesseract pillow")


def extract_text_with_pdfplumber(file_bytes: bytes) -> tuple[str, dict[str, Any]]:
    """
    使用pdfplumber库提取PDF文本和元数据.
    
    该函数使用pdfplumber库处理PDF文件, 提供以下功能:
    1. 提取PDF文档的文本内容;
    2. 提取PDF文档的表格内容;
    3. 获取PDF文档的元数据信息;
    4. 按页面组织提取的内容.
    
    参数:
        file_bytes (bytes): PDF文件的二进制内容.
        
    返回:
        tuple[str, Dict[str, Any]]: 返回(提取的文本内容, 元数据字典)的元组.
    """
    import pdfplumber
    
    full_text = []
    tables_text = []
    metadata = {}
    
    # 使用pdfplumber打开PDF文件
    with pdfplumber.open(BytesIO(file_bytes)) as pdf:
        # 提取PDF文档元数据
        if pdf.metadata:
            metadata.update(pdf.metadata)
        
        metadata["page_count"] = len(pdf.pages)
        
        # 逐页提取文本和表格内容
        for page_num, page in enumerate(pdf.pages, 1):
            # 提取页面文本内容
            page_text = page.extract_text()
            if page_text:
                full_text.append(f"=== Page {page_num} ===\n{page_text}")
            
            # 提取页面表格内容
            tables = page.extract_tables()
            if tables:
                for table_num, table in enumerate(tables, 1):
                    # 将表格行转换为文本格式
                    table_text = "\n".join([" | ".join(row) for row in table if row])
                    if table_text.strip():
                        tables_text.append(f"=== Page {page_num} Table {table_num} ===\n{table_text}")
    
    # 合并文本和表格内容
    combined_text = "\n\n".join(full_text)
    if tables_text:
        combined_text += "\n\n" + "\n\n".join(tables_text)
    
    return combined_text, metadata


def extract_text_with_pypdf2(file_bytes: bytes) -> tuple[str, dict[str, Any]]:
    """
    使用PyPDF2库提取PDF文本和元数据.
    
    该函数使用PyPDF2库处理PDF文件, 提供以下功能:
    1. 提取PDF文档的文本内容;
    2. 获取PDF文档的元数据信息;
    3. 按页面组织提取的内容;
    4. 处理PDF解析异常.
    
    参数:
        file_bytes (bytes): PDF文件的二进制内容.
        
    返回:
        tuple[str, Dict[str, Any]]: 返回(提取的文本内容, 元数据字典)的元组.
    """
    import PyPDF2
    
    full_text = []
    metadata = {}
    
    # 创建PDF读取器对象
    pdf_reader = PyPDF2.PdfReader(BytesIO(file_bytes))
    
    # 提取PDF文档元数据
    if pdf_reader.metadata:
        for key, value in pdf_reader.metadata.items():
            # 清理元数据键名, 移除特殊字符
            clean_key = key.replace("/", "").lower()
            metadata[clean_key] = str(value) if value else ""
    
    metadata["page_count"] = len(pdf_reader.pages)
    
    # 逐页提取文本内容
    for page_num, page in enumerate(pdf_reader.pages, 1):
        try:
            page_text = page.extract_text()
            if page_text.strip():
                full_text.append(f"=== Page {page_num} ===\n{page_text}")
        except (ValueError, TypeError) as e:
            log.warning("Failed to extract text from page %d: %s", page_num, str(e))
    
    return "\n\n".join(full_text), metadata


def extract_text_with_pymupdf(file_bytes: bytes) -> tuple[str, dict[str, Any]]:
    """
    使用PyMuPDF库提取PDF文本和元数据.
    
    该函数使用PyMuPDF库处理PDF文件, 提供以下功能:
    1. 提取PDF文档的文本内容;
    2. 获取PDF文档的元数据信息;
    3. 按页面组织提取的内容;
    4. 高效的PDF处理性能.
    
    参数:
        file_bytes (bytes): PDF文件的二进制内容.
        
    返回:
        tuple[str, Dict[str, Any]]: 返回(提取的文本内容, 元数据字典)的元组.
    """
    import fitz
    
    full_text = []
    metadata = {}
    
    # 使用PyMuPDF打开PDF文档
    doc = fitz.open(stream=file_bytes, filetype="pdf")
    
    # 提取PDF文档元数据
    doc_metadata = doc.metadata
    if doc_metadata:
        metadata.update(doc_metadata)
    
    metadata["page_count"] = doc.page_count
    
    # 逐页提取文本内容
    for page_num in range(doc.page_count):
        page = doc[page_num]
        page_text = page.get_text()
        if page_text.strip():
            full_text.append(f"=== Page {page_num + 1} ===\n{page_text}")
    
    # 关闭文档以释放资源
    doc.close()
    return "\n\n".join(full_text), metadata


def extract_text_from_pdf(file_bytes: bytes) -> tuple[str, dict[str, Any]]:
    """
    从PDF文件中提取文本内容和元数据.
    
    该函数根据可用的PDF处理库选择合适的提取方法:
    1. 优先使用pdfplumber (推荐);
    2. 其次使用PyPDF2;
    3. 最后使用PyMuPDF.
    
    参数:
        file_bytes (bytes): PDF文件的字节内容.
        
    返回:
        tuple[str, Dict[str, Any]]: 返回(提取的文本内容, 元数据字典)的元组.
        
    异常:
        ImportError: 当没有可用的PDF处理库时抛出.
    """
    if PDF_LIBRARY == "pdfplumber":
        return extract_text_with_pdfplumber(file_bytes)
    if PDF_LIBRARY == "pypdf2":
        return extract_text_with_pypdf2(file_bytes)
    if PDF_LIBRARY == "pymupdf":
        return extract_text_with_pymupdf(file_bytes)
    error_msg = "No PDF processing library available"
    raise ImportError(error_msg)


def extract_metadata_from_pdf(raw_metadata: dict[str, Any]) -> dict[str, Any]:
    """
    处理和规范化PDF元数据.
    
    该函数对PDF原始元数据进行标准化处理:
    1. 统一元数据字段名称;
    2. 清理特殊字符和格式;
    3. 保留重要的元数据信息;
    4. 处理不同PDF库的元数据格式差异.
    
    参数:
        raw_metadata (Dict[str, Any]): 原始元数据字典.
        
    返回:
        Dict[str, Any]: 处理后的标准化元数据字典.
    """
    processed_metadata = {}
    
    # 常见的PDF元数据字段映射表
    field_mapping = {
        "title": "document_title",
        "author": "author",
        "subject": "subject",
        "creator": "creator",
        "producer": "producer",
        "keywords": "keywords",
        "creation_date": "document_created",
        "modification_date": "document_modified",
        "creationdate": "document_created",
        "moddate": "document_modified",
        "page_count": "page_count"
    }
    
    # 处理每个元数据字段
    for raw_key, value in raw_metadata.items():
        # 统一键名格式, 移除特殊字符
        normalized_key = str(raw_key).lower().replace("/", "").replace(" ", "_")
        
        if normalized_key in field_mapping:
            # 使用标准化的字段名
            processed_key = field_mapping[normalized_key]
            processed_metadata[processed_key] = str(value) if value else ""
        else:
            # 保留其他元数据, 添加pdf_前缀
            processed_metadata[f"pdf_{normalized_key}"] = str(value) if value else ""
    
    return processed_metadata


async def load_pdf(
    config: InputConfig,
    progress: ProgressLogger | None,
    storage: PipelineStorage,
) -> pd.DataFrame:
    """
    从指定目录异步加载PDF文档格式的输入文件.
    
    该函数读取配置指定目录下的所有PDF文件, 对每个文件进行以下处理:
    1. 检查PDF处理库的可用性;
    2. 异步读取PDF文件内容;
    3. 提取PDF文本和元数据;
    4. 生成唯一文档ID;
    5. 处理异常情况和错误恢复.
    
    参数:
        config (InputConfig): 输入配置对象, 包含基础目录、文件过滤等设置.
        progress (ProgressLogger | None): 进度日志记录器, 用于显示加载进度(可选).
        storage (PipelineStorage): 流水线存储对象, 用于文件访问和元数据获取.
        
    返回:
        pd.DataFrame: 包含文档内容和元数据的DataFrame, 每行代表一个文档.
        
    异常:
        ImportError: 当没有可用的PDF处理库时抛出.
        ValueError: 当没有找到PDF文件时抛出.
    """
    # 检查PDF处理库的可用性
    if not PDF_AVAILABLE:
        error_msg = (
            "No PDF processing library available. Install one of: "
            "pip install pdfplumber (recommended) | "
            "pip install PyPDF2 | "
            "pip install PyMuPDF"
        )
        raise ImportError(error_msg)
    
    log.info("Loading PDF documents from %s using %s", config.base_dir, PDF_LIBRARY)

    async def load_file(path: str, group: dict | None = None) -> pd.DataFrame:
        """
        异步加载单个PDF文档文件的内部函数.
        
        参数:
            path (str): PDF文档文件的存储路径.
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
            
            # 提取PDF文本和原始元数据
            text_content, raw_metadata = extract_text_from_pdf(file_bytes)
            
            # 检查文本内容是否为空
            if not text_content.strip():
                log.warning("No text content found in PDF: %s", path)
                if OCR_AVAILABLE:
                    log.info("Consider using OCR for scanned PDFs")
                text_content = ""
            
            # 处理和标准化元数据
            pdf_metadata = extract_metadata_from_pdf(raw_metadata)
            
            # 构建数据行, 合并所有信息
            new_item = {
                **group,  # 分组标识信息
                "text": text_content,
                "title": pdf_metadata.get("document_title") or str(Path(path).stem),
                "creation_date": await storage.get_creation_date(path),
                **pdf_metadata  # 包含所有提取的元数据
            }
            
            # 基于关键字段生成唯一文档ID
            new_item["id"] = gen_sha512_hash(new_item, ["text", "title", "creation_date"])
            
            # 记录成功加载的文档信息
            log.info(
                "Successfully loaded PDF document: %s (pages: %d, chars: %d, library: %s)",
                path,
                int(pdf_metadata.get("page_count", 0)),
                len(text_content),
                PDF_LIBRARY
            )
            
            return pd.DataFrame([new_item])
            
        except Exception as e:
            # 记录加载失败的错误信息
            log.exception("Failed to load PDF document %s", path)
            # 返回包含错误信息的DataFrame以保持一致性
            return pd.DataFrame([{
                **group,
                "text": "",
                "title": str(Path(path).stem),
                "creation_date": await storage.get_creation_date(path),
                "id": gen_sha512_hash({"path": path}, ["path"]),
                "error": f"Failed to load: {e}",
                "pdf_library": PDF_LIBRARY
            }])

    # 调用通用文件加载器, 传入PDF文档加载函数
    return await load_files(load_file, config, storage, progress)