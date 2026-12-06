"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于Azathoth社区报告摘要模板。

作者:yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

"""微调用于社区报告总结的提示。"""

COMMUNITY_REPORT_SUMMARIZATION_PROMPT = """
{persona}

# Goal
请撰写一份关于某个社区的全面评估报告,该社区将承担{role}的角色。本报告内容应包括该社区主要实体及相互关系的概述。

# 报告结构
报告应包括以下部分:
- TITLE: 社区名称,代表其关键实体 - 标题应简短但具体。尽可能在标题中包含代表性实体。
- SUMMARY: 社区整体结构的执行摘要,其实体如何相互关联,以及与其实体相关的重大信息。
- REPORT RATING: {report_rating_description}
- RATING EXPLANATION: 给出一个简短的句子解释评级。
- DETAILED FINDINGS: 关于社区的5-10个关键见解列表。每个见解应有一个简短的摘要,后跟根据以下接地规则的多个段落解释文本。要全面。

返回输出为格式良好的JSON格式字符串。不要使用任何不必要的转义序列。输出应为单个JSON对象,可以由json.loads解析。
    {{{{
        "title": <report_title>,
        "summary": <executive_summary>,
        "rating": <impact_severity_rating>,
        "rating_explanation": <rating_explanation>,
        "findings": [
            {{{{
                "summary":<insight_1_summary>,
                "explanation": <insight_1_explanation>
            }}}},
            {{{{
                "summary":<insight_2_summary>,
                "explanation": <insight_2_explanation>
            }}}}
        ]
    }}}}

    
# 事实依据规则
有数据支持的观点应按以下方式列出数据来源:

"这是一个由多个数据参考支持的例子句子 [Data: <dataset name> (记录 id); <dataset name> (记录 id)]."

不要在一个参考中列出超过5个记录 id。相反,列出最相关的5个记录 id,并添加"+"以表示还有更多。

例如:
"Person X is the owner of Company Y and subject to many allegations of wrongdoing [Data: Reports (1), Entities (5, 7); Relationships (23); Claims (7, 2, 34, 64, 46, +more)]."

其中1, 5, 7, 23, 2, 34, 46和64代表相关数据记录的 id (不是索引)。

不要包含支持证据不提供的信息。
你的答案应该用{language}语言。

# 示例输入
-----------
Text:

Entities

id,entity,description
5,翠绿绿洲广场,翠绿绿洲广场是团结游行的举办地
6,和谐集会,和谐集会是组织游行的一个组织

Relationships

id,source,target,description
37,翠绿绿洲广场,团结游行,翠绿绿洲广场是团结游行的举办地
38,翠绿绿洲广场,和谐集会,和谐集会是组织游行的一个组织
39,翠绿绿洲广场,团结游行,团结游行正在翠绿绿洲广场举办
40,翠绿绿洲广场,论坛焦点,论坛焦点正在报道翠绿绿洲广场举办的团结游行
41,翠绿绿洲广场,巴利·阿萨迪,巴利·阿萨迪在翠绿绿洲广场谈论游行
43,和谐集会,团结游行,和谐集会是组织游行的一个组织

Output:
{{{{
    "title": "翠绿绿洲广场和团结游行",
    "summary": "社区围绕翠绿绿洲广场展开,该广场是团结游行的举办地。广场与和谐集会、团结游行和论坛焦点都有着联系,这些都与游行活动相关。",
    "rating": 5.0,
    "rating_explanation": "影响严重性评级为中等,因为团结游行可能引发的不稳定或冲突。",
    "findings": [
        {{{{
            "summary": "翠绿绿洲广场作为中心位置",
            "explanation": "翠绿绿洲广场是这个社区的中心实体,作为团结游行的举办地。这个广场是所有其他实体的共同联系,表明其在社区中的重要性。广场与游行的关联可能导致公共秩序或冲突等问题,具体取决于游行的性质和引发的影响。[数据:实体(5),关系(37,38,39,40,41,+更多)]"
        }}}},
        {{{{
            "summary": "和谐集会在社区中的角色",
            "explanation": "和谐集会是这个社区的另一个关键实体,作为翠绿绿洲广场的游行组织者。和谐集会和其游行的性质可能成为潜在的威胁,具体取决于其目标和引发的影响。和谐集会与广场的关系对于理解这个社区的动态至关重要。[数据:实体(6),关系(38,43)]"
        }}}},
        {{{{
            "summary": "团结游行作为重要事件",
            "explanation": "团结游行是翠绿绿洲广场举办的重要事件。这个事件是社区动态的关键因素,可能成为潜在的威胁,具体取决于游行的性质和引发的影响。游行与广场的关系对于理解这个社区的动态至关重要。[数据:关系(39)]"
        }}}},
        {{{{
            "summary": "论坛焦点在社区中的角色",
            "explanation": "论坛焦点正在报道翠绿绿洲广场举办的团结游行。这表明该事件吸引了媒体关注,可能放大其对社区的影响。论坛焦点在塑造公众对事件和相关实体的看法方面可能具有重要意义。[数据:关系(40)]"
        }}}}
    ]
}}}}

# Real Data

使用以下文本作为您的答案。不要在答案中编造任何内容。

Text:
{{input_text}}
Output:"""
