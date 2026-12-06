/*
Copyright (c) 2025 yanguangshun. All rights reserved.

本组件为增强版ReactMarkdown，支持数据引用悬浮层功能。

作者: yanguangshun AI助手: 柳诗言
最后修改时间: 2025-09-07
*/

import React, { useMemo, useCallback } from 'react';
import ReactMarkdown from 'react-markdown';
import rehypeRaw from 'rehype-raw';
import DataReferenceTooltip from './DataReferenceTooltip';

const EnhancedReactMarkdown = ({ children, projectName, ...props }) => {
  // 稳定的文本处理函数
  const processTextWithDataReferences = useCallback((text) => {
    if (typeof text !== 'string') {
      return text;
    }

    // 预处理：过滤掉Markdown粗体标记 ** 避免干扰数据引用识别
    const cleanText = text.replace(/\*\*/g, '');

    // 支持多种格式的数据引用正则表达式 - 支持各种数据源类型，兼容方括号内空格
    const dataRefRegex = /\[\s*(?:数据|Data)\s*:\s*([^[\]]*)\]/g;
    
    // 检查是否包含数据引用 - 使用非全局正则避免lastIndex状态问题
    const testRegex = /\[\s*(?:数据|Data)\s*:\s*([^[\]]*)\]/;  // 注意：没有g标志
    if (!testRegex.test(cleanText) || !(
      /(?:Entities?|实\s*体|Sources?|来\s*源|Reports?|报\s*告|Relationships?|关\s*系|Documents?|文\s*档|Community|社\s*区)\s*\(\s*[^)]*\s*\)/i.test(cleanText)
    )) {
      return cleanText; // 返回清理后的文本（已过滤**），即使没有数据引用也要过滤**符号
    }

    const parts = [];
    let lastIndex = 0;
    let match;
    
    // 重置正则表达式的lastIndex
    dataRefRegex.lastIndex = 0;

    while ((match = dataRefRegex.exec(cleanText)) !== null) {
      // 添加匹配前的文本 - 从清理后的文本获取
      if (match.index > lastIndex) {
        parts.push(cleanText.slice(lastIndex, match.index));
      }
      
      // 添加数据引用组件 - 使用稳定的key避免组件重建
      parts.push(
        <DataReferenceTooltip 
          key={`data-ref-${match.index}-${match[0]}`} 
          projectName={projectName}
        >
          {match[0]}
        </DataReferenceTooltip>
      );
      
      lastIndex = match.index + match[0].length;
    }
    
    // 添加剩余的文本 - 从清理后的文本获取
    if (lastIndex < cleanText.length) {
      parts.push(cleanText.slice(lastIndex));
    }
    
    return parts.length > 1 ? <>{parts}</> : parts[0] || cleanText; // 返回清理后的文本
  }, [projectName]);

  // 处理子元素中的数据引用
  const processChildrenWithDataReferences = useCallback((children) => {
    if (typeof children === 'string') {
      return processTextWithDataReferences(children);
    }
    
    if (Array.isArray(children)) {
      return children.map((child, index) => {
        if (typeof child === 'string') {
          return <span key={index}>{processTextWithDataReferences(child)}</span>;
        }
        return child;
      });
    }
    
    return children;
  }, [processTextWithDataReferences]);

  // 自定义组件渲染器 - 使用稳定的依赖项
  const components = useMemo(() => ({
    // 处理文本节点
    text: ({ children: textChildren }) => processTextWithDataReferences(textChildren),
    // 处理段落节点
    p: ({ children: pChildren }) => <p>{processChildrenWithDataReferences(pChildren)}</p>,
    // 处理其他可能包含文本的节点
    span: ({ children: spanChildren }) => <span>{processChildrenWithDataReferences(spanChildren)}</span>
  }), [processTextWithDataReferences, processChildrenWithDataReferences]);

  return (
    <ReactMarkdown 
      components={components}
      rehypePlugins={[rehypeRaw]}
      {...props}
    >
      {children}
    </ReactMarkdown>
  );
};

export default EnhancedReactMarkdown;