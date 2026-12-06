/*
Copyright (c) 2025 yanguangshun. All rights reserved.

本文件为分析提示生成步骤页面，负责参数输入与提示生成逻辑。
优化后的版本：简化主要参数展示，将高级参数折叠显示。

作者: yanguangshun AI助手: 柳诗言
最后修改时间: 2025-09-07
*/
import React, { useEffect, useState } from 'react';
import { Form, Input, Button, Switch, Spin, message, Empty, Collapse } from 'antd';
import { DownOutlined } from '@ant-design/icons';
import styled from 'styled-components';
import MonacoEditor from 'react-monaco-editor';
import axios from '../../utils/request';
import { fetchProjectInfo, updateProjectInfoByStep, extractPromptInfo, extractBasicInfo, extractFrameworkInfo } from '../../utils/projectInfo';

// 使用BasicInfoStep的标准样式组件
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

// 分组标题样式
const SectionTitleBox = styled.div`
  width: 100%;
  border: 1.5px dashed #bfaaff;
  border-radius: 8px;
  margin: 10px 0 8px 0;
  background: #faf8ff;
  display: flex;
  align-items: center;
  cursor: pointer;
  transition: all 0.3s ease;
  justify-content: space-between;
  &:hover {
    background: #f0e8ff;
    border-color: #8445c8;
  }
`;

const SectionTitle = styled.div`
  font-size: 16px;
  font-weight: 700;
  color: #8445c8;
  display: flex;
  align-items: center;
  text-align: left;
  flex: 1;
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

const CollapseIcon = styled.span.withConfig({
  shouldForwardProp: (prop) => prop !== 'expanded'
})`
  font-size: 16px;
  color: #8445c8;
  margin-left: 12px;
  transition: transform 0.3s ease;
  transform: rotate(${props => props.expanded ? '90deg' : '0deg'});
`;

const SectionContent = styled.div.withConfig({
  shouldForwardProp: (prop) => prop !== 'expanded'
})`
  width: 100%;
  margin-top: ${props => props.expanded ? '4px' : '0'};
  max-height: ${props => props.expanded ? '2000px' : '0'};
  overflow: hidden;
  transition: all 0.3s ease;
  opacity: ${props => props.expanded ? '1' : '0'};
`;

const StyledForm = styled(Form)`
  width: 100%;
  .ant-form-item {
    margin-bottom: 4px;
  }
  .ant-form-item-control-input-content {
    display: flex !important;
    flex-direction: column !important;
  }
  /* 统一所有输入框的宽度 */
  .ant-input,
  .ant-input-affix-wrapper,
  .ant-input-outlined,
  .ant-input-status-success,
  input[type="text"] {
    width: 500px !important;
    max-width: 500px !important;
    min-width: 500px !important;
    box-sizing: border-box !important;
  }
  /* Switch 保持默认大小和布局 */
  .ant-switch {
    width: auto !important;
    max-width: none !important;
    min-width: auto !important;
  }
  /* 为 Switch 容器特殊处理 */
  .switch-container .ant-form-item-control-input-content {
    display: block !important;
    align-items: flex-start !important;
  }
  .ant-form-item-label {
    text-align: right;
  }
  .ant-form-item-label > label {
    font-weight: 600;
    color: #263159;
  }
`;

// 参数描述样式
const ParamDesc = styled.div`
  color: #888;
  font-size: 13px;
  margin-top: 4px;
  margin-bottom: 16px;
  margin-left: 150px;
  line-height: 1.4;
  text-align: left;
`;

// 使用BasicInfoStep的标准按钮样式
const StyledButton = styled(Button)`
  background: #8445c8;
  border: none;
  color: #fff;
  font-weight: bold;
  border-radius: 6px;
  margin: 24px auto 0 auto;
  width: 300px;
  height: 38px;
  font-size: 13px;
  display: block;
  text-align: center;
  &:hover, &:focus {
    background: #6d2fa7 !important;
    color: #fff !important;
  }
`;

const PrimaryButton = styled(Button)`
  background: #8445c8;
  border: none;
  color: #fff;
  font-weight: bold;
  border-radius: 6px;
  margin: 24px auto 0 auto;
  width: 300px;
  height: 38px;
  font-size: 13px;
  display: block;
  text-align: center;
  &:hover, &:focus {
    background: #6d2fa7 !important;
    color: #fff !important;
  }
`;



// 审阅区域样式
const ReviewContainer = styled.div`
  display: flex;
  gap: 0;
  height: 700px;
  margin-top: 0px;
  width: 100%;
  border-radius: 8px;
  border: 2px solid #8445c8;
  overflow: hidden;
  background: #f7f8fa;
  box-shadow: 
    0 8px 32px rgba(132, 69, 200, 0.12),
    0 2px 8px rgba(25, 118, 210, 0.08);
  position: relative;
  
  &::before {
    content: '';
    position: absolute;
    top: -2px;
    left: -2px;
    right: -2px;
    bottom: -2px;
    background: linear-gradient(135deg, #8445c8, #c792ea, #82aaff, #a8e6cf);
    border-radius: 10px;
    z-index: -1;
    opacity: 0.8;
  }
`;

const FileListBox = styled.div`
  width: 200px;
  background: linear-gradient(135deg, #f7f8fa 0%, #faf8ff 100%);
  padding: 16px;
  box-sizing: border-box;
  border-right: 2px solid #8445c8;
  height: 100%;
  overflow-y: auto;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  position: relative;
  
  &::after {
    content: '';
    position: absolute;
    top: 0;
    right: -2px;
    width: 2px;
    height: 100%;
    background: linear-gradient(180deg, #8445c8, #c792ea, #82aaff);
    z-index: 1;
  }
  
  /* 自定义滚动条样式 */
  &::-webkit-scrollbar {
    width: 6px;
  }
  
  &::-webkit-scrollbar-track {
    background: rgba(132, 69, 200, 0.1);
    border-radius: 3px;
  }
  
  &::-webkit-scrollbar-thumb {
    background: linear-gradient(180deg, #8445c8, #c792ea);
    border-radius: 3px;
    
    &:hover {
      background: linear-gradient(180deg, #6d2fa7, #9d7cd8);
    }
  }
`;

// 新增：文件标签样式
const FileTab = styled.div.withConfig({
  shouldForwardProp: (prop) => prop !== 'active'
})`
  cursor: pointer;
  padding: 10px 14px;
  margin-bottom: 6px;
  font-weight: 600;
  font-size: 13px;
  font-family: 'Microsoft YaHei', '微软雅黑', 'Segoe UI', 'PingFang SC', 'Hiragino Sans GB', Arial, sans-serif;
  color: ${props => props.active ? '#fff' : '#4a5568'};
  background: ${props => props.active 
    ? 'linear-gradient(135deg, #8445c8 0%, #c792ea 100%)' 
    : 'rgba(255, 255, 255, 0.6)'
  };
  border-radius: 8px;
  border: ${props => props.active ? '2px solid transparent' : '1px solid rgba(132, 69, 200, 0.2)'};
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  box-shadow: ${props => props.active 
    ? '0 4px 16px rgba(132, 69, 200, 0.3), 0 2px 8px rgba(199, 146, 234, 0.2)' 
    : '0 1px 3px rgba(0, 0, 0, 0.1)'
  };
  word-break: break-all;
  position: relative;
  transform: ${props => props.active ? 'translateX(4px) scale(1.02)' : 'translateX(0) scale(1)'};
  
  ${props => props.active && `
    &::before {
      content: '';
      position: absolute;
      top: -2px;
      left: -2px;
      right: -2px;
      bottom: -2px;
      background: linear-gradient(135deg, #8445c8, #c792ea, #82aaff);
      border-radius: 10px;
      z-index: -1;
      opacity: 0.8;
    }
  `}
  
  &:hover {
    background: ${props => props.active 
      ? 'linear-gradient(135deg, #6d2fa7 0%, #9d7cd8 100%)' 
      : 'linear-gradient(135deg, rgba(132, 69, 200, 0.1) 0%, rgba(199, 146, 234, 0.1) 100%)'
    };
    color: ${props => props.active ? '#fff' : '#8445c8'};
    transform: translateX(6px) scale(1.05);
    box-shadow: ${props => props.active 
      ? '0 6px 24px rgba(132, 69, 200, 0.4), 0 3px 12px rgba(199, 146, 234, 0.3)' 
      : '0 3px 8px rgba(132, 69, 200, 0.2)'
    };
  }
  
  &:active {
    transform: translateX(4px) scale(0.98);
  }
`;

const EditorBox = styled.div`
  flex: 1;
  min-width: 0;
  height: 100%;
  display: flex;
  flex-direction: column;
  background: #1a1625;
  overflow: hidden;
  border: 2px solid #6d2fa7;
  border-left: none;
  border-radius: 0 8px 8px 0;
  box-shadow: 
    inset 0 2px 12px rgba(132, 69, 200, 0.15),
    0 4px 20px rgba(132, 69, 200, 0.08);
  position: relative;
  
  &::before {
    content: '';
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 3px;
    background: linear-gradient(90deg, #8445c8, #c792ea, #82aaff);
    z-index: 1;
  }
`;

const StyledCollapse = styled(Collapse)`
  margin: 16px 0;
  border: none;
  background: transparent;
  
  .ant-collapse-header {
    padding: 8px 0 !important;
    background: transparent !important;
    border: none !important;
    
    .ant-collapse-header-text {
      font-size: 14px;
      font-weight: normal;
      color: #666;
      display: flex;
      align-items: center;
    }
  }
  
  .ant-collapse-content {
    border: none !important;
    background: transparent !important;
  }
  
  .ant-collapse-content-box {
    padding: 8px 0 !important;
    margin-top: 8px;
  }
  
  .ant-collapse-expand-icon {
    color: #666 !important;
    font-size: 12px !important;
  }
  
  /* 增加折叠面板内表单项的间距 */
  .ant-form-item {
    margin-bottom: 16px !important;
  }
`;



// 文件名中文映射
const fileNameMap = {
  'claim_extraction.txt': '声明提取',
  'community_report.txt': '社区报告',
  'entity_extraction.txt': '实体提取',
  'relationship_extraction.txt': '关系提取',
  'summarize_descriptions.txt': '描述总结',
  'entity_types.txt': '实体类型',
  'relationship_types.txt': '关系类型',
  'entity_relationships.txt': '实体关系',
  'entity_extraction_examples.txt': '实体提取示例',
  'relationship_extraction_examples.txt': '关系提取示例',
  'claim_extraction_examples.txt': '声明提取示例',
  'community_report_examples.txt': '社区报告示例',
  'extract_graph.txt': '图谱提取',
  'metadata.txt': '元数据信息',
  'covariates.txt': '协变量提取',
  'global_search.txt': '全局搜索',
  'local_search.txt': '本地搜索',
  'entity_summarization.txt': '实体概要',
  'community_summarization.txt': '社区概要',
  'text_summarization.txt': '文本概要',
  'document_summarization.txt': '文档概要',
  'query_generation.txt': '查询生成',
  'context_generation.txt': '上下文生成'
};

// 获取文件的中文显示名称
const getChineseFileName = (fileName) => {
  return fileNameMap[fileName] || fileName;
};

// 主要参数（需要用户确认的）
const mainParams = [
  { name: 'domain', label: '分析方向', required: false, placeholder: '如 空间科学', desc: '可选：与输入数据相关的领域，留空则由AI自动检测' }
];

// 高级参数（可折叠的）
const advancedParams = [
  { name: 'config', label: '配置文件', required: true, placeholder: '如 project/xxx/settings.yaml', desc: '必需：配置文件的路径' },
  { name: 'projectRoot', label: '项目目录', required: true, placeholder: '如 project/xxx', desc: '只读：数据项目的根目录（系统自动设置）' },
  { name: 'language', label: '生成语言', required: true, placeholder: '简体中文', desc: '必需：输入处理语言，默认简体中文' },
  { name: 'output', label: '输出目录', required: true, placeholder: '如 project/xxx/prompt-tune', desc: '必需：保存生成的提示文件夹' },
  { name: 'selectionMethod', label: '抽样方式', required: false, placeholder: 'all, random, auto, top', desc: '可选：选择文档的方法，默认 random' },
  { name: 'limit', label: '最大文本', required: false, placeholder: '如 15', desc: '可选：最大加载文本单元数，默认 15' },
  { name: 'maxTokens', label: '最大标记', required: false, placeholder: '如 2000', desc: '可选：提示生成的最大标记数，默认 2000' },
  { name: 'chunkSize', label: '分块大小', required: false, placeholder: '如 200', desc: '可选：生成文本单元的标记大小，默认 200' },
  { name: 'nSubsetMax', label: '自动抽样', required: false, placeholder: '如 300', desc: '可选：自动选择方法时嵌入的文本片段数量，默认 300' },
  { name: 'k', label: '文档数量', required: false, placeholder: '如 15', desc: '可选：自动选择方法时选择的文档数量，默认 15' },
  { name: 'minExamplesRequired', label: '最小示例', required: false, placeholder: '如 2', desc: '可选：实体提取提示所需的最小示例数，默认 2' },
];

const PromptReviewPanel = ({ outputDir, onNext, fileList, activeFile, setActiveFile, info }) => {
  const [content, setContent] = React.useState('');
  const [loading, setLoading] = React.useState(false);
  const [btnLoading, setBtnLoading] = React.useState(false);
  const debounceTimer = React.useRef();

  // 加载文件内容
  const fetchFileContent = async (file) => {
    if (!file || !outputDir) return;
    
    // 检查outputDir格式是否正确
    const pathParts = outputDir.split('/');
    if (pathParts.length < 2 || !pathParts[1]) {
      console.warn('outputDir格式不正确:', outputDir);
      return;
    }
    
    setLoading(true);
    try {
      const res = await axios.get('/projects/read-file', {
        params: {
          projectName: pathParts[1],
          subDir: pathParts.slice(2).join('/'),
          filename: file
        }
      });
      setContent(res.data.content || '');
    } catch (e) {
      setContent('');
      message.error('读取文件失败');
    } finally {
      setLoading(false);
    }
  };

  // 加载文件列表
  React.useEffect(() => {
    if (!outputDir) return;
    fetchFileContent(activeFile);
  }, [outputDir, activeFile]);

  // 编辑器内容变更，防抖自动保存
  const handleEditorChange = (val) => {
    setContent(val);
    if (debounceTimer.current) clearTimeout(debounceTimer.current);
    debounceTimer.current = setTimeout(async () => {
      // 检查outputDir格式是否正确
      if (!outputDir || !activeFile) return;
      const pathParts = outputDir.split('/');
      if (pathParts.length < 2 || !pathParts[1]) {
        console.warn('outputDir格式不正确，无法保存:', outputDir);
        return;
      }
      
      try {
        await axios.post('/projects/save-file', {
          projectName: pathParts[1],
          subDir: pathParts.slice(2).join('/'),
          filename: activeFile,
          content: val
        });
      } catch (e) {
        message.error('保存失败');
      }
    }, 800);
  };

  // 获取目录名
  function getDirName(dir) {
    if (!dir) return '';
    const arr = dir.split('/');
    return arr[arr.length - 1] || dir;
  }

  // 优化完成，下一步按钮逻辑
  const handleNext = async () => {
    // 从info对象中提取storageName，支持新旧数据结构
    const basicInfo = extractBasicInfo(info?.data);
    const currentStorageName = basicInfo?.storageName || window.sessionStorage.getItem('currentStorageName');
    
    if (!currentStorageName) {
      message.error('项目信息缺失，无法完成操作');
      return;
    }
    
    // 提取脚本生成信息
    const promptInfo = extractPromptInfo(info?.data);
    if (!promptInfo?.lastPromptParams?.output) {
      message.error('输出目录信息缺失，无法完成操作');
      return;
    }
    
    setBtnLoading(true);
    try {
      const res = await axios.post('/projects/overwrite-prompts', {
        storageName: currentStorageName,
        outputDir: promptInfo.lastPromptParams.output
      });
      if (res.data.success) {
        message.success('提示词已覆盖到 prompts 目录');
        
        // 更新 prompt 步骤的 promptOverwrite 状态，并标记整个步骤为完成
        await updateProjectInfoByStep(currentStorageName, 'prompt', {
          ...promptInfo,
          promptOverwrite: true
        }, 'completed');
        
        if (onNext) onNext(); // 通知父组件切换到下一步
      } else {
        message.error(res.data.msg || '覆盖失败');
      }
    } catch (e) {
      message.error('网络或服务器错误');
    } finally {
      setBtnLoading(false);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <ReviewContainer>
        {/* 左侧文件列表 */}
        <FileListBox>
          <div style={{ fontWeight: 600, fontSize: 14, marginBottom: 12 }}>
            当前目录：<span style={{ color: '#8445c8' }}>{getDirName(outputDir)}</span>
          </div>
          <div style={{ flex: 1, display: 'flex', flexDirection: 'column' }}>
            {fileList.length > 0 ? (
              fileList.map(item => (
                <FileTab
                  key={item}
                  active={item === activeFile}
                  onClick={() => {
                    setActiveFile(item);
                    fetchFileContent(item);
                  }}
                >
                  {getChineseFileName(item)}
                </FileTab>
              ))
            ) : (
              <Empty description="暂无生成文件" style={{ margin: '32px auto' }} />
            )}
          </div>
        </FileListBox>
        {/* 右侧编辑器 */}
        <EditorBox>
          <div style={{ 
            flex: 1, 
            display: 'flex', 
            flexDirection: 'column',
            minHeight: 0,
            background: '#fff',
            position: 'relative'
          }}>
            <Spin spinning={loading} tip="加载中..." style={{ 
              position: 'absolute', 
              top: 0, 
              left: 0, 
              right: 0, 
              bottom: 0, 
              zIndex: 10,
              background: 'rgba(255, 255, 255, 0.8)'
            }}>
              <MonacoEditor
                height={700}
                language="markdown"
                value={content}
                options={{
                  theme: 'vs-dark',
                  fontSize: 13,
                  fontFamily: 'Menlo, Monaco, "Cascadia Code", "Segoe UI Mono", "Roboto Mono", "Oxygen Mono", "Ubuntu Monospace", "Source Code Pro", "Fira Mono", "Droid Sans Mono", "Courier New", monospace',
                  lineNumbers: 'on',
                  wordWrap: 'on',
                  minimap: { enabled: true },
                  folding: true,
                  renderLineHighlight: 'all',
                  scrollBeyondLastLine: false,
                  automaticLayout: true,
                  tabSize: 2,
                  insertSpaces: true,
                  renderWhitespace: 'selection',
                  renderIndentGuides: true,
                  formatOnPaste: true,
                  formatOnType: true,
                  contextmenu: true,
                  quickSuggestions: true,
                  fixedOverflowWidgets: true,
                  lineHeight: 24,
                  padding: { top: 20, bottom: 20, left: 20, right: 20 },
                  cursorBlinking: 'smooth',
                  cursorSmoothCaretAnimation: 'on',
                  smoothScrolling: true,
                  mouseWheelScrollSensitivity: 1,
                  fastScrollSensitivity: 5,
                  multiCursorModifier: 'alt',
                  wordBasedSuggestions: 'off',
                  bracketPairColorization: { enabled: true },
                  guides: {
                    bracketPairs: true,
                    bracketPairsHorizontal: true,
                    highlightActiveBracketPair: true,
                    indentation: true,
                    highlightActiveIndentation: true
                  },
                  colorDecorators: true,
                  codeLens: false,
                  lightbulb: { enabled: 'off' },
                  hover: { enabled: true, delay: 300 },
                  links: true,
                  matchBrackets: 'always',
                  occurrencesHighlight: 'singleFile',
                  selectionHighlight: true,
                  wordHighlight: 'on',
                  find: {
                    cursorMoveOnType: true,
                    seedSearchStringFromSelection: 'always',
                    autoFindInSelection: 'never',
                    addExtraSpaceOnTop: true,
                    loop: true
                  }
                }}
                onChange={handleEditorChange}
                editorDidMount={(editor, monaco) => {
                  // 自定义紫色主题
                  monaco.editor.defineTheme('azathoth-purple', {
                    base: 'vs-dark',
                    inherit: true,
                    rules: [
                      { token: '', foreground: 'e8e3ff', background: '1a1625' },
                      { token: 'comment', foreground: '9d7cd8', fontStyle: 'italic' },
                      { token: 'keyword', foreground: 'c792ea', fontStyle: 'bold' },
                      { token: 'string', foreground: 'a8e6cf' },
                      { token: 'number', foreground: 'ffcb8b' },
                      { token: 'regexp', foreground: 'ecc48d' },
                      { token: 'operator', foreground: 'c792ea' },
                      { token: 'namespace', foreground: 'b2ccd6' },
                      { token: 'type', foreground: '82aaff' },
                      { token: 'struct', foreground: 'ffcb8b' },
                      { token: 'class', foreground: 'ffcb8b' },
                      { token: 'interface', foreground: '82aaff' },
                      { token: 'parameter', foreground: 'f78c6c' },
                      { token: 'variable', foreground: 'eeffff' },
                      { token: 'function', foreground: '82aaff' },
                      { token: 'member', foreground: 'c3e88d' },
                      { token: 'annotation', foreground: 'c792ea' },
                      { token: 'tag', foreground: 'f07178' },
                      { token: 'attribute', foreground: 'c792ea' },
                      { token: 'delimiter', foreground: 'c792ea' }
                    ],
                    colors: {
                      'editor.background': '#1a1625',
                      'editor.foreground': '#e8e3ff',
                      'editorLineNumber.foreground': '#6a6a9f',
                      'editorLineNumber.activeForeground': '#c792ea',
                      'editor.lineHighlightBackground': '#2d2438',
                      'editor.selectionBackground': '#3f3859',
                      'editor.inactiveSelectionBackground': '#2d2438',
                      'editor.findMatchBackground': '#8445c8',
                      'editor.findMatchHighlightBackground': '#6d2fa7',
                      'editor.currentFindMatchBackground': '#c792ea',
                      'editorCursor.foreground': '#c792ea',
                      'editorWhitespace.foreground': '#504066',
                      'editorIndentGuide.background': '#403459',
                      'editorIndentGuide.activeBackground': '#6d2fa7',
                      'editorBracketMatch.background': '#6d2fa7',
                      'editorBracketMatch.border': '#c792ea',
                      'scrollbar.shadow': '#1a1625',
                      'scrollbarSlider.background': '#403459',
                      'scrollbarSlider.hoverBackground': '#6d2fa7',
                      'scrollbarSlider.activeBackground': '#8445c8',
                      'minimap.background': '#1a1625',
                      'minimapSlider.background': '#40345966',
                      'minimapSlider.hoverBackground': '#6d2fa799',
                      'minimapSlider.activeBackground': '#8445c8cc'
                    }
                  });
                  
                  // 应用自定义主题
                  monaco.editor.setTheme('azathoth-purple');
                  
                  // 添加自定义CSS样式
                  const style = document.createElement('style');
                  style.innerHTML = `
                    .monaco-editor {
                      border-radius: 8px !important;
                      box-shadow: inset 0 2px 8px rgba(132, 69, 200, 0.1) !important;
                    }
                    .monaco-editor .margin {
                      background: linear-gradient(135deg, #1a1625 0%, #241a2e 100%) !important;
                    }
                    .monaco-editor .monaco-scrollable-element > .scrollbar > .slider {
                      border-radius: 4px !important;
                    }
                    .monaco-editor .find-widget {
                      border-radius: 6px !important;
                      background: #2d2438 !important;
                      border: 1px solid #6d2fa7 !important;
                    }
                  `;
                  document.head.appendChild(style);
                }}
              />
            </Spin>
          </div>
        </EditorBox>
      </ReviewContainer>
      {/* 完成脚本按钮 */}
      <div style={{ display: 'flex', justifyContent: 'center', width: '100%' }}>
        <PrimaryButton type="primary" onClick={handleNext} loading={btnLoading}>
          完成脚本
        </PrimaryButton>
      </div>
    </div>
  );
};

const PromptStep = ({ onNext }) => {
  const [form] = Form.useForm();
  const [reviewMode, setReviewMode] = React.useState(false);
  const [loading, setLoading] = React.useState(false);
  const [outputDir, setOutputDir] = React.useState('');
  const storageName = window.sessionStorage.getItem('currentStorageName');
  const [info, setInfo] = useState(null);
  const [fileList, setFileList] = useState([]);
  const [activeFile, setActiveFile] = useState('');
  const [btnLoading, setBtnLoading] = useState(false);
  const [activeSection, setActiveSection] = useState('config'); // 'config' or 'review'

  // 解析 outputDir 路径
  function parseOutputDir(dir) {
    if (!dir) return { projectName: '', subDir: '' };
    const arr = dir.split('/');
    if (arr.length < 2) return { projectName: '', subDir: '' };
    return { projectName: arr[1], subDir: arr.slice(2).join('/') };
  }

  // 加载文件列表
  const fetchFileList = async (projectName, subDir) => {
    if (!projectName || !subDir) return;
    const res = await axios.get('/projects/list-dir', {
      params: { projectName, subDir }
    });
    const files = (res.data.fileTree || []).map(f => f.title);
    setFileList(files);
    setActiveFile(files[0] || '');
  };

  // 修改refreshInfo返回最新info，添加执行控制
  const refreshInfo = async (force = false) => {
    if (storageName) {
      const latestInfo = await fetchProjectInfo(storageName);
      if (!latestInfo?.success) {
        return null;
      }
      
      setInfo(latestInfo);
      const frameworkInfo = extractFrameworkInfo(latestInfo.data);
      const basicInfo = extractBasicInfo(latestInfo.data);
      const promptInfo = extractPromptInfo(latestInfo.data);
      
      // 优先用 info.json 中的参数
      const initialValues = {
        config: frameworkInfo?.settingsPath || '',
        domain: promptInfo?.domain || basicInfo?.subject || '', // 优先从 prompt.domain 获取，其次从 basicInfo.subject 获取
        projectRoot: frameworkInfo?.projectRoot || `project/${storageName}`, // 固定默认项目根目录逻辑
        language: '简体中文', // 默认语言设为简体中文
        output: promptInfo?.promptOutputDir || `project/${storageName}/prompt-tune`, // 固定默认目录逻辑
        discoverEntityTypes: false, // 默认关闭自动实体发现功能（临时解决方案）
        ...(promptInfo?.lastPromptParams && Object.keys(promptInfo.lastPromptParams).length > 0 ? promptInfo.lastPromptParams : {}) // 只有在lastPromptParams非空时才覆盖默认值
      };
      
      // 只在强制模式或首次加载时设置表单值
      if (force || !info) {
        // 延迟设置表单值，确保表单组件完全渲染
        setTimeout(() => {
          form.setFieldsValue(initialValues);
        }, 50);
      }
      
      setOutputDir(initialValues.output);
      
      // 优化完成后自动加载文件列表，并自动进入审阅模式
      if (promptInfo?.promptTuneStatus === 'done' && initialValues.output) {
        setReviewMode(true);
        const { projectName, subDir } = parseOutputDir(initialValues.output);
        fetchFileList(projectName, subDir);
        setActiveSection('review');
      } else {
        setReviewMode(false);
        setFileList([]);
        setActiveFile('');
        setActiveSection('config');
      }
      return latestInfo;
    } else {
      // 添加空状态处理，与其他页面保持一致
      setInfo(null);
      form.resetFields();
      setReviewMode(false);
      setFileList([]);
      setActiveFile('');
      setActiveSection('config');
      setOutputDir('');
      return null;
    }
  };

  useEffect(() => {
    refreshInfo(true); // 首次加载时强制设置表单值
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [storageName]);

  // 优化按钮逻辑：先保存参数到 info.json，写入完成后再继续后端生成
  const handleOptimize = async (values) => {
    // 检查 storageName 是否存在，这是业务流程的必要条件
    if (!storageName) {
      message.error('项目信息缺失，请先选择或创建项目');
      return;
    }
    
    // 确保获取所有表单字段的值，包括高级参数
    const allFormValues = form.getFieldsValue();
    const mergedValues = {
      ...allFormValues,  // 先获取所有表单值
      ...values         // 再用提交的值覆盖
    };
    
    console.log('提交的表单值:', mergedValues); // 调试日志
    
    setLoading(true);
    setOutputDir(mergedValues.output || 'prompts');
    try {
      // 先保存参数到 info.json 的 prompt 步骤，只更新脚本生成状态，步骤还未完成
      await updateProjectInfoByStep(storageName, 'prompt', {
        lastPromptParams: mergedValues,
        promptOutputDir: mergedValues.output,
        promptTuneStatus: 'done',
        promptOverwrite: false,
        reviewFiles: []
      }); // 不传递步骤完成状态，保持 'in-progress'
      
      // 再继续后端生成服务
      const res = await axios.post('/projects/prompt-tune?projectName=' + storageName, mergedValues);
      if (res.data.success) {
        setLoading(false);
        setReviewMode(true);
        setActiveSection('review');
        message.success('脚本生成成功');
        // 优化后自动加载文件列表
        if (mergedValues.output) {
          const { projectName, subDir } = parseOutputDir(mergedValues.output);
          fetchFileList(projectName, subDir);
        }
        await refreshInfo(); // 更新info但不重设表单
      } else {
        setLoading(false);
        message.error(res.data.msg || '生成失败');
      }
    } catch (e) {
      setLoading(false);
      message.error('网络或服务器错误');
      console.error('生成脚本错误:', e);
    }
  };

  // 互斥展开逻辑
  const toggleConfigSection = () => {
    setActiveSection(activeSection === 'config' ? '' : 'config');
  };
  const toggleReviewSection = () => {
    setActiveSection(activeSection === 'review' ? '' : 'review');
  };



  return (
    <Card>
      <ContentBox>
        <SectionTitleBox onClick={toggleConfigSection}>
          <SectionTitle>脚本生成配置</SectionTitle>
          <CollapseIcon expanded={activeSection === 'config'}>▶</CollapseIcon>
        </SectionTitleBox>
        <SectionContent expanded={activeSection === 'config'}>
          <StyledForm 
            form={form} 
            layout="horizontal" 
            labelCol={{ flex: '150px' }}
            wrapperCol={{ flex: 'auto' }}
            onFinish={handleOptimize}
          >
            {/* 主要参数 */}
            {mainParams.map(param => (
              <div key={param.name}>
                <Form.Item
                  label={param.label}
                  name={param.name}
                  rules={param.required ? [{ required: true, message: `请输入${param.label}` }] : []}
                >
                  <Input placeholder={param.placeholder} style={{ width: '500px' }} />
                </Form.Item>
                <ParamDesc>{param.desc}</ParamDesc>
              </div>
            ))}
            
            {/* 自动发现开关 */}
            <div>
              <Form.Item
                label="自动发现"
                name="discoverEntityTypes"
                valuePropName="checked"
                className="switch-container"
              >
                <Switch />
              </Form.Item>
              <ParamDesc>可选：允许LLM自动发现和提取实体</ParamDesc>
            </div>

            {/* 高级参数折叠区域 */}
            <StyledCollapse 
              expandIcon={({ isActive }) => <DownOutlined rotate={isActive ? 180 : 0} />}
              ghost
              defaultActiveKey={['1']}
              items={[
                {
                  key: '1',
                  label: '高级参数（可选）',
                  children: (
                    <div>
                      {advancedParams.map(param => (
                        <div key={param.name}>
                          <Form.Item
                            label={param.label}
                            name={param.name}
                            rules={param.required ? [{ required: true, message: `请输入${param.label}` }] : []}
                          >
                            {param.name === 'projectRoot' ? (
                              <Input 
                                placeholder={param.placeholder} 
                                style={{ width: '500px', backgroundColor: '#f5f5f5', color: '#666' }} 
                                readOnly 
                                disabled
                              />
                            ) : (
                              <Input placeholder={param.placeholder} style={{ width: '500px' }} />
                            )}
                          </Form.Item>
                          <ParamDesc>{param.desc}</ParamDesc>
                        </div>
                      ))}
                    </div>
                  )
                }
              ]}
            />

            <Form.Item>
              <StyledButton type="primary" htmlType="submit" loading={loading} disabled={loading}>生成脚本</StyledButton>
            </Form.Item>
          </StyledForm>
        </SectionContent>
        <SectionTitleBox onClick={toggleReviewSection}>
          <SectionTitle>优化提示词</SectionTitle>
          <CollapseIcon expanded={activeSection === 'review'}>▶</CollapseIcon>
        </SectionTitleBox>
        <SectionContent expanded={activeSection === 'review'}>
          {reviewMode
            ? <PromptReviewPanel outputDir={outputDir} onNext={onNext} fileList={fileList} activeFile={activeFile} setActiveFile={setActiveFile} info={info} />
            : <Empty description="请先完成生成" style={{ margin: '40px auto' }} />
          }
        </SectionContent>

      </ContentBox>
    </Card>
  );
};

export default PromptStep; 