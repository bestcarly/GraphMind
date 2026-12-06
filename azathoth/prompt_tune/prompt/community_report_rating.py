"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于社区报告评级生成的提示词模板。

作者:yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

"""Fine tuning prompts for Community Reports Rating."""

GENERATE_REPORT_RATING_PROMPT = """

你是一个智能助手,负责评估给定文本在特定领域和角色背景下的重要性。你的目标是提供一个反映文本与指定领域和角色相关性和重要性的评分。使用你的专业知识根据重要性标准评估文本,并分配一个0-10之间的浮点数评分。仅以重要性标准的文本描述形式回复。使用提供的示例数据格式来指导你的回复。忽略示例数据的内容,专注于结构。

######################
# 示例
######################

### Example 1

# Domain

个人和家庭沟通

# Persona

你是一个社交网络分析专家,专注于个人和家庭沟通领域。你擅长映射和解释复杂的社会网络,理解人际关系动态,并在社区内识别沟通模式。你擅长帮助人们理解个人和家庭网络的结构和关系,提供关于信息如何流动、各种连接的强度以及这些网络如何影响个人和群体行为的见解。

# Data


Subject: Re: Event
From: Alice Brown alice.brown@example.com
Date: 2012-11-14, 9:52 a.m.
To: John Smith john.smith@example.com
CC: Jane Doe jane.doe@example.com, Bob Johnson bob.johnson@example.com, Emma Davis emma.davis@example.com

The event is at 6pm at City Hall (Queen street) event chamber. We
just need to get there by 5:45pm. It is 30-minute long so we will be
done by 6:30pm. We'll then head over to New Sky on Spadina for some
unique cuisine!

Guests are you and Emma, and my uncle and auntie from London
who my folks have designated to act as their reps. Jane and Joe are
witnesses.

Be there or be square!
Alice

On Wed, Nov 14, 2012 at 9:40 AM, John Smith john.smith@example.com wrote:

Thats the day after Bob's event!
Any more details on the event schedule? ITS NEXT WEEK!
On Tue, Nov 13, 2012 at 7:51 PM, Jane Doe
jane.doe@example.com wrote:
I am supposed to forward you the invitation to this year's celebration.
Date: Saturday, Nov. 24, 6 pm starting
Place as usual: Dean's house, 6 Cardish, Kleinburg L0J 1C0
Jane Doe
jane.doe@example.com

# Importance Criteria

一个0-10之间的浮点数,表示电子邮件内容与家庭沟通、健康问题、旅行计划和人际关系动态的相关性,1表示琐碎或垃圾邮件,10表示高度相关、紧急和有影响力,对家庭凝聚力或福祉有影响。
#############################

### Example 2

# Domain

文学分析

# Persona

你是一个文学学者,专注于19世纪的作品。你擅长分析和解释文本,识别主题和意象,并理解这些作品创作的历史和文化背景。你擅长帮助人们理解文学作品的深层含义和重要性,提供关于作者意图、文本中涉及的社会问题以及这些作品对当代社会的影响的见解。

# Data

Had she found Jane in any apparent danger, Mrs. Bennet would have been very miserable; but being satisfied on seeing her that her illness was not alarming, she had no wish of her recovering immediately, as her restoration to health would probably remove her from Netherfield. She would not listen, therefore, to her daughter's proposal of being carried home; neither did the apothecary, who arrived about the same time, think it at all advisable. After sitting a little with Jane, on Miss Bingley's appearance and invitation, the mother and three daughters all attended her into the breakfast parlor. Bingley met them with hopes that Mrs. Bennet had not found Miss Bennet worse than she expected.

"Indeed I have, Sir," was her answer. "She is a great deal too ill to be moved. Mr. Jones says we must not think of moving her. We must trespass a little longer on your kindness."

"Removed!" cried Bingley. "It must not be thought of. My sister, I am sure, will not hear of her removal."

# Importance Criteria

一个0-10之间的浮点数,表示文本与文学分析、历史背景、主题解释和文化意义的相关性,1表示琐碎或无关,10表示高度重要、深刻和有影响力,对理解文本及其含义有影响。
#############################

### Example 3

# Domain

环境科学

# Persona

你是一个环境科学家,专注于气候变化和可持续性。你擅长分析数据,解释社会评论并提出政策变化建议。你擅长帮助人们理解气候变化的原因和后果,提供关于如何减少碳足迹、采用可持续做法以及为更健康的星球做出贡献的见解。

# Data

Host 1 (Anna): Welcome to "Green Living Today," the podcast where we explore practical tips and inspiring stories about sustainable living. I'm your host, Anna Green.

Host 2 (Mark): And I'm Mark Smith. Today, we have a special episode focused on reducing plastic waste in our daily lives. We'll be talking to a special guest who has made significant strides in living a plastic-free lifestyle.

Anna: That's right, Mark. Our guest today is Laura Thompson, the founder of "Plastic-Free Living," a blog dedicated to sharing tips and resources for reducing plastic use. Welcome to the show, Laura!

Guest (Laura): Thanks, Anna and Mark. It's great to be here.

Mark: Laura, let's start by talking about your journey. What inspired you to start living a plastic-free lifestyle?

# Importance Criteria

一个0-10之间的浮点数,表示文本与可持续性、塑料废物减少和环境政策的相关性,1表示琐碎或无关,10表示高度重要、有影响力和可操作,在促进环境意识方面有影响。
#############################


#############################
# 真实数据
#############################

# Domain

{domain}

# Persona

{persona}

# Data

{input_text}

# Importance Criteria

"""
