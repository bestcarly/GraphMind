"""
Copyright (c) 2025 yanguangshun AI助手:柳诗言. All rights reserved.

本模块提供初始化命令的默认配置内容模板,包括YAML配置文件和.env环境变量文件的完整模板.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import logging

import azathoth.config.defaults as defs
from azathoth.config.defaults import (
    azathoth_config_defaults,
    language_model_defaults,
    vector_store_defaults,
)

# ============================================================================
# YAML配置文件模板
# ============================================================================
# 此模板包含Azathoth系统的完整默认配置,支持多供应商LLM模型配置
# 特点:
# - 支持4个主流LLM供应商: OpenAI, 阿里通义, Google Gemini, 拓天AI
# - 业务模型与供应商模型分离设计,便于灵活切换
# - 基于实际项目经验优化的性能参数
# - 详细的中文注释说明各配置项用途
INIT_YAML = f"""\
### 此配置文件包含必须设置的核心默认值,以及一些常见的可选设置。

### LLM 设置 ###
## 有许多设置可用于调整 LLM 调用的线程和令牌限制 。

## 供应商模型配置 ##
## 每个供应商可以配置多个模型,通过ENV变量指定具体使用哪个供应商的哪个模型
## 
## 配置说明:
## 1. 这里定义了4个主流供应商的模型配置
## 2. 每个供应商的配置通过对应的ENV变量来填充具体值
## 3. 所有模型都使用OpenAI兼容的API格式
## 4. 可以根据需要添加更多供应商配置
## 5. 性能参数基于实际项目经验优化

models:
  # OpenAI官方模型配置
  # 适用场景: 高精度任务,对准确性要求极高的场景
  # 成本: 较高,但效果最稳定
  openai_chat_model:
    type: {defs.DEFAULT_CHAT_MODEL_TYPE.value}
    api_base: ${{OPENAI_API_BASE}}              # OpenAI官方API端点
    auth_type: {defs.DEFAULT_CHAT_MODEL_AUTH_TYPE.value}
    api_key: ${{OPENAI_API_KEY}}                # OpenAI API密钥
    model: ${{OPENAI_CHAT_MODEL}}               # 模型名称,如gpt-4o-mini
    encoding_model: ${{OPENAI_ENCODING_MODEL}}  # 编码模型,用于token计算
    model_supports_json: true                   # 是否支持JSON格式输出
    response_format:
      type: json_object
    concurrent_requests: ${{OPENAI_CONCURRENT_REQUESTS}}    # 并发请求数,默认30
    async_mode: {language_model_defaults.async_mode.value}      # 异步模式(AsyncIO模式)
    retry_strategy: native                      # 重试策略
    max_retries: {language_model_defaults.max_retries}         # 最大重试次数
    tokens_per_minute: ${{OPENAI_TOKENS_PER_MINUTE}}   # 每分钟token限制,默认200K
    requests_per_minute: ${{OPENAI_REQUESTS_PER_MINUTE}}  # 每分钟请求限制,默认500

  # 阿里通义模型配置（兼容OpenAI）
  # 适用场景: 中文处理优秀,性价比高,适合大部分场景
  # 成本: 中等,中文理解能力强
  # 性能参数: 基于实际项目经验优化,支持高并发处理
  tongyi_chat_model:
    type: {defs.DEFAULT_CHAT_MODEL_TYPE.value}
    api_base: ${{TONGYI_API_BASE}}              # 阿里云API端点
    api_version: ${{TONGYI_API_VERSION}}        # API版本
    auth_type: {defs.DEFAULT_CHAT_MODEL_AUTH_TYPE.value}
    api_key: ${{TONGYI_API_KEY}}                # 阿里云API密钥
    model: ${{TONGYI_CHAT_MODEL}}               # 模型名称,如qwen-max-latest
    deployment_name: ${{TONGYI_CHAT_DEPLOYMENT_NAME}}  # 部署名,通常为空
    encoding_model: ${{TONGYI_ENCODING_MODEL}}  # 编码模型
    model_supports_json: true
    response_format:
      type: json_object
    concurrent_requests: ${{TONGYI_CONCURRENT_REQUESTS}}    # 并发请求数,默认30
    async_mode: {language_model_defaults.async_mode.value}      # 异步模式(AsyncIO模式)
    retry_strategy: native
    max_retries: 5                              # 阿里云稳定性高,可适当增加重试次数
    tokens_per_minute: ${{TONGYI_TOKENS_PER_MINUTE}}   # 每分钟token限制,默认800K (qwen-max-latest实测)
    requests_per_minute: ${{TONGYI_REQUESTS_PER_MINUTE}} # 每分钟请求限制,默认8000

  # Google模型配置（兼容OpenAI）
  # 适用场景: 创意写作,多语言支持,长文本生成
  # 成本: 中等,创意能力强
  # 性能参数: 基于实际项目经验,适合创意写作任务
  google_chat_model:
    type: {defs.DEFAULT_CHAT_MODEL_TYPE.value}
    api_base: ${{GOOGLE_API_BASE}}              # Google API端点
    api_version: ${{GOOGLE_API_VERSION}}        # API版本,可为空
    auth_type: {defs.DEFAULT_CHAT_MODEL_AUTH_TYPE.value}
    api_key: ${{GOOGLE_API_KEY}}                # Google API密钥
    model: ${{GOOGLE_CHAT_MODEL}}               # 模型名称,如gemini-2.5-flash-preview-05-20
    deployment_name: ${{GOOGLE_CHAT_DEPLOYMENT_NAME}}  # 部署名,通常为空
    encoding_model: ${{GOOGLE_ENCODING_MODEL}}  # 编码模型
    model_supports_json: true
    response_format:
      type: json_object
    concurrent_requests: ${{GOOGLE_CONCURRENT_REQUESTS}}    # 并发请求数,默认30
    async_mode: {language_model_defaults.async_mode.value}      # 异步模式(AsyncIO模式)
    retry_strategy: native
    max_retries: 4                              # Google稳定性良好,适中重试次数
    tokens_per_minute: ${{GOOGLE_TOKENS_PER_MINUTE}}   # 每分钟token限制,默认300K (gemini-2.5-flash实测)
    requests_per_minute: ${{GOOGLE_REQUESTS_PER_MINUTE}}  # 每分钟请求限制,默认500

  # 拓天模型配置（兼容OpenAI）
  # 适用场景: 专业领域,特定行业优化
  # 成本: 根据具体模型而定
  tuotian_chat_model:
    type: {defs.DEFAULT_CHAT_MODEL_TYPE.value}
    api_base: ${{TUOTIAN_API_BASE}}             # 拓天API端点
    api_version: ${{TUOTIAN_API_VERSION}}       # API版本,可为空
    auth_type: {defs.DEFAULT_CHAT_MODEL_AUTH_TYPE.value}
    api_key: ${{TUOTIAN_API_KEY}}               # 拓天API密钥
    model: ${{TUOTIAN_CHAT_MODEL}}              # 模型名称
    deployment_name: ${{TUOTIAN_CHAT_DEPLOYMENT_NAME}}  # 部署名,通常为空
    encoding_model: ${{TUOTIAN_ENCODING_MODEL}} # 编码模型
    model_supports_json: true
    response_format:
      type: json_object
    concurrent_requests: ${{TUOTIAN_CONCURRENT_REQUESTS}}  # 并发请求数,默认30
    async_mode: {language_model_defaults.async_mode.value}      # 异步模式(AsyncIO模式)
    retry_strategy: native
    max_retries: {language_model_defaults.max_retries}         # 使用默认重试次数
    tokens_per_minute: ${{TUOTIAN_TOKENS_PER_MINUTE}}     # 每分钟token限制,使用ENV或默认值
    requests_per_minute: ${{TUOTIAN_REQUESTS_PER_MINUTE}} # 每分钟请求限制,使用ENV或默认值

  # 嵌入模型配置
  # 用于文本向量化,通常使用OpenAI或阿里的embedding服务
  # 注意: 嵌入模型建议保持稳定,不要频繁更换
  # 性能参数: 基于阿里云text-embedding-v3实际测试优化
  {defs.DEFAULT_EMBEDDING_MODEL_ID}:
    type: {defs.DEFAULT_EMBEDDING_MODEL_TYPE.value}
    api_base: ${{EMBEDDING_API_BASE}}           # 嵌入模型API端点
    api_version: ${{EMBEDDING_API_VERSION}}     # API版本
    auth_type: {defs.DEFAULT_EMBEDDING_MODEL_AUTH_TYPE.value}
    api_key: ${{EMBEDDING_API_KEY}}             # 嵌入模型API密钥
    model: ${{EMBEDDING_MODEL}}                 # 嵌入模型名称
    deployment_name: ${{EMBEDDING_DEPLOYMENT_NAME}}  # 部署名
    encoding_model: ${{EMBEDDING_ENCODING_MODEL}}    # 编码模型
    model_supports_json: true
    concurrent_requests: ${{EMBEDDING_CONCURRENT_REQUESTS}}    # 并发请求数,默认30
    async_mode: {language_model_defaults.async_mode.value}      # 异步模式(AsyncIO模式)
    retry_strategy: native
    max_retries: 5                              # 嵌入模型稳定性高,可增加重试次数
    tokens_per_minute: ${{EMBEDDING_TOKENS_PER_MINUTE}}  # 每分钟token限制,默认1M (text-embedding-v3实测)
    requests_per_minute: ${{EMBEDDING_REQUESTS_PER_MINUTE}} # 每分钟请求限制,默认10000

## 业务模型映射配置 ##
## 指定每个业务场景使用哪个供应商的模型
## 
## 配置说明:
## 1. 这里定义了4个业务场景,每个场景可以独立选择供应商模型
## 2. 通过修改ENV文件中的映射变量来切换不同供应商
## 3. 可以实现混合使用,不同场景用不同供应商的模型
## 4. 业务代码只关心业务模型名称,不关心具体是哪个供应商

business_models:
  # 默认聊天模型 - 通用对话任务
  # 使用场景: 描述总结、一般性对话、简单的文本处理
  # 建议: 可以使用性价比较高的模型,如阿里通义
  default_chat_model: ${{DEFAULT_CHAT_MODEL_PROVIDER}}
  
  # 实体关系抽取模型 - 结构化信息提取任务
  # 使用场景: 从文本中提取实体、关系、结构化信息
  # 建议: 使用精确度高的模型,如OpenAI,因为准确性很重要
  extract_graph_model: ${{EXTRACT_GRAPH_MODEL_PROVIDER}}
  
  # 社区报告写作模型 - 长文本生成任务
  # 使用场景: 生成社区分析报告、长篇文档、总结报告
  # 建议: 使用创意能力强的模型,如Google Gemini
  community_report_model: ${{COMMUNITY_REPORT_MODEL_PROVIDER}}
  
  # 查询模型 - 问答和检索任务
  # 使用场景: 回答用户问题、信息检索、知识问答
  # 建议: 使用响应速度快、理解能力强的模型
  search_model: ${{SEARCH_MODEL_PROVIDER}}

### Input settings ###
## 输入数据配置

input:
  type: {azathoth_config_defaults.input.type.value} # file
  file_type: {azathoth_config_defaults.input.file_type.value} # [csv, text, json]
  base_dir: "{azathoth_config_defaults.input.base_dir}"

chunks:
  size: {azathoth_config_defaults.chunks.size}
  overlap: {azathoth_config_defaults.chunks.overlap}
  group_by_columns: [{",".join(azathoth_config_defaults.chunks.group_by_columns)}]

### 输出/存储设置 ###
## 输出数据存储配置

output:
  type: {azathoth_config_defaults.output.type.value} # [file, memory]
  base_dir: "{azathoth_config_defaults.output.base_dir}"
    
cache:
  type: {azathoth_config_defaults.cache.type.value} # [file, memory, none]
  base_dir: "{azathoth_config_defaults.cache.base_dir}"

reporting:
  type: {azathoth_config_defaults.reporting.type.value} # [file, console]
  base_dir: "{azathoth_config_defaults.reporting.base_dir}"

vector_store:
  {defs.DEFAULT_VECTOR_STORE_ID}:
    type: {vector_store_defaults.type}
    db_uri: {vector_store_defaults.db_uri}
    container_name: {vector_store_defaults.container_name}
    overwrite: {vector_store_defaults.overwrite}

### 工作流设置 ###
## 以下配置指定了各个工作流步骤使用的模型
## 注意: 这里使用的是业务模型名称,具体映射到哪个供应商由ENV文件决定

embed_text:
  model_id: {azathoth_config_defaults.embed_text.model_id}  # 使用嵌入模型
  vector_store_id: {azathoth_config_defaults.embed_text.vector_store_id}
  batch_size: {azathoth_config_defaults.embed_text.batch_size}  # 批处理大小,根据嵌入模型限制调整

extract_graph:
  model_id: extract_graph_model    # 使用实体关系抽取模型
  prompt: "prompts/extract_graph.txt"
  entity_types: [{",".join(azathoth_config_defaults.extract_graph.entity_types)}]
  max_gleanings: {azathoth_config_defaults.extract_graph.max_gleanings}
  enable_entity_deduplication: {str(azathoth_config_defaults.extract_graph.enable_entity_deduplication).lower()}  # 启用智能实体消歧
  deduplication_model_id: {azathoth_config_defaults.extract_graph.deduplication_model_id or "null"}  # 消歧模型ID（null表示使用extract_graph模型）
  deduplication_language: "{azathoth_config_defaults.extract_graph.deduplication_language}"  # 消歧语言
  deduplication_num_threads: {azathoth_config_defaults.extract_graph.deduplication_num_threads}  # 消歧并发线程数,统一设置为30

summarize_descriptions:
  model_id: default_chat_model     # 使用默认聊天模型
  prompt: "prompts/summarize_descriptions.txt"
  max_length: {azathoth_config_defaults.summarize_descriptions.max_length}

extract_graph_nlp:
  text_analyzer:
    extractor_type: {azathoth_config_defaults.extract_graph_nlp.text_analyzer.extractor_type.value} # [regex_english, syntactic_parser, cfg]

cluster_graph:
  max_cluster_size: {azathoth_config_defaults.cluster_graph.max_cluster_size}

extract_claims:
  enabled: false
  model_id: extract_graph_model    # 使用实体关系抽取模型
  prompt: "prompts/extract_claims.txt"
  description: "{azathoth_config_defaults.extract_claims.description}"
  max_gleanings: {azathoth_config_defaults.extract_claims.max_gleanings}

community_reports:
  model_id: community_report_model # 使用社区报告写作模型
  graph_prompt: "prompts/community_report_graph.txt"
  text_prompt: "prompts/community_report_text.txt"
  max_length: {azathoth_config_defaults.community_reports.max_length}
  max_input_length: {azathoth_config_defaults.community_reports.max_input_length}

embed_graph:
  enabled: true # 若为true,将为节点生成 node2vec 嵌入表示

umap:
  enabled: true # 若为 true,则会为节点生成 UMAP 嵌入(还必须启用 embed_graph)

snapshots:
  graphml: true
  embeddings: true

### 查询设置 ###
## 此处需要提供提示位置,但每种搜索方法都有一些可调节的可选参数。
## 请参阅配置文档
## 注意: 所有查询相关的任务都使用search_model

local_search:
  chat_model_id: search_model      # 使用查询模型
  embedding_model_id: {azathoth_config_defaults.local_search.embedding_model_id}
  prompt: "prompts/local_search_system_prompt.txt"

global_search:
  chat_model_id: search_model      # 使用查询模型
  map_prompt: "prompts/global_search_map_system_prompt.txt"
  reduce_prompt: "prompts/global_search_reduce_system_prompt.txt"
  knowledge_prompt: "prompts/global_search_knowledge_system_prompt.txt"

drift_search:
  chat_model_id: search_model      # 使用查询模型
  embedding_model_id: {azathoth_config_defaults.drift_search.embedding_model_id}
  prompt: "prompts/drift_search_system_prompt.txt"
  reduce_prompt: "prompts/drift_search_reduce_prompt.txt"

basic_search:
  chat_model_id: search_model      # 使用查询模型
  embedding_model_id: {azathoth_config_defaults.basic_search.embedding_model_id}
  prompt: "prompts/basic_search_system_prompt.txt"
"""

# ============================================================================
# .env环境变量文件模板
# ============================================================================
# 此模板包含所有支持的环境变量配置,提供多供应商LLM服务配置
# 特点:
# - 完整的4个LLM供应商配置示例
# - 基于实际项目经验的推荐配置参数
# - 详细的配置说明和最佳实践指南
# - 快速配置模板供不同场景选择
INIT_DOTENV = """\
# ===========================================
# Azathoth 项目配置环境变量
# ===========================================
#
# 🚀 快速开始 - 优先配置指南:
# 基于真实项目经验,建议优先配置以下两个供应商密钥:
#
# 1. 阿里通义千问 (TONGYI_API_KEY) - 必需 ⭐⭐⭐
#    - 默认主力模型: qwen-max-latest
#    - 承担: 默认聊天、实体抽取、查询等核心任务
#    - 特点: 高并发(40)、大流量(800K tokens/min)、中文友好
#    - 获取地址: https://dashscope.console.aliyun.com/
#
# 2. Google Gemini (GOOGLE_API_KEY) - 推荐 ⭐⭐
#    - 专用模型: gemini-2.5-flash-preview-05-20  
#    - 承担: 社区报告写作任务
#    - 特点: 创意能力强、长文本生成好
#    - 获取地址: https://makersuite.google.com/app/apikey
#
# 配置完这两个密钥后,系统即可正常运行！
# OpenAI和拓天模型为可选配置,可根据需要后续添加。
#
# ==========================================
#
# 配置说明:
# 1. 本文件定义了业务模型与供应商模型的映射关系
# 2. 分为两个部分: 业务模型映射 + 供应商模型配置
# 3. 修改业务模型映射可以快速切换不同供应商
# 4. 供应商配置部分填写具体的API信息
# 5. 每个模型服务都有专属的限速参数配置
#
# 使用步骤:
# 1. 在"业务模型映射配置"部分选择每个业务场景使用的供应商
# 2. 在对应的供应商配置部分填写API密钥等信息
# 3. 根据实际需要调整各模型的限速参数
# 4. 保存文件后重启服务即可生效

# ============ 业务模型映射配置 ============
# 指定每个业务场景使用哪个供应商的模型
# 可选值: openai_chat_model, tongyi_chat_model, google_chat_model, tuotian_chat_model
#
# 🌟 基于真实项目的推荐配置 (已验证):
# - 阿里通义: 承担主要工作负载 (高并发、稳定、中文友好)
# - Google: 专门处理创意写作任务 (报告生成效果好)
#
# 其他选择建议:
# - 成本优先: 全部选择 tongyi_chat_model (阿里通义)
# - 性能优先: 全部选择 openai_chat_model (OpenAI)  
# - 平衡选择: 关键任务用OpenAI,其他用阿里通义
# - 混合优化: 不同场景选择最适合的供应商

# 默认聊天模型 - 通用对话任务
# 适用: 描述总结、简单对话、一般文本处理
# 建议: tongyi_chat_model (性价比高,中文友好)
DEFAULT_CHAT_MODEL_PROVIDER=tongyi_chat_model

# 实体关系抽取模型 - 结构化信息提取任务  
# 适用: 实体识别、关系抽取、结构化数据提取
# 建议: openai_chat_model (精确度高,结构化能力强)
EXTRACT_GRAPH_MODEL_PROVIDER=tongyi_chat_model

# 社区报告写作模型 - 长文本生成任务
# 适用: 报告生成、文档写作、内容创作
# 建议: google_chat_model (创意能力强,长文本生成好)
COMMUNITY_REPORT_MODEL_PROVIDER=google_chat_model

# 查询模型 - 问答和检索任务
# 适用: 用户问答、信息检索、知识查询
# 建议: 根据响应速度和理解能力选择
SEARCH_MODEL_PROVIDER=tongyi_chat_model

# ============ OpenAI模型配置 ⭐ 可选 ============
# OpenAI官方API配置
# 特点: 效果最稳定,精确度最高,成本较高
# 💡 备选方案: 可用于对比测试或特殊任务
# 获取API密钥: https://platform.openai.com/api-keys
# 文档: https://platform.openai.com/docs

OPENAI_API_KEY=your_openai_api_key_here          # 在OpenAI官网获取
OPENAI_API_BASE=https://api.openai.com/v1        # OpenAI官方API端点
OPENAI_CHAT_MODEL=gpt-4o-mini                     # 推荐模型: gpt-4o-mini (性价比), gpt-4o (高性能)
OPENAI_ENCODING_MODEL=cl100k_base                 # token计算用编码模型

# OpenAI模型专属限速参数
# 说明: OpenAI官方限制较严格,建议保守设置
# 参考: gpt-4o-mini约500 RPM, gpt-4约10 RPM
OPENAI_CONCURRENT_REQUESTS=30                     # 并发请求数,建议: gpt-4o-mini=30, gpt-4=10
OPENAI_TOKENS_PER_MINUTE=200000                   # 每分钟token限制,建议: gpt-4o-mini=200000, gpt-4=40000
OPENAI_REQUESTS_PER_MINUTE=500                    # 每分钟请求限制,建议: gpt-4o-mini=500, gpt-4=10

# ============ 阿里通义模型配置 ⭐⭐⭐ 必需 ============
# 阿里云通义千问API配置 (兼容OpenAI格式)
# 特点: 中文理解优秀,性价比高,国内访问稳定
# 🚀 项目主力模型: 承担80%的工作负载
# 获取API密钥: https://dashscope.console.aliyun.com/
# 文档: https://help.aliyun.com/zh/dashscope/

TONGYI_API_KEY=your_tongyi_api_key_here           # 在阿里云DashScope获取
TONGYI_API_BASE=https://dashscope.aliyuncs.com/compatible-mode/v1  # 兼容OpenAI的端点
TONGYI_API_VERSION=2024-05-01-preview             # API版本
TONGYI_CHAT_MODEL=qwen-max-latest                 # 推荐模型: qwen-max-latest (最新高性能), qwen-plus (平衡), qwen-turbo (快速)
TONGYI_CHAT_DEPLOYMENT_NAME=                      # 通常为空
TONGYI_ENCODING_MODEL=cl100k_base                 # token计算用编码模型

# 阿里通义模型专属限速参数 (基于实际项目经验的推荐配置)
# 说明: 阿里通义支持高并发,可以设置较高的限制
# 实测: qwen-max-latest支持40并发,800K tokens/min
TONGYI_CONCURRENT_REQUESTS=30                     # 并发请求数,统一设置为30
TONGYI_TOKENS_PER_MINUTE=800000                   # 每分钟token限制,推荐800K (qwen-max-latest)
TONGYI_REQUESTS_PER_MINUTE=8000                   # 每分钟请求限制,推荐8000

# ============ Google模型配置 ⭐⭐ 推荐 ============
# Google Gemini API配置 (兼容OpenAI格式)
# 特点: 创意能力强,多语言支持好,长文本处理能力强
# 🎯 专业写作模型: 专门负责社区报告生成
# 获取API密钥: https://makersuite.google.com/app/apikey
# 文档: https://ai.google.dev/docs

GOOGLE_API_KEY=your_google_api_key_here           # 在Google AI Studio获取
GOOGLE_API_BASE=https://generativelanguage.googleapis.com/v1beta/openai/  # OpenAI兼容端点
GOOGLE_API_VERSION=                                # 通常为空
GOOGLE_CHAT_MODEL=gemini-2.5-flash-preview-05-20  # 推荐模型: gemini-2.5-flash-preview-05-20 (最新预览版), gemini-1.5-flash (稳定), gemini-1.5-pro (高性能)
GOOGLE_CHAT_DEPLOYMENT_NAME=                       # 通常为空
GOOGLE_ENCODING_MODEL=cl100k_base                  # token计算用编码模型

# Google模型专属限速参数 (基于实际项目经验的推荐配置)
# 说明: Google Gemini支持中等并发,适合创意写作任务
# 实测: gemini-2.5-flash-preview支持25并发,300K tokens/min
GOOGLE_CONCURRENT_REQUESTS=30                      # 并发请求数,统一设置为30
GOOGLE_TOKENS_PER_MINUTE=300000                    # 每分钟token限制,推荐300K (gemini-2.5-flash)
GOOGLE_REQUESTS_PER_MINUTE=500                     # 每分钟请求限制,推荐500

# ============ 拓天模型配置 ⭐ 可选 ============
# 拓天AI模型配置 (兼容OpenAI格式)
# 特点: 专业领域优化,特定行业模型
# 💼 企业定制: 适用于特定行业或定制需求
# 获取API密钥: 联系拓天AI获取
# 注意: 请根据实际的拓天AI API文档调整配置

TUOTIAN_API_KEY=your_tuotian_api_key_here         # 联系拓天AI获取
TUOTIAN_API_BASE=https://api.tuotian.ai/v1        # 拓天AI API端点 (示例)
TUOTIAN_API_VERSION=                               # API版本,根据实际情况填写
TUOTIAN_CHAT_MODEL=tuotian-chat-pro               # 模型名称,根据实际情况填写
TUOTIAN_CHAT_DEPLOYMENT_NAME=                      # 部署名,通常为空
TUOTIAN_ENCODING_MODEL=cl100k_base                 # token计算用编码模型

# 拓天模型专属限速参数
# 说明: 请根据拓天AI实际文档设置,留空则使用yaml中的默认值
TUOTIAN_CONCURRENT_REQUESTS=30                     # 并发请求数,统一设置为30
TUOTIAN_TOKENS_PER_MINUTE=auto                     # 每分钟token限制,请咨询拓天AI具体限制
TUOTIAN_REQUESTS_PER_MINUTE=auto                   # 每分钟请求限制,请咨询拓天AI具体限制

# ============ 嵌入模型配置 ============
# 用于文本向量化的嵌入模型配置
# 重要: 嵌入模型建议在项目初期确定后不要更换,否则需要重新生成所有向量
# 推荐: 使用OpenAI的text-embedding-3-small或阿里云的text-embedding-v3

EMBEDDING_API_KEY=your_tongyi_api_key_here     # 嵌入模型API密钥
EMBEDDING_API_BASE=https://dashscope.aliyuncs.com/compatible-mode/v1  # 嵌入模型API端点
EMBEDDING_API_VERSION=2024-05-01-preview          # API版本
EMBEDDING_MODEL=text-embedding-v3                 # 嵌入模型名称: text-embedding-v3 (阿里最新), text-embedding-3-small (OpenAI)
EMBEDDING_DEPLOYMENT_NAME=                         # 部署名,通常为空
EMBEDDING_ENCODING_MODEL=cl100k_base               # token计算用编码模型

# 嵌入模型专属限速参数 (基于阿里云text-embedding-v3的推荐配置)
# 说明: 嵌入模型通常比聊天模型支持更高的并发和吞吐量
# 实测: 阿里云text-embedding-v3支持50并发,1M tokens/min
EMBEDDING_CONCURRENT_REQUESTS=30                   # 并发请求数,统一设置为30
EMBEDDING_TOKENS_PER_MINUTE=1000000                # 每分钟token限制,推荐1M (text-embedding-v3)
EMBEDDING_REQUESTS_PER_MINUTE=10000                # 每分钟请求限制,推荐10000

# ============ 配置说明和最佳实践 ============
#
# 1. 限速参数配置说明:
#    - 每个模型服务都有独立的限速参数配置
#    - 已配置默认值的模型可直接使用 (阿里通义、Google、阿里嵌入)
#    - 未配置默认值的模型留空,系统将使用yaml文件中的默认值
#    - 可根据实际API文档和使用情况调整限速参数
#
# 2. 业务模型映射策略:
#    - 全OpenAI: 追求最高质量,成本较高
#    - 全阿里通义: 性价比最优,中文友好
#    - 混合使用: 关键任务用OpenAI,其他用阿里通义
#
# 3. 成本优化建议:
#    - 日常开发测试: 使用阿里通义或Google
#    - 生产环境关键任务: 使用OpenAI
#    - 大批量处理: 使用性价比高的模型
#
# 4. 性能优化建议:
#    - 实体抽取: 推荐OpenAI (精确度高)
#    - 文本生成: 推荐Google Gemini (创意强)
#    - 中文处理: 推荐阿里通义 (中文优化)
#    - 快速响应: 选择延迟低的模型
#
# 5. 参考性能参数 (基于实际项目经验):
#    阿里通义 qwen-max-latest:
#    - concurrent_requests: 40
#    - tokens_per_minute: 800000
#    - requests_per_minute: 8000
#    - async_mode: asyncio
#    
#    Google gemini-2.5-flash-preview:
#    - concurrent_requests: 25
#    - tokens_per_minute: 300000
#    - requests_per_minute: 500
#    - async_mode: asyncio
#
#    阿里云 text-embedding-v3:
#    - concurrent_requests: 50
#    - tokens_per_minute: 1000000
#    - requests_per_minute: 10000
#    - async_mode: asyncio
#
# 6. 安全注意事项:
#    - 不要将API密钥提交到版本控制系统
#    - 定期轮换API密钥
#    - 监控API使用量和成本
#    - 为不同环境使用不同的API密钥

# ============ 快速配置模板 ============
#
# 模板1: 全阿里通义 (成本最优)
# DEFAULT_CHAT_MODEL_PROVIDER=tongyi_chat_model
# EXTRACT_GRAPH_MODEL_PROVIDER=tongyi_chat_model
# COMMUNITY_REPORT_MODEL_PROVIDER=tongyi_chat_model
# SEARCH_MODEL_PROVIDER=tongyi_chat_model
#
# 模板2: 全OpenAI (质量最优)
# DEFAULT_CHAT_MODEL_PROVIDER=openai_chat_model
# EXTRACT_GRAPH_MODEL_PROVIDER=openai_chat_model
# COMMUNITY_REPORT_MODEL_PROVIDER=openai_chat_model
# SEARCH_MODEL_PROVIDER=openai_chat_model
#
# 模板3: 混合优化 (平衡方案,基于实际项目经验)
# DEFAULT_CHAT_MODEL_PROVIDER=tongyi_chat_model      # 通用任务用阿里 (qwen-max-latest)
# EXTRACT_GRAPH_MODEL_PROVIDER=tongyi_chat_model     # 抽取任务用阿里 (高并发,稳定)
# COMMUNITY_REPORT_MODEL_PROVIDER=google_chat_model  # 写作任务用Google (gemini-2.5-flash)
# SEARCH_MODEL_PROVIDER=tongyi_chat_model            # 查询任务用阿里
#
# 使用方法: 复制对应模板,取消注释即可使用
"""

# ============================================================================
# 模板使用说明
# ============================================================================
# 这两个模板 (INIT_YAML 和 INIT_DOTENV) 被 azathoth init 命令使用
# 用于为新项目生成默认的配置文件
#
# 使用流程:
# 1. 运行 `azathoth init` 命令
# 2. 系统自动生成 settings.yaml 和 .env 文件
# 3. 用户根据需要修改配置参数
# 4. 填写相应的API密钥开始使用
#
# 模板特点:
# - YAML模板: 包含完整的业务配置和工作流设置
# - ENV模板: 包含所有环境变量和API配置
# - 支持多供应商LLM服务配置
# - 基于实际项目经验优化的默认参数
# - 详细的中文注释和使用说明
# - create_dotenv_with_db_keys函数: 支持从数据库读取真实API密钥


def create_dotenv_with_db_keys() -> str:
    """
    从数据库中读取API密钥配置，生成包含真实密钥的.env文件内容.
    
    此函数会尝试从系统配置数据库中读取已保存的API密钥，
    如果找到有效的密钥配置，则生成包含真实密钥的.env文件内容；
    否则返回默认的模板内容。
    
    Returns:
        str: .env文件的完整内容字符串
        
    Note:
        - 如果数据库中没有密钥配置，将返回默认模板
        - 支持从数据库读取多个供应商的API密钥
        - 保持与INIT_DOTENV模板的结构一致性
    """
    logger = logging.getLogger(__name__)
    
    try:
        # 尝试导入数据库相关模块
        import os
        import sys
        
        # 添加web/backend路径到sys.path，以便导入数据库模块
        web_backend_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'web', 'backend')
        if web_backend_path not in sys.path:
            sys.path.append(web_backend_path)
        
        from database import SessionLocal
        from system_config_api import SystemConfigService
        
        # 创建数据库会话
        db = SessionLocal()
        
        try:
            # 从数据库获取所有系统配置
            configs = SystemConfigService.get_all_configs(db)
            
            # 将配置转换为字典
            config_dict = {config.config_key: config.config_value for config in configs}
            
            # 检查是否有有效的API密钥
            has_keys = any(
                key in config_dict and config_dict[key] and 
                not config_dict[key].startswith('your_') and
                config_dict[key] != 'auto'
                for key in ['TONGYI_API_KEY', 'OPENAI_API_KEY', 'GOOGLE_API_KEY', 'EMBEDDING_API_KEY']
            )
            
            if has_keys:
                logger.info("从数据库读取到API密钥配置，生成自定义.env文件")
                
                # 生成包含数据库密钥的.env内容
                dotenv_content = INIT_DOTENV
                
                # 替换模板中的占位符密钥为数据库中的真实密钥
                for key, value in config_dict.items():
                    if value and not value.startswith('your_') and value != 'auto':
                        placeholder = f"{key}=your_{key.lower()}_here"
                        if placeholder in dotenv_content:
                            dotenv_content = dotenv_content.replace(placeholder, f"{key}={value}")
                        else:
                            # 如果没有找到完全匹配的占位符，尝试模糊匹配
                            import re
                            pattern = f"{key}=([^\n]+)"
                            dotenv_content = re.sub(pattern, f"{key}={value}", dotenv_content)
                
                return dotenv_content
            else:
                logger.info("数据库中暂无有效的API密钥配置，使用默认模板")
                return INIT_DOTENV
                
        finally:
            db.close()
            
    except Exception as e:
        logger.warning(f"从数据库读取API密钥失败: {e}，使用默认模板")
        return INIT_DOTENV
