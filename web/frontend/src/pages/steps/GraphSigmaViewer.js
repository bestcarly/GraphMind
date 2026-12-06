/*
Copyright (c) 2025 yanguangshun. All rights reserved.

本文件为图谱可视化组件，负责渲染和交互分析图谱。

作者: yanguangshun
最后修改时间: 2025-09-07
*/
import React, { useEffect, useRef, useState, useCallback, useMemo, useLayoutEffect } from "react";
import Graph from "graphology";
import { SigmaContainer, useLoadGraph, ControlsContainer, ZoomControl, FullScreenControl, useRegisterEvents, useSigma, useSetSettings } from "@react-sigma/core";
import forceAtlas2 from "graphology-layout-forceatlas2";
import "@react-sigma/core/lib/style.css";
import "./sigma-canvas-fix.css";
import { createGlobalStyle } from 'styled-components';
import { Card, Button, Tooltip, Space, Tag, Typography, Divider, Input, Select, List, Empty, Badge } from 'antd';
import { ZoomInOutlined, ZoomOutOutlined, FullscreenOutlined, InfoCircleOutlined, NodeIndexOutlined, TeamOutlined, ArrowUpOutlined, SearchOutlined, ClearOutlined, EnvironmentOutlined } from '@ant-design/icons';
import axios from '../../utils/request';

const { Text, Title } = Typography;
const { Search } = Input;
const { Option } = Select;

// 错误边界组件
class GraphErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, error };
  }

  componentDidCatch(error, errorInfo) {
    console.error('Graph component error:', error, errorInfo);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div style={{ 
          padding: '20px', 
          textAlign: 'center', 
          background: '#f5f5f5', 
          border: '1px solid #ddd',
          borderRadius: '4px'
        }}>
          <h3>图谱渲染出现错误</h3>
          <p>错误信息: {this.state.error?.message}</p>
          <Button onClick={() => {
            this.setState({ hasError: false, error: null });
            window.location.reload();
          }}>
            重新加载页面
          </Button>
        </div>
      );
    }

    return this.props.children;
  }
}

// 生成社区颜色 - 更柔和的配色方案，适合白色背景
function getCommunityColor(index) {
  const palette = [
    "#3498db", "#e74c3c", "#2ecc71", "#f39c12", "#9b59b6",
    "#1abc9c", "#34495e", "#e67e22", "#95a5a6", "#f1c40f",
    "#8e44ad", "#16a085", "#2c3e50", "#d35400", "#7f8c8d",
    "#27ae60", "#c0392b", "#2980b9", "#8e44ad", "#d68910"
  ];
  return palette[index % palette.length];
}

const SigmaCanvasFix = createGlobalStyle`
  .sigma-container canvas {
    top: 0 !important;
    left: 0 !important;
    position: absolute !important;
  }
`;

// 节点信息面板组件
const NodeInfoPanel = ({ nodeInfo, visible, onClose }) => {
  if (!visible || !nodeInfo) return null;

  return (
    <Card
      className="node-info-panel"
      title={
        <Space>
          <NodeIndexOutlined />
          <span>节点信息</span>
        </Space>
      }
      size="small"
      style={{
        position: 'absolute',
        top: 10,
        right: 10,
        width: 300,
        maxHeight: 400,
        overflow: 'auto',
        zIndex: 1000,
        boxShadow: '0 4px 12px rgba(0,0,0,0.15)',
        borderRadius: 8
      }}
      styles={{
        header: {
          padding: '8px 16px',
          borderBottom: '1px solid #f0f0f0',
          minHeight: '40px'
        },
        body: {
          padding: '12px 16px'
        }
      }}
      extra={
        <Button 
          type="text" 
          size="small" 
          icon={<InfoCircleOutlined />} 
          onClick={onClose}
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            width: '24px',
            height: '24px',
            padding: 0,
            minWidth: 'auto'
          }}
        />
      }
    >
      <Space direction="vertical" style={{ width: '100%' }} size="small">
        <div>
          <Text strong>ID: </Text>
          <Text copyable>{nodeInfo.id}</Text>
        </div>
        
        {nodeInfo.label && (
          <div>
            <Text strong>标签: </Text>
            <Text>{nodeInfo.label}</Text>
          </div>
        )}
        
        {(nodeInfo.entity_type || nodeInfo.type) && (
          <div>
            <Text strong>类型: </Text>
            <Tag color="blue">{nodeInfo.entity_type || nodeInfo.type}</Tag>
          </div>
        )}
        
        {nodeInfo.community !== undefined && (
          <div>
            <Text strong>社区: </Text>
            <Tag color="purple">{nodeInfo.community}</Tag>
          </div>
        )}
        
        {nodeInfo.weight !== undefined && (
          <div>
            <Text strong>权重: </Text>
            <Text>{nodeInfo.weight}</Text>
          </div>
        )}
        
        {nodeInfo.degree !== undefined && (
          <div>
            <Text strong>度数: </Text>
            <Text>{nodeInfo.degree}</Text>
          </div>
        )}
        
        {nodeInfo.description && (
          <div>
            <Text strong>描述: </Text>
            <Text style={{ fontSize: '12px', color: '#666' }}>
              {nodeInfo.description}
            </Text>
          </div>
        )}
      </Space>
    </Card>
  );
};

// 图谱工具栏组件
const GraphToolbar = ({ onZoomIn, onZoomOut, onFullscreen, onReset, nodeCount, edgeCount, onLayoutChange, onToggleSearch, searchVisible }) => {
  const [showLayoutOptions, setShowLayoutOptions] = useState(false);
  
  return (
    <Card
      className="graph-toolbar-card"
      size="small"
      style={{
        position: 'absolute',
        top: 10,
        left: 10,
        zIndex: 1000,
        boxShadow: '0 2px 8px rgba(0,0,0,0.1)',
        borderRadius: 8
      }}
      styles={{ body: { padding: '8px 12px' } }}
    >
      <Space size="small">
        <Tooltip title="放大">
          <Button 
            type="text" 
            size="small" 
            icon={<ZoomInOutlined />} 
            onClick={onZoomIn}
          />
        </Tooltip>
        
        <Tooltip title="缩小">
          <Button 
            type="text" 
            size="small" 
            icon={<ZoomOutOutlined />} 
            onClick={onZoomOut}
          />
        </Tooltip>
        
        <Tooltip title="重置视图">
          <Button 
            type="text" 
            size="small" 
            icon={<ArrowUpOutlined />} 
            onClick={onReset}
          />
        </Tooltip>
        
        <Tooltip title="全屏">
          <Button 
            type="text" 
            size="small" 
            icon={<FullscreenOutlined />} 
            onClick={onFullscreen}
          />
        </Tooltip>
        
        <Tooltip title="搜索节点">
          <Button 
            type="text" 
            size="small" 
            icon={<SearchOutlined />} 
            onClick={onToggleSearch}
            style={{ 
              color: searchVisible ? '#1890ff' : undefined,
              backgroundColor: searchVisible ? '#f0f8ff' : undefined
            }}
          />
        </Tooltip>
        
        <Divider type="vertical" style={{ margin: '0 4px' }} />
        
        <Space size="small">
          <Tooltip title="节点数量">
            <Space size={2}>
              <NodeIndexOutlined style={{ color: '#1890ff' }} />
              <Text style={{ fontSize: '12px' }}>{nodeCount || 0}</Text>
            </Space>
          </Tooltip>
          
          <Tooltip title="边数量">
            <Space size={2}>
              <TeamOutlined style={{ color: '#52c41a' }} />
              <Text style={{ fontSize: '12px' }}>{edgeCount || 0}</Text>
            </Space>
          </Tooltip>
        </Space>
      </Space>
    </Card>
  );
};

// 搜索面板组件
const SearchPanel = ({ 
  visible, 
  onClose, 
  onSearch, 
  onSelectNode, 
  searchResults, 
  searchLoading, 
  graphRef 
}) => {
  const [searchText, setSearchText] = useState('');
  const [searchType, setSearchType] = useState('all');
  const [currentResults, setCurrentResults] = useState([]);

  // 搜索函数
  const handleSearch = useCallback((value) => {
    if (!value.trim() || !graphRef.current) {
      setCurrentResults([]);
      return;
    }

    const graph = graphRef.current;
    const results = [];
    
    graph.forEachNode((nodeId, attributes) => {
      const shouldInclude = (() => {
        switch (searchType) {
          case 'id':
            return nodeId.toLowerCase().includes(value.toLowerCase());
          case 'label':
            return attributes.label?.toLowerCase().includes(value.toLowerCase());
          case 'type':
            return attributes.type?.toLowerCase().includes(value.toLowerCase());
          case 'community':
            return attributes.community?.toString().includes(value);
          default:
            return (
              nodeId.toLowerCase().includes(value.toLowerCase()) ||
              attributes.label?.toLowerCase().includes(value.toLowerCase()) ||
              attributes.type?.toLowerCase().includes(value.toLowerCase()) ||
              attributes.description?.toLowerCase().includes(value.toLowerCase())
            );
        }
      })();

      if (shouldInclude) {
        results.push({
          id: nodeId,
          label: attributes.label || nodeId,
          type: attributes.type,
          community: attributes.community,
          weight: attributes.weight,
          degree: graph.degree(nodeId),
          description: attributes.description
        });
      }
    });

    // 按权重排序
    results.sort((a, b) => (b.weight || 0) - (a.weight || 0));
    setCurrentResults(results.slice(0, 50)); // 限制结果数量
  }, [searchType, graphRef]);

  // 定位到节点
  const handleLocateNode = useCallback((nodeId) => {
    if (onSelectNode) {
      const graph = graphRef.current;
      if (graph && graph.hasNode(nodeId)) {
        const nodeData = {
          id: nodeId,
          ...graph.getNodeAttributes(nodeId),
          degree: graph.degree(nodeId)
        };
        onSelectNode(nodeData, true); // true 表示需要定位
      }
    }
  }, [onSelectNode, graphRef]);

  if (!visible) return null;

  return (
    <Card
      className="search-panel"
      title={
        <Space>
          <SearchOutlined />
          <span>节点搜索</span>
          <Badge count={currentResults.length} showZero style={{ backgroundColor: '#52c41a' }} />
        </Space>
      }
      size="small"
      style={{
        position: 'absolute',
        top: 60,
        left: 10,
        width: 280,
        maxHeight: 450,
        zIndex: 1000,
        boxShadow: '0 4px 12px rgba(0,0,0,0.15)',
        borderRadius: 8
      }}
      extra={
        <Button 
          type="text" 
          size="small" 
          icon={<ClearOutlined />} 
          onClick={onClose}
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            width: '24px',
            height: '24px',
            padding: 0,
            minWidth: 'auto'
          }}
        />
      }
    >
      <Space direction="vertical" style={{ width: '100%' }} size="middle">
        {/* 搜索类型选择 */}
        <Select
          value={searchType}
          onChange={setSearchType}
          style={{ width: '100%' }}
          size="small"
        >
          <Option value="all">全部字段</Option>
          <Option value="id">节点ID</Option>
          <Option value="label">节点标签</Option>
          <Option value="type">节点类型</Option>
          <Option value="community">社区编号</Option>
        </Select>

        {/* 搜索框 */}
        <Search
          placeholder="输入搜索关键词..."
          value={searchText}
          onChange={(e) => {
            setSearchText(e.target.value);
            handleSearch(e.target.value);
          }}
          onSearch={handleSearch}
          size="small"
          allowClear
        />

        {/* 搜索结果 */}
        <div style={{ maxHeight: 300, overflow: 'auto' }}>
          {currentResults.length > 0 ? (
            <List
              size="small"
              dataSource={currentResults}
              renderItem={(item) => (
                <List.Item
                  actions={[
                    <Button
                      type="link"
                      size="small"
                      icon={<EnvironmentOutlined />}
                      onClick={() => handleLocateNode(item.id)}
                    >
                      定位
                    </Button>
                  ]}
                  style={{ padding: '8px 0' }}
                >
                  <List.Item.Meta
                    title={
                      <Space>
                        <Text strong style={{ fontSize: '12px' }}>
                          {item.label}
                        </Text>
                        {item.type && (
                          <Tag color="blue" style={{ fontSize: '10px', padding: '0 4px' }}>
                            {item.type}
                          </Tag>
                        )}
                      </Space>
                    }
                    description={
                      <Space direction="vertical" size={2}>
                        <Text type="secondary" style={{ fontSize: '11px' }}>
                          ID: {item.id}
                        </Text>
                        {item.community !== undefined && (
                          <Text type="secondary" style={{ fontSize: '11px' }}>
                            社区: {item.community}
                          </Text>
                        )}
                        <Space>
                          {item.weight !== undefined && (
                            <Text type="secondary" style={{ fontSize: '11px' }}>
                              权重: {item.weight}
                            </Text>
                          )}
                          <Text type="secondary" style={{ fontSize: '11px' }}>
                            度数: {item.degree}
                          </Text>
                        </Space>
                      </Space>
                    }
                  />
                </List.Item>
              )}
            />
          ) : searchText ? (
            <Empty 
              image={Empty.PRESENTED_IMAGE_SIMPLE}
              description="未找到匹配的节点"
              style={{ padding: '20px 0' }}
            />
          ) : (
            <Empty 
              image={Empty.PRESENTED_IMAGE_SIMPLE}
              description="输入关键词开始搜索"
              style={{ padding: '20px 0' }}
            />
          )}
        </div>
      </Space>
    </Card>
  );
};

// 按照 sigma.js 官方推荐方式创建悬停事件组件
const GraphEvents = React.memo(({ onNodeClick, onNodeHover, highlightedNode }) => {
  const sigma = useSigma();
  const [hoveredNode, setHoveredNode] = useState(null);
  const [hoveredNeighbors, setHoveredNeighbors] = useState(null);

  // 🎯 按照Sigma.js v3官方文档：使用useRegisterEvents和正确的reducer
  const registerEvents = useRegisterEvents();
  
  // 🎯 修复nodeReducer - 确保标签能正确显示
  const nodeReducer = useCallback((node, data) => {
    // 🔍 添加reducer调用计数器用于调试
    if (!window.nodeReducerCallCount) {
      window.nodeReducerCallCount = 0;
    }
    window.nodeReducerCallCount++;
    
    // 每100次调用打印一次调试信息
    if (window.nodeReducerCallCount % 100 === 1) {
      console.log(`🎯 NodeReducer被调用了！调用次数: ${window.nodeReducerCallCount}, 当前节点: ${node}, 悬停节点: ${hoveredNode}`);
    }
    
    // 确保节点始终有label属性
    const baseNode = {
      ...data,
      label: data.label || node, // 确保标签存在
      highlighted: false,
      hidden: false,
      zIndex: 1
    };
    
    // 搜索高亮 - 最高优先级
    if (highlightedNode === node) {
      if (window.nodeReducerCallCount % 100 === 1) {
        console.log('🎯 显示搜索高亮节点:', node);
      }
      return {
        ...baseNode,
        highlighted: true,
        forceLabel: true,
        size: data.size * 1.5,
        zIndex: 3
      };
    }
    
    // 悬停状态
    if (hoveredNode) {
      if (node === hoveredNode) {
        // 悬停节点
        console.log('🎯 显示悬停节点:', node);
        return {
          ...baseNode,
          highlighted: true,
          forceLabel: true,
          size: data.size * 1.3,
          zIndex: 2
        };
      } else if (hoveredNeighbors && hoveredNeighbors.has(node)) {
        // 邻居节点
        if (Math.random() < 0.1) { // 只记录10%的邻居节点日志
          console.log('🎯 显示邻居节点:', node);
        }
        return {
          ...baseNode,
          forceLabel: true,
          size: data.size * 1.1,
          zIndex: 2
        };
      } else {
        // 🔥 其他节点 - 完全隐藏标签
        if (Math.random() < 0.01) { // 只记录1%的隐藏日志
          console.log('🔍 隐藏节点标签:', node);
        }
        return {
          ...baseNode,
          label: "", // 清空标签文本
          forceLabel: false,
          hidden: false, // 不隐藏节点本身
          size: data.size * 0.5,
          color: '#ddd',
          opacity: 0.3,
          zIndex: 0
        };
      }
    }
    
    // 🔥 默认状态 - 强制显示所有标签，悬停时通过reducer精确控制
    return {
      ...baseNode,
      forceLabel: true // 默认状态强制显示所有标签
    };
  }, [hoveredNode, hoveredNeighbors, highlightedNode]);
  
  // 边reducer
  const edgeReducer = useCallback((edge, data) => {
    if (!hoveredNode || !hoveredNeighbors) {
      return data;
    }
    
    try {
      const graph = sigma.getGraph();
      const source = graph.source(edge);
      const target = graph.target(edge);
      
      const isRelevant = (source === hoveredNode && hoveredNeighbors.has(target)) || 
                        (target === hoveredNode && hoveredNeighbors.has(source));
      
      if (isRelevant) {
        return {
          ...data,
          size: data.size * 2,
          zIndex: 1
        };
      } else {
        return {
          ...data,
          hidden: false,
          color: '#eee',
          size: data.size * 0.3,
          zIndex: 0
        };
      }
    } catch (error) {
      return data;
    }
  }, [hoveredNode, hoveredNeighbors, sigma]);
  
  // 使用官方推荐的useSetSettings
  const setSettings = useSetSettings();
  
  useEffect(() => {
    console.log('🔧 设置reducers到Sigma实例...', {
      nodeReducer: !!nodeReducer,
      edgeReducer: !!edgeReducer
    });
    
    setSettings({
      nodeReducer,
      edgeReducer,
    });
    
    console.log('✅ Reducers设置完成');
    
    // 手动触发一次刷新以确保reducer生效
    if (sigma) {
      sigma.refresh();
      console.log('✅ Sigma手动刷新完成');
    }
  }, [setSettings, nodeReducer, edgeReducer, sigma]);
  
  // 额外检查：验证图数据和标签
  useEffect(() => {
    if (sigma && sigma.getGraph) {
      const graph = sigma.getGraph();
      if (graph && graph.order > 0) {
        console.log('🔍 图数据检查:', {
          节点数量: graph.order,
          示例节点: graph.nodes().slice(0, 3),
          示例节点数据: graph.nodes().slice(0, 3).map(node => ({
            节点ID: node,
            属性: graph.getNodeAttributes(node)
          }))
        });
      }
    }
  }, [sigma]);
  
  // 🎯 悬停状态统计
  useEffect(() => {
    if (hoveredNode && hoveredNeighbors) {
      const totalNodes = sigma?.getGraph()?.order || 0;
      const relevantNodes = hoveredNeighbors.size; // 包括悬停节点本身
      const hiddenNodes = totalNodes - relevantNodes;
      
      console.log('📊 悬停状态统计:', {
        悬停节点: hoveredNode,
        相关节点数: relevantNodes,
        隐藏节点数: hiddenNodes,
        总节点数: totalNodes,
        显示比例: `${((relevantNodes / totalNodes) * 100).toFixed(1)}%`
      });
    }
  }, [hoveredNode, hoveredNeighbors, sigma]);

  // 🎯 使用官方推荐的useRegisterEvents
  useEffect(() => {
    if (!sigma) return;
    
    registerEvents({
      enterNode: (event) => {
        const { node } = event;
        console.log('✅ 节点悬停事件触发:', node);
        
        setHoveredNode(node);
        const graph = sigma.getGraph();
        const neighbors = new Set(graph.neighbors(node));
        neighbors.add(node);
        setHoveredNeighbors(neighbors);
        
        console.log('✅ 设置悬停状态:', {
          hoveredNode: node,
          neighborCount: neighbors.size - 1,
          neighbors: Array.from(neighbors)
        });
        
        // 触发悬停回调
        if (onNodeHover) {
          const nodeData = graph.getNodeAttributes(node);
          const degree = graph.degree(node);
          onNodeHover({
            ...nodeData,
            degree,
            neighbors: Array.from(neighbors).filter(n => n !== node)
          });
        }
      },
      
      leaveNode: () => {
        console.log('✅ 节点离开事件触发');
        setHoveredNode(null);
        setHoveredNeighbors(null);
        if (onNodeHover) {
          onNodeHover(null);
        }
      },
      
      leaveStage: () => {
        setHoveredNode(null);
        setHoveredNeighbors(null);
        if (onNodeHover) {
          onNodeHover(null);
        }
      },
      
      clickNode: (event) => {
        const { node } = event;
        if (onNodeClick) {
          const graph = sigma.getGraph();
          const nodeData = graph.getNodeAttributes(node);
          const degree = graph.degree(node);
          const neighbors = Array.from(graph.neighbors(node));
          
          onNodeClick({
            ...nodeData,
            degree,
            neighbors
          });
        }
      }
    });
  }, [registerEvents, sigma, onNodeClick, onNodeHover]);

  // ✅ 已在上面使用官方API定义了nodeReducer和edgeReducer

  return null;
});

// 使用 React.memo 包装 SigmaGraph 组件
const SigmaGraph = React.memo(({ jsonUrl, onLayout, weightThreshold, globalMinWeight, globalMaxWeight, iterations, scalingRatio, selectedNodeTypes, nodeSearchKeyword, graphRef, onGraphLoaded }) => {
  const loadGraph = useLoadGraph();
  const sigma = useSigma();
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let isMounted = true;
    
    const fetchData = async () => {
      try {
        const response = await axios.get(jsonUrl);
        const graphData = response.data;
        // 过滤节点
        const filteredNodes = graphData.nodes.filter(node => {
          // 权重过滤
          const weightMatches = typeof node.weight !== 'number' || node.weight >= weightThreshold;
          
          // 类型过滤（注意：这里我们还是从原始数据中获取type字段进行筛选）
          const nodeType = node.type || node.entity_type || '未知类型';
          const typeMatches = selectedNodeTypes.length === 0 || selectedNodeTypes.includes(nodeType);
          
          // 搜索关键词过滤
          const searchKeywordLower = nodeSearchKeyword.toLowerCase().trim();
          const searchMatches = !searchKeywordLower || 
            (node.id && node.id.toLowerCase().includes(searchKeywordLower)) ||
            (node.label && node.label.toLowerCase().includes(searchKeywordLower)) ||
            (nodeType && nodeType.toLowerCase().includes(searchKeywordLower)) ||
            (node.description && node.description.toLowerCase().includes(searchKeywordLower));
          
          return weightMatches && typeMatches && searchMatches;
        });
        const nodeIds = new Set(filteredNodes.map(n => n.id));
        // 过滤边
        const filteredEdges = graphData.edges.filter(
          edge => nodeIds.has(edge.source) && nodeIds.has(edge.target)
        );
        
        // 设定size区间
        const minSize = 8, maxSize = 50;
        // 2. 添加节点时赋予 size 和 color（全局归一化）
        const graph = new Graph();
        
        filteredNodes.forEach((node, index) => {
          let size = minSize;
          if (typeof node.weight === 'number' && globalMaxWeight > globalMinWeight) {
            size = minSize + (node.weight - globalMinWeight) * (maxSize - minSize) / (globalMaxWeight - globalMinWeight);
          }
          // 使用节点ID的hash值来生成固定的初始位置，避免随机性
          const seedX = node.id.split('').reduce((acc, char) => acc + char.charCodeAt(0), 0);
          const seedY = seedX * 1.618; // 使用黄金比例作为Y轴种子
          // 将实体类型字段重命名，避免与Sigma.js的type字段冲突
          const nodeData = { ...node };
          if (nodeData.type) {
            nodeData.entity_type = nodeData.type; // 保存实体类型信息
            delete nodeData.type; // 删除type字段，让Sigma使用默认渲染
          }
          
          graph.addNode(node.id, {
            ...nodeData,
            x: (seedX % 1000) + Math.sin(seedX) * 100,
            y: (seedY % 1000) + Math.cos(seedY) * 100,
            size,
            color: getCommunityColor(node.community || 0),
            borderColor: '#ffffff', // 默认白色边框
            borderWidth: 0.5, // 更细的边框
          });
        });
        filteredEdges.forEach(edge => {
          graph.addEdge(edge.source, edge.target, { 
            ...edge,
            color: edge.color || '#cccccc',
            size: edge.size || 1.5,
            type: 'line',
            // 添加边标签信息
            label: edge.relationship_type || edge.description || '',
            description: edge.description || '',
            relationship_type: edge.relationship_type || ''
          });
        });
        
        console.log('图谱数据加载完成:', {
          节点数量: filteredNodes.length,
          边数量: filteredEdges.length,
          原始节点: graphData.nodes.length,
          原始边: graphData.edges.length
        });
        
        // 立即赋值 graphRef，确保后续事件触发时能获取到
        if (graphRef) {
          graphRef.current = graph;
        }
        
        if (!isMounted) return;
        
        // 加载图谱到sigma
        loadGraph(graph);
        
        // 只在初始加载时执行布局
        if (onLayout) {
          onLayout(graph, { iterations, scalingRatio });
        }
        
        setLoading(false);
        
        // 通知父组件图谱已加载完成，传递sigma实例和图谱统计信息
        if (onGraphLoaded) {
          onGraphLoaded(sigma, {
            nodeCount: graph.order,
            edgeCount: graph.size
          });
        }
        
        console.log('Graph loaded with stats:', {
          nodeCount: graph.order,
          edgeCount: graph.size,
          filteredNodes: filteredNodes.length,
          filteredEdges: filteredEdges.length
        });
      } catch (error) {
        console.error('Error fetching graph data:', error);
        setLoading(false);
      }
    };
    fetchData();
    return () => {
      isMounted = false;
    };
  }, [jsonUrl, weightThreshold, globalMinWeight, globalMaxWeight, selectedNodeTypes, nodeSearchKeyword]);

  // 使用ref来避免无限循环
  const layoutAppliedRef = useRef(false);
  const lastParamsRef = useRef({ iterations: null, scalingRatio: null });
  
  // 单独处理布局参数变化，当iterations或scalingRatio改变时重新执行布局
  useEffect(() => {
    // 检查参数是否真的改变了
    const paramsChanged = lastParamsRef.current.iterations !== iterations || 
                         lastParamsRef.current.scalingRatio !== scalingRatio;
    
    if (graphRef && graphRef.current && onLayout && sigma && paramsChanged && !layoutAppliedRef.current) {
      console.log('Layout parameters changed, re-applying layout with:', { iterations, scalingRatio });
      
      layoutAppliedRef.current = true; // 防止重复执行
      lastParamsRef.current = { iterations, scalingRatio }; // 记录当前参数
      
      // 获取当前图谱的副本
      const currentGraph = graphRef.current;
      
      // 先执行布局算法
      onLayout(currentGraph, { iterations, scalingRatio });
      
      // 直接刷新sigma，不重新加载图谱避免循环
      setTimeout(() => {
        if (sigma) {
          console.log('Refreshing sigma after layout change');
          sigma.refresh();
          console.log('Sigma refreshed successfully');
          layoutAppliedRef.current = false; // 重置标志
        }
      }, 100); // 给布局算法一点时间完成
    }
  }, [iterations, scalingRatio, onLayout, sigma]);

  return null;
});

const GraphSigmaViewer = ({ jsonUrl, onLayout, weightThreshold, minWeight, maxWeight, iterations, scalingRatio, enableResize, active, graphLoaded, selectedNodeTypes = [], nodeSearchKeyword = '' }) => {
  const graphRef = useRef(null);
  const containerRef = useRef(null);
  const sigmaRef = useRef(null);
  const [ready, setReady] = useState(false);
  const [selectedNode, setSelectedNode] = useState(null);
  const [hoveredNode, setHoveredNode] = useState(null);
  const [nodeInfoVisible, setNodeInfoVisible] = useState(false);
  const [searchVisible, setSearchVisible] = useState(false);
  const [highlightedNode, setHighlightedNode] = useState(null);
  const [graphStats, setGraphStats] = useState({ nodeCount: 0, edgeCount: 0 });

  // 只有enableResize为true时才监听窗口resize
  useEffect(() => {
    if (!enableResize) return;
    const handleResize = () => {
      if (containerRef.current) {
        if (containerRef.current.offsetWidth > 0 && containerRef.current.offsetHeight > 0) {
          containerRef.current.style.width = '99.9%';
          setTimeout(() => {
            containerRef.current.style.width = '100%';
          }, 0);
        }
      }
    };
    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, [enableResize]);

  // 检测容器宽度，active或graphLoaded变化时重置ready，等一帧再检测
  useLayoutEffect(() => {
    setReady(false);
    if (!active || !graphLoaded) return;
    function check() {
      if (containerRef.current && containerRef.current.offsetWidth > 0) {
        setReady(true);
      } else {
        setTimeout(check, 100);
      }
    }
    setTimeout(check, 0); // 等一帧再检测
  }, [active, graphLoaded]);

  // 节点点击处理
  const handleNodeClick = useCallback((nodeData) => {
    setSelectedNode(nodeData);
    setNodeInfoVisible(true);
  }, []);

  // 节点悬停处理
  const handleNodeHover = useCallback((nodeData) => {
    setHoveredNode(nodeData);
  }, []);

  // 搜索节点选择处理（支持定位）
  const handleSearchNodeSelect = useCallback((nodeData, shouldLocate = false) => {
    try {
      setSelectedNode(nodeData);
      setNodeInfoVisible(true);
      
      if (shouldLocate && sigmaRef.current && graphRef.current) {
        const graph = graphRef.current;
        const sigma = sigmaRef.current;
        
        if (graph.hasNode(nodeData.id)) {
          // 关键修复：不使用graph中的坐标，而是让Sigma直接定位到节点！
          console.log('Using Sigma native node positioning for:', nodeData.id);
          
          try {
            const camera = sigma.getCamera();
            
            // 使用最简单最可靠的方法：直接让相机居中到节点
            // Sigma应该知道如何正确地显示节点
            
            // 最直接的方法：使用节点的当前渲染坐标
            const nodeDisplayData = sigma.getNodeDisplayData(nodeData.id);
            console.log('Node display data:', nodeDisplayData);
            
            if (nodeDisplayData && typeof nodeDisplayData.x === 'number' && typeof nodeDisplayData.y === 'number') {
              // 直接使用显示数据中的坐标，这些是Sigma内部使用的正确坐标
              const targetX = nodeDisplayData.x;
              const targetY = nodeDisplayData.y;
              
              console.log('Direct positioning to display coordinates:', {
                nodeId: nodeData.id,
                displayCoords: { x: targetX, y: targetY }
              });
              
              // 直接定位到显示坐标，使用适中的缩放
              camera.animate(
                { 
                  x: targetX, 
                  y: targetY, 
                  ratio: 0.8  // 适中的缩放
                },
                { duration: 800 }
              );
              
            } else {
              // 降级：如果还是不行，就使用最简单的重置+等比缩放
              console.log('Final fallback: Reset and gentle zoom');
              
              // 重置到全局视图
              camera.animatedReset({ duration: 500 });
              
              // 轻微放大一点，让节点更容易被看到
              setTimeout(() => {
                const currentState = camera.getState();
                camera.animate(
                  { 
                    x: currentState.x, 
                    y: currentState.y, 
                    ratio: currentState.ratio * 1.5  // 放大1.5倍
                  },
                  { duration: 400 }
                );
                console.log('Applied gentle zoom to make nodes more visible');
              }, 600);
            }
            
            // 高亮节点
            setHighlightedNode(nodeData.id);
            
            // 3秒后取消高亮
            setTimeout(() => {
              setHighlightedNode(null);
            }, 3000);
            
          } catch (error) {
            console.error('Node positioning failed:', error);
            // 最终降级：只高亮
            setHighlightedNode(nodeData.id);
            setTimeout(() => {
              setHighlightedNode(null);
            }, 3000);
          }
        } else {
          console.error('Node not found in graph:', nodeData.id);
        }
      }
    } catch (error) {
      console.error('Error in handleSearchNodeSelect:', error);
    }
  }, []);

  // 工具栏功能
  const handleZoomIn = useCallback(() => {
    if (sigmaRef.current) {
      const camera = sigmaRef.current.getCamera();
      camera.animatedZoom({ duration: 200 });
    }
  }, []);

  const handleZoomOut = useCallback(() => {
    if (sigmaRef.current) {
      const camera = sigmaRef.current.getCamera();
      camera.animatedUnzoom({ duration: 200 });
    }
  }, []);

  const handleFullscreen = useCallback(() => {
    if (containerRef.current) {
      if (containerRef.current.requestFullscreen) {
        containerRef.current.requestFullscreen();
      }
    }
  }, []);

  const handleReset = useCallback(() => {
    if (sigmaRef.current) {
      const camera = sigmaRef.current.getCamera();
      try {
        // 使用更智能的重置方法
        camera.animatedReset({ duration: 800 });
        console.log('Camera reset to default view');
      } catch (error) {
        console.error('Error resetting camera:', error);
        // 如果重置失败，手动设置一个安全的视图
        camera.setState({ x: 0, y: 0, ratio: 1 });
      }
    }
  }, []);

  // 切换搜索面板
  const handleToggleSearch = useCallback(() => {
    setSearchVisible(!searchVisible);
  }, [searchVisible]);

  // 监听图数据变化以更新统计信息
  useEffect(() => {
    if (graphRef.current) {
      const graph = graphRef.current;
      const stats = {
        nodeCount: graph.order,
        edgeCount: graph.size
      };
      setGraphStats(stats);
      console.log('Graph stats updated:', stats); // 添加调试日志
    }
  }, [weightThreshold, graphLoaded]);

  // 额外的统计信息更新机制，确保在图谱完全加载后更新
  useEffect(() => {
    if (ready && graphRef.current) {
      const timer = setTimeout(() => {
        const graph = graphRef.current;
        const stats = {
          nodeCount: graph.order,
          edgeCount: graph.size
        };
        setGraphStats(stats);
        console.log('Graph stats force updated:', stats); // 添加调试日志
      }, 500); // 延迟500ms确保图谱完全加载

      return () => clearTimeout(timer);
    }
  }, [ready]);

  // 处理图谱加载完成
  const handleGraphLoaded = useCallback((sigma, stats) => {
    sigmaRef.current = sigma;
    if (stats) {
      setGraphStats(stats);
    }
  }, []);

  // 移除复杂的 reducers，现在在 GraphEvents 组件中处理

  // 🎯 按照官方文档正确配置标签渲染设置
  const settings = useMemo(() => ({
    minCameraRatio: 0.05,
    maxCameraRatio: 5,
    
    // 核心标签渲染设置
    renderLabels: true,
    renderEdgeLabels: false,
    
    // 标签样式设置 - 按照官方Settings接口
    labelSize: 14,
    labelFont: "Arial, sans-serif",
    labelWeight: "normal",
    labelColor: {
      color: "#000" // 使用固定颜色而不是属性
    },
    
    // 🎯 确保默认状态下所有标签都显示，悬停时通过nodeReducer精确控制
    labelDensity: 2, // 高标签密度，确保默认显示所有标签
    labelGridCellSize: 0, // 移除网格限制
    labelRenderedSizeThreshold: 0, // 移除大小阈值，所有节点都可以显示标签
    
    // 确保标签不会被移动时隐藏
    hideLabelsOnMove: false,
    hideEdgesOnMove: false,
    
    zIndex: true,
    allowInvalidContainer: true,
    // 事件设置
    enableEdgeClickEvents: false,
    enableEdgeHoverEvents: false,
    enableNodeClickEvents: true,
    enableNodeHoverEvents: true,
    // 移动时不隐藏元素，让reducer控制
    hideEdgesOnMove: false,
    hideLabelsOnMove: false,
    // 边的默认样式
    defaultEdgeColor: '#cccccc',
    edgeColor: 'default',
    renderEdges: true,
    minEdgeSize: 0.5,
    maxEdgeSize: 4,
    defaultEdgeType: "line",
  }), []);

  // 按照官方最佳实践，所有逻辑现在都在 GraphEvents 组件中处理

  return (
    <GraphErrorBoundary>
      <SigmaCanvasFix />
      <div
        ref={containerRef}
        className="sigma-container sigma-graph-container"
        style={{
          width: '1000px',
          height: '600px',
          border: '1px solid #ccc',
          borderRadius: '4px',
          overflow: 'hidden',
          position: 'relative',
          backgroundColor: '#ffffff' // 白色背景，提高边的对比度
        }}
      >
        {active && graphLoaded && ready ? (
          <SigmaContainer
            ref={sigmaRef}
            style={{ width: '100%', height: '100%' }}
            settings={settings}
          >
            <SigmaGraph
              jsonUrl={jsonUrl}
              onLayout={onLayout}
              weightThreshold={weightThreshold}
              globalMinWeight={minWeight}
              globalMaxWeight={maxWeight}
              iterations={iterations}
              scalingRatio={scalingRatio}
              selectedNodeTypes={selectedNodeTypes}
              nodeSearchKeyword={nodeSearchKeyword}
              graphRef={graphRef}
              onGraphLoaded={handleGraphLoaded}
            />
            <GraphEvents 
              onNodeClick={handleNodeClick}
              onNodeHover={handleNodeHover}
              highlightedNode={highlightedNode}
            />
            <ControlsContainer position="bottom-right">
              <ZoomControl />
              <FullScreenControl />
            </ControlsContainer>
          </SigmaContainer>
        ) : (
          <div style={{ 
            display: 'flex', 
            alignItems: 'center', 
            justifyContent: 'center', 
            height: '100%',
            color: '#666',
            fontSize: '14px'
          }}>
            {!active ? '图谱未激活' : !graphLoaded ? '图谱未加载' : '图谱准备中...'}
          </div>
        )}
        
        {/* 图谱工具栏 */}
        {active && graphLoaded && ready && (
          <GraphToolbar
            onZoomIn={handleZoomIn}
            onZoomOut={handleZoomOut}
            onFullscreen={handleFullscreen}
            onReset={handleReset}
            nodeCount={graphStats.nodeCount}
            edgeCount={graphStats.edgeCount}
            onToggleSearch={handleToggleSearch}
            searchVisible={searchVisible}
          />
        )}
        
        {/* 搜索面板 */}
        <SearchPanel
          visible={searchVisible}
          onClose={() => setSearchVisible(false)}
          onSelectNode={handleSearchNodeSelect}
          graphRef={graphRef}
        />
        
        {/* 节点信息面板 */}
        <NodeInfoPanel
          nodeInfo={selectedNode}
          visible={nodeInfoVisible}
          onClose={() => setNodeInfoVisible(false)}
        />
      </div>
    </GraphErrorBoundary>
  );
};

export default GraphSigmaViewer; 