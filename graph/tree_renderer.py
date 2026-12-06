"""
Copyright (c) 2025 yanguangshun. All rights reserved.

D3.js树形图渲染器, 专门用于生成层次化的树形结构图.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import contextlib
import json
import logging
import os
import subprocess
import tempfile
from typing import Any

logger = logging.getLogger(__name__)


class D3TreeRenderer:
    """D3.js树形图渲染器, 专门生成层次化结构图."""
    
    def __init__(self, template_dir: str | None = None):
        """
        初始化树形图渲染器。.
        
        Args:
            template_dir: 模板文件目录路径
        """
        self.logger = logger
        self.template_dir = template_dir or os.path.join(os.path.dirname(__file__), "templates")
        self.template_path = os.path.join(self.template_dir, "simple_tree_template.html")
        
        # 检查模板文件是否存在
        if not os.path.exists(self.template_path):
            msg = f"树形图模板文件不存在: {self.template_path}"
            raise FileNotFoundError(msg)
        
    def render_tree_image(self, tree_data: dict[str, Any], output_path: str,
                         width: int = 1200, height: int = 800,
                         wait_time: int = 3000, title: str = "社区结构图") -> bool:
        """
        渲染树形图为图片。.
        
        Args:
            tree_data: 树形数据(层次化结构)
            output_path: 输出图片路径
            width: 图片宽度
            height: 图片高度
            wait_time: 等待渲染完成的时间(毫秒)
            title: 图谱标题
            
        Returns
        -------
            是否成功生成图片
        """
        try:
            self.logger.info("开始渲染树形图: %s", title)
            
            # 检查Node.js是否可用
            if not self._check_nodejs():
                self.logger.error("Node.js环境不可用, 无法生成图片")
                return False
            
            # 创建临时HTML文件
            temp_html_path = self._create_temp_html(tree_data, width, height, title)
            if not temp_html_path:
                return False
            
            try:
                # 使用Puppeteer生成图片
                success = self._generate_image_with_puppeteer(
                    temp_html_path, output_path, width, height, wait_time
                )
                
                if success:
                    self.logger.info("树形图生成成功: %s", output_path)
                    return True
                self.logger.error("Puppeteer树形图生成失败")
                return False
                    
            finally:
                # 清理临时文件
                with contextlib.suppress(Exception):
                    os.unlink(temp_html_path)
                    
        except Exception:
            self.logger.exception("树形图渲染失败")
            return False
    
    def _check_nodejs(self) -> bool:
        """检查Node.js环境是否可用。."""
        try:
            result = subprocess.run(["node", "--version"],
                                  capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                self.logger.info("Node.js版本: %s", result.stdout.strip())
                return True
            return False
        except Exception:
            return False
    
    def _create_temp_html(self, tree_data: dict[str, Any], width: int, height: int, title: str) -> str:
        """创建临时HTML文件。."""
        try:
            # 读取模板文件
            with open(self.template_path, encoding="utf-8") as f:
                template_content = f.read()
            
            # 准备图数据JSON
            tree_json = json.dumps(tree_data, ensure_ascii=False, indent=2)
            self.logger.info("树形数据JSON长度: %d 字符", len(tree_json))
            self.logger.debug("树形数据内容: %s...", tree_json[:500])
            
            # 获取D3文件的绝对路径
            graph_dir = os.path.dirname(__file__)
            d3_path = os.path.join(graph_dir, "assets", "d3.v7.min.js")
            d3_file_url = f"file://{d3_path}"
            
            # 替换模板中的占位符
            html_content = template_content.replace(
                "const treeData = null; /*GRAPH_DATA_PLACEHOLDER*/", f"const treeData = {tree_json};"
            ).replace(
                "/*TITLE_PLACEHOLDER*/", title
            ).replace(
                'src="assets/d3.v7.min.js"', f'src="{d3_file_url}"'
            )
            
            # 验证替换是否成功
            if "const treeData = null; /*GRAPH_DATA_PLACEHOLDER*/" in html_content:
                self.logger.error("数据占位符替换失败!")
                return None
            if "/*TITLE_PLACEHOLDER*/" in html_content:
                self.logger.error("标题占位符替换失败!")
                return None
            
            self.logger.info("模板占位符替换成功")
            
            # 调整容器尺寸(2K分辨率)
            html_content = html_content.replace('width="2048"', f'width="{width}"')
            html_content = html_content.replace('height="1024"', f'height="{height-128}"')
            html_content = html_content.replace("width: 2048px;", f"width: {width}px;")
            html_content = html_content.replace("height: 1152px;", f"height: {height}px;")
            
            # 创建临时文件
            with tempfile.NamedTemporaryFile(mode="w", suffix=".html", delete=False, encoding="utf-8") as f:
                f.write(html_content)
                temp_path = f.name
            
            self.logger.debug("临时HTML文件已创建: %s", temp_path)
            return temp_path
            
        except Exception:
            self.logger.exception("创建临时HTML文件失败")
            return None
    

    
    def _generate_image_with_puppeteer(self, html_path: str, output_path: str,
                                     width: int, height: int, wait_time: int) -> bool:
        """使用Puppeteer生成图片。."""
        try:
            # 获取graph目录路径(puppeteer安装位置)
            graph_dir = os.path.dirname(__file__)
            
            # 创建Puppeteer脚本 - 优化版本, 增加调试输出
            puppeteer_script = f"""
const puppeteer = require('puppeteer');
const path = require('path');

(async () => {{
    console.log('启动浏览器...');
    const browser = await puppeteer.launch({{
        headless: true,
        args: [
            '--no-sandbox',
            '--disable-setuid-sandbox',
            '--disable-web-security',
            '--disable-features=VizDisplayCompositor',
            '--disable-dev-shm-usage'
        ]
    }});
    
    console.log('创建页面...');
    const page = await browser.newPage();
    await page.setViewport({{ width: {width}, height: {height} }});
    
    // 监听页面控制台输出
    page.on('console', msg => {{
        console.log('PAGE LOG:', msg.text());
    }});
    
    // 监听页面错误
    page.on('pageerror', err => {{
        console.error('PAGE ERROR:', err.message);
    }});
    
    const htmlPath = 'file://{html_path}';
    console.log('加载页面:', htmlPath);
    
    try {{
        await page.goto(htmlPath, {{
            waitUntil: 'networkidle0',  // 等待网络空闲
            timeout: 10000
        }});
        
        console.log('页面加载完成，等待D3渲染...');
        
        // 等待SVG元素创建
        await page.waitForSelector('#tree-svg', {{ timeout: 5000 }});
        console.log('SVG元素已找到');
        
        // 检查是否有节点被渲染
        const nodeCount = await page.evaluate(() => {{
            return document.querySelectorAll('.node').length;
        }});
        console.log('渲染的节点数量:', nodeCount);
        
        // 额外等待时间确保渲染完成
        await new Promise(resolve => setTimeout(resolve, 3000));
        
        console.log('开始截图...');
        await page.screenshot({{
            path: '{output_path}',
            type: 'png',
            fullPage: false
        }});
        
        console.log('截图完成');
        
    }} catch (error) {{
        console.error('页面处理错误:', error);
        throw error;
    }}
    
    await browser.close();
    console.log('浏览器已关闭');
}})().catch(err => {{
    console.error('Puppeteer错误:', err);
    process.exit(1);
}});
            """
            
            # 在graph目录下创建脚本文件
            script_path = os.path.join(graph_dir, "temp_tree_script.js")
            with open(script_path, "w", encoding="utf-8") as f:
                f.write(puppeteer_script)
            
            try:
                # 在graph目录下执行Puppeteer脚本 - 减少超时时间
                result = subprocess.run(
                    ["node", "temp_tree_script.js"],
                    cwd=graph_dir,  # 设置工作目录为graph目录
                    capture_output=True,
                    text=True,
                    timeout=15  # 减少到15秒
                )
                
                if result.returncode == 0:
                    self.logger.info("Puppeteer执行成功")
                    self.logger.info("Puppeteer输出: %s", result.stdout)
                    return True
                self.logger.error("Puppeteer执行失败: %s", result.stderr)
                self.logger.error("Puppeteer输出: %s", result.stdout)
                return False
                    
            finally:
                # 清理脚本文件
                with contextlib.suppress(Exception):
                    os.unlink(script_path)
                    
        except Exception:
            self.logger.exception("Puppeteer图片生成失败")
            return False
