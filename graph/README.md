# GraphMind 知识图谱可视化包

## 📋 概述

GraphMind 是一个专业的知识图谱可视化包，提供从原始数据到高质量图片的完整解决方案。该包集成了智能数据处理、多种图谱生成算法和专业的D3.js渲染引擎，能够生成美观、清晰的知识图谱可视化图片。

## 🏗️ 包结构

```
graph/
├── __init__.py                    # 包入口，提供统一接口
├── config.py                      # 配置管理系统
├── base.py                        # 基础类和接口定义
├── generator.py                   # 主生成器类
├── renderer.py                    # D3.js渲染器
├── utils.py                       # 数据处理工具
├── community_generator.py         # 社区图谱生成器
├── community_tree_generator.py    # 社区树形图生成器
├── tree_renderer.py              # 树形图渲染器
├── debug_graph.html              # 调试用HTML文件
├── setup.js                      # Node.js环境设置
├── package.json                  # Node.js依赖配置
├── generators/                   # 生成器模块
│   ├── __init__.py
│   ├── knowledge_graph_generator.py    # 知识图谱生成器
│   ├── community_graph_generator.py    # 社区图谱生成器
│   └── community_tree_generator.py     # 社区树形图生成器
├── renderers/                    # 渲染器模块
│   ├── __init__.py
│   ├── graph_renderer.py         # 图谱渲染器
│   └── tree_renderer.py          # 树形图渲染器
├── templates/                    # HTML模板
│   ├── graph_template.html       # 图谱模板
│   └── simple_tree_template.html # 简单树形图模板
├── assets/                       # 静态资源
│   └── d3.v7.min.js             # D3.js库文件
└── output/                       # 输出目录
    ├── *.png                     # 生成的图片文件
    ├── *.json                    # 数据文件
    └── *.html                    # 调试文件
```

## 🚀 核心功能

### 1. 智能数据处理
- **连通性分析**: 自动识别节点间的连接关系
- **智能节点筛选**: 优先选择连通性好的核心节点
- **孤立节点过滤**: 自动过滤分散的孤立节点
- **权重计算**: 综合考虑节点重要性和连接质量

### 2. 多种图谱类型
- **知识图谱**: 展示实体间的关系网络
- **社区图谱**: 基于社区发现的图谱结构
- **树形图**: 层次化的树状结构展示

### 3. 专业渲染引擎
- **D3.js驱动**: 使用业界标准的D3.js可视化库
- **Puppeteer渲染**: 通过无头浏览器生成高质量图片
- **响应式设计**: 支持多种尺寸和分辨率
- **美观样式**: 专业的配色方案和视觉效果

## 📦 主要组件

### 生成器 (Generators)

#### KnowledgeGraphGenerator
```python
from graph import KnowledgeGraphGenerator

generator = KnowledgeGraphGenerator()
generator.generate_graph(
    relationships=relationships_data,
    entities=entities_data,
    output_path="knowledge_graph.png"
)
```

#### CommunityGraphGenerator
```python
from graph import CommunityGraphGenerator

generator = CommunityGraphGenerator()
generator.generate_community_graph(
    data=community_data,
    output_path="community_graph.png"
)
```

#### CommunityTreeGenerator
```python
from graph import CommunityTreeGenerator

generator = CommunityTreeGenerator()
generator.generate_tree(
    data=tree_data,
    output_path="community_tree.png"
)
```

### 渲染器 (Renderers)

#### GraphRenderer
- 基于D3.js的力导向图渲染
- 支持节点大小、颜色、标签自定义
- 自动布局优化

#### TreeRenderer
- 层次化树形结构渲染
- 支持展开/折叠功能
- 美观的节点样式

### 数据处理 (Utils)

#### GraphDataProcessor
```python
from graph import GraphDataProcessor

processor = GraphDataProcessor()
processed_data = processor.process_graph_data(
    relationships=raw_relationships,
    entities=raw_entities,
    max_nodes=50
)
```

## ⚙️ 配置系统

### 基础配置
```python
from graph.config import GraphConfig

config = GraphConfig(
    default_width=2048,           # 图片宽度
    default_height=1536,          # 图片高度
    max_nodes=50,                 # 最大节点数
    wait_time=2000,               # 渲染等待时间
    enable_smart_filtering=True,  # 启用智能筛选
    min_connectivity_threshold=0.3 # 连通性阈值
)
```

### 颜色配置
```python
color_scheme = {
    'primary': '#2055f3',      # 核心节点颜色
    'secondary': '#4ECDC4',    # 重要节点颜色
    'accent': '#8193ff',       # 中等节点颜色
    'background': '#ffffff',   # 背景颜色
    'text': '#333333'          # 文字颜色
}
```

## 🎯 使用示例

### 基础使用
```python
from graph import KnowledgeGraphGenerator

# 创建生成器
generator = KnowledgeGraphGenerator()

# 准备数据
relationships = [
    {"source": "实体A", "target": "实体B", "relation": "关系类型"},
    {"source": "实体B", "target": "实体C", "relation": "关系类型"}
]

entities = [
    {"name": "实体A", "type": "类型1", "weight": 0.8},
    {"name": "实体B", "type": "类型2", "weight": 0.9}
]

# 生成图谱
generator.generate_graph(
    relationships=relationships,
    entities=entities,
    output_path="my_knowledge_graph.png"
)
```

### 高级配置
```python
from graph import KnowledgeGraphGenerator
from graph.config import GraphConfig

# 自定义配置
config = GraphConfig(
    default_width=4096,
    default_height=3072,
    max_nodes=100,
    enable_smart_filtering=True,
    min_connectivity_threshold=0.5
)

# 使用自定义配置
generator = KnowledgeGraphGenerator(config=config)
generator.generate_graph(
    relationships=relationships,
    entities=entities,
    output_path="high_res_graph.png"
)
```

### 批量生成
```python
from graph import KnowledgeGraphGenerator

generator = KnowledgeGraphGenerator()

# 批量生成不同配置的图谱
configs = [
    {"max_nodes": 30, "suffix": "_small"},
    {"max_nodes": 50, "suffix": "_medium"},
    {"max_nodes": 100, "suffix": "_large"}
]

for config in configs:
    generator.generate_graph(
        relationships=relationships,
        entities=entities,
        output_path=f"graph{config['suffix']}.png",
        max_nodes=config["max_nodes"]
    )
```

## 🔧 技术特性

### 智能算法
- **连通性感知布局**: 根据实际连接关系优化节点位置
- **重要性排序**: 综合考虑权重、度数和邻居质量
- **组件发现**: 自动识别和分离连通组件
- **孤立节点过滤**: 智能过滤分散的节点

### 渲染优化
- **多阶段构建**: 优化渲染性能和图片质量
- **缓存机制**: 减少重复计算和渲染时间
- **错误处理**: 完善的异常处理和回退机制
- **调试支持**: 提供调试模式和详细日志

### 性能优化
- **并行处理**: 支持多线程数据处理
- **内存管理**: 优化大数据集的内存使用
- **渲染加速**: 使用Puppeteer的高效渲染
- **配置缓存**: 避免重复的配置计算

## 📊 输出格式

### 图片格式
- **PNG**: 高质量位图，支持透明背景
- **SVG**: 矢量图，可无损缩放
- **分辨率**: 支持多种分辨率，最高4K

### 数据格式
- **JSON**: 结构化的图谱数据
- **HTML**: 交互式调试页面
- **元数据**: 包含生成参数和统计信息

## 🛠️ 环境要求

### Python依赖
- Python 3.8+
- 标准库: json, logging, pathlib, typing
- 第三方库: 无额外依赖

### Node.js依赖
- Node.js 16.0+
- Puppeteer 24.17.1+
- D3.js 7.0+

### 系统要求
- 支持Puppeteer的操作系统
- 足够的内存处理大型图谱
- 磁盘空间存储输出文件

## 🔄 版本历史

### v2.0.0 (当前版本)
- 重构包结构，提高模块化程度
- 新增智能节点筛选算法
- 优化连通性感知布局
- 改进渲染性能和图片质量
- 增强配置管理系统

### v1.0.0
- 基础的知识图谱生成功能
- D3.js渲染引擎
- 简单的数据处理工具

## 📝 最佳实践

### 数据准备
1. **数据清洗**: 确保实体和关系数据的完整性
2. **权重设置**: 合理设置节点权重，反映重要性
3. **关系验证**: 检查关系数据的正确性

### 参数调优
1. **节点数量**: 根据图谱复杂度调整max_nodes
2. **连通性阈值**: 平衡节点数量和连通性
3. **渲染尺寸**: 根据用途选择合适的图片尺寸

### 性能优化
1. **批量处理**: 使用批量生成减少重复初始化
2. **缓存利用**: 合理使用配置和数据缓存
3. **资源管理**: 及时清理临时文件和内存

## 🤝 贡献指南

### 开发环境设置
```bash
# 克隆项目
git clone <repository-url>

# 安装Node.js依赖
cd graph
npm install

# 运行测试
python -m pytest tests/
```

### 代码规范
- 遵循PEP 8代码风格
- 添加完整的类型注解
- 编写详细的文档字符串
- 包含适当的错误处理

## 📄 许可证

Copyright (c) 2025 yanguangshun. All rights reserved.

## 📞 支持

如有问题或建议，请通过以下方式联系：
- 创建Issue: [GitHub Issues]
- 邮件联系: [联系邮箱]
- 文档更新: [文档链接]

---

**最后更新**: 2025-01-27  
**维护者**: yanguangshun AI助手:柳诗言
