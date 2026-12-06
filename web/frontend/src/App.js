/*
Copyright (c) 2025 yanguangshun. All rights reserved.

本文件为前端主入口，负责全局布局、主题配置和页面路由逻辑。

作者: yanguangshun
最后修改时间: 2025-09-07
*/
import React, { useState, useEffect } from 'react';
import { Layout, Button, Menu, App as AntdApp } from 'antd';
import { LogoutOutlined, PlusOutlined, HistoryOutlined, DashboardOutlined, QuestionCircleOutlined, SettingOutlined } from '@ant-design/icons';
import styled from 'styled-components';
import Login from './components/Login';
import CompactProgressDisplay from './components/CompactProgressDisplay';
import axios from './utils/request';
import ProjectWorkflow from './pages/ProjectWorkflow';
import HistoryProjects from './pages/HistoryProjects';
import Dashboard from './pages/Dashboard';
import HelpPage from './pages/HelpPage';
import SystemConfig from './pages/SystemConfig';
import { GlobalPaddingStyle } from './styles/globalStyles';

const { Header, Content } = Layout;

const StyledLayout = styled(Layout)`
  min-height: 100vh; /* 改为最小高度，允许内容撑开 */
  background: #e3e6f0;
  display: flex;
  flex-direction: column;
  position: relative; /* 为背景定位做准备 */
`;

// 新增：项目流程页面的全屏背景
const ProjectWorkflowBackground = styled.div`
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 1;
  
  /* 上半部分：背景图区域 */
  &::before {
    content: '';
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 450px; /* 从400px增加到450px，下移50px */
    background: linear-gradient(135deg, #4a90e2 0%, #357abd 50%, #1e5f99 100%),
                url('/allbg.png') center 55%/cover;
    background-blend-mode: overlay;
    background-repeat: no-repeat;
    overflow: hidden;
    z-index: 1;
  }
  
  /* 渐变过渡区域 - 从背景图渐变到灰色 */
  &::after {
    content: '';
    position: absolute;
    top: 300px; /* 从250px增加到300px，下移50px */
    left: 0;
    right: 0;
    height: 150px; /* 150px的渐变区域 */
    background: linear-gradient(
      to bottom,
      transparent 0%,
      rgba(245, 245, 245, 0.2) 20%,
      rgba(245, 245, 245, 0.5) 40%,
      rgba(245, 245, 245, 0.8) 70%,
      #f5f5f5 100%
    );
    z-index: 3; /* 提高渐变层的z-index */
  }
`;

// 新增：下半部分纯灰色背景区域
const BottomBackground = styled.div`
  position: absolute;
  top: 450px; /* 从400px增加到450px，下移50px */
  left: 0;
  right: 0;
  bottom: 0;
  background: #f5f5f5;
  z-index: 2; /* 提高z-index，在背景图之上，渐变层之下 */
`;

// 新增：内容覆盖层
const ContentOverlay = styled.div`
  position: relative;
  z-index: 10; /* 提高z-index，确保内容在背景之上 */
  min-height: 100%; /* 改为最小高度，允许内容撑开 */
  display: flex;
  flex-direction: column;
  flex: 1; /* 填满父容器 */
`;

const StyledHeader = styled(Header).withConfig({
  shouldForwardProp: (prop) => prop !== 'transparent'
})`
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: transparent; /* 完全透明，去掉毛玻璃效果 */
  backdrop-filter: none; /* 去掉模糊效果 */
  border: none; /* 去掉边框 */
  padding: 0 24px;
  box-shadow: none; /* 去掉阴影 */
  min-height: 56px;
  margin-bottom: 2px;
  transition: all 0.3s ease;
`;

const LogoImg = styled.img`
  width: 36px;
  height: 36px;
  max-width: 36px;
  max-height: 36px;
  object-fit: contain;
  margin-right: 10px;
`;

const Logo = styled.div.withConfig({
  shouldForwardProp: (prop) => prop !== 'transparent'
})`
  display: flex;
  align-items: center;
  color: ${props => props.transparent ? '#fff' : '#1976d2'};
  font-size: 26px;
  font-weight: bold;
  margin-right: 40px;
  letter-spacing: 2px;
  padding-left: 18px;
  transition: color 0.3s ease;
  text-shadow: ${props => props.transparent ? '0 1px 2px rgba(0, 0, 0, 0.3)' : 'none'};
`;

const StyledMenu = styled(Menu)`
  background: transparent;
  border: none;
  flex: 1;
  font-size: 16px;

  /* 普通菜单项样式 */
  .ant-menu-item {
    color: rgba(255, 255, 255, 0.85) !important; /* 提高对比度，使用白色半透明 */
    font-weight: 600; /* 增加字重 */
    background: transparent !important;
    transition: all 0.3s ease;
    border-radius: 6px; /* 小圆角 */
    margin: 4px 8px; /* 统一边距 */
    height: 40px; /* 统一高度 */
    line-height: 40px;
    display: flex;
    align-items: center;
    justify-content: center;
    text-shadow: 0 1px 2px rgba(0, 0, 0, 0.2); /* 添加文字阴影增强可读性 */
    position: relative; /* 为浮起效果做准备 */
  }
  
  /* 鼠标悬停样式 */
  .ant-menu-item:hover {
    color: #fff !important;
    background: rgba(255, 255, 255, 0.25) !important; /* 半透明白色背景 */
    border-radius: 6px; /* 小圆角 */
    transform: translateY(-2px); /* 只有悬停的项目浮起 */
    box-shadow: 0 6px 16px rgba(0, 0, 0, 0.2); /* 增强阴影突出浮起效果 */
    z-index: 10; /* 确保浮起的项目在最上层 */
  }
  
  /* 选中状态样式 */
  .ant-menu-item-selected {
    color: #1976d2 !important;
    background: rgba(255, 255, 255, 0.9) !important; /* 稍微降低透明度 */
    border-radius: 6px !important; /* 小圆角，使用!important确保生效 */
    font-weight: 700;
    text-shadow: none; /* 移除文字阴影 */
    box-shadow: 0 4px 12px rgba(25, 118, 210, 0.25); /* 柔和的阴影 */
    margin: 4px 8px; /* 增加边距，不顶天立地 */
    height: 40px; /* 固定高度，不占满 */
    line-height: 40px; /* 垂直居中 */
    display: flex;
    align-items: center;
    justify-content: center;
    position: relative;
  }
  
  /* 防止悬停时其他项目晃动 */
  .ant-menu-item:not(:hover) {
    transform: translateY(0); /* 非悬停项目保持原位 */
  }
  
  .ant-menu-item-selected::after {
    border-bottom: none !important;
  }
`;

const StyledContent = styled(Content).withConfig({
  shouldForwardProp: (prop) => prop !== 'transparent'
})`
  padding: 0; /* 移除padding，让子元素完全填满 */
  margin: 2px;
  background: ${props => props.transparent ? 'transparent' : '#fff'};
  border-radius: ${props => props.transparent ? '0' : '12px'};
  box-shadow: ${props => props.transparent ? 'none' : '0 4px 16px rgba(25, 118, 210, 0.08)'};
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden; /* 确保子元素不会溢出 */
`;

// 新增：时间和退出按钮的样式
const HeaderActions = styled.div.withConfig({
  shouldForwardProp: (prop) => prop !== 'transparent'
})`
  display: flex;
  align-items: center;
  gap: 18px;
  padding-right: 32px;
  
  .time-display {
    color: ${props => props.transparent ? 'rgba(255, 255, 255, 0.9)' : '#1976d2'};
    font-weight: 500;
    font-size: 16px;
    letter-spacing: 1px;
    text-shadow: ${props => props.transparent ? '0 1px 2px rgba(0, 0, 0, 0.3)' : 'none'};
  }
  
  .logout-btn {
    background: ${props => props.transparent ? 'rgba(255, 255, 255, 0.25)' : '#1976d2'}; /* 提高初始透明度 */
    border-color: ${props => props.transparent ? 'rgba(255, 255, 255, 0.4)' : '#1976d2'}; /* 增强边框 */
    color: ${props => props.transparent ? '#fff' : '#fff'};
    backdrop-filter: ${props => props.transparent ? 'blur(10px)' : 'none'};
    height: 48px;
    padding: 0 20px;
    border-radius: 8px;
    font-size: 14px;
    font-weight: 600;
    display: flex;
    align-items: center;
    gap: 8px;
    transition: all 0.3s ease;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1); /* 添加初始阴影 */
    
    &:hover {
      background: ${props => props.transparent ? 'rgba(255, 255, 255, 0.45)' : '#1565c0'} !important; /* 悬停时更深 */
      border-color: ${props => props.transparent ? 'rgba(255, 255, 255, 0.6)' : '#1565c0'} !important; /* 边框更明显 */
      color: ${props => props.transparent ? '#1976d2' : '#fff'} !important; /* 透明模式下文字变蓝色 */
      transform: translateY(-2px); /* 增加浮起距离 */
      box-shadow: 0 6px 20px rgba(0, 0, 0, 0.25); /* 增强悬停阴影 */
    }
    
    &:focus {
      background: ${props => props.transparent ? 'rgba(255, 255, 255, 0.45)' : '#1565c0'} !important;
      border-color: ${props => props.transparent ? 'rgba(255, 255, 255, 0.6)' : '#1565c0'} !important;
      color: ${props => props.transparent ? '#1976d2' : '#fff'} !important; /* 焦点状态也保持一致 */
    }
    
    .anticon {
      font-size: 16px;
    }
  }
`;

const App = () => {
  const [isLoggedIn, setIsLoggedIn] = useState(false);
  const [selectedMenu, setSelectedMenu] = useState('dashboard');
  const [workflowKey, setWorkflowKey] = useState(Date.now());
  // 当前时间状态，用于显示系统时间
  const [currentTime, setCurrentTime] = useState('');
  // 运行中项目数据状态
  const [runningProjects, setRunningProjects] = useState([]);

  // 获取运行中项目数据
  const fetchRunningProjects = async () => {
    try {
      const response = await axios.get('/projects/running');
      if (response.data.success) {
        setRunningProjects(response.data.data || []);
      } else {
        console.error('获取运行中项目失败:', response.data.msg);
        setRunningProjects([]);
      }
    } catch (error) {
      console.error('获取运行中项目出错:', error);
      setRunningProjects([]);
    }
  };

  // 设置页面标题
  useEffect(() => {
    document.title = document.title.replace(/\s*\|.*$/, '') + " | Ph'nglui mglw'nafh Cthulhu R'lyeh wgah'nagl fhtagn.";
  }, []);

  useEffect(() => {
    const token = localStorage.getItem('token');
    if (token) {
      checkAuth(token);
    }
  }, []);

  useEffect(() => {
    const updateTime = () => {
      const now = new Date();
      const pad = n => n.toString().padStart(2, '0');
      const timeStr = `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())} ${pad(now.getHours())}:${pad(now.getMinutes())}:${pad(now.getSeconds())}`;
      setCurrentTime(timeStr);
    };
    updateTime();
    const timer = setInterval(updateTime, 1000);
    return () => clearInterval(timer);
  }, []);

  // 定期获取运行中的项目数据
  useEffect(() => {
    if (!isLoggedIn) return;
    
    // 立即获取一次数据
    fetchRunningProjects();
    
    // 每5秒更新一次运行中的项目数据
    const interval = setInterval(fetchRunningProjects, 5000);
    
    return () => clearInterval(interval);
  }, [isLoggedIn]);

  const checkAuth = async (token) => {
    try {
      await axios.get('/auth/me', {
        headers: { Authorization: `Bearer ${token}` }
      });
      setIsLoggedIn(true);
    } catch (error) {
      localStorage.removeItem('token');
      setIsLoggedIn(false);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem('token');
    setIsLoggedIn(false);
  };

  const handleHistoryProjectSelect = (storageName) => {
    setSelectedMenu('new');
    // ProjectWorkflow会自动读取sessionStorage.currentStorageName
  };

  // 处理Dashboard发起的workflow重置
  const handleWorkflowReset = () => {
    setWorkflowKey(Date.now());
  };

  const renderContent = () => {
    switch (selectedMenu) {
      case 'dashboard':
        return <Dashboard onMenuChange={setSelectedMenu} onProjectSelect={handleHistoryProjectSelect} onWorkflowReset={handleWorkflowReset} />;
      case 'new':
        return <ProjectWorkflow key={workflowKey} />;
      case 'history':
        return <HistoryProjects onProjectSelect={handleHistoryProjectSelect} />;
      case 'help':
        return <HelpPage />;
      case 'system':
        return <SystemConfig />;
      default:
        return <Dashboard onMenuChange={setSelectedMenu} onProjectSelect={handleHistoryProjectSelect} onWorkflowReset={handleWorkflowReset} />;
    }
  };

  const menuItems = [
    { key: 'dashboard', icon: <DashboardOutlined />, label: '主控面板' },
    { key: 'new', icon: <PlusOutlined />, label: '新建项目' },
    { key: 'history', icon: <HistoryOutlined />, label: '历史项目' },
    { key: 'system', icon: <SettingOutlined />, label: '系统配置' },
    { key: 'help', icon: <QuestionCircleOutlined />, label: '帮助文档' },
  ];

  if (!isLoggedIn) {
    return (
      <AntdApp>
        <Login onLoginSuccess={() => setIsLoggedIn(true)} />
      </AntdApp>
    );
  }

  return (
    <AntdApp>
      <StyledLayout>
      <GlobalPaddingStyle />
      
      {/* 全局背景：所有页面都显示背景 */}
      <ProjectWorkflowBackground />
      <BottomBackground />
      
      <ContentOverlay>
        <StyledHeader transparent={true}>
          <Logo transparent={true}>
            <LogoImg src="/ai-logo.png" alt="logo" />
            GraphMind
          </Logo>
          <StyledMenu
            theme="dark"
            mode="horizontal"
            selectedKeys={[selectedMenu]}
            onClick={({ key }) => {
              if (key === 'new') {
                window.sessionStorage.removeItem('currentStorageName');
                setWorkflowKey(Date.now());
              }
              if (key === 'history') {
                // 只有点击历史页面菜单时才清空，避免从历史页面选择项目时被清空
                window.sessionStorage.removeItem('currentStorageName');
              }
              setSelectedMenu(key);
            }}
            items={menuItems}
          />
          <HeaderActions transparent={true}>
            <CompactProgressDisplay runningProjects={runningProjects} />
            <Button
              type="primary"
              icon={<LogoutOutlined />}
              onClick={handleLogout}
              className="logout-btn"
            >
              退出登录
            </Button>
          </HeaderActions>
        </StyledHeader>
        <StyledContent transparent={true}>
          {renderContent()}
        </StyledContent>
      </ContentOverlay>
    </StyledLayout>
    </AntdApp>
  );
};

export default App; 