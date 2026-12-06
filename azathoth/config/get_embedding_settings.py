


"""
Copyright (c) 2025 yanguangshun AI助手:柳诗言. All rights reserved.

本模块提供嵌入模型配置转换功能,将Azathoth配置转换为工作流可用的嵌入设置.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

from azathoth.config.models.graph_rag_config import GraphRagConfig


def get_embedding_settings(
    settings: GraphRagConfig,
    vector_store_params: dict | None = None,
) -> dict:
    """
    将Azathoth配置转换为工作流使用的嵌入设置.
    
    此函数负责整合嵌入模型配置和向量存储配置,生成工作流执行时需要的
    完整嵌入策略设置.它确保向量存储配置作为策略的一部分而不是全局配置.
    
    Args:
        settings (GraphRagConfig): Azathoth系统的完整配置对象,
                                  包含嵌入模型和向量存储的所有配置信息
        vector_store_params (dict | None, optional): 额外的向量存储参数,
                                                    用于覆盖或补充默认配置.
                                                    默认为None
    
    Returns :
        dict: 包含完整嵌入策略配置的字典,格式为:
              {
                  "strategy": {
                      # 嵌入模型配置
                      # 向量存储配置
                      "vector_store": {...}
                  }
              }
              
    Note:
        - 函数首先获取嵌入模型的LLM配置
        - 然后获取对应的向量存储配置
        - 最后将两者整合为统一的策略配置
        - 向量存储配置优先级: vector_store_params > 默认配置
        - 确保向量存储配置在策略中而不是全局配置中

    """
    # 获取嵌入文本配置中指定的语言模型配置
    # 这包含了API密钥、模型名称、并发限制等LLM相关设置
    embeddings_llm_settings = settings.get_language_model_config(
        settings.embed_text.model_id
    )
    
    # 获取嵌入文本配置中指定的向量存储配置
    # 转换为字典格式以便后续处理
    vector_store_settings = settings.get_vector_store_config(
        settings.embed_text.vector_store_id
    ).model_dump()

    # 如果我们到达这一点,说明 settings.vector_store 已定义,并且此嵌入有特定的设置。
    # settings.vector_store.base 包含连接信息,或者可能未定义
    # settings.vector_store.<vector_name> 包含此嵌入的特定设置
    # 构建嵌入策略配置
    # 基于嵌入文本配置和LLM设置解析出默认策略
    strategy = settings.embed_text.resolved_strategy(
        embeddings_llm_settings
    )
    
    # 将向量存储配置整合到策略中
    # 优先级  传入的vector_store_params > 默认的vector_store_settings
    strategy.update({
        "vector_store": {
            **(vector_store_settings),
            **(vector_store_params or {}),
        }
    })# 使用向量存储设置更新默认策略

    # 返回包含完整策略配置的字典
    return {
        "strategy": strategy,
    }
