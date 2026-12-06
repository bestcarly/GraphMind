/*
Copyright (c) 2025 yanguangshun. All rights reserved.

本组件为压缩版分析进度展示组件，用于在顶部导航栏显示当前运行的项目进度。

作者: yanguangshun
最后修改时间: 2025-01-18
*/
import React, { useState, useEffect, useRef } from 'react';
import CountUp from 'react-countup';

const CompactProgressDisplay = ({ runningProjects }) => {
  const [current, setCurrent] = useState(0);
  const timerRef = useRef();

  // 预加载轮播背景图片
  useEffect(() => {
    for (let i = 1; i <= 14; i++) {
      const img = new window.Image();
      img.src = `/lunbo/bg${i}.jpg`;
    }
  }, []);

  useEffect(() => {
    if (runningProjects.length <= 1) return;
    timerRef.current = setInterval(() => {
      setCurrent(prev => (prev + 1) % runningProjects.length);
    }, 4000);
    return () => clearInterval(timerRef.current);
  }, [runningProjects.length]);

  if (runningProjects.length === 0) {
    return (
      <div style={{
        width: 240, 
        height: 52, 
        display: 'flex', 
        alignItems: 'center', 
        justifyContent: 'center',
        borderRadius: 8, 
        background: 'rgba(255, 255, 255, 0.1)', 
        color: 'rgba(255, 255, 255, 0.7)', 
        fontSize: 13,
        marginRight: 16,
        transition: 'all 0.3s ease', /* 添加过渡动画 */
        cursor: 'pointer' /* 鼠标指针变为手型 */
      }}
      onMouseEnter={(e) => {
        e.currentTarget.style.transform = 'translateY(-2px)';
        e.currentTarget.style.boxShadow = '0 6px 20px rgba(0, 0, 0, 0.25)';
      }}
      onMouseLeave={(e) => {
        e.currentTarget.style.transform = 'translateY(0)';
        e.currentTarget.style.boxShadow = '0 2px 8px rgba(0, 0, 0, 0.1)';
      }}>
        暂无运行项目
      </div>
    );
  }

  return (
    <div style={{ 
      width: 240, 
      height: 52, 
      position: 'relative', 
      marginRight: 16,
      borderRadius: 8,
      overflow: 'hidden',
      transition: 'all 0.3s ease', /* 添加过渡动画 */
      cursor: 'pointer' /* 鼠标指针变为手型 */
    }}
    onMouseEnter={(e) => {
      e.currentTarget.style.transform = 'translateY(-2px)';
      e.currentTarget.style.boxShadow = '0 6px 20px rgba(0, 0, 0, 0.25)';
    }}
    onMouseLeave={(e) => {
      e.currentTarget.style.transform = 'translateY(0)';
      e.currentTarget.style.boxShadow = '0 2px 8px rgba(0, 0, 0, 0.1)';
    }}>
      {runningProjects.map((project, idx) => (
        <div
          key={project.storageName}
          style={{
            position: 'absolute',
            top: 0,
            left: 0,
            width: '100%',
            height: 52,
            transition: 'opacity 0.5s',
            opacity: idx === current ? 1 : 0,
            pointerEvents: idx === current ? 'auto' : 'none',
            zIndex: idx === current ? 2 : 1,
          }}
        >
                     <div
             style={{
               width: '100%',
               height: 52,
               borderRadius: 8,
               position: 'relative',
               overflow: 'hidden',
               display: 'flex',
               flexDirection: 'column',
               alignItems: 'center',
               justifyContent: 'center',
               padding: '2px 0px',
             }}
           >
             {/* 背景层 */}
             <div
               style={{
                 position: 'absolute',
                 inset: 0,
                 backgroundImage: `url(/lunbo/bg${(idx % 14) + 1}.jpg)`,
                 backgroundPosition: 'center',
                 backgroundSize: 'cover',
                 backgroundRepeat: 'no-repeat',
                 zIndex: 1,
                 borderRadius: 8,
               }}
             />
             {/* 遮罩层 */}
             <div
               style={{
                 position: 'absolute',
                 inset: 0,
                 background: 'rgba(0,0,0,0.4)',
                 zIndex: 2,
                 pointerEvents: 'none',
                 borderRadius: 8,
               }}
             />
                         {/* 项目名称 */}
             <div style={{
               position: 'relative',
               zIndex: 3,
               fontSize: 13,
               color: '#fff',
               textShadow: '0 2px 4px rgba(0, 0, 0, 0.8)',
               fontWeight: 700,
               whiteSpace: 'nowrap',
               overflow: 'hidden',
               textOverflow: 'ellipsis',
               width: 'calc(100% - 24px)',
               letterSpacing: 0.3,
               marginBottom: 0,
               textAlign: 'left',
               lineHeight: 1.2,
               height: 24,
               display: 'flex',
               alignItems: 'bottom',
               paddingLeft: 12,
               paddingRight: 12,
             }}>
               {project.name}
             </div>
             
             {/* 进度信息 */}
             <div style={{
               position: 'relative',
               zIndex: 3,
               display: 'flex',
               alignItems: 'center',
               gap: 8,
               width: 'calc(100% - 24px)',
               justifyContent: 'flex-start',
               height: 14,
               paddingLeft: 12,
               paddingRight: 12,
             }}>
               <div style={{
                 width: 140,
                 height: 3,
                 background: 'rgba(255, 255, 255, 0.4)',
                 borderRadius: 2,
                 position: 'relative',
                 flex: 1,
                 maxWidth: 200,
               }}>
                 <div style={{
                   position: 'absolute',
                   left: 0,
                   top: 0,
                   height: 3,
                   width: `${project.progress || 0}%`,
                   background: '#fff',
                   borderRadius: 2,
                   boxShadow: '0 0 6px rgba(255, 255, 255, 0.8)',
                   transition: 'width 0.4s',
                 }} />
               </div>
               <span style={{
                 fontSize: 10,
                 fontWeight: 700,
                 textAlign: 'right',
                 color: '#fff',
                 textShadow: '0 2px 4px rgba(0, 0, 0, 0.8)',
                 minWidth: 25,
                 flexShrink: 0,
               }}>
                 <CountUp end={project.progress || 0} duration={1} suffix="%" />
               </span>
             </div>
          </div>
        </div>
      ))}
    </div>
  );
};

export default CompactProgressDisplay; 