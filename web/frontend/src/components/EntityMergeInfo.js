/*
Copyright (c) 2025 yanguangshun. All rights reserved.

本组件用于显示实体合并信息的卡片，展示实体的合并状态、合并原因等详细信息.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-11
*/

import React, { useState, useEffect } from 'react';
import { Card, Tag, Space, Tooltip, Typography, Badge, Alert } from 'antd';
import { 
  MergeOutlined, 
  InfoCircleOutlined, 
  CheckCircleOutlined, 
  StarOutlined,
  UserOutlined,
  TeamOutlined 
} from '@ant-design/icons';
import styled from 'styled-components';
import axios from '../utils/request';

const { Text, Paragraph } = Typography;

const MergeCard = styled(Card)`
  background: linear-gradient(135deg, #52c41a 0%, #73d13d 100%);
  border: none;
  border-radius: 12px;
  margin-bottom: 16px;
  box-shadow: 0 4px 12px rgba(82, 196, 26, 0.15);
  
  .ant-card-head {
    border-bottom: 1px solid rgba(255, 255, 255, 0.2);
    background: rgba(255, 255, 255, 0.1);
    border-radius: 12px 12px 0 0;
  }
  
  .ant-card-head-title {
    color: white;
    font-weight: 600;
    font-size: 14px;
  }
  
  .ant-card-body {
    background: rgba(255, 255, 255, 0.95);
    color: #333;
    border-radius: 0 0 12px 12px;
    padding: 16px;
  }
`;

const MergeTypeTag = styled(Tag)`
  font-weight: 600;
  border-radius: 6px;
  padding: 2px 8px;
  font-size: 12px;
`;

const EntityTag = styled(Tag)`
  margin: 2px;
  border-radius: 4px;
  font-size: 11px;
  cursor: pointer;
  transition: all 0.3s;
  
  &:hover {
    transform: translateY(-1px);
    box-shadow: 0 2px 6px rgba(0,0,0,0.1);
  }
`;

const ConfidenceTag = styled(Tag)`
  border-radius: 4px;
  font-weight: 600;
  font-size: 11px;
`;

const getConfidenceColor = (confidence) => {
  switch(confidence) {
    case '高': return 'green';
    case '中': return 'orange';
    case '低': return 'red';
    default: return 'default';
  }
};

const getMergeTypeColor = (mergeType) => {
  switch(mergeType) {
    case 'primary': return 'gold';
    case 'merged': return 'blue';
    default: return 'default';
  }
};

const getMergeTypeText = (mergeType) => {
  switch(mergeType) {
    case 'primary': return '主实体';
    case 'merged': return '已合并';
    default: return '未知';
  }
};

const getMergeTypeIcon = (mergeType) => {
  switch(mergeType) {
    case 'primary': return <StarOutlined />;
    case 'merged': return <MergeOutlined />;
    default: return <InfoCircleOutlined />;
  }
};

const EntityMergeInfo = ({ projectName, entityTitle, visible }) => {
  const [mergeInfo, setMergeInfo] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (visible && projectName && entityTitle) {
      fetchMergeInfo();
    }
  }, [projectName, entityTitle, visible]);

  const fetchMergeInfo = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const response = await axios.get('/projects/entity-merge-info', {
        params: {
          projectName,
          entityTitle
        }
      });

      if (response.data.success) {
        setMergeInfo(response.data.data);
      } else {
        setError(response.data.msg || '获取合并信息失败');
      }
    } catch (err) {
      setError(err.message || '获取合并信息失败');
    } finally {
      setLoading(false);
    }
  };

  // 如果没有合并信息或不可见，不渲染
  if (!visible || !mergeInfo || !mergeInfo.is_merged) {
    return null;
  }

  // 如果出错，显示错误提示
  if (error) {
    return (
      <Alert
        message="获取合并信息失败"
        description={error}
        type="warning"
        showIcon
        style={{ marginBottom: 16 }}
      />
    );
  }

  return (
    <MergeCard
      size="small"
      loading={loading}
      title={
        <Space>
          <MergeOutlined />
          实体合并信息
          <Badge 
            count={mergeInfo.merged_entities?.length || 0} 
            style={{ backgroundColor: '#52c41a' }} 
          />
        </Space>
      }
    >
      <Space direction="vertical" style={{ width: '100%' }} size="middle">
        {/* 合并状态 */}
        <div>
          <Space>
            <Text strong>合并状态:</Text>
            <MergeTypeTag 
              color={getMergeTypeColor(mergeInfo.merge_type)} 
              icon={getMergeTypeIcon(mergeInfo.merge_type)}
            >
              {getMergeTypeText(mergeInfo.merge_type)}
            </MergeTypeTag>
            {mergeInfo.entity_type && (
              <Tag color="blue" icon={<UserOutlined />}>
                {mergeInfo.entity_type}
              </Tag>
            )}
          </Space>
        </div>

        {/* 主实体信息 */}
        {mergeInfo.merge_type === 'merged' && mergeInfo.primary_entity && (
          <div>
            <Text strong>主实体: </Text>
            <EntityTag color="gold" icon={<StarOutlined />}>
              {mergeInfo.primary_entity}
            </EntityTag>
          </div>
        )}

        {/* 被合并实体列表 */}
        {mergeInfo.merged_entities && mergeInfo.merged_entities.length > 0 && (
          <div>
            <Space direction="vertical" style={{ width: '100%' }} size="small">
              <Text strong>
                {mergeInfo.merge_type === 'primary' ? '已合并实体:' : '同组实体:'}
                <span style={{ marginLeft: 4, fontSize: '12px', color: '#666' }}>
                  ({mergeInfo.merged_entities.length}个)
                </span>
              </Text>
              <div style={{ maxHeight: '80px', overflowY: 'auto' }}>
                {mergeInfo.merged_entities.map((entity, index) => (
                  <EntityTag 
                    key={index} 
                    color="blue" 
                    icon={<TeamOutlined />}
                    title={`点击查看实体: ${entity}`}
                  >
                    {entity}
                  </EntityTag>
                ))}
              </div>
            </Space>
          </div>
        )}

        {/* 合并详情 - 直接展开显示 */}
        {(mergeInfo.merge_reason || mergeInfo.confidence) && (
          <div>
            <Space style={{ marginBottom: 8 }}>
              <InfoCircleOutlined />
              <Text strong>合并详情</Text>
              {mergeInfo.confidence && (
                <ConfidenceTag color={getConfidenceColor(mergeInfo.confidence)}>
                  置信度: {mergeInfo.confidence}
                </ConfidenceTag>
              )}
            </Space>
            {mergeInfo.merge_reason && (
              <div>
                <Text strong>合并理由:</Text>
                <div 
                  style={{ 
                    marginTop: 8, 
                    marginBottom: 0,
                    fontSize: '12px',
                    color: '#666',
                    background: '#f8f9fa',
                    padding: '12px',
                    borderRadius: '6px',
                    border: '1px solid #e9ecef',
                    maxHeight: '200px',
                    overflowY: 'auto'
                  }}
                >
                  {mergeInfo.merge_reason.split('\n').map((reason, index) => (
                    <div key={index} style={{ marginBottom: index > 0 ? '8px' : '0' }}>
                      {reason}
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* 操作提示 */}
        <div style={{ marginTop: 8 }}>
          <Text 
            type="secondary" 
            style={{ fontSize: '11px', fontStyle: 'italic' }}
          >
            <CheckCircleOutlined style={{ marginRight: 4, color: '#52c41a' }} />
            此实体已通过智能算法进行合并处理
          </Text>
        </div>
      </Space>
    </MergeCard>
  );
};

export default EntityMergeInfo;
