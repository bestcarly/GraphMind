/*
Copyright (c) 2025 yanguangshun. All rights reserved.

本文件为前端项目信息类型定义，与后端ProjectInfoManager保持一致。

作者: yanguangshun
最后修改时间: 2025-09-07
*/

// 步骤状态枚举
export const STEP_STATUS = {
  PENDING: 'pending',    // 等待中
  RUNNING: 'running',    // 执行中
  DONE: 'done',          // 已完成
  ERROR: 'error',        // 错误
  SKIPPED: 'skipped'     // 跳过
};

// 六步结构定义
export const STEPS = {
  basicInfo: '基本信息',
  framework: '项目配置', 
  dataUpload: '上传数据',
  prompt: '脚本生成',
  analysis: '数据分析',
  result: '分析结果'
};

// 创建空的info.json结构
export const createEmptyInfoJson = (storageName) => {
  return {
    basicInfo: {
      status: STEP_STATUS.PENDING,
      data: {}
    },
    framework: {
      status: STEP_STATUS.PENDING,
      data: {}
    },
    dataUpload: {
      status: STEP_STATUS.PENDING,
      data: {}
    },
    prompt: {
      status: STEP_STATUS.PENDING,
      data: {}
    },
    analysis: {
      status: STEP_STATUS.PENDING,
      data: {}
    },
    result: {
      status: STEP_STATUS.PENDING,
      data: {}
    }
  };
};

// 创建基本信息步骤的数据
export const createBasicInfoData = (name, storageName, createTime, subject, remark, target, purpose) => {
  return {
    name,
    storageName,
    createTime,
    subject,
    remark,
    target,
    purpose
  };
};

// 创建项目配置步骤的数据
export const createFrameworkData = (projectRoot, inputDir, envPath, settingsPath) => {
  return {
    projectRoot,
    inputDir,
    envPath,
    settingsPath,
    configStatus: STEP_STATUS.PENDING,
    initStatus: STEP_STATUS.PENDING,
    fileTree: [],
    configContent: ""
  };
};

// 创建上传数据步骤的数据
export const createDataUploadData = () => {
  return {
    inputFiles: [],
    uploadTime: null,
    fileCount: 0,
    fileSizeTotal: 0,
    inputDir: ""
  };
};

// 创建脚本生成步骤的数据
export const createPromptData = () => {
  return {
    lastPromptParams: {},
    promptOutputDir: "",
    promptTuneStatus: STEP_STATUS.PENDING,
    promptOverwrite: false,
    reviewFiles: []
  };
};

// 创建数据分析步骤的数据
export const createAnalysisData = () => {
  return {
    analysisStatus: STEP_STATUS.PENDING,
    analysisTime: null,
    resultPath: "",
    log: "",
    metrics: {
      nodeCount: 0,
      edgeCount: 0,
      communityCount: 0
    }
  };
};

// 创建分析结果步骤的数据
export const createResultData = () => {
  return {
    reportList: [],
    entityList: [],
    graphPath: "",
    graphmlPath: ""
  };
};

// 更新指定步骤的数据和状态
export const updateStepData = (infoData, step, status = null, data = null) => {
  if (!STEPS[step]) {
    throw new Error(`无效的步骤名称: ${step}`);
  }
  
  if (!infoData[step]) {
    infoData[step] = { status: STEP_STATUS.PENDING, data: {} };
  }
  
  if (status !== null) {
    infoData[step].status = status;
  }
  
  if (data !== null) {
    infoData[step].data = { ...infoData[step].data, ...data };
  }
  
  return infoData;
};

// 获取指定步骤的状态
export const getStepStatus = (infoData, step) => {
  if (!infoData[step]) {
    return STEP_STATUS.PENDING;
  }
  return infoData[step].status || STEP_STATUS.PENDING;
};

// 获取指定步骤的数据
export const getStepData = (infoData, step) => {
  if (!infoData[step]) {
    return {};
  }
  return infoData[step].data || {};
};

// 将旧的扁平结构info.json迁移到新的六步结构
export const migrateOldInfoJson = (oldInfo, storageName) => {
  // 创建新的六步结构
  const newInfo = createEmptyInfoJson(storageName);
  
  // 迁移基本信息
  const basicInfoData = {
    name: oldInfo.name || "",
    storageName: oldInfo.storageName || storageName,
    createTime: oldInfo.createTime || "",
    subject: oldInfo.subject || "",
    remark: oldInfo.remark || "",
    target: oldInfo.target || "",
    purpose: oldInfo.purpose || ""
  };
  newInfo.basicInfo.data = basicInfoData;
  newInfo.basicInfo.status = STEP_STATUS.DONE;
  
  // 迁移项目配置
  const frameworkData = {
    projectRoot: oldInfo.projectRoot || `project/${storageName}`,
    inputDir: oldInfo.inputDir || `project/${storageName}/input`,
    envPath: oldInfo.envPath || `project/${storageName}/.env`,
    settingsPath: oldInfo.settingsPath || `project/${storageName}/settings.yaml`,
    configStatus: STEP_STATUS.PENDING,
    initStatus: STEP_STATUS.PENDING,
    fileTree: [],
    configContent: ""
  };
  newInfo.framework.data = frameworkData;
  
  // 迁移上传数据
  const dataUploadData = {
    inputFiles: oldInfo.inputFiles || [],
    uploadTime: null,
    fileCount: (oldInfo.inputFiles || []).length,
    fileSizeTotal: 0,
    inputDir: oldInfo.inputDir || `project/${storageName}/input`
  };
  newInfo.dataUpload.data = dataUploadData;
  if (oldInfo.inputFiles && oldInfo.inputFiles.length > 0) {
    newInfo.dataUpload.status = STEP_STATUS.DONE;
  }
  
  // 迁移脚本生成
  const promptData = {
    lastPromptParams: oldInfo.lastPromptParams || {},
    promptOutputDir: oldInfo.promptOutputDir || `project/${storageName}/prompt-tune`,
    promptTuneStatus: oldInfo.promptTuneStatus || STEP_STATUS.PENDING,
    promptOverwrite: oldInfo.promptOverwrite || false,
    reviewFiles: []
  };
  newInfo.prompt.data = promptData;
  if (oldInfo.promptTuneStatus === "done") {
    newInfo.prompt.status = STEP_STATUS.DONE;
  }
  
  // 迁移数据分析
  const analysisData = {
    analysisStatus: oldInfo.analysisStatus || STEP_STATUS.PENDING,
    analysisTime: oldInfo.analysisTime,
    resultPath: "",
    log: "",
    metrics: {
      nodeCount: 0,
      edgeCount: 0,
      communityCount: 0
    }
  };
  newInfo.analysis.data = analysisData;
  if (oldInfo.analysisStatus === "done") {
    newInfo.analysis.status = STEP_STATUS.DONE;
  }
  
  // 迁移分析结果
  const resultData = {
    reportList: [],
    entityList: [],
    graphPath: "",
    graphmlPath: ""
  };
  newInfo.result.data = resultData;
  
  return newInfo;
};

// 检查info.json是否为新的六步结构
export const isNewStructure = (infoData) => {
  return infoData && 
         typeof infoData === 'object' && 
         'basicInfo' in infoData && 
         'framework' in infoData && 
         'dataUpload' in infoData && 
         'prompt' in infoData && 
         'analysis' in infoData && 
         'result' in infoData;
};

// 获取项目的整体进度
export const getProjectProgress = (infoData) => {
  if (!isNewStructure(infoData)) {
    return 0;
  }
  
  const stepCount = Object.keys(STEPS).length;
  let completedSteps = 0;
  
  Object.keys(STEPS).forEach(step => {
    if (infoData[step] && infoData[step].status === STEP_STATUS.DONE) {
      completedSteps++;
    }
  });
  
  return Math.round((completedSteps / stepCount) * 100);
};

// 获取项目的当前状态描述
export const getProjectStatus = (infoData) => {
  if (!isNewStructure(infoData)) {
    return '未知状态';
  }
  
  const progress = getProjectProgress(infoData);
  
  if (progress === 0) {
    return '未开始';
  } else if (progress === 100) {
    return '已完成';
  } else if (progress < 50) {
    return '进行中';
  } else {
    return '接近完成';
  }
}; 