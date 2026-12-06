"""
Copyright (c) 2025 yanguangshun. All rights reserved.

图可视化配置管理系统.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import os
from dataclasses import dataclass, field
from typing import Dict, Any, Optional
from pathlib import Path


@dataclass
class GraphConfig:
    """图可视化配置类."""
    
    # 渲染配置 - 与前端Sigma图谱容器尺寸保持一致
    default_width: int = 1000
    default_height: int = 600
    wait_time: int = 2000  # 恢复到2秒等待时间
    max_nodes: int = 100
    
    # 颜色配置 - 使用项目设计风格
    color_scheme: Dict[str, str] = field(default_factory=lambda: {
        'primary': '#2055f3',      # 深蓝色 - 核心节点
        'secondary': '#4ECDC4',    # 温和薄荷绿 - 重要节点
        'accent': '#8193ff',       # 浅紫色 - 中等节点
        'tertiary': '#f88264',     # 橙色 - 一般节点
        'background': '#ffffff',   # 背景色
        'border': '#e0e0e0'        # 边框色
    })
    
    # 路径配置
    template_dir: str = 'templates'
    output_dir: str = 'output'
    assets_dir: str = 'assets'
    
    # 依赖配置
    nodejs_timeout: int = 10
    puppeteer_timeout: int = 30  # 恢复到合理的30秒超时
    browser_args: list = field(default_factory=lambda: [
        # Docker必需参数 (简化版，恢复性能)
        '--no-sandbox',
        '--disable-setuid-sandbox',
        '--disable-dev-shm-usage',
        '--disable-gpu'
    ])
    
    # 性能配置
    enable_cache: bool = True
    cache_size: int = 10
    batch_size: int = 5
    
    # 节点筛选配置
    enable_smart_filtering: bool = True  # 启用智能节点筛选
    min_connectivity_threshold: float = 0.1  # 最小连通性阈值(降低以保留更多节点)
    max_isolated_nodes: int = 5  # 最大允许的孤立节点数量
    
    def __post_init__(self):
        """初始化后处理."""
        # 确保路径是绝对路径
        if not os.path.isabs(self.template_dir):
            self.template_dir = os.path.join(os.path.dirname(__file__), self.template_dir)
        if not os.path.isabs(self.assets_dir):
            self.assets_dir = os.path.join(os.path.dirname(__file__), self.assets_dir)


class ConfigManager:
    """配置管理器 - 单例模式."""
    
    _instance: Optional['ConfigManager'] = None
    _config: Optional[GraphConfig] = None
    
    def __new__(cls) -> 'ConfigManager':
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def get_config(self) -> GraphConfig:
        """获取配置实例."""
        if self._config is None:
            self._config = GraphConfig()
        return self._config
    
    def update_config(self, **kwargs) -> None:
        """更新配置."""
        if self._config is None:
            self._config = GraphConfig()
        
        for key, value in kwargs.items():
            if hasattr(self._config, key):
                setattr(self._config, key, value)
    
    def reset_config(self) -> None:
        """重置配置为默认值."""
        self._config = GraphConfig()


# 全局配置管理器实例
config_manager = ConfigManager()


def get_config() -> GraphConfig:
    """获取全局配置."""
    return config_manager.get_config()


def update_config(**kwargs) -> None:
    """更新全局配置."""
    config_manager.update_config(**kwargs)
