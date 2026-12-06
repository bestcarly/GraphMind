"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于Azathoth提示调优相关的默认参数配置,供命令行和核心流程统一调用。

作者:yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

# 提示调优模块的默认值
# 注意:这些值会从命令行界面(CLI)访问以设置默认行为.
# 为了保持 CLI 的快速响应,请勿在此文件中添加长时间运行的代码,并注意导入的内容.
# 旧的提示 「识别兴趣社区的关系及其组织结构,特别是在这个{domain}」 已经废弃.

DEFAULT_TASK = """
通过对非结构化文本的信息抽取与线索挖掘,识别 {domain} 中的关键实体及其相互关系,构建可视化的兴趣社区知识图谱,从而支持后续的深度领域分析与决策辅助。
"""

K = 15
LIMIT = 15
MAX_TOKEN_COUNT = 2000
MIN_CHUNK_SIZE = 200
N_SUBSET_MAX = 300
MIN_CHUNK_OVERLAP = 0
PROMPT_TUNING_MODEL_ID = "default_chat_model"
