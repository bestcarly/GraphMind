"""
Copyright (c) 2025 yanguangshun AI助手:柳诗言. All rights reserved.

本模块提供环境变量读取和配置管理工具类,支持多种数据类型的配置读取和环境变量前缀处理。

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-12-19
"""

# ====================================
# 环境变量配置读取工具
# ====================================
# 本模块包含以下核心功能:
# 1. EnvironmentReader - 主要的配置读取器类
# 2. 多种数据类型支持 - str, int, bool, float, list
# 3. 环境变量前缀处理
# 4. 配置栈管理 - 支持嵌套配置上下文
# 5. 灵活的键值映射和默认值处理

from collections.abc import Callable
from contextlib import contextmanager
from enum import Enum
from typing import Any, TypeVar

from environs import Env

# 类型定义
T = TypeVar("T")
"""泛型类型变量,用于保持类型安全的配置读取"""

KeyValue = str | Enum
"""键值类型,支持字符串或枚举类型的配置键"""

EnvKeySet = str | list[str]
"""环境变量键集合,支持单个键或多个候选键"""


def read_key(value: KeyValue) -> str:
    """
    读取并标准化配置键值.
    
    将枚举值转换为小写字符串,字符串值直接转为小写.
    用于统一配置键的处理方式.
    
    Args:
        value (KeyValue): 配置键,可以是字符串或枚举类型
        
    Returns :
        str: 标准化后的小写字符串键名
        
    """
    if not isinstance(value, str):
        return value.value.lower()
    return value.lower()


class EnvironmentReader:
    """
    环境变量配置读取器类.
    
    提供统一的配置读取接口,支持从环境变量和配置字典中读取各种类型的配置值.
    支持配置栈管理,可以创建嵌套的配置上下文.
    
    主要特性:
    - 多数据类型支持 (str, int, bool, float, list)
    - 环境变量前缀处理
    - 配置优先级管理 (配置栈 > 环境变量 > 默认值)
    - 上下文管理器支持
    - 灵活的键值映射

    """

    _env: Env
    """Environs环境变量处理器实例"""
    
    _config_stack: list[dict]
    """配置栈,用于管理嵌套的配置上下文"""

    def __init__(self, env: Env):
        """
        初始化环境变量读取器.
        
        Args:
            env (Env): Environs库的环境变量处理器实例
        """
        self._env = env
        self._config_stack = []

    @property
    def env(self):
        """
        获取环境变量处理器实例.
        
        Returns :
            Env: Environs环境变量处理器
        """
        return self._env

    def _read_env(
        self, env_key: str | list[str], default_value: T, read: Callable[[str, T], T]
    ) -> T | None:
        """
        从环境变量中读取配置值的内部方法.
        
        支持多个候选键名,按顺序尝试读取直到找到有效值.
        
        Args:
            env_key (str | list[str]): 环境变量键名或键名列表
            default_value (T): 默认值
            read (Callable[[str, T], T]): 读取函数
            
        Returns :
            T | None: 读取到的值或默认值
        """
        if isinstance(env_key, str):
            env_key = [env_key]

        for k in env_key:
            result = read(k.upper(), default_value)
            if result is not default_value:
                return result

        return default_value

    def envvar_prefix(self, prefix: KeyValue):
        """
        设置环境变量前缀.
        
        创建带前缀的环境变量读取器,用于读取特定命名空间的环境变量.
        
        Args:
            prefix (KeyValue): 环境变量前缀
            
        Returns :
            Env: 带前缀的环境变量处理器

        """
        prefix = read_key(prefix)
        prefix = f"{prefix}_".upper()
        return self._env.prefixed(prefix)

    def use(self, value: Any | None):
        """
        创建配置上下文管理器.
        
        将指定的配置值推入配置栈,在上下文中该配置具有最高优先级.
        退出上下文时自动弹出配置.
        
        Args:
            value (Any | None): 要推入配置栈的配置字典
            
        Returns :
            ContextManager: 配置上下文管理器
            
        """

        @contextmanager
        def config_context():
            self._config_stack.append(value or {})
            try:
                yield
            finally:
                self._config_stack.pop()

        return config_context()

    @property
    def section(self) -> dict:
        """
        获取当前配置段.
        
        返回配置栈顶部的配置字典,如果栈为空则返回空字典.
        
        Returns :
            dict: 当前活动的配置字典
        """
        return self._config_stack[-1] if self._config_stack else {}

    def str(
        self,
        key: KeyValue,
        env_key: EnvKeySet | None = None,
        default_value: str | None = None,
    ) -> str | None:
        """
        读取字符串类型的配置值.
        
        优先级: 配置栈 > 环境变量 > 默认值
        
        Args:
            key (KeyValue): 配置键名
            env_key (EnvKeySet | None): 环境变量键名,默认使用key
            default_value (str | None): 默认值
            
        Returns :
            str | None: 配置值或None
            
        示例:
            >>> api_key = reader.str("api_key", "OPENAI_API_KEY", "default-key")
        """
        key = read_key(key)
        if self.section and key in self.section:
            return self.section[key]

        return self._read_env(
            env_key or key, default_value, (lambda k, dv: self._env(k, dv))
        )

    def int(
        self,
        key: KeyValue,
        env_key: EnvKeySet | None = None,
        default_value: int | None = None,
    ) -> int | None:
        """
        读取整数类型的配置值.
        
        自动处理字符串到整数的转换.
        
        Args:
            key (KeyValue): 配置键名
            env_key (EnvKeySet | None): 环境变量键名,默认使用key
            default_value (int | None): 默认值
            
        Returns :
            int | None: 配置值或None
            
        示例:
            >>> max_tokens = reader.int("max_tokens", default_value=1000)
        """
        key = read_key(key)
        if self.section and key in self.section:
            return int(self.section[key])
        return self._read_env(
            env_key or key, default_value, lambda k, dv: self._env.int(k, dv)
        )

    def bool(
        self,
        key: KeyValue,
        env_key: EnvKeySet | None = None,
        default_value: bool | None = None,
    ) -> bool | None:
        """
        读取布尔类型的配置值.
        
        支持多种布尔值表示形式: true/false, 1/0, yes/no 等.
        
        Args:
            key (KeyValue): 配置键名
            env_key (EnvKeySet | None): 环境变量键名,默认使用key
            default_value (bool | None): 默认值
            
        Returns :
            bool | None: 配置值或None

        """
        key = read_key(key)
        if self.section and key in self.section:
            return bool(self.section[key])

        return self._read_env(
            env_key or key, default_value, lambda k, dv: self._env.bool(k, dv)
        )

    def float(
        self,
        key: KeyValue,
        env_key: EnvKeySet | None = None,
        default_value: float | None = None,
    ) -> float | None:
        """
        读取浮点数类型的配置值.
        
        自动处理字符串到浮点数的转换.
        
        Args:
            key (KeyValue): 配置键名
            env_key (EnvKeySet | None): 环境变量键名,默认使用key
            default_value (float | None): 默认值
            
        Returns :
            float | None: 配置值或None

        """
        key = read_key(key)
        if self.section and key in self.section:
            return float(self.section[key])
        return self._read_env(
            env_key or key, default_value, lambda k, dv: self._env.float(k, dv)
        )

    def list(
        self,
        key: KeyValue,
        env_key: EnvKeySet | None = None,
        default_value: list | None = None,
    ) -> list | None:
        """
        读取列表类型的配置值.
        
        支持从逗号分隔的字符串解析列表,自动去除空白字符和空元素.
        
        Args:
            key (KeyValue): 配置键名
            env_key (EnvKeySet | None): 环境变量键名,默认使用key
            default_value (list | None): 默认值
            
        Returns :
            list | None: 配置值或None

        """
        key = read_key(key)
        result = None
        if self.section and key in self.section:
            result = self.section[key]
            if isinstance(result, list):
                return result

        if result is None:
            result = self.str(key, env_key)
        if result is not None:
            result = [s.strip() for s in result.split(",")]
            return [s for s in result if s]
        return default_value
