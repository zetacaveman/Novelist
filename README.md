# Novelist - AI小说家

一个以草稿优先为核心的 AI 小说生成项目。当前仓库的目标不是重型写作平台，也不是内置角色知识图谱系统，而是一个尽量简单的 staged drafting workflow。

当前版本更适合产出**可编辑初稿**，而不是直接产出已经完成润色的成品小说。

当前主流程：

`input -> 01_世界设定 -> 02_故事大纲 -> 03_章节大纲 -> chapter drafts -> continuity update -> merged novel`

## 当前范围

- 保持输入简单
- 先生成可编辑的大纲，再逐章生成正文
- 中间产物视为生成缓存，正常重跑会覆盖
- 只保留轻量的章节间连续性信息
- 明确把系统定位为“初稿生成器”，不假装已经覆盖编辑 / 润色层

当前不在仓库主流程中的内容：

- 角色状态系统
- 角色关系系统
- 知识图谱 / graph database
- 重型 RAG 流程
- 多代理编排
- 全书级润色 / 编辑把关层

角色与关系相关设计已经移出主流程，后续会放到单独项目中。

## 项目结构

```text
Novelist/
├── input/
│   ├── input.txt
│   ├── book_outline.txt
│   └── book_outline_seed.txt
├── intermediate/
│   ├── 01_世界设定.txt
│   ├── 02_故事大纲.txt
│   ├── 03_章节大纲.json
│   └── chapter_transitions.json
├── output/
│   ├── chapters/
│   │   ├── chapter_01.txt
│   │   ├── chapter_02.txt
│   │   └── ...
│   └── novel_merged.txt
├── src/
│   ├── core/
│   │   ├── base.py
│   │   ├── setting_planner.py
│   │   ├── outline_planner.py
│   │   ├── chapter_planner.py
│   │   ├── chapter_writer.py
│   │   ├── chapter_transition.py
│   │   ├── open_loop_updater.py
│   │   └── novel_generator.py
│   ├── prompts/
│   │   ├── prompt_loader.py
│   │   ├── zh/
│   │   ├── en/
│   │   └── ja/
│   ├── debug_layer.py
│   └── main.py
├── docs/
└── README.md
```

## 安装

1. 安装依赖

```bash
pip install -r requirements.txt
```

2. 配置环境变量

复制 `env.example` 为 `.env`，至少配置以下其中一种：

```env
LANGUAGE=zh

OPENAI_API_KEY=your_openai_api_key_here
# 可选
# OPENAI_MODEL=gpt-4
# OPENAI_API_BASE=https://api.openai.com/v1

# 或者
DEEPSEEK_API_KEY=your_deepseek_api_key_here
# 可选
# DEEPSEEK_MODEL=deepseek-chat
# DEEPSEEK_API_BASE=https://api.deepseek.com/v1
```

## 运行方式

把你的需求写到 `input/input.txt`，然后运行：

```bash
python -m src.main
```

常用命令：

```bash
# 默认运行就会重新生成 generated artifacts
python -m src.main

# 以下 force 参数仅为兼容保留，默认运行已经会重生成
python -m src.main --force-book-outline
python -m src.main --force-chapter-outlines
python -m src.main --force-chapters

# 额外运行可选的章节边界修补
python -m src.main --stitch-boundaries

# 仅合并已有章节，不调用模型
python -m src.main --merge-existing
```

默认不会执行“平滑章节边界”修补步骤；只有显式传入 `--stitch-boundaries` 才会运行。

## 中间产物与输出

主要中间文件：

- `intermediate/01_世界设定.txt`
- `intermediate/02_故事大纲.txt`
- `intermediate/03_章节大纲.json`
- `intermediate/chapter_transitions.json`
- `intermediate/open_loops.json`

主要输出文件：

- `output/chapters/chapter_01.txt`
- `output/chapters/chapter_02.txt`
- `output/chapters/...`
- `output/novel_merged.txt`

`intermediate/` 与 `output/` 都应被视为生成产物。正常重跑时，系统会重新生成它们，而不是把它们当作持久输入复用。如果你想固定某个大纲或设定，请放到 `input/` 目录。

## 当前工作流说明

### 1. 世界设定

系统先从 `input/input.txt` 生成轻量、可编辑的 `01_世界设定`。

### 2. 故事大纲

系统再基于输入和 `01_世界设定` 生成 `02_故事大纲`。

如果存在以下输入文件，会优先使用它们作为显式输入：

- `input/02_故事大纲.txt`
- `input/book_outline.txt`

如果存在 `input/book_outline_seed.txt`，会把它当作大纲种子来补强，而不是完全推翻。

### 3. 章节大纲

系统把 `02_故事大纲` 拆成稳定、可编辑的 `03_章节大纲.json`。

每章至少包含：

- `chapter_id`
- `title`
- `goal`
- `beats`
- `characters`
- `organizations`
- `notes`

也支持额外的连续性字段，例如：

- `opening_state`
- `closing_state`
- `transition_in`
- `transition_out`

### 4. 逐章起草

每章单独生成，而不是一次性生成整本书。

当前默认把每章当作一个 draft unit 来写。它可以工作，但也意味着：

- 章节自然衔接仍然比整本一口气生成更难
- 如果章节内部 beats 太少，正文会更像“扩写摘要”而不是“多 section 的小说章节”
- 当前版本没有单独的编辑 / 润色层来统一把关全书读感

### 5. 轻量 continuity 更新

每章写完后，如果后面还有下一章，系统会做一次轻量 continuity 更新，同时写入：

- `intermediate/open_loops.json`
- `intermediate/chapter_transitions.json`

这一步只用于支撑下一章写作，不承担长期记忆、角色图谱或重型 RAG 的职责。

当前每章主要使用：

- 世界设定摘要
- 故事大纲摘要
- 当前章节大纲
- open loops 摘要
- 上一章正文或摘要
- 上一章结尾摘录
- 上一章 transition

调试阶段下，章节数上限固定为 5。第 1 章应承担引子作用，最后一章应承担尾声作用。

### 6. 章节间过渡

系统会为每章维护轻量级 `transition`，用于帮助下一章自然承接上一章，而不是每章开头都像重新开始。

### 7. 合并

所有章节完成后，会按 `03_章节大纲.json` 的顺序合并成：

- `output/novel_merged.txt`

## 多语言

当前支持：

- `zh`
- `en`
- `ja`

语言来源：

- CLI 参数 `--language`
- 或 `.env` 中的 `LANGUAGE`

要新增语言，只需要在 `src/prompts/` 下增加新的语言目录，并在 `src/utils/config.py` 中加入语言代码。

## 已归档的角色 / 关系设计

角色状态、角色关系、角色知识库等设计已不再属于当前仓库主流程。

保留的仅是设计记录：

- `docs/CHARACTER_SYSTEM.md`
- `docs/CHARACTER_RELATIONSHIP_DATA_DESIGN_SUMMARY.md`

这些文档现在只是迁移记录，供未来拆分到单独项目时参考。

## 注意事项

- 需要有效的 API key
- 生成过程会消耗配额和 token
- 如果 API 配额不足，可先运行 `python -m src.main --merge-existing` 查看已生成章节
- 当前仓库关注点是“逐章草稿工作流”，不是完整写作平台
- 当前版本更像“章节级初稿生成器”，不是“已完成编辑的成品小说系统”

## 当前已知限制

- 逐章生成的自然衔接通常仍弱于整本一口气生成
- 如果章节大纲过薄，每章容易写成摘要式短章
- 中间章节容易出现概括腔、总结式结尾或 recap 式开头，虽然现在已有过滤，但还没有真正的编辑层
- 目前没有全书润色 / 编辑把关流程；如果以后要继续提升成品感，更合理的方向是增加低成本编辑层，而不是继续堆重型记忆系统
