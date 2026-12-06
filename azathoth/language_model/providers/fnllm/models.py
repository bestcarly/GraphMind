# Copyright (c) 2025 Microsoft Corporation.


"""A module containing fnllm model provider definitions."""

from __future__ import annotations

from typing import TYPE_CHECKING

from fnllm.openai import (
    create_openai_chat_llm,
    create_openai_client,
    create_openai_embeddings_llm,
)

from azathoth.language_model.providers.fnllm.events import FNLLMEvents
from azathoth.language_model.providers.fnllm.utils import (
    _create_cache,
    _create_error_handler,
    _create_openai_config,
    run_coroutine_sync,
)
from azathoth.language_model.response.base import (
    BaseModelOutput,
    BaseModelResponse,
    ModelResponse,
)

# 全局BusinessLogger引用，由PromptTuneManager设置
_global_business_logger = None

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator, Generator

    from fnllm.openai.types.client import OpenAIChatLLM as FNLLMChatLLM
    from fnllm.openai.types.client import OpenAIEmbeddingsLLM as FNLLMEmbeddingLLM

    from azathoth.cache.pipeline_cache import PipelineCache
    from azathoth.callbacks.workflow_callbacks import WorkflowCallbacks
    from azathoth.config.models.language_model_config import (
        LanguageModelConfig,
    )


class OpenAIChatFNLLM:
    """An OpenAI Chat Model provider using the fnllm library."""

    model: FNLLMChatLLM

    def __init__(
        self,
        *,
        name: str,
        config: LanguageModelConfig,
        callbacks: WorkflowCallbacks | None = None,
        cache: PipelineCache | None = None,
        business_logger=None,
    ) -> None:
        model_config = _create_openai_config(config)
        error_handler = _create_error_handler(callbacks) if callbacks else None
        model_cache = _create_cache(cache, name)
        client = create_openai_client(model_config)
        
        # 创建增强版的事件处理器，包含BusinessLogger
        events = None
        # 优先使用传入的business_logger，否则使用全局的
        final_business_logger = business_logger or _global_business_logger
        

        
        if error_handler or final_business_logger:
            # 创建一个默认的错误处理函数，避免lambda函数缺少on_error属性的问题
            default_error_handler = error_handler or (lambda e, t, a: None)
            events = FNLLMEvents(
                default_error_handler, 
                final_business_logger
            )
        
        self.model = create_openai_chat_llm(
            model_config,
            client=client,
            cache=model_cache,
            events=events,
        )
        self.config = config
        self.model_config = model_config  # 保存OpenAI配置用于获取base_url
        # 保存business_logger引用用于直接日志记录
        self.business_logger = final_business_logger

    async def achat(
        self, prompt: str, history: list | None = None, **kwargs
    ) -> ModelResponse:
        """
        Chat with the Model using the given prompt.

        Args:
            prompt: The prompt to chat with.
            kwargs: Additional arguments to pass to the Model.

        Returns
        -------
            The response from the Model.
        """
        import time
        import json
        
        start_time = time.time()
        
        # 📤 记录LLM请求参数并获取调用ID
        llm_call_id = None
        messages = []
        
        if self.business_logger and hasattr(self.business_logger, 'log_llm_request'):
            # 构建消息列表格式
            if prompt:
                messages.append({"role": "user", "content": prompt})
            if history:
                messages.extend(history)
            
            # 准备参数字典
            filtered_kwargs = {k: v for k, v in kwargs.items() if k not in ['api_key', 'token', 'password']}
            params = {
                "model": self.config.model,
                **filtered_kwargs
            }
            
            # 使用BusinessLogger的统一LLM日志方法并获取调用ID
            llm_call_id = self.business_logger.log_llm_request(
                model=self.config.model,
                messages=messages,
                params=params
            )
        
        try:
            # 执行实际的LLM调用
            if history is None:
                response = await self.model(prompt, **kwargs)
            else:
                response = await self.model(prompt, history=history, **kwargs)
            
            execution_time = time.time() - start_time
            
            # 📥 记录完整的LLM调用信息 (使用新的合并日志方法)
            if self.business_logger and hasattr(self.business_logger, 'log_llm_complete') and llm_call_id:
                # 获取Token使用情况
                token_usage = None
                if response.output.raw_model:
                    raw_response = response.output.raw_model.to_dict()
                    if 'usage' in raw_response:
                        token_usage = raw_response['usage']
                
                # 构建HTTP URL (通常是 base_url + /chat/completions)
                http_url = None
                if hasattr(self.model_config, 'base_url') and self.model_config.base_url:
                    http_url = f"{self.model_config.base_url.rstrip('/')}/chat/completions"
                elif hasattr(self.config, 'api_base') and self.config.api_base:
                    http_url = f"{self.config.api_base.rstrip('/')}/chat/completions"
                else:
                    http_url = "https://api.openai.com/v1/chat/completions"  # 默认OpenAI端点
                
                # 使用新的合并日志方法记录完整信息(包含缓存状态)
                self.business_logger.log_llm_complete(
                    llm_call_id=llm_call_id,
                    model=self.config.model,
                    messages_count=len(messages),
                    http_status="200 OK",  # 成功响应
                    duration=execution_time,
                    token_usage=token_usage,
                    http_url=http_url,
                    cache_hit=response.cache_hit  # 传递缓存命中状态
                )
            
            return BaseModelResponse(
                output=BaseModelOutput(
                    content=response.output.content,
                    full_response=response.output.raw_model.to_dict(),
                ),
                parsed_response=response.parsed_json,
                history=response.history,
                cache_hit=response.cache_hit,
                tool_calls=response.tool_calls,
                metrics=response.metrics,
            )
            
        except Exception as e:
            execution_time = time.time() - start_time
            
            # 记录错误的LLM调用信息 (使用新的错误汇总方法)
            if self.business_logger and hasattr(self.business_logger, 'log_llm_error_summary') and llm_call_id:
                # 构建HTTP URL
                http_url = None
                if hasattr(self.model_config, 'base_url') and self.model_config.base_url:
                    http_url = f"{self.model_config.base_url.rstrip('/')}/chat/completions"
                elif hasattr(self.config, 'api_base') and self.config.api_base:
                    http_url = f"{self.config.api_base.rstrip('/')}/chat/completions"
                else:
                    http_url = "https://api.openai.com/v1/chat/completions"
                
                # 获取堆栈跟踪信息
                import traceback
                stack_trace = traceback.format_exc()
                
                # 构建请求参数
                arguments = {
                    'prompt': prompt,
                    'model': self.config.model,
                    'kwargs': kwargs
                }
                if history:
                    arguments['history'] = history
                
                # 使用新的错误汇总方法记录完整错误信息
                self.business_logger.log_llm_error_summary(
                    llm_call_id=llm_call_id,
                    error=e,
                    model=self.config.model,
                    messages_count=len(messages),
                    duration=execution_time,
                    http_url=http_url,
                    stack_trace=stack_trace,
                    arguments=arguments
                )
            elif self.business_logger and hasattr(self.business_logger, 'log_llm_complete') and llm_call_id:
                # 回退到合并日志方法
                http_status = f"Error: {type(e).__name__}"
                if "429" in str(e):
                    http_status = "429 Too Many Requests"
                elif "401" in str(e):
                    http_status = "401 Unauthorized"
                elif "400" in str(e):
                    http_status = "400 Bad Request"
                
                http_url = "https://api.openai.com/v1/chat/completions"
                if hasattr(self.model_config, 'base_url') and self.model_config.base_url:
                    http_url = f"{self.model_config.base_url.rstrip('/')}/chat/completions"
                
                self.business_logger.log_llm_complete(
                    llm_call_id=llm_call_id,
                    model=self.config.model,
                    messages_count=len(messages),
                    http_status=http_status,
                    duration=execution_time,
                    token_usage=None,
                    http_url=http_url,
                    cache_hit=None
                )
            elif self.business_logger and hasattr(self.business_logger, 'log_llm_error'):
                # 最后回退到旧的错误记录方法
                self.business_logger.log_llm_error(
                    error_message=f"{str(e)} (耗时: {execution_time:.2f}s)",
                    error_type=type(e).__name__
                )
            
            raise

    async def achat_stream(
        self, prompt: str, history: list | None = None, **kwargs
    ) -> AsyncGenerator[str, None]:
        """
        Stream Chat with the Model using the given prompt.

        Args:
            prompt: The prompt to chat with.
            kwargs: Additional arguments to pass to the Model.

        Returns
        -------
            A generator that yields strings representing the response.
        """
        import time
        import json
        
        start_time = time.time()
        
        # 📤 记录LLM请求参数并获取调用ID (与achat方法保持一致)
        llm_call_id = None
        messages = []
        
        if self.business_logger and hasattr(self.business_logger, 'log_llm_request'):
            # 构建消息列表格式
            if prompt:
                messages.append({"role": "user", "content": prompt})
            if history:
                messages.extend(history)
            
            # 准备参数字典
            filtered_kwargs = {k: v for k, v in kwargs.items() if k not in ['api_key', 'token', 'password']}
            params = {
                "model": self.config.model,
                "stream": True,  # 流式调用
                **filtered_kwargs
            }
            
            # 使用BusinessLogger的统一LLM日志方法并获取调用ID
            llm_call_id = self.business_logger.log_llm_request(
                model=self.config.model,
                messages=messages,
                params=params
            )
        
        try:
            # 执行实际的LLM调用
            if history is None:
                response = await self.model(prompt, stream=True, **kwargs)
            else:
                response = await self.model(prompt, history=history, stream=True, **kwargs)
            
            # 收集流式响应，用于计算token数量和记录完整响应
            full_response = ""
            async for chunk in response.output.content:
                if chunk is not None:
                    full_response += chunk
                    yield chunk
            
            execution_time = time.time() - start_time
            
            # 📥 记录完整的LLM调用信息 (流式调用完成后)
            if self.business_logger and hasattr(self.business_logger, 'log_llm_complete') and llm_call_id:
                # 获取Token使用情况 (流式调用可能无法获取准确的token统计)
                token_usage = None
                if hasattr(response.output, 'raw_model') and response.output.raw_model:
                    raw_response = response.output.raw_model.to_dict() if hasattr(response.output.raw_model, 'to_dict') else {}
                    if 'usage' in raw_response:
                        token_usage = raw_response['usage']
                
                # 构建HTTP URL
                http_url = None
                if hasattr(self.model_config, 'base_url') and self.model_config.base_url:
                    http_url = f"{self.model_config.base_url.rstrip('/')}/chat/completions"
                elif hasattr(self.config, 'api_base') and self.config.api_base:
                    http_url = f"{self.config.api_base.rstrip('/')}/chat/completions"
                else:
                    http_url = "https://api.openai.com/v1/chat/completions"
                
                # 使用新的合并日志方法记录完整信息
                self.business_logger.log_llm_complete(
                    llm_call_id=llm_call_id,
                    model=self.config.model,
                    messages_count=len(messages),
                    http_status="200 OK",  # 流式成功响应
                    duration=execution_time,
                    token_usage=token_usage,
                    http_url=http_url,
                    cache_hit=getattr(response, 'cache_hit', False)  # 流式调用的缓存状态
                )
                
        except Exception as e:
            execution_time = time.time() - start_time
            
            # 📥 记录错误信息 (与achat方法保持一致的错误处理)
            if self.business_logger and hasattr(self.business_logger, 'log_llm_error_summary') and llm_call_id:
                import traceback
                stack_trace = traceback.format_exc()
                
                # 构建HTTP URL
                http_url = "https://api.openai.com/v1/chat/completions"
                if hasattr(self.model_config, 'base_url') and self.model_config.base_url:
                    http_url = f"{self.model_config.base_url.rstrip('/')}/chat/completions"
                elif hasattr(self.config, 'api_base') and self.config.api_base:
                    http_url = f"{self.config.api_base.rstrip('/')}/chat/completions"
                
                # 构建请求参数
                arguments = {
                    'prompt': prompt,
                    'model': self.config.model,
                    'stream': True,
                    'kwargs': kwargs
                }
                if history:
                    arguments['history'] = history
                
                # 使用新的错误汇总方法记录完整错误信息
                self.business_logger.log_llm_error_summary(
                    llm_call_id=llm_call_id,
                    error=e,
                    model=self.config.model,
                    messages_count=len(messages),
                    duration=execution_time,
                    http_url=http_url,
                    stack_trace=stack_trace,
                    arguments=arguments
                )
            elif self.business_logger and hasattr(self.business_logger, 'log_llm_complete') and llm_call_id:
                # 回退到合并日志方法
                http_status = f"Error: {type(e).__name__}"
                if "429" in str(e):
                    http_status = "429 Too Many Requests"
                elif "401" in str(e):
                    http_status = "401 Unauthorized"
                elif "400" in str(e):
                    http_status = "400 Bad Request"
                
                http_url = "https://api.openai.com/v1/chat/completions"
                if hasattr(self.model_config, 'base_url') and self.model_config.base_url:
                    http_url = f"{self.model_config.base_url.rstrip('/')}/chat/completions"
                
                self.business_logger.log_llm_complete(
                    llm_call_id=llm_call_id,
                    model=self.config.model,
                    messages_count=len(messages),
                    http_status=http_status,
                    duration=execution_time,
                    token_usage=None,
                    http_url=http_url,
                    cache_hit=None
                )
            
            raise

    def chat(self, prompt: str, history: list | None = None, **kwargs) -> ModelResponse:
        """
        Chat with the Model using the given prompt.

        Args:
            prompt: The prompt to chat with.
            kwargs: Additional arguments to pass to the Model.

        Returns
        -------
            The response from the Model.
        """
        return run_coroutine_sync(self.achat(prompt, history=history, **kwargs))

    def chat_stream(
        self, prompt: str, history: list | None = None, **kwargs
    ) -> Generator[str, None]:
        """
        Stream Chat with the Model using the given prompt.

        Args:
            prompt: The prompt to chat with.
            kwargs: Additional arguments to pass to the Model.

        Returns
        -------
            A generator that yields strings representing the response.
        """
        return run_coroutine_sync(self.achat_stream(prompt, history=history, **kwargs))


class OpenAIEmbeddingFNLLM:
    """An OpenAI Embedding Model provider using the fnllm library."""

    model: FNLLMEmbeddingLLM

    def __init__(
        self,
        *,
        name: str,
        config: LanguageModelConfig,
        callbacks: WorkflowCallbacks | None = None,
        cache: PipelineCache | None = None,
        business_logger=None,
    ) -> None:
        model_config = _create_openai_config(config)
        error_handler = _create_error_handler(callbacks) if callbacks else None
        model_cache = _create_cache(cache, name)
        client = create_openai_client(model_config)
        
        # 创建事件处理器，与chat模型保持一致
        events = None
        final_business_logger = business_logger or _global_business_logger
        
        if error_handler or final_business_logger:
            # 为embedding模型也创建FNLLMEvents对象，而不是直接传入error_handler函数
            default_error_handler = error_handler or (lambda e, t, a: None)
            events = FNLLMEvents(
                default_error_handler, 
                final_business_logger
            )
        
        self.model = create_openai_embeddings_llm(
            model_config,
            client=client,
            cache=model_cache,
            events=events,  # 传入FNLLMEvents对象而不是函数
        )
        self.config = config
        self.model_config = model_config  # 保存OpenAI配置用于获取base_url
        # 保存business_logger引用用于直接日志记录
        self.business_logger = final_business_logger

    async def aembed_batch(self, text_list: list[str], **kwargs) -> list[list[float]]:
        """
        Embed the given text using the Model.

        Args:
            text: The text to embed.
            kwargs: Additional arguments to pass to the LLM.

        Returns
        -------
            The embeddings of the text.
        """
        import time
        
        start_time = time.time()
        
        # 📤 记录Embedding请求参数并获取调用ID
        llm_call_id = None
        if self.business_logger and hasattr(self.business_logger, 'log_llm_request'):
            # 准备参数字典
            filtered_kwargs = {k: v for k, v in kwargs.items() if k not in ['api_key', 'token', 'password']}
            params = {
                "model": self.config.model,
                "input": f"[{len(text_list)} texts]",  # 不记录具体内容，只记录数量
                **filtered_kwargs
            }
            
            # 使用BusinessLogger的统一LLM日志方法并获取调用ID
            llm_call_id = self.business_logger.log_llm_request(
                model=self.config.model,
                messages=[{"role": "system", "content": f"Embedding {len(text_list)} texts"}],
                params=params
            )
        
        try:
            # 执行实际的Embedding调用
            result = await self.model(text_list, **kwargs)
            execution_time = time.time() - start_time
            
            # 📥 记录完整的Embedding调用信息
            if self.business_logger and hasattr(self.business_logger, 'log_llm_complete') and llm_call_id:
                # 构建HTTP URL
                http_url = None
                if hasattr(self.model_config, 'base_url') and self.model_config.base_url:
                    http_url = f"{self.model_config.base_url.rstrip('/')}/embeddings"
                elif hasattr(self.config, 'api_base') and self.config.api_base:
                    http_url = f"{self.config.api_base.rstrip('/')}/embeddings"
                else:
                    http_url = "https://api.openai.com/v1/embeddings"
                
                # Token使用情况（embedding通常返回的token信息较少）
                token_usage = None
                if hasattr(result.output, 'raw_model') and result.output.raw_model:
                    raw_response = result.output.raw_model.to_dict() if hasattr(result.output.raw_model, 'to_dict') else {}
                    if 'usage' in raw_response:
                        token_usage = raw_response['usage']
                
                # 使用合并日志方法记录完整信息
                self.business_logger.log_llm_complete(
                    llm_call_id=llm_call_id,
                    model=self.config.model,
                    messages_count=len(text_list),  # embedding的"消息数量"用文本数量表示
                    http_status="200 OK",
                    duration=execution_time,
                    token_usage=token_usage,
                    http_url=http_url,
                    cache_hit=getattr(result, 'cache_hit', False)
                )
            
            return result.output.embeddings
            
        except Exception as e:
            execution_time = time.time() - start_time
            
            # 📥 记录错误信息
            if self.business_logger and hasattr(self.business_logger, 'log_llm_error_summary') and llm_call_id:
                import traceback
                stack_trace = traceback.format_exc()
                
                # 构建HTTP URL
                http_url = "https://api.openai.com/v1/embeddings"
                if hasattr(self.model_config, 'base_url') and self.model_config.base_url:
                    http_url = f"{self.model_config.base_url.rstrip('/')}/embeddings"
                elif hasattr(self.config, 'api_base') and self.config.api_base:
                    http_url = f"{self.config.api_base.rstrip('/')}/embeddings"
                
                # 构建请求参数
                arguments = {
                    'text_list': f"[{len(text_list)} texts]",
                    'model': self.config.model,
                    'kwargs': kwargs
                }
                
                # 使用错误汇总方法记录完整错误信息
                self.business_logger.log_llm_error_summary(
                    llm_call_id=llm_call_id,
                    error=e,
                    model=self.config.model,
                    messages_count=len(text_list),
                    duration=execution_time,
                    http_url=http_url,
                    stack_trace=stack_trace,
                    arguments=arguments
                )
            elif self.business_logger and hasattr(self.business_logger, 'log_llm_complete') and llm_call_id:
                # 回退到合并日志方法
                http_status = f"Error: {type(e).__name__}"
                if "429" in str(e):
                    http_status = "429 Too Many Requests"
                elif "401" in str(e):
                    http_status = "401 Unauthorized"
                elif "400" in str(e):
                    http_status = "400 Bad Request"
                
                http_url = "https://api.openai.com/v1/embeddings"
                if hasattr(self.model_config, 'base_url') and self.model_config.base_url:
                    http_url = f"{self.model_config.base_url.rstrip('/')}/embeddings"
                
                self.business_logger.log_llm_complete(
                    llm_call_id=llm_call_id,
                    model=self.config.model,
                    messages_count=len(text_list),
                    http_status=http_status,
                    duration=execution_time,
                    token_usage=None,
                    http_url=http_url,
                    cache_hit=None
                )
            
            raise

    async def aembed(self, text: str, **kwargs) -> list[float]:
        """
        Embed the given text using the Model.

        Args:
            text: The text to embed.
            kwargs: Additional arguments to pass to the Model.

        Returns
        -------
            The embeddings of the text.
        """
        result = await self.model([text], **kwargs)
        return result.output.embeddings[0]

    def embed_batch(self, text_list: list[str], **kwargs) -> list[list[float]]:
        """
        Embed the given text using the Model.

        Args:
            text: The text to embed.
            kwargs: Additional arguments to pass to the LLM.

        Returns
        -------
            The embeddings of the text.
        """
        return run_coroutine_sync(self.aembed_batch(text_list, **kwargs))

    def embed(self, text: str, **kwargs) -> list[float]:
        """
        Embed the given text using the Model.

        Args:
            text: The text to embed.
            kwargs: Additional arguments to pass to the Model.

        Returns
        -------
            The embeddings of the text.
        """
        return run_coroutine_sync(self.aembed(text, **kwargs))
