/*
Copyright (c) 2025 yanguangshun. All rights reserved.

增强版进度显示组件，集成精准进度管理和验证逻辑.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-17
*/

import React, { useState, useEffect, useRef } from 'react';
import CountUp from 'react-countup';

// ✅ 进度验证器 - 防止回退和异常值
const validateProgress = (projectId, newProgress, previousProgress) => {
  // 规则1: 进度不能回退 (除非是新开始的项目)
  if (newProgress < previousProgress && previousProgress > 5) {
    console.warn(`进度回退检测: ${projectId} ${previousProgress}% → ${newProgress}%`);
    return previousProgress; // 保持之前的进度
  }
  
  // 规则2: 进度不能超过100%
  if (newProgress > 100) {
    return 100;
  }
  
  // 规则3: 单次跳跃不能超过20% (除非是完成状态)
  const jump = newProgress - previousProgress;
  if (jump > 20 && newProgress < 100) {
    console.warn(`进度跳跃过大: ${projectId} +${jump}%`);
    return previousProgress + Math.min(jump, 20); // 限制跳跃幅度
  }
  
  return newProgress;
};

const EnhancedProgressDisplay = ({ runningProjects }) => {
  const [current, setCurrent] = useState(0);
  const [validatedProjects, setValidatedProjects] = useState([]);
  const previousProgress = useRef({});
  const timerRef = useRef();
  
  // ✅ 进度验证和平滑处理
  useEffect(() => {
    if (!runningProjects || runningProjects.length === 0) {
      setValidatedProjects([]);
      return;
    }
    
    const validated = runningProjects.map(project => {
      const projectId = project.name || project.id;
      const currentProgress = project.progress || 0;
      const prevProgress = previousProgress.current[projectId] || 0;
      
      // 验证进度
      const validProgress = validateProgress(projectId, currentProgress, prevProgress);
      
      // 更新记录
      previousProgress.current[projectId] = validProgress;
      
      // 计算平滑过渡时间
      const progressDiff = Math.abs(validProgress - prevProgress);
      const transitionDuration = progressDiff < 5 ? 1 : Math.min(progressDiff / 10, 3);
      
      return {
        ...project,
        progress: validProgress,
        transitionDuration: transitionDuration,
        // 解析详细进度信息
        workflow: project.workflow || null,
        subModule: project.sub_module || null,
        llmCalls: project.llm_calls || null
      };
    });
    
    setValidatedProjects(validated);
  }, [runningProjects]);

  // 预加载轮播背景图片
  useEffect(() => {
    for (let i = 1; i <= 14; i++) {
      const img = new window.Image();
      img.src = `/lunbo/bg${i}.jpg`;
    }
  }, []);

  useEffect(() => {
    if (validatedProjects.length <= 1) return;
    timerRef.current = setInterval(() => {
      setCurrent(prev => (prev + 1) % validatedProjects.length);
    }, 4000);
    return () => clearInterval(timerRef.current);
  }, [validatedProjects.length]);

  if (validatedProjects.length === 0) {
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
        transition: 'all 0.3s ease',
        cursor: 'pointer'
      }}
      onMouseEnter={(e) => {
        e.currentTarget.style.transform = 'translateY(-2px)';
        e.currentTarget.style.boxShadow = '0 6px 20px rgba(0, 0, 0, 0.25)';
      }}
      onMouseLeave={(e) => {
        e.currentTarget.style.transform = 'translateY(0)';
        e.currentTarget.style.boxShadow = 'none';
      }}
      >
        💭 暂无运行项目
      </div>
    );
  }

  const project = validatedProjects[current];

  return (
    <div style={{
      position: 'relative',
      width: 240,
      height: 52,
      borderRadius: 8,
      overflow: 'hidden',
      marginRight: 16,
      cursor: 'pointer',
      transition: 'all 0.3s ease'
    }}
    onMouseEnter={(e) => {
      e.currentTarget.style.transform = 'translateY(-2px)';
      e.currentTarget.style.boxShadow = '0 6px 20px rgba(0, 0, 0, 0.25)';
    }}
    onMouseLeave={(e) => {
      e.currentTarget.style.transform = 'translateY(0)';
      e.currentTarget.style.boxShadow = 'none';
    }}
    >
      {/* 轮播背景 */}
      <div style={{
        position: 'absolute',
        top: 0,
        left: 0,
        width: '100%',
        height: '100%',
        backgroundImage: `url(/lunbo/bg${(current % 14) + 1}.jpg)`,
        backgroundSize: 'cover',
        backgroundPosition: 'center',
        filter: 'blur(1px)',
        opacity: 0.6,
        transition: 'all 0.5s ease'
      }} />
      
      {/* 渐变遮罩 */}
      <div style={{
        position: 'absolute',
        top: 0,
        left: 0,
        width: '100%',
        height: '100%',
        background: 'linear-gradient(135deg, rgba(0,0,0,0.3) 0%, rgba(0,0,0,0.1) 100%)'
      }} />
      
      {/* 内容区域 */}
      <div style={{
        position: 'relative',
        zIndex: 2,
        padding: '8px 12px',
        height: '100%',
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'center',
        color: '#fff'
      }}>
        {/* 项目名称和进度 */}
        <div style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          marginBottom: 4
        }}>
          <div style={{
            fontSize: 14,
            fontWeight: 600,
            textShadow: '1px 1px 2px rgba(0,0,0,0.5)',
            maxWidth: 140,
            overflow: 'hidden',
            textOverflow: 'ellipsis',
            whiteSpace: 'nowrap'
          }}>
            {project.name}
          </div>
          <div style={{
            fontSize: 16,
            fontWeight: 700,
            textShadow: '1px 1px 2px rgba(0,0,0,0.5)'
          }}>
            <CountUp 
              end={project.progress || 0} 
              duration={project.transitionDuration || 1}
              suffix="%" 
              preserveValue={true}
              useEasing={true}
            />
          </div>
        </div>
        
        {/* 详细进度信息 */}
        <div style={{
          fontSize: 11,
          color: 'rgba(255, 255, 255, 0.8)',
          textShadow: '1px 1px 2px rgba(0,0,0,0.5)',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center'
        }}>
          <div style={{
            maxWidth: 140,
            overflow: 'hidden',
            textOverflow: 'ellipsis',
            whiteSpace: 'nowrap'
          }}>
            {project.workflow && project.subModule ? 
              `${project.workflow} - ${project.subModule}` : 
              project.message || '执行中...'}
          </div>
          {project.llmCalls && (
            <div style={{
              fontSize: 10,
              color: 'rgba(255, 255, 255, 0.6)'
            }}>
              {project.llmCalls}
            </div>
          )}
        </div>
      </div>
      
      {/* 进度条 */}
      <div style={{
        position: 'absolute',
        bottom: 0,
        left: 0,
        width: '100%',
        height: 2,
        background: 'rgba(255, 255, 255, 0.2)',
        zIndex: 3
      }}>
        <div style={{
          width: `${project.progress || 0}%`,
          height: '100%',
          background: 'linear-gradient(90deg, #4CAF50 0%, #8BC34A 100%)',
          transition: `width ${project.transitionDuration || 1}s ease-out`,
          boxShadow: '0 0 8px rgba(76, 175, 80, 0.6)'
        }} />
      </div>
      
      {/* 项目计数指示器 */}
      {validatedProjects.length > 1 && (
        <div style={{
          position: 'absolute',
          top: 4,
          right: 4,
          fontSize: 10,
          color: 'rgba(255, 255, 255, 0.6)',
          textShadow: '1px 1px 2px rgba(0,0,0,0.5)',
          zIndex: 4
        }}>
          {current + 1}/{validatedProjects.length}
        </div>
      )}
    </div>
  );
};

export default EnhancedProgressDisplay;
