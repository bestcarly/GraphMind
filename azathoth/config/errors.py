"""
Copyright (c) 2025 yanguangshun AI助手:柳诗言. All rights reserved.

本模块定义了配置相关的异常类，用于处理GraphRAG系统配置过程中的各种错误情况。

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-12-19
"""

# ====================================
# 配置错误异常类定义
# ====================================
# 本模块包含以下异常类型:
# 1. ApiKeyMissingError - API密钥缺失错误
# 2. LanguageModelConfigMissingError - 语言模型配置缺失错误
# 3. ConflictingSettingsError - 配置冲突错误

class ApiKeyMissingError(ValueError):
    """
    API密钥缺失异常类.
    
    当系统检测到LLM服务的API密钥未配置时抛出此异常.
    
    继承自: ValueError
    使用场景: 
        - OpenAI API密钥未配置
        - 其他LLM服务API密钥验证失败
    """

    def __init__(self, llm_type: str, azure_auth_type: str | None = None) -> None:
        """
        初始化API密钥缺失异常.
        
        Args:
            llm_type (str): LLM服务类型, 如 'openai' 等
            azure_auth_type (str | None): 认证类型, 默认为None.
        
        Returns :
            None
    
        """
        msg = f"API Key is required for {llm_type}"
        if azure_auth_type:
            msg += f" when using {azure_auth_type} authentication"
        msg += ". Please rerun `azathoth init` and set the API_KEY."
        super().__init__(msg)

class LanguageModelConfigMissingError(ValueError):
    """
    语言模型配置缺失异常类.
    
    当系统找不到指定的语言模型配置时抛出此异常.
    GraphRAG系统需要不同类型的模型配置来执行各种任务.
    
    继承自: ValueError
    使用场景:
        - settings.yaml中缺少特定模型配置
        - 模型配置键名错误
        - 必需的模型类型未定义
    """

    def __init__(self, key: str = "") -> None:
        """
        初始化语言模型配置缺失异常.
        
        Args:
            key (str): 缺失的模型配置键名, 默认为空字符串.
                      如 'embedding', 'completion', 'chat' 等
        
        Returns :
            None

        """
        msg = f'A {key} model configuration is required. Please rerun `azathoth init` and set models["{key}"] in settings.yaml.'
        super().__init__(msg)

class ConflictingSettingsError(ValueError):
    """
    配置冲突异常类.
    
    当系统检测到配置参数之间存在冲突时抛出此异常.
    用于处理用户配置的逻辑错误或不兼容的设置组合.
    
    继承自: ValueError
    使用场景:
        - 互斥的配置选项同时启用
        - 配置值的逻辑冲突
        - 不兼容的参数组合
        - 配置依赖关系验证失败
    """

    def __init__(self, msg: str) -> None:
        """
        初始化配置冲突异常.
        
        Args:
            msg (str): 详细的错误描述信息,说明具体的冲突情况
        
        Returns :
            None

        """
        super().__init__(msg)
