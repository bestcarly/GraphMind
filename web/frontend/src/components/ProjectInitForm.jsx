/*
Copyright (c) 2025 yanguangshun. All rights reserved.

本文件为项目初始化表单组件，负责新建项目的基本信息输入。

作者: yanguangshun
最后修改时间: 2025-06-09
*/
import React, { useState } from 'react';
import { Form, Input, Button, message } from 'antd';
import axios from '../utils/request';

const ProjectInitForm = ({ onSuccess }) => {
  const [form] = Form.useForm();
  const [loading, setLoading] = useState(false);

  const onFinish = async (values) => {
    setLoading(true);
    try {
      // 调用后端项目初始化接口
      const response = await axios.post('/projects/init-framework', values);
      if (response.data.success) {
        message.success('项目初始化成功');
        onSuccess();
      } else {
        message.error(response.data.msg || '项目初始化失败');
      }
    } catch (error) {
      message.error('项目初始化失败: ' + error.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <Form form={form} onFinish={onFinish} layout="vertical">
      <Form.Item
        name="projectName"
        label="项目名称"
        rules={[{ required: true, message: '请输入项目名称' }]}
      >
        <Input />
      </Form.Item>
      <Form.Item
        name="description"
        label="项目描述"
        rules={[{ required: true, message: '请输入项目描述' }]}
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

export default ProjectInitForm; 