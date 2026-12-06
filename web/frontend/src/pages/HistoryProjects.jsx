/*
Copyright (c) 2025 yanguangshun. All rights reserved.

本文件为历史项目列表页面，负责展示和管理历史分析项目。

作者: yanguangshun
最后修改时间: 2025-06-09
*/
import React, { useEffect, useState } from 'react';
import { List, Card, Pagination, Spin, message } from 'antd';
import styled from 'styled-components';
import axios from '../utils/request';
import { PageBg, WorkflowContainer, TitleBar, TextContent } from '../styles/globalStyles';
import PageHeader from '../components/PageHeader';
import { HistoryOutlined } from '@ant-design/icons';

const StyledPageBg = styled.div`
  ${PageBg}
  background: transparent;
  padding: 20px;
  display: flex;
  justify-content: center;
  align-items: flex-start;
`;

const StyledWorkflowContainer = styled.div`
  ${WorkflowContainer}
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(10px);
  border: 1px solid rgba(255, 255, 255, 0.3);
  margin: 0 auto;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.15);
  max-width: 1280px;
  width: 100%;
`;

const StyledTitleBar = styled.div`
  ${TitleBar}
  color: #1976d2;
`;

const StyledTextContent = styled.div`
  ${TextContent}
  color: #444;
`;

const CardGrid = styled(List)`
  .ant-list-items {
     display: flex;
  }
  .ant-list-item { 
    margin-bottom: 0px;
    padding: 0;
    border: none;
    background: none;
    transition: all 0.3s ease;
  }
  flex: 1;
  display: flex;
  flex-direction: column;
  
  /* 标题区域样式 */
  .project-title-area {
    position: relative;
  }
`;

const ProjectCard = styled(Card)`
  flex: 1;
  display: flex;
  flex-direction: column;
  justify-content: flex-start;
  border-radius: 12px !important;
  background: #fff;
  box-shadow: -2px -2px 8px #ffffff, 2px 2px 10px #e0e0e0;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  cursor: pointer;
  padding: 0; /* 移除padding，让标题区域和内容区域分别设置 */
  position: relative;
  overflow: hidden;
  font-family: 'Microsoft YaHei', '微软雅黑', 'Segoe UI', 'PingFang SC', 'Hiragino Sans GB', Arial, sans-serif;
  color: #2a1f3a;
  min-height: 180px; /* 设置最小高度，缩减卡片高度 */
  max-height: 200px; /* 设置最大高度 */
  z-index: 1;
  
  /* 默认状态下根据颜色显示边框 */
  &[data-color*="#8445c8"] { border: 1px solid rgba(132, 69, 200, 0.3); }
  &[data-color*="#1976d2"] { border: 1px solid rgba(25, 118, 210, 0.3); }
  &[data-color*="#388e3c"] { border: 1px solid rgba(56, 142, 60, 0.3); }
  &[data-color*="#f57c00"] { border: 1px solid rgba(245, 124, 0, 0.3); }
  &[data-color*="#d32f2f"] { border: 1px solid rgba(211, 47, 47, 0.3); }
  &[data-color*="#7b1fa2"] { border: 1px solid rgba(123, 31, 162, 0.3); }
  &[data-color*="#303f9f"] { border: 1px solid rgba(48, 63, 159, 0.3); }
  &[data-color*="#0288d1"] { border: 1px solid rgba(2, 136, 209, 0.3); }
  &[data-color*="#0097a7"] { border: 1px solid rgba(0, 151, 167, 0.3); }
  &[data-color*="#00796b"] { border: 1px solid rgba(0, 121, 107, 0.3); }
  &[data-color*="#689f38"] { border: 1px solid rgba(104, 159, 56, 0.3); }
  &[data-color*="#afb42b"] { border: 1px solid rgba(175, 180, 43, 0.3); }
  &[data-color*="#fbc02d"] { border: 1px solid rgba(251, 192, 45, 0.3); }
  &[data-color*="#ffa000"] { border: 1px solid rgba(255, 160, 0, 0.3); }
  &[data-color*="#ff5722"] { border: 1px solid rgba(255, 87, 34, 0.3); }
  &[data-color*="#795548"] { border: 1px solid rgba(121, 85, 72, 0.3); }
  &[data-color*="#607d8b"] { border: 1px solid rgba(96, 125, 139, 0.3); }
  &[data-color*="#e91e63"] { border: 1px solid rgba(233, 30, 99, 0.3); }
  
  /* 默认边框（如果没有匹配到颜色） */
  &:not([data-color]) { border: 1px solid rgba(132, 69, 200, 0.3); }
  
  /* 覆盖 Ant Design Card 的默认 body padding */
  .ant-card-body {
    padding: 0 !important;
  }
  
  &:hover {
    transform: translateY(-3px) scale(1.005);
    z-index: 10;
    opacity: 1 !important;
    filter: none !important;
    
    .project-info {
      color: #333;
    }
    
    .project-title-area {
      &::before {
        content: '';
        position: absolute;
        top: -1px;
        left: -1px;
        right: -1px;
        bottom: -1px;
        border-radius: 13px 13px 0 0;
        background: linear-gradient(135deg, currentColor, transparent, currentColor);
        z-index: -1;
        opacity: 0.6;
      }
    }
    
    /* 根据标题颜色动态生成边框和精致特效 */
    &[data-color*="#8445c8"] {
      border: 1px solid rgba(132, 69, 200, 0.4);
      box-shadow: 
        -4px -4px 16px #ffffff, 
        4px 4px 24px rgba(132, 69, 200, 0.25),
        0 0 16px rgba(132, 69, 200, 0.2);
      
      .project-title-area::before {
        background: linear-gradient(135deg, #8445c8, rgba(132, 69, 200, 0.1), #8445c8);
      }
    }
    
    &[data-color*="#1976d2"] {
      border: 1px solid rgba(25, 118, 210, 0.4);
      box-shadow: 
        -4px -4px 16px #ffffff, 
        4px 4px 24px rgba(25, 118, 210, 0.25),
        0 0 16px rgba(25, 118, 210, 0.2);
      
      .project-title-area::before {
        background: linear-gradient(135deg, #1976d2, rgba(25, 118, 210, 0.1), #1976d2);
      }
    }
    
    &[data-color*="#388e3c"] {
      border: 1px solid rgba(56, 142, 60, 0.4);
      box-shadow: 
        -4px -4px 16px #ffffff, 
        4px 4px 24px rgba(56, 142, 60, 0.25),
        0 0 16px rgba(56, 142, 60, 0.2);
      
      .project-title-area::before {
        background: linear-gradient(135deg, #388e3c, rgba(56, 142, 60, 0.1), #388e3c);
      }
    }
    
    &[data-color*="#f57c00"] {
      border: 1px solid rgba(245, 124, 0, 0.4);
      box-shadow: 
        -4px -4px 16px #ffffff, 
        4px 4px 24px rgba(245, 124, 0, 0.25),
        0 0 16px rgba(245, 124, 0, 0.2);
      
      .project-title-area::before {
        background: linear-gradient(135deg, #f57c00, rgba(245, 124, 0, 0.1), #f57c00);
      }
    }
    
    &[data-color*="#d32f2f"] {
      border: 1px solid rgba(211, 47, 47, 0.4);
      box-shadow: 
        -4px -4px 16px #ffffff, 
        4px 4px 24px rgba(211, 47, 47, 0.25),
        0 0 16px rgba(211, 47, 47, 0.2);
      
      .project-title-area::before {
        background: linear-gradient(135deg, #d32f2f, rgba(211, 47, 47, 0.1), #d32f2f);
      }
    }
    
    /* 为所有其他颜色应用统一的奢华边框效果 */
    &[data-color*="#7b1fa2"] { 
      border: 1px solid rgba(123, 31, 162, 0.4);
      box-shadow: -4px -4px 16px #ffffff, 4px 4px 24px rgba(123, 31, 162, 0.25), 0 0 16px rgba(123, 31, 162, 0.2);
      .project-title-area::before { background: linear-gradient(135deg, #7b1fa2, rgba(123, 31, 162, 0.1), #7b1fa2); }
    }
    &[data-color*="#303f9f"] { 
      border: 1px solid rgba(48, 63, 159, 0.4);
      box-shadow: -4px -4px 16px #ffffff, 4px 4px 24px rgba(48, 63, 159, 0.25), 0 0 16px rgba(48, 63, 159, 0.2);
      .project-title-area::before { background: linear-gradient(135deg, #303f9f, rgba(48, 63, 159, 0.1), #303f9f); }
    }
    &[data-color*="#0288d1"] { 
      border: 1px solid rgba(2, 136, 209, 0.4);
      box-shadow: -4px -4px 16px #ffffff, 4px 4px 24px rgba(2, 136, 209, 0.25), 0 0 16px rgba(2, 136, 209, 0.2);
      .project-title-area::before { background: linear-gradient(135deg, #0288d1, rgba(2, 136, 209, 0.1), #0288d1); }
    }
    &[data-color*="#0097a7"] { 
      border: 1px solid rgba(0, 151, 167, 0.4);
      box-shadow: -4px -4px 16px #ffffff, 4px 4px 24px rgba(0, 151, 167, 0.25), 0 0 16px rgba(0, 151, 167, 0.2);
      .project-title-area::before { background: linear-gradient(135deg, #0097a7, rgba(0, 151, 167, 0.1), #0097a7); }
    }
    &[data-color*="#00796b"] { 
      border: 1px solid rgba(0, 121, 107, 0.4);
      box-shadow: -4px -4px 16px #ffffff, 4px 4px 24px rgba(0, 121, 107, 0.25), 0 0 16px rgba(0, 121, 107, 0.2);
      .project-title-area::before { background: linear-gradient(135deg, #00796b, rgba(0, 121, 107, 0.1), #00796b); }
    }
    &[data-color*="#689f38"] { 
      border: 1px solid rgba(104, 159, 56, 0.4);
      box-shadow: -4px -4px 16px #ffffff, 4px 4px 24px rgba(104, 159, 56, 0.25), 0 0 16px rgba(104, 159, 56, 0.2);
      .project-title-area::before { background: linear-gradient(135deg, #689f38, rgba(104, 159, 56, 0.1), #689f38); }
    }
    &[data-color*="#afb42b"] { 
      border: 1px solid rgba(175, 180, 43, 0.4);
      box-shadow: -4px -4px 16px #ffffff, 4px 4px 24px rgba(175, 180, 43, 0.25), 0 0 16px rgba(175, 180, 43, 0.2);
      .project-title-area::before { background: linear-gradient(135deg, #afb42b, rgba(175, 180, 43, 0.1), #afb42b); }
    }
    &[data-color*="#fbc02d"] { 
      border: 1px solid rgba(251, 192, 45, 0.4);
      box-shadow: -4px -4px 16px #ffffff, 4px 4px 24px rgba(251, 192, 45, 0.25), 0 0 16px rgba(251, 192, 45, 0.2);
      .project-title-area::before { background: linear-gradient(135deg, #fbc02d, rgba(251, 192, 45, 0.1), #fbc02d); }
    }
    &[data-color*="#ffa000"] { 
      border: 1px solid rgba(255, 160, 0, 0.4);
      box-shadow: -4px -4px 16px #ffffff, 4px 4px 24px rgba(255, 160, 0, 0.25), 0 0 16px rgba(255, 160, 0, 0.2);
      .project-title-area::before { background: linear-gradient(135deg, #ffa000, rgba(255, 160, 0, 0.1), #ffa000); }
    }
    &[data-color*="#ff5722"] { 
      border: 1px solid rgba(255, 87, 34, 0.4);
      box-shadow: -4px -4px 16px #ffffff, 4px 4px 24px rgba(255, 87, 34, 0.25), 0 0 16px rgba(255, 87, 34, 0.2);
      .project-title-area::before { background: linear-gradient(135deg, #ff5722, rgba(255, 87, 34, 0.1), #ff5722); }
    }
    &[data-color*="#795548"] { 
      border: 1px solid rgba(121, 85, 72, 0.4);
      box-shadow: -4px -4px 16px #ffffff, 4px 4px 24px rgba(121, 85, 72, 0.25), 0 0 16px rgba(121, 85, 72, 0.2);
      .project-title-area::before { background: linear-gradient(135deg, #795548, rgba(121, 85, 72, 0.1), #795548); }
    }
    &[data-color*="#607d8b"] { 
      border: 1px solid rgba(96, 125, 139, 0.4);
      box-shadow: -4px -4px 16px #ffffff, 4px 4px 24px rgba(96, 125, 139, 0.25), 0 0 16px rgba(96, 125, 139, 0.2);
      .project-title-area::before { background: linear-gradient(135deg, #607d8b, rgba(96, 125, 139, 0.1), #607d8b); }
  }
    &[data-color*="#e91e63"] { 
      border: 1px solid rgba(233, 30, 99, 0.4);
      box-shadow: -4px -4px 16px #ffffff, 4px 4px 24px rgba(233, 30, 99, 0.25), 0 0 16px rgba(233, 30, 99, 0.2);
      .project-title-area::before { background: linear-gradient(135deg, #e91e63, rgba(233, 30, 99, 0.1), #e91e63); }
    }
    
    /* 默认边框效果（如果没有匹配到颜色） */
    &:not([data-color]) {
      border: 1px solid rgba(132, 69, 200, 0.4);
      box-shadow: 
        -4px -4px 16px #ffffff, 
        4px 4px 24px rgba(132, 69, 200, 0.25),
        0 0 16px rgba(132, 69, 200, 0.2);
      
      .project-title-area::before {
        background: linear-gradient(135deg, #8445c8, rgba(132, 69, 200, 0.1), #8445c8);
      }
    }
  }
  
  .project-title-area {
    padding: 12px 16px 8px 16px;
    border-radius: 12px 12px 0 0;
    margin-bottom: 0;
    position: relative;
  }
  
  .project-title {
    font-size: 16px; /* 进一步减小标题字体 */
    font-weight: 700;
    color: #fff; /* 白色文字 */
    margin: 0;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    letter-spacing: 0.5px;
    text-align: center;
    font-family: 'Microsoft YaHei', '微软雅黑', 'Segoe UI Semibold', 'PingFang SC', 'Hiragino Sans GB', Arial, sans-serif;
    text-shadow: 0 1px 2px rgba(0, 0, 0, 0.3); /* 添加文字阴影增强可读性 */
  }
  
  .project-divider {
    width: 100%; /* 扩展到卡片两端 */
    height: 1px; /* 减小高度 */
    background: #e0e0e0;
    margin: 0; /* 移除边距 */
    border: none;
  }
  
  .project-content-area {
    padding: 12px 16px 12px 16px; /* 内容区域的padding */
    flex: 1;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }
  
  .project-info {
    color: #2a1f3a;
    font-size: 12px; /* 进一步减小字体 */
    margin-bottom: 1px;
    text-align: left;
    font-family: 'Microsoft YaHei', '微软雅黑', Arial, sans-serif;
    transition: color 0.2s;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    line-height: 1.2; /* 减小行高 */
  }
  
  .project-info.remark {
    white-space: normal; /* 项目简介允许换行 */
    display: -webkit-box;
    -webkit-line-clamp: 2; /* 限制为两行 */
    -webkit-box-orient: vertical;
    overflow: hidden;
    text-overflow: ellipsis;
    line-height: 1.3;
    margin-top: 2px;
    min-height: 32px; /* 固定两行的高度 */
  }
  
  .project-url {
    font-size: 11px;
    color: #ff9800;
    margin-bottom: 2px;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    font-family: 'JetBrains Mono', 'Menlo', 'Consolas', monospace;
  }
  
  .project-tags {
    margin-bottom: 4px;
    display: flex;
    flex-wrap: wrap;
    gap: 3px;
  }
  
  .tag {
    background: #ffe0b2;
    color: #b26a00;
    font-size: 10px;
    border-radius: 4px;
    padding: 1px 6px;
    font-family: 'Segoe UI', Arial, sans-serif;
    font-weight: 500;
    letter-spacing: 0.1px;
  }
  
  .project-status {
    display: flex;
    align-items: center;
    gap: 3px;
    margin-bottom: 2px;
    font-size: 11px;
  }
  
  .status-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    display: inline-block;
    margin-right: 2px;
  }
  
  .status-positive { background: #4caf50; }
  .status-neutral { background: #bdbdbd; }
  .status-negative { background: #e53935; }
  
  .project-date {
    font-size: 10px;
    color: #888;
    margin-bottom: 1px;
    font-family: 'Segoe UI', Arial, sans-serif;
  }
`;

const PaginationContainer = styled.div`
  text-align: center;
  margin-top: 16px;
`;

const PAGE_SIZE = 12;

// 生成随机颜色的函数
const getRandomColor = (seed) => {
  const colors = [
    '#8445c8', '#1976d2', '#388e3c', '#f57c00', 
    '#d32f2f', '#7b1fa2', '#303f9f', '#1976d2',
    '#0288d1', '#0097a7', '#00796b', '#689f38',
    '#afb42b', '#fbc02d', '#ffa000', '#f57c00',
    '#ff5722', '#795548', '#607d8b', '#e91e63'
  ];
  // 使用项目名称作为种子，确保同一项目总是相同颜色
  const index = seed ? seed.split('').reduce((a, b) => a + b.charCodeAt(0), 0) % colors.length : 0;
  return colors[index];
};

// 判断项目是否完成分析
const isProjectCompleted = (analysisStatus) => {
  // 已完成状态：result表示所有步骤完成，completed和done也表示完成
  const completedStatuses = ['result', 'completed', 'done'];
  return completedStatuses.includes(analysisStatus);
};

// 生成背景样式：已完成显示纯色，未完成显示灰色
const getBackgroundStyle = (cardColor, isCompleted) => {
  if (isCompleted) {
    // 已完成项目：纯色背景
    return { backgroundColor: cardColor };
  } else {
    // 未完成项目：全灰色背景
    return { backgroundColor: '#bdbdbd' };
  }
};

const HistoryProjects = ({ onProjectSelect }) => {
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(false);
  const [page, setPage] = useState(1);


  useEffect(() => {
    // 移除自动清空 sessionStorage 的逻辑，避免影响项目选择流程
    // window.sessionStorage.removeItem('currentStorageName');
    fetchProjects();
  }, []);

  const fetchProjects = async () => {
    setLoading(true);
    try {
      const res = await axios.get('/projects/all');
      if (res.data.success) {
        setProjects(res.data.data || []);
      } else {
        message.error(res.data.msg || '获取项目列表失败');
      }
    } catch (e) {
      message.error('网络或服务器错误');
    } finally {
      setLoading(false);
    }
  };

  // 分页数据
  const pagedProjects = projects.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);

  const handleCardClick = (item) => {
    console.log('[DEBUG] 设置项目 sessionStorage:', item.storageName);
    window.sessionStorage.setItem('currentStorageName', item.storageName);
    console.log('[DEBUG] SessionStorage 已设置:', window.sessionStorage.getItem('currentStorageName'));
    if (onProjectSelect) onProjectSelect(item.storageName);
  };



  return (
    <StyledPageBg>
      <PageHeader 
        icon={HistoryOutlined}
        title="历史分析项目"
        description="查看和管理您之前创建的所有分析项目，点击项目卡片可以继续编辑或查看分析结果。"
      />
      
      <StyledWorkflowContainer>
        {/* 移除了原来的标题区域 */}
        <Spin spinning={loading}>
          <CardGrid
            grid={{ gutter: 32, column: 4 }}
            dataSource={pagedProjects}
            renderItem={item => {
              const cardColor = getRandomColor(item.storageName);
              const isCompleted = isProjectCompleted(item.analysisStatus);
              const backgroundStyle = getBackgroundStyle(cardColor, isCompleted);
              
              return (
              <List.Item>
                  <ProjectCard 
                    className="project-card"
                    variant="outlined" 
                    data-color={cardColor}
                    onClick={() => handleCardClick(item)}
                  >
                    {/* 标题区域 - 根据分析状态显示不同背景 */}
                    <div 
                      className="project-title-area"
                      style={backgroundStyle}
                    >
                  <div className="project-title">{item.name}</div>
                    </div>
                  
                  {/* 分割线 */}
                  <div className="project-divider" />
                  
                  {/* 内容区域 */}
                  <div className="project-content-area">
                  <div className="project-info">创建时间：{item.createTime?.slice(0, 10) || '-'}</div>
                  <div className="project-info">存储路径：{item.storageName ? `/project/${item.storageName}` : '-'}</div>
                  <div className="project-info">所属学科：{item.subject || '-'}</div>
                  <div className="project-info">
                    分析状态：
                    <span style={{ 
                      color: isCompleted ? '#4caf50' : '#ff9800',
                      fontWeight: 'bold',
                      marginLeft: '4px'
                    }}>
                      {isCompleted ? '已完成' : '进行中'}
                    </span>
                  </div>
                    <div className="project-info remark">项目简介：{item.remark || '-'}</div>
                  </div>
                </ProjectCard>
              </List.Item>
              );
            }}
          />
          <PaginationContainer>
            <Pagination
              current={page}
              pageSize={PAGE_SIZE}
              total={projects.length}
              onChange={setPage}
              showSizeChanger={false}
            />
          </PaginationContainer>
        </Spin>
      </StyledWorkflowContainer>
    </StyledPageBg>
  );
};

export default HistoryProjects; 