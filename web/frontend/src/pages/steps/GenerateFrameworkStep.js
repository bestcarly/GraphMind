/*
Copyright (c) 2025 yanguangshun. All rights reserved.

本文件为生成项目框架步骤页面，负责项目目录和配置文件的初始化。

作者: yanguangshun
最后修改时间: 2025-09-07
*/
import React, { useState, useEffect, useRef } from 'react';
import { Button, Typography, Collapse, Tree, message, Empty } from 'antd';
import styled from 'styled-components';
import axios from '../../utils/request';
import MonacoEditor from 'react-monaco-editor';
import { 
  fetchProjectInfo, 
  updateProjectInfoByStep, 
  getStepData,
  getStepStatus,
  isStepCompleted 
} from '../../utils/projectInfo';

const { Text } = Typography;
const { Panel } = Collapse;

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
  max-height: ${props => props.expanded ? '1000px' : '0'};
  overflow: hidden;
  transition: all 0.3s ease;
  opacity: ${props => props.expanded ? '1' : '0'};
`;

const OuterCard = styled.div`
  border: 1px solid #e3e6f0;
  border-radius: 8px;
  padding: 3px;
  margin: 0 auto 8px auto;
  max-width: 920px;
  background: #f8fafd;
`;

const CollapseStyled = styled(Collapse)`
  border: none !important;
  background: transparent !important;
  .ant-collapse-item, .ant-collapse-content {
    border: none !important;
    background: transparent !important;
  }
  .ant-collapse-header {
    font-size: 16px;
    font-weight: 600;
    color: #8445c8;
    background: transparent !important;
    padding-left: 0 !important;
  }
`;

const Row = styled.div`
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin: 4px 0 4px 0;
  width: 100%;
`;

const ResultBox = styled.div`
  margin: 5px 0 0 0;
  height: 400px;
  width: 100%;
  border: 1px solid #e3e6f0;
  border-radius: 6px;
  background: #f7f8fa;
  padding: 16px 24px 8px 24px;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  font-size: 14px;
  color: #263159;
  overflow-y: auto;
`;

const Footer = styled.div`
  display: flex;
  justify-content: space-between;
  margin-top: 10px;
  width: 100%;
`;

const StyledTree = styled(Tree)`
  background: transparent !important;
  .ant-tree {
    background: transparent !important;
    font-size: 13px;
    padding-left: 8px;
  }
  .ant-tree-treenode {
    padding-left: 8px !important;
  }
  .ant-tree-switcher {
    margin-right: 4px;
  }
  .ant-tree-title {
    font-family: 'Menlo', 'Consolas', 'monospace';
    font-size: 13px;
    word-break: break-all;
  }
`;

// 使用BasicInfoStep的标准按钮样式
const StyledButton = styled(Button)`
  background: #8445c8;
  border: none;
  color: #fff;
  font-weight: bold;
  border-radius: 6px;
  margin: 8px 8px 0 8px;
  padding: 0 20px;
  height: 38px;
  font-size: 13px;
  &:hover, &:focus {
    background: #6d2fa7 !important;
    color: #fff !important;
  }
`;
const StyledSaveButton = styled(Button)`
  background: #8445c8;
  border: none;
  color: #fff;
  font-weight: bold;
  border-radius: 6px;
  margin: 4px 8px 4px 8px;
  padding: 0 10px;
  height: 24px;
  font-size: 13px;
  &:hover, &:focus {
    background: #6d2fa7 !important;
    color: #fff !important;
  }
`;

// 主要操作按钮样式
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

// 配置文件编辑器容器样式 - 左右结构
const ConfigReviewContainer = styled.div`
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

const ConfigFileListBox = styled.div`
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

const ConfigFileTab = styled.div.withConfig({
  shouldForwardProp: (prop) => prop !== 'active'
})`
  cursor: pointer;
  padding: 10px 14px;
  margin-bottom: 6px;
  font-weight: 600;
  font-size: 13px;
  font-family: 'Menlo', 'Monaco', 'Cascadia Code', 'Consolas', 'monospace';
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

const ConfigEditorBox = styled.div`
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

const ConfigFileEditor = ({ storageName, handleConfigSave, isVisible }) => {
  const [activeFile, setActiveFile] = useState('env');
  const [content, setContent] = useState('');
  const [loading, setLoading] = useState(false);
  const debounceTimer = useRef();

  // 配置文件列表
  const fileList = ['.env', 'settings.yaml'];

  useEffect(() => {
    // 当组件可见且有storageName时，自动加载文件
    if (isVisible && storageName) {
      fetchFile();
    }
    // eslint-disable-next-line
  }, [activeFile, storageName, isVisible]);

  const fetchFile = async () => {
    if (!storageName || !isVisible) return; // 只有在可见状态下才加载文件
    
    setLoading(true);
    try {
      const fileKey = activeFile === '.env' ? 'env' : 'settings';
      const res = await axios.get('/projects/config-file', {
        params: { projectName: storageName, file: fileKey }
      });
      setContent(res.data.content || '');
    } catch (e) {
      setContent('');
    } finally {
      setLoading(false);
    }
  };

  // 自动保存
  const saveFile = async (val) => {
    try {
      const fileKey = activeFile === '.env' ? 'env' : 'settings';
      await axios.post('/projects/config-file', {
        projectName: storageName,
        file: fileKey,
        content: val
      });
      if (handleConfigSave) {
        await handleConfigSave(fileKey, val);
      }
    } catch (error) {
      console.error('保存文件失败:', error);
    }
  };

  // 编辑器内容变更，防抖自动保存
  const handleEditorChange = (val) => {
    setContent(val);
    if (debounceTimer.current) clearTimeout(debounceTimer.current);
    debounceTimer.current = setTimeout(() => {
      saveFile(val);
    }, 800);
  };

  // 获取当前文件的语言类型
  const getLanguage = () => {
    return activeFile === '.env' ? 'properties' : 'yaml';
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <ConfigReviewContainer>
        {/* 左侧文件列表 */}
        <ConfigFileListBox>
          <div style={{ fontWeight: 600, fontSize: 14, marginBottom: 12 }}>
            配置文件列表
          </div>
          <div style={{ flex: 1, display: 'flex', flexDirection: 'column' }}>
            {fileList.map(item => (
              <ConfigFileTab
                key={item}
                active={item === activeFile}
                onClick={() => setActiveFile(item)}
              >
                {item}
              </ConfigFileTab>
            ))}
          </div>

        </ConfigFileListBox>
        {/* 右侧编辑器 */}
        <ConfigEditorBox>
          <div style={{ 
            flex: 1, 
            display: 'flex', 
            flexDirection: 'column',
            minHeight: 0,
            background: '#1a1625',
            position: 'relative'
          }}>
            {loading && (
              <div style={{ 
                position: 'absolute', 
                top: 0, 
                left: 0, 
                right: 0, 
                bottom: 0, 
                zIndex: 10,
                background: 'rgba(26, 22, 37, 0.8)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                color: '#c792ea',
                fontSize: 14,
                pointerEvents: 'all'
              }}>
                加载中...
              </div>
            )}
            <MonacoEditor
              height="100%"
              language={getLanguage()}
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
                fixedOverflowWidgets: false,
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
                scrollbar: {
                  vertical: 'visible',
                  horizontal: 'visible',
                  useShadows: false,
                  verticalHasArrows: false,
                  horizontalHasArrows: false,
                  alwaysConsumeMouseWheel: false
                },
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
                monaco.editor.defineTheme('azathoth-purple-config', {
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
                    { token: 'delimiter', foreground: 'c792ea' },
                    { token: 'key', foreground: '82aaff', fontStyle: 'bold' },
                    { token: 'value', foreground: 'a8e6cf' }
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
                monaco.editor.setTheme('azathoth-purple-config');
                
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
          </div>
        </ConfigEditorBox>
      </ConfigReviewContainer>
    </div>
  );
};

const PanelTitle = styled.span`
  font-size: 20px;
  font-weight: 600;
  color: #8445c8;
`;

const StyledText = styled(Text)`
  font-size: 18px;
  color: #263159;
`;

const GenerateFrameworkStep = ({ onNext, onPrev }) => {
  const storageName = window.sessionStorage.getItem('currentStorageName');
  const [activeKey, setActiveKey] = useState('1');
  const [fileTree, setFileTree] = useState(null);
  const [loading, setLoading] = useState(false);
  const [info, setInfo] = useState(null);
  const [dirExists, setDirExists] = useState(true);
  const [activeSection, setActiveSection] = useState('project'); // 'project' or 'config'

  // 检查项目目录是否存在
  const checkProjectDir = async () => {
    if (!storageName) {
      setDirExists(false);
      return;
    }
    try {
      const res = await axios.get('/projects/list-dir', {
        params: { projectName: storageName, subDir: '' }
      });
      // 只要接口成功返回，说明目录存在
      setDirExists(true);
    } catch (e) {
      setDirExists(false);
    }
  };

  const fetchFileTree = async () => {
    try {
      const res = await axios.get('/projects/list-dir', {
        params: { projectName: storageName, subDir: '' }
      });
      setFileTree(res.data.fileTree || null);
    } catch (e) {
      setFileTree(null);
    }
  };

  useEffect(() => {
    checkProjectDir();
    if (storageName) {
      fetchProjectInfo(storageName).then(info => {
        const projectInfo = info && info.success ? info.data : null;
        setInfo(projectInfo);
        
        // 从新结构中提取framework步骤数据
        const frameworkData = getStepData(projectInfo, 'framework');
        // 修改逻辑：根据initStatus来判断是否已初始化，而不是projectRoot
        const isInitialized = frameworkData?.initStatus === 'completed';
        
        if (isInitialized) {
          fetchFileTree();
          setActiveKey('2');
        } else {
          setFileTree(null);
          setActiveKey('1');
        }
      });
    }
    // eslint-disable-next-line
  }, [storageName]);

  // 判断项目是否已经初始化
  const isProjectInitialized = () => {
    const frameworkData = getStepData(info, 'framework');
    return frameworkData && frameworkData.initStatus === 'completed';
  };

  const handleInit = async () => {
    setLoading(true);
    try {
      const response = await axios.post('/projects/init-framework', { projectName: storageName });
      if (response.data.success) {
        setFileTree(response.data.fileTree);
        setActiveKey('2');
        message.success('项目初始化成功');
        
        // 获取当前framework步骤的数据并更新所有相关字段
        const currentInfo = await fetchProjectInfo(storageName);
        const frameworkData = getStepData(currentInfo.data, 'framework') || {};
        const updatedFrameworkData = {
          ...frameworkData,
          projectRoot: `project/${storageName}`,
          inputDir: `project/${storageName}/input`,
          envPath: `project/${storageName}/.env`,
          settingsPath: `project/${storageName}/settings.yaml`,
          initStatus: 'completed',
          fileTree: response.data.fileTree || []
        };
        
        // 更新framework步骤数据
        const updateResult = await updateProjectInfoByStep(
          storageName,
          'framework',
          updatedFrameworkData
        );
        if (updateResult && updateResult.success) {
          // 更新成功
        } else {
          console.warn('[GenerateFrameworkStep] framework数据更新失败:', updateResult);
        }
        
        // 刷新页面信息
        const refreshedInfo = await fetchProjectInfo(storageName);
        setInfo(refreshedInfo && refreshedInfo.success ? refreshedInfo.data : null);
      } else {
        message.error(response.data.msg || '初始化失败');
      }
    } catch (e) {
      message.error('网络或服务器错误');
    } finally {
      setLoading(false);
    }
  };

  const handleReinit = async () => {
    setLoading(true);
    try {
      const response = await axios.post('/projects/reinit-framework', { projectName: storageName });
      if (response.data.success) {
        setFileTree(response.data.fileTree);
        setActiveKey('2');
        message.success('项目重新初始化成功');
        
        // 获取当前framework步骤的数据并更新所有相关字段
        const currentInfo = await fetchProjectInfo(storageName);
        const frameworkData = getStepData(currentInfo.data, 'framework') || {};
        const updatedFrameworkData = {
          ...frameworkData,
          projectRoot: `project/${storageName}`,
          inputDir: `project/${storageName}/input`,
          envPath: `project/${storageName}/.env`,
          settingsPath: `project/${storageName}/settings.yaml`,
          initStatus: 'completed',
          fileTree: response.data.fileTree || []
        };
        
        // 更新framework步骤数据
        const updateResult = await updateProjectInfoByStep(
          storageName,
          'framework',
          updatedFrameworkData
        );
        if (updateResult && updateResult.success) {
          // 更新成功
        } else {
          console.warn('[GenerateFrameworkStep] framework数据更新失败:', updateResult);
        }
        
        // 刷新页面信息
        const refreshedInfo = await fetchProjectInfo(storageName);
        setInfo(refreshedInfo && refreshedInfo.success ? refreshedInfo.data : null);
      } else {
        message.error(response.data.msg || '重新初始化失败');
      }
    } catch (e) {
      message.error('网络或服务器错误');
    } finally {
      setLoading(false);
    }
  };

  const handleConfigSave = async (file, content) => {
    try {
      // 获取当前的framework步骤数据
      const currentInfo = await fetchProjectInfo(storageName);
      const currentFrameworkData = getStepData(currentInfo.data, 'framework') || {};
      
      // 更新对应的文件路径
      const updatedFrameworkData = {
        ...currentFrameworkData
      };
      
      if (file === 'env') {
        updatedFrameworkData.envPath = `project/${storageName}/.env`;
      } else if (file === 'settings') {
        updatedFrameworkData.settingsPath = `project/${storageName}/settings.yaml`;
      }
      
      // 使用步骤化更新方式
      const updateResult = await updateProjectInfoByStep(
        storageName,
        'framework',
        updatedFrameworkData
      );
      
      if (updateResult && updateResult.success) {
        // 配置路径更新成功
      } else {
        console.warn(`[GenerateFrameworkStep] ${file}配置路径更新失败:`, updateResult);
      }
    } catch (error) {
      console.error(`[GenerateFrameworkStep] 更新${file}配置路径失败:`, error);
    }
  };

  // 检查framework步骤是否完成
  const isFrameworkCompleted = () => {
    if (!info) return false;
    return isStepCompleted(info, 'framework');
  };

  // 互斥展开逻辑
  const toggleProjectInit = () => {
    setActiveSection('project');
  };
  const toggleConfigEdit = () => {
    setActiveSection('config');
  };

  // 新增：完成配置按钮逻辑
  const handleCompleteConfig = async () => {
    if (!storageName) return;
    try {
      // 获取当前framework步骤的数据
      const frameworkData = getStepData(info, 'framework') || {};
      
      // 更新framework步骤数据，标记configStatus为completed
      const updatedFrameworkData = {
        ...frameworkData,
        configStatus: 'completed'
      };
      
      // 更新framework步骤，并标记整个步骤为completed
      const fwResult = await updateProjectInfoByStep(
        storageName,
        'framework',
        updatedFrameworkData,
        'completed'
      );
      
      if (!fwResult || !fwResult.success) {
        message.error('配置完成失败');
        return;
      }
      
      message.success('配置完成！');
      onNext();
    } catch (e) {
      message.error('配置完成时发生异常');
    }
  };

  return (
    <Card>
      <ContentBox>
        <SectionTitleBox onClick={toggleProjectInit}>
          <SectionTitle>项目目录</SectionTitle>
          <CollapseIcon expanded={activeSection === 'project'}>▶</CollapseIcon>
        </SectionTitleBox>
        <SectionContent expanded={activeSection === 'project'}>
          <Row>
            <StyledText>
              {dirExists ? (
                <>
                  已创建项目目录&nbsp;:
                  <span style={{ fontWeight: 600, fontSize: 20, color: '#8445c8' }}>
                    project/{storageName}/input
                  </span>
                </>
              ) : (
                <span style={{ color: '#d32f2f', fontWeight: 600 }}>
                  未找到可初始化目录,请先创建项目目录
                </span>
              )}
            </StyledText>
            {isProjectInitialized() ? (
              <StyledButton onClick={handleReinit} loading={loading} disabled={!dirExists}>
                再次初始化
              </StyledButton>
            ) : (
              <StyledButton onClick={handleInit} loading={loading} disabled={!dirExists}>
                项目初始化
              </StyledButton>
            )}
          </Row>
          <ResultBox>
            <div style={{ fontWeight: 600, color: '#8445c8', marginBottom: 8, fontSize: 16, display: 'flex', alignItems: 'center' }}>
              📁 项目目录结构
            </div>
            {info && getStepData(info, 'framework')?.initStatus === 'completed'
              ? (fileTree && fileTree.length > 0
                  ? <StyledTree 
                      treeData={fileTree} 
                      defaultExpandedKeys={fileTree.map(item => item.key)} 
                      showLine 
                    />
                  : <Empty description='暂无项目文件，请先上传数据' style={{ marginTop: 40 }} />)
              : <Empty description={`请先点击"${isProjectInitialized() ? '再次初始化' : '项目初始化'}"按钮`} style={{ marginTop: 40 }} />}
          </ResultBox>
        </SectionContent>
        <SectionTitleBox onClick={toggleConfigEdit}>
          <SectionTitle>配置文件</SectionTitle>
          <CollapseIcon expanded={activeSection === 'config'}>▶</CollapseIcon>
        </SectionTitleBox>
        <SectionContent expanded={activeSection === 'config'}>
          <ConfigFileEditor storageName={storageName} handleConfigSave={handleConfigSave} isVisible={activeSection === 'config'} />
        </SectionContent>
        <Footer>
          <PrimaryButton type="primary" onClick={handleCompleteConfig}>完成配置</PrimaryButton>
        </Footer>
      </ContentBox>
    </Card>
  );
};

export default GenerateFrameworkStep; 