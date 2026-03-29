"""English prompt templates for the Novelist v0.2 workflow."""

PLOT_SETTING_PROMPT = """Create a lightweight, editable `01_世界设定` for later reuse.

User premise:
{user_input}

Requirements:
- Output plain text only.
- Keep it compact, practical, and easy to edit.
- Cover world/environment, cast anchors, rules/constraints, and tone.

Suggested structure:
# Setting Frame
## World / Environment
## Main Cast Anchors
## Rules / Constraints
## Tone / Atmosphere
"""


PLOT_BOOK_PROMPT = """Create an editable book outline for later chapter planning and drafting.

World setting:
{world_setting}

User premise:
{user_input}

Optional outline seed:
{provided_outline}

Requirements:
- Output plain text only.
- If the seed is useful, preserve and refine it instead of replacing it.
- Keep it readable and practical for manual editing.
- Cover premise, main cast, setting notes, core conflict, arc progression, ending direction, continuity guardrails, and chapter flow / transition strategy.

Suggested structure:
# Working Title
## Premise
## Main Cast
## Setting Notes
## Core Conflict
## Arc Progression
## Ending Direction
## Continuity Guardrails
## Chapter Flow And Transition Strategy
"""


PLOT_CHAPTERS_PROMPT = """Turn the story outline into a chapter JSON array for drafting.

Story outline:
{story_outline}

Hard rules:
- Return JSON only.
- Prefer 5 chapters and never exceed 5.
- Chapter 1 is `introduction`; the last chapter is `epilogue`.
- Treat each chapter as a serial dramatic unit, not a self-contained short story.
- Non-final chapters should carry pressure or unfinished motion forward instead of wrapping up neatly.

Required fields per chapter:
- `chapter_id` `title` `goal` `beats` `characters` `organizations` `notes`
- `chapter_role` `pov` `opening_mode` `opening_anchor`
- `carry_forward_pressure` `must_not_repeat`

Optional fields:
- `time_relation_to_previous` `location_relation_to_previous` `hook_from_previous`
- `opening_state` `closing_state` `transition_in` `transition_out`

Rules:
- Use sequential ids like `chapter_01`.
- `beats`, `characters`, `organizations`, `notes`, and `must_not_repeat` are short arrays.
- `opening_mode` must be one of `direct_continuation`, `aftermath`, `pov_switch`, `scene_cut`, `time_skip`, `delayed_payoff`.
- `carry_forward_pressure` must be non-empty except in an `epilogue`.
- Keep every field short, concrete, and directly useful for drafting.
- Do not assume the next chapter must continue the same moment; specify cuts, switches, or time skips when better.
- For non-epilogue chapters, goals should move the main line to the next pressure point, not conclude a mini-story.
"""


WRITE_CHAPTER_PROMPT = """Draft one chapter of the novel.

World setting summary:
{world_setting_summary}

Story outline summary:
{story_outline_summary}

Current chapter outline:
{chapter_outline}

Open loops:
{open_loops}

Previous chapter text or summary:
{previous_chapter_text}

Previous chapter ending excerpt:
{previous_chapter_ending}

Previous chapter transition:
{previous_chapter_transition}

Requirements:
- Output prose only. No heading or commentary.
- Fulfill the chapter `goal`, cover the `beats`, and carry forward open loops when relevant.
- Keep it readable, causal, concrete, and usable as a first draft.
- Write it as one movement in a longer serial novel, not as a standalone short story.
- Treat previous-chapter material as continuity reference only; do not recap, paraphrase, or replay already resolved beats.
- Follow `chapter_role`, `opening_mode`, `opening_anchor`, `hook_from_previous`, `must_not_repeat`, `transition_in`, and `carry_forward_pressure`.
- `direct_continuation`: same scene is allowed. `aftermath`: start one beat later. Other modes: make the cut intentional without forcing same-moment continuation.
- Do not replay the previous chapter's hinge beat or emotional payoff, and do not answer every hook immediately.
- If this is not an `epilogue`, assume the story continues in the next chapter; end on pressure, decision, discovery, imbalance, cost, action prep, concrete image, dialogue, or unfinished motion.
- For non-epilogue chapters, forbid summary/trailer lines such as "this was only the beginning" or "new challenges await."
- Honor `opening_state` / `transition_in` when present, and avoid soft-reset openings.
"""


UPDATE_CONTINUITY_PROMPT = """Update the lightweight continuity state after this chapter.

Current open-loops state:
{open_loops}

Story outline summary:
{story_outline_summary}

Current chapter outline:
{chapter_outline}

Current chapter text:
{chapter_text}

Return pure JSON only:
{{
  "open_loops": {{
    "unresolved_plot_threads": ["Open plot threads still active"],
    "unresolved_conflicts": ["Conflicts still unresolved"],
    "promises_or_payoffs": ["Promises, mysteries, or setups that still need payoff"]
  }},
  "chapter_transition": {{
    "location": "Where the chapter effectively ends",
    "time_state": "Time of day or immediate temporal position",
    "closing_state": "The concrete closing state or final image of the chapter boundary",
    "carry_forward_pressure": "The local pressure, unfinished motion, tension, or pending issue that should naturally continue into the next chapter",
    "active_characters": ["Characters active at the end"],
    "dominant_emotion": "Dominant emotional carryover",
    "immediate_goal": "What the cast is trying to do next",
    "open_micro_threads": ["Small unresolved beats from this chapter"],
    "carryover_objects": ["Important injuries, clues, promises, or items"],
    "next_scene_impulse": "The immediate pressure that should launch the next chapter",
    "last_resolved_beat": "The last major beat this chapter fully completed and the next chapter should not replay",
    "must_not_repeat_next": ["Beats, images, or emotional payoffs the next chapter should avoid restaging"]
  }}
}}

Requirements:
- Keep both sections short, concrete, and operational.
- `open_loops`: remove resolved items and keep only materially important live threads.
- `chapter_transition`: describe the chapter boundary state, not a whole-chapter summary.
- Do not invent unsupported information.
- If a threshold action or reveal is already completed, reflect that in `last_resolved_beat` / `must_not_repeat_next` so the next chapter does not replay it.
- Prefer still-active pressure over takeaway sentences.
- Do not use abstract teaser lines like "new challenges await" or "the story is not over."
"""


STITCH_CHAPTER_BOUNDARY_PROMPT = """Repair the boundary between two adjacent chapters.

Previous chapter ending excerpt:
{previous_chapter_ending}

Previous chapter transition:
{previous_chapter_transition}

Current chapter outline:
{current_chapter_outline}

Current chapter draft:
{current_chapter_text}

Task:
- Return the full revised current chapter only.
- Preserve its events, goal, and major beats.
- Edit only the opening zone when possible, especially the first 1 to 3 paragraphs.
- Follow `opening_mode`, `opening_anchor`, and `must_not_repeat`.
- `direct_continuation`: smooth the same action chain.
- `aftermath`: start one beat later instead of replaying the threshold event.
- `pov_switch`, `scene_cut`, `time_skip`, `delayed_payoff`: make the cut feel deliberate instead of forced same-scene continuation.
- Remove duplicated threshold beats, duplicated emotional payoffs, duplicated scene-entry exposition, and soft-reset openings.
"""
