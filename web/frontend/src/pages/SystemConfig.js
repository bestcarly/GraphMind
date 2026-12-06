/*
Copyright (c) 2025 yanguangshun. All rights reserved.

本文件为系统配置页面，包含用户账户管理和大模型密钥配置功能。

作者: yanguangshun AI助手: 柳诗言
最后修改时间: 2025-09-07
*/

import React, { useState, useEffect } from 'react';
import { 
  Card, 
  Form, 
  Input, 
  Button, 
  message, 
  Tabs, 
  Row, 
  Col, 
  Typography, 
  Space,
  Divider,
  Spin,
  App
} from 'antd';
import { UserOutlined, KeyOutlined, SettingOutlined, ToolOutlined } from '@ant-design/icons';
import styled from 'styled-components';
import axios from '../utils/request';
import { PageBg, WorkflowContainer } from '../styles/globalStyles';
import PageHeader from '../components/PageHeader';

const { Title, Text } = Typography;

// 使用与其他页面一致的布局容器
const StyledPageBg = styled.div`
  ${PageBg}
  background: transparent;
  padding: 20px;
  display: flex;
  justify-content: center;
  align-items: flex-start;
`;

const StyledWorkflowContainer = styled.div`
  ${WorkflowContainer}
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(10px);
  border: 1px solid rgba(255, 255, 255, 0.3);
  margin: 0 auto;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.15);
  max-width: 1280px;
  width: 100%;
  border-radius: 12px;
  padding: 32px;
`;



const StyledTabs = styled(Tabs)`
  .ant-tabs-nav {
    margin-bottom: 32px;
  }
  
  .ant-tabs-tab {
    font-size: 16px;
    font-weight: 600;
    
    .anticon {
      margin-right: 8px;
    }
  }
  
  .ant-tabs-tab-active {
    color: #8445c8 !important;
  }
  
  .ant-tabs-ink-bar {
    background: #8445c8;
  }
`;

const ConfigSection = styled.div`
  margin-bottom: 32px;
  
  .section-title {
    color: #263159;
    font-size: 18px;
    font-weight: 600;
    margin-bottom: 16px;
    display: flex;
    align-items: center;
    
    &::before {
      content: '';
      width: 3px;
      height: 18px;
      background: #8445c8;
      margin-right: 8px;
      border-radius: 2px;
    }
  }
  
  .section-description {
    color: #666;
    margin-bottom: 20px;
    line-height: 1.6;
  }
`;

const StyledButton = styled(Button)`
  background: #8445c8;
  border: none;
  border-radius: 6px;
  height: 40px;
  font-weight: 600;
  
  &:hover, &:focus {
    background: #6d2fa7 !important;
    border-color: #6d2fa7 !important;
  }
`;

const SystemConfig = () => {
  const { message: messageApi } = App.useApp();
  const [userForm] = Form.useForm();
  const [configForm] = Form.useForm();
  const [loading, setLoading] = useState(false);
  const [userLoading, setUserLoading] = useState(false);
  const [userInfo, setUserInfo] = useState(null);
  const [systemConfig, setSystemConfig] = useState([]);
  const [authError, setAuthError] = useState(false);
  const [recoveringTasks, setRecoveringTasks] = useState(false);

  // 获取用户信息
  const fetchUserInfo = async () => {
    try {
      setUserLoading(true);
      setAuthError(false);
      const response = await axios.get('/system/user');
      if (response.data) {
        setUserInfo(response.data);
        userForm.setFieldsValue({
          username: response.data.username
        });
      }
    } catch (error) {
      if (error.response?.status === 401) {
        setAuthError(true);
        messageApi.error('认证已过期，请重新登录');
      } else {
        messageApi.error('获取用户信息失败');
      }
    } finally {
      setUserLoading(false);
    }
  };

  // 获取系统配置
  const fetchSystemConfig = async () => {
    try {
      setLoading(true);
      setAuthError(false);
      const response = await axios.get('/system/config');
      if (response.data.success) {
        setSystemConfig(response.data.data);
        
        // 设置表单初始值
        const configValues = {};
        response.data.data.forEach(config => {
          configValues[config.config_key] = config.config_value;
        });
        configForm.setFieldsValue(configValues);
      }
    } catch (error) {
      if (error.response?.status === 401) {
        setAuthError(true);
        messageApi.error('认证已过期，请重新登录');
      } else {
        messageApi.error('获取系统配置失败');
      }
    } finally {
      setLoading(false);
    }
  };

  // 恢复中断的任务
  const handleRecoverTasks = async () => {
    try {
      setRecoveringTasks(true);
      messageApi.info('正在检查并恢复中断的任务...');
      
      const response = await axios.post('/system/recover-tasks');
      
      if (response.data.success) {
        messageApi.success('任务恢复检查完成！请查看系统日志了解详细结果');
      } else {
        messageApi.error(response.data.message || '任务恢复失败');
      }
    } catch (error) {
      console.error('任务恢复失败:', error);
      messageApi.error('任务恢复失败，请稍后重试');
    } finally {
      setRecoveringTasks(false);
    }
  };

  useEffect(() => {
    // 检查是否有token
    const token = localStorage.getItem('token');
    if (!token) {
      setAuthError(true);
      messageApi.error('请先登录系统');
      return;
    }
    
    fetchUserInfo();
    fetchSystemConfig();
  }, []);

  // 监听认证状态变化
  useEffect(() => {
    const handleStorageChange = (e) => {
      if (e.key === 'token' && !e.newValue) {
        // token被清除，设置认证错误状态
        setAuthError(true);
      }
    };
    
    window.addEventListener('storage', handleStorageChange);
    return () => window.removeEventListener('storage', handleStorageChange);
  }, []);

  // 如果认证错误，显示提示界面
  if (authError) {
    return (
      <StyledPageBg>
        <PageHeader 
          title="系统配置"
          description="管理用户账户和系统参数"
          icon={SettingOutlined}
        />
        
        <StyledWorkflowContainer>
          <div style={{ textAlign: 'center', padding: '60px 20px' }}>
            <Title level={3} style={{ color: '#ff4d4f', marginBottom: '16px' }}>
              认证已过期
            </Title>
            <Text style={{ fontSize: '16px', color: '#666' }}>
              请重新登录后再访问系统配置页面
            </Text>
            <div style={{ marginTop: '24px' }}>
              <Button 
                type="primary" 
                size="large"
                onClick={() => window.location.reload()}
              >
                返回登录
              </Button>
            </div>
          </div>
        </StyledWorkflowContainer>
      </StyledPageBg>
    );
  }

  // 更新用户信息
  const handleUserUpdate = async (values) => {
    try {
      setUserLoading(true);
      const updateData = {
        username: values.username
      };
      
      // 如果有密码更新
      if (values.currentPassword && values.newPassword) {
        updateData.current_password = values.currentPassword;
        updateData.new_password = values.newPassword;
      }
      
      const response = await axios.put('/system/user', updateData);
      if (response.data.success) {
        messageApi.success('用户信息更新成功');
        userForm.resetFields(['currentPassword', 'newPassword', 'confirmPassword']);
        fetchUserInfo(); // 重新获取用户信息
      }
    } catch (error) {
      messageApi.error(error.response?.data?.detail || '用户信息更新失败');
    } finally {
      setUserLoading(false);
    }
  };

  // 更新系统配置
  const handleConfigUpdate = async (values) => {
    try {
      setLoading(true);
      const configs = Object.keys(values).map(key => ({
        config_key: key,
        config_value: values[key] || ''
      }));
      
      const response = await axios.put('/system/config', { configs });
      if (response.data.success) {
        messageApi.success('系统配置更新成功');
        fetchSystemConfig(); // 重新获取配置
      }
    } catch (error) {
      messageApi.error('系统配置更新失败');
    } finally {
      setLoading(false);
    }
  };

  return (
    <StyledPageBg>
      <PageHeader 
        title="系统配置"
        description="管理用户账户和系统参数"
        icon={SettingOutlined}
      />
      
      <StyledWorkflowContainer>
        <StyledTabs 
          defaultActiveKey="user" 
          size="large"
          items={[
          {
            key: "user",
            label: (
              <>
                <UserOutlined />
                账户设置
              </>
            ),
            children: (
              <Spin spinning={userLoading}>
                <ConfigSection>
                  <div className="section-title">用户账户管理</div>
                  <div className="section-description">
                    管理登录账户的用户名和密码，确保系统安全。
                  </div>
                  
                  <Form
                    form={userForm}
                    layout="vertical"
                    onFinish={handleUserUpdate}
                    style={{ maxWidth: 500 }}
                  >
                    <Form.Item
                      label="用户名"
                      name="username"
                      rules={[
                        { required: true, message: '请输入用户名' },
                        { min: 3, message: '用户名至少3个字符' }
                      ]}
                    >
                      <Input placeholder="请输入用户名" size="large" />
                    </Form.Item>
                    
                    <Divider>修改密码（可选）</Divider>
                    
                    <Form.Item
                      label="当前密码"
                      name="currentPassword"
                    >
                      <Input.Password placeholder="请输入当前密码" size="large" />
                    </Form.Item>
                    
                    <Form.Item
                      label="新密码"
                      name="newPassword"
                      rules={[
                        ({ getFieldValue }) => ({
                          validator(_, value) {
                            const currentPassword = getFieldValue('currentPassword');
                            if (currentPassword && !value) {
                              return Promise.reject(new Error('请输入新密码'));
                            }
                            if (value && value.length < 6) {
                              return Promise.reject(new Error('密码至少6个字符'));
                            }
                            return Promise.resolve();
                          },
                        }),
                      ]}
                    >
                      <Input.Password placeholder="请输入新密码" size="large" />
                    </Form.Item>
                    
                    <Form.Item
                      label="确认密码"
                      name="confirmPassword"
                      dependencies={['newPassword']}
                      rules={[
                        ({ getFieldValue }) => ({
                          validator(_, value) {
                            const newPassword = getFieldValue('newPassword');
                            if (newPassword && !value) {
                              return Promise.reject(new Error('请确认新密码'));
                            }
                            if (newPassword && value && newPassword !== value) {
                              return Promise.reject(new Error('两次输入的密码不一致'));
                            }
                            return Promise.resolve();
                          },
                        }),
                      ]}
                    >
                      <Input.Password placeholder="请再次输入新密码" size="large" />
                    </Form.Item>
                    
                    <Form.Item>
                      <StyledButton 
                        type="primary" 
                        htmlType="submit" 
                        loading={userLoading}
                        size="large"
                      >
                        更新账户信息
                      </StyledButton>
                    </Form.Item>
                  </Form>
                </ConfigSection>
              </Spin>
            )
          },
          {
            key: "llm",
            label: (
              <>
                <KeyOutlined />
                大模型配置
              </>
            ),
            children: (
              <Spin spinning={loading}>
                <ConfigSection>
                  <div className="section-title">大模型API密钥配置</div>
                  <div className="section-description">
                    配置各个大模型服务商的API密钥，用于文本分析和知识图谱构建。密钥信息加密存储，请确保密钥的有效性。
                  </div>
                  
                  <Form
                    form={configForm}
                    layout="vertical"
                    onFinish={handleConfigUpdate}
                  >
                    <Form.Item
                      label="OpenAI API密钥"
                      name="openai_api_key"
                      extra="用于GPT系列模型的API访问"
                    >
                      <Input.Password 
                        placeholder="请输入OpenAI API密钥" 
                        size="large"
                        visibilityToggle
                      />
                    </Form.Item>
                    
                    <Form.Item
                      label="通义千问API密钥"
                      name="tongyi_api_key"
                      extra="用于阿里云通义千问模型的API访问"
                    >
                      <Input.Password 
                        placeholder="请输入通义千问API密钥" 
                        size="large"
                        visibilityToggle
                      />
                    </Form.Item>
                    
                    <Form.Item
                      label="Google API密钥"
                      name="google_api_key"
                      extra="用于Google云端AI服务的API访问"
                    >
                      <Input.Password 
                        placeholder="请输入Google API密钥" 
                        size="large"
                        visibilityToggle
                      />
                    </Form.Item>
                    
                    <Form.Item>
                      <Space>
                        <StyledButton 
                          type="primary" 
                          htmlType="submit" 
                          loading={loading}
                          size="large"
                        >
                          保存配置
                        </StyledButton>
                        <Button 
                          onClick={() => configForm.resetFields()} 
                          size="large"
                        >
                          重置
                        </Button>
                      </Space>
                    </Form.Item>
                  </Form>
                </ConfigSection>
              </Spin>
            )
          },
          {
            key: "system",
            label: (
              <>
                <SettingOutlined />
                系统信息
              </>
            ),
            children: (
              <ConfigSection>
                <div className="section-title">系统信息</div>
                <div className="section-description">
                  当前系统的基本信息和配置状态。
                </div>
                
                <Row gutter={24}>
                  <Col span={12}>
                    <Card size="small" style={{ marginBottom: 16 }}>
                      <Text strong>系统名称：</Text>
                      <Text>TRS Graph分析系统</Text>
                    </Card>
                    
                    <Card size="small" style={{ marginBottom: 16 }}>
                      <Text strong>系统版本：</Text>
                      <Text>1.0.0</Text>
                    </Card>
                    
                    <Card size="small" style={{ marginBottom: 16 }}>
                      <Text strong>当前用户：</Text>
                      <Text>{userInfo?.username}</Text>
                    </Card>
                  </Col>
                  
                  <Col span={12}>
                    <Card size="small" style={{ marginBottom: 16 }}>
                      <Text strong>账户创建时间：</Text>
                      <Text>{userInfo?.created_at}</Text>
                    </Card>
                    
                    <Card size="small" style={{ marginBottom: 16 }}>
                      <Text strong>最后更新时间：</Text>
                      <Text>{userInfo?.updated_at}</Text>
                    </Card>
                    
                    <Card size="small" style={{ marginBottom: 16 }}>
                      <Text strong>配置项数量：</Text>
                      <Text>{systemConfig.length} 项</Text>
                    </Card>
                  </Col>
                </Row>
              </ConfigSection>
            )
          },
          {
            key: "maintenance",
            label: (
              <>
                <ToolOutlined />
                系统维护
              </>
            ),
            children: (
              <ConfigSection>
                <div className="section-title">系统维护工具</div>
                <div className="section-description">
                  提供系统维护和故障排除工具，用于解决常见的系统问题。
                </div>
                
                <div style={{ marginBottom: 24, padding: 24, background: '#f8f9fa', borderRadius: 8, border: '1px solid #e9ecef' }}>
                  <div style={{ marginBottom: 16 }}>
                    <Text strong style={{ fontSize: 16 }}>任务状态恢复</Text>
                  </div>
                  <div style={{ marginBottom: 16, color: '#666', lineHeight: 1.6 }}>
                    当系统重启后，如果发现有项目显示"运行中"但实际上后台任务已停止，
                    可以使用此工具检查并恢复中断的任务。系统会自动检查数据库中的任务状态，
                    并尝试重新启动中断的任务或将其标记为失败。
                  </div>
                  <StyledButton 
                    type="primary" 
                    onClick={handleRecoverTasks}
                    loading={recoveringTasks}
                    icon={<ToolOutlined />}
                    size="large"
                  >
                    {recoveringTasks ? '正在检查恢复...' : '检查并恢复中断任务'}
                  </StyledButton>
                </div>
                
                <div style={{ padding: 16, background: '#fff2e8', borderRadius: 8, border: '1px solid #ffd591' }}>
                  <Text style={{ fontSize: 14, color: '#d46b08' }}>
                    💡 <strong>提示：</strong>此操作会检查数据库中所有状态为"运行中"的任务，
                    如果任务对应的项目目录存在且有效，系统会尝试重新启动任务；
                    否则会将任务标记为失败。操作结果会显示在系统日志中。
                  </Text>
                </div>
              </ConfigSection>
            )
          }
          ]}
        />
      </StyledWorkflowContainer>
    </StyledPageBg>
  );
};

export default SystemConfig;
