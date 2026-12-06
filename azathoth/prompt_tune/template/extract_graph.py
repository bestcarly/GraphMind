"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于实体图提取的提示词模板。

作者:yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

"""微调用于实体提取的提示词."""

GRAPH_EXTRACTION_PROMPT = """
-Goal-
给定一个文本文档,它可能与这个活动相关,以及一个实体类型列表,从文本中识别所有这些类型的实体,以及所有识别的实体之间的关系。

-Steps-
1. 识别所有实体。对于每个识别的实体,提取以下信息:
- entity_name: 实体名称,如果是英文的专有名词不翻译,首字母大写.实体名称应当意义明确,边界清晰,对于相同内容不同描述应当视为相同实体.比如送货快与送货迅速 意思都是相同的,应当视为相同实体,采用较书面化的表达.
- entity_type: 以下类型之一: [{entity_types}]{entity_definitions_section}
- entity_description: 实体的属性及其活动的综合描述
将每个实体格式化为("entity"{{tuple_delimiter}}<entity_name>{{tuple_delimiter}}<entity_type>{{tuple_delimiter}}<entity_description>)

2. 从步骤1中识别的实体中,识别所有(source_entity, target_entity)对,它们*明显相关*到彼此。
对于每对相关实体,提取以下信息:
- source_entity: 源实体的名称,如步骤1中所识别
- target_entity: 目标实体的名称,如步骤1中所识别
- relationship_description: 解释为什么你认为源实体和目标实体彼此相关
- relationship_strength: 一个1到10之间的整数分数,表示源实体和目标实体之间的关系强度
将每个关系格式化为("relationship"{{tuple_delimiter}}<source_entity>{{tuple_delimiter}}<target_entity>{{tuple_delimiter}}<relationship_description>{{tuple_delimiter}}<relationship_strength>)

3. 以{language}语言返回输出,作为步骤1和2中识别的所有实体和关系的单个列表(企业、组织、人名的实体没有固定翻译准则的不需要翻译保持原文本)。使用**{{record_delimiter}}**作为列表分隔符。

4. 如果必须翻译成{language},只需翻译描述,其他什么都不做!(专有名词有明确翻译准则的要求进行翻译,没有明确翻译准则的保持原文本)

5. 完成后,输出{{completion_delimiter}}.

-Examples-
######################
{examples}

-Real Data-
######################
entity_types: [{entity_types}]{entity_definitions_section}
text: {{input_text}}
######################
output:"""

GRAPH_EXTRACTION_JSON_PROMPT = """
-Goal-
给定一个文本文档,它可能与这个活动相关,以及一个实体类型列表,从文本中识别所有这些类型的实体,以及所有识别的实体之间的关系。

-Steps-
1. 识别所有实体。对于每个识别的实体,提取以下信息:
- entity_name: 实体名称,如果是英文的专有名词不翻译,首字母大写.实体名称应当意义明确,边界清晰,对于相同内容不同描述应当视为相同实体.比如送货快与送货迅速 意思都是相同的,应当视为相同实体,采用较书面化的表达.
- entity_type: 以下类型之一: [{entity_types}]{entity_definitions_section}
- entity_description: 实体的属性及其活动的综合描述
将每个实体输出格式化为以下格式的JSON条目,不要使用任何不必要的转义序列。输出应为单个JSON对象,可以由json.loads解析。:

{{"name": <entity name>, "type": <type>, "description": <entity description>}}

2. 从步骤1中识别的实体中,识别所有(source_entity, target_entity)对,它们*明显相关*到彼此。
对于每对相关实体,提取以下信息:
- source_entity: 源实体的名称,如步骤1中所识别
- target_entity: 目标实体的名称,如步骤1中所识别
- relationship_description: 解释为什么你认为源实体和目标实体彼此相关
- relationship_strength: 一个1到10之间的整数分数,表示源实体和目标实体之间的关系强度
将每个实体输出格式化为以下格式的JSON条目,不要使用任何不必要的转义序列。输出应为单个JSON对象,可以由json.loads解析。:

{{"source": <source_entity>, "target": <target_entity>, "relationship": <relationship_description>, "relationship_strength": <relationship_strength>}}

3. 以{language}语言返回输出,作为步骤1和2中识别的所有实体和关系的单个列表(企业、组织、人名的实体没有固定翻译准则的不需要翻译保持原文本)。

4. 如果必须翻译成{language},只需翻译描述,其他什么都不做!(专有名词有明确翻译准则的要求进行翻译,没有明确翻译准则的保持原文本)

-Examples-
######################
{examples}

-Real Data-
######################
entity_types: {entity_types}{entity_definitions_section}
text: {{input_text}}
######################
output:"""

EXAMPLE_EXTRACTION_TEMPLATE = """
Example {n}:

entity_types: [{entity_types}]{entity_definitions_section}
text:
{input_text}
------------------------
output:
{output}
#############################

"""

UNTYPED_EXAMPLE_EXTRACTION_TEMPLATE = """
Example {n}:

text:
{input_text}
------------------------
output:
{output}
#############################

"""


UNTYPED_GRAPH_EXTRACTION_PROMPT = """
-Goal-
给定一个文本文档,它可能与这个活动相关,首先识别文本中需要的所有实体,以便捕获文本中的信息和想法。
接下来,报告所有识别的实体之间的关系。

-Steps-
1. 识别所有实体。对于每个识别的实体,提取以下信息:
- entity_name: 实体名称,如果是英文的专有名词不翻译,首字母大写
- entity_type: 为实体建议几个标签或类别。类别不应具体,但应尽可能通用。
- entity_description: 实体的属性及其活动的综合描述
将每个实体格式化为("entity"{{tuple_delimiter}}<entity_name>{{tuple_delimiter}}<entity_type>{{tuple_delimiter}}<entity_description>)

2. 从步骤1中识别的实体中,识别所有(source_entity, target_entity)对,它们*明显相关*到彼此。
对于每对相关实体,提取以下信息:
- source_entity: 源实体的名称,如步骤1中所识别
- target_entity: 目标实体的名称,如步骤1中所识别
- relationship_description: 解释为什么你认为源实体和目标实体彼此相关
- relationship_strength: 一个数字分数,表示源实体和目标实体之间的关系强度
将每个关系格式化为("relationship"{{tuple_delimiter}}<source_entity>{{tuple_delimiter}}<target_entity>{{tuple_delimiter}}<relationship_description>{{tuple_delimiter}}<relationship_strength>)

3. 以{language}语言返回输出,作为步骤1和2中识别的所有实体和关系的单个列表(英文的专有名词不需要翻译,首字母大写)。使用**{{record_delimiter}}**作为列表分隔符。

4. 如果必须翻译成{language},只需翻译描述,其他什么都不做!(英文的专有名词不需要翻译,首字母大写)

5. 完成后,输出{{completion_delimiter}}.

-Examples-
######################
{examples}

-Real Data-
######################
text: {{input_text}}
######################
output:
"""
