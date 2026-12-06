"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于Azathoth提示词的智能语言检测功能。
主要功能:基于输入文档内容,自动识别和确定文档的主要语言类型,
为后续的多语言提示词生成和本地化处理提供语言基础信息。

作者:yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

from azathoth.language_model.protocol.base import ChatModel
from azathoth.prompt_tune.prompt.language import DETECT_LANGUAGE_PROMPT


async def detect_language(model: ChatModel, docs: str | list[str]) -> str:
    """
    智能检测输入文档的主要语言类型.

    这是prompt-tune模块中的语言分析功能,用于自动识别输入文档的语言特征。
    该功能为整个提示词调优流程提供语言基础信息,确保生成的提示词和期望输出
    都能匹配文档的实际语言环境。

    应用场景:
    1. 自动化多语言支持:无需手动指定语言参数
    2. 提示词本地化:根据检测的语言调整提示词内容
    3. 输出格式优化:确保LLM以正确的语言进行响应
    4. 质量保证:避免语言不匹配导致的提取错误

    检测逻辑:
    - 分析文档中的词汇、语法和字符特征
    - 识别主要的语言模式和语言习惯
    - 返回标准化的语言描述如("中文"、"English"等)
    - 处理混合语言文档,识别主导语言

    Args:
        model (ChatModel): 用于语言检测的聊天模型实例
            模型将分析文档内容并推断最可能的语言类型
            建议使用具有多语言能力的大型语言模型以确保检测准确性
            
        docs (str | list[str]): 需要进行语言检测的文档内容
            - str: 单个文档文本,直接进行语言分析
            - list[str]: 多个文档文本列表,会被合并后进行整体分析
            建议提供足够的文本内容以确保检测的准确性

    Returns:
        str: 检测到的语言类型字符串
            返回标准化的语言名称或描述,例如:
            - "中文" (检测到中文内容)
            - "English" (检测到英文内容)
            - "日本語" (检测到日文内容)
            - "한국어" (检测到韩文内容)
            - "Mixed Language" (检测到混合语言)
            
            返回的语言描述将被用于后续的提示词生成和格式化过程

    Raises:
        ModelError: 当LLM调用失败时
        ValueError: 当输入文档为空或格式错误时
        NetworkError: 当网络连接问题导致模型调用失败时

    注意事项:
        - 函数不包含直接的日志记录逻辑,日志由上层模块负责
        - 语言检测的准确性依赖于文档内容的质量和长度
        - 对于短文本或混合语言文档,检测结果可能不够精确
        - 建议提供至少几句完整的文本以获得更好的检测效果
        - 检测结果会影响整个prompt-tune流程的语言设置

    使用建议:
        - 单语言文档:直接传入完整文本即可
        - 多文档场景:传入文档列表,函数会自动合并分析
        - 混合语言:函数会返回主导语言,可能需要人工验证
        - 短文本:尽量提供更多上下文以提高检测准确性

    示例输入输出:
        输入: "这是一个关于人工智能的技术文档..."
        输出: "中文"
        
        输入: "This is a technical document about artificial intelligence..."
        输出: "English"
    """
    # 步骤1: 统一文档格式为单个字符串.
    # 如果输入是文档列表,使用空格连接成单个字符串进行整体分析
    # 这样能够获得文档集合的整体语言特征,而不是单个文档的局部特征
    docs_str = " ".join(docs) if isinstance(docs, list) else docs
    
    # 步骤2: 构建语言检测提示词.
    # 使用预定义的语言检测提示模板,将待检测的文档内容注入到模板中
    # 这个提示词会指导LLM关注语言特征并返回标准化的语言描述
    language_prompt = DETECT_LANGUAGE_PROMPT.format(input_text=docs_str)

    # 步骤3: 执行LLM调用进行语言检测.
    # 使用异步方式调用模型,让LLM分析文档内容并推断语言类型
    # 注: LLM调用的详细日志由language_model模块的 BusinessLogger处理
    # 包括请求时间、响应状态、模型参数等信息
    response = await model.achat(language_prompt)

    # 步骤4: 提取并返回检测结果.
    # 将LLM的响应内容转换为字符串格式并返回
    # 这个语言描述将被用于后续的提示词生成和本地化处理
    return str(response.output.content)
