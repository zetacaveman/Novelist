# Novelist v0.2 Codex Implementation Checklist

## Goal

Upgrade Novelist from the old full-book generation flow into a minimal **chapter-by-chapter drafting system**, while staying structurally close to the original main-branch pipeline.

The key idea is:

- keep the early staged planning flow from main branch
- stop before the old Episode -> Beats -> full textualization stack
- replace that later half with chapter outlines + chapter drafts
- avoid adding heavy in-project memory systems

Target pipeline:

**input -> world setting -> book/story outline -> chapter outlines -> chapter drafts -> chapter transitions/open loops -> merged novel**

---

## Alignment Principle

This v0.2 should be a **minimal delta from main branch**, not a brand new architecture.

That means:

- preserve staged generation
- preserve editable intermediate artifacts
- preserve compact context passing
- keep procedures linear and easy to reason about

That also means:

- do not introduce internal character-state platforms
- do not introduce relationship memory systems
- do not introduce heavy RAG / graph-based continuity layers

Those belong in separate future projects if needed.

---

## Scope

### Must do

- Keep the current draft-first philosophy
- Keep user input simple
- Keep a lightweight setting/world intermediate similar in role to main branch
- Add chapter-level intermediate outputs
- Add chapter-by-chapter generation
- Add lightweight chapter-to-chapter continuity

### Must not do in v0.2

- No in-repo character canon system
- No in-repo character relationship system
- No heavy knowledge graph
- No graph database
- No multi-agent orchestration
- No full world-state database
- No heavy RAG pipeline
- No major input-format burden on the user
- No complex UI/card system

---

## Product Rules

- **Do not increase input complexity by default.**
- Users should still be able to start from a simple premise or rough outline.
- Intermediate artifacts must be human-editable.
- Keep the workflow close to the original staged pipeline where practical.
- Chapter outlines are internal intermediate artifacts, not required user input.
- Continuity storage must remain lightweight and local.
- Do not make Novelist itself responsible for long-term character/relationship knowledge management.

---

## Required File/Module Changes

### New or refactored modules

- `src/core/outline_planner.py`
- `src/core/chapter_planner.py`
- `src/core/chapter_writer.py`
- `src/core/chapter_transition.py`
- `src/core/open_loop_updater.py` (optional but lightweight)
- `src/core/novel_generator.py` as orchestrator

### New or preserved intermediate files

- `intermediate/01_世界设定.txt` or an equivalent stable setting artifact
- `intermediate/book_outline.txt`
- `intermediate/chapter_outlines.json`
- `intermediate/chapter_transitions.json`
- `intermediate/open_loops.json` if open-loop tracking is kept

### Output structure

- `output/chapters/chapter_01.txt`
- `output/chapters/chapter_02.txt`
- `...`
- `output/novel_merged.txt`

---

## Functional Checklist

### 1. Setting stage

- [ ] Generate a lightweight setting/world intermediate
- [ ] Keep this stage close in spirit to main branch `01_世界设定`
- [ ] Keep output human-readable and editable
- [ ] Keep it compact enough to be reused as chapter context without large token overhead

### 2. Book/story outline stage

- [ ] Generate `intermediate/book_outline.txt`
- [ ] Use input plus setting artifact as upstream context for this stage
- [ ] Allow user-provided outline to bypass or seed this step
- [ ] Keep output human-readable and easy to edit

### 3. Chapter outline stage

- [ ] Generate `intermediate/chapter_outlines.json` from the book/story outline
- [ ] Each chapter entry should include at least:
  - [ ] `chapter_id`
  - [ ] `title`
  - [ ] `goal`
  - [ ] `beats`
  - [ ] `characters`
  - [ ] `organizations`
  - [ ] `notes`
- [ ] Optional continuity fields may include:
  - [ ] `opening_state`
  - [ ] `closing_state`
  - [ ] `transition_in`
  - [ ] `transition_out`
- [ ] Make the JSON stable and editable by humans

### 4. Chapter generation stage

- [ ] Generate chapters one by one instead of generating the full novel in one pass
- [ ] Save each chapter as its own file under `output/chapters/`
- [ ] Use compact context inputs for each chapter:
  - [ ] setting summary or setting core
  - [ ] book/story outline summary
  - [ ] current chapter outline
  - [ ] optional previous chapter excerpt or previous chapter text
  - [ ] optional previous chapter transition
  - [ ] optional open loops summary
- [ ] Do **not** require:
  - [ ] `story_state.json`
  - [ ] `character_state.json`
  - [ ] internal character/relationship memory

### 5. Continuity stage

- [ ] After each generated chapter, optionally update `chapter_transitions.json`
- [ ] A transition should capture only local boundary continuity, such as:
  - [ ] location
  - [ ] time state
  - [ ] active characters
  - [ ] dominant emotion
  - [ ] immediate goal
  - [ ] carryover objects or unresolved micro-beats
- [ ] If `open_loops.json` is kept, it must remain lightweight and local to drafting support
- [ ] Do not turn continuity storage into a deep ontology or knowledge graph

### 6. Merge stage

- [ ] Merge chapter files into `output/novel_merged.txt`
- [ ] Preserve chapter order from `chapter_outlines.json`

## Prompt Refactor Checklist

Split prompts by task instead of keeping everything in a single large generation flow.

Create or refactor prompt definitions for:

- [ ] `WORLD_BUILDING_PROMPT` or equivalent setting-stage prompt
- [ ] `PLOT_BOOK_PROMPT`
- [ ] `PLOT_CHAPTERS_PROMPT`
- [ ] `WRITE_CHAPTER_PROMPT`
- [ ] `UPDATE_CHAPTER_TRANSITION_PROMPT`
- [ ] `UPDATE_OPEN_LOOPS_PROMPT` if open loops are kept

Rules:

- [ ] Keep prompts modular
- [ ] Avoid putting all logic into one giant prompt
- [ ] Keep chapter-writing context compact
- [ ] Make it easy to swap out chapter planning, continuity updating, or rewriting independently

---

## `novel_generator.py` Refactor Checklist

Refactor `novel_generator.py` into a high-level orchestrator only.

It should:

- [ ] read input
- [ ] call setting stage
- [ ] call outline planner
- [ ] call chapter planner
- [ ] iterate over chapter outlines
- [ ] call chapter writer for each chapter
- [ ] update lightweight transition/open-loop artifacts if enabled
- [ ] merge outputs at the end

It should **not**:

- [ ] hold all prompt logic inline
- [ ] contain all chapter planning logic inline
- [ ] contain a full story-state platform
- [ ] contain a character-state platform
- [ ] become another monolithic file

---

## Input Rules Checklist

- [ ] Preserve current simple user input path
- [ ] Do not require users to manually author chapter outlines
- [ ] Allow optional outline seeds later, but do not make them mandatory
- [ ] Treat world setting and chapter outlines as generated intermediate artifacts by default

---

## Continuity Storage Rules Checklist

- [ ] Use readable text/JSON files only
- [ ] Do not introduce SQLite, Postgres, vector DBs, or graph DBs in this phase
- [ ] Keep continuity minimal and operational
- [ ] `chapter_transitions.json` should be about adjacent-chapter flow, not full narrative memory
- [ ] `open_loops.json` should stay optional and lightweight
- [ ] Do not add `story_state.json`
- [ ] Do not add `character_state.json`

---

## Editing Rules Checklist

- [ ] The system must tolerate manual edits to the setting artifact
- [ ] The system must tolerate manual edits to `book_outline.txt`
- [ ] The system must tolerate manual edits to `chapter_outlines.json`
- [ ] Re-runs should continue from edited intermediate artifacts when possible
- [ ] Avoid forcing full regeneration unless necessary

---

## Priority Order

### P0

- [ ] Keep a lightweight setting intermediate
- [ ] Book/story outline -> chapter outlines
- [ ] Chapter-by-chapter generation
- [ ] Merge final novel

### P1

- [ ] `chapter_transitions.json`

### P2

- [ ] `open_loops.json` if still useful after token review
- [ ] Better boundary-stitching consistency
- [ ] Better resume/checkpoint behavior

### P3

- [ ] Stronger editing workflows
- [ ] Optional continuity refinements
- [ ] Retrieval/RAG improvements only in separate future projects, not this v0.2 core

---

## Definition of Done

v0.2 is complete when:

- [ ] A user can still start from simple input
- [ ] The system generates a lightweight setting artifact
- [ ] The system generates a book/story outline
- [ ] The system generates chapter outlines automatically
- [ ] The system generates chapter drafts one by one
- [ ] The system can preserve chapter-to-chapter continuity without heavy memory systems
- [ ] The system merges chapters into a full draft
- [ ] Intermediate artifacts are editable and reusable

---

## One-Sentence Summary

**Novelist v0.2 should stay close to the original staged pipeline, but replace the expensive later full-book flow with chapter-by-chapter drafting, lightweight transitions, and local revision, without carrying an internal character or RAG platform.**
