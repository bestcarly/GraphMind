/*
Copyright (c) 2025 yanguangshun. All rights reserved.

本文件为步骤导航组件，负责显示项目分析流程的步骤条和状态管理。

作者: yanguangshun
最后修改时间: 2025-06-09
*/
import React from 'react';
import styled from 'styled-components';
import { 
  getAllStepDisplayStatuses, 
  canAccessStep,
  STEP_ORDER
  // STEP_NAMES - 暂时未使用，保留以备将来使用
} from '../utils/projectInfo';

const StepContainer = styled.div`
  display: flex;
  justify-content: center;
  align-items: center;
  padding: 20px 0;
  background: transparent;
  margin-bottom: 20px;
`;

const StepItem = styled.div.withConfig({
  shouldForwardProp: (prop) => !['canAccess'].includes(prop)
})`
  display: flex;
  align-items: center;
  cursor: ${props => props.canAccess ? 'pointer' : 'not-allowed'};
  opacity: ${props => props.canAccess ? 1 : 0.5};
  transition: all 0.3s ease;
  
  &:hover {
    transform: ${props => props.canAccess ? 'translateY(-2px)' : 'none'};
  }
`;

const StepCircle = styled.div.withConfig({
  shouldForwardProp: (prop) => !['isActive', 'status'].includes(prop)
})`
  width: 40px;
  height: 40px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: bold;
  font-size: 16px;
  margin-right: 12px;
  transition: all 0.3s ease;
  
  ${props => {
    // 当前激活步骤的紫色高亮（优先级最高）
    if (props.isActive) {
      return `
        background: #8445c8;
        color: #fff;
        box-shadow: 0 4px 16px rgba(132, 69, 200, 0.4);
        border: 2px solid #6c4bb6;
        transform: scale(1.4);
        z-index: 10;
        position: relative;
      `;
    } else if (props.status === 'completed') {
      return `
        background: #1976d2;
        color: #fff;
        box-shadow: 0 2px 8px rgba(25, 118, 210, 0.3);
      `;
    } else if (props.status === 'ready') {
      return `
        background: #1976d2;
        color: #fff;
        box-shadow: 0 2px 8px rgba(25, 118, 210, 0.3);
        animation: pulse 2s infinite;
      `;
    } else {
      return `
        background: #e0e0e0;
        color: #999;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
      `;
    }
  }}
  
  @keyframes pulse {
    0% { transform: scale(1); }
    50% { transform: scale(1.05); }
    100% { transform: scale(1); }
  }
`;

const StepLabel = styled.div.withConfig({
  shouldForwardProp: (prop) => !['isActive', 'status'].includes(prop)
})`
  font-size: 14px;
  font-weight: 600;
  color: ${props => {
    // 当前激活步骤的紫色高亮（优先级最高）
    if (props.isActive) return '#8445c8';
    if (props.status === 'completed') return '#1976d2';
    if (props.status === 'ready') return '#1976d2';
    return '#999';
  }};
  transition: color 0.3s ease;
  font-weight: ${props => props.isActive ? 'bold' : '600'};
`;

const StepConnector = styled.div.withConfig({
  shouldForwardProp: (prop) => !['completed'].includes(prop)
})`
  width: 60px;
  height: 2px;
  background: ${props => props.completed ? '#1976d2' : '#e0e0e0'};
  margin: 0 16px;
  transition: background 0.3s ease;
`;

const StepNavigation = ({ currentStep, onStepClick, projectInfo }) => {
  const stepStatuses = getAllStepDisplayStatuses(projectInfo);

  const handleStepClick = (stepName) => {
    if (canAccessStep(stepName, projectInfo)) {
      onStepClick(stepName);
    }
  };

  const getStepIcon = (stepName, status) => {
    if (status === 'completed') {
      return '✓';
    }
    
    // 根据步骤类型返回不同的图标
    const icons = {
      basicInfo: '📋',
      framework: '⚙️',
      dataUpload: '📁',
      prompt: '📝',
      analysis: '🔍',
      result: '📊'
    };
    
    return icons[stepName] || (STEP_ORDER.indexOf(stepName) + 1);
  };

  return (
    <StepContainer>
      {STEP_ORDER.map((stepName, index) => {
        const stepStatus = stepStatuses[stepName];
        const isLast = index === STEP_ORDER.length - 1;
        const isActive = currentStep === stepName; // 判断是否为当前激活步骤
        
        return (
          <React.Fragment key={stepName}>
            <StepItem
              canAccess={stepStatus.canAccess}
              onClick={() => handleStepClick(stepName)}
              title={stepStatus.isBlocked ? '前置步骤未完成' : stepStatus.name}
            >
              <StepCircle 
                status={stepStatus.status}
                isActive={isActive}
              >
                {getStepIcon(stepName, stepStatus.status)}
              </StepCircle>
              <StepLabel 
                status={stepStatus.status}
                isActive={isActive}
              >
                {stepStatus.name}
              </StepLabel>
            </StepItem>
            {!isLast && (
              <StepConnector 
                completed={stepStatus.status === 'completed'} 
              />
            )}
          </React.Fragment>
        );
      })}
    </StepContainer>
  );
};

export default StepNavigation; 