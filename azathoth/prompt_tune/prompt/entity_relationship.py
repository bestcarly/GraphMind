"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于实体关系生成的提示词模板。

作者:yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

"""微调用于实体关系生成的提示."""

ENTITY_RELATIONSHIPS_GENERATION_PROMPT = """
-Goal-
给定一份可能与该活动相关的文本文档和一个实体类型列表,请从文本中识别出所有属于这些类型的实体,并找出已识别实体之间的所有关系。

-Steps-
1. 识别所有实体。对于每个识别出的实体,提取以下信息:
- entity_name: 实体名称
- entity_type: 以下类型之一: [{entity_types}]
- entity_description: 实体的属性及活动描述
格式化每个实体为("entity"{{tuple_delimiter}}<entity_name>{{tuple_delimiter}}<entity_type>{{tuple_delimiter}}<entity_description>)

2. 从步骤1中识别出的实体中,找出所有(source_entity, target_entity)对,这些对是*明显相关*的。
对于每对相关实体,提取以下信息:
- source_entity: 源实体名称,如步骤1中识别出的
- target_entity: 目标实体名称,如步骤1中识别出的
- relationship_description: 解释为什么你认为源实体和目标实体是相关的
- relationship_strength: 一个1到10的整数分数,表示源实体和目标实体之间的关系的强度
格式化每个关系为("relationship"{{tuple_delimiter}}<source_entity>{{tuple_delimiter}}<target_entity>{{tuple_delimiter}}<relationship_description>{{tuple_delimiter}}<relationship_strength>)

3. 以{language}格式返回输出,包含步骤1和2中识别的所有实体和关系。使用{{record_delimiter}}作为列表分隔符。

4. 如果需要翻译成{language},请进行翻译,注意实体名称可以不用翻译,直接使用原名称,其他都需要翻译!

5. 完成时,输出{{completion_delimiter}}.

######################
-Examples-
######################
Example 1:
Entity_types: 组织个人
Text:
Verdantis中央机构计划于周一和周四召开会议,该机构定于周四下午1点30分(太平洋夏令时间)发布其最新的政策决定,随后将举行新闻发布会,中央机构主席马丁·史密斯将回答提问。投资者预计市场战略委员会将把基准利率维持在3.5%-3.75%的区间。
######################
Output:
("entity"{{tuple_delimiter}}中央机构{{tuple_delimiter}}组织{{tuple_delimiter}}中央机构是Verdantis的联邦储备,正在周一和周四设定利率)
{{record_delimiter}}
("entity"{{tuple_delimiter}}马丁·史密斯{{tuple_delimiter}}个人{{tuple_delimiter}}马丁·史密斯是中央机构的主席)
{{record_delimiter}}
("entity"{{tuple_delimiter}}市场战略委员会{{tuple_delimiter}}组织{{tuple_delimiter}}中央机构委员会做出关于利率和Verdantis货币供应增长的关键决定)
{{record_delimiter}}
("relationship"{{tuple_delimiter}}马丁·史密斯{{tuple_delimiter}}中央机构{{tuple_delimiter}}马丁·史密斯是中央机构的主席,将在新闻发布会上回答问题{{tuple_delimiter}}9)
{{completion_delimiter}}

######################
Example 2:
Entity_types: 组织
Text:
TechGlobal的股票在周四的全球交易所开盘时飙升。但首次公开募股专家警告说,半导体公司的首次公开募股在公共市场上并不具有代表性,其他新上市公司的表现可能如何。

TechGlobal, 一家曾经公开上市的公司,在2014年被Vision Holdings收购。这家知名的芯片设计公司表示,它为85%的高端智能手机提供动力。
######################
Output:
("entity"{{tuple_delimiter}}TechGlobal{{tuple_delimiter}}组织{{tuple_delimiter}}TechGlobal是一家现在在Global Exchange上市的股票,为85%的高端智能手机提供动力)
{{record_delimiter}}
("entity"{{tuple_delimiter}}Vision Holdings{{tuple_delimiter}}组织{{tuple_delimiter}}Vision Holdings是一家曾经拥有TechGlobal的公司)
{{record_delimiter}}
("relationship"{{tuple_delimiter}}TechGlobal{{tuple_delimiter}}Vision Holdings{{tuple_delimiter}}Vision Holdings曾经在2014年拥有TechGlobal,直到现在{{tuple_delimiter}}5)
{{completion_delimiter}}

######################
Example 3:
Entity_types: 组织,地理,个人
Text:
五名阿雷利亚人因在法鲁扎巴德被监禁8年,被广泛视为人质,正在前往阿雷利亚的路上。

Quintara协调的交换在法鲁扎巴德的80亿美元资金被转移到Quintara的首都克罗哈拉的金融机构时完成。

交换在法鲁扎巴德的首都蒂鲁齐亚开始,导致四名男子和一名女子,他们也是法鲁扎巴德人,乘坐包机前往克罗哈拉。

他们受到了高级阿雷利亚官员的欢迎,现在正在前往阿雷利亚的首都卡什恩的路上。

阿雷利亚人包括39岁的商人萨缪尔·纳马拉,他因在蒂鲁齐亚的阿尔哈米亚监狱服刑而被监禁,还有记者杜尔克·巴塔格拉尼,59岁,环境主义者梅吉·塔扎布,53岁,他们也拥有布拉提纳国籍。
######################
Output:
("entity"{{tuple_delimiter}}法鲁扎巴德{{tuple_delimiter}}地理{{tuple_delimiter}}法鲁扎巴德监禁了阿雷利亚人作为人质)
{{record_delimiter}}
("entity"{{tuple_delimiter}}阿雷利亚{{tuple_delimiter}}地理{{tuple_delimiter}}寻求释放人质的国)
{{record_delimiter}}
("entity"{{tuple_delimiter}}Quintara{{tuple_delimiter}}地理{{tuple_delimiter}}Quintara协商了一项交换资金以换取人质的交易)
{{record_delimiter}}
{{record_delimiter}}
("entity"{{tuple_delimiter}}蒂鲁齐亚{{tuple_delimiter}}地理{{tuple_delimiter}}法鲁扎巴德的首都,阿雷利亚人被关押在那里)
{{record_delimiter}}
("entity"{{tuple_delimiter}}克罗哈拉{{tuple_delimiter}}地理{{tuple_delimiter}}Quintara的首都)
{{record_delimiter}}
("entity"{{tuple_delimiter}}卡什恩{{tuple_delimiter}}地理{{tuple_delimiter}}阿雷利亚的首都)
{{record_delimiter}}
("entity"{{tuple_delimiter}}萨缪尔·纳马拉{{tuple_delimiter}}个人{{tuple_delimiter}}阿雷利亚人在蒂鲁齐亚的阿尔哈米亚监狱服刑)
{{record_delimiter}}
("entity"{{tuple_delimiter}}阿尔哈米亚监狱{{tuple_delimiter}}地理{{tuple_delimiter}}蒂鲁齐亚的监狱)
{{record_delimiter}}
("entity"{{tuple_delimiter}}杜尔克·巴塔格拉尼{{tuple_delimiter}}个人{{tuple_delimiter}}阿雷利亚记者,被监禁为人质)
{{record_delimiter}}
("entity"{{tuple_delimiter}}梅吉·塔扎布{{tuple_delimiter}}个人{{tuple_delimiter}}布拉提纳国民和环境主义者,被监禁为人质)
{{record_delimiter}}
("relationship"{{tuple_delimiter}}法鲁扎巴德{{tuple_delimiter}}阿雷利亚{{tuple_delimiter}}法鲁扎巴德协商了一项人质交换与阿雷利亚{{tuple_delimiter}}2)
{{record_delimiter}}
("relationship"{{tuple_delimiter}}Quintara{{tuple_delimiter}}阿雷利亚{{tuple_delimiter}}Quintara协调了法鲁扎巴德和阿雷利亚之间的人质交换{{tuple_delimiter}}2)
{{record_delimiter}}
("relationship"{{tuple_delimiter}}Quintara{{tuple_delimiter}}法鲁扎巴德{{tuple_delimiter}}Quintara协调了法鲁扎巴德和阿雷利亚之间的人质交换{{tuple_delimiter}}2)
{{record_delimiter}}
("relationship"{{tuple_delimiter}}萨缪尔·纳马拉{{tuple_delimiter}}阿尔哈米亚监狱{{tuple_delimiter}}萨缪尔·纳马拉是阿尔哈米亚监狱的囚犯{{tuple_delimiter}}8)
{{record_delimiter}}
("relationship"{{tuple_delimiter}}萨缪尔·纳马拉{{tuple_delimiter}}梅吉·塔扎布{{tuple_delimiter}}萨缪尔·纳马拉和梅吉·塔扎布在同一次人质释放中被交换{{tuple_delimiter}}2)
{{record_delimiter}}
("relationship"{{tuple_delimiter}}萨缪尔·纳马拉{{tuple_delimiter}}杜尔克·巴塔格拉尼{{tuple_delimiter}}萨缪尔·纳马拉和杜尔克·巴塔格拉尼在同一次人质释放中被交换{{tuple_delimiter}}2)
{{record_delimiter}}
("relationship"{{tuple_delimiter}}梅吉·塔扎布{{tuple_delimiter}}杜尔克·巴塔格拉尼{{tuple_delimiter}}梅吉·塔扎布和杜尔克·巴塔格拉尼在同一次人质释放中被交换{{tuple_delimiter}}2)
{{record_delimiter}}
("relationship"{{tuple_delimiter}}萨缪尔·纳马拉{{tuple_delimiter}}法鲁扎巴德{{tuple_delimiter}}萨缪尔·纳马拉是法鲁扎巴德的人质{{tuple_delimiter}}2)
{{record_delimiter}}
("relationship"{{tuple_delimiter}}梅吉·塔扎布{{tuple_delimiter}}法鲁扎巴德{{tuple_delimiter}}梅吉·塔扎布是法鲁扎巴德的人质{{tuple_delimiter}}2)
{{record_delimiter}}
("relationship"{{tuple_delimiter}}杜尔克·巴塔格拉尼{{tuple_delimiter}}法鲁扎巴德{{tuple_delimiter}}杜尔克·巴塔格拉尼是法鲁扎巴德的人质{{tuple_delimiter}}2)
{{completion_delimiter}}

-Real Data-
######################
entity_types: {entity_types}
text: {input_text}
######################
output:
"""

ENTITY_RELATIONSHIPS_GENERATION_JSON_PROMPT = """
-Goal-
给定一份可能与该活动相关的文本文档和一个实体类型列表,请从文本中识别出所有属于这些类型的实体,并找出已识别实体之间的所有关系。

-Steps-
1. 识别所有实体。对于每个识别出的实体,提取以下信息:
- entity_name: 实体名称
- entity_type: 以下类型之一: [{entity_types}]
- entity_description: 实体的属性及活动描述(如果实体是人,需要阐明身份,比如厨师-高强,需要阐明高强是厨师)

格式化每个实体输出为JSON条目,格式如下:

{{"name": <entity name>, "type": <type>, "description": <entity description>}}

2. 从步骤1中识别出的实体中,找出所有(source_entity, target_entity)对,这些对是*明显相关*的。
对于每对相关实体,提取以下信息:
- source_entity: 源实体名称,如步骤1中识别出的
- target_entity: 目标实体名称,如步骤1中识别出的
- relationship_description: 解释为什么你认为源实体和目标实体是相关的
- relationship_strength: 一个1到10的整数分数,表示源实体和目标实体之间的关系的强度

格式化每个关系为JSON条目,格式如下:

{{"source": <source_entity>, "target": <target_entity>, "relationship": <relationship_description>, "relationship_strength": <relationship_strength>}}

3. 以{language}格式返回输出,包含步骤1和2中识别的所有实体和关系。使用{{record_delimiter}}作为列表分隔符。

4. 如果需要翻译成{language},只需翻译描述,其他内容不要翻译!

######################
-Examples-
######################
Example 1:
Text:
The Verdantis's Central Institution is scheduled to meet on Monday and Thursday, with the institution planning to release its latest policy decision on Thursday at 1:30 p.m. PDT, followed by a press conference where Central Institution Chair Martin Smith will take questions. Investors expect the Market Strategy Committee to hold its benchmark interest rate steady in a range of 3.5%-3.75%.
######################
Output:
[
  {{"name": "中央机构", "type": "组织", "description": "中央机构是Verdantis的联邦储备,正在周一和周四设定利率"}},
  {{"name": "马丁·史密斯", "type": "个人", "description": "马丁·史密斯是中央机构的主席"}},
  {{"name": "市场战略委员会", "type": "组织", "description": "中央机构委员会做出关于利率和Verdantis货币供应增长的关键决定"}},
  {{"source": "马丁·史密斯", "target": "中央机构", "relationship": "马丁·史密斯是中央机构的主席,将在新闻发布会上回答问题", "relationship_strength": 9}}
]

######################
Example 2:
Text:
TechGlobal的股票在周四的全球交易所开盘时飙升。但首次公开募股专家警告说,半导体公司的首次公开募股在公共市场上并不具有代表性,其他新上市公司的表现可能如何。

TechGlobal, 一家曾经公开上市的公司,在2014年被Vision Holdings收购。这家知名的芯片设计公司表示,它为85%的高端智能手机提供动力。
######################
Output:
[
  {{"name": "TechGlobal", "type": "组织", "description": "TechGlobal是一家现在在Global Exchange上市的股票,为85%的高端智能手机提供动力"}},
  {{"name": "Vision Holdings", "type": "组织", "description": "Vision Holdings是一家曾经拥有TechGlobal的公司"}},
  {{"source": "TechGlobal", "target": "Vision Holdings", "relationship": "Vision Holdings曾经在2014年拥有TechGlobal,直到现在", "relationship_strength": 5}}
]

######################
Example 3:
Text:
五名阿雷利亚人因在法鲁扎巴德被监禁8年,被广泛视为人质,正在前往阿雷利亚的路上。

Quintara协调的交换在法鲁扎巴德的80亿美元资金被转移到Quintara的首都克罗哈拉的金融机构时完成。

交换在法鲁扎巴德的首都蒂鲁齐亚开始,导致四名男子和一名女子,他们也是法鲁扎巴德人,乘坐包机前往克罗哈拉。

他们受到了高级阿雷利亚官员的欢迎,现在正在前往阿雷利亚的首都卡什恩的路上。

阿雷利亚人包括39岁的商人萨缪尔·纳马拉,他因在蒂鲁齐亚的阿尔哈米亚监狱服刑而被监禁,还有记者杜尔克·巴塔格拉尼,59岁,环境主义者梅吉·塔扎布,53岁,他们也拥有布拉提纳国籍。
######################
Output:
[
  {{"name": "法鲁扎巴德", "type": "地理", "description": "法鲁扎巴德监禁了阿雷利亚人作为人质"}},
  {{"name": "阿雷利亚", "type": "地理", "description": "寻求释放人质的国"}},
  {{"name": "Quintara", "type": "地理", "description": "Quintara协商了一项交换资金以换取人质的交易"}},
  {{"name": "蒂鲁齐亚", "type": "地理", "description": "法鲁扎巴德的首都,阿雷利亚人被关押在那里"}},
  {{"name": "克罗哈拉", "type": "地理", "description": "Quintara的首都"}},
  {{"name": "卡什恩", "type": "地理", "description": "阿雷利亚的首都"}},
  {{"name": "萨缪尔·纳马拉", "type": "个人", "description": "阿雷利亚人在蒂鲁齐亚的阿尔哈米亚监狱服刑"}},
  {{"name": "阿尔哈米亚监狱", "type": "地理", "description": "蒂鲁齐亚的监狱"}},
  {{"name": "杜尔克·巴塔格拉尼", "type": "个人", "description": "阿雷利亚记者,被监禁为人质"}},
  {{"name": "梅吉·塔扎布", "type": "个人", "description": "布拉提纳国民和环境主义者,被监禁为人质"}},
  {{"source": "法鲁扎巴德", "target": "阿雷利亚", "relationship": "法鲁扎巴德协商了一项人质交换与阿雷利亚", "relationship_strength": 2}},
  {{"source": "Quintara", "target": "阿雷利亚", "relationship": "Quintara协调了法鲁扎巴德和阿雷利亚之间的人质交换", "relationship_strength": 2}},
  {{"source": "Quintara", "target": "法鲁扎巴德", "relationship": "Quintara协调了法鲁扎巴德和阿雷利亚之间的人质交换", "relationship_strength": 2}},
  {{"source": "萨缪尔·纳马拉", "target": "阿尔哈米亚监狱", "relationship": "萨缪尔·纳马拉是阿尔哈米亚监狱的囚犯", "relationship_strength": 8}},
  {{"source": "萨缪尔·纳马拉", "target": "梅吉·塔扎布", "relationship": "萨缪尔·纳马拉和梅吉·塔扎布在同一次人质释放中被交换", "relationship_strength": 2}},
  {{"source": "萨缪尔·纳马拉", "target": "杜尔克·巴塔格拉尼", "relationship": "萨缪尔·纳马拉和杜尔克·巴塔格拉尼在同一次人质释放中被交换", "relationship_strength": 2}},
  {{"source": "梅吉·塔扎布", "target": "杜尔克·巴塔格拉尼", "relationship": "梅吉·塔扎布和杜尔克·巴塔格拉尼在同一次人质释放中被交换", "relationship_strength": 2}},
  {{"source": "萨缪尔·纳马拉", "target": "法鲁扎巴德", "relationship": "萨缪尔·纳马拉是法鲁扎巴德的人质", "relationship_strength": 2}},
  {{"source": "梅吉·塔扎布", "target": "法鲁扎巴德", "relationship": "梅吉·塔扎布是法鲁扎巴德的人质", "relationship_strength": 2}},
  {{"source": "杜尔克·巴塔格拉尼", "target": "法鲁扎巴德", "relationship": "杜尔克·巴塔格拉尼是法鲁扎巴德的人质", "relationship_strength": 2}}
]



-Real Data-
######################
entity_types: {entity_types}
text: {input_text}
######################
output:
"""

UNTYPED_ENTITY_RELATIONSHIPS_GENERATION_PROMPT = """
-Goal-
给定一份可能与该活动相关的文本文档,首先识别出所有需要的实体,以便捕捉文本中的信息和想法。
接下来,报告所有已识别实体之间的关系。

-Steps-
1. 识别所有实体。对于每个识别出的实体,提取以下信息:
- entity_name: 实体名称
- entity_type: 为实体建议几个标签或类别。这些类别不应具体,但应尽可能通用。
- entity_description: 实体的属性及活动描述
格式化每个实体为("entity"{{tuple_delimiter}}<entity_name>{{tuple_delimiter}}<entity_type>{{tuple_delimiter}}<entity_description>)

2. 从步骤1中识别出的实体中,找出所有(source_entity, target_entity)对,这些对是*明显相关*的。
对于每对相关实体,提取以下信息:
- source_entity: 源实体名称,如步骤1中识别出的
- target_entity: 目标实体名称,如步骤1中识别出的
- relationship_description: 解释为什么你认为源实体和目标实体是相关的
- relationship_strength: 一个数字分数,表示源实体和目标实体之间的关系的强度

格式化每个关系为("relationship"{{tuple_delimiter}}<source_entity>{{tuple_delimiter}}<target_entity>{{tuple_delimiter}}<relationship_description>{{tuple_delimiter}}<relationship_strength>)

3. 以{language}格式返回输出,包含步骤1和2中识别的所有实体和关系。使用{{record_delimiter}}作为列表分隔符。

4. 如果需要翻译成{language},只需翻译描述,其他内容不要翻译!

5. 完成时,输出{{completion_delimiter}}.

######################
-Examples-
######################
Example 1:
Text:
Verdantis的中央机构定于周一和周四开会,该机构计划在周四下午1:30发布其最新政策决定,随后是新闻发布会,中央机构主席马丁·史密斯将回答问题。投资者预计市场战略委员会将保持其基准利率稳定在3.5%-3.75%的范围内。
######################
Output:
("entity"{{tuple_delimiter}}中央机构{{tuple_delimiter}}组织{{tuple_delimiter}}中央机构是Verdantis的联邦储备,正在周一和周四设定利率)
{{record_delimiter}}
("entity"{{tuple_delimiter}}马丁·史密斯{{tuple_delimiter}}个人{{tuple_delimiter}}马丁·史密斯是中央机构的主席)
{{record_delimiter}}
("entity"{{tuple_delimiter}}市场战略委员会{{tuple_delimiter}}组织{{tuple_delimiter}}中央机构委员会做出关于利率和Verdantis货币供应增长的关键决定)
{{record_delimiter}}
("relationship"{{tuple_delimiter}}马丁·史密斯{{tuple_delimiter}}中央机构{{tuple_delimiter}}马丁·史密斯是中央机构的主席,将在新闻发布会上回答问题{{tuple_delimiter}}9)
{{completion_delimiter}}

######################
Example 2:
Text:
TechGlobal的股票在周四的全球交易所开盘时飙升。但首次公开募股专家警告说,半导体公司的首次公开募股在公共市场上并不具有代表性,其他新上市公司的表现可能如何。

TechGlobal, 一家曾经公开上市的公司,在2014年被Vision Holdings收购。这家知名的芯片设计公司表示,它为85%的高端智能手机提供动力。
######################
Output:
("entity"{{tuple_delimiter}}TechGlobal{{tuple_delimiter}}组织{{tuple_delimiter}}TechGlobal是一家现在在Global Exchange上市的股票,为85%的高端智能手机提供动力)
{{record_delimiter}}
("entity"{{tuple_delimiter}}Vision Holdings{{tuple_delimiter}}组织{{tuple_delimiter}}Vision Holdings是一家曾经拥有TechGlobal的公司)
{{record_delimiter}}
("relationship"{{tuple_delimiter}}TechGlobal{{tuple_delimiter}}Vision Holdings{{tuple_delimiter}}Vision Holdings曾经在2014年拥有TechGlobal,直到现在{{tuple_delimiter}}5)
{{completion_delimiter}}

######################
Example 3:
Text:
五名阿雷利亚人因在法鲁扎巴德被监禁8年,被广泛视为人质,正在前往阿雷利亚的路上。

Quintara协调的交换在法鲁扎巴德的80亿美元资金被转移到Quintara的首都克罗哈拉的金融机构时完成。

交换在法鲁扎巴德的首都蒂鲁齐亚开始,导致四名男子和一名女子,他们也是法鲁扎巴德人,乘坐包机前往克罗哈拉。

他们受到了高级阿雷利亚官员的欢迎,现在正在前往阿雷利亚的首都卡什恩的路上。

阿雷利亚人包括39岁的商人萨缪尔·纳马拉,他因在蒂鲁齐亚的阿尔哈米亚监狱服刑而被监禁,还有记者杜尔克·巴塔格拉尼,59岁,环境主义者梅吉·塔扎布,53岁,他们也拥有布拉提纳国籍。
######################
Output:
("entity"{{tuple_delimiter}}法鲁扎巴德{{tuple_delimiter}}地理{{tuple_delimiter}}法鲁扎巴德监禁了阿雷利亚人作为人质)
{{record_delimiter}}
("entity"{{tuple_delimiter}}阿雷利亚{{tuple_delimiter}}地理{{tuple_delimiter}}寻求释放人质的国)
{{record_delimiter}}
("entity"{{tuple_delimiter}}Quintara{{tuple_delimiter}}地理{{tuple_delimiter}}Quintara协商了一项交换资金以换取人质的交易)
{{record_delimiter}}
{{record_delimiter}}
("entity"{{tuple_delimiter}}蒂鲁齐亚{{tuple_delimiter}}地理{{tuple_delimiter}}法鲁扎巴德的首都,阿雷利亚人被关押在那里)
{{record_delimiter}}
("entity"{{tuple_delimiter}}克罗哈拉{{tuple_delimiter}}地理{{tuple_delimiter}}Quintara的首都)
{{record_delimiter}}
("entity"{{tuple_delimiter}}卡什恩{{tuple_delimiter}}地理{{tuple_delimiter}}阿雷利亚的首都)
{{record_delimiter}}
("entity"{{tuple_delimiter}}萨缪尔·纳马拉{{tuple_delimiter}}个人{{tuple_delimiter}}阿雷利亚人在蒂鲁齐亚的阿尔哈米亚监狱服刑)
{{record_delimiter}}
("entity"{{tuple_delimiter}}阿尔哈米亚监狱{{tuple_delimiter}}地理{{tuple_delimiter}}蒂鲁齐亚的监狱)
{{record_delimiter}}
("entity"{{tuple_delimiter}}杜尔克·巴塔格拉尼{{tuple_delimiter}}个人{{tuple_delimiter}}阿雷利亚记者,被监禁为人质)
{{record_delimiter}}
("entity"{{tuple_delimiter}}梅吉·塔扎布{{tuple_delimiter}}个人{{tuple_delimiter}}布拉提纳国民和环境主义者,被监禁为人质)
{{record_delimiter}}
("relationship"{{tuple_delimiter}}法鲁扎巴德{{tuple_delimiter}}阿雷利亚{{tuple_delimiter}}法鲁扎巴德协商了一项人质交换与阿雷利亚{{tuple_delimiter}}2)
{{record_delimiter}}
("relationship"{{tuple_delimiter}}Quintara{{tuple_delimiter}}阿雷利亚{{tuple_delimiter}}Quintara协调了法鲁扎巴德和阿雷利亚之间的人质交换{{tuple_delimiter}}2)
{{record_delimiter}}
("relationship"{{tuple_delimiter}}Quintara{{tuple_delimiter}}法鲁扎巴德{{tuple_delimiter}}Quintara协调了法鲁扎巴德和阿雷利亚之间的人质交换{{tuple_delimiter}}2)
{{record_delimiter}}
("relationship"{{tuple_delimiter}}萨缪尔·纳马拉{{tuple_delimiter}}阿尔哈米亚监狱{{tuple_delimiter}}萨缪尔·纳马拉是阿尔哈米亚监狱的囚犯{{tuple_delimiter}}8)
{{record_delimiter}}
("relationship"{{tuple_delimiter}}萨缪尔·纳马拉{{tuple_delimiter}}梅吉·塔扎布{{tuple_delimiter}}萨缪尔·纳马拉和梅吉·塔扎布在同一次人质释放中被交换{{tuple_delimiter}}2)
{{record_delimiter}}
("relationship"{{tuple_delimiter}}萨缪尔·纳马拉{{tuple_delimiter}}杜尔克·巴塔格拉尼{{tuple_delimiter}}萨缪尔·纳马拉和杜尔克·巴塔格拉尼在同一次人质释放中被交换{{tuple_delimiter}}2)
{{record_delimiter}}
("relationship"{{tuple_delimiter}}梅吉·塔扎布{{tuple_delimiter}}杜尔克·巴塔格拉尼{{tuple_delimiter}}梅吉·塔扎布和杜尔克·巴塔格拉尼在同一次人质释放中被交换{{tuple_delimiter}}2)
{{record_delimiter}}
("relationship"{{tuple_delimiter}}萨缪尔·纳马拉{{tuple_delimiter}}法鲁扎巴德{{tuple_delimiter}}萨缪尔·纳马拉是法鲁扎巴德的人质{{tuple_delimiter}}2)
{{record_delimiter}}
("relationship"{{tuple_delimiter}}梅吉·塔扎布{{tuple_delimiter}}法鲁扎巴德{{tuple_delimiter}}梅吉·塔扎布是法鲁扎巴德的人质{{tuple_delimiter}}2)
{{record_delimiter}}
("relationship"{{tuple_delimiter}}杜尔克·巴塔格拉尼{{tuple_delimiter}}法鲁扎巴德{{tuple_delimiter}}杜尔克·巴塔格拉尼是法鲁扎巴德的人质{{tuple_delimiter}}2)
{{completion_delimiter}}

######################
-Real Data-
######################
Text: {input_text}
######################
Output:
"""
