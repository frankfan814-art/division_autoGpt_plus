# 实现指南

## 1.1 技术选型

| 组件 | 技术选型 | 版本 |
|------|----------|------|
| 语言 | Python | 3.11+ |
| 框架 | FastAPI | 0.109+ |
| LLM | OpenAI/DeepSeek | - |

---

## 1.2 目录结构

```
src/engines/chapter-generation/
├── __init__.py           # 引擎入口
├── core.py              # ChapterGenerationEngine（两阶段调度）
├── skeleton.py          # Stage1SkeletonGenerator
├── polisher.py          # Stage2Polisher
├── post_processor.py    # PostProcessor（去重/修辞/节奏/标点）
├── style_selector.py    # StyleReferenceSelector
├── models.py            # 数据模型（ChapterSkeleton, ChapterDraft 等）
├── prompts/
│   ├── stage1_skeleton.jinja2
│   └── stage2_polish.jinja2
├── api.py               # API接口
├── config.py            # GenerationConfig
└── tests/
    ├── __init__.py
    ├── test_core.py
    ├── test_skeleton.py
    ├── test_polisher.py
    ├── test_post_processor.py
    └── test_api.py
```

---

## 1.3 核心类设计

### ChapterGenerationEngine

```python
class ChapterGenerationEngine(BaseEngine):
    """章节生成引擎 — 两阶段 Pipeline

    生成流程：
    Stage-1  骨架生成（GPT-4o-mini / DeepSeek-V3, temp=0.7）
             → 输出 JSON 骨架（5-8 个场景、张力曲线、悬念提示）
    Stage-2  润色扩写（GPT-4o / Claude 3.5 Sonnet, temp=0.8）
             → 基于骨架输出 3000 字正文
    Post     后处理管线（去重 → 修辞 → 节奏 → 标点）
             → 输出终稿，交 M14 双轨校验

    参考文档：
    - Prompt 模板 → Prompt-Engineering-Guide.md § 3.14a
    - 校验流程 → M14 implementation.md § DualTrackValidator
    """

    def __init__(self, config: GenerationConfig):
        super().__init__()
        self.config = config
        self.skeleton_gen = Stage1SkeletonGenerator(config)
        self.polisher = Stage2Polisher(config)
        self.post_processor = PostProcessor(config)
        self.style_selector = StyleReferenceSelector(config)

    async def execute(self, task: EngineTask) -> EngineResult:
        content = await self.generate_chapter(task.input)
        return EngineResult(success=True, output=content)

    async def generate_chapter(
        self, input_data: ChapterGenerationInput
    ) -> ChapterContent:
        """完整两阶段生成流程"""

        # 0. 检索上下文（利用三级记忆架构）
        context = await self._retrieve_context(input_data)

        # 1. Stage-1：骨架生成
        skeleton = await self.skeleton_gen.generate(
            chapter_spec=input_data.chapter_spec,
            characters=context.characters,
            foreshadowings=context.active_foreshadowings,
            target_word_count=self.config.target_word_count,
        )
        logger.info("Stage-1 骨架完成", extra={
            "chapter": input_data.chapter_number,
            "scenes": len(skeleton.scenes),
        })

        # 2. 风格参考选择
        style_ref = await self.style_selector.select(
            chapter_spec=input_data.chapter_spec,
            recent_chapters=context.recent_chapters,
        )

        # 3. Stage-2：润色扩写
        draft = await self.polisher.polish(
            skeleton=skeleton,
            world_rules=context.world_rules_summary,
            style_reference=style_ref,
            target_word_count=self.config.target_word_count,
            ban_list=self.config.ban_list,
        )
        logger.info("Stage-2 正文完成", extra={
            "chapter": input_data.chapter_number,
            "word_count": len(draft.content),
        })

        # 4. 后处理管线
        final = await self.post_processor.process(draft)

        # 5. 解析元信息
        metadata = self._extract_metadata(final, skeleton)

        return ChapterContent(
            content=final.content,
            word_count=len(final.content),
            skeleton=skeleton,
            metadata=metadata,
        )

    async def _retrieve_context(
        self, input_data: ChapterGenerationInput
    ) -> GenerationContext:
        """三级记忆检索（参考 RAG-Technical-Design.md § 7.3）

        L1（硬约束）→ 始终注入：世界规则、境界表、主角快照
        L2（热缓存）→ 条件注入：近 50 章事实、当前卷大纲、活跃角色
        L3（冷检索）→ 按需检索：全量事实向量库、角色全履历
        """
        # 并行检索 L1 + L2
        l1_task = asyncio.create_task(self._get_hard_constraints(input_data.project_id))
        l2_task = asyncio.create_task(self._get_hot_cache(input_data))
        l1, l2 = await asyncio.gather(l1_task, l2_task)

        # L3：仅在章节规格中有特殊检索键时触发
        l3 = {}
        if input_data.chapter_spec.retrieval_keys:
            l3 = await self._cold_retrieval(input_data.chapter_spec.retrieval_keys)

        return GenerationContext(**l1, **l2, **l3)
```

### Stage1SkeletonGenerator

```python
class Stage1SkeletonGenerator:
    """骨架生成器 — 将章节规格转化为结构化场景骨架"""

    def __init__(self, config: GenerationConfig):
        self.model = config.skeleton_model  # gpt-4o-mini
        self.temperature = 0.7
        self.prompt_builder = PromptBuilder("stage1_skeleton.jinja2")

    async def generate(
        self,
        chapter_spec: ChapterSpec,
        characters: list,
        foreshadowings: list,
        target_word_count: int,
    ) -> ChapterSkeleton:
        """生成章节骨架 JSON"""
        prompt = self.prompt_builder.render(
            chapter_number=chapter_spec.chapter_number,
            chapter_title=chapter_spec.title,
            chapter_spec=chapter_spec.outline_text,
            characters=characters,
            foreshadowings=foreshadowings,
            target_word_count=target_word_count,
        )

        response = await llm_call(
            model=self.model,
            prompt=prompt,
            temperature=self.temperature,
            max_tokens=2000,
            response_format={"type": "json_object"},
        )

        skeleton_data = json.loads(response)
        return ChapterSkeleton(**skeleton_data)
```

### Stage2Polisher

```python
class Stage2Polisher:
    """润色扩写器 — 基于骨架生成完整正文"""

    def __init__(self, config: GenerationConfig):
        self.model = config.polish_model  # gpt-4o
        self.temperature = 0.8
        self.prompt_builder = PromptBuilder("stage2_polish.jinja2")

    async def polish(
        self,
        skeleton: ChapterSkeleton,
        world_rules: str,
        style_reference: str | None,
        target_word_count: int,
        ban_list: list[str],
    ) -> ChapterDraft:
        """基于骨架润色为正文"""
        prompt = self.prompt_builder.render(
            skeleton=skeleton,
            skeleton_json=skeleton.model_dump(),
            world_rules_summary=world_rules,
            style_reference=style_reference,
            target_word_count=target_word_count,
            ban_list=ban_list,
        )

        response = await llm_call(
            model=self.model,
            prompt=prompt,
            temperature=self.temperature,
            max_tokens=6000,
        )

        return ChapterDraft(content=response)
```

### PostProcessor

```python
class PostProcessor:
    """后处理管线：去重 → 修辞 → 节奏 → 标点"""

    def __init__(self, config: GenerationConfig):
        self.config = config

    async def process(self, draft: ChapterDraft) -> ChapterDraft:
        text = draft.content

        # Step 1: 去重 — 滑动窗口 SimHash
        text = self._dedup_paragraphs(text)

        # Step 2: 修辞优化 — 重复句式替换
        text = self._optimize_rhetoric(text)

        # Step 3: 节奏分析 — 句长方差检测
        text = self._analyze_rhythm(text)

        # Step 4: 标点校正 — 中文标点规范化
        text = self._fix_punctuation(text)

        return ChapterDraft(content=text)

    def _dedup_paragraphs(self, text: str) -> str:
        """相邻段落相似度 > 0.85 → 合并或改写提示"""
        paragraphs = text.split('\n\n')
        result = [paragraphs[0]] if paragraphs else []
        for i in range(1, len(paragraphs)):
            sim = self._simhash_similarity(paragraphs[i-1], paragraphs[i])
            if sim < 0.85:
                result.append(paragraphs[i])
            else:
                logger.warning(f"段落{i}与前段重复度{sim:.2f}，已标记")
                result.append(f"<!-- DEDUP_WARNING: sim={sim:.2f} -->\n{paragraphs[i]}")
        return '\n\n'.join(result)

    def _optimize_rhetoric(self, text: str) -> str:
        """检测重复句式（如连续3句以上以「他」开头）"""
        # TODO: 正则检测 + 同义替换词表
        return text

    def _analyze_rhythm(self, text: str) -> str:
        """检查句长方差，过低说明节奏单调"""
        sentences = re.split(r'[。！？]', text)
        lengths = [len(s.strip()) for s in sentences if s.strip()]
        if lengths:
            variance = sum((l - sum(lengths)/len(lengths))**2 for l in lengths) / len(lengths)
            if variance < 50:
                logger.warning(f"节奏单调，句长方差={variance:.1f}（建议>100）")
        return text

    def _fix_punctuation(self, text: str) -> str:
        """中文标点规范化"""
        replacements = {
            ',': '，', '.': '。', '!': '！', '?': '？',
            ':': '：', ';': '；', '(': '（', ')': '）',
        }
        for eng, chn in replacements.items():
            # 仅替换中文上下文中的英文标点
            text = re.sub(
                rf'([\u4e00-\u9fff]){re.escape(eng)}([\u4e00-\u9fff])',
                rf'\1{chn}\2', text
            )
        return text
```

### StyleReferenceSelector

```python
class StyleReferenceSelector:
    """风格参考选择器 — 从近期章节中选择最合适的风格参考"""

    def __init__(self, config: GenerationConfig):
        self.limit = config.style_reference_limit

    async def select(
        self,
        chapter_spec: ChapterSpec,
        recent_chapters: list,
    ) -> str | None:
        """根据场景类型选择最匹配的历史章节片段作为风格参考"""
        if not recent_chapters:
            return None

        # 按场景类型匹配（打斗章参考打斗章，文戏参考文戏）
        scene_type = chapter_spec.primary_scene_type
        candidates = [
            ch for ch in recent_chapters
            if ch.primary_scene_type == scene_type
        ]
        if not candidates:
            candidates = recent_chapters[-self.limit:]

        # 选择评分最高的
        best = sorted(candidates, key=lambda c: c.quality_score, reverse=True)
        return best[0].excerpt if best else None
```

---

## 1.4 关键算法

### 算法1：RAG检索与注入

**描述**：根据 `retrievalKeys` 检索设定并注入提示词。

**步骤**：
1. 生成检索查询
2. 召回相关设定/事实
3. 聚合为上下文块

**复杂度**：O(n)

### 算法2：正文生成与结构化解析

**描述**：生成正文并解析情绪、冲突、伏笔执行结果。

**步骤**：
1. LLM生成正文
2. 提取元信息与引用
3. 输出结构化结果

---

## 1.5 配置说明

```python
class GenerationConfig(BaseModel):
    """章节生成配置 — 两阶段 Pipeline"""

    # Stage-1 骨架生成
    skeleton_model: str = "gpt-4o-mini"
    skeleton_temperature: float = 0.7
    skeleton_max_tokens: int = 2000

    # Stage-2 润色扩写
    polish_model: str = "gpt-4o"
    polish_temperature: float = 0.8
    polish_max_tokens: int = 6000

    # 通用
    target_word_count: int = 3000
    style_reference_limit: int = 2
    retry_times: int = 3
    ban_list: list[str] = [
        "尼玛", "卧槽", "他妈的",  # 根据平台要求扩展
    ]

    # 后处理
    dedup_threshold: float = 0.85
    rhythm_variance_min: float = 100.0

    # 降级策略
    fallback_model: str = "deepseek-v3"
    single_stage_fallback: bool = False  # True 时退化为单次生成
```

**配置项**：

| 配置项 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| skeleton_model | str | gpt-4o-mini | Stage-1 骨架模型 |
| skeleton_temperature | float | 0.7 | 骨架生成温度 |
| polish_model | str | gpt-4o | Stage-2 润色模型 |
| polish_temperature | float | 0.8 | 润色生成温度 |
| target_word_count | int | 3000 | 目标字数 |
| style_reference_limit | int | 2 | 风格参考章节上限 |
| retry_times | int | 3 | 失败重试次数 |
| dedup_threshold | float | 0.85 | 段落去重阈值 |
| fallback_model | str | deepseek-v3 | 降级备选模型 |
| single_stage_fallback | bool | False | 是否退化为单次生成 |

---

## 1.6 错误处理

```python
class GenerationError(Exception):
    """章节生成错误"""
    pass
```

**错误类型**：

| 错误 | 条件 | 处理方式 |
|------|------|----------|
| RetrievalError | 检索失败 | 回退摘要上下文 |
| LLMGenerationError | 生成失败 | 重试或降级模型 |
| ParseError | 解析失败 | 进入人工介入队列 |

---

## 1.7 性能优化

| 优化项 | 优化方法 | 效果 |
|--------|----------|------|
| 缓存检索 | 相邻章节共享检索结果 | 降低检索成本 |
| 提示词压缩 | 删除冗余约束 | 降低token |

---

## 1.8 日志规范

```python
logger.info("操作描述", extra={
    "engine_id": self.metadata.id,
    "task_id": task.taskId,
})
```

**日志级别**：

| 级别 | 使用场景 |
|------|----------|
| DEBUG | 调试信息 |
| INFO | 关键操作 |
| WARNING | 警告信息 |
| ERROR | 错误信息 |
