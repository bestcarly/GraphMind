"""
Copyright (c) 2025 yanguangshun. All rights reserved.

树形图渲染器 - 重构后的D3.js树形图渲染器.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import os
import json
import tempfile
import subprocess
import contextlib
from typing import Dict, List, Any, Optional

from ..base import BaseRenderer
from ..config import GraphConfig


class TreeRenderer(BaseRenderer):
    """重构后的树形图渲染器."""
    
    def __init__(self, config: Optional[GraphConfig] = None):
        super().__init__(config)
        self.template_name = "simple_tree_template.html"
    
    def render(self, data: Dict[str, Any], output_path: str, 
               width: int = None, height: int = None, 
               title: str = "社区结构图") -> bool:
        """渲染树形图为图片."""
        try:
            # 使用配置中的默认值
            width = width or self.config.default_width
            height = height or self.config.default_height
            
            self.logger.info(f"开始渲染树形图: {title}")
            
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
                    self.logger.info(f"树形图生成成功: {output_path}")
                    return True
                else:
                    self.logger.error("Puppeteer树形图生成失败")
                    return False
                    
            finally:
                # 清理临时文件
                with contextlib.suppress(Exception):
                    os.unlink(temp_html_path)
                    
        except Exception as e:
            self.logger.error(f"树形图渲染失败: {str(e)}")
            return False
    
    def _get_template_name(self) -> str:
        return self.template_name
    
    def _get_required_fields(self) -> List[str]:
        return ['name']  # 树形数据至少需要name字段
    
    def _create_temp_html(self, tree_data: Dict[str, Any], width: int, height: int, title: str) -> Optional[str]:
        """创建临时HTML文件."""
        try:
            # 读取模板文件
            template_path = os.path.join(self.config.template_dir, self.template_name)
            with open(template_path, encoding="utf-8") as f:
                template_content = f.read()
            
            # 准备图数据JSON
            tree_json = json.dumps(tree_data, ensure_ascii=False, indent=2)
            self.logger.info(f"树形数据JSON长度: {len(tree_json)} 字符")
            self.logger.debug(f"树形数据内容: {tree_json[:500]}...")
            
            # 获取D3文件的绝对路径
            d3_path = os.path.join(self.config.assets_dir, "d3.v7.min.js")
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
            
            # 调整容器尺寸
            html_content = html_content.replace('width="2048"', f'width="{width}"')
            html_content = html_content.replace('height="1024"', f'height="{height-128}"')
            html_content = html_content.replace("width: 2048px;", f"width: {width}px;")
            html_content = html_content.replace("height: 1152px;", f"height: {height}px;")
            
            # 创建临时文件
            with tempfile.NamedTemporaryFile(mode="w", suffix=".html", delete=False, encoding="utf-8") as f:
                f.write(html_content)
                temp_path = f.name
            
            self.logger.debug(f"临时HTML文件已创建: {temp_path}")
            return temp_path
            
        except Exception as e:
            self.logger.error(f"创建临时HTML文件失败: {str(e)}")
            return None
    
    def _generate_image_with_puppeteer(self, html_path: str, output_path: str,
                                     width: int, height: int) -> bool:
        """使用Puppeteer生成图片."""
        try:
            # 获取graph目录路径
            graph_dir = os.path.dirname(os.path.dirname(__file__))
            
            # 创建Puppeteer脚本（使用占位符避免Python f-string花括号转义问题）
            script_template = r"""
const puppeteer = require('puppeteer');
const path = require('path');

(async () => {
    console.log('启动浏览器...');
    
    // 动态检测Chrome路径 (支持Docker和本地环境)
    const fs = require('fs');
    let executablePath = null;
    
    // Docker环境中的Chrome路径 (优先Chromium)
    const dockerChromePaths = [
        '/usr/bin/chromium',
        '/usr/bin/chromium-browser',
        '/usr/bin/google-chrome-stable',
        '/usr/bin/google-chrome'
    ];
    
    // 本地环境Chrome路径
    const localChromePaths = [
        process.env.CHROME_BIN,
        process.env.PUPPETEER_EXECUTABLE_PATH,
        '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
        'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
        'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe'
    ];
    
    const allPaths = [...dockerChromePaths, ...localChromePaths].filter(Boolean);
    
    for (const chromePath of allPaths) {
        try {
            if (fs.existsSync(chromePath)) {
                executablePath = chromePath;
                console.log('找到Chrome路径:', executablePath);
                break;
            }
        } catch (e) {
            // 忽略访问错误，继续尝试
        }
    }
    
    const launchOptions = {
        headless: true,
        args: %%BROWSER_ARGS%%
    };
    
    // 如果找到了Chrome路径，使用指定路径
    if (executablePath) {
        launchOptions.executablePath = executablePath;
        console.log('使用Chrome路径:', executablePath);
    } else {
        console.log('使用Puppeteer默认Chrome');
    }
    
    const browser = await puppeteer.launch(launchOptions);
    
    console.log('创建页面...');
    const page = await browser.newPage();
    // 初始视口，仅用于加载
    await page.setViewport({ width: %%WIDTH%%, height: %%HEIGHT%%, deviceScaleFactor: 2 });
    
    // 监听页面控制台输出
    page.on('console', msg => {
        console.log('PAGE LOG:', msg.text());
    });
    
    // 监听页面错误
    page.on('pageerror', err => {
        console.error('PAGE ERROR:', err.message);
    });
    
    const htmlPath = '%%HTML_PATH%%';
    console.log('加载页面:', htmlPath);
    
    try {
        console.log('开始加载HTML页面...');
        await page.goto(htmlPath, {
            waitUntil: 'networkidle0',
            timeout: 10000  // 恢复到10秒页面加载超时
        });
        
        console.log('页面加载完成，等待D3渲染...');
        
        // 等待SVG元素创建
        await page.waitForSelector('#tree-svg', { timeout: 5000 });
        console.log('SVG元素已找到');
        
        // 检查是否有节点被渲染
        const nodeCount = await page.evaluate(() => {
            return document.querySelectorAll('.node').length;
        });
        console.log('渲染的节点数量:', nodeCount);
        
        // 额外等待时间确保渲染完成
        await new Promise(resolve => setTimeout(resolve, %%WAIT_MS%%));

        // 读取SVG实际尺寸并按内容调整视口，避免大片空白
        const box = await page.evaluate(() => {
            const svg = document.querySelector('#tree-svg');
            if (!svg) return { width: %%WIDTH%%, height: %%HEIGHT%% };
            const wAttr = parseInt(svg.getAttribute('width')) || 0;
            const hAttr = parseInt(svg.getAttribute('height')) || 0;
            const rect = svg.getBoundingClientRect();
            const w = Math.ceil(wAttr || rect.width || %%WIDTH%%);
            const h = Math.ceil(hAttr || rect.height || %%HEIGHT%%);
            return { width: Math.max(400, w), height: Math.max(300, h) };
        });
        console.log('SVG实际尺寸:', box.width, 'x', box.height);
        await page.setViewport({ width: box.width, height: box.height, deviceScaleFactor: 2 });
        
        console.log('开始截图...');
        await page.screenshot({
            path: '%%OUTPUT_PATH%%',
            type: 'png',
            fullPage: false
        });
        
        console.log('截图完成');
        
    } catch (error) {
        console.error('页面处理错误:', error);
        throw error;
    }
    
    await browser.close();
    console.log('浏览器已关闭');
})().catch(err => {
    console.error('Puppeteer错误:', err);
    process.exit(1);
});
            """

            puppeteer_script = (
                script_template
                .replace('%%BROWSER_ARGS%%', json.dumps(self.config.browser_args))
                .replace('%%WIDTH%%', str(width))
                .replace('%%HEIGHT%%', str(height))
                .replace('%%WAIT_MS%%', str(self.config.wait_time))
                .replace('%%HTML_PATH%%', f"file://{html_path}")
                .replace('%%OUTPUT_PATH%%', output_path.replace('\\', '\\\\'))
            )
            
            # 在graph目录下创建脚本文件
            script_path = os.path.join(graph_dir, "temp_tree_script.js")
            with open(script_path, "w", encoding="utf-8") as f:
                f.write(puppeteer_script)
            
            try:
                # 在graph目录下执行Puppeteer脚本
                result = subprocess.run(
                    ["node", "temp_tree_script.js"],
                    cwd=graph_dir,
                    capture_output=True,
                    text=True,
                    timeout=self.config.puppeteer_timeout
                )
                
                if result.returncode == 0:
                    self.logger.info("Puppeteer执行成功")
                    self.logger.info(f"Puppeteer输出: {result.stdout}")
                    return True
                else:
                    self.logger.error(f"Puppeteer执行失败: {result.stderr}")
                    self.logger.error(f"Puppeteer输出: {result.stdout}")
                    return False
                    
            finally:
                # 清理脚本文件
                with contextlib.suppress(Exception):
                    os.unlink(script_path)
                    
        except Exception as e:
            self.logger.error(f"Puppeteer图片生成失败: {str(e)}")
            return False
