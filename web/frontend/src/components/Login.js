/*
Copyright (c) 2025 yanguangshun. All rights reserved.

本文件为登录页面组件，负责用户身份认证的表单与交互。

作者: yanguangshun
最后修改时间: 2025-09-07
*/
import React, { useState, useEffect } from 'react';
import { Form, Input, Button, App } from 'antd';
import styled, { createGlobalStyle } from 'styled-components';
import axios from '../utils/request';

const Background = styled.div`
  min-height: 100vh;
  width: 100vw;
  background: url('/login-bg.png') center center/cover no-repeat;
  position: fixed;
  top: 0;
  left: 0;
  z-index: 0;
  &::after {
    content: '';
    position: absolute;
    top: 0;
    left: 0;
    width: 100vw;
    height: 100vh;
    background: rgba(0, 0, 0, 0.3);
    z-index: 1;
  }
`;

// 未使用的组件，保留以备将来使用
// const CenteredBox = styled.div`
//   position: absolute;
//   top: 50%;
//   left: 50%;
//   transform: translate(-50%, -50%);
//   z-index: 2;
//   display: flex;
//   flex-direction: column;
//   align-items: center;
// `;

const LoginCard = styled.div`
  width: 440px;
  background: rgba(255, 255, 255, 0.3);
  border: 1px solid rgba(255, 255, 255, 0.2);
  border-radius: 20px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  position: relative;
  padding: 32px 40px 40px 40px;
  overflow: hidden;
  
  /* 精简阴影效果 */
  box-shadow: 
    0 3px 12px rgba(0, 0, 0, 0.15),
    0 1px 4px rgba(0, 0, 0, 0.1);
  
  /* 悬停效果 - 透明度和阴影变化 */
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  
  &:hover {
    background: rgba(255, 255, 255, 1);
    border: 1px solid rgba(255, 255, 255, 0.4);
    box-shadow: 
      0 3px 16px rgba(0, 0, 0, 0.25),
      0 1px 6px rgba(0, 0, 0, 0.15),
      0 0 0 1px rgba(255, 255, 255, 0.3);
  }
  
  /* 修复顶部装饰条错位问题 */
  &::before {
    content: '';
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 0px;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  }
`;

const CenterBox = styled.div`
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  z-index: 2;
`;


// 未使用的组件，保留以备将来使用
// const Title = styled.h2`
//   color: #e3e6f0;
//   font-size: 28px;
//   font-weight: bold;
//   margin-bottom: 32px;
//   letter-spacing: 4px;
//   text-shadow: 0 2px 8px #000a;
// `;

const StyledForm = styled(Form)`
  width: 100%;
  .ant-form-item {
    margin-bottom: 20px;
    display: flex;
    flex-direction: column;
    align-items: center;
  }
  .ant-form-item-label {
    display: none;
  }
`;

const LoginTitle = styled.h2`
  color: #1e293b;
  font-size: 24px;
  font-weight: 700;
  margin-bottom: 6px;
  text-align: center;
  letter-spacing: -0.5px;
`;

const LoginSubtitle = styled.p`
  color: #64748b;
  font-size: 14px;
  font-weight: 400;
  margin-bottom: 24px;
  text-align: center;
  line-height: 1.4;
`;

const StyledInput = styled(Input)`
  background: #f8fafc;
  color: #1e293b;
  border: 2px solid #e2e8f0;
  border-radius: 12px;
  width: 340px;
  height: 56px;
  font-size: 16px;
  font-weight: 400;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  
  &::placeholder {
    color: #94a3b8;
    font-weight: 400;
  }
  
  &:hover {
    border-color: #cbd5e1;
    background: #f1f5f9;
    box-shadow: 0 6px 20px rgba(0, 0, 0, 0.08);
  }
  
  &:focus {
    border-color: #667eea;
    background: #ffffff;
    box-shadow: 
      0 0 0 3px rgba(102, 126, 234, 0.1),
      0 6px 25px rgba(0, 0, 0, 0.12);
  }
`;

const StyledPasswordInput = styled(Input.Password)`
  background: #f8fafc;
  color: #1e293b;
  border: 2px solid #e2e8f0;
  border-radius: 12px;
  width: 340px;
  height: 56px;
  font-size: 16px;
  font-weight: 400;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  
  &::placeholder {
    color: #94a3b8;
    font-weight: 400;
  }
  
  &:hover {
    border-color: #cbd5e1;
    background: #f1f5f9;
    box-shadow: 0 6px 20px rgba(0, 0, 0, 0.08);
  }
  
  &:focus {
    border-color: #667eea;
    background: #ffffff;
    box-shadow: 
      0 0 0 3px rgba(102, 126, 234, 0.1),
      0 6px 25px rgba(0, 0, 0, 0.12);
  }
  
  .ant-input {
    background: transparent !important;
    color: #1e293b !important;
    font-weight: 400;
  }
`;

const StyledButton = styled(Button)`
  width: 340px;
  height: 56px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border: none;
  color: #ffffff;
  font-weight: 600;
  font-size: 16px;
  letter-spacing: 0.5px;
  border-radius: 12px;
  margin-top: 20px;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  position: relative;
  overflow: hidden;
  box-shadow: 
    0 4px 15px rgba(102, 126, 234, 0.25),
    0 8px 25px rgba(0, 0, 0, 0.1);
  
  /* 悬停态渐变覆盖 */
  &::before {
    content: '';
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    background: linear-gradient(135deg, #7c3aed 0%, #a855f7 100%);
    opacity: 0;
    transition: opacity 0.3s ease;
  }
  
  /* 确保文字在最上层 */
  & > span {
    position: relative;
    z-index: 1;
  }
  
  &:hover, &:focus {
    color: #ffffff !important;
    box-shadow: 
      0 8px 25px rgba(102, 126, 234, 0.4),
      0 15px 50px rgba(0, 0, 0, 0.15),
      0 20px 80px rgba(102, 126, 234, 0.1);
    
    &::before {
      opacity: 1;
    }
  }
  
  &:active {
    box-shadow: 
      0 4px 15px rgba(102, 126, 234, 0.3),
      0 8px 25px rgba(0, 0, 0, 0.12);
    transition: all 0.1s ease;
  }
  
  /* loading状态样式 */
  &.ant-btn-loading {
    .ant-btn-loading-icon {
      color: #ffffff !important;
    }
  }
`;

// 未使用的组件，保留以备将来使用
// const RowBox = styled.div`
//   display: flex;
//   flex-direction: row;
//   align-items: flex-start;
//   justify-content: center;
//   gap: 48px;
// `;

const GlobalLoginInputFix = createGlobalStyle`
  .ant-input-affix-wrapper {
    background: #f8fafc !important;
    border: 2px solid #e2e8f0 !important;
    transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1) !important;
  }
  
  .ant-input-affix-wrapper:hover {
    border-color: #cbd5e1 !important;
    background: #f1f5f9 !important;
    box-shadow: 0 6px 20px rgba(0, 0, 0, 0.08) !important;
  }
  
  .ant-input-affix-wrapper-focused {
    border-color: #667eea !important;
    background: #ffffff !important;
    box-shadow: 
      0 0 0 3px rgba(102, 126, 234, 0.1),
      0 6px 25px rgba(0, 0, 0, 0.12) !important;
  }
  
  /* Autofill hack: 让input被自动填充时背景和字体色与聚焦一致 */
  .ant-input-affix-wrapper input:-webkit-autofill {
    -webkit-box-shadow: 0 0 0 1000px #ffffff inset !important;
    box-shadow: 0 0 0 1000px #ffffff inset !important;
    color: #1e293b !important;
    caret-color: #1e293b !important;
    -webkit-text-fill-color: #1e293b !important;
    transition: background-color 5000s ease-in-out 0s;
  }
  
  .ant-input {
    color: #1e293b !important;
    font-weight: 400 !important;
  }
  
  .ant-input::placeholder {
    color: #94a3b8 !important;
    font-weight: 400 !important;
  }
  
  .anticon {
    color: #64748b !important;
    transition: color 0.3s ease !important;
  }
  
  .ant-input-affix-wrapper:hover .anticon {
    color: #475569 !important;
  }
  
  .ant-input-affix-wrapper-focused .anticon {
    color: #667eea !important;
  }
`;


const Login = ({ onLoginSuccess }) => {
  const [loading, setLoading] = useState(false);
  const { message } = App.useApp();

  // 检测autofill并给外层wrapper加高亮
  useEffect(() => {
    // 延迟执行，等待浏览器autofill渲染
    setTimeout(() => {
      const wrappers = document.querySelectorAll('.ant-input-affix-wrapper');
      wrappers.forEach(wrapper => {
        const input = wrapper.querySelector('input');
        if (input) {
          // 检查是否被autofill
          const isAutofilled = input.matches(':-webkit-autofill');
          if (isAutofilled) {
            wrapper.classList.add('ant-input-affix-wrapper-focused');
          } else {
            wrapper.classList.remove('ant-input-affix-wrapper-focused');
          }
        }
      });
    }, 300); // 300ms足够等待autofill
  }, []);

  const onFinish = async (values) => {
    setLoading(true);
    try {
      const params = new URLSearchParams();
      params.append('username', values.username);
      params.append('password', values.password);
      const response = await axios.post('/auth/token', params, {
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      });
      localStorage.setItem('token', response.data.access_token);
      message.success('登录成功');
      onLoginSuccess();
    } catch (error) {
      message.error('登录失败，请检查用户名和密码');
      console.error(error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      <GlobalLoginInputFix />
      <Background>
        <CenterBox>
          <LoginCard>
            <LoginTitle>GRAPHMIND欢迎您回来</LoginTitle>
            <LoginSubtitle>请登录您的账户以继续使用</LoginSubtitle>
            <StyledForm
              name="login"
              onFinish={onFinish}
              layout="vertical"
              autoComplete="off"
            >
              <Form.Item
                name="username"
                rules={[{ required: true, message: '请输入用户名' }]}
              >
                <StyledInput placeholder="请输入用户名" autoComplete="username" />
              </Form.Item>
              <Form.Item
                name="password"
                rules={[{ required: true, message: '请输入密码' }]}
              >
                <StyledPasswordInput placeholder="请输入密码" autoComplete="current-password" />
              </Form.Item>
              <Form.Item style={{ marginBottom: 0 }}>
                <StyledButton htmlType="submit" loading={loading}>
                  登录
                </StyledButton>
              </Form.Item>
            </StyledForm>
          </LoginCard>
        </CenterBox>
      </Background>
    </>
  );
};

export default Login; 