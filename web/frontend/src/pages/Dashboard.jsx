/*
Copyright (c) 2025 yanguangshun. All rights reserved.

本文件为工作台页面，作为用户登录后的默认入口，提供快速操作和系统概览。

作者: yanguangshun
最后修改时间: 2025-06-09
*/
import React, { useState, useEffect } from 'react';
import { Card, Row, Col, Statistic, Tag, Progress, Spin } from 'antd';
import { PlusOutlined, HistoryOutlined, QuestionCircleOutlined, FileTextOutlined, BarChartOutlined, RocketOutlined, DashboardOutlined } from '@ant-design/icons';
import styled from 'styled-components';
import { PageBg, WorkflowContainer, TitleBar, TextContent } from '../styles/globalStyles';
import PageHeader from '../components/PageHeader';
import axios from '../utils/request';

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

const WelcomeSection = styled.div`
  margin-bottom: 0px;
`;

const QuickActionsSection = styled.div`
  margin-bottom: 32px;
`;

const SectionTitle = styled.h2`
  font-size: 20px;
  font-weight: 700;
  color: #4b3a6a;
  margin-bottom: 16px;
  display: flex;
  align-items: center;
  gap: 8px;
`;

const ActionCard = styled(Card)`
  border-radius: 12px;
  box-shadow: 0 8px 32px rgba(25, 118, 210, 0.16);
  transition: all 0.3s ease;
  cursor: pointer;
  border: none;
  
  &:hover {
    transform: translateY(-4px);
    box-shadow: 0 16px 48px rgba(25, 118, 210, 0.22);
  }
  
  .ant-card-body {
    padding: 29px 24px 29px 24px;
    text-align: center;
  }
`;

const StatCard = styled(Card)`
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
  border: none;
  
  .ant-card-body {
    padding: 20px;
  }
`;

const RecentProjectCard = styled(Card)`
  border-radius: 8px;
  margin-bottom: 12px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.04);
  border: none;
  
  .ant-card-body {
    padding: 16px;
  }
`;

const StatusTag = styled(Tag)`
  border-radius: 6px;
  font-weight: 500;
`;



const Dashboard = ({ onMenuChange, onProjectSelect, onWorkflowReset }) => {
  const [stats, setStats] = useState({
    totalProjects: 0,
    completedProjects: 0,
    activeProjects: 0,
    systemStatus: 'normal'
  });
  const [recentProjects, setRecentProjects] = useState([]);
  const [runningProjects, setRunningProjects] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchDashboardData();
    
    // 每5秒刷新一次数据，保持与运行状态同步
    const interval = setInterval(fetchDashboardData, 5000);
    
    return () => clearInterval(interval);
  }, []);

  const fetchDashboardData = async () => {
    setLoading(true);
    try {
      // 并行获取项目统计和运行中项目数据
      const [projectsRes, runningRes] = await Promise.all([
        axios.get('/projects/all'),
        axios.get('/projects/running')
      ]);
      
      // 处理运行中项目数据（优先处理，确保状态一致）
      let runningCount = 0;
      if (runningRes.data.success) {
        const running = runningRes.data.data || [];
        setRunningProjects(running);
        runningCount = running.length;
      }
      
      // 处理项目统计数据
      if (projectsRes.data.success) {
        const projects = projectsRes.data.data || [];
        const completed = projects.filter(p => p.analysisStatus === 'completed').length;
        
        setStats({
          totalProjects: projects.length,
          completedProjects: completed,
          activeProjects: runningCount,  // 使用真实的运行中任务数量
          systemStatus: runningCount > 0 ? 'busy' : 'normal'  // 基于真实运行数量确定状态
        });
        
        // 获取最近的项目
        const recent = projects.slice(0, 5);
        setRecentProjects(recent);
      }
      
    } catch (error) {
      console.error('获取仪表板数据失败:', error);
      setStats(prev => ({ ...prev, systemStatus: 'error' }));
    } finally {
      setLoading(false);
    }
  };

  const handleQuickAction = (action) => {
    // 如果是新建项目操作，需要执行与导航栏相同的逻辑
    if (action === 'new') {
      // 清空当前项目信息，确保是全新的项目流程
      window.sessionStorage.removeItem('currentStorageName');
      // 如果有重置回调，直接调用
      if (onWorkflowReset) {
        onWorkflowReset();
      }
    }
    
    if (onMenuChange) {
      onMenuChange(action);
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'completed': return 'success';
      case 'running': return 'processing';
      case 'pending': return 'default';
      case 'error': return 'error';
      case 'basicInfo': return 'blue';
      case 'framework': return 'cyan';
      case 'dataUpload': return 'geekblue';
      case 'prompt': return 'purple';
      case 'analysis': return 'orange';
      case 'result': return 'lime';
      default: return 'default';
    }
  };

  const getStatusText = (status) => {
    switch (status) {
      case 'completed': return '已完成';
      case 'running': return '分析中';
      case 'pending': return '等待开始';
      case 'error': return '错误';
      case 'basicInfo': return '基本信息';
      case 'framework': return '项目配置';
      case 'dataUpload': return '数据上传';
      case 'prompt': return '脚本生成';
      case 'analysis': return '数据分析';
      case 'result': return '分析结果';
      default: return '未知状态';
    }
  };



  // 最近项目卡片点击处理
  const handleRecentProjectClick = (item) => {
    window.sessionStorage.setItem('currentStorageName', item.storageName);
    if (onProjectSelect) onProjectSelect(item.storageName);
  };

  return (
    <StyledPageBg>
      <PageHeader 
        icon={DashboardOutlined}
        title="主控面板"
        description="查看项目统计信息和系统状态，快速访问常用功能和管理最近项目。"
      />
      
      <StyledWorkflowContainer>
        {/* 移除了原来的进度展示区域 */}
        <Spin spinning={loading} tip="加载中...">
        <QuickActionsSection>
          <SectionTitle>
            <RocketOutlined />
            快速操作
          </SectionTitle>
          <Row gutter={[24, 24]}>
            <Col xs={24} sm={12} md={8}>
              <ActionCard onClick={() => handleQuickAction('new')}>
                <PlusOutlined style={{ fontSize: 32, color: '#1976d2', marginBottom: 16 }} />
                <h3 style={{ margin: '0 0 8px 0', color: '#1976d2' }}>新建分析项目</h3>
                <p style={{ margin: 0, color: '#666' }}>创建新的数据分析项目</p>
              </ActionCard>
            </Col>
            <Col xs={24} sm={12} md={8}>
              <ActionCard onClick={() => handleQuickAction('history')}>
                <HistoryOutlined style={{ fontSize: 32, color: '#52c41a', marginBottom: 16 }} />
                <h3 style={{ margin: '0 0 8px 0', color: '#52c41a' }}>历史项目</h3>
                <p style={{ margin: 0, color: '#666' }}>查看和管理历史项目</p>
              </ActionCard>
            </Col>
            <Col xs={24} sm={12} md={8}>
              <ActionCard onClick={() => handleQuickAction('help')}>
                  <QuestionCircleOutlined style={{ fontSize: 32, color: '#fa8c16', marginBottom: 16 }} />
                <h3 style={{ margin: '0 0 8px 0', color: '#fa8c16' }}>系统帮助</h3>
                <p style={{ margin: 0, color: '#666' }}>查看使用说明和帮助文档</p>
              </ActionCard>
            </Col>
          </Row>
        </QuickActionsSection>

        {/* 运行中项目展示区域 */}
        {runningProjects.length > 0 && (
          <div style={{ marginBottom: 32 }}>
            <SectionTitle>
              <RocketOutlined />
              运行中项目 ({runningProjects.length})
            </SectionTitle>
            <Row gutter={[16, 16]}>
              {runningProjects.map(project => (
                <Col xs={24} sm={12} lg={8} xl={6} key={project.storageName}>
                  <Card 
                    size="small" 
                    style={{ 
                      borderRadius: 8,
                      border: '1px solid #fa8c16',
                      backgroundColor: '#fff7e6'
                    }}
                    onClick={() => handleRecentProjectClick(project)}
                  >
                    <div style={{ cursor: 'pointer' }}>
                      <h4 style={{ 
                        margin: '0 0 8px 0', 
                        color: '#fa8c16',
                        fontSize: 14,
                        fontWeight: 600
                      }}>
                        {project.name}
                      </h4>
                      <Progress 
                        percent={project.progress || 0} 
                        size="small"
                        strokeColor="#fa8c16"
                        style={{ marginBottom: 8 }}
                      />
                      <div style={{ 
                        display: 'flex', 
                        justifyContent: 'space-between',
                        fontSize: 12,
                        color: '#666'
                      }}>
                        <span>进度: {project.progress || 0}%</span>
                        <StatusTag color="processing" size="small">运行中</StatusTag>
                      </div>
                    </div>
                  </Card>
                </Col>
              ))}
            </Row>
          </div>
        )}

        <Row gutter={[24, 24]}>
          <Col xs={24} lg={16}>
            <SectionTitle>
              <FileTextOutlined />
              最近项目
            </SectionTitle>
            {recentProjects.length > 0 ? (
              recentProjects.map(project => (
                  <RecentProjectCard key={project.storageName} onClick={() => handleRecentProjectClick(project)} style={{ cursor: 'pointer' }}>
                  <Row justify="space-between" align="middle">
                    <Col flex="1">
                      <h4 style={{ margin: '0 0 4px 0', color: '#1976d2' }}>{project.name}</h4>
                      <p style={{ margin: '0 0 8px 0', color: '#666', fontSize: 14 }}>
                        创建时间：{project.createTime?.slice(0, 10) || '-'}
                      </p>
                      <p style={{ margin: 0, color: '#888', fontSize: 13 }}>
                        {project.remark || '暂无描述'}
                      </p>
                    </Col>
                    <Col>
                      <StatusTag color={getStatusColor(project.analysisStatus)}>
                        {getStatusText(project.analysisStatus)}
                      </StatusTag>
                    </Col>
                  </Row>
                </RecentProjectCard>
              ))
            ) : (
              <Card style={{ textAlign: 'center', color: '#999' }}>
                暂无项目，点击上方"新建分析项目"开始您的第一个项目
              </Card>
            )}
          </Col>
          
          <Col xs={24} lg={8}>
            <SectionTitle>
              <BarChartOutlined />
              系统概览
            </SectionTitle>
            <StatCard>
              <Statistic
                title="总项目数"
                value={stats.totalProjects}
                prefix={<FileTextOutlined />}
                valueStyle={{ color: '#1976d2' }}
              />
            </StatCard>
            <StatCard style={{ marginTop: 16 }}>
              <Statistic
                title="已完成"
                value={stats.completedProjects}
                suffix={`/ ${stats.totalProjects}`}
                valueStyle={{ color: '#52c41a' }}
              />
              {stats.totalProjects > 0 && (
                <Progress
                  percent={Math.round((stats.completedProjects / stats.totalProjects) * 100)}
                  strokeColor="#52c41a"
                  showInfo={false}
                  style={{ marginTop: 8 }}
                />
              )}
            </StatCard>
            <StatCard style={{ marginTop: 16 }}>
              <Statistic
                title="运行中"
                value={stats.activeProjects}
                valueStyle={{ color: '#fa8c16' }}
              />
            </StatCard>
            <StatCard style={{ marginTop: 16 }}>
              <Statistic
                title="系统状态"
                value={
                  stats.systemStatus === 'normal' ? '正常运行' :
                  stats.systemStatus === 'busy' ? '处理中' :
                  stats.systemStatus === 'error' ? '异常' : '未知'
                }
                valueStyle={{ 
                  color: stats.systemStatus === 'normal' ? '#52c41a' : 
                         stats.systemStatus === 'busy' ? '#fa8c16' : 
                         '#ff4d4f' 
                }}
              />
            </StatCard>
          </Col>
        </Row>
        </Spin>
      </StyledWorkflowContainer>
    </StyledPageBg>
  );
};

export default Dashboard; 