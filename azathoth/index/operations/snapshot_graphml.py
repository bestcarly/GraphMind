


"""A module containing snapshot_graphml method definition."""

import networkx as nx
import json
import os

from azathoth.storage.pipeline_storage import PipelineStorage

# 使用 graspologic 的 Leiden 算法
try:
    from graspologic.partition import hierarchical_leiden
except ImportError:
    hierarchical_leiden = None

def _extract_relationship_type(description: str, source: str, target: str) -> str:
    """
    从关系描述中智能提取关系类型.
    
    参数:
        description (str): 关系描述文本.
        source (str): 源实体名称.
        target (str): 目标实体名称.
    
    返回:
        str: 提取的关系类型.
    """
    if not description:
        return "相关"
    
    # 定义关系类型关键词映射
    relationship_patterns = {
        "生产": ["生产", "制造", "出品", "研发"],
        "销售": ["销售", "出售", "售卖", "经销", "渠道"],
        "服务": ["服务", "支持", "提供", "安装", "维修", "售后"],
        "属于": ["属于", "隶属", "归属", "是", "为"],
        "拥有": ["拥有", "具有", "包含", "配备", "搭载"],
        "使用": ["使用", "采用", "应用", "运用"],
        "评价": ["评价", "评论", "反馈", "体验", "满意"],
        "配送": ["配送", "物流", "快递", "运输", "送货"],
        "购买": ["购买", "订购", "下单", "采购"],
        "品牌": ["品牌", "牌子", "厂商", "公司"],
        "型号": ["型号", "款式", "系列", "版本"],
        "功能": ["功能", "特点", "特性", "性能", "效果"],
        "渠道": ["渠道", "平台", "商城", "店铺"],
    }
    
    # 将描述转换为小写进行匹配
    desc_lower = description.lower()
    
    # 遍历关系模式，寻找匹配
    for rel_type, keywords in relationship_patterns.items():
        for keyword in keywords:
            if keyword in desc_lower:
                return rel_type
    
    # 特殊规则：基于实体类型推断关系
    if "渠道" in target or "平台" in target:
        return "销售"
    elif "服务" in target:
        return "服务"
    elif "师傅" in target or "人员" in target:
        return "服务"
    elif "型号" in target or target.startswith("(") or target.startswith("【"):
        return "型号"
    elif "品牌" in source or "品牌" in target:
        return "品牌"
    
    # 默认返回
    return "相关"

async def snapshot_graphml(
    input: str | nx.Graph,
    name: str,
    storage: PipelineStorage,
) -> None:
    """Take a entire snapshot of a graph to standard graphml format, 并自动添加 community 字段(Leiden算法)，并自动生成 cytoscape.js JSON."""
    graphml = input
    G = None
    # 如果是 networkx.Graph，自动社区划分并加字段
    if isinstance(input, nx.Graph):
        G = input
        # 使用 graspologic 的 Leiden 算法
        if hierarchical_leiden is not None:
            try:
                partitions = hierarchical_leiden(G, max_cluster_size=100000, random_seed=42)
                # 取第0层分组
                level0 = [p for p in partitions if getattr(p, 'level', 0) == 0]
                node2comm = {p.node: p.cluster for p in level0}
                for node in G.nodes:
                    G.nodes[node]["community"] = node2comm.get(node, -1)
            except Exception as e:
                pass
        # 清理图节点数据，移除numpy数组等不兼容的数据类型
        G_clean = G.copy()
        for node in G_clean.nodes():
            node_data = G_clean.nodes[node]
            # 创建清理后的节点数据字典
            clean_data = {}
            for key, value in node_data.items():
                # 跳过numpy数组和其他不兼容的类型
                if hasattr(value, '__module__') and value.__module__ == 'numpy':
                    continue
                if isinstance(value, (list, tuple)) and len(value) > 0:
                    # 检查是否是数值数组
                    try:
                        first_elem = value[0]
                        if isinstance(first_elem, (int, float)) and len(value) > 10:
                            # 可能是嵌入向量，跳过
                            continue
                    except:
                        pass
                # 保留基本数据类型，但过滤None值以避免GraphML写入错误
                if isinstance(value, (str, int, float, bool)):
                    clean_data[key] = value
                elif value is None:
                    # 为None值提供合适的默认值
                    if key in ['title', 'name', 'label']:
                        clean_data[key] = f"未知_{key}"
                    elif key in ['description', 'text_content']:
                        clean_data[key] = ""
                    elif key in ['rank', 'degree', 'community']:
                        clean_data[key] = 0
                    elif key in ['weight', 'score']:
                        clean_data[key] = 0.0
                    elif key in ['type']:
                        # 保留type字段，即使为None，后续会处理
                        clean_data[key] = value
                    # 其他None值跳过，不添加到clean_data中
            G_clean.nodes[node].clear()
            G_clean.nodes[node].update(clean_data)
        
        # 同样清理边的数据，避免None值导致GraphML写入失败
        for u, v in G_clean.edges():
            edge_data = G_clean.edges[u, v]
            clean_edge_data = {}
            for key, value in edge_data.items():
                # 保留基本数据类型，但过滤None值
                if isinstance(value, (str, int, float, bool)):
                    clean_edge_data[key] = value
                elif value is None:
                    # 为None值提供合适的默认值
                    if key in ['description', 'label']:
                        clean_edge_data[key] = ""
                    elif key in ['weight', 'rank', 'score']:
                        clean_edge_data[key] = 0.0
                    elif key in ['id', 'human_readable_id']:
                        clean_edge_data[key] = f"{u}-{v}"
                    # 其他None值跳过，不添加到clean_edge_data中
            G_clean.edges[u, v].clear()
            G_clean.edges[u, v].update(clean_edge_data)
        
        graphml = "\n".join(nx.generate_graphml(G_clean))
    await storage.set(name + ".graphml", graphml)

    # 新增:自动生成 graph.js JSON
    if G is not None:
        elements = []
        # 先统计每个节点的度数
        degree = dict(G.degree())
        for node, data in G.nodes(data=True):
            # 清理节点数据，只保留JSON兼容的数据类型
            clean_node_data = {
                "id": str(node),
                "label": data.get("label", str(node)),
                "weight": degree.get(node, 1)  # 节点度数作为weight
            }
            
            # 只添加JSON兼容的属性
            for key, value in data.items():
                # 跳过numpy数组和其他不兼容的类型
                if hasattr(value, '__module__') and value.__module__ == 'numpy':
                    continue
                if isinstance(value, (list, tuple)) and len(value) > 0:
                    # 检查是否是数值数组（嵌入向量）
                    try:
                        first_elem = value[0]
                        if isinstance(first_elem, (int, float)) and len(value) > 10:
                            # 可能是嵌入向量，跳过
                            continue
                    except:
                        pass
                # 保留基本数据类型
                if isinstance(value, (str, int, float, bool)) or value is None:
                    clean_node_data[key] = value
            
            # 确保包含实体类型信息
            if "type" not in clean_node_data or not clean_node_data["type"]:
                # 如果没有类型信息，尝试从原始数据中获取
                original_type = data.get("type")
                if original_type and original_type != "UNKNOWN":
                    clean_node_data["type"] = original_type
                else:
                    # 如果确实没有类型信息，设置为未知类型
                    clean_node_data["type"] = "未知类型"
            
            elements.append({
                "data": clean_node_data
            })
        for source, target, data in G.edges(data=True):
            # 清理边数据，只保留JSON兼容的数据类型
            clean_edge_data = {
                "source": str(source),
                "target": str(target),
            }
            
            # 只添加JSON兼容的属性
            for key, value in data.items():
                # 跳过numpy数组和其他不兼容的类型
                if hasattr(value, '__module__') and value.__module__ == 'numpy':
                    continue
                if isinstance(value, (list, tuple)) and len(value) > 0:
                    # 检查是否是数值数组
                    try:
                        first_elem = value[0]
                        if isinstance(first_elem, (int, float)) and len(value) > 10:
                            continue
                    except:
                        pass
                # 保留基本数据类型
                if isinstance(value, (str, int, float, bool)) or value is None:
                    clean_edge_data[key] = value
            # 确保包含关系描述和类型信息
            if "description" not in clean_edge_data:
                clean_edge_data["description"] = f"{source} 与 {target} 相关"
            
            # 从描述中智能提取关系类型
            description = clean_edge_data.get("description", "")
            relationship_type = _extract_relationship_type(description, source, target)
            clean_edge_data["relationship_type"] = relationship_type
            
            elements.append({
                "data": clean_edge_data
            })
        json_str = json.dumps({"elements": elements}, ensure_ascii=False, indent=2)
        await storage.set(name + "_graph.json", json_str)
