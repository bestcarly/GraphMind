"""
Copyright (c) 2025 yanguangshun. All rights reserved.

FNLLM LLM events provider.

作者: yanguangshun
最后修改时间: 2025-09-07
"""

import time
import os
from typing import Any, Optional
import json

from fnllm.events import LLMEvents

from azathoth.index.typing.error_handler import ErrorHandlerFn


class FNLLMEvents(LLMEvents):
    """FNLLM events handler that calls the error handler and captures LLM interactions."""

    def __init__(self, on_error: ErrorHandlerFn, business_logger=None):
        self._on_error = on_error
        self.business_logger = business_logger
        self._request_start_time = None

    async def on_execute_llm(self) -> None:
        """Hook called before the actual LLM call."""
        self._request_start_time = time.time()
        
        # 注意：不在这里记录简化日志，因为BusinessLogger会记录详细的LLM日志
        # 避免与BusinessLogger的 📤 LLM请求开始 [ID: xxx] 重复

    async def on_success(self, metrics) -> None:
        """Hook called when LLM call succeeds."""
        # 注意：不在这里记录简化日志，因为BusinessLogger会记录详细的LLM日志
        # 避免与BusinessLogger的 🤖 LLM调用完成 [ID: xxx] 重复
        
        # 但仍然可以记录调用指标，如果需要的话（可选）
        if self.business_logger and hasattr(self.business_logger, 'llm_logger'):
            # 只记录metrics详细信息，不重复记录成功消息
            if hasattr(metrics, '__dict__'):
                metrics_dict = {k: v for k, v in metrics.__dict__.items() if not k.startswith('_')}
                if metrics_dict:
                    # 可以保留这个详细的metrics信息，因为BusinessLogger可能不包含这些细节
                    self.business_logger.llm_logger.debug(
                        f"📊 FNLLM调用指标: {json.dumps(metrics_dict, default=str, ensure_ascii=False, indent=2)}",
                        extra={"request_id": self.business_logger.request_id}
                    )

    async def on_usage(self, usage) -> None:
        """Hook called when usage metrics are available."""
        if self.business_logger and hasattr(self.business_logger, 'llm_logger'):
            # 记录Token使用统计
            token_info = {}
            if hasattr(usage, 'input_tokens'):
                token_info['input_tokens'] = usage.input_tokens
            if hasattr(usage, 'output_tokens'):
                token_info['output_tokens'] = usage.output_tokens
            if hasattr(usage, 'total_tokens'):
                token_info['total_tokens'] = usage.total_tokens
            
            if token_info:
                self.business_logger.llm_logger.info(
                    f"🪙 Token使用统计: {token_info}",
                    extra={"request_id": self.business_logger.request_id}
                )

    async def on_error(self, error, traceback, arguments) -> None:
        """Hook called when LLM call fails."""
        if self._on_error:
            self._on_error(error, traceback, arguments)
        
        if self.business_logger and hasattr(self.business_logger, 'llm_logger'):
            execution_time = time.time() - self._request_start_time if self._request_start_time else 0
            
            # 构建完整的错误信息汇总（类似logs.json格式）
            error_summary = {
                "type": "error",
                "data": f"Error Invoking LLM: {type(error).__name__}",
                "error_type": type(error).__name__,
                "error_message": str(error),
                "execution_time": f"{execution_time:.2f}s",
                "stack": None,
                "source": "",
                "details": None
            }
            
            # 添加堆栈跟踪信息
            if traceback:
                try:
                    import traceback as tb_module
                    error_summary["stack"] = ''.join(tb_module.format_exception(type(error), error, traceback))
                except:
                    error_summary["stack"] = str(traceback)
            
            # 处理请求参数（包括prompt等详细信息）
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
            
            # 特殊处理401错误：输出API key调试信息
            is_auth_error = (
                "401" in str(error) or 
                "unauthorized" in str(error).lower() or 
                "authentication" in str(error).lower() or
                "invalid_api_key" in str(error).lower() or
                "incorrect api key" in str(error).lower()
            )
            
            if is_auth_error:
                # 尝试从different sources获取API key信息进行调试
                api_key_info = self._extract_api_key_debug_info(arguments)
                if api_key_info:
                    # 添加API key调试信息到错误日志
                    error_summary["api_key_debug"] = api_key_info
                    # 同时单独记录一条API key调试日志
                    self.business_logger.llm_logger.warning(
                        f"🔑 API Key 调试信息 (401错误): {api_key_info}",
                        extra={"request_id": getattr(self.business_logger, 'request_id', 'unknown')}
                    )
            
            # 记录一条完整的错误汇总日志
            self.business_logger.llm_logger.error(
                f"❌ LLM调用异常汇总: {json.dumps(error_summary, ensure_ascii=False, indent=2)}",
                extra={"request_id": self.business_logger.request_id}
            )

    def _extract_api_key_debug_info(self, arguments: dict | None = None) -> str | None:
        """
        提取API key调试信息，用于401错误排查.
        
        Args:
            arguments: LLM调用参数
            
        Returns:
            str: API key调试信息字符串，如果无法提取则返回None
        """
        debug_info = []
        
        try:
            # 1. 检查常见的环境变量
            env_keys_to_check = [
                'OPENAI_API_KEY', 'TONGYI_API_KEY', 'GOOGLE_API_KEY', 
                'EMBEDDING_API_KEY', 'API_KEY'
            ]
            
            for env_key in env_keys_to_check:
                env_value = os.environ.get(env_key)
                if env_value:
                    # 脱敏处理：显示前3位和后4位，中间用*替代
                    if len(env_value) > 7:
                        masked = f"{env_value[:3]}{'*' * (len(env_value) - 7)}{env_value[-4:]}"
                    else:
                        masked = f"{env_value[:2]}{'*' * max(0, len(env_value) - 3)}{env_value[-1:] if len(env_value) > 2 else ''}"
                    
                    # 检查是否是占位符
                    is_placeholder = any(placeholder in env_value.lower() for placeholder in [
                        'your_', '_here', 'placeholder', 'replace_me', 'xxx', 'example'
                    ])
                    
                    placeholder_flag = " [占位符]" if is_placeholder else " [真实值]"
                    debug_info.append(f"env.{env_key}={masked}{placeholder_flag}")
                else:
                    debug_info.append(f"env.{env_key}=未设置")
            
            # 2. 尝试从参数中提取API key信息 (虽然通常会被脱敏)
            if arguments and isinstance(arguments, dict):
                for key, value in arguments.items():
                    if 'api' in key.lower() and 'key' in key.lower():
                        if isinstance(value, str) and value and value != '[REDACTED]':
                            # 对参数中的API key也进行脱敏
                            if len(value) > 7:
                                masked = f"{value[:3]}{'*' * (len(value) - 7)}{value[-4:]}"
                            else:
                                masked = f"{value[:2]}{'*' * max(0, len(value) - 3)}{value[-1:] if len(value) > 2 else ''}"
                            debug_info.append(f"param.{key}={masked}")
                        else:
                            debug_info.append(f"param.{key}={value}")
            
            # 3. 检查当前工作目录中的.env文件内容（仅用于确认配置状态）
            try:
                env_file_path = os.path.join(os.getcwd(), '.env')
                if os.path.exists(env_file_path):
                    debug_info.append("local .env=存在")
                else:
                    debug_info.append("local .env=不存在")
            except Exception:
                debug_info.append("local .env=检查失败")
            
            return " | ".join(debug_info) if debug_info else None
            
        except Exception as e:
            return f"API key调试信息提取失败: {str(e)}"

    # === fnllm支持的其他事件 ===
    
    async def on_cache_hit(self, cache_key: str, name: str | None) -> None:
        """Called when there is a cache hit."""
        if self.business_logger and hasattr(self.business_logger, 'llm_logger'):
            # 根据cache_key推断模型类型，提供更友好的name显示
            display_name = name
            model_type = "unknown"
            if not name:
                if cache_key.startswith('embeddings_'):
                    display_name = "text_embedding"
                    model_type = "embedding"
                elif cache_key.startswith('chat_'):
                    display_name = "chat_model"
                    model_type = "chat"
                else:
                    display_name = "unknown"
            else:
                if cache_key.startswith('embeddings_'):
                    model_type = "embedding"
                elif cache_key.startswith('chat_'):
                    model_type = "chat"
            
            # 记录缓存命中的基础日志
            self.business_logger.llm_logger.info(
                f"🎯 缓存命中: key={cache_key}, name={display_name}",
                extra={"request_id": self.business_logger.request_id}
            )
            
            # 对于embedding模型，也记录一个"虚拟"的完整调用日志，保持与chat模型的一致性
            if model_type == "embedding" and hasattr(self.business_logger, 'log_llm_complete'):
                # 生成一个虚拟的call_id用于缓存命中日志
                import uuid
                virtual_call_id = str(uuid.uuid4())[:8]
                
                # 从cache_key推断模型名称
                model_name = "text-embedding-v3"  # 默认值，可以根据需要调整
                
                # 记录虚拟的完整调用日志（缓存命中）
                self.business_logger.log_llm_complete(
                    llm_call_id=virtual_call_id,
                    model=model_name,
                    messages_count=1,  # 缓存命中时无法确定具体数量
                    http_status="200 OK (Cache Hit)",
                    duration=0.0,  # 缓存命中耗时几乎为0
                    token_usage=None,  # 缓存命中时无token使用
                    http_url="https://dashscope.aliyuncs.com/compatible-mode/v1/embeddings",
                    cache_hit=True
                )

    async def on_cache_miss(self, cache_key: str, name: str | None) -> None:
        """Called when there is a cache miss."""
        if self.business_logger and hasattr(self.business_logger, 'llm_logger'):
            # 根据cache_key推断模型类型，提供更友好的name显示
            display_name = name
            if not name:
                if cache_key.startswith('embeddings_'):
                    display_name = "text_embedding"
                elif cache_key.startswith('chat_'):
                    display_name = "chat_model"
                else:
                    display_name = "unknown"
            
            self.business_logger.llm_logger.info(
                f"🚫 缓存未命中: key={cache_key}, name={display_name}",
                extra={"request_id": self.business_logger.request_id}
            )

    async def on_try(self, attempt_number: int) -> None:
        """Called every time a new try to call the LLM happens."""
        if self.business_logger and hasattr(self.business_logger, 'llm_logger'):
            if attempt_number > 1:
                self.business_logger.llm_logger.info(
                    f"🔄 重试第{attempt_number}次",
                    extra={"request_id": self.business_logger.request_id}
                )

    async def on_retryable_error(self, error: BaseException, attempt_number: int) -> None:
        """Called when retryable errors happen."""
        if self.business_logger and hasattr(self.business_logger, 'llm_logger'):
            self.business_logger.llm_logger.warning(
                f"⚠️ 可重试错误[尝试{attempt_number}]: {str(error)}",
                extra={"request_id": self.business_logger.request_id}
            )

    async def on_non_retryable_error(self, error: BaseException, attempt_number: int) -> None:
        """Called when non-retryable errors happen."""
        if self.business_logger and hasattr(self.business_logger, 'llm_logger'):
            self.business_logger.llm_logger.error(
                f"💥 不可重试错误[尝试{attempt_number}]: {str(error)}",
                extra={"request_id": self.business_logger.request_id}
            )

    async def on_recover_from_error(self, attempt_number: int) -> None:
        """Called when recovering from an error."""
        if self.business_logger and hasattr(self.business_logger, 'llm_logger'):
            self.business_logger.llm_logger.info(
                f"🔧 从错误中恢复: 尝试{attempt_number}",
                extra={"request_id": self.business_logger.request_id}
            )

    # === 限制相关事件（调试级别） ===
    
    async def on_limit_acquired(self, manifest) -> None:
        """Called when a limit is acquired."""
        if self.business_logger and hasattr(self.business_logger, 'llm_logger'):
            self.business_logger.llm_logger.debug(
                f"获取限制: {manifest}",
                extra={"request_id": self.business_logger.request_id}
            )

    async def on_limit_released(self, manifest) -> None:
        """Called when a limit is released."""
        if self.business_logger and hasattr(self.business_logger, 'llm_logger'):
            self.business_logger.llm_logger.debug(
                f"释放限制: {manifest}",
                extra={"request_id": self.business_logger.request_id}
            )

    async def on_limit_reconcile(self, value) -> None:
        """Called when limits are reconciled."""
        if self.business_logger and hasattr(self.business_logger, 'llm_logger'):
            self.business_logger.llm_logger.debug(
                f"限制协调: {value}",
                extra={"request_id": self.business_logger.request_id}
            )

    async def on_post_limit(self, manifest) -> None:
        """Called after limit processing."""
        if self.business_logger and hasattr(self.business_logger, 'llm_logger'):
            self.business_logger.llm_logger.debug(
                f"限制后处理: {manifest}",
                extra={"request_id": self.business_logger.request_id}
            )
