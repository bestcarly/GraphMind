"""
Copyright (c) 2025 yanguangshun. All rights reserved.

知识图谱生成器 - 重构后的版本，保持向后兼容.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import os
import logging
from typing import Dict, List, Any, Optional

from ..base import BaseGenerator
from ..renderers import GraphRenderer
from ..utils import GraphDataProcessor
from ..config import GraphConfig


class KnowledgeGraphGenerator(BaseGenerator):
    """重构后的知识图谱生成器，保持向后兼容."""
    
    def __init__(self, output_dir: Optional[str] = None, config: Optional[GraphConfig] = None):
        """
        初始化生成器.
        
        Args:
            output_dir: 输出目录，默认为当前目录下的graph/output
            config: 配置对象
        """
        super().__init__(output_dir, config)
        
        # 初始化组件
        self.data_processor = GraphDataProcessor(config)
        self.renderer = GraphRenderer(config)
        
        self.logger.info(f"知识图谱生成器初始化完成，输出目录: {self.output_dir}")
    
    def generate(self, relationships: List[Dict], entities: List[Dict] = None,
                 output_filename: str = "knowledge_graph.png",
                 max_nodes: int = None, width: int = None, height: int = None,
                 title: str = "知识图谱可视化") -> Optional[str]:
        """
        生成知识图谱图片 - 向后兼容接口.
        
        Args:
            relationships: 关系数据列表
            entities: 实体数据列表（可选）
            output_filename: 输出文件名
            max_nodes: 最大节点数量
            width: 图片宽度
            height: 图片高度
            title: 图谱标题
            
        Returns:
            生成的图片文件路径，失败时返回None
        """
        try:
            # 使用配置中的默认值
            max_nodes = max_nodes or self.config.max_nodes
            width = width or self.config.default_width
            height = height or self.config.default_height
            
            self.logger.info(f"开始生成知识图谱: {len(relationships)} 个关系")
            
            # 验证输入数据
            if not relationships:
                self.logger.warning("关系数据为空，无法生成图谱")
                return None
            
            # Step 1: 处理图数据
            self.logger.info("处理图数据...")
            graph_data = self.data_processor.process_graph_data(
                relationships=relationships,
                entities=entities,
                max_nodes=max_nodes
            )
            
            if not graph_data or not graph_data.get('nodes'):
                self.logger.error("图数据处理失败或结果为空")
                return None
            
            # 添加标题到图数据
            graph_data['title'] = title
            
            # Step 2: 计算布局位置
            self.logger.info("计算节点布局...")
            graph_data['nodes'] = self.data_processor.calculate_layout_positions(
                nodes=graph_data['nodes'],
                links=graph_data['links'],
                width=width,
                height=height
            )
            
            # Step 3: 生成图片
            output_path = os.path.join(self.output_dir, output_filename)
            self.logger.info(f"生成图片: {output_path}")
            
            success = self.renderer.render(
                data=graph_data,
                output_path=output_path,
                width=width,
                height=height,
                title=title
            )
            
            if success and os.path.exists(output_path):
                # 验证图片文件
                file_size = os.path.getsize(output_path)
                if file_size > 1000:  # 至少1KB
                    self.logger.info(f"知识图谱生成成功: {output_path} ({file_size} bytes)")
                    
                    # 同时保存图数据JSON（用于调试）
                    json_path = output_path.replace('.png', '_data.json')
                    self.data_processor.export_graph_data(graph_data, json_path)
                    
                    return output_path
                else:
                    self.logger.error(f"生成的图片文件过小: {file_size} bytes")
                    return None
            else:
                self.logger.error("图片生成失败")
                return None
                
        except Exception as e:
            self.logger.error(f"知识图谱生成失败: {str(e)}")
            return None
    
    def generate_for_report(self, relationships: List[Dict], entities: List[Dict] = None,
                           project_name: str = "项目", report_output_dir: str = None, 
                           project_dir: str = None) -> Optional[str]:
        """
        为分析报告生成知识图谱 - 向后兼容接口.
        
        Args:
            relationships: 关系数据
            entities: 实体数据
            project_name: 项目名称
            report_output_dir: 报告输出目录
            project_dir: 项目目录名（用于文件名前缀）
            
        Returns:
            相对于报告的图片路径
        """
        try:
            # 如果指定了报告输出目录，使用该目录
            if report_output_dir:
                output_dir = report_output_dir
            else:
                output_dir = self.output_dir
            
            # 生成英文文件名，使用项目目录名作为前缀
            prefix = project_dir if project_dir else "project"
            filename = f"{prefix}_knowledge_graph.png"
            # 确保文件名只包含安全字符
            safe_filename = "".join(c for c in filename if c.isalnum() or c in "._-").strip()
            if not safe_filename.endswith('.png'):
                safe_filename += '.png'
            
            # 生成图谱 - 2K分辨率
            full_path = self.generate(
                relationships=relationships,
                entities=entities,
                output_filename=safe_filename,
                max_nodes=self.config.max_nodes,
                width=2048,
                height=1536,
                title=f"{project_name} 关系图谱"
            )
            
            if full_path:
                # 返回相对路径（相对于报告目录）
                if report_output_dir and os.path.commonpath([full_path, report_output_dir]):
                    rel_path = os.path.relpath(full_path, report_output_dir)
                else:
                    rel_path = os.path.basename(full_path)
                
                self.logger.info(f"报告图谱生成成功: {rel_path}")
                return rel_path
            else:
                return None
                
        except Exception as e:
            self.logger.error(f"报告图谱生成失败: {str(e)}")
            return None
    
    def check_dependencies(self) -> Dict[str, bool]:
        """
        检查依赖项是否可用 - 向后兼容接口.
        
        Returns:
            依赖项检查结果
        """
        return self.renderer._check_dependencies()
    
    def install_dependencies(self) -> bool:
        """
        安装必要的依赖项 - 向后兼容接口.
        
        Returns:
            是否安装成功
        """
        try:
            self.logger.info("开始安装依赖项...")
            
            # 安装Puppeteer
            import subprocess
            result = subprocess.run([
                'npm', 'install', 'puppeteer',
                '--save', '--no-audit', '--no-fund'
            ], capture_output=True, text=True, timeout=120)
            
            if result.returncode == 0:
                self.logger.info("Puppeteer安装成功")
                return True
            else:
                self.logger.error(f"Puppeteer安装失败: {result.stderr}")
                return False
                
        except Exception as e:
            self.logger.error(f"依赖项安装失败: {str(e)}")
            return False
    
    def get_graph_stats(self, relationships: List[Dict], entities: List[Dict] = None) -> Dict[str, Any]:
        """
        获取图数据统计信息 - 向后兼容接口.
        
        Args:
            relationships: 关系数据
            entities: 实体数据
            
        Returns:
            统计信息
        """
        try:
            # 处理数据获取统计信息
            graph_data = self.data_processor.process_graph_data(
                relationships=relationships,
                entities=entities,
                max_nodes=50  # 用于统计的最大节点数
            )
            
            stats = graph_data.get('stats', {})
            
            # 添加原始数据统计
            stats['raw_relationships'] = len(relationships)
            stats['raw_entities'] = len(entities) if entities else 0
            
            # 确保统计数据完整性
            if 'node_count' not in stats:
                stats['node_count'] = len(graph_data.get('nodes', []))
            if 'link_count' not in stats:
                stats['link_count'] = len(graph_data.get('links', []))
            if 'max_weight' not in stats:
                nodes = graph_data.get('nodes', [])
                stats['max_weight'] = max((n.get('weight', 0) for n in nodes), default=0)
            
            self.logger.info("图数据统计: %d 个原始关系, %d 个实际节点, %d 条实际连接", 
                           stats['raw_relationships'], stats['node_count'], stats['link_count'])
            
            return stats
            
        except Exception as e:
            self.logger.error(f"图数据统计失败: {str(e)}")
            return {
                'raw_relationships': len(relationships),
                'raw_entities': len(entities) if entities else 0,
                'node_count': 0,
                'link_count': 0,
                'max_weight': 0
            }
