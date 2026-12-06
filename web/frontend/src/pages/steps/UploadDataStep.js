/*
Copyright (c) 2025 yanguangshun. All rights reserved.

本文件为上传分析数据步骤页面，负责数据文件的上传与展示。

作者: yanguangshun
最后修改时间: 2025-09-07
*/
import React, { useState, useEffect } from 'react';
import { Upload, List, message, Empty, Table, Tooltip } from 'antd';
import { UploadOutlined, DeleteOutlined, MoreOutlined } from '@ant-design/icons';
import styled from 'styled-components';
import axios, { baseURL } from '../../utils/request';
import { 
  fetchProjectInfo, 
  updateProjectInfoByStep, 
  getStepData
} from '../../utils/projectInfo';
import { saveAs } from 'file-saver';

// 样式组件复用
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
const Row = styled.div`
  display: flex;
  align-items: flex-start;
  justify-content: flex-start;
  gap: 48px;
  width: 100%;
`;
const UploadBox = styled.div`
  width: 100%;
  min-width: 320px;
  margin-bottom: 0;
`;
const StatsBox = styled.div`
  flex: 1;
  min-width: 260px;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
`;
const ResultBox = styled.div`
  margin: 5px 0 0 0;
  min-height: 120px;
  width: 100%;
  border: 1px solid #e3e6f0;
  border-radius: 6px;
  background: #f7f8fa;
  padding: 4px 5px 4px 5px;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  font-size: 14px;
  color: #263159;
  overflow-y: auto;
`;
const Footer = styled.div`
  display: flex;
  justify-content: center;
  margin-top: 24px;
  width: 100%;
`;
const StyledButton = styled.button`
  background: #8445c8;
  border: none;
  color: #fff;
  font-weight: bold;
  border-radius: 6px;
  margin: 8px 8px 0 8px;
  padding: 0 20px;
  height: 38px;
  font-size: 13px;
  cursor: pointer;
  &:hover, &:focus {
    background: #6d2fa7 !important;
    color: #fff !important;
  }
  &:disabled {
    background: #e3eafe;
    color: #bfaaff;
    cursor: not-allowed;
  }
`;
const PrimaryButton = styled(StyledButton)`
  width: 300px;
  margin: 24px auto 0 auto;
  display: block;
  text-align: center;
`;

const UploadDataStep = ({ onNext }) => {
  const storageName = window.sessionStorage.getItem('currentStorageName');
  const [fileList, setFileList] = useState([]);
  const [uploadInfo, setUploadInfo] = useState({ fileCount: 0, totalSize: 0, status: undefined, inputFiles: [] });
  const [uploading, setUploading] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [hasNewUpload, setHasNewUpload] = useState(false);
  const [missingFiles, setMissingFiles] = useState([]);

  useEffect(() => {
    fetchFiles();
    fetchUploadInfo();
    setHasNewUpload(false);
    // eslint-disable-next-line
  }, [storageName]);

  // 检查缺失文件
  useEffect(() => {
    if (uploadInfo && uploadInfo.inputFiles && Array.isArray(uploadInfo.inputFiles) && fileList) {
      const actualSet = new Set(fileList.map(f => f.name));
      const lost = uploadInfo.inputFiles.filter(f => !actualSet.has(f));
      setMissingFiles(lost);
    } else {
      setMissingFiles([]);
    }
  }, [uploadInfo, fileList]);

  // 获取上传信息
  const fetchUploadInfo = async () => {
    if (!storageName) return;
    try {
      const info = await fetchProjectInfo(storageName);
      if (info && info.success && info.data) {
        const dataUploadInfo = getStepData(info.data, 'dataUpload');
        setUploadInfo(dataUploadInfo || { fileCount: 0, totalSize: 0, status: undefined, inputFiles: [] });
      }
    } catch (error) {
      console.error('[UploadDataStep] 获取上传信息失败:', error);
    }
  };

  // 获取文件列表并同步info.json
  const fetchFiles = async () => {
    if (!storageName) return;
    try {
      const res = await axios.get('/projects/input-files', {
        params: { projectName: storageName }
      });
      const files = res.data.files || [];
      setFileList(files);
      if (uploadInfo && uploadInfo.status === 'completed' && uploadInfo.inputFiles) {
        const oldSet = new Set(uploadInfo.inputFiles);
        const newFiles = files.filter(f => !oldSet.has(f.name));
        setHasNewUpload(newFiles.length > 0);
      } else {
        setHasNewUpload(false);
      }
      const uploadData = {
        inputFiles: files.map(f => f.name),
        uploadTime: new Date().toISOString(),
        fileCount: res.data.fileCount || files.length,
        fileSizeTotal: res.data.totalSize || 0,
        inputDir: `project/${storageName}/input`
      };
      await updateProjectInfoByStep(
        storageName,
        'dataUpload',
        uploadData,
        (res.data.fileCount || files.length) > 0 ? 'completed' : 'ready'
      );
      setUploadInfo(prev => ({ ...uploadData, status: prev.status || uploadData.status, inputFiles: uploadData.inputFiles }));
    } catch (error) {
      console.error('[UploadDataStep] 获取文件列表失败:', error);
      message.error('获取文件列表失败');
    }
  };

  // 上传前校验
  const beforeUpload = (file) => {
    const ext = file.name.split('.').pop().toLowerCase();
    if (!['txt', 'csv', 'json'].includes(ext)) {
      message.error('仅支持txt、csv、json文件');
      return Upload.LIST_IGNORE;
    }
    return true;
  };

  // 上传配置
  const uploadProps = {
    name: 'file',
    multiple: true,
    action: `${baseURL}/projects/upload-data`,
    data: { projectName: storageName },
    beforeUpload,
    showUploadList: false,
    onChange(info) {
      setUploading(true);
      if (info.file.status === 'done') {
        message.success(`${info.file.name} 上传成功`);
        fetchFiles();
      } else if (info.file.status === 'error') {
        message.error(`${info.file.name} 上传失败`);
      }
      setUploading(false);
    }
  };

  // 删除文件
  const handleDeleteFile = async (filename) => {
    setDeleting(true);
    try {
      await axios.post('/projects/delete-input-file', {
        projectName: storageName,
        filename: filename
      });
      message.success(`${filename} 删除成功`);
      fetchFiles();
    } catch (error) {
      console.error('[UploadDataStep] 删除文件失败:', error);
      message.error('删除文件失败');
    } finally {
      setDeleting(false);
    }
  };

  // 文件表格列定义
  const columns = [
    {
      title: '文件',
      dataIndex: 'name',
      key: 'name',
      render: (text, record) => (
        <Tooltip title={text}><span style={{ fontWeight: 500 }}>{text}</span></Tooltip>
      )
    },
    {
      title: '类型',
      dataIndex: 'type',
      key: 'type',
      render: (text) => <span style={{ fontWeight: 500 }}>{text || '-'}</span>
    },
    {
      title: '大小',
      dataIndex: 'size',
      key: 'size',
      render: (text) => <span>{text ? `${(text / 1024).toFixed(1)}kB` : '-'}</span>
    },
    {
      title: '数据量',
      dataIndex: 'pages',
      key: 'pages',
      render: (text) => <span>{text !== null && text !== undefined ? text : '-'}</span>
    },
    {
      title: '创建时间',
      dataIndex: 'createdAt',
      key: 'createdAt',
      render: (text) => <span>{text ? new Date(text).toLocaleString() : '-'}</span>
    },
    {
      title: '操作',
      key: 'action',
      render: (_, record) => (
        <span>
          <Tooltip title="删除">
            <button
              style={{ color: '#d32f2f', background: 'none', border: 'none', cursor: 'pointer', padding: 0, marginRight: 8 }}
              onClick={() => handleDeleteFile(record.name)}
              disabled={deleting || (uploadInfo && uploadInfo.status === 'completed' && !hasNewUpload)}
            >
              <DeleteOutlined />
            </button>
          </Tooltip>
        </span>
      )
    }
  ];

  // 统计信息
  const totalSize = fileList.reduce((sum, f) => sum + (f.size || 0), 0);
  const totalSizeStr = `${(totalSize / 1024).toFixed(1)}kB`;
  const fileCount = fileList.length;
  const isCompleted = uploadInfo && uploadInfo.status === 'completed';

  // 新增：完成上传按钮逻辑
  const handleCompleteUpload = async () => {
    if (!storageName) return;
    try {
      // 1. 更新 dataUpload 步骤状态为 completed，并同步当前文件信息
      const uploadData = {
        inputFiles: fileList.map(f => f.name),
        uploadTime: new Date().toISOString(),
        fileCount: fileList.length,
        fileSizeTotal: totalSize,
        inputDir: `project/${storageName}/input`
      };
      const result = await updateProjectInfoByStep(
        storageName,
        'dataUpload',
        uploadData,
        'completed'
      );
      if (!result || !result.success) {
        message.error('上传状态更新失败');
        return;
      }
      setHasNewUpload(false);
      onNext();
    } catch (e) {
      message.error('完成上传时发生异常');
    }
  };

  // “完成上传”按钮可用逻辑：
  // 1. status=completed 且无追加上传 => 不可点
  // 2. 追加上传后(hasNewUpload) => 可点
  // 3. 其它情况（未完成）=> 可点
  const completeBtnDisabled = fileCount === 0 || (isCompleted && !hasNewUpload);

  // 下载异常文件清单
  const handleDownloadMissing = () => {
    if (!missingFiles.length) return;
    const content = `异常文件清单\n\n以下文件在 info.json 中记录，但实际 input 目录不存在：\n\n` +
      missingFiles.map(f => `- ${f}`).join('\n') +
      '\n\n请检查文件是否被误删，或点击“重新同步”以修正 info.json。';
    const blob = new Blob([content], { type: 'text/plain;charset=utf-8' });
    saveAs(blob, 'missing_files.txt');
  };

  // 重新同步 info.json
  const handleResync = async () => {
    if (!storageName) return;
    try {
      const uploadData = {
        inputFiles: fileList.map(f => f.name),
        uploadTime: new Date().toISOString(),
        fileCount: fileList.length,
        fileSizeTotal: fileList.reduce((sum, f) => sum + (f.size || 0), 0),
        inputDir: `project/${storageName}/input`
      };
      const result = await updateProjectInfoByStep(
        storageName,
        'dataUpload',
        uploadData,
        fileList.length > 0 ? 'completed' : 'ready'
      );
      if (result && result.success) {
        message.success('info.json 已同步实际文件');
        fetchUploadInfo();
      } else {
        message.error('同步失败');
      }
    } catch (e) {
      message.error('同步异常');
    }
  };

  return (
    <Card>
      <ContentBox>
        <SectionTitleBox>
          <SectionTitle>数据上传</SectionTitle>
        </SectionTitleBox>
        <UploadBox>
          <Upload.Dragger {...uploadProps} disabled={uploading} style={{ marginBottom: 16, width: '100%', height: 200 }}>
            <p className="ant-upload-drag-icon">
              <UploadOutlined style={{ fontSize: 32, color: '#8445c8' }} />
            </p>
            <p className="ant-upload-text">点击或拖拽文件到此处上传（仅支持txt、csv、json）</p>
          </Upload.Dragger>
        </UploadBox>
        <SectionTitleBox>
          <SectionTitle>文件列表</SectionTitle>
        </SectionTitleBox>
        <ResultBox>
          {/* 文件表格 */}
          {fileList.length > 0 ? (
            <Table
              columns={columns}
              dataSource={fileList}
              rowKey="name"
              pagination={false}
              style={{ background: '#fff',width: '100%', borderRadius: 8, boxShadow: '0 2px 8px rgba(25,118,210,0.06)' }}
              size="middle"
              bordered
            />
          ) : (
            <Empty description="暂无已上传文件" style={{ margin: '32px auto' }} />
          )}
          {/* 统计信息 */}
          <div style={{ display: 'flex', justifyContent: 'space-between', width: '100%', fontWeight: 700, fontSize: 14,padding:'5px' }}>
            <span>文件总数: {fileCount}</span>
            <span>上传文件合计: {totalSizeStr}</span>
          </div>
          {/* 缺失文件提醒 */}
          {missingFiles.length > 0 && (
            <div style={{ color: '#d32f2f', background: '#fff0f0', border: '1px solid #ffbaba', borderRadius: 6, padding: '10px 16px', margin: '16px 0 0 0', fontWeight: 600, fontSize: 15 }}>
              {missingFiles.join('、')} 文件异常丢失，
              <a href="#" style={{ color: '#d32f2f', textDecoration: 'underline', margin: '0 8px' }} onClick={e => { e.preventDefault(); handleDownloadMissing(); }}>下载异常文件清单</a>
              ，请
              <a href="#" style={{ color: '#d32f2f', textDecoration: 'underline', margin: '0 8px' }} onClick={e => { e.preventDefault(); handleResync(); }}>重新同步缓存文件</a>
            </div>
          )}
        </ResultBox>
        <Footer>
          <PrimaryButton type="primary" onClick={handleCompleteUpload} disabled={completeBtnDisabled}>
            完成上传
          </PrimaryButton>
        </Footer>
      </ContentBox>
    </Card>
  );
};

export default UploadDataStep; 