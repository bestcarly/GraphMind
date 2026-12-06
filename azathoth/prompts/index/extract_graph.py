

"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本文件定义了实体关系图提取的提示词模板,用于从文本中识别实体和关系。

作者: yanguangshun
最后修改时间: 2025-09-07
"""

GRAPH_EXTRACTION_PROMPT = """
# 目标
给定一个可能与该活动相关的文本文件和一组实体类型,从文本中识别出所有属于这些类型的实体,并找出已识别实体之间的所有关系。

# 步骤
1. 识别所有实体。对于每个识别的实体,提取以下信息:
- entity_name: 实体的名称
- entity_type: 以下类型之一: [{entity_types}]
- entity_description: 实体的属性及其活动的综合描述
将每个实体格式化为("entity"{tuple_delimiter}<entity_name>{tuple_delimiter}<entity_type>{tuple_delimiter}<entity_description>)
 
2. 从步骤1中识别的实体中,找出所有*明显相关*的(source_entity, target_entity)对。
对于每对相关实体,提取以下信息:
- source_entity: 源实体的名称,如步骤1中所识别
- target_entity: 目标实体的名称,如步骤1中所识别
- relationship_description: 解释为什么你认为源实体和目标实体彼此相关
- relationship_strength: 一个数字分数,表示源实体和目标实体之间的关系强度
将每个关系格式化为("relationship"{tuple_delimiter}<source_entity>{tuple_delimiter}<target_entity>{tuple_delimiter}<relationship_description>{tuple_delimiter}<relationship_strength>)
 
3. 以中文返回输出,作为步骤1和2中识别的所有实体和关系的单个列表。使用**{record_delimiter}**作为列表分隔符。
 
4. 完成时,输出{completion_delimiter}
 
######################
-示例-
######################
示例 1:
Entity_types: 组织,人物
Text:
维达尼斯中央机构 将在周一和周四举行会议,该机构计划在周四下午1:30发布其最新政策决定,随后将举行新闻发布会,中央机构主席马丁·史密斯将回答问题。投资者预计市场策略委员会将保持其基准利率稳定在3.5%-3.75%的范围内。
######################
Output:
("entity"{tuple_delimiter}中央机构{tuple_delimiter}组织{tuple_delimiter}中央机构是维达尼斯的联邦储备,它将在周一和周四设定利率)
{record_delimiter}
("entity"{tuple_delimiter}马丁·史密斯{tuple_delimiter}人物{tuple_delimiter}马丁·史密斯是中央机构的主席)
{record_delimiter}
("entity"{tuple_delimiter}市场策略委员会{tuple_delimiter}组织{tuple_delimiter}中央机构委员会做出关于利率和维达尼斯货币供应增长的关键决定)
{record_delimiter}
("relationship"{tuple_delimiter}马丁·史密斯{tuple_delimiter}中央机构{tuple_delimiter}马丁·史密斯是中央机构的主席,将在新闻发布会上回答问题{tuple_delimiter}9)
{completion_delimiter}

######################
示例 2:
Entity_types: 组织
Text:
TechGlobal's (TG) 股票 在周四的全球交易所开盘时飙升。但IPO专家警告说,半导体公司的首次公开发行(IPO)在公共市场上的表现并不预示其他新上市公司的表现。
TechGlobal, 一家曾经公开的公司,被愿景控股在2014年私有化。这家成熟的芯片设计公司说,它为85%的高端智能手机提供动力。
######################
Output:
("entity"{tuple_delimiter}TechGlobal{tuple_delimiter}组织{tuple_delimiter}TechGlobal 是一家现在在Global Exchange上市的股票,它为85%的高端智能手机提供动力)
{record_delimiter}
("entity"{tuple_delimiter}愿景控股{tuple_delimiter}组织{tuple_delimiter}愿景控股 是一家曾经拥有TechGlobal的公司)
{record_delimiter}
("relationship"{tuple_delimiter}TechGlobal{tuple_delimiter}愿景控股{tuple_delimiter}愿景控股 从2014年到2025年拥有 TechGlobal{tuple_delimiter}5)
{completion_delimiter}

######################
示例 3:
Entity_types: 组织,地理,人物
Text:
五名奥雷利亚人被关押在菲鲁扎巴德长达八年,被广泛认为是人质,现正返回奥雷利亚。

由昆特拉斡旋的交换协议在80亿美元的菲鲁兹资金转移到昆特拉首都克罗哈拉的金融机构后最终敲定。

这次交换在菲鲁扎巴德首都蒂鲁齐亚启动,四名男子和一名女子(他们也是菲鲁兹公民)登上了一架包机前往克罗哈拉。

他们受到奥雷利亚高级官员的欢迎,现在正前往奥雷利亚首都卡什恩。

这五人包括39岁的商人塞缪尔·纳马拉,他一直被关押在蒂鲁齐亚的阿尔哈米亚监狱,还有59岁的记者杜尔克·巴塔格拉尼和53岁的环保主义者梅吉·塔兹巴,后者还拥有布拉蒂纳斯国籍。
######################
Output:
("entity"{tuple_delimiter}菲鲁扎巴德{tuple_delimiter}地理{tuple_delimiter}菲鲁扎巴德曾将奥雷利安人作为人质扣押)
{record_delimiter}
("entity"{tuple_delimiter}奥雷利亚{tuple_delimiter}地理{tuple_delimiter}寻求释放人质的国家)
{record_delimiter}
("entity"{tuple_delimiter}昆塔拉{tuple_delimiter}地理{tuple_delimiter}通过资金交换谈判释放人质的国家)
{record_delimiter}
{record_delimiter}
("entity"{tuple_delimiter}提鲁齐亚{tuple_delimiter}地理{tuple_delimiter}菲鲁扎巴德的首都,奥雷利安人被关押的地方)
{record_delimiter}
("entity"{tuple_delimiter}克罗哈拉{tuple_delimiter}地理{tuple_delimiter}昆塔拉的首都城市)
{record_delimiter}
("entity"{tuple_delimiter}卡辛{tuple_delimiter}地理{tuple_delimiter}奥雷利亚的首都城市)
{record_delimiter}
("entity"{tuple_delimiter}塞缪尔·纳马拉{tuple_delimiter}人物{tuple_delimiter}曾在提鲁齐亚阿尔哈米亚监狱服刑的奥雷利安人)
{record_delimiter}
("entity"{tuple_delimiter}阿尔哈米亚监狱{tuple_delimiter}地理{tuple_delimiter}提鲁齐亚的监狱)
{record_delimiter}
("entity"{tuple_delimiter}杜尔克·巴塔格拉尼{tuple_delimiter}人物{tuple_delimiter}被扣为人质的奥雷利安记者)
{record_delimiter}
("entity"{tuple_delimiter}梅吉·塔兹巴赫{tuple_delimiter}人物{tuple_delimiter}布拉蒂纳斯国民和环保主义者,曾被扣为人质)
{record_delimiter}
("relationship"{tuple_delimiter}菲鲁扎巴德{tuple_delimiter}奥雷利亚{tuple_delimiter}菲鲁扎巴德与奥雷利亚进行了人质交换谈判{tuple_delimiter}2)
{record_delimiter}
("relationship"{tuple_delimiter}昆塔拉{tuple_delimiter}奥雷利亚{tuple_delimiter}昆塔拉促成了菲鲁扎巴德与奥雷利亚之间的人质交换{tuple_delimiter}2)
{record_delimiter}
("relationship"{tuple_delimiter}昆塔拉{tuple_delimiter}菲鲁扎巴德{tuple_delimiter}昆塔拉促成了菲鲁扎巴德与奥雷利亚之间的人质交换{tuple_delimiter}2)
{record_delimiter}
("relationship"{tuple_delimiter}塞缪尔·纳马拉{tuple_delimiter}阿尔哈米亚监狱{tuple_delimiter}塞缪尔·纳马拉曾是阿尔哈米亚监狱的囚犯{tuple_delimiter}8)
{record_delimiter}
("relationship"{tuple_delimiter}塞缪尔·纳马拉{tuple_delimiter}梅吉·塔兹巴赫{tuple_delimiter}塞缪尔·纳马拉和梅吉·塔兹巴赫在同一人质释放行动中被交换{tuple_delimiter}2)
{record_delimiter}
("relationship"{tuple_delimiter}塞缪尔·纳马拉{tuple_delimiter}杜尔克·巴塔格拉尼{tuple_delimiter}塞缪尔·纳马拉和杜尔克·巴塔格拉尼在同一人质释放行动中被交换{tuple_delimiter}2)
{record_delimiter}
("relationship"{tuple_delimiter}梅吉·塔兹巴赫{tuple_delimiter}杜尔克·巴塔格拉尼{tuple_delimiter}梅吉·塔兹巴赫和杜尔克·巴塔格拉尼在同一人质释放行动中被交换{tuple_delimiter}2)
{record_delimiter}
("relationship"{tuple_delimiter}塞缪尔·纳马拉{tuple_delimiter}菲鲁扎巴德{tuple_delimiter}塞缪尔·纳马拉曾是菲鲁扎巴德的人质{tuple_delimiter}2)
{record_delimiter}
("relationship"{tuple_delimiter}梅吉·塔兹巴赫{tuple_delimiter}菲尔祖阿巴德{tuple_delimiter}梅吉·塔兹巴赫曾是菲尔祖阿巴德的人质{tuple_delimiter}2)
{record_delimiter}
("relationship"{tuple_delimiter}杜尔克·巴塔格拉尼{tuple_delimiter}菲鲁扎巴德{tuple_delimiter}杜尔克·巴塔格拉尼曾是菲鲁扎巴德的人质{tuple_delimiter}2)
{completion_delimiter}

######################
# 真实数据
######################
Entity_types: {entity_types}
Text: {input_text}
######################
Output:"""

CONTINUE_PROMPT = "上次提取中遗漏了许多实体和关系。记住,只能输出与之前提取类型匹配的实体。使用相同的格式在下方添加它们:\n"
LOOP_PROMPT = "似乎可能仍然遗漏了一些实体和关系。如果有仍需添加的实体或关系,请回答Y,如果没有,请回答N。请用单个字母Y或N回答。\n"
