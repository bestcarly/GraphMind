/*
Copyright (c) 2025 yanguangshun. All rights reserved.

本文件为项目信息的获取与更新工具，提供项目信息的本地存储与同步方法。

作者: yanguangshun
最后修改时间: 2025-09-07
*/
import axios from './request';

/**
 * 读取 info.json
 * @param {string} storageName - 项目存储名称
 * @returns {Promise<{success: boolean, data?: any, msg?: string}>} API响应结果
 */
export async function fetchProjectInfo(storageName) {
  if (!storageName) return null;
  const res = await axios.get('/projects/info', {
    params: { projectName: storageName },
  });
  return res.data;
}

/**
 * 合并写回 info.json（向后兼容）
 * @param {string} storageName - 项目存储名称
 * @param {Object} updateData - 更新的数据
 * @returns {Promise<{success: boolean, msg?: string}>} API响应结果
 */
export async function updateProjectInfo(storageName, updateData) {
  if (!storageName) return;
  const res = await axios.post('/projects/info', {
    projectName: storageName,
    data: updateData
  });
  return res.data;
}

/**
 * 按步骤更新项目信息（新方法）
 * @param {string} storageName - 项目存储名称
 * @param {string} step - 步骤名称（basicInfo, framework, dataUpload, prompt, analysis, result）
 * @param {Object} data - 步骤数据
 * @param {string} status - 步骤状态（pending, done, error）
 * @returns {Promise<{success: boolean, msg?: string}>} API响应结果
 */
export async function updateProjectInfoByStep(storageName, step, data, status = null) {
  if (!storageName) return;
  const payload = {
    projectName: storageName,
    step: step,
    data: data
  };
  if (status) {
    payload.status = status;
  }
  const res = await axios.post('/projects/info', payload);
  return res.data;
}

/**
 * 获取指定步骤的数据
 * @param {Object} infoData - 项目信息数据
 * @param {string} step - 步骤名称
 * @returns {Object|null} 步骤数据或null
 */
export function getStepData(infoData, step) {
  if (!infoData || !infoData[step]) {
    return null;
  }
  return infoData[step].data || {};
}

/**
 * 获取指定步骤的状态
 * @param {Object} infoData - 项目信息数据
 * @param {string} step - 步骤名称
 * @returns {string} 步骤状态，默认为'pending'
 */
export function getStepStatus(infoData, step) {
  if (!infoData || !infoData[step]) {
    return 'pending';
  }
  return infoData[step].status || 'pending';
}

/**
 * 检查是否为新的六步结构
 * @param {Object} infoData - 项目信息数据
 * @returns {boolean} 是否为新结构
 */
export function isNewStructure(infoData) {
  if (!infoData) return false;
  const expectedSteps = ['basicInfo', 'framework', 'dataUpload', 'prompt', 'analysis', 'result'];
  return expectedSteps.every(step => infoData.hasOwnProperty(step));
}

/**
 * 从新结构中提取基本信息（向后兼容）
 * @param {Object} infoData - 项目信息数据
 * @returns {Object} 基本信息数据
 */
export function extractBasicInfo(infoData) {
  if (!infoData) return {};
  
  // 如果是新结构，从basicInfo步骤中提取
  if (isNewStructure(infoData)) {
    return getStepData(infoData, 'basicInfo') || {};
  }
  
  // 如果是旧结构，直接返回（向后兼容）
  return infoData;
}

/**
 * 获取项目所有步骤的状态
 * @param {Object} infoData - 项目信息数据
 * @returns {Object} 各步骤状态
 */
export function getAllStepStatuses(infoData) {
  if (!infoData) return {};
  
  const steps = ['basicInfo', 'framework', 'dataUpload', 'prompt', 'analysis', 'result'];
  const statuses = {};
  
  steps.forEach(step => {
    statuses[step] = getStepStatus(infoData, step);
  });
  
  return statuses;
}

/**
 * 检查项目是否完成指定步骤
 * @param {Object} infoData - 项目信息数据
 * @param {string} step - 步骤名称
 * @returns {boolean} 是否完成
 */
export function isStepCompleted(infoData, step) {
  return getStepStatus(infoData, step) === 'done';
}

/**
 * 获取项目完成进度
 * @param {Object} infoData - 项目信息数据
 * @returns {number} 完成进度百分比（0-100）
 */
export function getProjectProgress(infoData) {
  if (!infoData) return 0;
  
  const steps = ['basicInfo', 'framework', 'dataUpload', 'prompt', 'analysis', 'result'];
  const completedSteps = steps.filter(step => isStepCompleted(infoData, step));
  
  return Math.round((completedSteps.length / steps.length) * 100);
}

/**
 * 从新结构中提取框架配置信息（向后兼容）
 * @param {Object} infoData - 项目信息数据
 * @returns {Object} 框架配置数据
 */
export function extractFrameworkInfo(infoData) {
  if (!infoData) return {};
  
  // 如果是新结构，从framework步骤中提取
  if (isNewStructure(infoData)) {
    return getStepData(infoData, 'framework') || {};
  }
  
  // 如果是旧结构，直接返回相关字段（向后兼容）
  return {
    projectRoot: infoData.projectRoot || '',
    inputDir: infoData.inputDir || '',
    envPath: infoData.envPath || '',
    settingsPath: infoData.settingsPath || '',
    initStatus: infoData.initStatus || 'pending',
    configStatus: infoData.configStatus || 'pending',
    fileTree: infoData.fileTree || []
  };
}

/**
 * 从新结构中提取脚本生成信息（向后兼容）
 * @param {Object} infoData - 项目信息数据
 * @returns {Object} 脚本生成数据
 */
export function extractPromptInfo(infoData) {
  if (!infoData) return {};
  
  // 如果是新结构，从prompt步骤中提取
  if (isNewStructure(infoData)) {
    const promptData = getStepData(infoData, 'prompt') || {};
    return {
      lastPromptParams: promptData.lastPromptParams || {},
      promptOutputDir: promptData.promptOutputDir || '',
      promptTuneStatus: promptData.promptTuneStatus || 'pending',
      promptOverwrite: promptData.promptOverwrite || false,
      reviewFiles: promptData.reviewFiles || []
    };
  }
  
  // 如果是旧结构，直接返回相关字段（向后兼容）
  return {
    lastPromptParams: infoData.lastPromptParams || {},
    promptOutputDir: infoData.promptOutputDir || '',
    promptTuneStatus: infoData.promptTuneStatus || 'pending',
    promptOverwrite: infoData.promptOverwrite || false,
    reviewFiles: infoData.reviewFiles || []
  };
}

/**
 * 从新结构中提取数据分析信息（向后兼容）
 * @param {Object} infoData - 项目信息数据
 * @returns {Object} 数据分析数据
 */
export function extractAnalysisInfo(infoData) {
  if (!infoData) return {};
  
  // 如果是新结构，从analysis步骤中提取
  if (isNewStructure(infoData)) {
    const analysisData = getStepData(infoData, 'analysis') || {};
    return {
      analysisStatus: analysisData.analysisStatus || 'pending',
      analysisTime: analysisData.analysisTime || null,
      resultPath: analysisData.resultPath || null,
      log: analysisData.log || '',
      metrics: analysisData.metrics || {
        nodeCount: 0,
        edgeCount: 0,
        communityCount: 0
      }
    };
  }
  
  // 如果是旧结构，直接返回相关字段（向后兼容）
  return {
    analysisStatus: infoData.analysisStatus || 'pending',
    analysisTime: infoData.analysisTime || null,
    resultPath: infoData.resultPath || null,
    log: infoData.log || '',
    metrics: infoData.metrics || {
      nodeCount: 0,
      edgeCount: 0,
      communityCount: 0
    }
  };
}

/**
 * 从新结构中提取分析结果信息（向后兼容）
 * @param {Object} infoData - 项目信息数据
 * @returns {Object} 分析结果数据
 */
export function extractResultInfo(infoData) {
  if (!infoData) return {};
  
  // 如果是新结构，从result步骤中提取
  if (isNewStructure(infoData)) {
    const resultData = getStepData(infoData, 'result') || {};
    return {
      reportStats: resultData.reportStats || { communityReports: 0, entityReports: 0 },
      graphStats: resultData.graphStats || { entityCount: 0, relationCount: 0 },
      graphPath: resultData.graphPath || '',
      graphmlPath: resultData.graphmlPath || ''
    };
  }
  
  // 如果是旧结构，直接返回相关字段（向后兼容）
  return {
    reportStats: infoData.reportStats || { communityReports: 0, entityReports: 0 },
    graphStats: infoData.graphStats || { entityCount: 0, relationCount: 0 },
    graphPath: infoData.graphPath || '',
    graphmlPath: infoData.graphmlPath || ''
  };
}

/**
 * 步骤顺序定义
 */
export const STEP_ORDER = ['basicInfo', 'framework', 'dataUpload', 'prompt', 'analysis', 'result'];

/**
 * 步骤名称映射
 */
export const STEP_NAMES = {
  basicInfo: '基本信息',
  framework: '项目配置',
  dataUpload: '上传数据',
  prompt: '脚本生成',
  analysis: '数据分析',
  result: '分析结果'
};

/**
 * 计算步骤状态
 * @param {Object} infoData - 项目信息数据
 * @returns {Object} 各步骤的状态
 */
export function calculateStepStatuses(infoData) {
  const statuses = {};
  
  // 如果没有项目信息（新建项目），第一步可以开始，其他步骤被阻塞
  if (!infoData) {
    STEP_ORDER.forEach((step, index) => {
      statuses[step] = index === 0 ? 'ready' : 'blocked';
    });
    return statuses;
  }
  
  const isNewStructure = (data) => data.basicInfo && data.framework;
  
  if (isNewStructure(infoData)) {
    // 新结构：从各个步骤中获取状态
    STEP_ORDER.forEach(step => {
      const stepData = infoData[step];
      statuses[step] = stepData?.status || 'blocked';
    });
  } else {
    // 旧结构：根据数据完整性推断状态
    statuses.basicInfo = infoData.name && infoData.storageName ? 'completed' : 'ready';
    statuses.framework = infoData.projectRoot ? 'completed' : 'blocked';
    statuses.dataUpload = infoData.inputFiles && infoData.inputFiles.length > 0 ? 'completed' : 'blocked';
    statuses.prompt = infoData.lastPromptParams ? 'completed' : 'blocked';
    statuses.analysis = infoData.analysisStatus === 'done' ? 'completed' : 'blocked';
    statuses.result = infoData.reportStats ? 'completed' : 'blocked';
  }
  
  // 根据前置依赖关系重新计算状态
  return recalculateStepStatuses(statuses);
}

/**
 * 根据前置依赖关系重新计算步骤状态
 * @param {Object} currentStatuses - 当前各步骤状态
 * @returns {Object} 重新计算后的状态
 */
export function recalculateStepStatuses(currentStatuses) {
  const statuses = { ...currentStatuses };
  
  // 第一个步骤（基本信息）总是可以开始
  if (statuses.basicInfo !== 'completed') {
    statuses.basicInfo = 'ready';
  }
  
  // 检查其他步骤的前置依赖
  for (let i = 1; i < STEP_ORDER.length; i++) {
    const currentStep = STEP_ORDER[i];
    const previousStep = STEP_ORDER[i - 1];
    
    if (statuses[previousStep] === 'completed') {
      // 前置步骤已完成，当前步骤可以开始
      if (statuses[currentStep] !== 'completed') {
        statuses[currentStep] = 'ready';
      }
    } else {
      // 前置步骤未完成，当前步骤被阻塞
      if (statuses[currentStep] !== 'completed') {
        statuses[currentStep] = 'blocked';
      }
    }
  }
  
  return statuses;
}

/**
 * 获取当前可访问的步骤
 * @param {Object} infoData - 项目信息数据
 * @returns {Array} 可访问的步骤列表
 */
export function getAccessibleSteps(infoData) {
  const statuses = calculateStepStatuses(infoData);
  return STEP_ORDER.filter(step => 
    statuses[step] === 'completed' || statuses[step] === 'ready'
  );
}

/**
 * 获取当前待开始的步骤
 * @param {Object} infoData - 项目信息数据
 * @returns {string|null} 待开始的步骤名称
 */
export function getCurrentReadyStep(infoData) {
  const statuses = calculateStepStatuses(infoData);
  return STEP_ORDER.find(step => statuses[step] === 'ready') || null;
}

/**
 * 检查步骤是否可以访问
 * @param {string} stepName - 步骤名称
 * @param {Object} infoData - 项目信息数据
 * @returns {boolean} 是否可以访问
 */
export function canAccessStep(stepName, infoData) {
  const statuses = calculateStepStatuses(infoData);
  const stepStatus = statuses[stepName];
  return stepStatus === 'completed' || stepStatus === 'ready';
}

/**
 * 获取步骤的显示状态
 * @param {string} stepName - 步骤名称
 * @param {Object} infoData - 项目信息数据
 * @returns {Object} 步骤显示状态
 */
export function getStepDisplayStatus(stepName, infoData) {
  const statuses = calculateStepStatuses(infoData);
  const status = statuses[stepName];
  
  return {
    status,
    isCompleted: status === 'completed',
    isReady: status === 'ready',
    isBlocked: status === 'blocked',
    canAccess: status === 'completed' || status === 'ready',
    name: STEP_NAMES[stepName]
  };
}

/**
 * 获取所有步骤的显示状态
 * @param {Object} infoData - 项目信息数据
 * @returns {Object} 所有步骤的显示状态
 */
export function getAllStepDisplayStatuses(infoData) {
  const result = {};
  STEP_ORDER.forEach(step => {
    result[step] = getStepDisplayStatus(step, infoData);
  });
  return result;
} 