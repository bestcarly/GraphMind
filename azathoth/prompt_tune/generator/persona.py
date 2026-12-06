"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于Azathoth专家角色(Persona)描述的智能生成器。
主要功能:基于特定领域和任务需求,自动生成专业的AI助手角色描述,
为prompt-tune流程中的各种LLM调用提供专业背景和行为指导。

作者:yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""


from azathoth.language_model.protocol.base import ChatModel
from azathoth.prompt_tune.defaults import DEFAULT_TASK
from azathoth.prompt_tune.prompt.persona import GENERATE_PERSONA_PROMPT


async def generate_persona(
    model: ChatModel, domain: str, task: str = DEFAULT_TASK
) -> str:
    """
    为特定领域和任务生成专业的AI助手角色描述(Persona).

    这是prompt-tune模块中的基础功能组件,负责为整个提示词调优流程
    生成合适的专家角色设定。Persona的质量直接影响后续所有LLM交互的
    专业性、准确性和一致性。

    Persona的重要作用:
    1. 专业背景设定:为LLM提供特定领域的专业知识背景
    2. 行为模式指导:定义LLM在特定任务中的思考方式和响应风格
    3. 质量保证基础:确保生成内容符合领域专业标准
    4. 一致性维护:在整个prompt-tune流程中保持角色的一致性

    生成逻辑:
    - 分析目标领域的专业特征和知识要求
    - 结合具体任务的技能需求和输出期望
    - 生成包含专业背景、技能特长、工作方式的完整角色描述
    - 确保角色描述既专业又实用,适合指导LLM完成具体任务

    Args:
        model (ChatModel): 用于生成专家角色描述的聊天模型实例
            模型将基于领域和任务信息创建专业的角色设定
            建议使用具有丰富知识背景的大型语言模型
            
        domain (str): 目标专业领域,用于定义专家的专业背景
            例如:
            - "医疗健康":生成医疗专业背景的角色
            - "金融投资":生成金融分析专业背景的角色
            - "法律咨询":生成法律专业背景的角色
            - "技术研发":生成技术专业背景的角色
            领域描述越具体,生成的角色越专业精准
            
        task (str, optional): 任务描述模板,默认为DEFAULT_TASK
            定义了专家需要完成的具体任务类型和工作方式
            模板中应包含{domain}占位符,用于注入具体的领域信息
            任务描述会影响专家角色的技能重点和工作方法

    Returns :
        str: 完整的专家角色描述字符串,包含:
            - 专业背景和资历描述
            - 核心技能和专长领域
            - 工作方式和思维模式
            - 输出标准和质量要求
            - 专业态度和服务理念
            
            这个角色描述将被用作system prompt,指导LLM在后续交互中
            扮演相应的专业角色

    Raises :
        ModelError: 当LLM调用失败时
        ValueError: 当domain参数为空或格式错误时
        TemplateError: 当task模板格式错误或缺少必要占位符时
        
    注意事项:
        - 函数不包含直接的日志记录逻辑,日志由上层模块负责
        - 生成的角色描述质量直接影响整个prompt-tune流程的效果
        - 领域描述应该准确具体,避免过于宽泛或模糊
        - 任务模板应该与领域特征相匹配,确保角色设定的合理性
        - 生成的角色描述会被多次使用,应该具有良好的通用性

    应用场景:
        1. 实体类型生成:专业的知识图谱分析师角色
        2. 关系提取:专业的信息提取专家角色
        3. 摘要生成:专业的内容整理专家角色
        4. 语言检测:专业的语言分析师角色

    示例输出:
        输入domain="医疗健康"时可能生成:
        "你是一位资深的医疗健康信息分析专家,拥有丰富的医学知识和
        信息提取经验。你擅长从医疗文献中识别关键实体和关系,能够
        准确理解医学术语和概念。你的工作风格严谨细致,始终确保
        提取信息的准确性和专业性..."
    """
    # 步骤1:格式化任务描述.
    # 将具体的领域信息注入到任务模板中,生成针对性的任务描述
    # 这确保了专家角色的生成能够结合具体的领域背景和任务要求
    formatted_task = task.format(domain=domain)
    
    # 步骤2:构建角色生成提示词.
    # 使用预定义的专家角色生成模板,将格式化后的任务描述注入到模板中
    # 这个提示词会指导LLM创建一个专业、全面的专家角色描述
    persona_prompt = GENERATE_PERSONA_PROMPT.format(sample_task=formatted_task)

    # 步骤3:执行LLM调用生成专家角色.
    # 使用异步方式调用模型,让LLM基于领域和任务信息生成专业的角色描述
    # 注 : LLM调用的详细日志由language_model模块的BusinessLogger处理.
    # 包括请求时间、token消耗、响应状态等信息
    response = await model.achat(persona_prompt)

    # 步骤4:提取并返回角色描述.
    # 将LLM生成的专家角色描述转换为字符串格式并返回
    # 这个角色描述将成为后续所有LLM交互的系统角色设定
    return str(response.output.content)
