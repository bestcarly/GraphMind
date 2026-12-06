/*
Copyright (c) 2025 yanguangshun. All rights reserved.

本文件为项目信息的TypeScript类型定义，支持新的六步结构。

作者: yanguangshun
最后修改时间: 2025-09-07
*/

// 步骤状态枚举
export enum StepStatus {
  PENDING = 'pending',
  DONE = 'done',
  ERROR = 'error'
}

// 基本信息数据结构
export interface BasicInfoData {
  name: string;
  storageName: string;
  createTime: string;
  subject: string;
  remark: string;
  target: string;
  purpose: string;
}

// 项目配置数据结构
export interface FrameworkData {
  projectRoot?: string;
  inputDir?: string;
  envPath?: string;
  settingsPath?: string;
}

// 数据上传结构
export interface DataUploadData {
  inputFiles?: string[];
  uploadTime?: string;
  fileCount?: number;
  fileSizeTotal?: number;
}

// 脚本生成结构
export interface PromptData {
  lastPromptParams?: Record<string, any>;
  promptOutputDir?: string;
  promptTuneStatus?: string;
  promptOverwrite?: boolean;
  reviewFiles?: string[];
}

// 数据分析结构
export interface AnalysisData {
  analysisStatus?: string;
  analysisTime?: string;
  resultPath?: string;
  log?: string;
  metrics?: Record<string, any>;
}

// 分析结果结构
export interface ResultData {
  reportList?: any[];
  entityList?: any[];
  graphPath?: string;
  graphmlPath?: string;
}

// 步骤数据结构
export interface StepData<T = any> {
  status: StepStatus;
  data: T;
}

// 新的六步结构info.json
export interface NewProjectInfo {
  basicInfo: StepData<BasicInfoData>;
  framework: StepData<FrameworkData>;
  dataUpload: StepData<DataUploadData>;
  prompt: StepData<PromptData>;
  analysis: StepData<AnalysisData>;
  result: StepData<ResultData>;
}

// 旧的扁平结构info.json（向后兼容）
export interface OldProjectInfo {
  name?: string;
  storageName?: string;
  createTime?: string;
  subject?: string;
  remark?: string;
  target?: string;
  purpose?: string;
  projectRoot?: string;
  inputDir?: string;
  envPath?: string;
  settingsPath?: string;
  inputFiles?: string[];
  uploadTime?: string;
  fileCount?: number;
  fileSizeTotal?: number;
  lastPromptParams?: Record<string, any>;
  promptOutputDir?: string;
  promptTuneStatus?: string;
  promptOverwrite?: boolean;
  analysisStatus?: string;
  analysisTime?: string;
  resultPath?: string;
  log?: string;
  metrics?: Record<string, any>;
  reportList?: any[];
  entityList?: any[];
  graphPath?: string;
  graphmlPath?: string;
}

// 联合类型：支持新旧结构
export type ProjectInfo = NewProjectInfo | OldProjectInfo;

// API响应结构
export interface ProjectInfoResponse {
  success: boolean;
  data?: ProjectInfo;
  msg?: string;
}

// 步骤更新请求结构
export interface StepUpdateRequest {
  projectName: string;
  step?: string;
  data?: any;
  status?: StepStatus;
}

// 步骤更新响应结构
export interface StepUpdateResponse {
  success: boolean;
  msg?: string;
}

// 六步结构步骤名称
export const PROJECT_STEPS = {
  BASIC_INFO: 'basicInfo',
  FRAMEWORK: 'framework',
  DATA_UPLOAD: 'dataUpload',
  PROMPT: 'prompt',
  ANALYSIS: 'analysis',
  RESULT: 'result'
} as const;

export type ProjectStep = typeof PROJECT_STEPS[keyof typeof PROJECT_STEPS];

// 类型守卫：检查是否为新的六步结构
export function isNewStructure(info: ProjectInfo): info is NewProjectInfo {
  if (!info) return false;
  const expectedSteps = Object.values(PROJECT_STEPS);
  return expectedSteps.every(step => step in info);
}

// 类型守卫：检查是否为旧结构
export function isOldStructure(info: ProjectInfo): info is OldProjectInfo {
  return !isNewStructure(info);
}

// 工具函数：从新结构中提取基本信息
export function extractBasicInfo(info: ProjectInfo): BasicInfoData {
  if (isNewStructure(info)) {
    return info.basicInfo.data;
  }
  return info as BasicInfoData;
}

// 工具函数：获取指定步骤的数据
export function getStepData<T = any>(info: ProjectInfo, step: ProjectStep): T | null {
  if (isNewStructure(info) && info[step]) {
    return info[step].data as T;
  }
  return null;
}

// 工具函数：获取指定步骤的状态
export function getStepStatus(info: ProjectInfo, step: ProjectStep): StepStatus {
  if (isNewStructure(info) && info[step]) {
    return info[step].status;
  }
  return StepStatus.PENDING;
} 