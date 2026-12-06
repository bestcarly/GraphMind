/*
Copyright (c) 2025 yanguangshun. All rights reserved.

本文件为全局样式管理，统一管理所有页面共用的样式定义。

作者: yanguangshun
最后修改时间: 2025-09-07
*/
import { createGlobalStyle } from 'styled-components';

// 全局样式定义
export const GlobalPaddingStyle = createGlobalStyle`
  .ant-layout,
  .ant-layout-header,
  .ant-layout-content,
  .ant-card,
  .ant-card-body {
    padding: 0px ;
  }
  div {
    padding: 0px ;
  }
  /* 针对红框容器强制设置padding和margin为2px */
  div.sc-UqUTu.fGeLTc {
    padding-top: 2px !important;
    margin: 2px !important;
  }
  .fGeLTc {
    padding: 2px !important;
    margin: 2px !important;
  }
`;

// 通用页面背景样式
export const PageBg = `
  background: #f7f8fa;
  min-height: 100%; /* 改为最小高度，允许内容撑开 */
  display: flex;
  flex-direction: column;
  padding: 12px; /* 恢复padding */
  box-sizing: border-box; /* 确保padding不会增加总高度 */
  flex: 1; /* 填满父容器 */
`;

// 通用容器样式
export const WorkflowContainer = `
  background: #fff;
  border-radius: 18px;
  box-shadow: 0 4px 24px #e3eafe;
  max-width: 1280px;
  margin: 16px auto; /* 上下边距减小 */
  padding: 24px 36px; /* 上下padding减小 */
  display: flex;
  flex-direction: column;
  min-height: calc(100vh - 120px); /* 最小高度，减去头部和边距 */
  box-sizing: border-box; /* 确保padding不会增加总高度 */
`;

// 通用标题样式
export const TitleBar = `
  font-size: 28px;
  font-weight: 900;
  color: #1976d2;
  margin-bottom: 28px;
  letter-spacing: 1.2px;
  text-align: left;
`;

// 通用分区标题样式
export const SectionTitle = `
  font-size: 18px;
  font-weight: 700;
  color: #4b3a6a;
  margin: 32px 0 12px 0;
`;

// 通用文本样式
export const TextContent = `
  color: #444;
  text-align: left;
  margin-bottom: 18px;
  font-size: 15px;
  line-height: 1.9;
`;

// 通用列表样式
export const ListStyle = `
  padding-left: 24px;
  color: #555;
  font-size: 15px;
  line-height: 2;
  margin-bottom: 18px;
`;

// 通用底部提示样式
export const FooterText = `
  color: #888;
  font-size: 13px;
  margin-top: 32px;
`; 