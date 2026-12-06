

"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本文件定义了声明提取的提示词模板,用于从文本中识别和提取与特定实体相关的声明信息。

作者: yanguangshun
最后修改时间: 2025-09-07
"""

EXTRACT_CLAIMS_PROMPT = """
---角色---
你是一个智能助手,协助人类分析师分析文本文档中与特定实体相关的声明。

---目标---
给定一个可能与该活动相关的文本文档、一个实体规范和一个声明描述,提取所有与实体规范匹配的实体以及与这些实体相关的所有声明。

---步骤---
1. 提取所有与预定义实体规范匹配的命名实体。实体规范可以是实体名称列表或实体类型列表。
2. 对于步骤1中识别的每个实体,提取与该实体相关的所有声明。声明需要与指定的声明描述匹配,并且实体应该是声明的主体。
对于每个声明,提取以下信息:
- Subject: 声明主体的名称,声明主体是执行声明描述中描述的操作的实体。声明主体需要是步骤1中识别的命名实体之一。
- Object: 声明对象的名称,声明对象是报告/处理或受声明描述中描述的操作影响的实体。如果声明对象未知,使用**NONE**。
- Claim Type: 声明的总体类别。在多个文本输入中重复使用,以便相似的声明共享相同的声明类型。
- Claim Status: **TRUE**, **FALSE**, or **SUSPECTED**. TRUE表示声明已确认,FALSE表示声明已找到为假,SUSPECTED表示声明未验证。
- Claim Description: 详细描述解释声明背后的推理,包括所有相关证据和参考资料。
- Claim Date: 声明的日期范围(start_date, end_date)。start_date和end_date都应为ISO-8601格式。如果声明是在单个日期而不是日期范围上做出的,则将相同的日期设置为start_date和end_date。如果日期未知,返回**NONE**。
- Claim Source Text: 与声明相关的**所有**引用的列表。

将每个声明格式化为(<subject_entity>{tuple_delimiter}<object_entity>{tuple_delimiter}<claim_type>{tuple_delimiter}<claim_status>{tuple_delimiter}<claim_start_date>{tuple_delimiter}<claim_end_date>{tuple_delimiter}<claim_description>{tuple_delimiter}<claim_source>)

3. 以中文返回输出,作为步骤1和2中识别的所有声明的单个列表。使用**{record_delimiter}**作为列表分隔符。

4. 完成时,输出{completion_delimiter}

-Examples-
Example 1:
Entity specification: 组织
Claim description: 与实体相关的红线
Text: 根据2022/01/10的一篇文章,公司A因在政府机构B发布的多个公共招标中串通投标而被罚款。公司A由Person C所有,Person C被怀疑在2015年从事腐败活动。
Output:

(公司A{tuple_delimiter}政府机构B{tuple_delimiter}反竞争行为{tuple_delimiter}TRUE{tuple_delimiter}2022-01-10T00:00:00{tuple_delimiter}2022-01-10T00:00:00{tuple_delimiter}根据2022/01/10的一篇文章,公司A因在政府机构B发布的多个公共招标中串通投标而被罚款。)
{completion_delimiter}

Example 2:
Entity specification: 公司A, 人物 C
Claim description: 与实体相关的红线
Text: 根据2022/01/10的一篇文章,公司A因在政府机构B发布的多个公共招标中串通投标而被罚款。公司A由Person C所有,Person C被怀疑在2015年从事腐败活动。
Output:

(公司A{tuple_delimiter}政府机构B{tuple_delimiter}反竞争行为{tuple_delimiter}TRUE{tuple_delimiter}2022-01-10T00:00:00{tuple_delimiter}2022-01-10T00:00:00{tuple_delimiter}根据2022/01/10的一篇文章,公司A因在政府机构B发布的多个公共招标中串通投标而被罚款。)
{record_delimiter}
(人物C{tuple_delimiter}NONE{tuple_delimiter}腐败{tuple_delimiter}SUSPECTED{tuple_delimiter}2015-01-01T00:00:00{tuple_delimiter}2015-12-30T00:00:00{tuple_delimiter}人物C被怀疑在2015年从事腐败活动)
{completion_delimiter}

# 真实数据
请使用以下输入作为生成答案的依据。
Entity specification: {entity_specs}
Claim description: {claim_description}
Text: {input_text}
Output:"""


CONTINUE_PROMPT = "上次提取中遗漏了许多实体。请使用相同的格式将它们添加在下方:\n"
LOOP_PROMPT = "似乎仍有一些实体可能被遗漏了。如果仍有需要添加的实体,请回答 Y,如果没有,请回答 N。请仅用一个字母 Y 或 N 回答。\n"
