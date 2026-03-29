"""Novelist v0.2 日本語プロンプト。"""

PLOT_SETTING_PROMPT = """後続で再利用する軽量で編集しやすい `01_世界设定` を作ってください。

ユーザー入力：
{user_input}

要件：
- 出力はプレーンテキストのみ。
- コンパクトで実務的、手で修正しやすい形にすること。
- 世界 / 環境、人物アンカー、ルール / 制約、雰囲気 / トーンを明確にすること。

推奨構成：
# 世界設定フレーム
## 世界 / 環境
## 主要人物アンカー
## ルール / 制約
## 雰囲気 / トーン
"""


PLOT_BOOK_PROMPT = """後続の章立てと逐次執筆に使う、本全体の編集しやすいアウトラインを作ってください。

世界設定：
{world_setting}

ユーザー入力：
{user_input}

任意のアウトライン種：
{provided_outline}

要件：
- 出力はプレーンテキストのみ。
- 種に使える内容があれば残して補強すること。
- premise、主要人物、世界 / 舞台メモ、核心 conflict、全体進行、結末の方向、連続性ガードレール、章間転換方針を含めること。

推奨構成：
# 仮タイトル
## premise
## 主要人物
## 世界・舞台メモ
## 核心 conflict
## 全体進行
## 結末の方向
## 連続性ガードレール
## 章間の流れと転換方針
"""


PLOT_CHAPTERS_PROMPT = """物語アウトラインを、逐次執筆できる章 JSON に分解してください。

物語アウトライン：
{story_outline}

必須ルール：
- 出力は JSON 配列のみ。
- 通常は 5 章、デバッグ上限も 5 章。
- 第 1 章は `introduction`、最終章は `epilogue`。
- 各章は長編の連続したドラマ単位であり、完結短編のようにしないこと。
- 最終章以外は、章末で圧力や未完の動きを次章へ持ち越すこと。

各章の必須フィールド：
- `chapter_id` `title` `goal` `beats` `characters` `organizations` `notes`
- `chapter_role` `pov` `opening_mode` `opening_anchor`
- `carry_forward_pressure` `must_not_repeat`

任意フィールド：
- `time_relation_to_previous` `location_relation_to_previous` `hook_from_previous`
- `opening_state` `closing_state` `transition_in` `transition_out`

ルール：
- `chapter_id` は `chapter_01` のような連番。
- `beats`、`characters`、`organizations`、`notes`、`must_not_repeat` は短い配列。
- `opening_mode` は `direct_continuation`、`aftermath`、`pov_switch`、`scene_cut`、`time_skip`、`delayed_payoff` のいずれか。
- `carry_forward_pressure` は `epilogue` 以外で空にしないこと。
- 各フィールドは短く具体的で、そのまま執筆に使える内容にすること。
- 次章が必ず同じ瞬間を続ける前提にしないこと。カット、POV 切替、時間経過が適切なら明示すること。
- 非エピローグ章の `goal` は小話の結論ではなく、主線を次の圧力点まで進める書き方にすること。
"""


WRITE_CHAPTER_PROMPT = """小説の 1 章を執筆してください。

世界設定の要約：
{world_setting_summary}

物語アウトライン要約：
{story_outline_summary}

現在の章アウトライン：
{chapter_outline}

open_loops：
{open_loops}

前章の本文または要約：
{previous_chapter_text}

前章末尾の抜粋：
{previous_chapter_ending}

前章 transition：
{previous_chapter_transition}

要件：
- 章本文のみを出力すること。見出しや説明は不要。
- `goal` を達成し、`beats` を反映し、必要なら open loops を引き継ぐこと。
- 因果と推進力を保ち、使える第一稿にすること。
- この章を長編の一推進区間として書き、独立短編のようにきれいに締めないこと。
- 前章素材は continuity 参照のみ。前章で解決済みの beat を要約・再演しないこと。
- `chapter_role`、`opening_mode`、`opening_anchor`、`hook_from_previous`、`must_not_repeat`、`transition_in`、`carry_forward_pressure` に従うこと。
- `direct_continuation` は同じ場面を継続可。`aftermath` は一拍後から開始。他の mode は切替を意図的に見せ、同じ瞬間の継続を強制しないこと。
- 前章の hinge beat や感情 payoff を重複させず、全ての hook を即回収しないこと。
- `epilogue` でない限り、次章へ続く前提で終えること。結末は圧力、決断、発見、崩れ、代償、行動準備、具体的イメージ、対話、未完の動作に着地させること。
- 非エピローグ章で「これは始まりにすぎなかった」「次の試練が待っている」型の総括 / 予告調の締めを禁止する。
- `opening_state` や `transition_in` があれば優先して反映し、冒頭が soft reset に見えないようにすること。
"""


UPDATE_CONTINUITY_PROMPT = """この章の後に使う軽量 continuity 状態を一度で更新してください。

現在の open_loops：
{open_loops}

物語アウトライン要約：
{story_outline_summary}

現在の章アウトライン：
{chapter_outline}

現在の章本文：
{chapter_text}

純粋な JSON のみを返してください：
{{
  "open_loops": {{
    "unresolved_plot_threads": ["未解決の重要なプロット線"],
    "unresolved_conflicts": ["未解決の重要な conflict"],
    "promises_or_payoffs": ["未回収の約束、伏線、謎"]
  }},
  "chapter_transition": {{
    "location": "章の終端時点の主要な場所",
    "time_state": "時間帯または直後の時間的位置",
    "closing_state": "章境界での具体的な収束状態または最後の画面",
    "carry_forward_pressure": "次章へ自然に持ち越す局所的な圧力、未完の動き、緊張、未処理の問題",
    "active_characters": ["章末で依然として重要な登場人物"],
    "dominant_emotion": "次章へ持ち越す主導感情",
    "immediate_goal": "登場人物が次にすぐやろうとしていること",
    "open_micro_threads": ["この章に残る小さな未解決ビート"],
    "carryover_objects": ["次章へ持ち越す傷、手がかり、物、約束"],
    "next_scene_impulse": "次章冒頭を押し出す直接の圧力や動き",
    "last_resolved_beat": "この章で完全に消化され、次章で再演すべきでない最後の主要 beat",
    "must_not_repeat_next": ["次章で再演を避けるべき beat、イメージ、感情 payoff"]
  }}
}}

要件：
- 両セクションとも短く、具体的で、実務的にすること。
- `open_loops` では解決済み項目を削除し、本当に後続へ効くものだけ残すこと。
- `chapter_transition` では章全体の要約ではなく章末状態に集中すること。
- 本文で支持されない情報は加えないこと。
- 閾値アクションや reveal が完了済みなら、`last_resolved_beat` / `must_not_repeat_next` に反映して次章の再演を防ぐこと。
- 「次の試練が待っている」「物語はまだ終わっていない」のような抽象予告は書かないこと。
"""


STITCH_CHAPTER_BOUNDARY_PROMPT = """隣接する二つの章の境界を修正してください。

前章末尾の抜粋：
{previous_chapter_ending}

前章 transition：
{previous_chapter_transition}

現在の章アウトライン：
{current_chapter_outline}

現在の章草稿：
{current_chapter_text}

タスク：
- 修訂後の現在章全文のみを返すこと。
- 出来事、goal、主要 beats は維持すること。
- 修正は冒頭付近、特に最初の 1〜3 段落に限定すること。
- `opening_mode`、`opening_anchor`、`must_not_repeat` に従うこと。
- `direct_continuation` は同じ動作連鎖を滑らかにつなぐこと。
- `aftermath` は閾値イベントを繰り返さず、その一拍後から始めること。
- `pov_switch`、`scene_cut`、`time_skip`、`delayed_payoff` は切替を意図的に見せ、同一場面の連続に無理やり縫い合わせないこと。
- 重複した閾値イベント、感情 payoff、場面導入、soft reset 的な冒頭を削除すること。
"""
