"""
Copyright (c) 2025 yanguangshun. All rights reserved.

业务流程日志管理器，支持主业务流程和LLM分离的日志记录。

作者: yanguangshun
最后修改时间: 2025-09-07
"""

import logging
import uuid
import hashlib
import time
from pathlib import Path
from typing import Optional, Dict, Any, Callable
from dataclasses import dataclass
from datetime import datetime


@dataclass
class ErrorInfo:
    """错误信息数据类，包含错误详情和友好提示。"""
    error_code: str                    # 错误哈希码
    detailed_message: str              # 详细错误信息(用于CLI和日志)
    friendly_message: str              # 友好提示信息(用于API返回)
    exception_type: str                # 异常类型
    module_name: str                   # 模块名称
    timestamp: str                     # 错误时间


class BusinessLogger:
    """
    业务流程日志管理器。
    
    提供两类日志记录：
    - 主要业务流程日志 (包含HTTP动作)
    - LLM详细交互日志 (独立分析)
    """
    
    def __init__(self, module_name: str, project_root: str, progress_callback: Optional[Callable] = None):
        """
        初始化业务日志管理器。
        
        Args:
            module_name: 模块名称 (如 prompt-tune, index, query等)
            project_root: 项目根目录
            progress_callback: 进度回调函数，用于CLI/API进度更新
        """
        self.module_name = module_name
        self.project_root = project_root
        self.request_id = str(uuid.uuid4())[:8]  # 8位请求ID
        self.progress_callback = progress_callback
        
        # 两个日志器
        self.business_logger = None
        self.llm_logger = None
        
        # LLM详细日志控制开关
        self._llm_debug_mode = False
        
        # LLM调用进度跟踪 (当前/总数)
        self._llm_current_count = 0
        self._llm_total_count = None
        self._llm_operation_name = None
        
        self._setup_loggers()
    
    def _setup_loggers(self) -> None:
        """设置两类日志器。"""
        # 创建logs目录
        logs_dir = Path(self.project_root) / "logs"
        logs_dir.mkdir(parents=True, exist_ok=True)
        
        # 统一日志格式 - 简化版本，去掉冗长的logger名称
        formatter = logging.Formatter(
            '%(asctime)s,%(msecs)03d %(levelname)s [%(request_id)s] %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # 1. 主要业务流程日志器 (包含HTTP动作)
        business_log_file = logs_dir / f"azathoth-{self.module_name}.log"
        self.business_logger = self._create_logger(
            f"azathoth.{self.module_name}.business",
            business_log_file,
            formatter
        )
        
        # 2. LLM详细交互日志器
        llm_log_file = logs_dir / f"azathoth-{self.module_name}-llm.log"
        self.llm_logger = self._create_logger(
            f"azathoth.{self.module_name}.llm",
            llm_log_file,
            formatter
        )
        
        # 设置httpx日志重定向到主业务流程日志
        self._setup_http_logging()
        
        # 记录日志系统启动
        self.business_logger.info(
            f"==========业务流程日志系统已启动==========", 
            extra={"request_id": self.request_id}
        )
        self.business_logger.info(
            f"Request-ID: {self.request_id}, 业务模块: {self.module_name}",
            extra={"request_id": self.request_id}
        )
    
    def _create_logger(self, logger_name: str, log_file: Path, formatter: logging.Formatter) -> logging.Logger:
        """创建独立的日志器。"""
        logger = logging.getLogger(f"{logger_name}.{id(self)}")
        
        # LLM日志器使用DEBUG级别，业务日志器使用INFO级别
        if "llm" in logger_name:
            logger.setLevel(logging.DEBUG)
        else:
            logger.setLevel(logging.INFO)
        
        # 清除已有处理器
        logger.handlers.clear()
        
        # 创建文件处理器
        file_handler = logging.FileHandler(log_file, mode='a', encoding='utf-8')
        
        # LLM日志器的处理器也使用DEBUG级别
        if "llm" in logger_name:
            file_handler.setLevel(logging.DEBUG)
        else:
            file_handler.setLevel(logging.INFO)
            
        file_handler.setFormatter(formatter)
        
        logger.addHandler(file_handler)
        logger.propagate = False
        
        return logger
    
    def _setup_http_logging(self) -> None:
        """设置HTTP日志重定向到主业务流程日志。"""
        # HTTP请求日志重定向到业务流程日志
        httpx_logger = logging.getLogger("httpx")
        httpx_logger.setLevel(logging.INFO)
        httpx_logger.handlers.clear()
        
        class HTTPBusinessHandler(logging.Handler):
            def __init__(self, target_logger, request_id):
                super().__init__()
                self.target_logger = target_logger
                self.request_id = request_id
            
            def emit(self, record):
                try:
                    # 正确格式化log record消息
                    if hasattr(record, 'msg') and hasattr(record, 'args'):
                        if record.args:
                            # 如果有参数，格式化消息
                            formatted_msg = record.msg % record.args
                        else:
                            # 如果没有参数，直接使用消息
                            formatted_msg = str(record.msg)
                    else:
                        formatted_msg = str(getattr(record, 'msg', ''))
                    
                    # HTTP请求作为业务流程的一部分
                    if 'HTTP Request:' in formatted_msg:
                        self.target_logger.info(
                            f"🌐 {formatted_msg}",  # HTTP请求标记
                            extra={"request_id": self.request_id}
                        )
                    elif formatted_msg:
                        self.target_logger.info(
                            f"🌐 HTTP: {formatted_msg}",
                            extra={"request_id": self.request_id}
                        )
                except Exception as e:
                    # 如果格式化失败，记录原始消息和错误
                    self.target_logger.warning(
                        f"🌐 HTTP日志格式化失败: {record.msg}, 错误: {str(e)}",
                        extra={"request_id": self.request_id}
                    )
        
        http_handler = HTTPBusinessHandler(self.business_logger, self.request_id)
        httpx_logger.addHandler(http_handler)
        httpx_logger.propagate = False
    
    # 业务流程日志方法
    def info(self, message: str) -> None:
        """记录业务信息日志。"""
        self.business_logger.info(message, extra={"request_id": self.request_id})
    
    def error(self, message: str) -> None:
        """记录业务错误日志。"""
        self.business_logger.error(f"❌ {message}", extra={"request_id": self.request_id})
    
    def warning(self, message: str) -> None:
        """记录业务警告日志。"""
        self.business_logger.warning(f"⚠️ {message}", extra={"request_id": self.request_id})
    
    def debug(self, message: str) -> None:
        """记录业务调试日志。"""
        self.business_logger.debug(message, extra={"request_id": self.request_id})
    
    # 技术详细信息记录方法 (整合旧架构功能)
    def log_technical_detail(self, message: str) -> None:
        """记录技术细节信息，用于替代旧架构的详细日志。"""
        self.business_logger.info(f"🔧 {message}", extra={"request_id": self.request_id})
    
    def log_file_operation(self, message: str) -> None:
        """记录文件操作详情。"""
        self.business_logger.info(f"📁 {message}", extra={"request_id": self.request_id})
    
    def log_data_processing(self, message: str) -> None:
        """记录数据处理步骤。"""
        self.business_logger.info(f"⚙️ {message}", extra={"request_id": self.request_id})
    
    def log_config_detail(self, message: str) -> None:
        """记录配置详细信息。"""
        self.business_logger.info(f"⚙️ {message}", extra={"request_id": self.request_id})
    
    def log_component_detail(self, component: str, message: str) -> None:
        """记录组件详细信息。"""
        self.business_logger.info(f"🔗 [{component}] {message}", extra={"request_id": self.request_id})
    
    # 进度节点方法
    def log_progress_start(self, step_name: str) -> None:
        """记录进度步骤开始。"""
        # 只触发进度回调，不写入主业务日志（避免污染日志）
        if self.progress_callback:
            message = f"🚀 {step_name}..."
            self.progress_callback({
                "step": step_name,
                "status": "starting",
                "message": message,
                "request_id": self.request_id
            })
    
    def log_progress_complete(self, step_name: str, duration: Optional[float] = None) -> None:
        """记录进度步骤完成。"""
        # 只触发进度回调，不写入主业务日志（避免污染日志）
        if self.progress_callback:
            if duration:
                message = f"✅ {step_name} (耗时: {duration:.2f}s)"
            else:
                message = f"✅ {step_name}"
            
            self.progress_callback({
                "step": step_name,
                "status": "completed",
                "message": message,
                "duration": duration,
                "request_id": self.request_id
            })
    
    def log_progress_error(self, step_name: str, error_message: str) -> None:
        """记录进度步骤错误。"""
        message = f"❌ {step_name} failed: {error_message}"
        # 错误信息仍然需要写入主业务日志（重要信息）
        self.business_logger.error(message, extra={"request_id": self.request_id})
        
        # 触发进度回调
        if self.progress_callback:
            self.progress_callback({
                "step": step_name,
                "status": "error",
                "message": message,
                "error": error_message,
                "request_id": self.request_id
            })
    
    # LLM进度管理方法
    def set_llm_progress(self, total_count: int, operation_name: str = ""):
        """
        设置LLM调用的总数和操作名称，重置当前计数。
        
        Args:
            total_count: 预期的LLM调用总次数
            operation_name: 操作描述，如"文本嵌入"、"实体提取"等
        """
        self._llm_total_count = total_count
        self._llm_current_count = 0
        self._llm_operation_name = operation_name
        
        # 在主业务日志中记录开始信息
        if operation_name:
            self.business_logger.info(
                f"🚀 开始{operation_name}: 预计LLM调用 {total_count} 次",
                extra={"request_id": self.request_id}
            )
    
    def clear_llm_progress(self):
        """清除LLM进度跟踪。"""
        if self._llm_operation_name and self._llm_total_count:
            self.business_logger.info(
                f"✅ {self._llm_operation_name}完成: 实际调用 {self._llm_current_count} 次",
                extra={"request_id": self.request_id}
            )
        
        self._llm_current_count = 0
        self._llm_total_count = None
        self._llm_operation_name = None
    
    def _get_progress_info(self) -> str:
        """获取当前的进度信息字符串，格式：当前/总数 操作名称"""
        if self._llm_total_count is None:
            return None
            
        current = self._llm_current_count  # 显示当前已完成的调用数量
        total = self._llm_total_count
        operation = f" {self._llm_operation_name}" if self._llm_operation_name else ""
        
        return f"{current}/{total}{operation}"
    
    # LLM日志方法 (独立详细记录)
    def log_llm_request(self, model: str, messages: list, params: Dict[str, Any] = None) -> str:
        """
        记录LLM请求详情到独立日志文件。
        
        Returns:
            str: LLM调用的唯一标识符,用于后续关联响应
        """
        # 生成LLM调用的唯一标识符 (8位随机ID)
        import uuid
        llm_call_id = str(uuid.uuid4())[:8]
        
        # 不在主业务流程中记录简单的请求日志,等待响应时合并记录
        # 这样避免了分散的日志记录
        
        # 在LLM日志中记录简单的开始信息(详细信息将在log_llm_complete中合并记录)
        self.llm_logger.info(
            f"📤 LLM请求开始 [ID: {llm_call_id}] 模型: {model}, 消息数: {len(messages)}",
            extra={"request_id": self.request_id}
        )
        
        # 根据调试模式决定是否记录详细参数
        if self._llm_debug_mode:
            # DEBUG模式: 记录完整参数和消息内容
            if params:
                self.llm_logger.debug(
                    f"📋 请求参数: {params}",
                    extra={"request_id": self.request_id}
                )
            
            # 记录完整消息内容
            for i, msg in enumerate(messages):
                content = msg.get('content', '')
                self.llm_logger.debug(
                    f"消息[{i}] {msg.get('role', '')}: {content}",
                    extra={"request_id": self.request_id}
                )
        else:
            # 普通模式: 不记录详细参数和消息统计，这些信息将在log_llm_complete中统一展示
            # 这样避免LLM专用日志过于冗长，保持简洁可读性
            pass
        
        # 返回调用ID供后续关联使用
        return llm_call_id
    
    def log_llm_complete(self, llm_call_id: str, model: str, messages_count: int, 
                        http_status: str, duration: float, token_usage: Dict[str, Any] = None,
                        http_url: str = None, cache_hit: bool = None) -> None:
        """
        记录完整的LLM调用信息(合并版本)。
        
        这个方法将LLM请求、HTTP响应和tokens信息合并成一条完整的日志记录,
        避免分散的日志条目,提供更清晰的AI交互追踪。
        
        Args:
            llm_call_id: LLM调用的唯一标识符
            model: 使用的AI模型名称
            messages_count: 消息数量
            http_status: HTTP响应状态(如 "200 OK", "429 Too Many Requests")
            duration: 调用耗时(秒)
            token_usage: Token使用统计信息
            http_url: HTTP请求的具体URL链接
            cache_hit: 是否命中缓存(True/False/None)
        """
        # 构建tokens信息字符串
        tokens_info = ""
        if token_usage:
            total_tokens = token_usage.get('total_tokens', 0)
            prompt_tokens = token_usage.get('prompt_tokens', 0)
            completion_tokens = token_usage.get('completion_tokens', 0)
            tokens_info = f"tokens: {total_tokens} (prompt: {prompt_tokens}, completion: {completion_tokens})"
        else:
            tokens_info = "tokens: N/A"
        
        # 构建HTTP信息字符串
        http_info = http_status
        if http_url:
            # 简化URL显示，只显示域名和路径
            import urllib.parse
            try:
                parsed_url = urllib.parse.urlparse(http_url)
                simplified_url = f"{parsed_url.netloc}{parsed_url.path}"
                http_info = f"{http_status} → {simplified_url}"
            except:
                http_info = f"{http_status} → {http_url}"
        
        # 构建缓存信息字符串
        cache_info = ""
        if cache_hit is True:
            cache_info = " 🎯缓存命中"
        elif cache_hit is False:
            cache_info = " 🚫缓存未命中"
        
        # 构建进度信息 (先临时增加计数以显示当前调用序号)
        if self._llm_total_count is not None:
            current = self._llm_current_count + 1
            total = self._llm_total_count
            operation = f" {self._llm_operation_name}" if self._llm_operation_name else ""
            progress_info = f"{current}/{total}{operation}"
            progress_part = f"[{progress_info}] "
        else:
            progress_part = ""
        
        # 增加LLM调用计数
        self._llm_current_count += 1
        
        # 在主业务流程中记录合并的完整信息 (包含进度信息)
        self.business_logger.info(
            f"🤖 {progress_part}LLM调用 [ID: {llm_call_id}] 模型: {model}, 消息数: {messages_count}, "
            f"HTTP: {http_info}, 耗时: {duration:.2f}s, {tokens_info}{cache_info}",
            extra={"request_id": self.request_id}
        )
        
        # 在LLM专用日志中记录完整的调用信息(包含HTTP URL和缓存状态)
        self.llm_logger.info(
            f"🤖 LLM调用完成 [ID: {llm_call_id}] 模型: {model}, 消息数: {messages_count}, "
            f"HTTP: {http_info}, 耗时: {duration:.2f}s, {tokens_info}{cache_info}",
            extra={"request_id": self.request_id}
        )
    
    def log_llm_response(self, response_data: Dict[str, Any], token_usage: Dict[str, Any] = None,
                        duration: float = None) -> None:
        """
        记录LLM响应详情到独立日志文件。
        
        注意: 此方法已弃用，建议使用log_llm_complete方法进行统一的合并日志记录。
        该方法现在只在DEBUG模式下记录详细响应内容，避免产生重复的统计信息。
        """
        # 不再在主业务流程和LLM日志中记录重复信息，这些信息将通过log_llm_complete统一处理
        
        # 根据调试模式决定是否记录完整响应内容
        if self._llm_debug_mode:
            # DEBUG模式: 记录完整响应内容
            if 'choices' in response_data:
                for i, choice in enumerate(response_data['choices']):
                    content = choice.get('message', {}).get('content', '')
                    if content:
                        self.llm_logger.debug(
                            f"响应[{i}]: {content}",
                            extra={"request_id": self.request_id}
                        )
        else:
            # 普通模式下不记录任何信息，避免日志冗余
            pass
    
    def log_llm_error(self, error_message: str, error_type: str = None) -> None:
        """记录LLM错误。"""
        msg = f"LLM错误: {error_message}"
        if error_type:
            msg = f"LLM错误[{error_type}]: {error_message}"
        
        # 主业务流程记录
        self.business_logger.error(f"🤖 {msg}", extra={"request_id": self.request_id})
        
        # LLM详细日志记录
        self.llm_logger.error(msg, extra={"request_id": self.request_id})
    
    def log_llm_error_summary(self, llm_call_id: str, error: Exception, model: str, 
                             messages_count: int, duration: float, http_url: str = None,
                             stack_trace: str = None, arguments: dict = None) -> None:
        """
        记录完整的LLM错误汇总信息（类似logs.json格式）。
        
        Args:
            llm_call_id: LLM调用的唯一标识符
            error: 异常对象
            model: 使用的AI模型名称
            messages_count: 消息数量
            duration: 调用耗时(秒)
            http_url: HTTP请求的具体URL链接
            stack_trace: 堆栈跟踪信息
            arguments: 原始请求参数
        """
        import json
        
        # 构建错误汇总信息
        error_summary = {
            "type": "error", 
            "data": f"Error Invoking LLM: {type(error).__name__}",
            "llm_call_id": llm_call_id,
            "model": model,
            "messages_count": messages_count,
            "error_type": type(error).__name__,
            "error_message": str(error),
            "execution_time": f"{duration:.2f}s",
            "http_url": http_url,
            "stack": stack_trace,
            "source": "",
            "details": None
        }
        
        # 处理请求参数
        if arguments:
            try:
                safe_args = {}
                for key, value in arguments.items():
                    if key.lower() in ['api_key', 'token', 'password', 'secret']:
                        safe_args[key] = '[REDACTED]'
                    else:
                        safe_args[key] = value
                error_summary["details"] = json.dumps(safe_args, ensure_ascii=False)
            except Exception as e:
                error_summary["details"] = f"[参数解析失败: {str(e)}]"
        
        # 在主业务日志中记录简化的错误信息
        self.business_logger.error(
            f"🤖 LLM调用失败 [ID: {llm_call_id}] 模型: {model}, "
            f"错误: {type(error).__name__}: {str(error)}, 耗时: {duration:.2f}s",
            extra={"request_id": self.request_id}
        )
        
        # 在LLM专用日志中记录完整的错误汇总
        self.llm_logger.error(
            f"❌ LLM调用异常汇总 [ID: {llm_call_id}]: {json.dumps(error_summary, ensure_ascii=False, indent=2)}",
            extra={"request_id": self.request_id}
        )
    
    def get_request_id(self) -> str:
        """获取当前请求ID。"""
        return self.request_id
    
    def set_llm_debug_mode(self, enable: bool) -> None:
        """
        设置LLM详细调试日志模式。
        
        Args:
            enable: 是否启用LLM详细调试日志
                   True: 记录完整的输入输出参数（DEBUG级别）
                   False: 只记录摘要信息（INFO级别）
        """
        self._llm_debug_mode = enable
        
        if enable:
            self.info("🔧 LLM详细调试日志已启用，将记录完整的输入输出参数")
        else:
            self.info("🔧 LLM详细调试日志已禁用，仅记录摘要信息")
    
    def get_llm_debug_mode(self) -> bool:
        """获取当前LLM调试模式状态。"""
        return self._llm_debug_mode
    
    # 错误处理与哈希码生成
    def generate_error_code(self, exception: Exception, step_name: str = None) -> str:
        """
        生成错误哈希码，用于快速定位日志。
        
        Args:
            exception: 异常对象
            step_name: 步骤名称(可选)
            
        Returns:
            str: 8位错误哈希码，格式为 ERR_xxxxxxxx
        """
        # 构建哈希源字符串
        timestamp = str(int(time.time() * 1000))  # 毫秒时间戳
        exception_type = type(exception).__name__
        exception_msg = str(exception)
        module_info = f"{self.module_name}:{step_name}" if step_name else self.module_name
        
        hash_source = f"{timestamp}:{exception_type}:{exception_msg}:{module_info}"
        
        # 生成8位哈希码
        hash_object = hashlib.md5(hash_source.encode('utf-8'))
        error_code = f"ERR_{hash_object.hexdigest()[:8]}"
        
        return error_code
    
    def log_business_error(self, exception: Exception, step_name: str = None, 
                          friendly_message: str = None) -> ErrorInfo:
        """
        记录业务错误并生成友好提示信息。
        
        Args:
            exception: 异常对象
            step_name: 业务步骤名称
            friendly_message: 自定义友好提示(可选)
            
        Returns:
            ErrorInfo: 包含详细错误和友好提示的错误信息
        """
        import traceback
        
        # 生成错误代码
        error_code = self.generate_error_code(exception, step_name)
        
        # 获取详细异常信息
        exception_type = type(exception).__name__
        exception_msg = str(exception)
        traceback_info = traceback.format_exc()
        
        # 构建详细错误信息(用于CLI和日志)
        if step_name:
            detailed_message = f"{step_name}失败: {exception_msg}"
        else:
            detailed_message = f"{self.module_name}执行失败: {exception_msg}"
        
        # 构建友好提示信息(用于API返回)
        if friendly_message:
            api_friendly_message = friendly_message
        else:
            business_context = {
                "prompt-tune": "提示词调优",
                "index": "索引构建", 
                "query": "查询处理",
                "init": "项目初始化"
            }
            context_name = business_context.get(self.module_name, self.module_name)
            api_friendly_message = f"{context_name}过程中发生错误，请联系管理员"
        
        # 记录到日志中
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        log_message = (
            f"业务错误 [错误代码: {error_code}]\n"
            f"模块: {self.module_name}\n"
            f"步骤: {step_name or '未知'}\n"
            f"异常类型: {exception_type}\n"
            f"错误信息: {exception_msg}\n"
            f"详细堆栈:\n{traceback_info}"
        )
        
        self.business_logger.error(log_message, extra={"request_id": self.request_id})
        
        # 如果有进度回调，通知错误
        if step_name:
            self.log_progress_error(step_name, f"{exception_msg} [错误代码: {error_code}]")
        
        # 构建返回的错误信息
        return ErrorInfo(
            error_code=error_code,
            detailed_message=f"{detailed_message}\n错误代码: {error_code}",
            friendly_message=api_friendly_message,
            exception_type=exception_type,
            module_name=self.module_name,
            timestamp=timestamp
        ) 