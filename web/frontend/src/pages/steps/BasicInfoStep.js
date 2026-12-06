/*
Copyright (c) 2025 yanguangshun. All rights reserved.

本文件为新建分析项目的基本信息填写步骤，包含表单输入与校验逻辑。
优化后的版本：简化必填字段，自动生成存储路径，可选字段折叠显示。

作者: yanguangshun AI助手: 柳诗言
最后修改时间: 2025-09-07
*/
import React, { useEffect, useState } from 'react';
import { Form, Input, Button, DatePicker, Collapse, App } from 'antd';
import { DownOutlined } from '@ant-design/icons';
import styled from 'styled-components';
import axios from '../../utils/request';
import moment from 'moment';
import { 
  fetchProjectInfo, 
  updateProjectInfoByStep, 
  extractBasicInfo,
  getStepStatus 
} from '../../utils/projectInfo';
import { generateStorageName } from '../../utils/pinyinUtils';

const Card = styled.div`
  background: #fff;
  border-radius: 8px;
  box-shadow: 0 8px 32px rgba(142, 111, 215, 0.18), 0 2px 8px rgba(25, 118, 210, 0.10);
  width: 1200px;
  margin: 0 auto;
  padding: 16px;
  display: flex;
  flex-direction: column;
  align-items: center;
  height: fit-content;
  max-height: none;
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

const StyledForm = styled(Form)`
  width: 100%;
  .ant-form-item {
    margin-bottom: 12px;
  }
  input, textarea, .ant-picker,
  .ant-input, .ant-input-textarea, .ant-input-affix-wrapper, .ant-picker {
    width: 500px !important;
    min-width: 200px;
    max-width: 100%;
  }
  .ant-form-item-label {
    text-align: right;
  }
  .ant-form-item-label > label {
    font-weight: 600;
    color: #263159;
  }
`;

const StyledButton = styled(Button)`
  background: #8445c8;
  border: none;
  color: #fff;
  font-weight: bold;
  border-radius: 6px;
  margin: 16px auto 8px auto;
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

const ContentBox = styled.div`
  width: 920px;
  margin: 0 auto;
  background: #fff;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  height: fit-content;
`;

const SectionTitleBox = styled.div`
  width: 100%;
  border: 1.5px dashed #bfaaff;
  border-radius: 8px;
  margin: 12px 0 12px 0;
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
  
  /* 确保只读输入框的文字颜色正确显示 */
  .ant-input[readonly] {
    color: #333 !important;
    background-color: #f5f5f5 !important;
    opacity: 1 !important;
  }
  
  .ant-input-disabled {
    color: #333 !important;
    background-color: #f5f5f5 !important;
    opacity: 1 !important;
  }
`;

const AutoGenerateHint = styled.div`
  font-size: 12px;
  color: #999;
  margin-top: 6px;
  margin-bottom: 8px;
  font-style: italic;
  line-height: 1.4;
  padding: 2px 0;
`;

const BasicInfoStep = ({ onNext }) => {
  const [form] = Form.useForm();
  const { message } = App.useApp();
  // storageName 响应式，每次组件显示时都从 sessionStorage 获取
  const [storageName, setStorageName] = useState(() => window.sessionStorage.getItem('currentStorageName'));
  const [isProjectCreated, setIsProjectCreated] = useState(false);
  const [loading, setLoading] = useState(false);
  const [updateLoading, setUpdateLoading] = useState(false);
  const [generatedStorageName, setGeneratedStorageName] = useState('');

  // 安全处理创建时间格式化的通用函数
  const formatCreateTime = (timeValue) => {
    if (!timeValue) return moment().format('YYYY-MM-DD HH:mm:ss');
    if (moment.isMoment(timeValue)) return timeValue.format('YYYY-MM-DD HH:mm:ss');
    if (typeof timeValue === 'string') return timeValue;
    return moment().format('YYYY-MM-DD HH:mm:ss');
  };

  // 每次组件显示时都同步 sessionStorage
  useEffect(() => {
    const syncStorageName = () => {
      setStorageName(window.sessionStorage.getItem('currentStorageName'));
    };
    // 页面显示时同步
    window.addEventListener('focus', syncStorageName);
    // 组件挂载时同步
    syncStorageName();
    return () => {
      window.removeEventListener('focus', syncStorageName);
    };
  }, []);

  useEffect(() => {
    if (storageName) {
      fetchProjectInfo(storageName).then(info => {
        if (info && info.success && info.data) {
          // 使用新的提取方法，兼容新旧结构
          const basicInfoData = extractBasicInfo(info.data);
          
          // 检查项目是否已创建（通过检查basicInfo步骤状态）
          const stepStatus = getStepStatus(info.data, 'basicInfo');
          const projectExists = stepStatus === 'completed' || stepStatus === 'ready';
          setIsProjectCreated(projectExists);
          
          form.resetFields();
          setTimeout(() => {
            console.log('[BasicInfoStep] 设置表单值:', {
              name: basicInfoData.name,
              storageName: basicInfoData.storageName,
              currentStorageName: storageName,
              createTime: basicInfoData.createTime
            });
            form.setFieldsValue({
              name: basicInfoData.name,
              storageName: basicInfoData.storageName || storageName,
              createTime: basicInfoData.createTime ? moment(basicInfoData.createTime) : moment(),
              subject: basicInfoData.subject,
              remark: basicInfoData.remark || '',
              target: basicInfoData.target || '',
              purpose: basicInfoData.purpose || ''
            });
            setGeneratedStorageName(basicInfoData.storageName || storageName || '');
          }, 0);
        } else {
          // 没有现有数据，设置默认值
          setIsProjectCreated(false);
          form.resetFields();
          setTimeout(() => {
            form.setFieldsValue({
              createTime: moment(),
              remark: '',
              target: '',
              purpose: ''
            });
          }, 0);
        }
      });
    } else {
      setIsProjectCreated(false);
      form.resetFields();
      setTimeout(() => {
        form.setFieldsValue({
          createTime: moment(),
          remark: '',
          target: '',
          purpose: ''
        });
      }, 0);
    }
  }, [storageName, form]);

  // 监听项目名称变化，自动生成存储路径（仅限新项目）
  const handleProjectNameChange = (e) => {
    const projectName = e.target.value;
    // 只有在项目未创建时才自动生成存储路径和更新创建时间
    if (projectName && !isProjectCreated) {
      const autoStorageName = generateStorageName(projectName);
      setGeneratedStorageName(autoStorageName);
      form.setFieldsValue({ 
        storageName: autoStorageName,
        createTime: moment() // 同时确保创建时间是最新的
      });
    }
    // 如果项目已创建，项目名称修改不会影响存储路径和创建时间
  };

  const onFinish = async (values) => {
    setLoading(true);

    const payload = {
      name: values.name,
      storage_name: values.storageName,
      create_time: formatCreateTime(values.createTime),
      subject: values.subject || '',
      remark: values.remark || '',
      target: values.target || '',
      purpose: values.purpose || '',
    };
    try {
      const res = await axios.post('/projects/create', payload);
      if (res.data.success) {
        message.success('项目创建成功');
        // 存储 storageName 到 sessionStorage
        window.sessionStorage.setItem('currentStorageName', values.storageName);
        
        // 使用新的步骤化更新方式，更新basicInfo步骤
        const basicInfoData = {
          name: values.name,
          storageName: values.storageName,
          createTime: formatCreateTime(values.createTime),
          subject: values.subject || '',
          remark: values.remark || '',
          target: values.target || '',
          purpose: values.purpose || ''
        };
        
        const updateResult = await updateProjectInfoByStep(
          values.storageName, 
          'basicInfo', 
          basicInfoData, 
          'completed'
        );
        
        if (updateResult && updateResult.success) {
          setIsProjectCreated(true);
        } else {
          console.warn('[BasicInfoStep] basicInfo步骤更新失败:', updateResult);
        }
        
        onNext();
      } else {
        message.error(res.data.msg || '创建失败');
      }
    } catch (e) {
      message.error('网络或服务器错误');
    } finally {
      setLoading(false);
    }
  };

  const onUpdate = async (values) => {
    setUpdateLoading(true);
    try {

      // 更新数据库中的项目信息
      const payload = {
        name: values.name,
        storage_name: values.storageName,
        create_time: formatCreateTime(values.createTime),
        subject: values.subject || '',
        remark: values.remark || '',
        target: values.target || '',
        purpose: values.purpose || '',
      };
      
      const res = await axios.put(`/projects/update?projectName=${storageName}`, payload);
      if (res.data.success) {
        // 更新info.json中的基本信息（状态不变）
        const basicInfoData = {
          name: values.name,
          storageName: values.storageName,
          createTime: formatCreateTime(values.createTime),
          subject: values.subject || '',
          remark: values.remark || '',
          target: values.target || '',
          purpose: values.purpose || ''
        };
        
        const updateResult = await updateProjectInfoByStep(
          storageName, 
          'basicInfo', 
          basicInfoData, 
          'completed' // 保持状态不变
        );
        
        if (updateResult && updateResult.success) {
          message.success('信息更新成功');
          // 信息更新成功后跳转到下一步
          onNext();
        } else {
          console.warn('[BasicInfoStep] info.json更新失败:', updateResult);
          message.warning('信息已更新，但状态同步失败');
          // 即使状态同步失败，也允许跳转到下一步
          onNext();
        }
      } else {
        message.error(res.data.msg || '更新失败');
      }
    } catch (e) {
      console.error('[BasicInfoStep] 更新失败:', e);
      message.error('网络或服务器错误');
    } finally {
      setUpdateLoading(false);
    }
  };

  return (
    <Card>
      <ContentBox>
        <StyledForm
          key={storageName || 'empty'}
          form={form}
          layout="horizontal"
          labelCol={{ flex: '120px' }}
          wrapperCol={{ flex: 'auto' }}
          onFinish={isProjectCreated ? onUpdate : onFinish}
        >
          <SectionTitleBox>
            <SectionTitle>基本信息</SectionTitle>
          </SectionTitleBox>
          
          {/* 必填字段区域 */}
          <Form.Item label="项目名称" name="name" rules={[{ required: true, message: '请输入项目名称' }]}> 
            <Input 
              placeholder="请输入项目名称" 
              onChange={handleProjectNameChange}
            />
          </Form.Item>
          <Form.Item label="分析领域" name="subject" rules={[{ required: true, message: '请输入项目分析领域' }]}> 
            <Input placeholder="请输入项目分析领域" />
          </Form.Item>

          {/* 可选字段折叠区域 */}
          <StyledCollapse 
            expandIcon={({ isActive }) => <DownOutlined rotate={isActive ? 180 : 0} />}
            defaultActiveKey={['1']}
            ghost
            items={[
              {
                key: '1',
                label: '更多选项（可选）',
                children: (
                  <div>
              {/* 存储路径 */}
              <Form.Item label="存储路径" name="storageName" rules={[
                { required: true, message: '项目存储路径不能为空' },
                { pattern: /^[A-Za-z0-9]+$/, message: '只能包含英文和数字' }
              ]}> 
                <Input 
                  readOnly={true}
                  value={form.getFieldValue('storageName') || storageName || ''}
                  style={{ 
                    backgroundColor: '#f5f5f5',
                    color: '#333 !important',
                    cursor: 'not-allowed',
                    opacity: 1
                  }}
                />
                <AutoGenerateHint>
                  🔒 项目已创建，存储路径不可修改
                </AutoGenerateHint>
              </Form.Item>
              
              {/* 创建时间 */}
              <Form.Item label="创建时间" name="createTime" rules={[{ required: true, message: '创建时间不能为空' }]}> 
                <Input
                  readOnly={true}
                  value={form.getFieldValue('createTime') ? 
                    (moment.isMoment(form.getFieldValue('createTime')) ? 
                      form.getFieldValue('createTime').format('YYYY-MM-DD HH:mm:ss') : 
                      form.getFieldValue('createTime')
                    ) : ''
                  }
                  style={{ 
                    backgroundColor: '#f5f5f5',
                    color: '#333 !important',
                    cursor: 'not-allowed',
                    opacity: 1
                  }}
                />
                <AutoGenerateHint>
                  🔒 项目已创建，创建时间不可修改
                </AutoGenerateHint>
              </Form.Item>

              <Form.Item 
                label="项目简介" 
                name="remark"
                style={{ marginBottom: '20px' }}
              > 
                <Input.TextArea 
                  placeholder="请输入项目简介（可选）" 
                  rows={2} 
                  style={{ resize: 'vertical' }}
                />
              </Form.Item>
              
              <Form.Item 
                label="分析目标" 
                name="target" 
                rules={[{ max: 2000, message: '最多2000字符' }]}
                style={{ marginBottom: '20px' }}
              > 
                <Input.TextArea 
                  placeholder="详细描述分析目标（可选）" 
                  rows={3} 
                  maxLength={2000} 
                  showCount 
                  style={{ resize: 'vertical' }}
                />
              </Form.Item>
              
              <Form.Item 
                label="分析用途" 
                name="purpose" 
                rules={[{ max: 2000, message: '最多2000字符' }]}
                style={{ marginBottom: '8px' }}
              > 
                <Input.TextArea 
                  placeholder="描述分析的具体用途（可选）" 
                  rows={3} 
                  maxLength={2000} 
                  showCount 
                  style={{ resize: 'vertical' }}
                />
              </Form.Item>
                  </div>
                )
              }
            ]}
          />
          
          {isProjectCreated ? (
            <StyledButton 
              type="primary" 
              htmlType="submit" 
              loading={updateLoading}
            >
              信息更新
            </StyledButton>
          ) : (
            <StyledButton 
              type="primary" 
              htmlType="submit" 
              loading={loading}
            >
              生成项目
            </StyledButton>
          )}
        </StyledForm>
      </ContentBox>
    </Card>
  );
};

export default BasicInfoStep; 