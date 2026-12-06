/*
Copyright (c) 2025 yanguangshun. All rights reserved.

本组件为统一的页面标题组件，用于所有页面的标题和描述展示。

作者: yanguangshun
最后修改时间: 2025-01-18
*/
import React from 'react';

const PageHeader = ({ icon: Icon, title, description }) => {
  return (
    <div style={{ 
      maxWidth: '1280px',
      width: '100%',
      margin: '0 auto',
      marginTop: '20px', /* 与导航条增加上间距 */
      marginBottom: '40px', /* 与卡片增加下间距 */
      color: 'white',
      paddingLeft: '36px', /* 与卡片内部padding保持一致 */
      paddingRight: '36px'
    }}>
      <h1 style={{ 
        fontSize: '32px', 
        fontWeight: 'bold', 
        margin: '0 0 17px 0', /* 与介绍文字间距从12px增加到17px */
        color: '#fff',
        display: 'flex',
        alignItems: 'center',
        textShadow: '0 2px 4px rgba(0, 0, 0, 0.3)'
      }}>
        {Icon && <Icon style={{ marginRight: 12, fontSize: 32, color: '#fff' }} />}
        {title}
      </h1>
      <p style={{ 
        fontSize: '16px', 
        margin: '0', 
        color: 'rgba(255, 255, 255, 0.9)',
        textShadow: '0 1px 2px rgba(0, 0, 0, 0.2)'
      }}>
        {description}
      </p>
    </div>
  );
};

export default PageHeader; 