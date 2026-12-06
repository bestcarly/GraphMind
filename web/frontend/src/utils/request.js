/*
Copyright (c) 2025 yanguangshun. All rights reserved.

本文件为axios请求封装，统一处理前端HTTP请求。

作者: yanguangshun
最后修改时间: 2025-09-07
*/
import axios from 'axios';

const instance = axios.create({
  baseURL: '/api',
  timeout: 500000,
});

// 请求拦截器，自动添加认证token
instance.interceptors.request.use(
  (config) => {
    // 从localStorage获取token
    const token = localStorage.getItem('token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// 响应拦截器，处理认证错误
instance.interceptors.response.use(
  (response) => {
    return response;
  },
  (error) => {
    if (error.response?.status === 401) {
      // 认证失败，清除token并跳转到登录页面
      localStorage.removeItem('token');
      // 刷新页面会触发App.js中的登录状态检查
      window.location.reload();
    }
    return Promise.reject(error);
  }
);

// 导出 baseURL 供特殊场景使用
export const baseURL = instance.defaults.baseURL;

export default instance; 