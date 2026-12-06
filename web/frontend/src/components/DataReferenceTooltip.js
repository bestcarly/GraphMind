/*
Copyright (c) 2025 yanguangshun. All rights reserved.

本组件为数据引用悬浮层，用于在社区报告中显示实体和关系的详细信息，采用原生HTML悬停方案。

作者: yanguangshun AI助手: 柳诗言
最后修改时间: 2025-09-07
*/

import React, { useState, useEffect, useRef, useCallback } from 'react';
import styled from 'styled-components';
import { Spin, Divider } from 'antd';
import { UserOutlined, ShareAltOutlined, FileTextOutlined } from '@ant-design/icons';
import axios from '../utils/request';

const DataReference = styled.span`
  background: linear-gradient(135deg, #e3f2fd 0%, #bbdefb 100%);
  border: 1px solid #2196f3;
  border-radius: 6px;
  padding: 2px 6px;
  font-size: 12px;
  color: #1976d2;
  cursor: pointer;
  display: inline-block;
  margin: 0 2px;
  font-weight: 500;
  /* 移除transition避免位置微调 */
  position: relative;
  
  &:hover {
    background: linear-gradient(135deg, #bbdefb 0%, #90caf9 100%);
    border-color: #1976d2;
    box-shadow: 0 2px 8px rgba(33, 150, 243, 0.3);
  }
`;

const TooltipOverlay = styled.span`
  /* 作为span标签，避免在p标签内的DOM嵌套警告 */
  display: block;
  position: absolute;
  background: #fff;
  border: 1px solid #d9d9d9;
  border-radius: 8px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.15);
  padding: 16px;
  min-width: 350px;
  max-width: 600px;
  z-index: 999999;
  font-size: 12px;
  line-height: 1.4;
  pointer-events: auto;
  
  /* 垂直位置 - 上方显示 */
  &.position-top {
    bottom: 100%;
    margin-bottom: 2px;
  }
  
  /* 垂直位置 - 下方显示 */
  &.position-bottom {
    top: 100%;
    margin-top: 2px;
  }
  
  /* 水平位置 - 居中对齐 */
  &.horizontal-center {
    left: 50%;
    transform: translateX(-50%);
  }
  
  /* 水平位置 - 左对齐：贴着左边显示 */
  &.horizontal-left {
    left: 0;
    transform: none;
  }
  
  /* 水平位置 - 右对齐：贴着右边显示 */
  &.horizontal-right {
    right: 0;
    transform: none;
  }
  
  /* 箭头位置 - 根据水平位置调整 */
  &.position-top.horizontal-center::after,
  &.position-bottom.horizontal-center::after {
    left: 50%;
    transform: translateX(-50%);
  }
  
  &.position-top.horizontal-center::before,
  &.position-bottom.horizontal-center::before {
    left: 50%;
    transform: translateX(-50%);
  }
  
  &.position-top.horizontal-left::after,
  &.position-bottom.horizontal-left::after,
  &.position-top.horizontal-left::before,
  &.position-bottom.horizontal-left::before {
    left: var(--arrow-left-position, 50px); /* 左对齐时箭头动态位置 */
    transform: none;
  }
  
  &.position-top.horizontal-right::after,
  &.position-bottom.horizontal-right::after,
  &.position-top.horizontal-right::before,
  &.position-bottom.horizontal-right::before {
    left: var(--arrow-right-position, calc(100% - 50px)); /* 右对齐时箭头动态位置 */
    transform: none;
  }
  
  /* 上方显示的箭头 */
  &.position-top::after {
    content: '';
    position: absolute;
    bottom: -7px;
    width: 0;
    height: 0;
    border-left: 7px solid transparent;
    border-right: 7px solid transparent;
    border-top: 7px solid #d9d9d9;
  }
  
  &.position-top::before {
    content: '';
    position: absolute;
    bottom: -6px;
    width: 0;
    height: 0;
    border-left: 6px solid transparent;
    border-right: 6px solid transparent;
    border-top: 6px solid #fff;
    z-index: 1;
  }
  
  /* 下方显示的箭头 */
  &.position-bottom::after {
    content: '';
    position: absolute;
    top: -7px;
    width: 0;
    height: 0;
    border-left: 7px solid transparent;
    border-right: 7px solid transparent;
    border-bottom: 7px solid #d9d9d9;
  }
  
  &.position-bottom::before {
    content: '';
    position: absolute;
    top: -6px;
    width: 0;
    height: 0;
    border-left: 6px solid transparent;
    border-right: 6px solid transparent;
    border-bottom: 6px solid #fff;
    z-index: 1;
  }
`;

// 添加连接桥梁，避免鼠标移动时断开
const TooltipBridge = styled.span`
  display: block;
  position: absolute;
  left: 0;
  right: 0;
  height: 6px;
  background: transparent;
  pointer-events: auto;
  
  /* 父元素在上方显示时，桥梁在底部 */
  .position-top & {
    bottom: -4px;
  }
  
  /* 父元素在下方显示时，桥梁在顶部 */
  .position-bottom & {
    top: -4px;
  }
`;

const TooltipContent = styled.span`
  display: block;
  max-height: 280px;
  overflow-y: auto;
  
  /* 动态高度限制 */
  .position-top & {
    max-height: min(280px, calc(var(--space-above, 350px) - 40px));
  }
  
  .position-bottom & {
    max-height: min(280px, calc(var(--space-below, 350px) - 40px));
  }
  
  /* 滚动条样式 */
  &::-webkit-scrollbar {
    width: 6px;
  }
  
  &::-webkit-scrollbar-track {
    background: #f1f1f1;
    border-radius: 3px;
  }
  
  &::-webkit-scrollbar-thumb {
    background: #c1c1c1;
    border-radius: 3px;
  }
  
  &::-webkit-scrollbar-thumb:hover {
    background: #a8a8a8;
  }
`;

const EntityItem = styled.span`
  display: block;
  margin-bottom: 8px;
  padding: 6px 8px;
  background: #f8f9fa;
  border-radius: 4px;
  border-left: 3px solid #4caf50;
`;

const RelationshipItem = styled.span`
  display: block;
  margin-bottom: 8px;
  padding: 6px 8px;
  background: #fff3e0;
  border-radius: 4px;
  border-left: 3px solid #ff9800;
`;

const ReportItem = styled.span`
  display: block;
  margin-bottom: 8px;
  padding: 6px 8px;
  background: #f3e5f5;
  border-radius: 4px;
  border-left: 3px solid #9c27b0;
`;

const ItemTitle = styled.span`
  display: flex;
  font-weight: 600;
  color: #333;
  margin-bottom: 4px;
  gap: 8px;
  align-items: center;
  
  & > span:first-child {
    background: #e3f2fd;
    color: #1976d2;
    padding: 2px 6px;
    border-radius: 3px;
    font-size: 10px;
    font-weight: 500;
  }
`;

const ItemDescription = styled.span`
  display: block;
  color: #666;
  font-size: 11px;
  margin-bottom: 4px;
  line-height: 1.3;
`;

const ItemMeta = styled.span`
  display: flex;
  color: #999;
  font-size: 10px;
  gap: 12px;
`;

const ItemType = styled.span`
  background: #e8f5e8;
  color: #2e7d32;
  padding: 1px 4px;
  border-radius: 2px;
  font-size: 9px;
  font-weight: 500;
`;

const DataReferenceTooltip = ({ children, projectName }) => {
  const [tooltipData, setTooltipData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [showTooltip, setShowTooltip] = useState(false);
  const [tooltipReady, setTooltipReady] = useState(false); // 控制悬浮层实际显示时机
  const [hasLoaded, setHasLoaded] = useState(false);
  const [tooltipPosition, setTooltipPosition] = useState('bottom'); // 'top' or 'bottom'，默认下方
  const [horizontalPosition, setHorizontalPosition] = useState('center'); // 'left', 'center', 'right'
  const timeoutRef = useRef(null);
  const tooltipRef = useRef(null);
  const triggerRef = useRef(null);

  // 计算悬浮层最佳显示位置 - 智能位置选择算法（基于容器坐标系）
  const calculateTooltipPositions = useCallback(() => {
    if (!triggerRef.current) {
      return { vertical: 'bottom', horizontal: 'center' };
    }
    
    const triggerRect = triggerRef.current.getBoundingClientRect();
    
    // 🔧 找到真正的滚动容器
    let scrollContainer = triggerRef.current;
    
    // 向上查找包含overflow-y: auto或scroll的元素
    while (scrollContainer && scrollContainer !== document.documentElement) {
      const computedStyle = window.getComputedStyle(scrollContainer);
      if (computedStyle.overflowY === 'auto' || computedStyle.overflowY === 'scroll' || 
          computedStyle.overflow === 'auto' || computedStyle.overflow === 'scroll') {
        break;
      }
      scrollContainer = scrollContainer.parentElement;
    }
    
    // 如果没找到，使用document.documentElement
    if (!scrollContainer || scrollContainer === document.documentElement) {
      scrollContainer = document.documentElement;
    }
    
    const containerRect = scrollContainer.getBoundingClientRect();
    
    // 计算相对于容器的位置
    const triggerRelativeLeft = triggerRect.left - containerRect.left;
    const containerWidth = containerRect.width;
    const containerHeight = containerRect.height;
    
    // 悬浮层实际尺寸
    const estimatedTooltipHeight = 300;
    const tooltipMaxWidth = 350;
    const safetyMargin = 20;
    
    // === 垂直位置计算 ===
    const spaceAbove = triggerRect.top - containerRect.top;
    const spaceBelow = containerRect.bottom - triggerRect.bottom;
    
    let vertical = 'bottom'; // 默认下方
    if (spaceBelow < estimatedTooltipHeight + safetyMargin && spaceAbove > estimatedTooltipHeight + safetyMargin) {
      vertical = 'top';
    }
    
    // === 水平位置计算（核心智能算法 - 基于容器）===
    const triggerCenter = triggerRelativeLeft + (triggerRect.width / 2);
    const tooltipHalfWidth = tooltipMaxWidth / 2;
    
    let horizontal = 'center'; // 默认居中
    
    // 检查居中显示是否会超出容器边界
    const centerLeftEdge = triggerCenter - tooltipHalfWidth;
    const centerRightEdge = triggerCenter + tooltipHalfWidth;
    
    if (centerLeftEdge < safetyMargin) {
      horizontal = 'left';
    }
    
    // 检查居中显示是否会超出容器右边界
    if (centerRightEdge > containerWidth - safetyMargin) {
      horizontal = 'right';
    }
    
    // 如果左对齐也会超出容器右边界，强制使用右对齐
    if (horizontal === 'left' && triggerRelativeLeft + tooltipMaxWidth > containerWidth - safetyMargin) {
      horizontal = 'right';
    }
    
    return { vertical, horizontal };
  }, []);

  // 监听悬浮层显示状态，先计算位置再显示
  useEffect(() => {
    if (showTooltip && triggerRef.current) {
      // 重置tooltipReady状态
      setTooltipReady(false);
      
      // 先计算位置，确保在显示前位置就已经确定
      requestAnimationFrame(() => {
        if (!triggerRef.current) {
          return;
        }
        
        const positions = calculateTooltipPositions();
        
        setTooltipPosition(positions.vertical);
        setHorizontalPosition(positions.horizontal);
        
        // 位置计算完成后，再允许悬浮层显示
        setTooltipReady(true);
      });
    } else {
      // 隐藏悬浮层时，立即重置状态
      setTooltipReady(false);
    }
  }, [showTooltip]);

  // 监听tooltipReady状态，确保悬浮层正确显示
  useEffect(() => {
    if (tooltipReady && tooltipRef.current) {
      // 悬浮层已准备就绪，位置由CSS类控制
    }
  }, [tooltipReady]);

  // 解析数据引用文本，提取所有类型的ID - 支持混合类型，过滤干扰符号
  const parseDataReference = (text) => {
    // 预处理：过滤掉Markdown粗体标记 ** 避免干扰解析
    const cleanText = text.replace(/\*\*/g, '');
    
    const dataRefRegex = /\[\s*(?:数据|Data)\s*:\s*([^[\]]*)\]/;
    const match = cleanText.match(dataRefRegex);
    
    if (!match) {
      return { entityIds: [], relationshipIds: [], reportIds: [] };
    }

    const content = match[1];
    let entityIds = [];
    let relationshipIds = [];
    let reportIds = [];
    
    // 使用全局匹配找到所有类型的数据引用 - 支持中文关键词内部空格
    const typeMatches = content.matchAll(/(?:Entities?|实\s*体|Sources?|来\s*源|Reports?|报\s*告|Documents?|文\s*档|Community|社\s*区|Relationships?|关\s*系)\s*\(\s*([^)]*)\s*\)/gi);
    
    for (const typeMatch of typeMatches) {
      const fullMatch = typeMatch[0];
      const dataContent = typeMatch[1];
      const typeName = fullMatch.split('(')[0].trim().toLowerCase();
      
      // 解析数据内容，先去空格再验证
      const ids = dataContent
        .split(/[,;]+/)  // 按逗号、分号分割
        .map(item => item.replace(/\s+/g, ''))  // 移除所有空格
        .filter(item => item && item !== '+more' && item !== '+更多' && /^\d+$/.test(item))
        .map(id => parseInt(id, 10));
      
      // 根据类型分配到对应的数组 - 去除空格后进行匹配
      const cleanTypeName = typeName.replace(/\s+/g, ''); // 移除所有空格
      if (cleanTypeName.includes('entities') || cleanTypeName.includes('实体') || 
          cleanTypeName.includes('sources') || cleanTypeName.includes('来源')) {
        entityIds.push(...ids);
      } else if (cleanTypeName.includes('relationships') || cleanTypeName.includes('关系')) {
        relationshipIds.push(...ids);
      } else if (cleanTypeName.includes('reports') || cleanTypeName.includes('报告') || 
                 cleanTypeName.includes('documents') || cleanTypeName.includes('文档') || 
                 cleanTypeName.includes('community') || cleanTypeName.includes('社区')) {
        reportIds.push(...ids);
      }
    }
    
    // 去重
    entityIds = [...new Set(entityIds)];
    relationshipIds = [...new Set(relationshipIds)];
    reportIds = [...new Set(reportIds)];
    
    return { entityIds, relationshipIds, reportIds };
  };

  // 获取实体、关系和报告的详细信息
  const fetchTooltipData = async (text) => {
    if (!projectName || hasLoaded) {
      return;
    }
    
    setLoading(true);
    setHasLoaded(true);
    
    try {
      const { entityIds, relationshipIds, reportIds } = parseDataReference(text);
      
      if (entityIds.length === 0 && relationshipIds.length === 0 && reportIds.length === 0) {
        setTooltipData({ entities: [], relationships: [], reports: [] });
        return;
      }

      const promises = [];
      
      // 获取实体数据
      if (entityIds.length > 0) {
        promises.push(
          axios.get(`/projects/entities-by-ids?projectName=${encodeURIComponent(projectName)}&ids=${entityIds.join(',')}`)
        );
      } else {
        promises.push(Promise.resolve({ data: { success: true, data: [] } }));
      }
      
      // 获取关系数据
      if (relationshipIds.length > 0) {
        promises.push(
          axios.get(`/projects/relationships-by-ids?projectName=${encodeURIComponent(projectName)}&ids=${relationshipIds.join(',')}`)
        );
      } else {
        promises.push(Promise.resolve({ data: { success: true, data: [] } }));
      }
      
      // 获取报告数据
      if (reportIds.length > 0) {
        promises.push(
          axios.get(`/projects/reports-by-ids?projectName=${encodeURIComponent(projectName)}&ids=${reportIds.join(',')}`)
        );
      } else {
        promises.push(Promise.resolve({ data: { success: true, data: [] } }));
      }
      
      const [entitiesResponse, relationshipsResponse, reportsResponse] = await Promise.all(promises);
      
      setTooltipData({
        entities: entitiesResponse.data.success ? (entitiesResponse.data.data || []) : [],
        relationships: relationshipsResponse.data.success ? (relationshipsResponse.data.data || []) : [],
        reports: reportsResponse.data.success ? (reportsResponse.data.data || []) : []
      });
    } catch (error) {
      console.error('获取悬浮层数据失败:', error);
      setTooltipData({ entities: [], relationships: [], reports: [] });
    } finally {
      setLoading(false);
    }
  };

  // 渲染悬浮层内容 - 使用span避免DOM嵌套警告
  const renderTooltipContent = () => {
    if (loading) {
      return (
        <span style={{ display: 'block', textAlign: 'center', padding: '20px' }}>
          <Spin size="small" />
          <span style={{ display: 'block', marginTop: '8px', fontSize: '12px', color: '#666' }}>
            加载中...
          </span>
        </span>
      );
    }

    if (!tooltipData) {
      return (
        <span style={{ display: 'block', textAlign: 'center', padding: '12px', color: '#999', fontSize: '12px' }}>
          点击查看详情
        </span>
      );
    }

    const { entities, relationships, reports } = tooltipData;

    if (entities.length === 0 && relationships.length === 0 && (reports || []).length === 0) {
      return (
        <span style={{ display: 'block', textAlign: 'center', padding: '12px', color: '#999', fontSize: '12px' }}>
          未找到相关数据
        </span>
      );
    }

    return (
      <TooltipContent>
        {entities.length > 0 && (
          <span style={{ display: 'block' }}>
            <span style={{ display: 'block', fontWeight: '600', fontSize: '13px', color: '#333', marginBottom: '8px' }}>
              <UserOutlined style={{ marginRight: '4px', color: '#4caf50' }} />
              实体信息 ({entities.length})
            </span>
            {entities.map((entity, index) => (
              <EntityItem key={entity.id || index}>
                <ItemTitle>
                  <span>#{entity.id}</span>
                  <span>{entity.title}</span>
                  {entity.type && <ItemType>{entity.type}</ItemType>}
                </ItemTitle>
                {entity.description && (
                  <ItemDescription>{entity.description}</ItemDescription>
                )}
                <ItemMeta>
                  <span>度数: {entity.degree || 0}</span>
                </ItemMeta>
              </EntityItem>
            ))}
          </span>
        )}
        
        {entities.length > 0 && relationships.length > 0 && (
          <Divider style={{ margin: '12px 0' }} />
        )}
        
        {relationships.length > 0 && (
          <span style={{ display: 'block' }}>
            <span style={{ display: 'block', fontWeight: '600', fontSize: '13px', color: '#333', marginBottom: '8px' }}>
              <ShareAltOutlined style={{ marginRight: '4px', color: '#ff9800' }} />
              关系信息 ({relationships.length})
            </span>
            {relationships.map((relationship, index) => (
              <RelationshipItem key={relationship.id || index}>
                <ItemTitle>
                  <span>#{relationship.id}</span>
                  <span>{relationship.source} → {relationship.target}</span>
                </ItemTitle>
                {relationship.description && (
                  <ItemDescription>{relationship.description}</ItemDescription>
                )}
                <ItemMeta>
                  <span>权重: {relationship.weight || 0}</span>
                  <span>度数: {relationship.degree || 0}</span>
                </ItemMeta>
              </RelationshipItem>
            ))}
          </span>
        )}
        
        {((entities.length > 0 || relationships.length > 0) && (reports || []).length > 0) && (
          <Divider style={{ margin: '12px 0' }} />
        )}
        
        {(reports || []).length > 0 && (
          <span style={{ display: 'block' }}>
            <span style={{ display: 'block', fontWeight: '600', fontSize: '13px', color: '#333', marginBottom: '8px' }}>
              <FileTextOutlined style={{ marginRight: '4px', color: '#9c27b0' }} />
              报告信息 ({reports.length})
            </span>
            {reports.map((report, index) => (
              <ReportItem key={report.id || index}>
                <ItemTitle>
                  <span>#{report.id}</span>
                  <span>{report.title}</span>
                  {report.rating && <ItemType>评级: {report.rating}</ItemType>}
                </ItemTitle>
                {report.summary && (
                  <ItemDescription>{report.summary.length > 150 ? report.summary.substring(0, 150) + '...' : report.summary}</ItemDescription>
                )}
                <ItemMeta>
                  <span>层级: {report.level || 0}</span>
                  {report.findings && report.findings.length > 0 && (
                    <span>发现: {report.findings.length} 项</span>
                  )}
                </ItemMeta>
              </ReportItem>
            ))}
          </span>
        )}
      </TooltipContent>
    );
  };

  // 处理鼠标进入
  const handleMouseEnter = () => {
    if (timeoutRef.current) {
      clearTimeout(timeoutRef.current);
    }

    timeoutRef.current = setTimeout(() => {
      setShowTooltip(true);
      
      if (!hasLoaded) {
        const dataRefRegex = /\[\s*(?:数据|Data)\s*:\s*([^[\]]*)\]/;
        const match = cleanChildren.match(dataRefRegex);
        if (match) {
          fetchTooltipData(match[0]);
        }
      }
    }, 200);
  };

  // 处理鼠标离开
  const handleMouseLeave = () => {
    if (timeoutRef.current) {
      clearTimeout(timeoutRef.current);
    }

    timeoutRef.current = setTimeout(() => {
      setShowTooltip(false);
      setTooltipReady(false); // 同时重置准备状态
    }, 1500); // 增加离开延迟到1500ms，给用户更多时间移动到浮层
  };

  // 处理悬浮层鼠标进入（保持显示）
  const handleTooltipMouseEnter = () => {
    if (timeoutRef.current) {
      clearTimeout(timeoutRef.current);
    }
  };

  // 处理悬浮层鼠标离开
  const handleTooltipMouseLeave = () => {
    if (timeoutRef.current) {
      clearTimeout(timeoutRef.current);
    }
    
    timeoutRef.current = setTimeout(() => {
      setShowTooltip(false);
      setTooltipReady(false); // 同时重置准备状态
    }, 200); // 从浮层离开后快速隐藏
  };

  // 组件卸载时清理定时器
  useEffect(() => {
    return () => {
      if (timeoutRef.current) {
        clearTimeout(timeoutRef.current);
      }
    };
  }, []);

  // 检查是否包含数据引用 - 支持各种数据源类型，兼容带空格的格式，过滤干扰符号
  const cleanChildren = children.replace(/\*\*/g, '');
  const dataRefRegex = /\[\s*(?:数据|Data)\s*:\s*([^[\]]*)\]/;
  const hasDataReference = dataRefRegex.test(cleanChildren) && (
    /(?:Entities?|实\s*体|Sources?|来\s*源|Reports?|报\s*告|Relationships?|关\s*系|Documents?|文\s*档|Community|社\s*区)\s*\(\s*[^)]*\s*\)/i.test(cleanChildren)
  );

  if (!hasDataReference) {
    return <span>{cleanChildren}</span>;
  }

  return (
    <span style={{ position: 'relative', display: 'inline-block' }}>
      <DataReference
        ref={triggerRef}
        onMouseEnter={handleMouseEnter}
        onMouseLeave={handleMouseLeave}
      >
        {cleanChildren}
      </DataReference>
      
      {tooltipReady && (
        <TooltipOverlay
          ref={tooltipRef}
          className={`position-${tooltipPosition} horizontal-${horizontalPosition}`}
          onMouseEnter={handleTooltipMouseEnter}
          onMouseLeave={handleTooltipMouseLeave}
        >
          <TooltipBridge />
          {renderTooltipContent()}
        </TooltipOverlay>
      )}
    </span>
  );
};

export default DataReferenceTooltip;