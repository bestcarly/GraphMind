"""
Copyright (c) 2025 yanguangshun. All rights reserved.

D3.js图谱渲染器，使用Puppeteer生成高质量图片。

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import os
import json
import logging
import subprocess
import tempfile
from typing import Dict, List, Any, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


class D3GraphRenderer:
    """D3.js图谱渲染器，负责生成知识图谱图片。"""
    
    def __init__(self, template_dir: str = None):
        """
        初始化渲染器。
        
        Args:
            template_dir: 模板文件目录路径
        """
        self.logger = logger
        self.template_dir = template_dir or os.path.join(os.path.dirname(__file__), 'templates')
        self.template_path = os.path.join(self.template_dir, 'graph_template.html')
        
        # 检查模板文件是否存在
        if not os.path.exists(self.template_path):
            raise FileNotFoundError(f"图谱模板文件不存在: {self.template_path}")
    
    def render_graph_image(self, graph_data: Dict[str, Any], output_path: str, 
                          width: int = 1200, height: int = 800, 
                          wait_time: int = 3000, title: str = "知识图谱可视化") -> bool:
        """
        渲染知识图谱为图片。
        
        Args:
            graph_data: 图数据（包含nodes和links）
            output_path: 输出图片路径
            width: 图片宽度
            height: 图片高度
            wait_time: 等待渲染完成的时间（毫秒）
            title: 图谱标题
            
        Returns:
            是否成功生成图片
        """
        try:
            self.logger.info(f"开始渲染知识图谱: {len(graph_data.get('nodes', []))} 个节点")
            
            # 检查Node.js是否可用
            if not self._check_nodejs():
                self.logger.error("Node.js环境不可用，无法生成图片")
                return False
            
            # 创建临时HTML文件
            temp_html_path = self._create_temp_html(graph_data, width, height, title)
            if not temp_html_path:
                return False
            
            try:
                # 使用Puppeteer生成图片
                success = self._generate_image_with_puppeteer(
                    temp_html_path, output_path, width, height, wait_time
                )
                
                if success:
                    self.logger.info(f"图片生成成功: {output_path}")
                    return True
                else:
                    self.logger.error("Puppeteer图片生成失败")
                    return False
                    
            finally:
                # 清理临时文件 (暂时禁用以便调试)
                self.logger.info(f"临时HTML文件保留以供调试: {temp_html_path}")
                # try:
                #     os.unlink(temp_html_path)
                # except:
                #     pass
                    
        except Exception as e:
            self.logger.error(f"图片渲染失败: {str(e)}")
            return False
    
    def _check_nodejs(self) -> bool:
        """检查Node.js环境是否可用。"""
        try:
            result = subprocess.run(['node', '--version'], 
                                  capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                self.logger.info(f"Node.js版本: {result.stdout.strip()}")
                return True
            else:
                self.logger.error("Node.js不可用")
                return False
        except Exception as e:
            self.logger.error(f"Node.js检查失败: {str(e)}")
            return False
    
    def _create_temp_html(self, graph_data: Dict[str, Any], width: int, height: int, title: str = "知识图谱可视化") -> Optional[str]:
        """创建包含图数据的临时HTML文件。"""
        try:
            # 读取模板文件
            with open(self.template_path, 'r', encoding='utf-8') as f:
                template_content = f.read()
            
            # 准备图数据JSON
            graph_json = json.dumps(graph_data, ensure_ascii=False, indent=2)
            
            # 获取D3文件的绝对路径
            graph_dir = os.path.dirname(__file__)
            d3_path = os.path.join(graph_dir, "assets", "d3.v7.min.js")
            d3_file_url = f"file://{d3_path}"
            
            # 替换模板中的占位符
            html_content = template_content.replace(
                'const graphData = null; /*GRAPH_DATA_PLACEHOLDER*/', f'const graphData = {graph_json};'
            ).replace(
                '/*TITLE_PLACEHOLDER*/', title
            ).replace(
                'src="assets/d3.v7.min.js"', f'src="{d3_file_url}"'
            )
            
            # 替换尺寸占位符
            html_content = html_content.replace(
                'const width = 2048; /*WIDTH_PLACEHOLDER*/', f'const width = {width};'
            ).replace(
                'const height = 1536; /*HEIGHT_PLACEHOLDER*/', f'const height = {height};'
            )

            # 同样替换CSS中的硬编码尺寸
            html_content = html_content.replace('width: 2048px;', f'width: {width}px;')
            html_content = html_content.replace('height: 1536px;', f'height: {height}px;')
            
            # 创建临时文件
            temp_fd, temp_path = tempfile.mkstemp(suffix='.html', prefix='graph_')
            try:
                with os.fdopen(temp_fd, 'w', encoding='utf-8') as f:
                    f.write(html_content)
                
                self.logger.info(f"临时HTML文件创建成功: {temp_path}")
                return temp_path
                
            except Exception as e:
                os.close(temp_fd)
                raise e
                
        except Exception as e:
            self.logger.error(f"创建临时HTML文件失败: {str(e)}")
            return None
    
    def _generate_image_with_puppeteer(self, html_path: str, output_path: str, 
                                     width: int, height: int, wait_time: int) -> bool:
        """使用Puppeteer生成图片。"""
        try:
            # 创建Puppeteer脚本
            puppeteer_script = self._create_puppeteer_script(
                html_path, output_path, width, height, wait_time
            )
            
            # 创建临时脚本文件
            temp_fd, script_path = tempfile.mkstemp(suffix='.js', prefix='puppeteer_')
            try:
                with os.fdopen(temp_fd, 'w', encoding='utf-8') as f:
                    f.write(puppeteer_script)
                
                # 运行Puppeteer脚本
                result = subprocess.run(
                    ['node', script_path],
                    capture_output=True,
                    text=True,
                    timeout=30
                )
                
                if result.returncode == 0:
                    self.logger.info("Puppeteer脚本执行成功")
                    return os.path.exists(output_path)
                else:
                    self.logger.error(f"Puppeteer脚本执行失败: {result.stderr}")
                    return False
                    
            finally:
                try:
                    os.unlink(script_path)
                except:
                    pass
                    
        except Exception as e:
            self.logger.error(f"Puppeteer图片生成失败: {str(e)}")
            return False
    
    def _create_puppeteer_script(self, html_path: str, output_path: str, 
                               width: int, height: int, wait_time: int) -> str:
        """创建Puppeteer脚本。"""
        # 转换为绝对路径
        html_path = os.path.abspath(html_path)
        output_path = os.path.abspath(output_path)
        
        # 确保输出目录存在
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        # 获取Puppeteer模块路径
        graph_dir = os.path.dirname(__file__)
        puppeteer_path = os.path.join(graph_dir, 'node_modules', 'puppeteer')
        
        script = f"""
// 设置模块搜索路径
process.env.NODE_PATH = '{graph_dir}/node_modules';
require('module')._initPaths();

const puppeteer = require('puppeteer');
const fs = require('fs');

(async () => {{
    let browser;
    try {{
        console.log('启动浏览器...');
        browser = await puppeteer.launch({{
            headless: 'new',
            args: [
                '--no-sandbox',
                '--disable-setuid-sandbox',
                '--disable-dev-shm-usage',
                '--disable-gpu'
            ],
            timeout: 60000,
            protocolTimeout: 60000
        }});
        
        console.log('创建页面...');
        const page = await browser.newPage();
        
        // 设置视口大小
        await page.setViewport({{
            width: {width},
            height: {height},
            deviceScaleFactor: 2  // 高分辨率
        }});
        
        // 加载HTML文件
        console.log('加载HTML文件: {html_path}');
        await page.goto('file://{html_path}', {{
            waitUntil: 'domcontentloaded',
            timeout: 30000
        }});
        
        // 等待D3图形完全加载
        console.log('等待D3图形加载...');
        await page.waitForSelector('#graph-svg', {{ timeout: 15000 }});
        
        // 等待图形渲染完成
        console.log('等待图形渲染稳定...');
        await new Promise(resolve => setTimeout(resolve, {wait_time}));
        
        // 等待所有动画完成
        await page.evaluate(() => {{
            return new Promise(resolve => {{
                // 等待D3动画完成
                setTimeout(resolve, 1000);
            }});
        }});
        
        // 截图
        console.log('生成截图: {output_path}');
        await page.screenshot({{
            path: '{output_path}',
            type: 'png',
            fullPage: false
        }});
        
        console.log('图片生成完成!');
        
    }} catch (error) {{
        console.error('生成图片时发生错误:', error);
        process.exit(1);
    }} finally {{
        if (browser) {{
            await browser.close();
        }}
    }}
}})();
"""
        return script
    
    def render_graph_svg(self, graph_data: Dict[str, Any], output_path: str) -> bool:
        """
        渲染知识图谱为SVG格式。
        
        Args:
            graph_data: 图数据
            output_path: 输出SVG路径
            
        Returns:
            是否成功生成SVG
        """
        try:
            # 这里可以实现SVG生成逻辑
            # 目前先用PNG作为主要输出格式
            self.logger.info("SVG生成功能待实现")
            return False
            
        except Exception as e:
            self.logger.error(f"SVG渲染失败: {str(e)}")
            return False
    
    def get_supported_formats(self) -> List[str]:
        """获取支持的输出格式。"""
        return ['png', 'jpg', 'jpeg']
    
    def validate_graph_data(self, graph_data: Dict[str, Any]) -> bool:
        """验证图数据格式是否正确。"""
        try:
            # 检查必要字段
            if not isinstance(graph_data, dict):
                return False
            
            if 'nodes' not in graph_data or 'links' not in graph_data:
                return False
            
            nodes = graph_data['nodes']
            links = graph_data['links']
            
            if not isinstance(nodes, list) or not isinstance(links, list):
                return False
            
            # 检查节点格式
            for node in nodes:
                if not isinstance(node, dict) or 'id' not in node:
                    return False
            
            # 检查边格式
            for link in links:
                if not isinstance(link, dict) or 'source' not in link or 'target' not in link:
                    return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"图数据验证失败: {str(e)}")
            return False
