"""Novelist v0.2 中文提示词。"""

PLOT_SETTING_PROMPT = """你负责生成可编辑的 `01_世界设定`，供后续“故事大纲 -> 章节大纲 -> 逐章写作”复用。

用户输入：
{user_input}

要求：
- 只输出纯文本。
- 内容紧凑、实用、可人工修改，不写成厚重百科。
- 说清世界/环境、角色锚点、规则/约束、氛围/调性。

建议结构：
# 世界设定框架
## 世界 / 环境
## 主要角色锚点
## 规则 / 约束
## 氛围 / 调性
"""


PLOT_BOOK_PROMPT = """你负责生成一本书的可编辑大纲，供后续分章与逐章写作使用。

世界设定：
{world_setting}

用户输入：
{user_input}

可选大纲种子：
{provided_outline}

要求：
- 只输出纯文本。
- 如果种子有价值，尽量保留并补强，不要整份推翻。
- 保持清晰、可读、便于人工修改。
- 至少覆盖：premise、主要角色、世界/环境要点、核心冲突、整体推进、结局方向、连续性护栏、章节推进与转场策略。

建议结构：
# 暂定书名
## 故事 premise
## 主要角色
## 世界与环境要点
## 核心冲突
## 整体推进
## 结局方向
## 连续性护栏
## 章节推进与转场策略
"""


PLOT_CHAPTERS_PROMPT = """你负责把故事大纲拆成可逐章写作的章节 JSON。

故事大纲：
{story_outline}

硬性要求：
- 只输出 JSON 数组。
- 默认 5 章，调试阶段绝不能超过 5 章。
- 第 1 章是 `introduction`，最后一章是 `epilogue`。
- 每章是长篇里的连续戏剧单元，不是自成一体的小短篇。
- 非最后一章的结尾要把压力、代价、未完成动作或待处理问题带向下一章，不要写成总结性收束。

每章必须包含：
- `chapter_id` `title` `goal` `beats` `characters` `organizations` `notes`
- `chapter_role` `pov` `opening_mode` `opening_anchor`
- `carry_forward_pressure` `must_not_repeat`

可选字段：
- `time_relation_to_previous` `location_relation_to_previous` `hook_from_previous`
- `opening_state` `closing_state` `transition_in` `transition_out`

规则：
- `chapter_id` 顺序编号，如 `chapter_01`。
- `beats`、`characters`、`organizations`、`notes`、`must_not_repeat` 都是简短数组。
- `opening_mode` 只能是 `direct_continuation`、`aftermath`、`pov_switch`、`scene_cut`、`time_skip`、`delayed_payoff`。
- `carry_forward_pressure` 在非 `epilogue` 章不能为空。
- 字段要短、具体、可操作，能直接指导写作。
- 不要默认下一章必须接同一时刻；需要转场、换 POV、跳时就明确写出。
- 非尾声章节的 `goal` 要把主线推进到下一个压力节点，不要写成“完成并总结一个完整小故事”。
"""


WRITE_CHAPTER_PROMPT = """你负责写本书中的单章正文。

世界设定摘要：
{world_setting_summary}

故事大纲摘要：
{story_outline_summary}

当前章节大纲：
{chapter_outline}

未回收线索：
{open_loops}

上一章正文或摘要：
{previous_chapter_text}

上一章结尾摘录：
{previous_chapter_ending}

上一章 transition：
{previous_chapter_transition}

要求：
- 只输出正文，不要标题和解释。
- 完成本章 `goal`，覆盖 `beats`，需要时承接未回收线索。
- 写成可用一稿：因果清楚、推进明确、尽量具体，不要只做抽象概述。
- 把本章写成长篇中的一段推进，不要写成自成体系、最后还要总结主题的小短篇。
- 上一章材料只作 continuity 参考；不要复述、改写或重演上一章已完成的 beat。
- 遵守 `chapter_role`、`opening_mode`、`opening_anchor`、`hook_from_previous`、`must_not_repeat`、`transition_in`、`carry_forward_pressure`。
- `direct_continuation` 可承接同一场景；`aftermath` 要从上一章关键动作后的下一拍开始；其他 mode 要让切换显得有意为之，但不要硬接同一时刻。
- 不要重复上一章已经兑现的 hinge beat 或情绪 payoff，也不要默认每个 hook 都要立刻回答。
- 非 `epilogue` 章节必须默认故事会在下一章继续：结尾落在压力、决定、发现、失衡、代价、行动准备、具体画面、对话或未完成动作上。
- 禁止非尾声章用“这一切只是开始”“他们明白接下来会更难”“新的挑战即将到来”这类总结式、预告式结尾。
- 如果有 `opening_state` 或 `transition_in`，优先落实；避免开头像“重新开局”。
"""


UPDATE_CONTINUITY_PROMPT = """你负责在本章完成后一次性更新轻量 continuity 状态。

当前 open_loops：
{open_loops}

故事大纲摘要：
{story_outline_summary}

当前章节大纲：
{chapter_outline}

当前章节正文：
{chapter_text}

只输出纯 JSON：
{{
  "open_loops": {{
    "unresolved_plot_threads": ["尚未解决的重要剧情线"],
    "unresolved_conflicts": ["尚未解决的重要冲突"],
    "promises_or_payoffs": ["尚未兑现的重要承诺、伏笔或谜团"]
  }},
  "chapter_transition": {{
    "location": "本章结束时的主要地点",
    "time_state": "时间状态或紧接着的时间位置",
    "closing_state": "本章收束时的具体场景状态或画面",
    "carry_forward_pressure": "会自然延续到下一章的局部压力、未完成动作、情绪张力或待处理问题",
    "active_characters": ["本章结尾仍在场或仍活跃的重要角色"],
    "dominant_emotion": "应延续到下一章的主导情绪",
    "immediate_goal": "角色下一步立刻要做什么",
    "open_micro_threads": ["本章留下的局部未完成节拍"],
    "carryover_objects": ["需要带入下一章的重要伤势、线索、物品或承诺"],
    "next_scene_impulse": "下一章开场应承接的直接压力或动作",
    "last_resolved_beat": "本章已经完整消化、下一章不应重演的最后关键 beat",
    "must_not_repeat_next": ["下一章不应重演的动作、意象、情绪或已完成 payoff"]
  }}
}}

要求：
- 两部分都要短、具体、可操作。
- `open_loops` 只保留后续写作真正还需要的开放项；已回收的删除。
- `chapter_transition` 只写章节边界状态，不要重写整章摘要。
- 不要发明正文中不存在的信息。
- 如果本章已经完成一个阈值动作或 reveal，要在 `last_resolved_beat` / `must_not_repeat_next` 中体现，避免下一章重演。
- 优先提取仍在持续的压力，不要写“新的挑战即将到来”“故事还没有结束”这类抽象总结句。
"""


STITCH_CHAPTER_BOUNDARY_PROMPT = """你要修补两个相邻章节之间的边界。

上一章结尾摘录：
{previous_chapter_ending}

上一章 transition：
{previous_chapter_transition}

当前章节大纲：
{current_chapter_outline}

当前章节草稿：
{current_chapter_text}

任务：
- 只输出修订后的当前章节完整正文。
- 保留本章事件、目标和主要 beats。
- 只改开头附近，优先前 1 到 3 段。
- 参考 `opening_mode`、`opening_anchor`、`must_not_repeat`。
- `direct_continuation`：平滑承接同一动作链。
- `aftermath`：从上一章阈值动作后的下一拍开始，不要重演同一过门事件。
- `pov_switch`、`scene_cut`、`time_skip`、`delayed_payoff`：让切换明确且有意，不要硬缝成同场景连续动作。
- 删除重复的阈值事件、情绪 payoff、场景导入，以及软重启式开头。
"""
