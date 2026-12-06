# GraphMind API 文档

## 快速开始

```python
from graph import KnowledgeGraphGenerator

# 创建生成器并生成图谱
generator = KnowledgeGraphGenerator()
generator.generate_graph(
    relationships=your_relationships,
    entities=your_entities,
    output_path="output.png"
)
```

## 核心类

### KnowledgeGraphGenerator

知识图谱生成器，提供完整的图谱生成功能。

```python
class KnowledgeGraphGenerator:
    def __init__(self, output_dir: str = None, config: GraphConfig = None)
    def generate_graph(self, relationships: List[Dict], entities: List[Dict] = None, 
                      output_path: str = None, max_nodes: int = None) -> str
```

**参数说明:**
- `output_dir`: 输出目录路径
- `config`: 配置对象
- `relationships`: 关系数据列表
- `entities`: 实体数据列表（可选）
- `output_path`: 输出文件路径
- `max_nodes`: 最大节点数量

### CommunityGraphGenerator

社区图谱生成器，用于生成基于社区发现的图谱。

```python
class CommunityGraphGenerator:
    def __init__(self, output_dir: str = None)
    def generate_community_graph(self, data: Dict, output_path: str = None) -> str
```

### CommunityTreeGenerator

社区树形图生成器，生成层次化的树状结构。

```python
class CommunityTreeGenerator:
    def __init__(self, output_dir: str = None)
    def generate_tree(self, data: Dict, output_path: str = None) -> str
```

## 渲染器

### GraphRenderer (D3GraphRenderer)

D3.js图谱渲染器，负责生成图谱图片。

```python
class GraphRenderer:
    def __init__(self, template_dir: str = None)
    def render_graph(self, data: Dict, output_path: str, 
                    width: int = 2048, height: int = 1536) -> str
```

### TreeRenderer (D3TreeRenderer)

树形图渲染器，生成树状结构图片。

```python
class TreeRenderer:
    def __init__(self, template_dir: str = None)
    def render_tree(self, data: Dict, output_path: str,
                   width: int = 2048, height: int = 1536) -> str
```

## 数据处理

### GraphDataProcessor

图数据处理器，负责数据转换和预处理。

```python
class GraphDataProcessor:
    def __init__(self, config=None)
    def process_graph_data(self, relationships: List[Dict], 
                          entities: List[Dict] = None, 
                          max_nodes: int = 30) -> Dict[str, Any]
```

## 配置系统

### GraphConfig

配置管理类，控制图谱生成的各项参数。

```python
@dataclass
class GraphConfig:
    # 基础配置
    default_width: int = 2048
    default_height: int = 1536
    max_nodes: int = 50
    wait_time: int = 2000
    
    # 智能筛选配置
    enable_smart_filtering: bool = True
    min_connectivity_threshold: float = 0.3
    max_isolated_nodes: int = 0
    
    # 颜色配置
    color_scheme: Dict[str, str] = field(default_factory=lambda: {...})
    
    # 布局配置
    layout_config: Dict[str, Any] = field(default_factory=lambda: {...})
```

## 数据格式

### 关系数据格式
```python
relationships = [
    {
        "source": "实体A",      # 源实体名称
        "target": "实体B",      # 目标实体名称
        "relation": "关系类型",  # 关系类型
        "weight": 0.8          # 关系权重（可选）
    }
]
```

### 实体数据格式
```python
entities = [
    {
        "name": "实体A",        # 实体名称
        "type": "类型1",        # 实体类型
        "weight": 0.8,         # 实体权重
        "description": "描述"   # 实体描述（可选）
    }
]
```

## 使用示例

### 基础示例
```python
from graph import KnowledgeGraphGenerator

# 准备数据
relationships = [
    {"source": "Python", "target": "编程语言", "relation": "属于"},
    {"source": "Django", "target": "Python", "relation": "基于"},
    {"source": "Flask", "target": "Python", "relation": "基于"}
]

entities = [
    {"name": "Python", "type": "语言", "weight": 0.9},
    {"name": "Django", "type": "框架", "weight": 0.8},
    {"name": "Flask", "type": "框架", "weight": 0.7}
]

# 生成图谱
generator = KnowledgeGraphGenerator()
output_path = generator.generate_graph(
    relationships=relationships,
    entities=entities,
    output_path="python_ecosystem.png"
)
print(f"图谱已生成: {output_path}")
```

### 高级配置示例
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

# 使用配置生成图谱
generator = KnowledgeGraphGenerator(config=config)
generator.generate_graph(
    relationships=relationships,
    entities=entities,
    output_path="high_res_graph.png"
)
```

### 批量生成示例
```python
from graph import KnowledgeGraphGenerator

generator = KnowledgeGraphGenerator()

# 不同尺寸的图谱
sizes = [
    {"max_nodes": 30, "suffix": "_small"},
    {"max_nodes": 50, "suffix": "_medium"},
    {"max_nodes": 100, "suffix": "_large"}
]

for size in sizes:
    generator.generate_graph(
        relationships=relationships,
        entities=entities,
        output_path=f"graph{size['suffix']}.png",
        max_nodes=size["max_nodes"]
    )
```

## 错误处理

### 常见异常
- `FileNotFoundError`: 模板文件或输出目录不存在
- `ValueError`: 数据格式不正确
- `RuntimeError`: 渲染过程失败

### 错误处理示例
```python
from graph import KnowledgeGraphGenerator

try:
    generator = KnowledgeGraphGenerator()
    output_path = generator.generate_graph(
        relationships=relationships,
        entities=entities,
        output_path="output.png"
    )
    print(f"成功生成图谱: {output_path}")
except Exception as e:
    print(f"生成失败: {e}")
```

## 性能优化

### 大数据集处理
```python
# 对于大型数据集，建议分批处理
generator = KnowledgeGraphGenerator()

# 限制节点数量
generator.generate_graph(
    relationships=large_relationships,
    entities=large_entities,
    max_nodes=100  # 限制最大节点数
)
```

### 缓存利用
```python
# 复用生成器实例，避免重复初始化
generator = KnowledgeGraphGenerator()

# 批量生成多个图谱
for i, data in enumerate(datasets):
    generator.generate_graph(
        relationships=data["relationships"],
        entities=data["entities"],
        output_path=f"graph_{i}.png"
    )
```
