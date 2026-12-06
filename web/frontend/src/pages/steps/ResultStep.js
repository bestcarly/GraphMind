/*
Copyright (c) 2025 yanguangshun. All rights reserved.

本文件为分析结果展示步骤页面，负责分析报告和实体信息的展示与导出。

数据来源规范:
- 所有统计数据 (reportStats, graphStats) 必须来源于 info.json
- 前端不允许修改或覆盖这些统计数据
- 统计数据的生成和更新只能由后端完成

作者: yanguangshun
最后修改时间: 2025-09-07
*/
import React, { useState, useEffect, useRef, useCallback, useMemo } from 'react';
import ReactDOM from 'react-dom';
import { Button, Slider, InputNumber, Row, Col, Tabs, Input, Select, message, Spin, Alert, Pagination, Switch, Tooltip } from 'antd';
import styled from 'styled-components';
import GraphSigmaViewer from './GraphSigmaViewer';
import forceAtlas2 from 'graphology-layout-forceatlas2';
import axios from '../../utils/request';
import './ResultStep.css';
import ReactMarkdown from 'react-markdown';
import EnhancedReactMarkdown from '../../components/EnhancedReactMarkdown';
import EntityMergeInfo from '../../components/EntityMergeInfo';
import { CloseOutlined, FolderOutlined, FileOutlined, StarOutlined, NodeIndexOutlined, DownloadOutlined, ArrowUpOutlined, TeamOutlined, UserOutlined, BarChartOutlined, ReloadOutlined, SearchOutlined, FilterOutlined, ClearOutlined, CheckOutlined, MergeOutlined } from '@ant-design/icons';
import html2canvas from 'html2canvas';
import * as XLSX from 'xlsx';
import { fetchProjectInfo, updateProjectInfoByStep, extractResultInfo, extractBasicInfo, getStepData } from '../../utils/projectInfo';

const StepContainer = styled.div`
  max-width: 1000px;
  margin: 0 auto;
  text-align: center;
`;

const StyledButton = styled(Button)`
  background: #1976d2;
  border: none;
  color: #fff;
  font-weight: bold;
  border-radius: 6px;
  margin: 16px 8px 0 8px;
  &:hover, &:focus {
    background: #1565c0 !important;
    color: #fff !important;
  }
`;

// 与分页器样式一致的按钮
const PaginationStyleButton = styled(Button)`
  background: #fff;
  border: 1px solid #d9d9d9;
  color: rgba(0, 0, 0, 0.85);
  font-size: 14px;
  font-weight: 400;
  height: 32px;
  padding: 4px 15px;
  border-radius: 6px;
  margin-left: 8px;
  display: inline-flex;
  align-items: center;
  cursor: pointer;
  transition: all 0.2s;
  
  &:hover, &:focus {
    color: #1890ff !important;
    border-color: #1890ff !important;
    background: #fff !important;
  }
  
  &:active {
    color: #096dd9 !important;
    border-color: #096dd9 !important;
  }
`;

const { Option } = Select;

// 社区报告行项目样式
const CommunityRowItem = styled.div`
  background: #fff;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(132, 69, 200, 0.1);
  padding: 16px 20px;
  margin-bottom: 12px;
  border-left: 4px solid #bfaaff;
  cursor: pointer;
  transition: all 0.3s ease;
  border: 1px solid #f0f0f0;
  
  &:hover {
    box-shadow: 0 4px 16px rgba(132, 69, 200, 0.3);
    transform: translateY(-2px);
    border: 1px solid #8445c8;
    border-left: 4px solid #8445c8;
    background: #8445c8;
  }
  
  &:hover .row-title {
    color: #fff !important;
  }
  
  &:hover .row-meta {
    color: #e8e3ff !important;
  }
  
  &:hover .row-summary {
    color: #f0f0f0 !important;
  }
  
  &:hover .star-rating {
    color: #ffeb3b !important;
  }
  
  &:last-child {
    margin-bottom: 0;
  }
`;

const RowHeader = styled.div`
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 8px;
`;

const RowTitle = styled.div`
  font-size: 14px;
  font-weight: 700;
  color: #333;
  text-align: left;
  flex: 1;
  margin-right: 16px;
  line-height: 1.4;
  transition: color 0.3s ease;
`;

const RowMeta = styled.div`
  font-size: 12px;
  color: #666;
  font-style: italic;
  text-align: right;
  white-space: nowrap;
  display: flex;
  align-items: center;
  gap: 8px;
  transition: color 0.3s ease;
`;

const RowSummary = styled.div`
  font-size: 12px;
  color: #666;
  line-height: 1.5;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  text-overflow: ellipsis;
  margin: 0;
  transition: color 0.3s ease;
`;

const StarRating = styled.span`
  color: #ffa726;
  font-style: normal;
  transition: color 0.3s ease;
`;

// 保留原有 CommunityCard 作为向后兼容（如果需要）
const CommunityCard = styled.div`
  background: #f8f6ff;
  border-radius: 18px;
  box-shadow: 0 2px 12px #e3eafe;
  padding: 20px 24px;
  text-align: left;
  border-left: 5px solid #bfaaff;
  transition: box-shadow 0.25s, transform 0.25s, background 0.25s;
  position: relative;
  min-width: 0;
  flex: 1 1 calc(33% - 24px);
  max-width: calc(33% - 24px);
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  margin-bottom: 0;
  &:hover {
    box-shadow: 0 8px 24px #bfaaff44, 0 2px 12px #e3eafe;
    transform: translateY(-6px) scale(1.03);
    z-index: 2;
    background: #bfaaff;
  }
  &:hover .card-title, &:hover .card-rating {
    color: #fff !important;
  }
  &:hover .card-finding {
    color: #f4f0ff !important;
  }
`;

const StyledModalMask = styled.div`
  position: fixed !important;
  top: 0 !important; 
  left: 0 !important; 
  right: 0 !important; 
  bottom: 0 !important;
  background: rgba(60, 40, 120, 0.25);
  z-index: 9999 !important;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  width: 100vw !important;
  height: 100vh !important;
`;

const StyledModal = styled.div`
  background: #fff;
  border-radius: 8px;
  box-shadow: 0 8px 32px #bfaaff55, 0 2px 12px #e3eafe;
  width: 1200px;
  max-width: 1200px;
  min-width: 600px;
  height: 750px;
  max-height: 90vh;
  min-height: 320px;
  padding: 40px 48px 32px 48px;
  position: relative;
  z-index: 1001;
  display: flex;
  flex-direction: column;
  justify-content: flex-start;
  align-items: center;
`;

const ModalContent = styled.div`
  width: 100%;
  height: 100%;
  display: flex;
  overflow: hidden;
`;

const LeftContent = styled.div`
  width: 65%;
  padding-right: 16px;
  padding-left: 16px;
  overflow-y: auto;
  height: 100%;
  &::-webkit-scrollbar {
    width: 8px;
    background: #f0f6ff;
  }
  &::-webkit-scrollbar-thumb {
    background: #bfaaff;
    border-radius: 8px;
  }
  padding-top: 10px;
  padding-bottom: 10px;
`;

const RightMenu = styled.div`
  width: 35%;
  min-width: 180px;
  border-left: 1.5px solid #e0e7ff;
  padding-left: 24px;
  overflow-y: auto;
  height: 100%;
  &::-webkit-scrollbar {
    width: 8px;
    background: #f0f6ff;
  }
  &::-webkit-scrollbar-thumb {
    background: #bfaaff;
    border-radius: 8px;
  }
`;

const CloseBtn = styled(CloseOutlined)`
  position: absolute;
  top: 18px;
  right: 24px;
  font-size: 26px;
  color: #bfaaff;
  cursor: pointer;
  transition: color 0.2s;
  &:hover { color: #6c4bb6; }
`;

const levelIcons = [
  <FolderOutlined style={{ color: '#bfaaff', fontSize: 16, marginRight: 6 }} />,
  <FileOutlined style={{ color: '#4bb6e6', fontSize: 16, marginRight: 6 }} />,
  <StarOutlined style={{ color: '#ffb300', fontSize: 16, marginRight: 6 }} />,
  <NodeIndexOutlined style={{ color: '#8e6fd7', fontSize: 16, marginRight: 6 }} />,
];

// 递归查找children树
function findNodeById(id, reports) {
  return reports.find(r => String(r.id) === String(id));
}
function parseChildren(children) {
  if (!children) return [];
  if (Array.isArray(children)) return children;
  if (typeof children === 'string') {
    try {
      const arr = JSON.parse(children);
      if (Array.isArray(arr)) return arr;
      // 兼容形如 "1,2,3" 这种
      if (typeof arr === 'string') return arr.split(',').map(s => s.trim()).filter(Boolean);
    } catch {
      // 兼容形如 "1,2,3" 这种
      return children.split(',').map(s => s.trim()).filter(Boolean);
    }
  }
  return [];
}
function buildChildrenTree(node, reports) {
  const childrenIds = parseChildren(node.children);
  if (!childrenIds.length) return [];
  return childrenIds.map(cid => {
    const child = findNodeById(cid, reports);
    return child
      ? { ...child, childrenTree: buildChildrenTree(child, reports) }
      : null;
  }).filter(Boolean);
}
function ChildrenMenu({ tree, onSelect, selectedId, level = 0, parentPath = [] }) {
  if (!tree || tree.length === 0) return null;
  
  return (
    <ul style={{
      listStyle: 'none',
      paddingLeft: 0,
      margin: 0,
    }}>
      {tree.map((node, index) => {
        const isLastChild = index === tree.length - 1;
        const currentPath = [...parentPath, !isLastChild];  // 注意：这里应该是 !isLastChild
        
        // 构建树状前缀
        let treePrefix = '';
        if (level > 0) {
          // 为每个层级添加对应的字符
          for (let i = 0; i < level - 1; i++) {
            // 如果父级是最后一个节点则用空格，否则用竖线
            treePrefix += parentPath[i] ? '    ' : '|   ';
          }
          // 当前层级的连接符 - 全部使用直角
          treePrefix += '|-- ';
        }


        
        
        return (
          <li key={node.id} style={{ marginBottom: 6, position: 'relative' }}>
            <div
              style={{
                cursor: 'pointer',
                color: String(node.id) === String(selectedId) ? '#fff' : '#6c4bb6',
                background: String(node.id) === String(selectedId) ? '#bfaaff' : 'transparent',
                borderRadius: 8,
                padding: '4px 10px',
                fontWeight: 500,
                transition: 'all 0.3s ease',
                marginLeft: 0,
                position: 'relative',
                left: 0,
                minWidth: 0,
                textAlign: 'left',
                boxSizing: 'border-box',
                display: 'flex',
                alignItems: 'center',
                border: '1px solid transparent',
                boxShadow: '0 1px 3px rgba(0, 0, 0, 0)',
              }}
              onClick={() => onSelect(node)}
              onMouseEnter={e => {
                if (String(node.id) !== String(selectedId)) {
                  e.currentTarget.style.background = '#f4f0ff';
                  e.currentTarget.style.transform = 'translateY(-2px)';
                  e.currentTarget.style.borderColor = '#bfaaff';
                  e.currentTarget.style.boxShadow = '0 4px 12px rgba(132, 69, 200, 0.15)';
                  e.currentTarget.style.color = '#8445c8';
                }
              }}
              onMouseLeave={e => {
                if (String(node.id) !== String(selectedId)) {
                  e.currentTarget.style.background = 'transparent';
                  e.currentTarget.style.transform = 'translateY(0)';
                  e.currentTarget.style.borderColor = 'transparent';
                  e.currentTarget.style.boxShadow = '0 1px 3px rgba(0, 0, 0, 0)';
                  e.currentTarget.style.color = '#6c4bb6';
                }
              }}
            >
              {treePrefix && (
                <span style={{ 
                  color: '#bfaaff', 
                  fontFamily: 'Courier New, monospace', 
                  marginRight: 4,
                  fontSize: '13px',
                  lineHeight: 1,
                  whiteSpace: 'pre',
                  display: 'inline-block',
                  userSelect: 'none',
                }}>
                  {treePrefix}
                </span>
              )}
              {levelIcons[level % levelIcons.length]}
              {node.title}
            </div>
            {node.childrenTree && node.childrenTree.length > 0 && (
              <ChildrenMenu 
                tree={node.childrenTree} 
                onSelect={onSelect} 
                selectedId={selectedId} 
                level={level+1} 
                parentPath={currentPath}
              />
            )}
          </li>
        );
      })}
    </ul>
  );
}

const ENTITY_PAGE_SIZE = 10;

// 实体报告行项目样式
const EntityRowItem = styled.div`
  background: #fff;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(25, 118, 210, 0.1);
  padding: 16px 20px;
  margin-bottom: 12px;
  border-left: 4px solid #4bb6e6;
  cursor: pointer;
  transition: all 0.3s ease;
  border: 1px solid #f0f0f0;
  
  &:hover {
    box-shadow: 0 4px 16px rgba(25, 118, 210, 0.3);
    transform: translateY(-2px);
    border: 1px solid #1976d2;
    border-left: 4px solid #1976d2;
    background: #1976d2;
  }
  
  &:hover .entity-row-title {
    color: #fff !important;
  }
  
  &:hover .entity-row-type {
    color: #fff !important;
    background: rgba(255, 255, 255, 0.2) !important;
  }
  
  &:hover .entity-row-description {
    color: #e3f2fd !important;
  }
  
  &:last-child {
    margin-bottom: 0;
  }
`;

const EntityRowHeader = styled.div`
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 8px;
`;

const EntityRowTitle = styled.div`
  font-size: 14px;
  font-weight: 700;
  color: #333;
  text-align: left;
  flex: 1;
  margin-right: 16px;
  line-height: 1.4;
  transition: color 0.3s ease;
`;

const EntityRowType = styled.div`
  font-size: 12px;
  color: #1976d2;
  font-style: italic;
  text-align: right;
  white-space: nowrap;
  background: #e3f2fd;
  padding: 2px 8px;
  border-radius: 4px;
  font-weight: 600;
  transition: all 0.3s ease;
`;

const EntityRowDescription = styled.div`
  font-size: 14px;
  color: #666;
  line-height: 1.5;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  text-overflow: ellipsis;
  margin: 0;
  transition: color 0.3s ease;
`;

// 实体筛选器样式
const EntityFilterContainer = styled.div`
  background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
  border: 1px solid #dee2e6;
  border-radius: 12px;
  padding: 12px 16px;
  margin-bottom: 16px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.05);
  

`;

const FilterRow = styled.div`
  display: flex;
  gap: 12px;
  align-items: flex-start;
  flex-wrap: wrap;
  
  @media (max-width: 768px) {
    flex-direction: column;
  }
`;

const FilterGroup = styled.div`
  flex: 1;
  min-width: 200px;
  

`;

const FilterLabel = styled.div`
  font-size: 14px;
  font-weight: 600;
  color: #495057;
  margin-bottom: 8px;
  display: flex;
  align-items: center;
  gap: 6px;
  

`;

const TypeTagsContainer = styled.div`
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: 6px;
`;

const TypeTag = styled.div`
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  border-radius: 16px;
  font-size: 12px;
  font-weight: 500;
  cursor: pointer;
  transition: none;
  border: 1px solid #e0e0e0;
  position: relative;
  transform: translateY(0px);
  box-shadow: 0 2px 4px rgba(0,0,0,0.1);
  will-change: transform, background-color, border-color, box-shadow;
  
  ${props => props.selected ? `
    background: linear-gradient(135deg, #1976d2 0%, #4bb6e6 100%);
    color: white;
    border-color: #1976d2;
    transform: translateY(-1px);
    box-shadow: 0 4px 12px rgba(25, 118, 210, 0.3);
    
    &:hover {
      background: linear-gradient(135deg, #1565c0 0%, #42a5f5 100%);
      border-color: #1565c0;
    }
  ` : `
    background: white;
    color: #666;
    
    &:hover {
      background: #f5f5f5;
      border-color: #1976d2;
      color: #1976d2;
    }
  `}
  
  /* 确保所有子元素都不会干扰鼠标事件 */
  & > * {
    pointer-events: none !important;
    user-select: none;
  }
`;



const FilterActions = styled.div`
  display: flex;
  gap: 8px;
  margin-top: 12px;
`;

const FilterButton = styled.button`
  padding: 6px 12px;
  border: 1px solid #e0e0e0;
  border-radius: 6px;
  font-size: 12px;
  font-weight: 500;
  cursor: pointer;
  transition: none;
  display: inline-flex;
  align-items: center;
  outline: none;
  will-change: background-color, border-color, color;
  
  ${props => props.primary ? `
    background: #1976d2;
    color: white;
    border-color: #1976d2;
    
    &:hover {
      background: #1565c0;
      border-color: #1565c0;
    }
  ` : `
    background: white;
    color: #666;
    
    &:hover {
      background: #f5f5f5;
      border-color: #1976d2;
      color: #1976d2;
    }
  `}
  
  /* 确保内部图标不会干扰鼠标事件 */
  & > * {
    pointer-events: none !important;
    user-select: none;
  }
  
  &:focus {
    outline: none !important;
    box-shadow: none !important;
  }
  
  &:active {
    outline: none !important;
  }
`;

const FilterSummary = styled.div`
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
  font-size: 14px;
  color: #666;
`;

// 搜索输入框样式
const SearchInputContainer = styled.div`
  position: relative;
  width: 100%;
`;

const SearchInput = styled.input`
  width: 100%;
  padding: 8px 12px 8px 36px;
  border: 1px solid #e0e0e0;
  border-radius: 8px;
  font-size: 14px;
  color: #333;
  background: white;
  outline: none;
  transition: all 0.3s ease;
  
  &:focus {
    border-color: #1976d2;
    box-shadow: 0 0 0 2px rgba(25, 118, 210, 0.1);
  }
  
  &::placeholder {
    color: #999;
  }
`;

const SearchIcon = styled.div`
  position: absolute;
  left: 12px;
  top: 50%;
  transform: translateY(-50%);
  color: #999;
  pointer-events: none;
`;

// 保留原有 EntityCard 作为向后兼容（如果需要）
const EntityCard = styled.div`
  background: #eaf6ff;
  border-radius: 18px;
  box-shadow: 0 2px 12px #e3eafe;
  padding: 0;
  text-align: center;
  border-left: 5px solid #4bb6e6;
  transition: box-shadow 0.25s, transform 0.25s, background 0.25s;
  position: relative;
  min-width: 0;
  flex: 1 1 calc(16.66% - 20px);
  max-width: calc(16.66% - 20px);
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  margin-bottom: 0;
  justify-content: center;
  align-items: center;
  height: 72px;
  cursor: pointer;
  &:hover {
    box-shadow: 0 8px 24px #4bb6e644, 0 2px 12px #e3eafe;
    transform: translateY(-6px) scale(1.03);
    z-index: 2;
    background: #4bb6e6;
  }
  &:hover .entity-title {
    color: #fff !important;
  }
`;

const EntityTypeTag = styled.div`
  position: absolute;
  left: 50%;
  bottom: 10px;
  transform: translateX(-50%);
  background: #e0f7fa;
  color: #1976d2;
  border-radius: 8px;
  padding: 2px 14px;
  font-size: 12px;
  font-weight: 600;
  box-shadow: 0 1px 4px #e3eafe44;
  min-width: 48px;
  text-align: center;
  letter-spacing: 1px;
  transition: background 0.2s, color 0.2s;
  pointer-events: none;
`;

const EntityTitle = styled.div`
  font-size: 16px;
  font-weight: 700;
  color: #4bb6e6;
  margin-bottom: 0;
  line-height: 1.3;
  max-height: 2.6em;
  overflow: hidden;
  text-overflow: ellipsis;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  word-break: break-all;
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
`;

const CustomTooltip = styled.div`
  position: absolute;
  background: #fff;
  color: #333;
  border-radius: 10px;
  box-shadow: 0 4px 16px #bfaaff33;
  padding: 18px 22px;
  font-size: 14px;
  min-width: 120px;
  max-width: 400px;
  max-height: 400px;
  z-index: 10;
  white-space: pre-line;
  opacity: 0;
  transition: opacity 0.18s;
  overflow: auto;
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  justify-content: flex-start;
  text-align: left;
  word-break: break-word;
  width: max-content;
  pointer-events: auto;
`;

const TooltipType = styled.div`
  color: #1976d2;
  font-weight: 700;
  font-size: 15px;
  margin-bottom: 8px;
  word-break: break-all;
  text-align: center;
`;

const TooltipDesc = styled.div`
  color: #444;
  font-size: 13px;
  word-break: break-word;
  text-align: left;
  width: 100%;
`;

const ExportButton = styled(Button)`
  background: #4bb6e6;
  border: none;
  color: #fff;
  font-weight: 600;
  border-radius: 8px;
  padding: 8px 18px;
  display: flex;
  align-items: center;
  gap: 6px;
  box-shadow: 0 2px 8px #e3eafe44;
  &:hover {
    background: #1976d2 !important;
    color: #fff !important;
  }
`;

const ButtonGroup = styled.div`
  position: absolute;
  left: -70px;
  bottom: 32px;
  z-index: 10;
  display: flex;
  flex-direction: column;
  gap: 12px;
`;

const ActionButton = styled.button.withConfig({
  shouldForwardProp: (prop) => prop !== 'theme'
})`
  background: ${props => props.theme === 'purple' ? '#8445c8' : '#4bb6e6'};
  color: #fff;
  border: none;
  border-radius: 50%;
  width: 48px;
  height: 48px;
  font-size: 18px;
  cursor: pointer;
  box-shadow: ${props => props.theme === 'purple' 
    ? '0 2px 8px rgba(132, 69, 200, 0.3)' 
    : '0 2px 8px rgba(75, 182, 230, 0.3)'};
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.3s ease;
  
  &:hover {
    background: ${props => props.theme === 'purple' ? '#6c4bb6' : '#1976d2'};
    transform: translateY(-2px) scale(1.1);
    box-shadow: ${props => props.theme === 'purple' 
      ? '0 6px 16px rgba(132, 69, 200, 0.4)' 
      : '0 6px 16px rgba(25, 118, 210, 0.4)'};
  }
  
  &:active {
    transform: translateY(0) scale(1.05);
  }
`;

// LoadingMask 组件
const LoadingMask = ({ visible }) => {
  const [progress, setProgress] = useState(0);

  useEffect(() => {
    if (!visible) {
      setProgress(0);
      return;
    }
    let p = 0;
    const timer = setInterval(() => {
      p += 5;
      if (p >= 100) {
        p = 100;
        clearInterval(timer);
      }
      setProgress(p);
    }, 40); // 2秒内到100%
    return () => clearInterval(timer);
  }, [visible]);

  return visible ? (
    <div style={{
      position: 'fixed', left: 0, top: 0, right: 0, bottom: 0, zIndex: 2000,
      background: 'rgba(255,255,255,0.75)', display: 'flex', alignItems: 'center', justifyContent: 'center',
      transition: 'opacity 0.3s'
    }}>
      <img
        src='/cunchuloading.png'
        alt='loading'
        style={{
          width: 400,
          height: 400,
          filter: `grayscale(${100 - progress}%)`,
          transition: 'filter 0.3s'
        }}
      />
    </div>
  ) : null;
};

// 修改ButtonGroup为fixed定位，且仅在modalReport弹层打开时显示
const FixedButtonGroup = styled.div`
  position: fixed;
  left: 30px;
  bottom: 30px;
  z-index: 2100;
  display: flex;
  flex-direction: column;
  gap: 12px;
`;

// 弹层内侧左侧按钮组，absolute定位
const ModalSideButtonGroup = styled.div`
  position: absolute;
  left: -70px;
  bottom: 32px;
  display: flex;
  flex-direction: column;
  gap: 12px;
  z-index: 10;
`;

const Card = styled.div`
  background: #fff;
  border-radius: 8px;
  box-shadow: 0 8px 32px rgba(142, 111, 215, 0.18), 0 2px 8px rgba(25, 118, 210, 0.10);
  width: 1200px;
  margin: 0 auto;
  padding: 20px;
  display: flex;
  flex-direction: column;
  align-items: center;
  flex: 1;
`;

const Title = styled.h2`
  color: #000;
  font-size: 32px;
  font-family: 'Microsoft YaHei', '微软雅黑', 'Segoe UI', 'PingFang SC', 'Hiragino Sans GB', Arial, sans-serif;
  font-weight: bold;
  margin-bottom: 32px;
  letter-spacing: 1px;
  text-align: center;
  width: 920px;
  display: flex;
  align-items: center;
  justify-content: center;
  &::before, &::after {
    content: '';
    flex: 1;
    height: 2px;
    background: #e3eafe;
    margin: 0 1px;
    border-radius: 2px;
  }
`;

const ContentBox = styled.div`
  width: 920px;
  margin: 0 auto;
  background: #fff;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
`;

// 项目信息展示区域
const ProjectInfoBox = styled.div`
  width: 100%;
  background: #f8fafd;
  border: 1px solid #e3e6f0;
  border-radius: 6px;
  padding: 16px 20px;
  margin: 8px 0 10px 0;
  display: flex;
  justify-content: space-between;
  align-items: center;
`;

const ProjectInfoLeft = styled.div`
  display: flex;
  align-items: center;
  gap: 24px;
`;

const ProjectInfoRight = styled.div`
  display: flex;
  align-items: center;
  gap: 16px;
`;

const ProjectInfoText = styled.div`
  font-size: 16px;
  color: #263159;
  font-weight: 600;
  display: flex;
  align-items: center;
  gap: 8px;
  .project-name {
    color: #8445c8;
    font-weight: 700;
    font-size: 18px;
  }
  .project-path {
    color: #8445c8;
    font-weight: 500;
    font-size: 14px;
  }
`;

const InfoItem = styled.div`
  color: #666;
  font-size: 12px;
  font-weight: 500;
`;

// Tab 容器优化
const StyledTabs = styled(Tabs)`
  width: 100%;
  .ant-tabs-nav {
    margin: 0 0 0 0;
  }
  .ant-tabs-tab {
    font-size: 16px;
    font-weight: 600;
    color: #8c8c8c;
    border-radius: 8px 8px 0 0;
    margin-right: 4px;
    padding: 12px 24px;
    background: #f5f5f5;
    border: 1px solid #e0e0e0;
    border-bottom: none;
    transition: all 0.3s ease;
  }
  .ant-tabs-tab-active {
    color: #8445c8 !important;
    background: #fff !important;
    border-color: #bfaaff !important;
    box-shadow: 0 -2px 8px rgba(132, 69, 200, 0.1);
  }
  .ant-tabs-tab:hover {
    color: #8445c8;
    background: #faf8ff;
    border-color: #bfaaff;
  }
  .ant-tabs-content-holder {
    border-top: 1px solid #bfaaff;
    border-left: none;
    border-right: none;
    border-bottom: none;
    border-radius: 0;
    background: #fff;
    box-shadow: none;
  }
  .ant-tabs-tabpane {
    padding: 2px;
    min-height: 500px;
  }
`;

// 报告容器优化
const ReportContainer = styled.div`
  display: flex;
  min-height: 500px;
  background: #fff;
  border-radius: 8px;
  overflow: hidden;
  width: 100%;
  padding: 0 0 0 0;
`;

const SubTabSidebar = styled.div`
  width: 180px;
  background: linear-gradient(135deg, #f8fafd 0%, #ffffff 100%);
  display: flex;
  flex-direction: column;
  align-items: stretch;
  padding: 16px 10px;
  border-right: 1.5px solid #e3e6f0;
  box-shadow: 2px 0 12px rgba(132, 69, 200, 0.08);
`;

const SubTabItem = styled.div.withConfig({
  shouldForwardProp: (prop) => !['active', 'color', 'activeGradient', 'activeShadow', 'inactiveBackground', 'inactiveBorder', 'inactiveShadow', 'hoverGradient', 'hoverShadow', 'hoverColor'].includes(prop)
})`
  cursor: pointer;
  font-weight: 700;
  font-size: 16px;
  color: ${props => props.active ? '#fff' : props.color};
  background: ${props => props.active ? props.activeGradient : props.inactiveBackground};
  border-radius: 12px;
  margin-bottom: 16px;
  padding: 20px 24px;
  text-align: center;
  box-shadow: ${props => props.active ? props.activeShadow : props.inactiveShadow};
  border: ${props => props.active ? 'none' : props.inactiveBorder};
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  position: relative;
  overflow: hidden;
  
  &::before {
    content: '';
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    background: ${props => props.hoverGradient};
    opacity: 0;
    transition: opacity 0.3s ease;
    z-index: 1;
  }
  
  &:hover::before {
    opacity: ${props => props.active ? 0 : 1};
  }
  
  &:hover {
    transform: ${props => props.active ? 'none' : 'translateY(-2px)'};
    box-shadow: ${props => props.active ? props.activeShadow : props.hoverShadow};
    color: ${props => props.active ? '#fff' : props.hoverColor};
  }
  
  & > span {
    position: relative;
    z-index: 2;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
  }
  
  &:last-child {
    margin-bottom: 0;
  }
`;

const ReportContent = styled.div`
  flex: 1;
  background: #fff;
  padding: 5px;
  overflow-y: auto;
`;

// 查询容器优化
const QueryContainer = styled.div`
  display: flex;
  flex-direction: column;
  align-items: center;
  width: 100%;
  max-width: 900px;
  margin: 0 auto;
`;

const QueryHistory = styled.div`
  width: 100%;
  height: 450px;
  overflow-y: auto;
  background: #fff;
  border-radius: 2px;
  box-shadow: 0 4px 16px rgba(132, 69, 200, 0.1);
  padding: 32px;
  margin-bottom: 4px;
  border: 1px solid #e3eafe;
  &::-webkit-scrollbar {
    width: 8px;
  }
  &::-webkit-scrollbar-track {
    background: #f0f6ff;
    border-radius: 4px;
  }
  &::-webkit-scrollbar-thumb {
    background: #bfaaff;
    border-radius: 4px;
  }
`;

const QueryInputBox = styled.div`
  width: 100%;
  border-radius: 12px;
  box-shadow: 0 4px 24px rgba(132, 69, 200, 0.15);
  background: #f8fafd;
  border: 1.5px solid #e3eafe;
  padding: 24px;
`;

const QueryInputGroup = styled.div`
  display: flex;
  align-items: center;
  width: 100%;
  gap: 0;
`;

const StyledInput = styled(Input)`
  flex: 1;
  height: 44px;
  background: #fff;
  border: 1.5px solid #bfaaff;
  border-radius: 8px 0 0 8px;
  font-size: 14px;
  &:focus, &:hover {
    border-color: #8445c8;
    box-shadow: 0 0 0 2px rgba(132, 69, 200, 0.1);
  }
`;

const StyledSelect = styled(Select)`
  width: 130px;
  height: 44px;
  .ant-select-selector {
    height: 44px !important;
    background: #fff !important;
    border: 1.5px solid #bfaaff !important;
    border-left: none !important;
    border-radius: 0 !important;
    font-size: 15px;
  }
  &:hover .ant-select-selector, &.ant-select-focused .ant-select-selector {
    border-color: #8445c8 !important;
    box-shadow: 0 0 0 2px rgba(132, 69, 200, 0.1) !important;
  }
`;

const QueryButton = styled(Button)`
  height: 44px;
  border-radius: 0 8px 8px 0;
  font-size: 16px;
  min-width: 80px;
  background: #8445c8;
  border: none;
  color: #fff;
  font-weight: bold;
  &:hover, &:focus {
    background: #6d2fa7 !important;
    color: #fff !important;
  }
  &:disabled {
    background: #e3eafe !important;
    color: #bfaaff !important;
  }
`;

// 图谱容器优化
const GraphContainer = styled.div`
  width: 100%;
  display: flex;
  flex-direction: column;
  gap: 24px;
`;

const GraphControlPanel = styled.div`
  background: #f8fafd;
  border: 1px solid #e3e6f0;
  border-radius: 8px;
  padding: 20px;
`;

const GraphContent = styled.div`
  background: #fff;
  border: 1px solid #e3e6f0;
  border-radius: 8px;
  min-height: 600px;
  overflow: hidden;
`;

// 实体筛选函数 - 移到组件外部
const filterEntities = (entities, selectedTypes, searchKeyword) => {
  return entities.filter(entity => {
    // 类型筛选
    const typeMatches = selectedTypes.length === 0 || selectedTypes.includes(entity.type || '未知类型');
    
    // 搜索筛选 - 在标题、类型、描述中搜索关键词
    const searchKeywordLower = searchKeyword.toLowerCase().trim();
    const searchMatches = !searchKeywordLower || 
      (entity.title && entity.title.toLowerCase().includes(searchKeywordLower)) ||
      (entity.type && entity.type.toLowerCase().includes(searchKeywordLower)) ||
      (entity.description && entity.description.toLowerCase().includes(searchKeywordLower));
    
    return typeMatches && searchMatches;
  });
};

// 实体筛选器组件 - 移到组件外部，避免重新渲染问题
const EntityFilter = React.memo(({ 
  selectedEntityTypes, 
  availableEntityTypes, 
  allEntityReports,
  searchKeyword,
  onTypeChange,
  onSearchChange,
  onReset
}) => {
  
  const handleTypeClick = React.useCallback((type) => {
    const newSelectedTypes = selectedEntityTypes.includes(type)
      ? selectedEntityTypes.filter(t => t !== type)
      : [...selectedEntityTypes, type];
    onTypeChange(newSelectedTypes);
  }, [selectedEntityTypes, onTypeChange]);

  const handleSelectAll = React.useCallback(() => {
    if (selectedEntityTypes.length === availableEntityTypes.length) {
      onTypeChange([]); // 全部取消选择
    } else {
      onTypeChange([...availableEntityTypes]); // 全部选择
    }
  }, [selectedEntityTypes.length, availableEntityTypes, onTypeChange]);

  const getTypeCount = React.useCallback((type) => {
    return allEntityReports.filter(entity => (entity.type || '未知类型') === type).length;
  }, [allEntityReports]);

  const filteredCount = React.useMemo(() => {
    return filterEntities(allEntityReports, selectedEntityTypes, searchKeyword).length;
  }, [allEntityReports, selectedEntityTypes, searchKeyword]);

  return (
    <EntityFilterContainer>
      <FilterSummary>
        <div>
          <FilterOutlined style={{ marginRight: '6px', color: '#1976d2' }} />
          筛选实体 ({filteredCount} / {allEntityReports.length})
        </div>
        <FilterActions>
          <FilterButton onClick={handleSelectAll}>
            <CheckOutlined style={{ marginRight: '4px' }} />
            {selectedEntityTypes.length === availableEntityTypes.length ? '取消全选' : '全选'}
          </FilterButton>
          <FilterButton onClick={onReset}>
            <ClearOutlined style={{ marginRight: '4px' }} />
            清除筛选
          </FilterButton>
        </FilterActions>
      </FilterSummary>
      
      <FilterRow>
        <FilterGroup>
          <FilterLabel>
            <TeamOutlined style={{ color: '#1976d2' }} />
            实体类型
          </FilterLabel>
          <TypeTagsContainer>
            {availableEntityTypes.map(type => (
              <TypeTag
                key={type}
                selected={selectedEntityTypes.includes(type)}
                onClick={() => handleTypeClick(type)}
                title={`点击切换选择状态，共 ${getTypeCount(type)} 个实体`}
              >
                {type}
                <span style={{ 
                  background: selectedEntityTypes.includes(type) ? 'rgba(255,255,255,0.3)' : 'rgba(25,118,210,0.1)',
                  color: selectedEntityTypes.includes(type) ? 'white' : '#1976d2',
                  padding: '2px 6px',
                  borderRadius: '8px',
                  fontSize: '10px',
                  marginLeft: '4px',
                  pointerEvents: 'none',
                  userSelect: 'none',
                  display: 'inline-block'
                }}>
                  {getTypeCount(type)}
                </span>
              </TypeTag>
            ))}
          </TypeTagsContainer>
          
          <div style={{ marginTop: '16px' }}>
            <SearchInputContainer>
              <SearchIcon>
                <SearchOutlined />
              </SearchIcon>
              <SearchInput
                type="text"
                placeholder="搜索实体标题、类型或描述..."
                value={searchKeyword}
                onChange={(e) => onSearchChange(e.target.value)}
              />
            </SearchInputContainer>
          </div>
        </FilterGroup>
      </FilterRow>
    </EntityFilterContainer>
  );
});

// 图谱节点筛选器组件
const NodeFilter = React.memo(({ 
  selectedNodeTypes, 
  availableNodeTypes, 
  searchKeyword,
  onTypeChange,
  onSearchChange,
  onReset
}) => {
  
  const handleTypeClick = React.useCallback((type) => {
    const newSelectedTypes = selectedNodeTypes.includes(type)
      ? selectedNodeTypes.filter(t => t !== type)
      : [...selectedNodeTypes, type];
    onTypeChange(newSelectedTypes);
  }, [selectedNodeTypes, onTypeChange]);

  const handleSelectAll = React.useCallback(() => {
    if (selectedNodeTypes.length === availableNodeTypes.length) {
      onTypeChange([]); // 全部取消选择
    } else {
      onTypeChange([...availableNodeTypes]); // 全部选择
    }
  }, [selectedNodeTypes.length, availableNodeTypes, onTypeChange]);

  const filteredTypesText = selectedNodeTypes.length === 0 
    ? '显示所有类型' 
    : `已选择 ${selectedNodeTypes.length} 个类型`;

  return (
    <EntityFilterContainer>
      <FilterSummary>
        <div>
          <NodeIndexOutlined style={{ marginRight: '6px', color: '#52c41a' }} />
          节点类别筛选 ({filteredTypesText})
        </div>
        <FilterActions>
          <FilterButton onClick={handleSelectAll}>
            <CheckOutlined style={{ marginRight: '4px' }} />
            {selectedNodeTypes.length === availableNodeTypes.length ? '取消全选' : '全选'}
          </FilterButton>
          <FilterButton onClick={onReset}>
            <ClearOutlined style={{ marginRight: '4px' }} />
            清除筛选
          </FilterButton>
        </FilterActions>
      </FilterSummary>
      
      <FilterRow>
        <FilterGroup>
          <FilterLabel>
            <NodeIndexOutlined style={{ color: '#52c41a' }} />
            节点类型
          </FilterLabel>
          <TypeTagsContainer>
            {availableNodeTypes.map(type => (
              <TypeTag
                key={type}
                selected={selectedNodeTypes.includes(type)}
                onClick={() => handleTypeClick(type)}
                title={`点击切换选择状态`}
                style={{
                  background: selectedNodeTypes.includes(type) 
                    ? 'linear-gradient(135deg, #52c41a 0%, #73d13d 100%)' 
                    : 'white',
                  color: selectedNodeTypes.includes(type) ? 'white' : '#52c41a',
                  borderColor: selectedNodeTypes.includes(type) ? '#52c41a' : '#e0e0e0'
                }}
              >
                {type}
              </TypeTag>
            ))}
          </TypeTagsContainer>
          
          <div style={{ marginTop: '16px' }}>
            <SearchInputContainer>
              <SearchIcon>
                <SearchOutlined />
              </SearchIcon>
              <SearchInput
                type="text"
                placeholder="搜索节点类型..."
                value={searchKeyword}
                onChange={(e) => onSearchChange(e.target.value)}
              />
            </SearchInputContainer>
          </div>
        </FilterGroup>
      </FilterRow>
    </EntityFilterContainer>
  );
});

const ResultStep = ({ onPrev }) => {
  const [storageName, setStorageName] = useState(window.sessionStorage.getItem('currentStorageName'));
  const jsonUrl = storageName
    ? `/projects/graph-graph-json?projectName=${encodeURIComponent(storageName)}`
    : '';

  // 健壮性校验函数
  const checkStorageName = () => {
    if (!storageName) {
      message.error('未检测到项目名称，请重新进入项目流程。');
      return false;
    }
    return true;
  };

  // 项目信息状态管理
  const [info, setInfo] = useState(null);
  const [resultInfo, setResultInfo] = useState({});
  const [basicInfo, setBasicInfo] = useState({});

  // 图谱相关状态
  const [iterations, setIterations] = useState(10000);
  const [scalingRatio, setScalingRatio] = useState(100);
  const [weightThreshold, setWeightThreshold] = useState(0);
  const [minWeight, setMinWeight] = useState(0);
  const [maxWeight, setMaxWeight] = useState(100);
  const [weightRangeReady, setWeightRangeReady] = useState(false);
  const [activeTab, setActiveTab] = useState('report');
  const [graphmlExists, setGraphmlExists] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const graphContainerRef = React.useRef(null);
  const reportContainerRef = React.useRef(null);
  const queryHistoryRef = React.useRef(null);
  const [graphLoaded, setGraphLoaded] = useState(false);
  const [queryInput, setQueryInput] = useState('');
  const [queryMode, setQueryMode] = useState('local');
  const [queryLoading, setQueryLoading] = useState(false);
  const [queryRecords, setQueryRecords] = useState([]);
  const [streamingMode, setStreamingMode] = useState(true); // 默认启用流式模式
  const [currentStreamingAnswer, setCurrentStreamingAnswer] = useState(''); // 当前流式回答

  // 报告相关状态
  const [activeSubReportTab, setActiveSubReportTab] = useState('global');
  const [communityReports, setCommunityReports] = useState([]);
  const [communityLoading, setCommunityLoading] = useState(false);
  const [communityError, setCommunityError] = useState(null);
  const [communityPage, setCommunityPage] = useState(1);
  const pageSize = 10;
  const [modalReport, setModalReport] = useState(null);
  const [modalChildrenTree, setModalChildrenTree] = useState([]);
  const [modalLoading, setModalLoading] = useState(false);

  // 实体报告相关
  const [entityReports, setEntityReports] = useState([]);
  const [entityLoading, setEntityLoading] = useState(false);
  const [entityError, setEntityError] = useState(null);
  const [entityPage, setEntityPage] = useState(1);
  const [entityTotal, setEntityTotal] = useState(0);
  const [hoveredEntityId, setHoveredEntityId] = useState(null);
  const [tooltipDirection, setTooltipDirection] = useState('right'); // 'right' | 'left' | 'top' | 'bottom'
  const [tooltipHover, setTooltipHover] = useState(false);
  
  // 实体筛选相关
  const [allEntityReports, setAllEntityReports] = useState([]); // 存储所有实体数据
  const [selectedEntityTypes, setSelectedEntityTypes] = useState([]); // 选中的实体类型
  const [availableEntityTypes, setAvailableEntityTypes] = useState([]); // 可用的实体类型列表
  const [entitySearchKeyword, setEntitySearchKeyword] = useState(''); // 实体搜索关键词
  
  // 图谱节点类别筛选相关
  const [selectedNodeTypes, setSelectedNodeTypes] = useState([]); // 选中的节点类型
  const [availableNodeTypes, setAvailableNodeTypes] = useState([]); // 可用的节点类型列表
  const [nodeSearchKeyword, setNodeSearchKeyword] = useState(''); // 节点搜索关键词

  // 自动滚动到查询历史底部
  const scrollToBottom = useCallback(() => {
    if (queryHistoryRef.current) {
      queryHistoryRef.current.scrollTo({
        top: queryHistoryRef.current.scrollHeight,
        behavior: 'smooth'
      });
    }
  }, []);

  // 监听流式输出内容变化，自动滚动到底部
  useEffect(() => {
    if (currentStreamingAnswer && queryLoading) {
      // 在下一个渲染周期执行滚动，确保DOM已更新
      const timer = setTimeout(() => {
        scrollToBottom();
      }, 100);
      return () => clearTimeout(timer);
    }
  }, [currentStreamingAnswer, queryLoading, scrollToBottom]);

  // 监听查询记录变化，自动滚动到底部
  useEffect(() => {
    if (queryRecords.length > 0) {
      // 延迟滚动，确保DOM已更新
      const timer = setTimeout(() => {
        scrollToBottom();
      }, 200);
      return () => clearTimeout(timer);
    }
  }, [queryRecords.length, scrollToBottom]);

  const cardRefs = useRef({});
  const [entityModal, setEntityModal] = useState(null);
  const [entityRelations, setEntityRelations] = useState([]);
  const [entityRelationsLoading, setEntityRelationsLoading] = useState(false);
  const [showMergeInfo, setShowMergeInfo] = useState(false);
  const [mergeIndicatorData, setMergeIndicatorData] = useState(null);
  const entityModalRef = useRef(null);
  const [loading, setLoading] = useState(false);
  const leftContentRef = useRef(null); // 社区报告弹层左侧内容区ref

  // 报告显示相关状态
  const [reportContent, setReportContent] = useState('');
  const [reportLoading, setReportLoading] = useState(false);
  const [reportError, setReportError] = useState(null);
  const [reportTimestamp, setReportTimestamp] = useState(null);

  // 加载分析报告
  const loadAnalysisReport = useCallback(async () => {
    if (!storageName) {
      return;
    }
    
    setReportLoading(true);
    setReportError(null);
    
    try {
      // 生成报告URL
      const reportUrl = `/api/projects/analysis-report?projectName=${encodeURIComponent(storageName)}`;
      
      // 设置iframe的src
      const container = document.getElementById('analysis-report-container');
      if (container && container.tagName === 'IFRAME') {
        container.src = reportUrl;
      }
    } catch (error) {
      setReportError(error.message || '加载报告失败');
    } finally {
      setReportLoading(false);
    }
  }, [storageName]);

  // 获取项目信息
  const fetchInfo = async () => {
    try {
      const latestInfo = await fetchProjectInfo(storageName);
  
      setInfo(latestInfo);
      
      // 检查数据结构
      if (!latestInfo || !latestInfo.success || !latestInfo.data) {
        setInfo(null);
        return;
      }
      
      // 提取分析结果信息
      const extractedResultInfo = extractResultInfo(latestInfo.data);
      setResultInfo(extractedResultInfo);
      
      // 提取基本信息
      const extractedBasicInfo = extractBasicInfo(latestInfo.data);
      setBasicInfo(extractedBasicInfo);
    } catch (e) {
      console.error('获取项目信息失败:', e);
      setInfo(null);
    }
  };

  // 注释：移除统计数据初始化逻辑
  // 统计数据现在完全来源于 info.json 中的 reportStats 和 graphStats
  // 前端不再主动获取和计算统计数据

  // 初始化时获取项目信息
  useEffect(() => {
    if (storageName) {
      fetchInfo();
    }
  }, [storageName]);

  // 移除不必要的状态更新逻辑
  // 所有数据（包括路径信息）都应该由后端完成，前端只负责显示

  // 预加载一次数据，获取权重区间，并设置智能默认值
  useEffect(() => {
    if (!checkStorageName()) return;
    axios.get('/projects/graph-graph-json', { params: { projectName: storageName } })
      .then(res => {
        const graphData = res.data;
        
        // 收集所有有权重的节点
        const nodesWithWeight = graphData.nodes
          .filter(node => typeof node.weight === 'number')
          .sort((a, b) => b.weight - a.weight); // 按权重降序排列
        
        // 收集所有节点类别
        const nodeTypes = [...new Set(graphData.nodes
          .map(node => node.type || node.entity_type || '未知类型')
          .filter(type => type && type.trim())
        )];
        const sortedNodeTypes = nodeTypes.sort((a, b) => {
          // 将'未知类型'排在最后
          if (a === '未知类型') return 1;
          if (b === '未知类型') return -1;
          return a.localeCompare(b);
        });
        setAvailableNodeTypes(sortedNodeTypes);
        
        if (nodesWithWeight.length === 0) {
          // 如果没有权重数据，使用默认值
          setMinWeight(0);
          setMaxWeight(100);
          setWeightThreshold(0);
        } else {
          const minW = nodesWithWeight[nodesWithWeight.length - 1].weight;
          const maxW = nodesWithWeight[0].weight;
          
          // 智能设置默认权重过滤值：取前50个节点中的最小权重
          let defaultThreshold = minW;
          if (nodesWithWeight.length > 50) {
            defaultThreshold = nodesWithWeight[49].weight; // 第50个节点的权重
          }
          
          setMinWeight(minW);
          setMaxWeight(maxW);
          setWeightThreshold(defaultThreshold);
        }
        
        setWeightRangeReady(true);
      })
      .catch(err => {
        console.error('获取图谱数据失败:', err);
        // 出错时使用默认值
        setMinWeight(0);
        setMaxWeight(100);
        setWeightThreshold(0);
        setWeightRangeReady(true);
      });
  }, [storageName]);

  // 检查graphml文件是否存在
  useEffect(() => {
    if (activeTab === 'graph') {
      if (!checkStorageName()) return;
      axios.get(`/projects/download-graphml?projectName=${storageName}`)
        .then(res => {
          if (res.status === 200) setGraphmlExists(true);
          else setGraphmlExists(false);
        })
        .catch(() => setGraphmlExists(false));
    }
  }, [activeTab, storageName]);

  useEffect(() => {
    if (activeTab === 'report' && activeSubReportTab === 'community') {
      if (!checkStorageName()) return;
      setCommunityLoading(true);
      axios.get('/projects/community-reports-tree', { params: { projectName: storageName } })
        .then(res => {
          if (res.data.success) {
            setCommunityReports(res.data.data || []);
          } else {
            setCommunityError(res.data.msg || '获取社区报告树失败');
          }
        })
        .catch(() => setCommunityError('网络或服务器错误'))
        .finally(() => setCommunityLoading(false));
    }
  }, [activeTab, activeSubReportTab, storageName]);

  // 当选择全局报告时自动加载
  useEffect(() => {
    if (activeTab === 'report' && activeSubReportTab === 'global') {
      if (!checkStorageName()) return;
      // 延迟一点加载，确保组件完全渲染
      setTimeout(() => {
        loadAnalysisReport();
      }, 100);
    }
  }, [activeTab, activeSubReportTab, storageName]);

  useEffect(() => {
    if (activeTab === 'report' && activeSubReportTab === 'entity') {
      if (!checkStorageName()) return;
      setEntityPage(1);
      setEntityLoading(true);
      setEntityError(null);
      // 获取所有实体数据（使用pageSize: -1来获取所有数据）
      axios.get('/projects/entity-reports', { params: { projectName: storageName, page: 1, pageSize: -1 } })
        .then(res => {
          if (res.data.success) {
            const allEntities = res.data.data || [];
            setAllEntityReports(allEntities);
            
            // 提取可用的实体类型
            const types = [...new Set(allEntities.map(entity => entity.type || '未知类型'))];
            const sortedTypes = types.sort((a, b) => {
              // 将'未知类型'排在最后
              if (a === '未知类型') return 1;
              if (b === '未知类型') return -1;
              return a.localeCompare(b);
            });
            setAvailableEntityTypes(sortedTypes);
            
            // 默认不选择任何筛选条件，显示所有实体的第一页
            const pagedEntities = allEntities.slice(0, ENTITY_PAGE_SIZE);
            setEntityReports(pagedEntities);
            setEntityTotal(allEntities.length);
          } else {
            setEntityError(res.data.msg || '获取实体报告失败');
          }
        })
        .catch(() => setEntityError('网络或服务器错误'))
        .finally(() => setEntityLoading(false));
    }
  }, [activeTab, activeSubReportTab, storageName]);




  // 监听筛选条件变化，更新显示的实体列表
  useEffect(() => {
    if (allEntityReports.length > 0) {
      // 根据类型和搜索关键词筛选
      const filteredEntities = filterEntities(allEntityReports, selectedEntityTypes, entitySearchKeyword);
      
      // 分页处理
      const startIndex = (entityPage - 1) * ENTITY_PAGE_SIZE;
      const endIndex = startIndex + ENTITY_PAGE_SIZE;
      const pagedEntities = filteredEntities.slice(startIndex, endIndex);
      
      setEntityReports(pagedEntities);
      setEntityTotal(filteredEntities.length);
      
      // 如果当前页没有数据且不是第一页，自动跳转到第一页
      if (pagedEntities.length === 0 && entityPage > 1 && filteredEntities.length > 0) {
        setEntityPage(1);
      }
    }
  }, [selectedEntityTypes, entitySearchKeyword, entityPage, allEntityReports]);

  const handleLayout = (graph, layoutParams) => {
    // 使用 forceAtlas2 的同步版本，执行固定次数的迭代后停止
    const iterCount = layoutParams?.iterations || iterations;
    const scaling = layoutParams?.scalingRatio || scalingRatio;
    if (graph.order === 0) {
      return;
    }
    
    // 记录布局前的第一个节点位置
    const firstNode = graph.nodes()[0];
    const positionBefore = graph.getNodeAttributes(firstNode);
    
    // 先给节点添加一些随机扰动，让算法有空间优化
    graph.forEachNode((nodeId) => {
      const attrs = graph.getNodeAttributes(nodeId);
      graph.setNodeAttribute(nodeId, 'x', attrs.x + (Math.random() - 0.5) * scaling * 0.1);
      graph.setNodeAttribute(nodeId, 'y', attrs.y + (Math.random() - 0.5) * scaling * 0.1);
    });
    
    // 直接调用同步布局函数，指定迭代次数
    forceAtlas2(graph, {
      iterations: Math.max(iterCount / 10, 1000), // 使用更少的迭代次数，避免过度计算
      settings: {
        scalingRatio: scaling,
        dissuadeHubs: true,
        linLogMode: true,
        preventOverlap: true,
        gravity: 1,
        strongGravityMode: false,
        edgeWeightInfluence: 1
      }
    });
    
    // 记录布局后的第一个节点位置
    const positionAfter = graph.getNodeAttributes(firstNode);
    console.log('Position after layout:', firstNode, positionAfter);
    console.log('Position changed:', 
      positionBefore.x !== positionAfter.x || positionBefore.y !== positionAfter.y
    );
  };

  // 获取当前时间字符串
  const getTimeStr = () => {
    const d = new Date();
    return `${d.getFullYear()}${(d.getMonth()+1).toString().padStart(2,'0')}${d.getDate().toString().padStart(2,'0')}_${d.getHours().toString().padStart(2,'0')}${d.getMinutes().toString().padStart(2,'0')}${d.getSeconds().toString().padStart(2,'0')}`;
  };

  // 导出PNG
  const handleExportPNG = (scale=1) => {
    const canvases = document.querySelectorAll('.sigma-container canvas');
    let mainCanvas = null;
    let maxZ = -Infinity;
    canvases.forEach(c => {
      const z = parseInt(c.style.zIndex || '0', 10);
      if (z > maxZ) {
        maxZ = z;
        mainCanvas = c;
      }
    });
    // fallback: 若z-index都为0，取最后一个canvas
    if (!mainCanvas && canvases.length > 0) mainCanvas = canvases[canvases.length-1];
    if (!mainCanvas) return;
    const w = mainCanvas.width, h = mainCanvas.height;
    const exportCanvas = document.createElement('canvas');
    exportCanvas.width = w * scale;
    exportCanvas.height = h * scale;
    const ctx = exportCanvas.getContext('2d');
    ctx.scale(scale, scale);
    ctx.drawImage(mainCanvas, 0, 0);
    const url = exportCanvas.toDataURL('image/png');
    const a = document.createElement('a');
    a.href = url;
    a.download = `${storageName}_${getTimeStr()}${scale>1?'@30':''}.png`;
    a.click();
  };

  // 导出30X
  const handleExport30X = () => {
    handleExportPNG(30);
  };

  // 导出graphml
  const handleDownloadGraphml = async () => {
    setDownloading(true);
    try {
      const url = `/projects/download-graphml?projectName=${storageName}`;
      const res = await axios.get(url, { responseType: 'blob' });
      const blob = new Blob([res.data], { type: 'application/octet-stream' });
      const a = document.createElement('a');
      a.href = window.URL.createObjectURL(blob);
      a.download = `${storageName}_${getTimeStr()}.graphml`;
      a.click();
    } catch (e) {
      // 错误处理
    }
    setDownloading(false);
  };

  // 流式查询处理函数
  const handleStreamingQuery = async () => {
    if (!queryInput.trim()) {
      message.warning('请输入问题');
      return;
    }
    
    setQueryLoading(true);
    setCurrentStreamingAnswer('');
    
    const currentQuestion = queryInput.trim();
    const currentRecordIndex = queryRecords.length;
    
    // 先创建一个查询记录，稍后更新
    const initialRecord = {
      question: currentQuestion,
      answer: '',
      method: queryMode,
      execution_time: '',
      request_id: '',
      timestamp: new Date().toLocaleString(),
      isStreaming: true
    };
    setQueryRecords(prev => [...prev, initialRecord]);
    setQueryInput('');
    
    try {
      // 使用流式查询API，现在可以使用相对路径（单一端口服务）
      const response = await fetch(`/api/projects/query/stream`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        },
        body: JSON.stringify({
          projectName: storageName,
          mode: queryMode,
          query: currentQuestion
        })
      });
      
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }
      
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';
      let streamedAnswer = '';
      let startTime = Date.now();
      
      while (true) {
        const { done, value } = await reader.read();
        
        if (done) break;
        
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop(); // 保留未完成的行
        
        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const data = line.slice(6);
            
            if (data === '[DONE]') {
              // 流式完成
              const endTime = Date.now();
              const executionTime = ((endTime - startTime) / 1000).toFixed(2);
              
              setQueryRecords(prev => prev.map((record, index) => 
                index === currentRecordIndex 
                  ? {
                      ...record,
                      answer: streamedAnswer,
                      execution_time: `${executionTime}秒`,
                      isStreaming: false
                    }
                  : record
              ));
              
              setCurrentStreamingAnswer('');
              // 查询完成后滚动到底部
              setTimeout(() => scrollToBottom(), 100);
              message.success(`流式查询完成 (${executionTime}秒)`);
              return;
              
            } else if (data === '[ERROR]') {
              throw new Error('流式查询遇到错误');
              
            } else if (data && !data.startsWith('🚀') && !data.startsWith('📁') && !data.startsWith('🔍') && !data.startsWith('⚙️') && !data.startsWith('✅') && !data.startsWith('📊') && !data.startsWith('📄') && !data.startsWith('🎉')) {
              // 这是实际的答案内容，更新显示
              streamedAnswer += data + '\n';
              setCurrentStreamingAnswer(streamedAnswer);
              
              // 实时更新查询记录
              setQueryRecords(prev => prev.map((record, index) => 
                index === currentRecordIndex 
                  ? { ...record, answer: streamedAnswer }
                  : record
              ));
              
              // 立即滚动到底部，让用户看到最新内容
              setTimeout(() => scrollToBottom(), 50);
            }
          }
        }
      }
      
    } catch (error) {
      console.error('流式查询失败:', error);
      message.error(`流式查询失败: ${error.message}`);
      
      // 更新失败状态 - 不降级，直接失败
      setQueryRecords(prev => prev.map((record, index) => 
        index === currentRecordIndex 
          ? {
              ...record,
              answer: `流式查询失败: ${error.message}`,
              isStreaming: false
            }
          : record
      ));
      
      // 传统查询完成后也滚动到底部
      setTimeout(() => scrollToBottom(), 100);
      
    } finally {
      setQueryLoading(false);
      setCurrentStreamingAnswer('');
    }
  };

  // 传统查询处理函数
  const handleTraditionalQuery = async () => {
    if (!queryInput.trim()) {
      message.warning('请输入问题');
      return;
    }
    setQueryLoading(true);
    try {
      const res = await axios.post('/projects/query', {
        projectName: storageName,
        mode: queryMode,
        query: queryInput.trim()
        // 注意：传统API不需要streaming参数，始终使用非流式模式
      });
      if (res.data.success) {
        const queryRecord = {
          question: queryInput.trim(),
          answer: res.data.answer,
          method: res.data.method || queryMode,
          execution_time: res.data.execution_time || '',
          request_id: res.data.request_id || '',
          timestamp: new Date().toLocaleString(),
          isStreaming: false
        };
        setQueryRecords(prev => [...prev, queryRecord]);
        setQueryInput('');
        
        // 如果有执行时间信息，显示成功提示
        if (res.data.execution_time) {
          message.success(`查询完成 (${res.data.execution_time})`);
        }
        
        // 传统查询完成后滚动到底部
        setTimeout(() => scrollToBottom(), 100);
      } else {
        message.error(res.data.msg || '查询失败');
      }
    } catch (e) {
      message.error('网络或服务器错误');
    } finally {
      setQueryLoading(false);
    }
  };

  // 主查询处理函数
  const handleQuery = async () => {
    if (streamingMode) {
      await handleStreamingQuery();
    } else {
      await handleTraditionalQuery();
    }
  };

  // 获取children树
  const fetchChildrenTree = async (report) => {
    if (!report) return;
    if (!checkStorageName()) return;
    setModalLoading(true);
    try {
      const res = await axios.get('/projects/community-report-children-tree', {
        params: { projectName: storageName, id: report.human_readable_id }
      });
      if (res.data.success) {
        setModalChildrenTree(res.data.data || []);
      } else {
        setModalChildrenTree([]);
      }
    } catch {
      setModalChildrenTree([]);
    } finally {
      setModalLoading(false);
    }
  };

  // 打开弹层时获取children树
  const handleOpenModal = (report) => {
    setModalReport(report);
    fetchChildrenTree(report);
  };

  // 右侧菜单点击切换内容并请求后端获取报告详情
  const handleMenuSelect = async (node) => {
    if (!checkStorageName()) return;
    setModalLoading(true);
    try {
      const res = await axios.get('/projects/community-report-detail', {
        params: { projectName: storageName, human_readable_id: node.id }
      });
      if (res.data.success && res.data.data) {
        setModalReport(res.data.data);
      }
    } catch {
      // 可选：错误处理
    } finally {
      setModalLoading(false);
    }
  };

  const handleEntityTypeChange = useCallback((types) => {
    setSelectedEntityTypes(types);
    setEntityPage(1); // 重置到第一页
  }, []);

  // 处理搜索关键词变化
  const handleEntitySearchChange = useCallback((keyword) => {
    setEntitySearchKeyword(keyword);
    setEntityPage(1); // 重置到第一页
  }, []);

  const resetEntityFilters = useCallback(() => {
    setSelectedEntityTypes([]);
    setEntitySearchKeyword('');
    setEntityPage(1);
  }, []);

  // 图谱节点类别筛选处理函数
  const handleNodeTypeChange = useCallback((types) => {
    setSelectedNodeTypes(types);
  }, []);

  const handleNodeSearchChange = useCallback((keyword) => {
    setNodeSearchKeyword(keyword);
  }, []);

  const resetNodeFilters = useCallback(() => {
    setSelectedNodeTypes([]);
    setNodeSearchKeyword('');
  }, []);

  // 分页切换
  const handleEntityPageChange = (page) => {
    setEntityPage(page);
  };

  // 打开实体弹层时，获取关系数据和合并信息
  const handleEntityCardClick = async (entity) => {
    if (!checkStorageName()) return;
    setEntityModal(entity);
    setEntityRelations([]);
    setEntityRelationsLoading(true);
    setShowMergeInfo(false);
    setMergeIndicatorData(null);
    
    try {
      // 并发获取关系数据和合并信息
      const [relationResponse, mergeResponse] = await Promise.all([
        axios.get('/projects/entity-relationships', {
          params: { projectName: storageName, title: entity.title }
        }),
        axios.get('/projects/entity-merge-info', {
          params: { projectName: storageName, entityTitle: entity.title }
        })
      ]);
      
      // 处理关系数据
      if (relationResponse.data.success) {
        const sorted = (relationResponse.data.data || []).sort((a, b) => (b.weight || 0) - (a.weight || 0));
        setEntityRelations(sorted);
      } else {
        setEntityRelations([]);
      }
      
      // 处理合并信息
      if (mergeResponse.data.success && mergeResponse.data.data && mergeResponse.data.data.is_merged) {
        setMergeIndicatorData(mergeResponse.data.data);
      }
    } catch (err) {
      console.error('获取实体信息失败：', err);
      setEntityRelations([]);
    } finally {
      setEntityRelationsLoading(false);
    }
  };

  // 社区报告弹层导出图片
  const handleExportCommunity = async () => {
    if (!leftContentRef.current) return;
    setLoading(true);
    try {
      // 获取父级容器
      const modalContent = leftContentRef.current.parentElement; // ModalContent
      const styledModal = modalContent?.parentElement; // StyledModal

      // 保存原始样式
      const original = {
        leftContent: {
          height: leftContentRef.current.style.height,
          maxHeight: leftContentRef.current.style.maxHeight,
          overflowY: leftContentRef.current.style.overflowY,
          background: leftContentRef.current.style.background,
        },
        modalContent: modalContent ? {
          height: modalContent.style.height,
          maxHeight: modalContent.style.maxHeight,
          overflow: modalContent.style.overflow,
        } : {},
        styledModal: styledModal ? {
          height: styledModal.style.height,
          maxHeight: styledModal.style.maxHeight,
          overflow: styledModal.style.overflow,
        } : {},
      };

      // 展开所有相关容器
      leftContentRef.current.style.height = 'auto';
      leftContentRef.current.style.maxHeight = 'none';
      leftContentRef.current.style.overflowY = 'visible';
      leftContentRef.current.style.background = '#fff';
      if (modalContent) {
        modalContent.style.height = 'auto';
        modalContent.style.maxHeight = 'none';
        modalContent.style.overflow = 'visible';
      }
      if (styledModal) {
        styledModal.style.height = 'auto';
        styledModal.style.maxHeight = 'none';
        styledModal.style.overflow = 'visible';
      }

      await new Promise(r => setTimeout(r, 600));

      const canvas = await html2canvas(leftContentRef.current, {
        scale: 2,
        useCORS: true,
        backgroundColor: '#fff',
        logging: false,
        allowTaint: true,
      });

      // 恢复原始样式
      leftContentRef.current.style.height = original.leftContent.height;
      leftContentRef.current.style.maxHeight = original.leftContent.maxHeight;
      leftContentRef.current.style.overflowY = original.leftContent.overflowY;
      leftContentRef.current.style.background = original.leftContent.background;
      if (modalContent) {
        modalContent.style.height = original.modalContent.height;
        modalContent.style.maxHeight = original.modalContent.maxHeight;
        modalContent.style.overflow = original.modalContent.overflow;
      }
      if (styledModal) {
        styledModal.style.height = original.styledModal.height;
        styledModal.style.maxHeight = original.styledModal.maxHeight;
        styledModal.style.overflow = original.styledModal.overflow;
      }

      const image = canvas.toDataURL('image/jpeg', 0.9);
      const link = document.createElement('a');
      link.download = `社区报告-${modalReport.title}.jpg`;
      link.href = image;
      link.click();

      setLoading(false);
      message.success('图片生成成功');
    } catch (error) {
      setLoading(false);
      message.error('导出失败，请重试');
    }
  };

  // 保证handleExport函数存在
  const handleExport = async () => {
    if (!entityModalRef.current) return;
    setLoading(true);
    try {
      // 保存原始样式
      const originalHeight = entityModalRef.current.style.height;
      const originalOverflow = entityModalRef.current.style.overflowY;
      const originalBackground = entityModalRef.current.style.background;

      entityModalRef.current.style.height = 'auto';
      entityModalRef.current.style.overflowY = 'visible';
      entityModalRef.current.style.background = '#fff';

      await new Promise(r => setTimeout(r, 600));

      const canvas = await html2canvas(entityModalRef.current, {
        scale: 2,
        useCORS: true,
        backgroundColor: '#fff',
        logging: false,
        allowTaint: true,
      });

      entityModalRef.current.style.height = originalHeight;
      entityModalRef.current.style.overflowY = originalOverflow;
      entityModalRef.current.style.background = originalBackground;

      const image = canvas.toDataURL('image/jpeg', 0.9);
      const link = document.createElement('a');
      link.download = `实体-${entityModal.title}关系分析.jpg`;
      link.href = image;
      link.click();

      setLoading(false);
      message.success('图片生成成功');
    } catch (error) {
      setLoading(false);
      message.error('导出失败，请重试');
    }
  };

  // 递归生成Excel数据（直接递归 communityReports）
  function generateCommunityExcelData(tree, level = 0, parentId = '') {
    let rows = [];
    if (!Array.isArray(tree)) return rows;
    tree.forEach(node => {
      if (!node) return;
      const nodeLevel = node.level ?? 0;
      const title = node.title ?? '';
      const id = node.id ?? '';
      const summary = node.summary ?? '';
      const content = node.full_content ?? '';
      const rating = node.rating_explanation ?? '';
      const findings = node.findings ?? '';
      const children = node.children || [];
      const indent = '  '.repeat(level);
      rows.push({
        '层级': level,
        '层级显示': indent + (level === 0 ? '●' : '○'),
        'ID': id,
        '标题': indent + title,
        '摘要': summary,
        '内容': content,
        '评分说明': rating,
        '关键发现': findings,
        '父社区ID': parentId
      });
      if (children && children.length > 0) {
        const childRows = generateCommunityExcelData(children, level + 1, id);
        rows = rows.concat(childRows);
      }
    });
    return rows;
  }

  // 导出所有社区报告为Excel
  const handleExportAllCommunityExcel = () => {
    if (!communityReports || communityReports.length === 0) {
      message.warning('没有可导出的社区报告');
      return;
    }

    // 显示数据统计信息
    const stats = {
      '原始数据数量': communityReports.length,
      '原始数据示例': JSON.stringify(communityReports[0], null, 2),
      '原始数据children字段示例': JSON.stringify(communityReports[0].children, null, 2)
    };

    // 生成Excel数据
    const excelData = generateCommunityExcelData(communityReports);
    stats['生成的Excel数据数量'] = excelData.length;

    // 显示统计信息
    message.info(
      <div style={{ maxHeight: '400px', overflow: 'auto' }}>
        <pre>{JSON.stringify(stats, null, 2)}</pre>
      </div>,
      10
    );
    
    // 创建工作簿
    const wb = XLSX.utils.book_new();
    const ws = XLSX.utils.json_to_sheet(excelData);
    
    // 设置列宽
    const colWidths = [
      { wch: 8 },   // 层级
      { wch: 10 },  // 层级显示
      { wch: 36 },  // ID
      { wch: 50 },  // 标题
      { wch: 50 },  // 摘要
      { wch: 100 }, // 内容
      { wch: 50 },  // 评分说明
      { wch: 50 },  // 关键发现
      { wch: 36 },  // 父社区ID
    ];
    ws['!cols'] = colWidths;

    // 添加样式
    const range = XLSX.utils.decode_range(ws['!ref']);
    for (let R = range.s.r; R <= range.e.r; R++) {
      for (let C = range.s.c; C <= range.e.c; C++) {
        const cell_address = { c: C, r: R };
        const cell_ref = XLSX.utils.encode_cell(cell_address);
        if (!ws[cell_ref]) continue;

        // 设置单元格样式
        ws[cell_ref].s = {
          alignment: { vertical: 'top', wrapText: true },
          font: { sz: 11 },
          border: {
            top: { style: 'thin' },
            bottom: { style: 'thin' },
            left: { style: 'thin' },
            right: { style: 'thin' }
          }
        };

        // 为标题列添加粗体
        if (C === 3) { // 标题列
          ws[cell_ref].s.font = { ...ws[cell_ref].s.font, bold: true };
        }
      }
    }
    
    // 添加工作表到工作簿
    XLSX.utils.book_append_sheet(wb, ws, '社区报告');
    
    // 导出Excel文件
    XLSX.writeFile(wb, `社区报告_${getTimeStr()}.xlsx`);
  };

  return (
    <>
    <Card>
      <ContentBox>
        {/* 项目信息显示区域 */}
        <ProjectInfoBox>
          <ProjectInfoLeft>
            <ProjectInfoText>
              <span>项目名称：</span>
              <span className="project-name">
                {basicInfo?.name || <span style={{ color: '#aaa' }}>未获取到</span>}
              </span>
            </ProjectInfoText>
          </ProjectInfoLeft>
          <ProjectInfoRight>
          <InfoItem>
              实体：{resultInfo.graphStats?.entityCount ?? 
                <span style={{ color: '#999', fontStyle: 'italic' }}>待统计</span>
              } {typeof resultInfo.graphStats?.entityCount === 'number' ? '个' : ''}
            </InfoItem>
            <InfoItem>
              关系：{resultInfo.graphStats?.relationCount ?? 
                <span style={{ color: '#999', fontStyle: 'italic' }}>待统计</span>
              } {typeof resultInfo.graphStats?.relationCount === 'number' ? '个' : ''}
            </InfoItem>
            
            <InfoItem>
              实体报告：{resultInfo.reportStats?.entityReports ?? 
                <span style={{ color: '#999', fontStyle: 'italic' }}>待统计</span>
              } {typeof resultInfo.reportStats?.entityReports === 'number' ? '个' : ''}
            </InfoItem>
            <InfoItem>
              社区报告：{resultInfo.reportStats?.communityReports ?? 
                <span style={{ color: '#999', fontStyle: 'italic' }}>待统计</span>
              } {typeof resultInfo.reportStats?.communityReports === 'number' ? '个' : ''} {resultInfo.reportStats?.topLevelCommunities && typeof resultInfo.reportStats.topLevelCommunities === 'number' ? `(顶层:${resultInfo.reportStats.topLevelCommunities}个)` : ''}
            </InfoItem>
          </ProjectInfoRight>
        </ProjectInfoBox>

        <StyledTabs 
          activeKey={activeTab} 
          onChange={setActiveTab}
          items={[
            {
              key: "report",
              label: "分析报告清单", 
              children: (
                <>
            <ReportContainer>
              {/* 左侧子标签栏 */}
              <SubTabSidebar>
                <SubTabItem
                  active={activeSubReportTab === 'global'}
                  color="#52c41a"
                  activeGradient="linear-gradient(135deg, #52c41a 0%, #73d13d 100%)"
                  activeShadow="0 8px 24px rgba(82, 196, 26, 0.3), 0 4px 12px rgba(115, 209, 61, 0.2)"
                  inactiveBackground="#f6ffed"
                  inactiveBorder="1px solid #d9f7be"
                  inactiveShadow="0 2px 8px rgba(82, 196, 26, 0.1)"
                  hoverGradient="linear-gradient(135deg, #f6ffed 0%, #d9f7be 100%)"
                  hoverShadow="0 6px 16px rgba(82, 196, 26, 0.2)"
                  hoverColor="#52c41a"
                  onClick={() => {
                    setActiveSubReportTab('global');
                    // 自动加载报告
                    setTimeout(() => {
                      loadAnalysisReport();
                    }, 100);
                  }}
                >
                  <span>
                    <BarChartOutlined style={{ fontSize: '18px' }} />
                    全局报告
                  </span>
                </SubTabItem>
                <SubTabItem
                  active={activeSubReportTab === 'community'}
                  color="#8445c8"
                  activeGradient="linear-gradient(135deg, #8445c8 0%, #bfaaff 100%)"
                  activeShadow="0 8px 24px rgba(132, 69, 200, 0.3), 0 4px 12px rgba(191, 170, 255, 0.2)"
                  inactiveBackground="#faf8ff"
                  inactiveBorder="1px solid #e3eafe"
                  inactiveShadow="0 2px 8px rgba(132, 69, 200, 0.1)"
                  hoverGradient="linear-gradient(135deg, #f4f0ff 0%, #e3eafe 100%)"
                  hoverShadow="0 6px 16px rgba(132, 69, 200, 0.2)"
                  hoverColor="#8445c8"
                  onClick={() => setActiveSubReportTab('community')}
                >
                  <span>
                    <TeamOutlined style={{ fontSize: '18px' }} />
                    社区报告
                  </span>
                </SubTabItem>
                <SubTabItem
                  active={activeSubReportTab === 'entity'}
                  color="#1976d2"
                  activeGradient="linear-gradient(135deg, #1976d2 0%, #4bb6e6 100%)"
                  activeShadow="0 8px 24px rgba(25, 118, 210, 0.3), 0 4px 12px rgba(75, 182, 230, 0.2)"
                  inactiveBackground="#f0f8ff"
                  inactiveBorder="1px solid #e1f5fe"
                  inactiveShadow="0 2px 8px rgba(25, 118, 210, 0.1)"
                  hoverGradient="linear-gradient(135deg, #e3f2fd 0%, #bbdefb 100%)"
                  hoverShadow="0 6px 16px rgba(25, 118, 210, 0.2)"
                  hoverColor="#1976d2"
                  onClick={() => setActiveSubReportTab('entity')}
                >
                  <span>
                    <UserOutlined style={{ fontSize: '18px' }} />
                    实体报告
                  </span>
                </SubTabItem>
              </SubTabSidebar>
              {/* 右侧内容区 */}
              <ReportContent>
              {activeSubReportTab === 'community' ? (
                <div style={{ padding: '5px' }}>
                  {communityLoading ? (
                            <div style={{ textAlign: 'center', padding: '60px 0' }}>
                              <Spin />
                              <div style={{ marginTop: '12px', color: '#666', fontSize: '14px' }}>加载社区报告...</div>
                            </div>
                  ) : communityError ? (
                    <Alert type="error" message={communityError} showIcon />
                  ) : (
                    <>
                      <div style={{ marginBottom: '16px' }}>
                        {communityReports.length === 0 ? (
                          <div style={{ color: '#bbb', fontSize: 17, textAlign: 'center', margin: 60 }}>暂无社区报告</div>
                        ) : communityReports.slice((communityPage-1)*pageSize, communityPage*pageSize).map(report => (
                          <CommunityRowItem key={report.id} onClick={() => handleOpenModal(report)}>
                            <RowHeader>
                              <RowTitle className="row-title">{report.title}</RowTitle>
                              <RowMeta className="row-meta">
                                {report.period && <span>{report.period}</span>}
                                <span>评分: {report.rank}<StarRating className="star-rating">🌟</StarRating></span>
                              </RowMeta>
                            </RowHeader>
                            <RowSummary className="row-summary">
                              {report.summary || report.rating_explanation || '暂无摘要信息'}
                            </RowSummary>
                          </CommunityRowItem>
                        ))}
                      </div>
                      {communityReports.length > pageSize && (
                        <div style={{ marginTop: 24, textAlign: 'center', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                          <Pagination
                            current={communityPage}
                            pageSize={pageSize}
                            total={communityReports.length}
                            onChange={setCommunityPage}
                            showSizeChanger={false}
                          />
                          {activeSubReportTab === 'community' && (
                            <PaginationStyleButton 
                              onClick={handleExportAllCommunityExcel}
                              icon={<DownloadOutlined />}
                            >
                              导出Excel
                            </PaginationStyleButton>
                          )}
                        </div>
                      )}
                    </>
                  )}
                </div>
              ) : activeSubReportTab === 'global' ? (
                <div style={{ padding: '16px' }}>

                  

                  
                  {/* 使用iframe显示HTML报告内容 */}
                  <div style={{ position: 'relative' }}>
                    <iframe
                      id="analysis-report-container"
                      ref={reportContainerRef}
                      style={{
                        width: '100%',
                        minHeight: '600px',
                        border: '1px solid #e3e6f0',
                        borderRadius: '8px',
                        backgroundColor: '#fff',
                        border: 'none'
                      }}
                      title="分析报告"
                      sandbox="allow-same-origin allow-scripts allow-forms allow-popups allow-modals"
                    />
                    
                    {/* 加载状态指示器 */}
                    <div style={{
                      position: 'absolute',
                      top: '50%',
                      left: '50%',
                      transform: 'translate(-50%, -50%)',
                      backgroundColor: 'rgba(255, 255, 255, 0.9)',
                      padding: '20px',
                      borderRadius: '8px',
                      display: reportLoading ? 'block' : 'none',
                      zIndex: 1000
                    }}>
                      <Spin size="large" />
                      <div style={{ marginTop: '12px', color: '#666' }}>报告加载中...</div>
                    </div>
                  </div>
                  

                </div>
              ) : (
                <div style={{ padding: '16px' }}>
                  {entityLoading ? (
                            <div style={{ textAlign: 'center', padding: '60px 0' }}>
                              <Spin />
                              <div style={{ marginTop: '12px', color: '#666', fontSize: '14px' }}>加载实体报告...</div>
                            </div>
                  ) : entityError ? (
                    <Alert type="error" message={entityError} showIcon />
                  ) : (
                    <>
                      {/* 实体筛选器 */}
                      {allEntityReports.length > 0 && (
                        <EntityFilter 
                          selectedEntityTypes={selectedEntityTypes}
                          availableEntityTypes={availableEntityTypes}
                          allEntityReports={allEntityReports}
                          searchKeyword={entitySearchKeyword}
                          onTypeChange={handleEntityTypeChange}
                          onSearchChange={handleEntitySearchChange}
                          onReset={resetEntityFilters}
                        />
                      )}
                      
                      <div style={{ marginBottom: '16px' }}>
                        {entityReports.length === 0 ? (
                          <div style={{ color: '#bbb', fontSize: 17, textAlign: 'center', margin: 60 }}>暂无实体报告</div>
                        ) : entityReports.map((entity) => (
                          <EntityRowItem
                            key={entity.id}
                            onClick={() => handleEntityCardClick(entity)}
                          >
                            <EntityRowHeader>
                              <EntityRowTitle className="entity-row-title">{entity.title}</EntityRowTitle>
                              <EntityRowType className="entity-row-type">{entity.type || '实体'}</EntityRowType>
                            </EntityRowHeader>
                            <EntityRowDescription className="entity-row-description">
                              {entity.description || entity.summary || '暂无描述信息'}
                            </EntityRowDescription>
                          </EntityRowItem>
                        ))}
                      </div>
                      {entityTotal > ENTITY_PAGE_SIZE && (
                        <div style={{ marginTop: 24, textAlign: 'center' }}>
                          <Pagination
                            current={entityPage}
                            pageSize={ENTITY_PAGE_SIZE}
                            total={entityTotal}
                            onChange={handleEntityPageChange}
                            showSizeChanger={false}
                          />
                        </div>
                      )}
                    </>
                  )}
                </div>
              )}
              </ReportContent>
            </ReportContainer>
                </>
              )
            },
            {
              key: "query",
              label: "分析结果查询",
              children: (
            <QueryContainer>
              <QueryHistory ref={queryHistoryRef}>
                {queryRecords.length === 0 ? (
                  <div style={{ color: '#bbb', textAlign: 'center', margin: 60, fontSize: 17 }}>暂无查询记录</div>
                ) : (
                  queryRecords.map((rec, idx) => (
                    <div key={idx} style={{ marginBottom: 0, padding: '0 0 8px 0', textAlign: 'left' }}>
                      <div style={{ display: 'flex', justifyContent: 'flex-end', marginBottom: 6 }}>
                        <div style={{ background: '#eaf3ff', color: '#222', borderRadius: 16, padding: '10px 18px', maxWidth: '70%', wordBreak: 'break-word', boxShadow: '0 2px 8px #e3eafe', fontSize: 15, textAlign: 'right', alignSelf: 'flex-end', minWidth: 60, display: 'inline-block', marginRight: 5 }}>
                          {rec.question}
                          {rec.method && (
                            <div style={{ fontSize: 12, color: '#666', marginTop: 4, fontStyle: 'italic' }}>
                              {rec.method === 'global' && '🌐 全局检索'}
                              {rec.method === 'local' && '📍 本地检索'}
                              {rec.method === 'basic' && '🔍 基础检索'}
                              {rec.method === 'drift' && '🌊 漂移检索'}
                              {rec.execution_time && ` • ${rec.execution_time}`}
                            </div>
                          )}
                        </div>
                      </div>
                      <div style={{ display: 'flex', justifyContent: 'flex-start', marginBottom: 8 }}>
                        <div style={{ 
                          background: rec.isStreaming ? '#f6ffed' : '#f4f0ff', 
                          color: '#222', 
                          borderRadius: 16, 
                          padding: '10px 18px', 
                          maxWidth: '70%', 
                          wordBreak: 'break-word', 
                          boxShadow: rec.isStreaming ? '0 2px 8px #d9f7be' : '0 2px 8px #e3eafe', 
                          fontSize: 15, 
                          textAlign: 'left', 
                          alignSelf: 'flex-start', 
                          minWidth: 60, 
                          display: 'inline-block', 
                          marginLeft: 5,
                          border: rec.isStreaming ? '1px solid #b7eb8f' : 'none',
                          position: 'relative'
                        }}>
                          {rec.isStreaming && (
                            <div style={{ 
                              position: 'absolute', 
                              top: 8, 
                              right: 12, 
                              fontSize: 10, 
                              color: '#52c41a',
                              display: 'flex',
                              alignItems: 'center',
                              background: 'rgba(255,255,255,0.8)',
                              padding: '2px 6px',
                              borderRadius: 8
                            }}>
                              <span style={{ marginRight: 2 }}>🟢</span>
                              <span>实时生成中</span>
                            </div>
                          )}
                          <EnhancedReactMarkdown projectName={storageName}>
                            {rec.answer || (rec.isStreaming ? '正在生成回答...' : '暂无回答')}
                          </EnhancedReactMarkdown>
                          {rec.timestamp && (
                            <div style={{ fontSize: 11, color: '#999', marginTop: 8, borderTop: '1px solid #e8e8e8', paddingTop: 6 }}>
                              {rec.isStreaming && <span style={{ color: '#52c41a', marginRight: 8 }}>🚀 流式模式</span>}
                              {rec.timestamp}
                              {rec.request_id && ` • ID: ${rec.request_id.slice(0, 8)}`}
                            </div>
                          )}
                        </div>
                      </div>
                      <div style={{ borderBottom: '1px solid #e3eafe', margin: '6px 0 10px 0' }} />
                    </div>
                  ))
                )}
              </QueryHistory>
              <QueryInputBox>
                <div style={{ marginBottom: 12, display: 'flex', alignItems: 'center', justifyContent: 'flex-start' }}>
                  <Tooltip title={streamingMode ? "流式模式：实时显示查询结果，响应更快" : "传统模式：等待完整结果后一次性显示"}>
                    <Switch 
                      checked={streamingMode}
                      onChange={setStreamingMode}
                      checkedChildren="流式"
                      unCheckedChildren="传统"
                      style={{ marginRight: 8 }}
                    />
                  </Tooltip>
                  <span style={{ fontSize: 13, color: streamingMode ? '#1890ff' : '#666' }}>
                    {streamingMode ? '🚀 流式查询模式' : '⏳ 传统查询模式'}
                  </span>
                </div>
                <QueryInputGroup>
                  <StyledInput
                    placeholder={streamingMode ? "请输入你的问题（将实时显示答案）..." : "请输入你的问题..."}
                    value={queryInput}
                    onChange={e => setQueryInput(e.target.value)}
                    onPressEnter={handleQuery}
                    disabled={queryLoading}
                    allowClear
                  />
                  <StyledSelect
                    value={queryMode}
                    onChange={setQueryMode}
                        styles={{
                          popup: {
                            root: { fontSize: 14 }
                          }
                        }}
                        popupMatchSelectWidth={false}
                  >
                    <Option value="global">全局检索</Option>
                    <Option value="local">本地检索</Option>
                    <Option value="basic">基础检索</Option>
                    <Option value="drift">漂移检索</Option>
                  </StyledSelect>
                  <QueryButton 
                    type="primary" 
                    onClick={handleQuery} 
                    loading={queryLoading}
                    style={{ background: streamingMode ? '#52c41a' : '#1890ff' }}
                  >
                    {streamingMode ? '流式查询' : '查询'}
                  </QueryButton>
                </QueryInputGroup>
              </QueryInputBox>
            </QueryContainer>
              )
            },
            {
              key: "graph",
              label: "关系图谱展示",
              children: (
            <GraphContainer>
              <GraphControlPanel>
                <div style={{ 
                  background: '#f0f8ff', 
                  border: '1px solid #4bb6e6', 
                  borderRadius: '6px', 
                  padding: '8px 12px', 
                  marginBottom: '16px',
                  fontSize: '13px',
                  color: '#1976d2'
                }}>
                  💡 <strong>性能优化提示：</strong>默认显示权重最高的50个节点，可通过权重过滤调整显示范围
                </div>
                
                {/* 节点类别筛选器 */}
                {availableNodeTypes.length > 0 && (
                  <div style={{ marginBottom: '20px' }}>
                    <NodeFilter 
                      selectedNodeTypes={selectedNodeTypes}
                      availableNodeTypes={availableNodeTypes}
                      searchKeyword={nodeSearchKeyword}
                      onTypeChange={handleNodeTypeChange}
                      onSearchChange={handleNodeSearchChange}
                      onReset={resetNodeFilters}
                    />
                  </div>
                )}
                
                <Row gutter={32} align="top">
                  <Col xs={24} sm={8} style={{ marginBottom: 12 }}>
                    <div style={{ display: 'flex', alignItems: 'center', marginBottom: 4 }}>
                      <span style={{ fontWeight: 500, marginRight: 8 }}>布局迭代次数：</span>
                      <InputNumber
                        min={100}
                        max={20000}
                        step={100}
                        value={iterations}
                        onChange={setIterations}
                        style={{ width: 90 }}
                      />
                    </div>
                    <Slider
                      min={100}
                      max={20000}
                      step={100}
                      value={iterations}
                      onChange={setIterations}
                    />
                  </Col>
                  <Col xs={24} sm={8} style={{ marginBottom: 12 }}>
                    <div style={{ display: 'flex', alignItems: 'center', marginBottom: 4 }}>
                      <span style={{ fontWeight: 500, marginRight: 8 }}>节点斥力(scalingRatio)：</span>
                      <InputNumber
                        min={1}
                        max={500}
                        step={1}
                        value={scalingRatio}
                        onChange={setScalingRatio}
                        style={{ width: 90 }}
                      />
                    </div>
                    <Slider
                      min={1}
                      max={500}
                      step={1}
                      value={scalingRatio}
                      onChange={setScalingRatio}
                    />
                  </Col>
                  <Col xs={24} sm={8} style={{ marginBottom: 12 }}>
                    <div style={{ display: 'flex', alignItems: 'center', marginBottom: 4 }}>
                      <span style={{ fontWeight: 500, marginRight: 8 }}>权重过滤：</span>
                      {weightRangeReady && (
                        <InputNumber
                          min={minWeight}
                          max={maxWeight}
                          value={weightThreshold}
                          onChange={setWeightThreshold}
                          style={{ width: 90 }}
                        />
                      )}
                    </div>
                    {weightRangeReady && (
                      <Slider
                        min={minWeight}
                        max={maxWeight}
                        value={weightThreshold}
                        onChange={setWeightThreshold}
                      />
                    )}
                  </Col>
                </Row>
              </GraphControlPanel>
              <GraphContent>
                {!graphLoaded ? (
                  <div style={{ textAlign: 'center', margin: '48px 0' }}>
                    <StyledButton type="primary" onClick={() => setGraphLoaded(true)}>
                      加载图谱
                    </StyledButton>
                  </div>
                ) : (
                  <GraphSigmaViewer
                    jsonUrl={jsonUrl}
                    onLayout={handleLayout}
                    weightThreshold={weightThreshold}
                    minWeight={minWeight}
                    maxWeight={maxWeight}
                    iterations={iterations}
                    scalingRatio={scalingRatio}
                    enableResize={activeTab === 'graph'}
                    active={activeTab === 'graph'}
                    graphLoaded={graphLoaded}
                    selectedNodeTypes={selectedNodeTypes}
                    nodeSearchKeyword={nodeSearchKeyword}
                  />
                )}
              </GraphContent>
              <div style={{ display: 'flex', justifyContent: 'center', gap: 16, padding: '16px 0' }}>
                <StyledButton onClick={handleDownloadGraphml} disabled={!graphmlExists || downloading} loading={downloading}>导出图文件</StyledButton>
              </div>
            </GraphContainer>
              )
            }
          ]}
        />
      </ContentBox>
      <LoadingMask visible={loading} />
    </Card>
    
    {/* 弹层渲染 - 使用Portal确保渲染在document.body下 */}
    {modalReport && ReactDOM.createPortal(
      <StyledModalMask onClick={() => setModalReport(null)}>
        <StyledModal onClick={e => e.stopPropagation()}>
          <CloseBtn onClick={() => setModalReport(null)} />
          {/* 弹层左侧按钮组 */}
          <ModalSideButtonGroup>
            <ActionButton
              theme="purple"
              onClick={() => {
                if (leftContentRef.current) leftContentRef.current.scrollTo({ top: 0, behavior: 'smooth' });
              }}
              title="回到顶部"
            >
              <ArrowUpOutlined />
            </ActionButton>
            <ActionButton
              theme="purple"
              onClick={handleExportCommunity}
              title="导出图片"
            >
              <DownloadOutlined />
            </ActionButton>
          </ModalSideButtonGroup>
          <ModalContent>
            {/* 左侧内容区 */}
            <LeftContent ref={leftContentRef}>
              <div style={{ fontSize: 28, fontWeight: 700, color: '#6c4bb6', marginBottom: 18 }}>{modalReport.title}</div>
              <div style={{ color: '#bfaaff', fontWeight: 600, fontSize: 16, marginBottom: 10 }}>评分：{modalReport.rank}</div>
              <div style={{ color: '#888', fontSize: 15, marginBottom: 18 }}>{modalReport.rating_explanation}</div>
              <div
                style={{
                  width: '100%',
                  background: '#f8f6ff',
                  borderRadius: 12,
                  padding: 18,
                  color: '#333',
                  fontSize: 15,
                  textAlign: 'left',
                  margin: '0 auto',
                  boxSizing: 'border-box',
                }}
              >
                <EnhancedReactMarkdown projectName={storageName}>
                  {modalReport.full_content || '暂无详细内容'}
                </EnhancedReactMarkdown>
              </div>
            </LeftContent>
            {/* 右侧下级菜单区 */}
            <RightMenu>
              <div style={{ fontWeight: 600, color: '#6c4bb6', fontSize: 16, marginBottom: 10 }}>下级社区报告</div>
              {modalLoading ? (
                <div style={{ color: '#bbb', fontSize: 15, margin: 24 }}>加载中...</div>
              ) : (
                <ChildrenMenu tree={modalChildrenTree} onSelect={handleMenuSelect} selectedId={modalReport.id} />
              )}
            </RightMenu>
          </ModalContent>
        </StyledModal>
      </StyledModalMask>,
      document.body
    )}
    
    {/* 实体弹层 */}
    {entityModal && ReactDOM.createPortal(
      <StyledModalMask onClick={() => setEntityModal(null)}>
        <StyledModal onClick={e => e.stopPropagation()}>
          <CloseBtn onClick={() => setEntityModal(null)} />
          {/* 左上角浮动标题 */}
          <div style={{
            position: 'absolute',
            top: 18,
            left: 32,
            zIndex: 10,
            background: 'rgba(255,255,255,0.95)',
            fontWeight: 700,
            fontSize: 18,
            color: '#4bb6e6',
            padding: '4px 18px',
            borderRadius: 8,
            boxShadow: '0 2px 8px #e3eafe44',
            pointerEvents: 'none',
          }}>
            实体对象关系列表
          </div>
          {/* 左下角按钮组 */}
          <ButtonGroup>
            <ActionButton
              onClick={() => {
                const modal = document.querySelector('.entity-modal-scrollable');
                if (modal) modal.scrollTo({ top: 0, behavior: 'smooth' });
              }}
              title="回到顶部"
            >
              <ArrowUpOutlined />
            </ActionButton>
            <ActionButton 
              onClick={handleExport}
              title="导出图片"
            >
              <DownloadOutlined />
            </ActionButton>
          </ButtonGroup>
          <div 
            ref={entityModalRef}
            className="entity-modal-scrollable" 
            style={{ 
              width: '100%', 
              height: '100%', 
              display: 'flex', 
              flexDirection: 'column', 
              alignItems: 'center', 
              justifyContent: 'flex-start', 
              overflowY: 'auto', 
              scrollBehavior: 'smooth',
              padding: '20px',
              background: '#fff',
            }}
          >
            {/* 实体标题区域 - 带合并标志 */}
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', marginBottom: 18, gap: 12 }}>
              {mergeIndicatorData && (
                <div 
                  onClick={() => setShowMergeInfo(!showMergeInfo)}
                  style={{
                    width: 32,
                    height: 32,
                    borderRadius: '50%',
                    background: 'linear-gradient(135deg, #52c41a 0%, #73d13d 100%)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    cursor: 'pointer',
                    boxShadow: '0 2px 8px rgba(82, 196, 26, 0.3)',
                    transition: 'all 0.3s ease',
                    flexShrink: 0
                  }}
                  onMouseEnter={e => e.target.style.transform = 'scale(1.1)'}
                  onMouseLeave={e => e.target.style.transform = 'scale(1)'}
                  title="点击查看合并信息"
                >
                  <MergeOutlined style={{ fontSize: '16px', color: 'white' }} />
                </div>
              )}
              <div style={{ fontSize: 28, fontWeight: 700, color: '#4bb6e6', textAlign: 'center', wordBreak: 'break-all' }}>
                {entityModal.title}
              </div>
            </div>
            
            <div style={{ color: '#1976d2', fontWeight: 600, fontSize: 16, marginBottom: 16, textAlign: 'center' }}>{entityModal.type}</div>
            
            {/* 实体合并信息卡片 - 点击展开时显示 */}
            {showMergeInfo && mergeIndicatorData && (
              <div style={{ width: 718 , margin: '0 auto 16px auto' }}>
                <EntityMergeInfo 
                  projectName={storageName}
                  entityTitle={entityModal.title}
                  visible={true}
                />
              </div>
            )}
            
            <div style={{ color: '#444', fontSize: 16, background: '#f8f6ff', borderRadius: 12, padding: 18, textAlign: 'left', maxWidth: 700, margin: '0 auto 24px auto', wordBreak: 'break-all' }}>{entityModal.description}</div>
            <div style={{ width: '100%', maxWidth: 700, margin: '0 auto', marginTop: 8 }}>
              {entityRelationsLoading ? (
                <div style={{ color: '#bbb', fontSize: 15, textAlign: 'center', margin: 24 }}>加载关联关系...</div>
              ) : entityRelations.length === 0 ? (
                <div style={{ color: '#bbb', fontSize: 15, textAlign: 'center', margin: 24 }}>暂无关联关系</div>
              ) : (
                <div style={{ marginTop: 8 }}>
                  {entityRelations.map(rel => (
                    <div key={rel.human_readable_id} style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-start', marginBottom: 18, borderLeft: '3px solid #4bb6e6', paddingLeft: 16 }}>
                      <div style={{ fontWeight: 700, color: '#1976d2', fontSize: 16, marginBottom: 2 }}>{rel.target}</div>
                      <div style={{ color: '#444', fontSize: 14, marginBottom: 0, wordBreak: 'break-all', textAlign: 'left' }}>{rel.description}</div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </StyledModal>
      </StyledModalMask>,
      document.body
    )}
    </>
  );
};

export default ResultStep; 