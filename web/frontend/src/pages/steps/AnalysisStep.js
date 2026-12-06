/*
Copyright (c) 2025 yanguangshun. All rights reserved.

本文件为数据分析步骤页面，负责分析任务的执行与结果展示。

作者: yanguangshun
最后修改时间: 2025-09-07
*/
import React, { useEffect, useState } from 'react';
import styled from 'styled-components';
import { Button, message, Spin, Progress, Tooltip, Switch, Space } from 'antd';
import { PlayCircleOutlined, CheckCircleOutlined, SyncOutlined, DeleteOutlined, CloudServerOutlined, DisconnectOutlined, ArrowUpOutlined } from '@ant-design/icons';
import axios, { baseURL } from '../../utils/request';
import { fetchProjectInfo, updateProjectInfoByStep, extractAnalysisInfo, extractBasicInfo, getStepData } from '../../utils/projectInfo';

// 使用标准化的样式组件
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

const SectionTitleBox = styled.div`
  width: 100%;
  border: 1.5px dashed #bfaaff;
  border-radius: 8px;
  margin: 18px 0 8px 0;
  background: #faf8ff;
  display: flex;
  align-items: center;
`;

const SectionTitle = styled.div`
  font-size: 16px;
  font-weight: 700;
  color: #8445c8;
  display: flex;
  align-items: center;
  text-align: left;
  &::before {
    content: '';
    display: inline-block;
    width: 5px;
    height: 1.2em;
    background: #8445c8;
    border-radius: 3px;
    margin-right: 12px;
  }
`;

const ProjectInfoBox = styled.div`
  width: 100%;
  background: #f8fafd;
  border: 1px solid #e3e6f0;
  border-radius: 6px;
  padding: 16px 20px;
  margin: 8px 0;
  display: flex;
  justify-content: space-between;
  align-items: center;
`;

const ProjectInfoText = styled.div`
  font-size: 16px;
  color: #263159;
  font-weight: 600;
  display: flex;
  align-items: center;
  gap: 8px;
  .project-path {
    color: #8445c8;
    font-weight: 700;
    font-size: 18px;
  }
  .status-icon {
    color: #52c41a;
    font-size: 18px;
  }
`;

const AnalysisControlBox = styled.div`
  width: 100%;
  background: #f8fafd;
  border: 1px solid #e3e6f0;
  border-radius: 6px;
  padding: 16px 20px;
  margin: 8px 0;
  display: flex;
  justify-content: space-between;
  align-items: center;
`;

const AnalysisStatus = styled.div`
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 16px;
  color: #263159;
  font-weight: 600;
`;

const StatusIndicator = styled.div`
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 12px;
  border-radius: 20px;
  background: ${props => {
    switch (props.status) {
      case 'running': return '#e6f7ff';
      case 'done': return '#f6ffed';
      case 'error': return '#fff2f0';
      default: return '#fafafa';
    }
  }};
  border: 1px solid ${props => {
    switch (props.status) {
      case 'running': return '#91d5ff';
      case 'done': return '#b7eb8f';
      case 'error': return '#ffccc7';
      default: return '#d9d9d9';
    }
  }};
  color: ${props => {
    switch (props.status) {
      case 'running': return '#1890ff';
      case 'done': return '#52c41a';
      case 'error': return '#ff4d4f';
      default: return '#666';
    }
  }};
  .status-icon {
    font-size: 16px;
  }
  .status-text {
    font-size: 14px;
    font-weight: 600;
  }
`;

const ResultBox = styled.div`
  margin: 8px 0 0 0;
  min-height: 300px;
  max-height: 400px;
  width: 100%;
  border: 1px solid #e3e6f0;
  border-radius: 6px;
  background: #f7f8fa;
  padding: 16px 20px;
  display: flex;
  flex-direction: column;
  font-size: 14px;
  color: #263159;
  overflow: hidden;
  line-height: 1.6;
`;

const LogHeader = styled.div`
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
  padding-bottom: 8px;
  border-bottom: 1px solid #e3e6f0;
`;

const LogTitle = styled.div`
  font-size: 16px;
  font-weight: 700;
  color: #8445c8;
  display: flex;
  align-items: center;
  gap: 8px;
`;

const LogContent = styled.div`
  flex: 1;
  font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
  font-size: 13px;
  line-height: 1.8;
  white-space: pre-wrap;
  word-break: break-word;
  color: #2c3e50;
  overflow-y: auto;
  overflow-x: hidden;
  min-height: 0;
  
  /* 日志行样式 */
  .log-line {
    margin: 1px 0;
    padding: 3px 6px;
    border-radius: 3px;
    transition: background-color 0.2s ease;
    
    &:hover {
      background-color: #f8f9fa;
    }
  }
  
  /* 不同类型日志的背景色 */
  .log-error {
    background-color: #fff5f5;
    border-left: 3px solid #f56565;
    padding-left: 8px;
  }
  
  .log-success {
    background-color: #f0fff4;
    border-left: 3px solid #48bb78;
    padding-left: 8px;
  }
  
  .log-warning {
    background-color: #fffbf0;
    border-left: 3px solid #faad14;
    padding-left: 8px;
  }
  
  .log-non-fatal-error {
    background-color: #fff7f0;
    border-left: 3px solid #ff9c6e;
    padding-left: 8px;
    opacity: 0.8;
  }
  
  .log-default {
    /* 默认样式 */
  }
  
  /* 保留的旧样式（兼容性） */
  .progress-bar {
    font-family: monospace;
    background: #f0f8ff;
    padding: 2px 6px;
    border-radius: 3px;
    display: inline-block;
    margin: 0 8px;
    border: 1px solid #e1e8ed;
  }
  
  .timestamp {
    color: #8c8c8c;
    font-size: 11px;
  }
  
  .emoji {
    font-size: 14px;
    margin-right: 6px;
  }
`;

const EmptyState = styled.div`
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 200px;
  color: #8c8c8c;
  font-size: 16px;
  .empty-icon {
    font-size: 48px;
    color: #d9d9d9;
    margin-bottom: 16px;
  }
`;

const Footer = styled.div`
  display: flex;
  justify-content: center;
  margin-top: 24px;
  width: 100%;
`;

const StyledButton = styled(Button)`
  background: #8445c8;
  border: none;
  color: #fff;
  font-weight: bold;
  border-radius: 8px;
  padding: 0 24px;
  height: 40px;
  font-size: 14px;
  display: flex;
  align-items: center;
  gap: 8px;
  &:hover, &:focus {
    background: #6d2fa7 !important;
    color: #fff !important;
  }
  &:disabled {
    background: #e3eafe !important;
    color: #bfaaff !important;
  }
`;

const PrimaryButton = styled(Button)`
  background: #8445c8;
  border: none;
  color: #fff;
  font-weight: bold;
  border-radius: 6px;
  width: 300px;
  height: 38px;
  font-size: 13px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  &:hover, &:focus {
    background: #6d2fa7 !important;
    color: #fff !important;
  }
`;

const ProgressBox = styled.div`
  margin: 12px 0;
  padding: 12px 16px;
  background: #f0f8ff;
  border: 1px solid #bae7ff;
  border-radius: 6px;
`;

const SmoothProgress = styled(Progress)`
  .ant-progress-bg {
    transition: width 0.4s !important;
  }
  
  .ant-progress-text {
    transition: all 0.4s ease-out;
  }
`;

// 从日志消息中提取时间戳
const extractLogTimestamp = (message) => {
  // 匹配时间戳格式: 2025-09-05 14:22:36,778
  const timestampMatch = message.match(/(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}),?\d*/);
  if (timestampMatch) {
    try {
      // 解析时间戳，注意处理毫秒部分
      const timestampStr = timestampMatch[1];
      return new Date(timestampStr).getTime();
    } catch (e) {
      return null;
    }
  }
  return null;
};

// 日志分析辅助函数
const analyzeLogMessage = (message) => {
  const result = {
    progress: null,
    isComplete: false,
    isError: false,
    step: null,
    isCurrentSession: true // 后端已基于固定标识过滤，所有日志都是当前会话
  };
  
  // 提取进度条信息（历史日志的进度信息仍可参考）
  const progressMatch = message.match(/\[█*░*\]\s*([\d.]+)%/);
  if (progressMatch) {
    result.progress = parseFloat(progressMatch[1]);
  }
  
  // 检查完成状态 - 只有当前会话的完成状态才有效
  if (result.isCurrentSession && message.includes('✅') && (message.includes('索引构建成功') || message.includes('数据分析完成'))) {
    result.isComplete = true;
    result.progress = 100;
  }
  
  // 检查错误状态 - 只有当前会话的致命错误才有效
  if (result.isCurrentSession) {
    // 致命错误模式 - 这些才会真正停止分析流程
    const fatalErrorPatterns = [
      '索引构建失败',
      '分析流程终止',
      '无法继续执行',
      '系统错误',
      '配置错误',
      '权限错误',
      'CRITICAL',
      'FATAL'
    ];
    
    // 非致命错误模式 - 这些不应该停止流程，只是记录问题
    const nonFatalErrorPatterns = [
      '跳过异常',
      '文档解析失败',
      '部分数据处理失败',
      '警告',
      'WARNING',
      '连接超时',
      '重试中'
    ];
    
    // 先检查是否是非致命错误
    const isNonFatalError = nonFatalErrorPatterns.some(pattern => 
      message.includes(pattern)
    );
    
    // 只有在非非致命错误的情况下，再检查是否是致命错误
    if (!isNonFatalError) {
      const isFatalError = fatalErrorPatterns.some(pattern => 
        message.includes(pattern)
      );
      
      // 或者检查传统的错误标识，但排除已知的非致命情况
      const hasTraditionalErrorMarkers = (
        message.includes('❌') || 
        message.includes('失败') || 
        message.includes('ERROR')
      ) && !message.includes('[跳过异常]') && !message.includes('部分失败');
      
      result.isError = isFatalError || hasTraditionalErrorMarkers;
    }
  }
  
  // 提取步骤信息
  if (message.includes('🚀') && message.includes('...')) {
    result.step = 'starting';
  } else if (message.includes('✅') && message.includes('耗时')) {
    result.step = 'completed';
  }
  
  return result;
};

// 移除了基于日志内容的进度推断逻辑，改为与顶部进度条完全一致的简单逻辑

// 格式化日志显示并添加颜色
const formatLogForDisplay = (logText) => {
  if (!logText) return '';
  
  return logText.split('\n').map((line, index) => {
    // 跳过空行
    if (!line.trim()) return '';
    
    let formattedLine = line;
    let lineClass = 'log-default';
    
    // HTML转义函数
    const escapeHtml = (text) => {
      return text
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#039;');
    };
    
    // 先转义HTML，防止注入
    formattedLine = escapeHtml(formattedLine);
    
    // 1. 时间戳部分 - 灰色
    formattedLine = formattedLine.replace(
      /(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2},\d{3})/g, 
      '<span style="color: #888; font-size: 12px;">$1</span>'
    );
    
    // 2. 日志级别 - 不同颜色
    formattedLine = formattedLine.replace(
      /(DEBUG|INFO|WARNING|ERROR|CRITICAL)/g,
      (match, level) => {
        const colors = {
          'DEBUG': '#6c757d',
          'INFO': '#0066cc', 
          'WARNING': '#ff8c00',
          'ERROR': '#dc3545',
          'CRITICAL': '#8b0000'
        };
        return `<span style="color: ${colors[level]}; font-weight: bold;">${level}</span>`;
      }
    );
    
    // 3. 模块名称 - 蓝绿色 (匹配azathoth.开头的模块)
    formattedLine = formattedLine.replace(
      /(azathoth\.[a-zA-Z0-9_.]+)/g,
      '<span style="color: #20b2aa; font-weight: 500;">$1</span>'
    );
    
    // 4. 请求ID - 紫色
    formattedLine = formattedLine.replace(
      /\[([a-f0-9]{8})\]/g,
      '<span style="color: #9c27b0; font-weight: 500;">[$1]</span>'
    );
    
    // 5. LLM相关信息 - 特殊处理
    formattedLine = formattedLine.replace(
      /(🤖\s*LLM调用)/g,
      '<span style="color: #4caf50; font-weight: bold;">$1</span>'
    );
    
    formattedLine = formattedLine.replace(
      /(🌐\s*HTTP\s*Request)/g,
      '<span style="color: #2196f3; font-weight: bold;">$1</span>'
    );
    
    // 6. HTTP状态码 - 绿色
    formattedLine = formattedLine.replace(
      /(HTTP\/\d\.\d\s+200\s+OK)/g,
      '<span style="color: #4caf50; font-weight: bold;">$1</span>'
    );
    
    // 7. 时间相关 - 橙色
    formattedLine = formattedLine.replace(
      /(耗时:\s*[\d.]+s)/g,
      '<span style="color: #ff6b35; font-weight: 500;">$1</span>'
    );
    
    // 8. Token数量 - 橙色
    formattedLine = formattedLine.replace(
      /(tokens:\s*\d+)/g,
      '<span style="color: #ff6b35; font-weight: 500;">$1</span>'
    );
    
    // 9. URL - 深蓝色
    formattedLine = formattedLine.replace(
      /(https?:\/\/[^\s"]+)/g,
      '<span style="color: #1976d2; text-decoration: underline;">$1</span>'
    );
    
    // 10. 数字 - 橙色
    formattedLine = formattedLine.replace(
      /(\d+\.?\d*%|\b\d+\.\d+\b)/g,
      '<span style="color: #ff6b35; font-weight: 500;">$1</span>'
    );
    
    // 行类型判断 - 更精确的错误分类
    if (line.includes('CRITICAL') || line.includes('FATAL') || 
        line.includes('索引构建失败') || line.includes('分析流程终止')) {
      lineClass = 'log-error'; // 致命错误 - 红色
    } else if (line.includes('[跳过异常]') || line.includes('部分失败')) {
      lineClass = 'log-non-fatal-error'; // 非致命错误 - 橙红色，透明度较低
    } else if (line.includes('WARNING') || line.includes('警告')) {
      lineClass = 'log-warning'; // 警告 - 黄色
    } else if (line.includes('ERROR') || line.includes('Exception') || 
               line.includes('Traceback') || line.includes('❌')) {
      // 普通错误，需要进一步判断是否致命
      if (line.includes('文档解析失败') || line.includes('连接超时') || 
          line.includes('重试中') || line.includes('部分数据处理失败')) {
        lineClass = 'log-non-fatal-error';
      } else {
        lineClass = 'log-error';
      }
    } else if (line.includes('成功') || line.includes('完成') || 
               line.includes('SUCCESS') || line.includes('✅')) {
      lineClass = 'log-success'; // 成功 - 绿色
    }
    
    return `<div class="log-line ${lineClass}" key="${index}">${formattedLine}</div>`;
  }).join('');
};

const AnalysisStep = ({ onNext }) => {
  const storageName = window.sessionStorage.getItem('currentStorageName');
  const [info, setInfo] = useState(null);
  const [loading, setLoading] = useState(false);
  const [analysisResult, setAnalysisResult] = useState('');
  const [analysisDone, setAnalysisDone] = useState(false);
  const [analysisProgress, setAnalysisProgress] = useState(0);
  const [completeLoading, setCompleteLoading] = useState(false);
  const [forceRebuild, setForceRebuild] = useState(false);
  const [taskId, setTaskId] = useState(null);
  const [currentTask, setCurrentTask] = useState(null);
  const [checkingTask, setCheckingTask] = useState(false);
  const logContentRef = React.useRef(null);
  const [autoScroll, setAutoScroll] = useState(true); // 控制是否自动滚动
  const [showBackToBottom, setShowBackToBottom] = useState(false); // 控制回到底部按钮显示
  // sessionStartTime 已移除 - 现在使用业务日志系统启动标识来定位日志开始位置
  const [hasNonFatalErrors, setHasNonFatalErrors] = useState(false); // 是否有非致命错误
  const [errorCount, setErrorCount] = useState(0); // 非致命错误计数

  // 简化进度更新逻辑 - 与顶部进度条完全一致
  const updateBackendProgress = (backendProgress) => {
    // 直接使用后端进度，和顶部进度条逻辑完全一致
    const validProgress = (typeof backendProgress === 'number' && backendProgress >= 0 && backendProgress <= 100) 
      ? backendProgress 
      : 0;
    
    console.log(`[进度更新] 后端进度: ${backendProgress}% (类型: ${typeof backendProgress}), 设置进度为: ${validProgress}%`);
    
    // 如果后端进度无效，不要重置为0，保持当前进度
    if (typeof backendProgress === 'number' && backendProgress >= 0 && backendProgress <= 100) {
      setAnalysisProgress(backendProgress);
    } else {
      console.warn(`[进度更新] 后端进度无效: ${backendProgress}, 保持当前进度不变`);
    }
  };

  // 检查项目是否有后台分析任务运行
  const checkBackgroundTask = async () => {
    if (!storageName) return;
    
    setCheckingTask(true);
    try {
      const token = localStorage.getItem('token');
      const response = await axios.get(`/projects/${storageName}/tasks`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      
      if (response.data && response.data.success) {
        const tasks = response.data.data.tasks;
        
        // 查找正在运行或待处理的任务
        const runningTask = tasks.find(task => 
          task.status === 'running' || task.status === 'pending'
        );
        
        if (runningTask) {
          console.log('发现正在运行的后台任务:', runningTask);
          setCurrentTask(runningTask);
          setTaskId(runningTask.id);
          setLoading(runningTask.status === 'running');
          setAnalysisProgress(runningTask.progress || 0);
          
          // 如果是运行中任务，开始监控日志
          if (runningTask.status === 'running') {
            startTaskMonitoring(runningTask.id);
          }
          
          return true;
        }
        
        // 检查最近完成的任务
        const completedTasks = tasks.filter(task => 
          task.status === 'completed'
        ).sort((a, b) => new Date(b.completed_at) - new Date(a.completed_at));
        
        if (completedTasks.length > 0) {
          const latestTask = completedTasks[0];
          setCurrentTask(latestTask);
          setTaskId(latestTask.id);
          setAnalysisDone(true);
          setAnalysisProgress(100);
          
          // 只获取已完成任务的日志，不使用流式连接
          await getTaskLogs(latestTask.id);
          
        }
      }
    } catch (error) {
      console.error('检查后台任务失败:', error);
    } finally {
      setCheckingTask(false);
    }
    
    return false;
  };

  // 获取任务日志
  const getTaskLogs = async (taskId) => {
    try {
      const token = localStorage.getItem('token');
      const response = await axios.get(`/tasks/${taskId}`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      
      if (response.data && response.data.success && response.data.data.result) {
        setAnalysisResult(response.data.data.result);
      }
    } catch (error) {
      console.error('获取任务日志失败:', error);
    }
  };

  // 开始监控任务状态和日志
  const startTaskMonitoring = (taskId) => {
    // 清理之前的定时器和EventSource
    if (monitorIntervalRef.current) {
      clearInterval(monitorIntervalRef.current);
    }
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
      eventSourceRef.current = null;
    }
    
    // 启动实时日志流连接
    console.log(`启动实时日志流连接: /api/projects/analyze/stream?projectName=${storageName}`);
    const eventSource = new EventSource(`/api/projects/analyze/stream?projectName=${storageName}`);
    eventSourceRef.current = eventSource;
    
    eventSource.onmessage = (event) => {
      const data = event.data;
      console.log('收到实时日志:', data);
      
      // 添加日志内容到显示区域
      setAnalysisResult(prev => prev + data + '\n');
      
      // 自动滚动到底部
      if (autoScroll) {
        setTimeout(() => {
          const element = document.querySelector('.analysis-log-content');
          if (element) {
            element.scrollTop = element.scrollHeight;
          }
        }, 100);
      }
    };
    
    eventSource.onerror = (error) => {
      console.error('实时日志连接错误:', error);
      if (eventSourceRef.current) {
        eventSourceRef.current.close();
        eventSourceRef.current = null;
      }
    };
    
    monitorIntervalRef.current = setInterval(async () => {
      try {
        const token = localStorage.getItem('token');
        const response = await axios.get(`/tasks/${taskId}`, {
          headers: { 'Authorization': `Bearer ${token}` }
        });
        
        if (response.data && response.data.success) {
          const task = response.data.data;
          setCurrentTask(task);
          
          // 使用新的后端进度更新函数
          const backendProgress = task.progress || 0;
          updateBackendProgress(backendProgress);
          
          // 更新日志内容 - 只有在没有EventSource连接时才从数据库获取日志
          if (task.result && !eventSourceRef.current) {
            setAnalysisResult(task.result);
            // 不再进行日志分析推断，完全依赖后端进度
          }
          
          // 检查任务是否完成
          if (task.status === 'completed') {
            setLoading(false);
            setAnalysisDone(true);
            setAnalysisProgress(100);
            
            // 清理监控定时器和EventSource
            if (monitorIntervalRef.current) {
              clearInterval(monitorIntervalRef.current);
              monitorIntervalRef.current = null;
            }
            if (eventSourceRef.current) {
              eventSourceRef.current.close();
              eventSourceRef.current = null;
            }
            
            // 更新项目状态
            updateProjectInfoByStep(storageName, 'analysis', {
              analysisStatus: 'done',
              analysisTime: new Date().toISOString(),
              resultPath: `project/${storageName}/output/analysis.json`
            }, 'ready').catch(console.error);
            
            message.success('分析已完成！');
          } else if (task.status === 'failed') {
            setLoading(false);
            
            // 清理监控定时器和EventSource
            if (monitorIntervalRef.current) {
              clearInterval(monitorIntervalRef.current);
              monitorIntervalRef.current = null;
            }
            if (eventSourceRef.current) {
              eventSourceRef.current.close();
              eventSourceRef.current = null;
            }
            
            // 更新项目状态为失败
            updateProjectInfoByStep(storageName, 'analysis', {
              analysisStatus: 'error',
              analysisTime: new Date().toISOString(),
              resultPath: null
            }, 'ready').catch(console.error);
            
            message.error(`分析失败: ${task.error_message || '未知错误'}`);
          }
        }
      } catch (error) {
        console.error('监控任务状态失败:', error);
        if (monitorIntervalRef.current) {
          clearInterval(monitorIntervalRef.current);
          monitorIntervalRef.current = null;
        }
      }
    }, 3000); // 每3秒检查一次
  };

  useEffect(() => {
    if (storageName) {
      fetchInfo();
      // 检查是否有后台任务在运行
      checkBackgroundTask();
    }
    // eslint-disable-next-line
  }, [storageName]);

  // 确保初始状态为启用自动滚动
  useEffect(() => {
    setAutoScroll(true);
  }, []);

  // 清理资源
  useEffect(() => {
    // 组件卸载时清理定时器
    return () => {
      if (monitorIntervalRef.current) {
        clearInterval(monitorIntervalRef.current);
        monitorIntervalRef.current = null;
      }
    };
  }, []);

  // 存储监控定时器引用
  const monitorIntervalRef = React.useRef(null);
  // 存储EventSource引用
  const eventSourceRef = React.useRef(null);

  // 自动滚动到日志底部
  const scrollToBottom = () => {
    if (logContentRef.current) {
      const element = logContentRef.current;
      // 直接设置scrollTop，确保滚动到底部
      element.scrollTop = element.scrollHeight;
    }
  };

  // 检测用户是否手动滚动
  const handleScroll = () => {
    if (logContentRef.current) {
      const element = logContentRef.current;
      const isAtBottom = element.scrollHeight - element.scrollTop - element.clientHeight < 20;
      console.log('滚动检测:', {
        scrollHeight: element.scrollHeight,
        scrollTop: element.scrollTop,
        clientHeight: element.clientHeight,
        isAtBottom,
        distance: element.scrollHeight - element.scrollTop - element.clientHeight
      });
      
      setAutoScroll(isAtBottom);
      
      // 防抖设置按钮显示状态
      setTimeout(() => {
        setShowBackToBottom(!isAtBottom);
      }, 200);
    }
  };

  // 监听analysisResult变化，智能自动滚动
  useEffect(() => {
    if (analysisResult && analysisResult.trim().length > 0) {
      // 不再进行日志分析推断，进度完全依赖后端任务系统
      
      // 自动滚动逻辑
      if (autoScroll) {
        const timer = setTimeout(() => {
          if (logContentRef.current) {
            const element = logContentRef.current;
            element.scrollTop = element.scrollHeight;
            console.log('自动滚动到底部:', element.scrollHeight, 'autoScroll:', autoScroll);
          }
        }, 100);
        
        return () => clearTimeout(timer);
      }
    }
  }, [analysisResult, autoScroll]);

  // 强制滚动到底部的函数（忽略autoScroll状态）
  const forceScrollToBottom = () => {
    setAutoScroll(true);
    setShowBackToBottom(false);
    scrollToBottom();
  };

  // 已移除：checkBackgroundTask 函数，不再需要检查后台任务

  // 已移除：reconnectToBackgroundTask 函数，不再需要重连后台任务

  const fetchInfo = async () => {
    try {
      const latestInfo = await fetchProjectInfo(storageName);
      setInfo(latestInfo);
      
      // 提取数据分析信息
      const analysisInfo = extractAnalysisInfo(latestInfo?.data);
      
      if (analysisInfo.analysisStatus === 'done') {
        setAnalysisDone(true);
        setAnalysisProgress(100);
        // 任务完成时不清空日志，保留已有的日志内容
      } else if (analysisInfo.analysisStatus === 'running') {
        // 运行中时不重置进度，保持当前进度或从任务状态获取
        // setAnalysisProgress(0); // 移除这行，避免进度重置
        // 运行中时也不覆盖日志内容
      } else {
        setAnalysisDone(false);
        // 只有在未开始状态才清空日志
        if (!analysisResult) {
          setAnalysisResult('');
        }
        setAnalysisProgress(0);
      }
    } catch (e) {
      console.error('[AnalysisStep] fetchInfo error:', e);
      setInfo(null);
    }
  };

  // 已移除：转入后台处理逻辑
  // 现在任务直接在前台流式执行，无需后台转换

  const handleStartAnalysis = async () => {
    setLoading(true);
    setAnalysisResult('');
    setAnalysisDone(false);
    setHasNonFatalErrors(false);
    setErrorCount(0);
    setAnalysisProgress(0);
    setCurrentTask(null);
    
    console.log('[任务开始] 重置所有进度状态为0');
    
    try {
      // 提交任务到后台调度系统
      const token = localStorage.getItem('token');
      const taskData = {
        project_name: storageName,
        method: "standard",
        is_update_run: false,
        memory_profile: false,
        cache: !forceRebuild, // 根据forceRebuild设置缓存
        dry_run: false,
        skip_validation: false,
        force_rebuild: forceRebuild,
        priority: 0
      };
      
      console.log('提交分析任务到后台:', taskData);
      
      const response = await axios.post('/tasks/submit', taskData, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      
      if (response.data && response.data.success) {
        const task = response.data.data;
        console.log('任务提交成功:', task);
        
        setTaskId(task.id);
        setCurrentTask(task);
        message.success('分析任务已提交到后台队列');
        
        // 更新项目分析状态为进行中
        await updateProjectInfoByStep(storageName, 'analysis', {
          analysisStatus: 'running',
          analysisTime: new Date().toISOString(),
          resultPath: null
        }, 'ready');
        
        // 开始监控任务状态
        startTaskMonitoring(task.id);
        
      } else {
        throw new Error(response.data?.message || '任务提交失败');
      }
      
    } catch (error) {
      console.error('提交分析任务失败:', error);
      setLoading(false);
      
      let errorMessage = '任务提交失败';
      if (error.response?.data?.error) {
        errorMessage = error.response.data.error;
      } else if (error.message) {
        errorMessage = error.message;
      }
      
      message.error(errorMessage);
      
      // 更新分析状态为错误
      updateProjectInfoByStep(storageName, 'analysis', {
        analysisStatus: 'error',
        analysisTime: new Date().toISOString(),
        resultPath: null
      }, 'ready').catch(console.error);
    }
  };

  // 完成分析按钮处理函数
  const handleCompleteAnalysis = async () => {
    if (!storageName) return;
    setCompleteLoading(true);
    
    try {
      // 1. 确保分析状态为完成（不记录日志）
      const updateAnalysisResult = await updateProjectInfoByStep(storageName, 'analysis', {
        analysisStatus: 'done',
        analysisTime: new Date().toISOString(),
        resultPath: `project/${storageName}/output/analysis.json`
        // 移除日志记录，避免破坏数据结构
      }, 'completed');
      
      if (updateAnalysisResult && updateAnalysisResult.success) {
        
        // 2. 同步更新result状态为completed
        const updateResultResult = await updateProjectInfoByStep(storageName, 'result', {
          status: 'completed'
        }, 'completed');
        
        if (updateResultResult && updateResultResult.success) {
          message.success('分析已完成，结果状态已更新');
          // 调用 onNext 跳转到下一步
          if (onNext) {
            onNext();
          }
        } else {
          console.warn('[AnalysisStep] 结果步骤状态更新失败:', updateResultResult);
          message.warning('分析完成，但结果状态更新失败');
          // 即使结果状态更新失败，也允许跳转到下一步
          if (onNext) {
            onNext();
          }
        }
      } else {
        console.warn('[AnalysisStep] 分析步骤状态更新失败:', updateAnalysisResult);
        message.error('分析状态更新失败');
      }
    } catch (e) {
      console.error('[AnalysisStep] 完成分析时发生异常:', e);
      message.error('完成分析时发生异常');
    } finally {
      setCompleteLoading(false);
    }
  };

  // 分析完成后，点击"下一步"的处理（保留原有逻辑作为备用）
  const handleNext = async () => {
    try {
      // 确保分析状态为完成（不记录日志）
      await updateProjectInfoByStep(storageName, 'analysis', {
        analysisStatus: 'done',
        analysisTime: new Date().toISOString(),
        resultPath: `project/${storageName}/output/analysis.json`
        // 移除日志记录，避免破坏数据结构
      }, 'completed');
    } catch (e) {
      console.error('更新分析状态失败:', e);
    }
    
    // 跳转到分析结果页面，统一用 onNext 回调（如未传递则不跳转）
    if (onNext) {
      onNext();
    }
  };

  // 提取基本信息和框架信息用于显示项目目录
  const basicInfo = extractBasicInfo(info?.data);
  const frameworkInfo = info?.data ? getStepData(info.data, 'framework') : null;
  const analysisInfo = extractAnalysisInfo(info?.data);

  // 获取分析状态
  const getAnalysisStatus = () => {
    if (loading) return 'running';
    if (currentTask) return currentTask.status;
    return analysisInfo?.analysisStatus || 'waiting';
  };

  const getStatusText = (status) => {
    switch (status) {
      case 'pending': return '队列中';
      case 'running': return '分析中';
      case 'completed': return '已完成';
      case 'failed': return '分析失败';
      case 'cancelled': return '已取消';
      case 'done': return '已完成';
      case 'error': return '分析失败';
      default: return '等待开始';
    }
  };

  const getStatusIcon = (status) => {
    switch (status) {
      case 'pending': return <SyncOutlined className="status-icon" style={{ color: '#faad14' }} />;
      case 'running': return <SyncOutlined spin className="status-icon" style={{ color: '#1890ff' }} />;
      case 'completed': return <CheckCircleOutlined className="status-icon" style={{ color: '#52c41a' }} />;
      case 'failed': return <CheckCircleOutlined className="status-icon" style={{ color: '#ff4d4f' }} />;
      case 'cancelled': return <DisconnectOutlined className="status-icon" style={{ color: '#8c8c8c' }} />;
      case 'done': return <CheckCircleOutlined className="status-icon" style={{ color: '#52c41a' }} />;
      case 'error': return <CheckCircleOutlined className="status-icon" style={{ color: '#ff4d4f' }} />;
      default: return <PlayCircleOutlined className="status-icon" />;
    }
  };

  return (
    <Card>
      <ContentBox>
        <SectionTitleBox>
          <SectionTitle>项目信息</SectionTitle>
        </SectionTitleBox>
        <ProjectInfoBox>
          <ProjectInfoText>
            <span>项目名称：</span>
            <span className="project-path">
              {basicInfo?.name ? (
                <>
                  {basicInfo.name}
                  <span style={{ color: '#666', marginLeft: '8px' }}>
                    ({frameworkInfo?.projectRoot || `project/${storageName}`})
                  </span>
                </>
              ) : (
                <span style={{ color: '#aaa' }}>未获取到</span>
              )}
            </span>
            {basicInfo?.name && <CheckCircleOutlined className="status-icon" />}
          </ProjectInfoText>
        </ProjectInfoBox>

        <SectionTitleBox>
          <SectionTitle>分析控制</SectionTitle>
        </SectionTitleBox>
        <AnalysisControlBox>
          <div style={{ 
            display: 'flex', 
            justifyContent: 'space-between', 
            alignItems: 'center', 
            width: '100%',
            minHeight: '80px'
          }}>
            {/* 左侧：按钮和开关同行排列 */}
            <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
              <StyledButton 
                type="primary" 
                onClick={handleStartAnalysis} 
                loading={loading || checkingTask} 
                disabled={loading || checkingTask || !frameworkInfo?.projectRoot}
                style={{ minWidth: '140px' }}
              >
                {checkingTask ? <SyncOutlined spin /> : (forceRebuild ? <DeleteOutlined /> : <PlayCircleOutlined />)}
                {checkingTask ? '检查中...' : (forceRebuild ? '重新分析' : '开始分析')}
              </StyledButton>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '13px', color: '#666' }}>
                <Switch 
                  checked={forceRebuild}
                  onChange={setForceRebuild}
                  size="small"
                  disabled={loading}
                />
                <Tooltip title={forceRebuild ? "将清理旧结果，重新完整分析" : "智能缓存模式，快速复用已有结果"}>
                  <span style={{ cursor: 'help', whiteSpace: 'nowrap' }}>
                    {forceRebuild ? '🗑️ 强制重新分析' : '⚡ 智能缓存模式'}
                  </span>
                </Tooltip>
              </div>
            </div>
            
            {/* 中间：进度条和任务状态 */}
            <div style={{ flex: 1, margin: '0 16px', display: 'flex', flexDirection: 'column', alignItems: 'flex-start' }}>
              <div style={{ width: '300px', textAlign: 'center' }}>
                <SmoothProgress 
                  percent={analysisProgress} 
                  status={analysisDone ? "success" : (loading ? "active" : "normal")}
                  strokeColor={{
                    '0%': '#108ee9',
                    '100%': '#87d068',
                  }}
                  showInfo={true}
                />
              </div>
              {/* 任务状态显示 */}
              {currentTask && (
                <div style={{ 
                  marginTop: '8px', 
                  fontSize: '12px', 
                  color: '#666', 
                  display: 'flex', 
                  alignItems: 'center', 
                  gap: '8px'
                }}>
                  <CloudServerOutlined style={{ color: '#8445c8' }} />
                  <span>任务ID: {currentTask.id.substring(0, 12)}...</span>
                  <StatusIndicator status={currentTask.status}>
                    {getStatusIcon(currentTask.status)}
                    <span className="status-text">{getStatusText(currentTask.status)}</span>
                  </StatusIndicator>
                  {currentTask.created_at && (
                    <span style={{ color: '#999' }}>
                      创建于: {new Date(currentTask.created_at).toLocaleString()}
                    </span>
                  )}
                </div>
              )}
            </div>
            
            {/* 右侧：取消任务按钮 */}
            {currentTask && (currentTask.status === 'running' || currentTask.status === 'pending') && (
              <div>
                <Tooltip title="取消当前任务">
                  <Button 
                    type="text" 
                    danger
                    size="small"
                    onClick={async () => {
                      try {
                        const token = localStorage.getItem('token');
                        await axios.delete(`/tasks/${currentTask.id}`, {
                          headers: { 'Authorization': `Bearer ${token}` }
                        });
                        
                        // 清理监控定时器
                        if (monitorIntervalRef.current) {
                          clearInterval(monitorIntervalRef.current);
                          monitorIntervalRef.current = null;
                        }
                        
                        message.success('任务已取消');
                        setLoading(false);
                        setCurrentTask(null);
                        setTaskId(null);
                        
                        // 更新项目状态
                        updateProjectInfoByStep(storageName, 'analysis', {
                          analysisStatus: 'pending',
                          analysisTime: new Date().toISOString(),
                          resultPath: null
                        }, 'ready').catch(console.error);
                        
                      } catch (error) {
                        console.error('取消任务失败:', error);
                        message.error('取消任务失败');
                      }
                    }}
                    style={{ 
                      display: 'flex', 
                      alignItems: 'center', 
                      gap: '4px',
                      fontSize: '12px'
                    }}
                  >
                    <DisconnectOutlined />
                    取消任务
                  </Button>
                </Tooltip>
              </div>
            )}
          </div>
        </AnalysisControlBox>

        <SectionTitleBox>
          <SectionTitle>分析日志</SectionTitle>
        </SectionTitleBox>
      <ResultBox>
          <LogHeader>
            <LogTitle>
              <SyncOutlined spin={loading} />
              {currentTask ? (
                <>
                  后台任务日志
                  <span style={{ 
                    marginLeft: '8px', 
                    fontSize: '12px', 
                    color: '#8c8c8c',
                    fontWeight: 'normal'
                  }}>
                    (任务 {currentTask.id.substring(0, 8)})
                  </span>
                </>
              ) : (
                '实时日志'
              )}
              {hasNonFatalErrors && (
                <Tooltip title={`检测到 ${errorCount} 个非致命错误/警告，系统继续运行`}>
                  <span style={{ 
                    marginLeft: '8px', 
                    color: '#faad14', 
                    fontSize: '14px',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '4px'
                  }}>
                    ⚠️ {errorCount}
                  </span>
                </Tooltip>
              )}
            </LogTitle>
            <Tooltip title="日志会实时更新">
              <div style={{ fontSize: 12, color: '#999' }}>
                {analysisResult ? `${analysisResult.split('\n').length} 行` : '0 行'}
        </div>
            </Tooltip>
          </LogHeader>
          {analysisResult ? (
            <div style={{ 
              flex: 1, 
              display: 'flex', 
              flexDirection: 'column',
              position: 'relative',
              minHeight: 0 // 确保可以缩小
            }}>
              <div 
                ref={logContentRef}
                style={{
                  flex: 1,
                  overflowY: 'auto',
                  overflowX: 'auto',
                  fontFamily: '"Consolas", "Monaco", "Courier New", monospace',
                  fontSize: '13px',
                  lineHeight: '1.8',
                  whiteSpace: 'pre',
                  wordBreak: 'keep-all',
                  color: '#2c3e50',
                  padding: '8px',
                  backgroundColor: '#fdfdfd',
                  border: '1px solid #e8e8e8',
                  borderRadius: '4px'
                }}
                onScroll={handleScroll}
                dangerouslySetInnerHTML={{ __html: formatLogForDisplay(analysisResult) }}
              ></div>
              {showBackToBottom && (
                <div style={{
                  position: 'absolute',
                  bottom: 10,
                  right: 10,
                  zIndex: 10
                }}>
                  <Button 
                    type="primary"
                    size="small"
                    onClick={forceScrollToBottom}
                    style={{
                      background: '#8445c8',
                      border: 'none',
                      borderRadius: 20,
                      padding: '4px 12px',
                      fontSize: 12,
                      height: 28,
                      display: 'flex',
                      alignItems: 'center',
                      gap: 4,
                      boxShadow: '0 2px 8px rgba(132, 69, 200, 0.3)',
                      opacity: 0.9
                    }}
                  >
                    <ArrowUpOutlined style={{ transform: 'rotate(180deg)' }} />
                    回到底部
                  </Button>
                </div>
              )}
              
              {/* 错误状态说明 */}
              {hasNonFatalErrors && (
                <div style={{
                  position: 'absolute',
                  bottom: '8px',
                  left: '8px',
                  right: '8px',
                  padding: '6px 10px',
                  background: 'rgba(250, 173, 20, 0.1)',
                  border: '1px solid rgba(250, 173, 20, 0.3)',
                  borderRadius: '4px',
                  fontSize: '12px',
                  color: '#d46b08',
                  zIndex: 1000
                }}>
                  ℹ️ 检测到 {errorCount} 个非致命错误/警告，系统会自动跳过并继续执行
                </div>
              )}
            </div>
          ) : (
            <EmptyState>
              <PlayCircleOutlined className="empty-icon" />
              <div>请点击"开始分析"按钮提交分析任务</div>
              <div style={{ fontSize: 14, marginTop: 8 }}>
                {checkingTask ? '正在检查后台任务...' : '任务将提交到后台队列自动执行，分析日志将在此处实时显示'}
              </div>
            </EmptyState>
          )}
        </ResultBox>

        <Footer>
          <PrimaryButton 
            type="primary" 
            onClick={handleCompleteAnalysis}
            loading={completeLoading}
            disabled={completeLoading || !analysisDone}
            title={!analysisDone ? "请先完成数据分析" : "完成分析并进入下一步"}
          >
            <CheckCircleOutlined />
            完成分析
          </PrimaryButton>
        </Footer>
      </ContentBox>
    </Card>
  );
};

export default AnalysisStep; 