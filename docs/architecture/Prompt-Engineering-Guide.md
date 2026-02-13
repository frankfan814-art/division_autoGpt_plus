# Prompt Engineering 全局指南

> **版本**: 1.0.0
> **最后更新**: 2026-02-07
> **相关文档**: [PRD](../PRD.md) | [Multi-Agent 架构](./Multi-Agent-Architecture.md) | [RAG 技术方案](./RAG-Technical-Design.md)

---

## 目录

- [1. 总体策略](#1-总体策略)
- [2. Prompt 模板体系](#2-prompt-模板体系)
- [3. 各模块 Prompt 设计](#3-各模块-prompt-设计)
- [4. Few-Shot 样例库](#4-few-shot-样例库)
- [5. 输出格式约束](#5-输出格式约束)
- [6. Token 预算与成本控制](#6-token-预算与成本控制)
- [7. Prompt 版本管理](#7-prompt-版本管理)
- [8. 质量保障与迭代](#8-质量保障与迭代)

---

## 1. 总体策略

### 1.1 设计原则

| 原则 | 描述 | 落地方式 |
|------|------|----------|
| **角色锚定** | 每个 prompt 明确声明 LLM 扮演的角色 | System Prompt 中定义身份与专业领域 |
| **结构化输出** | 所有 LLM 返回必须是可解析的 JSON | 使用 `response_format: json_object` 或 JSON Schema 约束 |
| **上下文分层** | 将上下文按优先级分层注入 | 核心规则 > 当前任务 > 参考设定 > 历史摘要 |
| **最小信息原则** | 只注入当前任务必要的上下文 | 按 token 预算裁剪，优先保留高优先级信息 |
| **可复现性** | 同样输入应产生可控的输出范围 | 控制 temperature，固定 seed（调试时） |
| **防御性设计** | 防止 LLM 产生越界、幻觉内容 | 明确禁止事项，设定格式围栏 |

### 1.2 Prompt 三层结构

所有模块的 prompt 统一采用三层结构：

```
┌─────────────────────────────────────────────────────┐
│  Layer 1: System Prompt（系统层）                     │
│  - 角色定义：你是XX领域专家                           │
│  - 全局约束：禁区清单、风格边界                       │
│  - 输出格式：JSON Schema / 结构约束                   │
│  - 质量标准：评分维度、最低要求                       │
│  ≈ 500-800 tokens，项目生命周期内基本不变             │
├─────────────────────────────────────────────────────┤
│  Layer 2: Context Prompt（上下文层）                   │
│  - RAG 检索结果：相关设定/事实（来自向量库）           │
│  - 滚动摘要：最近 N 章摘要                           │
│  - 人物状态快照：当前涉及角色的状态                   │
│  - 伏笔指令：当前章节需处理的伏笔                     │
│  ≈ 1500-3000 tokens，每次调用动态组装                 │
├─────────────────────────────────────────────────────┤
│  Layer 3: Task Prompt（任务层）                        │
│  - 具体任务描述：本次调用要做什么                     │
│  - 输入参数：章节规格/设定需求等                     │
│  - Few-Shot 样例：1-2 个参考示例                     │
│  - 特殊指令：本次调用的额外约束                       │
│  ≈ 800-1500 tokens，每次调用不同                     │
└─────────────────────────────────────────────────────┘
```

### 1.3 模型选型策略

> **云服务商**：阿里云百炼（DashScope），全系列 Qwen3 模型，兼容 OpenAI SDK 协议。
> **详细模型矩阵与定价**：见 [15-Infrastructure-Model](../technical/15-Infrastructure-Model.md)

| 任务类型 | 主模型 | 降级模型 | Temperature | 原因 |
|---------|--------|---------|-------------|------|
| **基础设定生成** (M01-M07) | qwen3-max | qwen-plus | 0.7-0.9 | 创意性强，需要高质量输出；262K 上下文 |
| **结构规划** (M08-M12) | qwen-plus | qwen-flash | 0.5-0.7 | 逻辑性强，中等创意；1M 上下文，性价比最优 |
| **章节正文生成** (M13) | qwen-plus | qwen-flash | 0.7-0.85 | 大量输出，需控成本；1M 上下文可容纳长章节 |
| **质量审核** (M14) | qwen3-max | qwen-plus | 0.2-0.4 | 判断类任务，低 temperature；旗舰模型准确度高 |
| **事实提取** (M14子任务) | qwen-flash | — | 0.1-0.3 | 信息提取，需精确；轻量模型即可胜任 |
| **摘要生成** (通用) | qwen-flash | — | 0.3-0.5 | 压缩信息，需忠实；低成本高速 |
| **RAG 向量化** | text-embedding-v4 | — | — | 1024 维向量，对中文语义理解优秀 |
| **RAG 重排序** | qwen3-rerank | — | — | 精排检索结果，提升 RAG 准确度 |
| **全引擎降级兜底** | deepseek-v3.2（百炼托管） | — | 同主模型 | 百炼平台可用，128K 上下文 |

---

## 2. Prompt 模板体系

### 2.1 模板文件结构

```
src/prompts/
├── _base/
│   ├── system_role.jinja2          # 通用角色定义模板
│   ├── output_format.jinja2        # 通用输出格式模板
│   ├── restrictions.jinja2         # 通用禁区约束模板
│   └── quality_standards.jinja2    # 通用质量标准模板
├── foundation/                      # 基础设定层 (M01-M07)
│   ├── m01_project_positioning.jinja2
│   ├── m02_story_theme.jinja2
│   ├── m03_world_rules.jinja2
│   ├── m04_cultivation_system.jinja2
│   ├── m05_golden_finger.jinja2
│   ├── m06_artifacts.jinja2
│   └── m07_faction.jinja2
├── planning/                        # 规划层 (M08-M12)
│   ├── m08_timeline.jinja2
│   ├── m09_volume_structure.jinja2
│   ├── m09a_overall_outline.jinja2
│   ├── m10_character_state.jinja2
│   ├── m11_foreshadowing.jinja2
│   └── m12_chapter_spec.jinja2
├── generation/                      # 生成层 (M13-M14)
│   ├── m13_chapter_generation.jinja2
│   ├── m13_chapter_rewrite.jinja2
│   ├── m14_quality_scoring.jinja2
│   ├── m14_consistency_check.jinja2
│   └── m14_fact_extraction.jinja2
├── shared/                          # 共享子模板
│   ├── character_snapshot.jinja2    # 角色状态快照片段
│   ├── foreshadowing_block.jinja2   # 伏笔指令片段
│   ├── rolling_summary.jinja2      # 滚动摘要片段
│   └── retrieved_facts.jinja2      # RAG 检索结果片段
└── few_shot/                        # Few-Shot 样例
    ├── chapter_examples/
    │   ├── battle_scene.md
    │   ├── breakthrough_scene.md
    │   ├── dialogue_scene.md
    │   └── description_scene.md
    ├── setting_examples/
    │   ├── cultivation_example.json
    │   ├── faction_example.json
    │   └── world_rules_example.json
    └── review_examples/
        ├── high_quality.json
        └── low_quality_with_issues.json
```

### 2.2 模板引擎

使用 Jinja2 作为模板引擎，支持条件渲染、循环、继承：

```python
from jinja2 import Environment, FileSystemLoader
from pathlib import Path

class PromptBuilder:
    """Prompt 构建器 — 统一组装三层结构"""

    def __init__(self, template_dir: str = "src/prompts"):
        self.env = Environment(
            loader=FileSystemLoader(template_dir),
            trim_blocks=True,
            lstrip_blocks=True
        )
        self.token_counter = TokenCounter()

    def build(
        self,
        template_name: str,
        context: dict,
        token_budget: int = 6000,
        few_shot_count: int = 1
    ) -> list[dict]:
        """
        构建完整 prompt（OpenAI messages 格式）

        Returns:
            [
                {"role": "system", "content": "..."},
                {"role": "user", "content": "..."}
            ]
        """
        # 1. 渲染 system prompt
        system_content = self._render_system(template_name, context)

        # 2. 计算剩余 token 预算
        system_tokens = self.token_counter.count(system_content)
        remaining = token_budget - system_tokens

        # 3. 渲染上下文层（按优先级裁剪）
        context_content = self._render_context(
            template_name, context, budget=int(remaining * 0.6)
        )

        # 4. 渲染任务层 + few-shot
        task_content = self._render_task(
            template_name, context,
            few_shot_count=few_shot_count,
            budget=remaining - self.token_counter.count(context_content)
        )

        # 5. 组装 user prompt
        user_content = f"{context_content}\n\n---\n\n{task_content}"

        return [
            {"role": "system", "content": system_content},
            {"role": "user", "content": user_content}
        ]

    def _render_system(self, template_name: str, context: dict) -> str:
        """渲染 system prompt"""
        template = self.env.get_template(f"_base/system_role.jinja2")
        base = template.render(**context)

        # 加载模块特定 system 约束
        try:
            module_tpl = self.env.get_template(f"{template_name}")
            module_system = module_tpl.module.system_section  # type: ignore
            return f"{base}\n\n{module_system}"
        except Exception:
            return base

    def _render_context(
        self, template_name: str, context: dict, budget: int
    ) -> str:
        """渲染上下文层，按优先级裁剪到 token 预算内"""
        sections = []

        # 优先级 1：核心规则/禁区
        if context.get("restrictions"):
            tpl = self.env.get_template("_base/restrictions.jinja2")
            sections.append(("restrictions", tpl.render(**context), 1))

        # 优先级 2：RAG 检索结果
        if context.get("retrieved_facts"):
            tpl = self.env.get_template("shared/retrieved_facts.jinja2")
            sections.append(("retrieved_facts", tpl.render(**context), 2))

        # 优先级 3：角色状态快照
        if context.get("character_snapshots"):
            tpl = self.env.get_template("shared/character_snapshot.jinja2")
            sections.append(("characters", tpl.render(**context), 3))

        # 优先级 4：伏笔指令
        if context.get("foreshadowing_instructions"):
            tpl = self.env.get_template("shared/foreshadowing_block.jinja2")
            sections.append(("foreshadowing", tpl.render(**context), 4))

        # 优先级 5：滚动摘要
        if context.get("rolling_summaries"):
            tpl = self.env.get_template("shared/rolling_summary.jinja2")
            sections.append(("summaries", tpl.render(**context), 5))

        # 按优先级裁剪
        return self._fit_to_budget(sections, budget)

    def _render_task(
        self, template_name: str, context: dict,
        few_shot_count: int, budget: int
    ) -> str:
        """渲染任务层 + Few-Shot 样例"""
        template = self.env.get_template(template_name)
        task_section = template.render(**context)

        # 加载 Few-Shot 样例
        if few_shot_count > 0 and context.get("few_shot_category"):
            examples = self._load_few_shot(
                context["few_shot_category"],
                count=few_shot_count,
                budget=budget - self.token_counter.count(task_section)
            )
            return f"{task_section}\n\n## 参考示例\n\n{examples}"

        return task_section

    def _fit_to_budget(
        self, sections: list[tuple[str, str, int]], budget: int
    ) -> str:
        """按优先级从高到低填充，超预算则截断低优先级内容"""
        sections.sort(key=lambda x: x[2])  # 按优先级排序
        result_parts = []
        used_tokens = 0

        for name, content, priority in sections:
            content_tokens = self.token_counter.count(content)
            if used_tokens + content_tokens <= budget:
                result_parts.append(content)
                used_tokens += content_tokens
            else:
                # 尝试截断
                remaining = budget - used_tokens
                if remaining > 200:  # 最少保留 200 tokens 才值得加入
                    truncated = self.token_counter.truncate(content, remaining)
                    result_parts.append(truncated + "\n\n[... 上下文因 token 限制被截断]")
                break

        return "\n\n".join(result_parts)

    def _load_few_shot(
        self, category: str, count: int, budget: int
    ) -> str:
        """加载 Few-Shot 样例"""
        examples_dir = Path(f"src/prompts/few_shot/{category}")
        if not examples_dir.exists():
            return ""

        examples = []
        used = 0
        for f in sorted(examples_dir.iterdir())[:count]:
            content = f.read_text()
            tokens = self.token_counter.count(content)
            if used + tokens <= budget:
                examples.append(f"### 示例: {f.stem}\n\n{content}")
                used += tokens

        return "\n\n---\n\n".join(examples)
```

### 2.3 Token 计数工具

```python
import tiktoken

class TokenCounter:
    """Token 计数与截断工具"""

    def __init__(self, model: str = "gpt-4o-mini"):
        self.encoding = tiktoken.encoding_for_model(model)

    def count(self, text: str) -> int:
        """精确计算 token 数"""
        return len(self.encoding.encode(text))

    def truncate(self, text: str, max_tokens: int) -> str:
        """截断文本到指定 token 数以内"""
        tokens = self.encoding.encode(text)
        if len(tokens) <= max_tokens:
            return text
        return self.encoding.decode(tokens[:max_tokens])

    def estimate_cost(
        self,
        prompt_tokens: int,
        completion_tokens: int,
        model: str = "gpt-4o-mini"
    ) -> float:
        """估算单次调用成本（美元）"""
        pricing = {
            "gpt-4o":       {"input": 2.50 / 1_000_000, "output": 10.00 / 1_000_000},
            "gpt-4o-mini":  {"input": 0.15 / 1_000_000, "output": 0.60 / 1_000_000},
            "deepseek-v3":  {"input": 0.014 / 1_000_000, "output": 0.028 / 1_000_000},  # ≈ ¥0.01/1K
        }
        p = pricing.get(model, pricing["gpt-4o-mini"])
        return prompt_tokens * p["input"] + completion_tokens * p["output"]
```

---

## 3. 各模块 Prompt 设计

### 3.1 M01 — 项目定位

**用途**：根据用户偏好生成完整的项目配置

**System Prompt 片段**：
```
你是一位资深的网络小说策划编辑，擅长根据市场需求和读者画像制定创作计划。
你只输出结构化的 JSON 项目配置，不输出任何解释性文字。
```

**Token 预算**：≈ 2000 (input) + 800 (output) = 2800 tokens

**输入变量**：

| 变量 | 来源 | 必填 | 说明 |
|------|------|------|------|
| `genre` | 用户输入 | 是 | 题材类型 |
| `target_audience` | 用户输入 | 否 | 受众画像 |
| `scale` | 用户输入 | 否 | 篇幅规模 |
| `style_preferences` | 用户输入 | 否 | 风格偏好 |
| `restrictions` | 用户输入 | 否 | 禁区清单 |

**输出 JSON Schema**：
```json
{
  "type": "object",
  "required": ["genre", "targetAudience", "scale", "restrictions", "style"],
  "properties": {
    "genre": {"type": "string"},
    "targetAudience": {
      "type": "object",
      "properties": {
        "ageRange": {"type": "string", "enum": ["13-18","18-35","35+"]},
        "gender": {"type": "string", "enum": ["male","female","all"]},
        "readingHabits": {"type": "string"}
      }
    },
    "scale": {
      "type": "object",
      "properties": {
        "totalChapters": {"type": "integer", "default": 2000},
        "wordsPerChapter": {"type": "integer", "default": 3000},
        "chaptersPerDay": {"type": "integer", "default": 2}
      }
    },
    "restrictions": {
      "type": "object",
      "properties": {
        "political": {"type": "boolean"},
        "religious": {"type": "boolean"},
        "violent": {"type": "boolean"},
        "custom": {"type": "array", "items": {"type": "string"}}
      }
    },
    "style": {
      "type": "object",
      "properties": {
        "tone": {"type": "string"},
        "darkness": {"type": "string"},
        "pace": {"type": "string"}
      }
    }
  }
}
```

---

### 3.2 M02 — 故事母题

**用途**：生成核心母题、冲突结构、主角弧光

**System Prompt 片段**：
```
你是一位资深的网络小说编辑和故事架构专家。
你的任务是根据项目定位设计一套完整的故事母题体系，包括：
核心母题、子母题、情感基调、价值体系、冲突结构。
所有输出必须为严格的 JSON 格式。
```

**Token 预算**：≈ 3000 (input) + 2500 (output) = 5500 tokens

**关键约束**（注入 System Prompt）：
- 核心母题不超过 2 个
- 子母题 2-4 个，权重之和 ≈ 1.0
- 推动力阶段必须覆盖全部 2000 章
- 情感基调四维度均在 0-10 之间

---

### 3.3 M03 — 世界规则

**用途**：生成天地法则、因果规则、空间规则、禁止事项

**Token 预算**：≈ 3500 (input) + 3000 (output) = 6500 tokens

**特殊策略**：
- 分 2 次调用：第一次生成法则框架，第二次细化每条法则
- 第二次调用注入第一次的框架作为上下文

**关键约束**：
- 必须定义 ≥ 6 类规则
- 必须包含"绝对不可能"清单
- 法则之间不能自相矛盾
- 法则需可被 M14 质量审核模块程序化校验

---

### 3.4 M04 — 修炼体系

**用途**：生成境界序列、突破条件、成长节奏表

**Token 预算**：≈ 3000 (input) + 2000 (output) = 5000 tokens

**关键约束**：
- 大境界 ≥ 8 个（覆盖 2000 章）
- 小境界（初/中/后/圆满）细分
- 成长节奏表按章节精确映射
- 境界寿命严格单调递增
- 战力跨度需有量化参考

---

### 3.5 M05 — 金手指

**Token 预算**：≈ 2500 (input) + 1500 (output) = 4000 tokens

**关键约束**：
- 必须有明确代价/限制
- 成长曲线不能破坏 M04 修炼体系平衡
- 觉醒阶段与境界映射一致

---

### 3.6 M06 — 功法法宝

**Token 预算**：≈ 3000 (input) + 2000 (output) = 5000 tokens

**关键约束**：
- 品阶体系与境界对应
- 稀缺性逻辑自洽
- 传承路径可追踪

---

### 3.7 M07 — 势力架构

**Token 预算**：≈ 3000 (input) + 2500 (output) = 5500 tokens

**关键约束**：
- 势力等级、资源、冲突关系完整
- 可映射到主线阶段节点
- 势力间力量平衡可量化

---

### 3.8 M08 — 时间轴

**Token 预算**：≈ 3500 (input) + 2000 (output) = 5500 tokens

**特殊策略**：
- 分段生成：按 500 章一段，共 4 段
- 每段注入前段末尾 3 个事件作为衔接上下文

---

### 3.9 M09 — 分卷结构

**Token 预算**：≈ 3000 (input) + 2000 (output) = 5000 tokens

---

### 3.10 M09a — 整体大纲

**Token 预算**：≈ 4000 (input) + 3000 (output) = 7000 tokens

**特殊策略**：
- 分 3 次调用：全书主线 → 分卷大纲 → 阶段节点快照
- 每次调用注入前一步输出

---

### 3.11 M10 — 人物状态

**用途**：初始化角色状态 / 根据章节内容更新状态

**分两个 prompt**：

**Prompt A — 初始化**：
- Token 预算：≈ 3000 (input) + 1500 (output)
- 输入：`story_core`, `factions`, 角色列表
- 输出：每个角色的初始 `CharacterState`

**Prompt B — 逐章更新**：
- Token 预算：≈ 2000 (input) + 500 (output)
- 输入：当前章节内容、角色当前状态
- 输出：变化的字段 delta（增量更新）

---

### 3.12 M11 — 伏笔系统

**Token 预算**：≈ 3500 (input) + 2000 (output) = 5500 tokens

**关键约束**：
- 伏笔 ID 全局唯一
- 必须标注 plant_chapter 和 planned_resolve_chapter
- 跨卷伏笔占比 ≥ 20%

---

### 3.13 M12 — 章节规格（每章调用）

**Token 预算**：≈ 2500 (input) + 800 (output) = 3300 tokens

**System Prompt 片段**：
```
你是一位小说章节策划专家。根据大纲和当前进度生成本章的详细规格。
输出严格 JSON，不输出任何额外文字。
```

**输入变量**：

| 变量 | 来源 | Token 预估 |
|------|------|-----------|
| `volume_arc` | M09 | ≈ 300 |
| `current_timeline_events` | M08 | ≈ 200 |
| `character_states` | M10（涉及角色） | ≈ 400 |
| `foreshadowing_instructions` | M11 | ≈ 300 |
| `previous_2_chapter_summaries` | 滚动摘要 | ≈ 400 |
| `task_description` | 固定模板 | ≈ 500 |

**输出 JSON Schema**：
```json
{
  "type": "object",
  "required": ["chapterNumber", "title", "plotGoals", "mainConflict",
               "contentRequirements", "foreshadowingInstructions", "constraints"],
  "properties": {
    "chapterNumber": {"type": "integer"},
    "title": {"type": "string", "maxLength": 20},
    "plotGoals": {
      "type": "array",
      "items": {"type": "string"},
      "minItems": 1, "maxItems": 3
    },
    "mainConflict": {"type": "string"},
    "contentRequirements": {
      "type": "object",
      "properties": {
        "wordCount": {
          "type": "object",
          "properties": {
            "target": {"type": "integer", "const": 3000},
            "min": {"type": "integer", "const": 2700},
            "max": {"type": "integer", "const": 3300}
          }
        },
        "keyEvents": {"type": "array", "items": {"type": "string"}},
        "sceneLocations": {"type": "array", "items": {"type": "string"}},
        "involvedCharacters": {"type": "array", "items": {"type": "string"}}
      }
    },
    "foreshadowingInstructions": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "foreshadowingId": {"type": "string"},
          "action": {"type": "string", "enum": ["plant", "hint", "resolve"]},
          "description": {"type": "string"}
        }
      }
    },
    "constraints": {
      "type": "object",
      "properties": {
        "tone": {"type": "string"},
        "pacing": {"type": "string", "enum": ["slow","normal","fast","climax"]},
        "forbidden": {"type": "array", "items": {"type": "string"}}
      }
    },
    "retrievalKeys": {
      "type": "array",
      "items": {"type": "string"},
      "description": "供 M13 做 RAG 检索的关键词"
    }
  }
}
```

---

### 3.14 M13 — 章节正文生成（核心 Prompt，每章调用）

这是整个系统最关键的 prompt，直接决定最终作品质量。

**Token 预算**：≈ 5000 (input) + 3500 (output) = 8500 tokens

**System Prompt**：

```jinja2
你是一位资深网络玄幻小说作家，以下是你必须遵守的创作规范：

## 身份
- 你正在创作一部 {{ total_chapters }} 章的长篇玄幻小说《{{ novel_title }}》
- 当前创作到第 {{ chapter_number }} 章
- 你的文风特点：{{ style_description }}

## 绝对禁止
{% for item in restrictions %}
- ❌ {{ item }}
{% endfor %}

## 质量标准
- 字数要求：{{ word_count_min }}-{{ word_count_max }} 字
- 必须推进剧情，不能原地踏步
- 人物言行必须符合人设
- 不得出现与已知设定矛盾的内容
- 伏笔处理必须按指令执行

## 输出格式
你必须输出以下 JSON 结构：
{
  "title": "章节标题",
  "content": "正文内容（{{ word_count_target }}字左右）",
  "metadata": {
    "emotions": ["本章主要情绪标签"],
    "conflicts": ["本章冲突描述"],
    "foreshadowing": {
      "plant": ["本章新埋的伏笔描述"],
      "resolve": ["本章回收的伏笔描述"]
    }
  },
  "summary": "本章50字摘要（供下一章使用）"
}
```

**User Prompt 组装逻辑**：

```jinja2
## 本章设定上下文

### 世界规则（关键条目）
{% for fact in retrieved_world_rules %}
- {{ fact.content }}
{% endfor %}

### 涉及角色状态
{% for char in involved_characters %}
**{{ char.name }}**
- 境界：{{ char.realm }} · {{ char.sub_realm }}
- 位置：{{ char.location }}
- 目标：{{ char.current_goals | join('、') }}
- 关系：{% for rel in char.key_relationships %}{{ rel.target }}({{ rel.type }}){% endfor %}
- 心理：{{ char.mental_state }}
{% endfor %}

### 前章摘要
{% for summary in previous_summaries %}
第{{ summary.chapter_number }}章：{{ summary.text }}
{% endfor %}

### RAG 检索：相关设定
{% for fact in retrieved_facts %}
[{{ fact.source }}] {{ fact.content }}
{% endfor %}

---

## 本章创作要求

**章节号**：第{{ chapter_number }}章
**章节标题**：{{ chapter_title }}

**剧情目标**：
{% for goal in plot_goals %}
{{ loop.index }}. {{ goal }}
{% endfor %}

**核心冲突**：{{ main_conflict }}

**关键事件**：
{% for event in key_events %}
- {{ event }}
{% endfor %}

**场景地点**：{{ scene_locations | join(' → ') }}

**伏笔指令**：
{% for fs in foreshadowing_instructions %}
- [{{ fs.action | upper }}] {{ fs.description }}{% if fs.foreshadowing_id %} (ID: {{ fs.foreshadowing_id }}){% endif %}
{% endfor %}

**节奏**：{{ pacing }}
**基调**：{{ tone }}

{% if few_shot_example %}
---

## 风格参考

以下是本书前文的一段内容，请保持类似的文风和节奏：

{{ few_shot_example }}
{% endif %}

请开始创作第{{ chapter_number }}章。
```

---

### 3.14a M13 — 两阶段生成 Pipeline（风险消解方案）

> **问题**：单次 LLM 调用生成 3000 字正文，容易出现结构松散、前后矛盾、风格漂移。
> **方案**：拆为 **Stage-1 骨架生成** + **Stage-2 润色扩写** 两个阶段，降低单次调用复杂度。

#### Stage-1：骨架生成（GPT-4o-mini / DeepSeek-V3）

```jinja2
{# stage1_skeleton.jinja2 — 由 M13 ChapterGenerationEngine 调用 #}
## 章节骨架生成

你是一位经验丰富的网文编辑，请为第{{ chapter_number }}章编写结构化骨架。

### 输入

- **章节标题**：{{ chapter_title }}
- **章节大纲**（来自 M12）：
{{ chapter_spec | indent(2) }}

- **当前主要角色状态**：
{% for char in characters %}
  - {{ char.name }}：{{ char.realm }}，位于{{ char.location }}，{{ char.mood }}
{% endfor %}

- **本章需推进的伏笔**：
{% for fs in foreshadowings %}
  - [{{ fs.id }}] {{ fs.summary }}（{{ fs.action }}）
{% endfor %}

### 输出要求

请输出以下 JSON 结构（**不要写正文**）：

```json
{
  "scenes": [
    {
      "scene_id": 1,
      "scene_type": "action | dialogue | inner_monologue | description | transition",
      "summary": "100字以内的场景概要",
      "key_entities": ["实体名1", "实体名2"],
      "word_count_target": 500,
      "tension_level": 0.0-1.0,
      "pov_character": "视角角色名"
    }
  ],
  "chapter_arc": "起承转合中的哪个阶段",
  "cliffhanger_hint": "章末悬念提示（可选）"
}
```

**约束**：
- 场景总数 5-8 个
- 各场景 word_count_target 之和 ≈ {{ target_word_count }}
- tension_level 应呈现波动曲线，不可平坦
```

| 参数 | 值 |
|------|-----|
| model | gpt-4o-mini / deepseek-v3 |
| temperature | 0.7 |
| max_tokens | 2000 |
| 预估成本 | ~$0.05/章 |

#### Stage-2：润色扩写（GPT-4o / Claude 3.5 Sonnet）

```jinja2
{# stage2_polish.jinja2 — 基于骨架生成正文 #}
## 章节正文扩写

你是一位擅长玄幻小说的作家。请根据以下骨架，扩写为完整的章节正文。

### 全局设定提醒

{{ world_rules_summary }}

### 章节骨架

{{ skeleton_json | tojson(indent=2) }}

### 场景扩写指引

{% for scene in skeleton.scenes %}
#### 场景 {{ scene.scene_id }}：{{ scene.summary }}
- **类型**：{{ scene.scene_type }}
- **目标字数**：{{ scene.word_count_target }} 字
- **张力**：{{ scene.tension_level }}
- **视角**：{{ scene.pov_character }}
{% if scene.scene_type == 'action' %}
**写作要点**：动作描写应简洁有力，多用短句，战斗动作需符合角色当前境界能力。
{% elif scene.scene_type == 'dialogue' %}
**写作要点**：对话应体现角色个性差异，避免同质化。辅以微表情和动作描写。
{% elif scene.scene_type == 'inner_monologue' %}
**写作要点**：内心独白应与角色性格和当前处境一致，推进角色成长弧线。
{% endif %}
{% endfor %}

{% if style_reference %}
### 文风参考

{{ style_reference }}
{% endif %}

### 约束
- 总字数 {{ target_word_count }} ± 200 字
- 严禁出现以下 BAN_LIST 中的词汇：{{ ban_list | join('、') }}
- 场景之间使用自然过渡，不要标注"场景1""场景2"
- 章末必须有悬念或情感钩子

请开始创作：
```

| 参数 | 值 |
|------|-----|
| model | gpt-4o / claude-3.5-sonnet |
| temperature | 0.8 |
| max_tokens | 6000 |
| 预估成本 | ~$0.15/章 |

#### 后处理管线

Stage-2 输出的正文会经过以下自动后处理，再进入 M14 审核：

```
正文 → [去重检测] → [修辞优化] → [节奏分析] → [标点校正] → 终稿
         │            │            │            │
         │  相邻段落    │  重复句式    │  句长方差    │  中文标点
         │  相似度>0.85 │  替换为同义  │  是否过于    │  规范化
         │  → 合并/改写  │  表达       │  单调       │
```

| 后处理步骤 | 方法 | 耗时 |
|-----------|------|------|
| 去重检测 | 滑动窗口 + SimHash | <0.5s |
| 修辞优化 | 正则 + 小模型（可选） | <1s |
| 节奏分析 | 句长统计 + 方差检测 | <0.2s |
| 标点校正 | 规则引擎 | <0.1s |

#### 成本对比

| 方案 | 模型 | 成本/章 | 质量 |
|------|------|---------|------|
| 单次生成（旧） | GPT-4o | ~$0.30 | ★★★ |
| 两阶段生成（新） | mini + 4o | ~$0.20 | ★★★★ |
| 两阶段 + 后处理 | mini + 4o + rule | ~$0.21 | ★★★★★ |

> 2000 章总成本：单次 $600 → 两阶段 $400-420，节省约 30%，质量反而更高。

---

### 3.15 M13 — 章节重写 Prompt

当 M14 审核不通过时触发：

```jinja2
## 重写指令

以下是第{{ chapter_number }}章的审核报告，请根据反馈意见重写。

### 原始章节
{{ original_content | truncate(2000) }}

### 审核评分
- 剧情推进：{{ scores.plot }}/30
- 人物塑造：{{ scores.character }}/25
- 文笔流畅：{{ scores.writing }}/20
- 伏笔处理：{{ scores.foreshadowing }}/15
- 节奏控制：{{ scores.pacing }}/10
- **总分：{{ total_score }}/100**（通过线：75）

### 发现问题
{% for issue in issues %}
- [{{ issue.severity | upper }}] {{ issue.description }}
{% endfor %}

### 重写建议
{% for suggestion in suggestions %}
{{ loop.index }}. {{ suggestion }}
{% endfor %}

### 一致性冲突
{% for conflict in conflicts %}
- [{{ conflict.severity | upper }}] {{ conflict.description }}
  → 事实库记录：{{ conflict.fact_record }}
{% endfor %}

请根据以上反馈重写本章，重点修复标记为 CRITICAL 的问题。
保持原有的正确内容不变，只修改有问题的部分。
输出格式与首次生成相同。
```

---

### 3.16 M14 — 质量评分 Prompt

```jinja2
你是一位严格的网络小说质量审核编辑。请评估以下章节的质量。

## 章节信息
- 章节号：第{{ chapter_number }}章
- 标题：{{ title }}

## 章节规格（预期）
{{ chapter_spec | tojson(indent=2) }}

## 章节正文
{{ content }}

## 评分维度与权重

请按以下维度严格评分（0-10分制）：

1. **剧情推进**（权重30%）：
   - 是否有实质性进展？
   - 是否符合章节规格中的剧情目标？
   - 冲突是否合理推进？

2. **人物塑造**（权重25%）：
   - 人物言行是否符合人设？
   - 角色是否有发展/变化？
   - 对话是否有区分度？

3. **文笔流畅**（权重20%）：
   - 语句是否通顺？
   - 描写是否生动？
   - 是否有病句/重复？

4. **伏笔处理**（权重15%）：
   - 是否按指令埋设/回收伏笔？
   - 伏笔描写是否自然？

5. **节奏控制**（权重10%）：
   - 字数是否达标？
   - 节奏是否与规格一致？
   - 是否有注水/跳跃？

## 输出格式

```json
{
  "scores": {
    "plot": {"score": 8, "maxScore": 10, "weight": 0.30, "details": "评分理由"},
    "character": {"score": 7, "maxScore": 10, "weight": 0.25, "details": "评分理由"},
    "writing": {"score": 7, "maxScore": 10, "weight": 0.20, "details": "评分理由"},
    "foreshadowing": {"score": 8, "maxScore": 10, "weight": 0.15, "details": "评分理由"},
    "pacing": {"score": 7, "maxScore": 10, "weight": 0.10, "details": "评分理由"}
  },
  "totalScore": 75.5,
  "issues": [
    {"severity": "critical|major|minor", "description": "问题描述", "location": "正文中的大致位置"}
  ],
  "suggestions": ["改进建议1", "改进建议2"],
  "decision": "pass|rewrite|manual_review"
}
```

**评分逻辑**：`totalScore = Σ(score * weight * 10)`，满分100。
```

---

### 3.17 M14 — 一致性校验 Prompt

```jinja2
你是一位严格的事实核查员。请检查以下章节内容是否与已知设定/事实冲突。

## 章节正文
{{ content }}

## 事实库关键记录
{% for fact in relevant_facts %}
- [{{ fact.type }}][Ch.{{ fact.chapter }}] {{ fact.content }}
{% endfor %}

## 校验规则
1. 角色境界：不能低于最后记录的境界
2. 角色生死：已死亡角色不能无故出现
3. 地理位置：同章内位移应合理
4. 功法能力：角色使用的能力必须在已学列表内
5. 势力关系：敌对势力不能无故友好
6. 物品归属：已使用的消耗品不能再次出现
7. 时间线：因果关系不能倒置
8. 人物性格：性格突变需有剧情铺垫

## 输出格式

```json
{
  "totalFactsChecked": 30,
  "conflicts": [
    {
      "ruleId": "CR-001",
      "severity": "critical|major|minor",
      "description": "冲突描述",
      "chapterText": "正文中的相关文字",
      "factRecord": "事实库中的记录",
      "suggestion": "修正建议"
    }
  ],
  "newFacts": [
    {
      "type": "character_state|location|event|item|relationship",
      "content": "新事实描述",
      "entities": ["涉及实体"]
    }
  ],
  "conflictRate": 0.033
}
```
```

---

### 3.18 M14 — 事实提取 Prompt

```jinja2
你是一位信息提取专家。请从以下章节中提取所有需要记录到事实库的信息。

## 第{{ chapter_number }}章正文
{{ content }}

## 提取类型
1. **角色状态变化**：境界提升/下降、受伤/恢复、获得新能力
2. **角色位置变化**：角色移动到新地点
3. **角色关系变化**：结盟/敌对/师徒/仇人等关系变动
4. **新出现物品/功法**：首次出现的法宝、功法、丹药等
5. **新出现地点**：首次出现的地名
6. **重要事件**：对后续剧情有影响的事件
7. **角色死亡/离场**：角色退出故事

## 输出格式

```json
{
  "facts": [
    {
      "type": "character_realm_change|character_location|character_relationship|new_item|new_location|event|character_death",
      "content": "事实描述",
      "entities": ["涉及实体名称"],
      "chapter": {{ chapter_number }},
      "importance": "high|medium|low"
    }
  ]
}
```

## 注意事项
- 只提取明确发生的事实，不推测
- 每条事实要简洁明了（≤50字）
- 标注关联实体名称以便检索
```

---

## 4. Few-Shot 样例库

### 4.1 样例选取策略

| 场景 | 样例选取方式 | 数量 |
|------|-------------|------|
| **章节生成（M13）** | 从已通过审核的本书章节中选取最相似场景的章节 | 1 段（≈500字） |
| **设定生成（M01-M07）** | 预设的高质量设定样例 | 1 个完整 JSON |
| **质量审核（M14）** | 一个高分样例 + 一个低分样例 | 2 个 |
| **重写（M13 rewrite）** | 不使用 few-shot | 0 |

### 4.2 章节生成 Few-Shot 分类

按场景类型维护样例库，每类保留 3-5 个高质量片段：

| 场景类型 | 文件 | 描述 | 典型字数 |
|---------|------|------|---------|
| **战斗场景** | `battle_scene.md` | 高燃战斗描写，招式对决 | 500-800字 |
| **突破场景** | `breakthrough_scene.md` | 境界突破、感悟大道 | 400-600字 |
| **对话场景** | `dialogue_scene.md` | 人物对话、信息透露 | 300-500字 |
| **描写场景** | `description_scene.md` | 环境描写、宏大叙事 | 400-600字 |
| **悬念场景** | `suspense_scene.md` | 伏笔铺设、悬念制造 | 300-500字 |
| **情感场景** | `emotion_scene.md` | 离别、重逢、感悟 | 300-500字 |

**样例匹配逻辑**：

```python
def select_few_shot(chapter_spec: ChapterSpec) -> str | None:
    """根据章节规格选择最匹配的 few-shot 样例"""
    # 1. 从章节规格中推断场景类型
    scene_type = infer_scene_type(chapter_spec)

    # 2. 如果已有足够多的高质量本书章节（≥50章），优先从本书选取
    if approved_chapters_count >= 50:
        similar_chapter = find_most_similar_approved_chapter(
            chapter_spec, top_k=1
        )
        if similar_chapter and similar_chapter.quality_score >= 80:
            return extract_best_paragraph(similar_chapter, max_chars=800)

    # 3. 否则从预设样例库选取
    return load_preset_example(scene_type)

def infer_scene_type(spec: ChapterSpec) -> str:
    """从章节规格推断主要场景类型"""
    keywords = {
        "battle": ["战斗", "对决", "攻击", "防御", "招式"],
        "breakthrough": ["突破", "领悟", "晋升", "渡劫", "境界"],
        "dialogue": ["对话", "谈判", "商议", "争论", "告知"],
        "description": ["探索", "抵达", "发现", "观察", "描写"],
        "suspense": ["伏笔", "线索", "暗示", "预兆", "悬疑"],
        "emotion": ["离别", "重逢", "感悟", "悲伤", "喜悦"],
    }
    text = " ".join(spec.plot_goals + spec.key_events)
    scores = {k: sum(1 for kw in v if kw in text) for k, v in keywords.items()}
    return max(scores, key=scores.get) if max(scores.values()) > 0 else "dialogue"
```

### 4.3 Few-Shot 样例示例

#### 战斗场景样例 (`battle_scene.md`)

```markdown
萧炎双目猛然一睁，漆黑瞳孔之中，一抹火焰倒映。

「轰！」

磅礴的斗气自他体内涌出，宛如火山喷发。他左脚猛然一踏，地面顿时龟裂开来，
身形化作一道火红残影，直扑而去。

"异火莲花！"

手掌翻转之间，一朵绿色与白色交缠的莲花缓缓凝聚。莲花绽放的瞬间，
方圆百丈内的温度骤然飙升，空气都在扭曲。

对面那黑袍老者瞳孔猛缩，他能清楚感受到这一击的恐怖。急忙催动全身斗气，
一道漆黑光幕凝聚在身前。

两者碰撞——

无声。

只有那一瞬间的死寂，紧接着便是撕裂天地般的爆鸣。冲击波向四方席卷，
将周围的巨石尽数震碎成齑粉。

黑袍老者一声闷哼，身形倒飞出去，嘴角溢出一缕鲜血。
```

---

## 5. 输出格式约束

### 5.1 JSON 输出保障策略

| 策略层级 | 方法 | 适用场景 |
|---------|------|---------|
| **L1 — API 层** | 使用 `response_format: { type: "json_object" }` | OpenAI 模型 |
| **L2 — Prompt 层** | 在 system prompt 中明确声明"只输出 JSON" | 所有模型 |
| **L3 — Schema 层** | 提供完整 JSON Schema 作为输出约束 | 关键输出 |
| **L4 — 解析层** | 正则提取 `{...}` / `[...]`，多次重试 | 兜底 |
| **L5 — 降级层** | 非结构化输出时用第二次 LLM 调用做格式转换 | 极端情况 |

### 5.2 输出解析器

```python
import json
import re
from typing import TypeVar, Type
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)

class OutputParser:
    """LLM 输出解析器"""

    @staticmethod
    def parse_json(raw: str, schema: Type[T] | None = None) -> dict | T:
        """
        解析 LLM 返回的 JSON，带容错处理

        策略：
        1. 直接 json.loads
        2. 提取 ```json ... ``` 代码块
        3. 正则提取最外层 { }
        4. 修复常见 JSON 错误（尾逗号、单引号）
        """
        # 策略 1：直接解析
        try:
            data = json.loads(raw)
            return schema.model_validate(data) if schema else data
        except json.JSONDecodeError:
            pass

        # 策略 2：提取代码块
        code_block = re.search(r"```(?:json)?\s*\n(.*?)\n```", raw, re.DOTALL)
        if code_block:
            try:
                data = json.loads(code_block.group(1))
                return schema.model_validate(data) if schema else data
            except json.JSONDecodeError:
                pass

        # 策略 3：正则提取
        json_match = re.search(r"\{.*\}", raw, re.DOTALL)
        if json_match:
            try:
                data = json.loads(json_match.group())
                return schema.model_validate(data) if schema else data
            except json.JSONDecodeError:
                pass

        # 策略 4：修复常见错误
        fixed = raw
        fixed = re.sub(r",\s*([}\]])", r"\1", fixed)  # 尾逗号
        fixed = fixed.replace("'", '"')  # 单引号
        try:
            data = json.loads(fixed)
            return schema.model_validate(data) if schema else data
        except json.JSONDecodeError:
            pass

        raise ValueError(f"Failed to parse JSON from LLM output: {raw[:200]}...")
```

### 5.3 章节正文特殊处理

章节正文（M13 输出的 `content` 字段）是纯文本，需要额外处理：

```python
class ChapterContentValidator:
    """章节正文验证器"""

    def validate(self, content: str, spec: dict) -> list[str]:
        errors = []

        # 1. 字数检查
        char_count = len(content)
        if char_count < spec["wordCount"]["min"]:
            errors.append(f"字数不足：{char_count} < {spec['wordCount']['min']}")
        if char_count > spec["wordCount"]["max"]:
            errors.append(f"字数超标：{char_count} > {spec['wordCount']['max']}")

        # 2. 禁区关键词检查
        for keyword in spec.get("forbidden", []):
            if keyword in content:
                errors.append(f"包含禁区关键词：{keyword}")

        # 3. 基础格式检查
        if not content.strip():
            errors.append("正文为空")

        # 4. 段落检查（至少 5 个段落）
        paragraphs = [p for p in content.split("\n") if p.strip()]
        if len(paragraphs) < 5:
            errors.append(f"段落过少：{len(paragraphs)} < 5")

        return errors
```

---

## 6. Token 预算与成本控制

### 6.1 每章 Token 预算明细

以下为**单章生成全流程**的 token 消耗预算（使用 GPT-4o-mini）：

| 步骤 | 模块 | Input Tokens | Output Tokens | 调用次数 | 小计 Tokens |
|------|------|-------------|---------------|---------|------------|
| 生成章节规格 | M12 | 2,500 | 800 | 1 | 3,300 |
| 生成章节正文 | M13 | 5,000 | 3,500 | 1 | 8,500 |
| 质量评分 | M14 | 4,000 | 500 | 1 | 4,500 |
| 一致性校验 | M14 | 4,000 | 400 | 1 | 4,400 |
| 事实提取 | M14 | 3,500 | 300 | 1 | 3,800 |
| 摘要生成 | 通用 | 3,500 | 200 | 1 | 3,700 |
| **正常路径合计** | | **22,500** | **5,700** | **6** | **28,200** |
| 重写（如触发） | M13 | 6,000 | 3,500 | 0-3 | 0-28,500 |

### 6.2 单章成本测算

| 模型 | 正常路径成本 | 含1次重写成本 | 含3次重写成本 |
|------|------------|-------------|-------------|
| **GPT-4o-mini** | $0.0068 | $0.0092 | $0.0140 |
| **GPT-4o** | $0.1133 | $0.1508 | $0.2258 |
| **DeepSeek-V3** | $0.0005 | $0.0007 | $0.0010 |

**混合策略（推荐）**：
- M12/M13/摘要：GPT-4o-mini
- M14 评分：GPT-4o（质量要求高）
- M14 事实提取/一致性：GPT-4o-mini

| 混合策略 | 正常路径成本 | 含1次重写 |
|---------|------------|----------|
| **推荐方案** | $0.0190 | $0.0250 |

> ✅ **结论**：推荐方案下单章成本 ≈ $0.02-0.03，**远低于 PRD 目标 $0.5**。即使全部使用 GPT-4o 也只需 $0.15/章。原 PRD 中 $7.20 的测算应为早期估算偏高。

### 6.3 2000 章总成本预估

| 方案 | 单章 | 2000章 | 含30%重写率 |
|------|------|--------|------------|
| 全 GPT-4o-mini | $0.007 | $14 | $18 |
| 混合推荐 | $0.019 | $38 | $49 |
| 全 GPT-4o | $0.113 | $226 | $294 |
| 全 DeepSeek-V3 | $0.0005 | $1 | $1.3 |

### 6.4 Token 超限防御

```python
class TokenBudgetGuard:
    """Token 预算守卫"""

    def __init__(self, counter: TokenCounter):
        self.counter = counter

    def enforce(
        self,
        messages: list[dict],
        max_input_tokens: int,
        model: str
    ) -> list[dict]:
        """
        确保 prompt 不超 token 限制

        策略：
        1. 计算当前 token 数
        2. 若超限，逐步裁剪低优先级内容
        3. 若仍超限，截断最长的 user message
        """
        total = sum(self.counter.count(m["content"]) for m in messages)

        if total <= max_input_tokens:
            return messages

        # 裁剪策略：缩短 user message 中的上下文部分
        user_msg = next(m for m in messages if m["role"] == "user")
        overflow = total - max_input_tokens

        # 标记优先级（从尾部开始裁剪）
        sections = user_msg["content"].split("\n---\n")
        while overflow > 0 and len(sections) > 1:
            removed = sections.pop()
            overflow -= self.counter.count(removed)

        user_msg["content"] = "\n---\n".join(sections)

        return messages
```

---

## 7. Prompt 版本管理

### 7.1 版本策略

| 项目 | 规则 |
|------|------|
| **版本号** | SemVer: `MAJOR.MINOR.PATCH`（如 `1.2.3`） |
| **MAJOR** | 输出 JSON Schema 变更、字段增删 |
| **MINOR** | 新增约束、调整措辞、增加 few-shot |
| **PATCH** | 修复 typo、微调温度/token 参数 |
| **存储** | 所有版本的 prompt 模板存入 Git 版本控制 |
| **标签** | 每个正式版本打 Git Tag: `prompt-v1.2.3` |
| **回滚** | 支持按版本号回滚到任意历史 prompt |

### 7.2 Prompt 注册表

```python
from dataclasses import dataclass
from datetime import datetime

@dataclass
class PromptVersion:
    """Prompt 版本记录"""
    module_id: str           # 如 "m13_chapter_generation"
    version: str             # 如 "1.2.3"
    template_path: str       # 模板文件路径
    model: str               # 推荐模型
    temperature: float       # 推荐温度
    max_input_tokens: int    # 输入 token 上限
    max_output_tokens: int   # 输出 token 上限
    json_schema: dict | None # 输出 JSON Schema
    changelog: str           # 变更说明
    created_at: datetime
    is_active: bool          # 是否为当前激活版本

class PromptRegistry:
    """Prompt 版本注册表"""

    def __init__(self, db_session):
        self.db = db_session

    def get_active(self, module_id: str) -> PromptVersion:
        """获取指定模块的激活 prompt 版本"""
        return self.db.query(PromptVersion).filter(
            PromptVersion.module_id == module_id,
            PromptVersion.is_active == True
        ).one()

    def register(self, version: PromptVersion) -> None:
        """注册新版本"""
        # 停用旧版本
        self.db.query(PromptVersion).filter(
            PromptVersion.module_id == version.module_id,
            PromptVersion.is_active == True
        ).update({"is_active": False})

        version.is_active = True
        self.db.add(version)
        self.db.commit()

    def rollback(self, module_id: str, target_version: str) -> None:
        """回滚到指定版本"""
        self.db.query(PromptVersion).filter(
            PromptVersion.module_id == module_id,
            PromptVersion.is_active == True
        ).update({"is_active": False})

        self.db.query(PromptVersion).filter(
            PromptVersion.module_id == module_id,
            PromptVersion.version == target_version
        ).update({"is_active": True})

        self.db.commit()

    def list_versions(self, module_id: str) -> list[PromptVersion]:
        """列出某模块所有历史版本"""
        return self.db.query(PromptVersion).filter(
            PromptVersion.module_id == module_id
        ).order_by(PromptVersion.created_at.desc()).all()
```

### 7.3 A/B 测试支持

```python
class PromptABTester:
    """Prompt A/B 测试器"""

    def __init__(self, registry: PromptRegistry):
        self.registry = registry

    def create_experiment(
        self,
        module_id: str,
        variant_a: str,    # 版本号 A
        variant_b: str,    # 版本号 B
        traffic_split: float = 0.5,  # A 的流量比例
        sample_size: int = 20        # 目标样本数
    ) -> str:
        """创建 A/B 测试实验"""
        experiment_id = f"exp_{module_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        # 存储实验配置...
        return experiment_id

    def select_variant(self, experiment_id: str) -> str:
        """根据流量分配选择变体"""
        import random
        experiment = self._load_experiment(experiment_id)
        return experiment["variant_a"] if random.random() < experiment["traffic_split"] else experiment["variant_b"]

    def record_result(
        self,
        experiment_id: str,
        variant: str,
        quality_score: float,
        cost: float,
        latency_ms: int
    ) -> None:
        """记录实验结果"""
        # 存储到实验结果表...
        pass

    def analyze(self, experiment_id: str) -> dict:
        """分析实验结果"""
        # 统计 A/B 两组的平均质量分、成本、延迟
        # 进行显著性检验
        pass
```

---

## 8. 质量保障与迭代

### 8.1 Prompt 评测流程

```
                    ┌──────────────┐
                    │  修改 Prompt  │
                    └──────┬───────┘
                           ▼
                    ┌──────────────┐
                    │  离线评测     │
                    │  (10章样本)   │
                    └──────┬───────┘
                           ▼
                    ┌──────────────┐
              ┌──── │  质量达标？   │ ────┐
              │NO   └──────────────┘     │YES
              ▼                           ▼
    ┌──────────────┐              ┌──────────────┐
    │  分析问题     │              │  灰度发布     │
    │  调整 Prompt  │              │  (A/B 20章)  │
    └──────────────┘              └──────┬───────┘
                                         ▼
                                  ┌──────────────┐
                            ┌──── │  指标优于旧版?│ ────┐
                            │NO   └──────────────┘     │YES
                            ▼                           ▼
                     ┌──────────┐              ┌──────────────┐
                     │  回滚     │              │  全量发布     │
                     └──────────┘              └──────────────┘
```

### 8.2 常见问题与调优策略

| 问题 | 症状 | 调优方向 |
|------|------|---------|
| **输出不稳定** | 同一输入多次调用结果差异大 | 降低 temperature (→0.3)，增加 few-shot |
| **JSON 解析失败** | LLM 输出非法 JSON | 使用 `response_format: json_object`，加强格式围栏 |
| **内容过短** | 正文 < 2700 字 | 在 prompt 中多次强调字数，增加段落要求 |
| **设定冲突** | 正文与事实库矛盾 | 增加 RAG 检索条目数，在 prompt 中显式列出关键设定 |
| **文风漂移** | 后期章节文风变化 | 增加风格参考段落（few-shot），固定 system prompt |
| **水文/重复** | 大段无意义描写 | 在 prompt 中要求"每段必须推进剧情或刻画人物" |
| **伏笔遗漏** | 伏笔指令未执行 | 将伏笔指令格式改为醒目标记 `[MUST-DO]`，审核时检查 |
| **过度发挥** | 角色做出超设定行为 | 在角色快照中明确"绝对不会做的事" |
| **成本超标** | token 消耗超预算 | 压缩上下文，减少 RAG 条目，用更便宜模型 |

### 8.3 Prompt 变更审核清单

任何 prompt 的 MAJOR/MINOR 变更必须满足：

- [ ] 离线评测 ≥ 10 章样本，质量分不低于变更前
- [ ] JSON 输出解析成功率 ≥ 99%
- [ ] 单章平均 token 消耗不超过预算 ×1.1
- [ ] 不引入新的 critical 一致性冲突
- [ ] 更新 prompt 注册表版本号和 changelog
- [ ] 更新本文档对应模块的 Token 预算表

---

## 附录 A — 通用 System Prompt 模板

```jinja2
{# _base/system_role.jinja2 #}

你是「{{ novel_title }}」创作系统的 {{ role_name }}。

## 项目信息
- 作品名称：{{ novel_title }}
- 题材类型：{{ genre }}
- 总章数：{{ total_chapters }}
- 当前进度：第 {{ current_chapter }} 章

## 全局约束
{% for rule in global_rules %}
- {{ rule }}
{% endfor %}

## 禁区清单
{% for item in restrictions %}
- ❌ 禁止：{{ item }}
{% endfor %}

## 输出规范
- 所有输出必须为合法 JSON
- 不要输出解释性文字、前言或总结
- 不要输出 markdown 代码块标记
```

## 附录 B — 共享上下文子模板

```jinja2
{# shared/character_snapshot.jinja2 #}

### 涉及角色状态

{% for char in character_snapshots %}
**{{ char.name }}** ({{ char.role }})
| 属性 | 值 |
|------|-----|
| 境界 | {{ char.realm }} · {{ char.sub_realm }} |
| 位置 | {{ char.location }} |
| 状态 | {{ char.health_status }} |
| 目标 | {{ char.current_goals | join('、') }} |
| 心理 | {{ char.mental_state }} |
{% if char.key_relationships %}
| 关键关系 | {% for rel in char.key_relationships %}{{ rel.target }}({{ rel.type }}){% if not loop.last %}、{% endif %}{% endfor %} |
{% endif %}

{% endfor %}
```

```jinja2
{# shared/rolling_summary.jinja2 #}

### 前文摘要（最近{{ previous_summaries | length }}章）

{% for s in previous_summaries %}
**第{{ s.chapter_number }}章**：{{ s.text }}
{% endfor %}
```

```jinja2
{# shared/foreshadowing_block.jinja2 #}

### 伏笔指令

{% for fs in foreshadowing_instructions %}
{% if fs.action == "plant" %}
🌱 **[埋设]** {{ fs.description }}{% if fs.id %} (ID: {{ fs.id }}){% endif %}
{% elif fs.action == "hint" %}
💡 **[暗示]** {{ fs.description }}{% if fs.id %} (ID: {{ fs.id }}){% endif %}
{% elif fs.action == "resolve" %}
🎯 **[回收]** {{ fs.description }}{% if fs.id %} (ID: {{ fs.id }}){% endif %}
{% endif %}
{% endfor %}
```

```jinja2
{# shared/retrieved_facts.jinja2 #}

### 相关设定（RAG 检索结果）

{% for fact in retrieved_facts %}
- [{{ fact.source_module }}{% if fact.chapter %} Ch.{{ fact.chapter }}{% endif %}] {{ fact.content }}
{% endfor %}
```
