"""
Copyright (c) 2025 yanguangshun. All rights reserved.

图可视化基础类和接口定义.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import logging
import subprocess
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from .config import GraphConfig, get_config


class BaseRenderer(ABC):
    """渲染器基类 - 定义统一的渲染接口."""
    
    def __init__(self, config: GraphConfig | None = None):
        """
        初始化渲染器.

        Args:
            config: 配置对象，如果为None则使用全局配置
        """
        self.config = config or get_config()
        self.logger = logging.getLogger(self.__class__.__name__)
    
    @abstractmethod
    def render(self, data: dict[str, Any], output_path: str,
               width: int | None = None, height: int | None = None,
               title: str = "图可视化") -> bool:
        """
        渲染图数据为图片.

        Args:
            data: 图数据
            output_path: 输出路径
            width: 图片宽度
            height: 图片高度
            title: 标题

        Returns:
            是否成功
        """
    
    def _check_dependencies(self) -> dict[str, bool]:
        """检查依赖项."""
        dependencies = {
            "nodejs": False,
            "puppeteer": False,
            "template": False
        }
        
        try:
            # 检查Node.js
            result = subprocess.run(
                ["node", "--version"],
                capture_output=True,
                text=True,
                timeout=self.config.nodejs_timeout
            )
            dependencies["nodejs"] = result.returncode == 0
            
            # 检查Puppeteer
            puppeteer_path = Path(__file__).parent / "node_modules" / "puppeteer"
            dependencies["puppeteer"] = puppeteer_path.exists()
            
            # 检查模板文件
            template_path = Path(self.config.template_dir) / self._get_template_name()
            dependencies["template"] = template_path.exists()
            
        except Exception:
            self.logger.exception("依赖项检查失败")
        
        return dependencies
    
    @abstractmethod
    def _get_template_name(self) -> str:
        """获取模板文件名."""
    
    def _validate_data(self, data: dict[str, Any]) -> bool:
        """验证数据格式."""
        if not isinstance(data, dict):
            return False
        
        required_fields = self._get_required_fields()
        for field in required_fields:
            if field not in data:
                self.logger.error("缺少必要字段: %s", field)
                return False
        
        return True
    
    @abstractmethod
    def _get_required_fields(self) -> list[str]:
        """获取必要字段列表."""


class BaseGenerator(ABC):
    """生成器基类 - 定义统一的生成接口."""
    
    def __init__(self, output_dir: str | None = None, config: GraphConfig | None = None):
        """
        初始化生成器.

        Args:
            output_dir: 输出目录
            config: 配置对象
        """
        self.config = config or get_config()
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # 设置输出目录
        if output_dir:
            self.output_dir = output_dir
        else:
            current_dir = Path(__file__).parent
            self.output_dir = current_dir / self.config.output_dir
        
        # 确保输出目录存在
        Path(self.output_dir).mkdir(parents=True, exist_ok=True)
        
        self.logger.info("%s 初始化完成，输出目录: %s", self.__class__.__name__, self.output_dir)
    
    @abstractmethod
    def generate(self, data: Any, **kwargs) -> str | None:
        """
        生成图可视化.

        Args:
            data: 输入数据
            **kwargs: 其他参数

        Returns:
            生成的图片路径
        """
    
    def get_stats(self, data: Any) -> dict[str, Any]:
        """获取数据统计信息."""
        return {}
    
    def cleanup_output_dir(self, keep_recent: int = 5) -> None:
        """清理输出目录."""
        try:
            output_path = Path(self.output_dir)
            if not output_path.exists():
                return
            
            # 获取所有PNG文件
            png_files = []
            for filepath in output_path.iterdir():
                if filepath.suffix == ".png":
                    mtime = filepath.stat().st_mtime
                    png_files.append((mtime, filepath))
            
            # 按时间排序
            png_files.sort(reverse=True)
            
            # 删除旧文件
            for i, (_, filepath) in enumerate(png_files):
                if i >= keep_recent:
                    try:
                        filepath.unlink()
                        # 同时删除对应的JSON文件
                        json_path = filepath.with_suffix("_data.json")
                        if json_path.exists():
                            json_path.unlink()
                        
                        self.logger.info("删除旧文件: %s", filepath.name)
                    except Exception:
                        self.logger.warning("删除文件失败: %s", filepath)
            
        except Exception:
            self.logger.exception("清理输出目录失败")


class DependencyManager:
    """依赖管理器 - 统一管理Node.js和Puppeteer依赖."""
    
    def __init__(self, config: GraphConfig | None = None):
        self.config = config or get_config()
        self.logger = logging.getLogger(self.__class__.__name__)
    
    def check_dependencies(self) -> dict[str, bool]:
        """检查所有依赖项."""
        return {
            "nodejs": self._check_nodejs(),
            "puppeteer": self._check_puppeteer(),
            "templates": self._check_templates()
        }
    
    def _check_nodejs(self) -> bool:
        """检查Node.js."""
        try:
            result = subprocess.run(
                ["node", "--version"],
                capture_output=True,
                text=True,
                timeout=self.config.nodejs_timeout
            )
            if result.returncode == 0:
                self.logger.info("Node.js版本: %s", result.stdout.strip())
                return True
            return False
        except Exception:
            self.logger.exception("Node.js检查失败")
            return False
    
    def _check_puppeteer(self) -> bool:
        """检查Puppeteer."""
        try:
            puppeteer_path = Path(__file__).parent / "node_modules" / "puppeteer"
            return puppeteer_path.exists()
        except Exception:
            return False
    
    def _check_templates(self) -> bool:
        """检查模板文件."""
        try:
            template_files = [
                "graph_template.html",
                "simple_tree_template.html",
                "tree_template.html"
            ]
            
            for template_file in template_files:
                template_path = Path(self.config.template_dir) / template_file
                if not template_path.exists():
                    self.logger.warning("模板文件不存在: %s", template_path)
                    return False
            
            return True
        except Exception:
            return False
    
    def install_puppeteer(self) -> bool:
        """安装Puppeteer."""
        try:
            self.logger.info("开始安装Puppeteer...")
            
            result = subprocess.run([
                "npm", "install", "puppeteer",
                "--save", "--no-audit", "--no-fund"
            ], capture_output=True, text=True, timeout=120)
            
            if result.returncode == 0:
                self.logger.info("Puppeteer安装成功")
                return True
            else:
                self.logger.error("Puppeteer安装失败: %s", result.stderr)
                return False
                
        except Exception:
            self.logger.exception("依赖项安装失败")
            return False
