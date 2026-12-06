/*
Copyright (c) 2025 yanguangshun. All rights reserved.

本文件为帮助页面，提供系统功能介绍和使用说明。

作者: yanguangshun
最后修改时间: 2025-01-13
*/
import React from 'react';
import { Card, Row, Col, Typography, Alert } from 'antd';
import { BookOutlined, QuestionCircleOutlined, InfoCircleOutlined } from '@ant-design/icons';
import styled from 'styled-components';
import { PageBg, WorkflowContainer, TitleBar, TextContent } from '../styles/globalStyles';
import PageHeader from '../components/PageHeader';

const { Title, Text } = Typography;

const StyledPageBg = styled.div`
  ${PageBg}
  background: transparent;
  padding: 12px;
  display: flex;
  justify-content: center;
  align-items: flex-start;
`;

const StyledWorkflowContainer = styled.div`
  ${WorkflowContainer}
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(10px);
  border: 1px solid rgba(255, 255, 255, 0.3);
  margin: 0 auto;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.15);
  max-width: 1280px;
  width: 100%;
`;

const StyledTitleBar = styled.div`
  ${TitleBar}
  color: #1976d2;
`;

const StyledTextContent = styled.div`
  ${TextContent}
  color: #444;
`;

const HelpCard = styled(Card)`
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(25, 118, 210, 0.08);
  margin-bottom: 16px;
  border: none;
  
  .ant-card-body {
    padding: 16px;
  }
`;

const FeatureList = styled.ul`
  list-style: none;
  padding: 0;
  margin: 8px 0;
  
  li {
    padding: 6px 0;
    border-bottom: 1px solid #f5f5f5;
    display: flex;
    align-items: center;
    font-size: 14px;
    line-height: 1.5;
    
    &:last-child {
      border-bottom: none;
    }
    
    &:before {
      content: "✓";
      color: #52c41a;
      font-weight: bold;
      margin-right: 8px;
      font-size: 14px;
      flex-shrink: 0;
    }
  }
`;

const StepList = styled.ol`
  padding-left: 20px;
  margin: 8px 0;
  
  li {
    margin-bottom: 8px;
    line-height: 1.5;
    font-size: 14px;
  }
`;

const HelpPage = () => {
  return (
    <StyledPageBg>
      <PageHeader 
        icon={BookOutlined}
        title="系统帮助与使用指南"
        description="GraphMind 是一款基于关系图谱加大模型AI技术的智能知识图谱分析系统，提供文档分析、实体抽取、社区发现、关系图谱可视化等核心功能。"
      />
      
      <StyledWorkflowContainer>
        {/* 移除了原来的标题区域 */}

        <HelpCard>
          <Title level={3} style={{ color: '#1976d2', marginBottom: 12, fontSize: '16px' }}>
            <InfoCircleOutlined style={{ marginRight: 8 }} />
            主要功能
          </Title>
          <StepList>
            <li>
              <Text strong>文档上传与多格式数据导入</Text>
              <br />
              <Text type="secondary">支持txt、docx、pdf、md、csv、json等主流文档格式，提供单文件或批量导入功能，智能识别文件编码和结构。</Text>
            </li>
            <li>
              <Text strong>智能文本分割与预处理</Text>
              <br />
              <Text type="secondary">自动文本切分、去重、格式标准化处理，支持自定义分割大小和重叠策略，确保语义连贯性和分析精度。</Text>
            </li>
            <li>
              <Text strong>实体抽取与关系识别</Text>
              <br />
              <Text type="secondary">基于大模型LLM智能识别文本中的人物、地点、组织、概念等实体，并分析它们之间的复杂关系网络。</Text>
            </li>
            <li>
              <Text strong>分层社区检测与分析</Text>
              <br />
              <Text type="secondary">使用先进的图算法发现实体群组，构建层次化社区结构，揭示隐藏的组织模式和群体关系。</Text>
            </li>
            <li>
              <Text strong>全局分析报告生成</Text>
              <br />
              <Text type="secondary">自动生成包含统计信息、关键发现、社区摘要的综合分析报告，提供全面的数据洞察和可视化图表。</Text>
            </li>
            <li>
              <Text strong>交互式关系图谱可视化</Text>
              <br />
              <Text type="secondary">动态网络图展示实体关系，支持节点拖拽、视图缩放、关系筛选，可调整布局参数和显示效果。</Text>
            </li>
            <li>
              <Text strong>实体筛选与详情查看</Text>
              <br />
              <Text type="secondary">按类型筛选实体列表，查看详细属性和关系网络信息，支持快速定位和深度分析特定实体。</Text>
            </li>
            <li>
              <Text strong>多种格式结果导出</Text>
              <br />
              <Text type="secondary">支持PDF分析报告、GraphML图谱文件、PNG关系图像等多种格式导出，便于后续研究和展示应用。</Text>
            </li>
          </StepList>
        </HelpCard>

        <HelpCard>
          <Title level={3} style={{ color: '#52c41a', marginBottom: 12, fontSize: '16px' }}>
            <QuestionCircleOutlined style={{ marginRight: 8 }} />
            使用场景
          </Title>
          <StepList>
            <li>
              <Text strong>学术研究文献分析</Text>
              <br />
              <Text type="secondary">分析论文集合，发现研究主题、作者关系、引用网络，挖掘学术合作模式和研究趋势。</Text>
            </li>
            <li>
              <Text strong>企业内部文档挖掘</Text>
              <br />
              <Text type="secondary">构建企业知识图谱，梳理部门协作关系，发现隐藏的业务流程和知识结构，提升组织效率。</Text>
            </li>
            <li>
              <Text strong>法律条文关系分析</Text>
              <br />
              <Text type="secondary">识别法条间的引用关系，构建法律体系结构图，辅助法律研究和案例分析，提升司法效率。</Text>
            </li>
            <li>
              <Text strong>新闻文本情报分析</Text>
              <br />
              <Text type="secondary">从新闻报道中提取关键人物、事件、组织关系，追踪热点事件发展脉络，辅助舆情监控。</Text>
            </li>
            <li>
              <Text strong>技术文档结构化</Text>
              <br />
              <Text type="secondary">分析API文档、技术手册，构建技术知识图谱，提升开发效率和知识管理水平。</Text>
            </li>
            <li>
              <Text strong>社交网络社区发现</Text>
              <br />
              <Text type="secondary">分析用户互动数据，识别兴趣群体，发现意见领袖和传播路径，优化社交网络运营。</Text>
            </li>
            <li>
              <Text strong>公共安全领域分析</Text>
              <br />
              <Text type="secondary">案件卷宗智能整理、对话聊天记录深度挖掘、涉外合同风险识别，替代人力分析海量安全数据，辅助国安情报研判和案件侦破。</Text>
            </li>
            <li>
              <Text strong>企业网络舆情监控</Text>
              <br />
              <Text type="secondary">客户评价VOC分析、网络舆情监测、品牌声誉管理，挖掘客户群体关注焦点，为营销策略和产品优化提供数据支撑。</Text>
            </li>
          </StepList>
        </HelpCard>

        <HelpCard>
          <Title level={3} style={{ color: '#fa8c16', marginBottom: 12, fontSize: '16px' }}>
            快速开始指南
          </Title>
          <StepList>
            <li>
              <Text strong>基本信息配置</Text>
              <br />
              <Text type="secondary">创建新项目时填写清晰的项目名称和描述信息。点击上传区域选择文档文件，系统支持txt、docx、pdf、md、csv、json等格式。建议单个文件不超过50MB，可以同时上传多个相关文档以获得更全面的分析结果。上传成功后会显示文件列表和基本信息。</Text>
            </li>
            <li>
              <Text strong>框架参数设置</Text>
              <br />
              <Text type="secondary">设置文本分割策略：分割大小建议800-1200字符，重叠长度设为分割大小的10-20%以保持上下文连贯性。可选择进行提示调优，这会花费较长时间但能显著提升实体识别准确性。根据文档类型调整参数：技术文档可用较大分割，对话文本适合较小分割。</Text>
            </li>
            <li>
              <Text strong>分析参数配置</Text>
              <br />
              <Text type="secondary">选择索引类型：标准索引适合一般文档，高精度索引适合专业领域文档但耗时更长。设置实体抽取策略和社区检测算法参数。实体类型可自定义，社区分辨率影响群组粒度：值越小群组越多越细致，值越大群组越少越宏观。根据分析目标调整这些参数。</Text>
            </li>
            <li>
              <Text strong>执行分析流程</Text>
              <br />
              <Text type="secondary">点击开始分析后，系统将依次执行：文档解析和文本预处理、实体抽取和关系识别、图谱构建和社区检测、报告生成等步骤。整个过程可能需要几分钟到几十分钟，具体时间取决于文档大小和复杂度。可在进度页面实时查看当前执行状态和进度百分比。</Text>
            </li>
            <li>
              <Text strong>查看分析结果</Text>
              <br />
              <Text type="secondary">分析完成后进入结果页面。全局报告提供数据概览和关键发现；社区报告展示发现的群组结构，可查看每个社区的详细信息和成员列表；实体报告列出所有识别的实体，支持按类型筛选；关系图谱提供交互式网络可视化，可拖拽节点、调整布局参数、筛选显示内容。</Text>
            </li>
            <li>
              <Text strong>结果导出与应用</Text>
              <br />
              <Text type="secondary">根据需要导出不同格式的结果：PDF格式的分析报告便于分享和存档；GraphML格式的图谱数据可导入其他分析工具；PNG格式的网络图像可用于演示文稿；社区结构树图像展示层次关系。导出的文件保存在下载文件夹中，可用于后续研究、报告撰写或进一步的数据分析工作。</Text>
            </li>
          </StepList>
        </HelpCard>

        <HelpCard>
          <Title level={3} style={{ color: '#722ed1', marginBottom: 12, fontSize: '16px' }}>
            数据格式支持
          </Title>
          <Row gutter={[16, 16]}>
            <Col xs={24} sm={12}>
              <Card size="small" style={{ border: '1px solid #d9d9d9', padding: '8px' }}>
                <Title level={5} style={{ marginBottom: '4px', fontSize: '14px' }}>纯文本文件</Title>
                <Text type="secondary" style={{ fontSize: '13px' }}>支持 .txt 格式，UTF-8编码，适合处理简单文本内容、日志文件、代码文件等</Text>
              </Card>
            </Col>
            <Col xs={24} sm={12}>
              <Card size="small" style={{ border: '1px solid #d9d9d9', padding: '8px' }}>
                <Title level={5} style={{ marginBottom: '4px', fontSize: '14px' }}>Word文档</Title>
                <Text type="secondary" style={{ fontSize: '13px' }}>支持 .docx 格式，自动提取正文内容，保留段落结构，适合分析报告、合同、论文等</Text>
              </Card>
            </Col>
            <Col xs={24} sm={12}>
              <Card size="small" style={{ border: '1px solid #d9d9d9', padding: '8px' }}>
                <Title level={5} style={{ marginBottom: '4px', fontSize: '14px' }}>PDF文档</Title>
                <Text type="secondary" style={{ fontSize: '13px' }}>支持 .pdf 格式，智能文本提取，处理扫描版和文字版PDF，适合学术论文、技术手册等</Text>
              </Card>
            </Col>
            <Col xs={24} sm={12}>
              <Card size="small" style={{ border: '1px solid #d9d9d9', padding: '8px' }}>
                <Title level={5} style={{ marginBottom: '4px', fontSize: '14px' }}>Markdown</Title>
                <Text type="secondary" style={{ fontSize: '13px' }}>支持 .md 格式，保留标题层级和链接结构，适合技术文档、README、博客文章等</Text>
              </Card>
            </Col>
            <Col xs={24} sm={12}>
              <Card size="small" style={{ border: '1px solid #d9d9d9', padding: '8px' }}>
                <Title level={5} style={{ marginBottom: '4px', fontSize: '14px' }}>CSV表格数据</Title>
                <Text type="secondary" style={{ fontSize: '13px' }}>支持 .csv 格式，自动解析表格结构，适合处理结构化数据、统计报表、客户列表等</Text>
              </Card>
            </Col>
            <Col xs={24} sm={12}>
              <Card size="small" style={{ border: '1px solid #d9d9d9', padding: '8px' }}>
                <Title level={5} style={{ marginBottom: '4px', fontSize: '14px' }}>JSON数据</Title>
                <Text type="secondary" style={{ fontSize: '13px' }}>支持 .json 格式，解析层次化数据结构，适合API响应数据、配置文件、日志记录等</Text>
              </Card>
            </Col>
          </Row>
        </HelpCard>

        <HelpCard>
          <Title level={3} style={{ color: '#eb2f96', marginBottom: 12, fontSize: '16px' }}>
            分析结果详解
          </Title>
          <Row gutter={[16, 16]}>
            <Col xs={24} lg={8}>
              <Card size="small" style={{ height: '100%', border: '1px solid #f0f0f0', padding: '8px' }}>
                <div style={{ textAlign: 'center', marginBottom: '8px' }}>
                  <div style={{ 
                    width: '100%', 
                    height: '120px', 
                    backgroundColor: '#f8f9fa', 
                    border: '2px dashed #d1ecf1',
                    borderRadius: '6px',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    color: '#0c63e4',
                    fontSize: '24px'
                  }}>
                    📊
                  </div>
                  <Text type="secondary" style={{ fontSize: '12px', marginTop: '4px', display: 'block' }}>全局分析报告示例</Text>
                </div>
                <Title level={5} style={{ color: '#1976d2', marginBottom: '6px', fontSize: '14px' }}>全局报告</Title>
                <Text type="secondary" style={{ fontSize: '13px', lineHeight: '1.4' }}>
                  完整的HTML格式分析报告，包含数据统计（文档数量、实体总数、关系总数）、关键发现摘要、社区结构概览、实体分布图表等。报告内容丰富详实，支持在线浏览和打印，是分析结果的核心展示。
                </Text>
              </Card>
            </Col>
            <Col xs={24} lg={8}>
              <Card size="small" style={{ height: '100%', border: '1px solid #f0f0f0', padding: '8px' }}>
                <div style={{ textAlign: 'center', marginBottom: '8px' }}>
                  <div style={{ 
                    width: '100%', 
                    height: '120px', 
                    backgroundColor: '#f6ffed', 
                    border: '2px dashed #b7eb8f',
                    borderRadius: '6px',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    color: '#389e0d',
                    fontSize: '24px'
                  }}>
                    🌳
                  </div>
                  <Text type="secondary" style={{ fontSize: '12px', marginTop: '4px', display: 'block' }}>社区结构树示例</Text>
                </div>
                <Title level={5} style={{ color: '#52c41a', marginBottom: '6px', fontSize: '14px' }}>社区报告</Title>
                <Text type="secondary" style={{ fontSize: '13px', lineHeight: '1.4' }}>
                  分层展示发现的社区群组，每个社区包含成员列表、关键实体、内部关系密度等信息。提供社区层次结构树状图可视化，支持社区详情页面查看和PDF格式导出，便于深入了解群组结构和成员关系。
                </Text>
              </Card>
            </Col>
            <Col xs={24} lg={8}>
              <Card size="small" style={{ height: '100%', border: '1px solid #f0f0f0', padding: '8px' }}>
                <div style={{ textAlign: 'center', marginBottom: '8px' }}>
                  <div style={{ 
                    width: '100%', 
                    height: '120px', 
                    backgroundColor: '#fff7e6', 
                    border: '2px dashed #ffd591',
                    borderRadius: '6px',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    color: '#d46b08',
                    fontSize: '24px'
                  }}>
                    🏷️
                  </div>
                  <Text type="secondary" style={{ fontSize: '12px', marginTop: '4px', display: 'block' }}>实体列表展示示例</Text>
                </div>
                <Title level={5} style={{ color: '#fa8c16', marginBottom: '6px', fontSize: '14px' }}>实体报告</Title>
                <Text type="secondary" style={{ fontSize: '13px', lineHeight: '1.4' }}>
                  完整的实体列表展示，支持按类型（人物、地点、组织等）筛选查看。点击实体可查看详细信息，包括属性描述、关联关系、所属社区等。提供分页浏览和批量操作，方便管理大量实体数据。
                </Text>
              </Card>
            </Col>
            <Col xs={24}>
              <Card size="small" style={{ border: '1px solid #f0f0f0', padding: '8px' }}>
                <div style={{ textAlign: 'center', marginBottom: '8px' }}>
                  <div style={{ 
                    width: '100%', 
                    height: '120px', 
                    backgroundColor: '#f9f0ff', 
                    border: '2px dashed #d3adf7',
                    borderRadius: '6px',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    color: '#531dab',
                    fontSize: '24px'
                  }}>
                    🕸️
                  </div>
                  <Text type="secondary" style={{ fontSize: '12px', marginTop: '4px', display: 'block' }}>交互式关系图谱示例</Text>
                </div>
                <Title level={5} style={{ color: '#722ed1', marginBottom: '6px', fontSize: '14px' }}>关系图谱</Title>
                <Text type="secondary" style={{ fontSize: '13px', lineHeight: '1.4' }}>
                  交互式网络图谱展示所有实体和关系。支持鼠标拖拽移动节点、滚轮缩放视图、双击节点查看详情。可调整布局参数：迭代次数控制布局精度、缩放比例调整显示大小、权重阈值过滤弱关系。支持导出GraphML格式供专业图分析软件使用，也可导出PNG图像用于展示。
                </Text>
              </Card>
            </Col>
          </Row>
        </HelpCard>

        <Alert
          message="技术支持"
          description="如果您在使用过程中遇到问题，请联系系统管理员或查看详细的技术文档。系统基于关系图谱加大模型AI技术构建，支持复杂文本的深度分析和知识发现。"
          type="info"
          showIcon
          style={{ marginTop: 16, fontSize: '14px' }}
        />
      </StyledWorkflowContainer>
    </StyledPageBg>
  );
};

export default HelpPage; 