"""
Copyright (c) 2025 yanguangshun. All rights reserved.

提示词调优API,提供生成提示词的功能。

此API提供对Azathoth提示词调优功能的访问,允许外部应用程序
连接到Azathoth并从私有数据生成提示词。

作者: yanguangshun AI助手: 柳诗言
最后修改时间: 2025-09-07
"""

import time
from azathoth.config.defaults import azathoth_config_defaults
from azathoth.prompt_tune.defaults import MAX_TOKEN_COUNT
from azathoth.prompt_tune.types import DocSelectionType
from azathoth.core.logging import BusinessLogger


async def tune_prompts_with_core(
    root: str,
    config_path: str | None = None,
    domain: str | None = None,
    language: str | None = None,
    selection_method: DocSelectionType = DocSelectionType.RANDOM,
    limit: int = 15,
    max_tokens: int = MAX_TOKEN_COUNT,
    chunk_size: int = azathoth_config_defaults.chunks.size,
    overlap: int = azathoth_config_defaults.chunks.overlap,
    discover_entity_types: bool = True,
    output_path: str | None = None,
    n_subset_max: int = 300,
    k: int = 15,
    min_examples_required: int = 2,
) -> dict:
    """
    使用核心业务层进行提示词调优的API适配器函数.
    
    这个函数作为Web API和核心业务层之间的适配器.
    提供更友好的API接口和错误处理.
    
    Args:
        root: 项目根目录
        config_path: 配置文件路径
        domain: 领域名称
        language: 语言设置
        selection_method: 文档选择方法
        limit: 文档数量限制
        max_tokens: 最大token数
        chunk_size: 分块大小
        overlap: 重叠大小
        discover_entity_types: 是否发现实体类型
        output_path: 输出路径
        n_subset_max: 最大子集数量
        k: K值参数
        min_examples_required: 最小示例需求数
        
    Returns
    -------
        dict: 包含调优结果的字典
        {
            "success": bool,
            "extract_graph_prompt": str,
            "entity_summarization_prompt": str,
            "community_summarization_prompt": str,
            "domain": str,
            "language": str,
            "persona": str,
            "execution_time": float,
            "details": dict,
            "error_message": str  # 仅在失败时存在
        }
    """
    start_time = time.time()
    logger = None
    
    try:
        # 初始化API层日志
        logger = BusinessLogger("prompt-tune", root)
        
        # 记录API请求开始
        logger.info("==========API层: 提示词调优请求==========")
        logger.info(f"接收调优请求: root={root}, domain={domain}, language={language}")
        logger.log_technical_detail(f"API参数: 文档限制={limit}, 最大tokens={max_tokens}, 分块大小={chunk_size}")
        logger.log_technical_detail(f"选择方法={selection_method}, 发现实体类型={discover_entity_types}")
        
        # 记录导入核心模块
        logger.log_progress_start("Importing core modules")
        step_start = time.time()
        # 导入核心业务层 - 使用新的PromptTuneManager代替旧版PromptTuner
        from azathoth.core.project import PromptTuneManager, PromptTuneConfig
        step_duration = time.time() - step_start
        logger.log_progress_complete("Importing core modules", step_duration)
        
        # 创建调优器
        logger.log_progress_start("Creating prompt tune manager")
        step_start = time.time()
        manager = PromptTuneManager()
        step_duration = time.time() - step_start
        logger.log_progress_complete("Creating prompt tune manager", step_duration)
        
        # 构建配置 - 使用新的PromptTuneConfig格式
        logger.log_progress_start("Building configuration")
        step_start = time.time()
        config = PromptTuneConfig(
            root=root,
            config_path=config_path,
            domain=domain,
            language=language,
            selection_method=selection_method,
            limit=limit,
            max_tokens=max_tokens,
            chunk_size=chunk_size,
            overlap=overlap,
            discover_entity_types=discover_entity_types,
            output_path=output_path,
            n_subset_max=n_subset_max,
            k=k,
            min_examples_required=min_examples_required,
        )
        logger.log_config_detail(f"配置构建完成: 文档限制={config.limit}, 输出路径={config.output_path}")
        step_duration = time.time() - step_start
        logger.log_progress_complete("Building configuration", step_duration)
        
        # 执行调优 - 使用新的execute方法
        logger.log_progress_start("Executing core prompt tuning")
        logger.info(f"调用核心业务层执行提示词调优...")
        step_start = time.time()
        result = await manager.execute(config)
        step_duration = time.time() - step_start
        logger.log_progress_complete("Executing core prompt tuning", step_duration)
        
        # 转换结果为API格式 - 新的PromptTuneResult格式
        logger.log_progress_start("Converting result to API format")
        step_start = time.time()
        
        if result.success:
            # 记录成功结果
            domain = result.details.get("domain", "")
            language = result.details.get("language", "")
            extract_len = len(result.details.get("extract_graph_prompt", ""))
            entity_len = len(result.details.get("entity_summarization_prompt", ""))
            community_len = len(result.details.get("community_summarization_prompt", ""))
            
            logger.info(f"提示词调优成功: 领域={domain}, 语言={language}")
            logger.log_technical_detail(f"生成的提示词长度: 图提取={extract_len}, 实体摘要={entity_len}, 社区摘要={community_len}")
            logger.log_technical_detail(f"Request-ID: {result.request_id}, 执行时间: {result.execution_time:.2f}s")
            
            api_result = {
                "success": True,
                "extract_graph_prompt": result.details.get("extract_graph_prompt", ""),
                "entity_summarization_prompt": result.details.get("entity_summarization_prompt", ""),
                "community_summarization_prompt": result.details.get("community_summarization_prompt", ""),
                "domain": domain,
                "language": language,
                "persona": result.details.get("persona", ""),
                "execution_time": result.execution_time,
                "request_id": result.request_id,
                "details": result.details,
            }
            
            step_duration = time.time() - step_start
            logger.log_progress_complete("Converting result to API format", step_duration)
            
            total_time = time.time() - start_time
            logger.info(f"==========API层: 提示词调优成功完成 (总耗时: {total_time:.2f}s)==========")
            
            return api_result
        
        # 处理失败结果
        logger.warning(f"核心调优失败: {result.error_message}")
        logger.log_technical_detail(f"Request-ID: {result.request_id}, 错误详情: {result.details}")
        
        api_result = {
            "success": False,
            "error_message": result.error_message,
            "execution_time": result.execution_time,
            "request_id": result.request_id,
            "details": result.details,
        }
        
        step_duration = time.time() - step_start
        logger.log_progress_complete("Converting result to API format", step_duration)
        
        total_time = time.time() - start_time
        logger.warning(f"==========API层: 提示词调优失败 (总耗时: {total_time:.2f}s)==========")
        
        return api_result
            
    except ImportError as e:
        execution_time = time.time() - start_time
        if logger:
            error_info = logger.log_business_error(e, "Importing core modules")
            logger.error(f"==========API层: 导入失败 (总耗时: {execution_time:.2f}s)==========")
            
        return {
            "success": False,
            "error_message": f"核心模块导入失败: {e!s}",
            "execution_time": execution_time,
            "details": {"error_type": type(e).__name__},
        }
    except (ValueError, TypeError) as e:
        execution_time = time.time() - start_time
        if logger:
            error_info = logger.log_business_error(e, "Parameter validation")
            logger.error(f"==========API层: 参数错误 (总耗时: {execution_time:.2f}s)==========")
            
        return {
            "success": False,
            "error_message": f"参数配置错误: {e!s}",
            "execution_time": execution_time,
            "details": {"error_type": type(e).__name__},
        }
    except OSError as e:
        execution_time = time.time() - start_time
        if logger:
            error_info = logger.log_business_error(e, "File system operation")
            logger.error(f"==========API层: 文件系统错误 (总耗时: {execution_time:.2f}s)==========")
            
        return {
            "success": False,
            "error_message": f"文件系统错误: {e!s}",
            "execution_time": execution_time,
            "details": {"error_type": type(e).__name__},
        }
    except RuntimeError as e:
        execution_time = time.time() - start_time
        if logger:
            error_info = logger.log_business_error(e, "Runtime execution")
            logger.error(f"==========API层: 运行时错误 (总耗时: {execution_time:.2f}s)==========")
            
        return {
            "success": False,
            "error_message": f"运行时错误: {e!s}",
            "execution_time": execution_time,
            "details": {"error_type": type(e).__name__},
        }
