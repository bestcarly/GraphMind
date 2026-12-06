/*
Copyright (c) 2025 yanguangshun. All rights reserved.

本文件为项目流程主页面，负责多步骤流程的整体布局与切换。

作者: yanguangshun
最后修改时间: 2025-09-07
*/
import React, { useState, useEffect } from 'react';
import styled from 'styled-components';
import BasicInfoStep from './steps/BasicInfoStep';
import GenerateFrameworkStep from './steps/GenerateFrameworkStep';
import UploadDataStep from './steps/UploadDataStep';
import PromptStep from './steps/PromptStep';
import AnalysisStep from './steps/AnalysisStep';
import ResultStep from './steps/ResultStep';
import StepNavigation from '../components/StepNavigation';
import { PageBg, WorkflowContainer, TitleBar, TextContent } from '../styles/globalStyles';
import PageHeader from '../components/PageHeader';
import { BarChartOutlined } from '@ant-design/icons';
import { 
  fetchProjectInfo, 
  getCurrentReadyStep, 
  canAccessStep,
  STEP_ORDER 
} from '../utils/projectInfo';

const StyledPageBg = styled.div`
  ${PageBg}
  background: transparent; /* 使用App.js中的背景 */
  padding: 20px; /* 添加padding，与其他页面保持一致 */
  display: flex;
  justify-content: center;
  align-items: flex-start;
`;

const StyledWorkflowContainer = styled.div`
  ${WorkflowContainer}
  background: rgba(255, 255, 255, 0.95); /* 恢复白色半透明背景 */
  backdrop-filter: blur(10px); /* 添加模糊效果 */
  border: 1px solid rgba(255, 255, 255, 0.3); /* 添加边框 */
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.15); /* 恢复阴影 */
  margin: 0 auto; /* 居中显示 */
  max-width: 1280px;
  width: 100%;
  min-height: auto; /* 覆盖全局样式的固定最小高度 */
  height: fit-content; /* 让容器高度适应内容 */
`;

const StyledTitleBar = styled.div`
  ${TitleBar}
  color: #1976d2; /* 恢复标题栏显示和颜色 */
`;

const StyledTextContent = styled.div`
  ${TextContent}
  color: #444; /* 恢复描述文字显示和颜色 */
`;

const StepContentContainer = styled.div`
  display: flex;
  flex-direction: column;
  min-height: 0;
  height: fit-content;
`;



const ProjectWorkflow = () => {
  const [currentStep, setCurrentStep] = useState('basicInfo');
  const [projectInfo, setProjectInfo] = useState(null);
  const [loading, setLoading] = useState(false);

  // 获取项目信息并计算当前应该显示的步骤
  const fetchAndUpdateProjectInfo = async () => {
    const storageName = window.sessionStorage.getItem('currentStorageName');
    if (!storageName) {
      setCurrentStep('basicInfo');
      return;
    }

    try {
      setLoading(true);
      const info = await fetchProjectInfo(storageName);
      if (info && info.success) {
        setProjectInfo(info.data);
        
        // 获取当前待开始的步骤，如果没有则显示最后一个已完成的步骤
        const readyStep = getCurrentReadyStep(info.data);
        if (readyStep) {
          setCurrentStep(readyStep);
        } else {
          // 如果没有待开始的步骤，找到最后一个已完成的步骤
          const completedSteps = STEP_ORDER.filter(step => 
            info.data[step]?.status === 'completed'
          );
          if (completedSteps.length > 0) {
            setCurrentStep(completedSteps[completedSteps.length - 1]);
          }
        }
      }
    } catch (error) {
      console.error('获取项目信息失败:', error);
      setCurrentStep('basicInfo');
    } finally {
      setLoading(false);
    }
  };

  // 初始化时获取项目信息
  useEffect(() => {
    fetchAndUpdateProjectInfo();
  }, []);

  // 监听storageName变化
  useEffect(() => {
    const handleStorageChange = () => {
      fetchAndUpdateProjectInfo();
    };

    window.addEventListener('storage', handleStorageChange);
    // window.addEventListener('focus', handleStorageChange); // 已去除，避免调试时自动切换
    
    return () => {
      window.removeEventListener('storage', handleStorageChange);
      // window.removeEventListener('focus', handleStorageChange);
    };
  }, []);

  // 处理步骤点击
  const handleStepClick = (stepName) => {
    if (canAccessStep(stepName, projectInfo)) {
      setCurrentStep(stepName);
    }
  };

  // 处理步骤完成后的下一步
  const handleStepComplete = async (nextStep = null) => {
    // 重新获取项目信息以更新状态
    await fetchAndUpdateProjectInfo();
    
    // 如果指定了下一步，则切换到指定步骤
    if (nextStep && canAccessStep(nextStep, projectInfo)) {
      setCurrentStep(nextStep);
    }
  };

  // 渲染当前步骤
  const renderCurrentStep = () => {
    const commonProps = {
      onNext: handleStepComplete,
      onPrev: () => {
        // 找到当前步骤的前一个可访问步骤
        const currentIndex = STEP_ORDER.indexOf(currentStep);
        for (let i = currentIndex - 1; i >= 0; i--) {
          const prevStep = STEP_ORDER[i];
          if (canAccessStep(prevStep, projectInfo)) {
            setCurrentStep(prevStep);
            break;
          }
        }
      }
    };

    switch (currentStep) {
      case 'basicInfo':
        return <BasicInfoStep {...commonProps} />;
      case 'framework':
        return <GenerateFrameworkStep {...commonProps} />;
      case 'dataUpload':
        return <UploadDataStep {...commonProps} />;
      case 'prompt':
        return <PromptStep {...commonProps} />;
      case 'analysis':
        return <AnalysisStep {...commonProps} />;
      case 'result':
        return <ResultStep {...commonProps} />;
      default:
        return <BasicInfoStep {...commonProps} />;
    }
  };

  if (loading) {
    return (
      <StyledPageBg>
        <StyledWorkflowContainer>
          <div style={{ textAlign: 'center', padding: '50px' }}>
            加载中...
          </div>
        </StyledWorkflowContainer>
      </StyledPageBg>
    );
  }



  return (
    <StyledPageBg>
      <PageHeader 
        icon={BarChartOutlined}
        title="项目分析流程"
        description="按照以下步骤创建您的分析项目，系统将引导您完成从项目信息配置到数据分析结果的全流程。"
      />
      
      <StyledWorkflowContainer>
        {/* 移除了原来的标题区域 */}
        
        {/* 步骤导航组件 */}
        <StepNavigation 
          currentStep={currentStep}
          onStepClick={handleStepClick}
          projectInfo={projectInfo}
        />
        
        {/* 当前步骤内容 */}
        <StepContentContainer>
          {renderCurrentStep()}
        </StepContentContainer>
      </StyledWorkflowContainer>
    </StyledPageBg>
  );
};

export default ProjectWorkflow; 