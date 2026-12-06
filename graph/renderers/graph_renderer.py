"""
Copyright (c) 2025 yanguangshun. All rights reserved.

图渲染器 - 重构后的D3.js图谱渲染器.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import os
import json
import tempfile
import subprocess
from typing import Dict, List, Any, Optional
from pathlib import Path

from ..base import BaseRenderer
from ..config import GraphConfig


class GraphRenderer(BaseRenderer):
    """重构后的图渲染器."""
    
    def __init__(self, config: Optional[GraphConfig] = None):
        super().__init__(config)
        self.template_name = "graph_template.html"
    
    def render(self, data: Dict[str, Any], output_path: str, 
               width: int = None, height: int = None, 
               title: str = "知识图谱可视化") -> bool:
        """渲染知识图谱为图片."""
        try:
            # 使用配置中的默认值
            width = width or self.config.default_width
            height = height or self.config.default_height
            
            self.logger.info(f"开始渲染知识图谱: {len(data.get('nodes', []))} 个节点")
            
            # 验证数据
            if not self._validate_data(data):
                return False
            
            # 检查依赖
            dependencies = self._check_dependencies()
            if not all(dependencies.values()):
                self.logger.error(f"依赖项检查失败: {dependencies}")
                return False
            
            # 创建临时HTML文件
            temp_html_path = self._create_temp_html(data, width, height, title)
            if not temp_html_path:
                return False
            
            try:
                # 使用Puppeteer生成图片
                success = self._generate_image_with_puppeteer(
                    temp_html_path, output_path, width, height
                )
                
                if success:
                    self.logger.info(f"图片生成成功: {output_path}")
                    return True
                else:
                    self.logger.error("Puppeteer图片生成失败")
                    return False
                    
            finally:
                # 清理临时文件
                try:
                    os.unlink(temp_html_path)
                except:
                    pass
                    
        except Exception as e:
            self.logger.error(f"图片渲染失败: {str(e)}")
            return False
    
    def _get_template_name(self) -> str:
        return self.template_name
    
    def _get_required_fields(self) -> List[str]:
        return ['nodes', 'links']
    
    def _clean_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """清洗图数据，移除悬空的连接."""
        nodes = data.get('nodes', [])
        links = data.get('links', [])
        
        if not nodes or not links:
            return data
            
        node_ids = {node['id'] for node in nodes}
        
        original_link_count = len(links)
        cleaned_links = [
            link for link in links 
            if link.get('source') in node_ids and link.get('target') in node_ids
        ]
        
        cleaned_link_count = len(cleaned_links)
        if original_link_count != cleaned_link_count:
            self.logger.warning(
                f"移除了 {original_link_count - cleaned_link_count} 个悬空连接"
            )
            data['links'] = cleaned_links
            # 可选：更新统计信息
            if 'stats' in data:
                data['stats']['link_count'] = cleaned_link_count
        
        return data

    def _create_temp_html(self, graph_data: Dict[str, Any], width: int, height: int, title: str) -> Optional[str]:
        """创建包含图数据的临时HTML文件."""
        try:
            # 清洗数据
            graph_data = self._clean_data(graph_data)

            # 读取模板文件
            template_path = os.path.join(self.config.template_dir, self.template_name)
            with open(template_path, 'r', encoding='utf-8') as f:
                template_content = f.read()
            
            # 准备图数据JSON
            graph_json = json.dumps(graph_data, ensure_ascii=False, indent=2)
            
            # 获取D3文件的绝对路径
            d3_path = os.path.join(self.config.assets_dir, "d3.v7.min.js")
            d3_file_url = f"file://{d3_path}"
            
            # 替换模板中的占位符
            html_content = template_content.replace(
                'const graphData = null; /*GRAPH_DATA_PLACEHOLDER*/', f'const graphData = {graph_json};'
            ).replace(
                '/*TITLE_PLACEHOLDER*/', title
            ).replace(
                'src="assets/d3.v7.min.js"', f'src="{d3_file_url}"'
            )
            
            # 调整容器尺寸
            html_content = html_content.replace('width: 2048px;', f'width: {width}px;')
            html_content = html_content.replace('height: 1536px;', f'height: {height}px;')
            html_content = html_content.replace('const width = 2048;', f'const width = {width};')
            html_content = html_content.replace('const height = 1536;', f'const height = {height};')
            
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
                                     width: int, height: int) -> bool:
        """使用Puppeteer生成图片."""
        try:
            # 创建Puppeteer脚本
            puppeteer_script = self._create_puppeteer_script(
                html_path, output_path, width, height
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
                    timeout=self.config.puppeteer_timeout
                )
                
                # 调试：始终打印Puppeteer的输出
                if result.stdout:
                    self.logger.info(f"Puppeteer stdout:\n{result.stdout}")
                if result.stderr:
                    self.logger.warning(f"Puppeteer stderr:\n{result.stderr}")

                if result.returncode == 0:
                    self.logger.info("Puppeteer脚本执行成功")
                    return os.path.exists(output_path)
                else:
                    self.logger.error(f"Puppeteer脚本执行失败 (返回码: {result.returncode})")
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
                               width: int, height: int) -> str:
        """创建Puppeteer脚本."""
        # 转换为绝对路径
        html_path = os.path.abspath(html_path)
        output_path = os.path.abspath(output_path)
        
        # 确保输出目录存在
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        # 获取Puppeteer模块路径
        graph_dir = os.path.dirname(os.path.dirname(__file__))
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
            args: {json.dumps(self.config.browser_args)},
            timeout: 60000,
            protocolTimeout: 60000
        }});
        
        console.log('创建页面...');
        const page = await browser.newPage();
        
        // 监听页面控制台输出 - 捕获调试信息
        page.on('console', msg => {{
            console.log('PAGE LOG:', msg.text());
        }});
        
        // 监听页面错误
        page.on('pageerror', err => {{
            console.error('PAGE ERROR:', err.message);
        }});
        
        // 设置视口大小
        await page.setViewport({{
            width: {width},
            height: {height},
            deviceScaleFactor: 2  // 高分辨率
        }});
        
        // 加载HTML文件
        console.log('加载HTML文件: {html_path}');
        // 增加时间戳以防止缓存
        const url = 'file://{html_path}?t=' + new Date().getTime();
        await page.goto(url, {{
            waitUntil: 'networkidle0', // 等待网络空闲
            timeout: 30000
        }});
        
        // 确保D3已加载
        await page.waitForFunction('typeof d3 !== "undefined"', {{ timeout: 10000 }});
        console.log('D3.js 已加载');

        // 等待D3图形完全加载
        console.log('等待D3图形加载...');
        await page.waitForSelector('#graph-svg', {{ timeout: 15000 }});
        
        // 等待图形渲染完成
        console.log('等待图形渲染稳定...');
        await new Promise(resolve => setTimeout(resolve, {self.config.wait_time}));
        
        // 等待所有动画完成
        await page.evaluate(() => {{
            return new Promise(resolve => {{
                // 等待D3动画完成
                setTimeout(resolve, 1000);
            }});
        }});
        
        // 读取SVG实际尺寸并按内容调整视口，避免大片空白
        const box = await page.evaluate(() => {{
            const svg = document.querySelector('#graph-svg');
            if (!svg) return {{ width: {width}, height: {height} }};
            const wAttr = parseInt(svg.getAttribute('width')) || 0;
            const hAttr = parseInt(svg.getAttribute('height')) || 0;
            const rect = svg.getBoundingClientRect();
            const w = Math.ceil(wAttr || rect.width || {width});
            const h = Math.ceil(hAttr || rect.height || {height});
            return {{ width: Math.max(400, w), height: Math.max(300, h) }};
        }});
        console.log('SVG实际尺寸:', box.width, 'x', box.height);
        await page.setViewport({{ width: box.width, height: box.height, deviceScaleFactor: 2 }});
        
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
