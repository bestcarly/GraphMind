/*
Copyright (c) 2025 yanguangshun. All rights reserved.

本文件为项目文件配置表单组件，负责项目配置文件路径和内容的输入。

作者: yanguangshun
最后修改时间: 2025-06-09
*/
import React, { useState } from 'react';
import { Form, Input, Button, message } from 'antd';
import axios from '../utils/request';

const ProjectFileConfigForm = () => {
  const [form] = Form.useForm();
  const [loading, setLoading] = useState(false);

  const onFinish = async (values) => {
    setLoading(true);
    try {
      // 调用后端项目文件配置接口
      const response = await axios.post('/projects/config-files', values);
      if (response.data.success) {
        message.success('项目文件配置成功');
      } else {
        message.error(response.data.msg || '项目文件配置失败');
      }
    } catch (error) {
      message.error('项目文件配置失败: ' + error.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <Form form={form} onFinish={onFinish} layout="vertical">
      <Form.Item
        name="configPath"
        label="配置文件路径"
        rules={[{ required: true, message: '请输入配置文件路径' }]}
      >
        <Input />
      </Form.Item>
      <Form.Item
        name="configContent"
        label="配置内容"
        rules={[{ required: true, message: '请输入配置内容' }]}
      >
        <Input.TextArea />
      </Form.Item>
      <Form.Item>
        <Button type="primary" htmlType="submit" loading={loading}>
          提交
        </Button>
      </Form.Item>
    </Form>
  );
};

export default ProjectFileConfigForm; 