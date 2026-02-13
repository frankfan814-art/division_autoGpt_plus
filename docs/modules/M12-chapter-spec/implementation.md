# M12 实现指南

## 技术选型

| 组件 | 技术选型 | 版本 |
|------|----------|------|
| 语言 | Python | 3.11+ |
| 框架 | FastAPI | 0.109+ |
| LLM | OpenAI/DeepSeek | - |

## 目录结构

```
src/modules/chapter-spec/
├── __init__.py
├── core.py               # 核心逻辑
├── models.py             # 数据模型
├── api.py                # API接口
├── generator.py          # 规格生成器
├── config.py             # 配置管理
└── tests/
    ├── __init__.py
    └── test_core.py
```

## 核心类设计

```python
class ChapterSpecGenerator:
    """章节规格生成器"""
    
    async def generate(
        self,
        input_data: ChapterSpecInput
    ) -> ChapterSpec:
        """生成章节规格
        
        流程：
        1. 确定章节基本信息（卷号、阶段）
        2. 确定剧情目标与冲突
        3. 整合角色状态
        4. 注入伏笔指令
        5. 设定创作约束
        6. 生成标题建议
        """
        # 1. 基本信息
        volume_info = self._get_volume_info(input_data)
        
        # 2. 剧情目标
        plot_goals = await self._generate_plot_goals(
            input_data.masterTimeline,
            input_data.chapterNumber,
            volume_info
        )
        
        # 3. 主要冲突
        main_conflict = await self._generate_main_conflict(
            input_data.masterTimeline,
            input_data.chapterNumber
        )
        
        # 4. 内容要求
        content_requirements = await self._generate_content_requirements(
            input_data,
            plot_goals
        )
        
        # 5. 伏笔指令
        foreshadowing_instructions = await self._get_foreshadowing_instructions(
            input_data.foreshadowingPlan,
            input_data.chapterNumber
        )
        
        # 6. 创作约束
        constraints = self._generate_constraints(input_data)
        
        # 7. 标题建议
        title = await self._generate_title(
            plot_goals,
            main_conflict,
            input_data.chapterNumber
        )
        
        return ChapterSpec(
            id=str(uuid4()),
            projectId=input_data.volumePlan.projectId,
            chapterNumber=input_data.chapterNumber,
            title=title,
            plotGoals=plot_goals,
            mainConflict=main_conflict,
            contentRequirements=content_requirements,
            foreshadowingInstructions=foreshadowing_instructions,
            constraints=constraints,
            metadata=self._generate_metadata(volume_info, input_data.chapterNumber),
            previousChapterSummary=self._get_previous_summary(input_data),
            version=1,
            status='draft',
            createdAt=datetime.now().isoformat(),
            updatedAt=datetime.now().isoformat()
        )
    
    async def _generate_plot_goals(
        self,
        timeline: MasterTimeline,
        chapter_number: int,
        volume_info: Dict
    ) -> List[str]:
        """生成剧情目标"""
        # 查找时间轴上的相关事件
        nearby_events = self._find_nearby_events(timeline, chapter_number)
        
        # 使用LLM生成目标
        prompt = f"""
        基于以下信息，生成第{chapter_number}章的剧情目标（2-4个）：
        
        时间轴事件：{nearby_events}
        当前卷信息：{volume_info}
        
        输出格式：
        - 目标1
        - 目标2
        - ...
        """
        result = await self.llm.complete(prompt)
        return self._parse_plot_goals(result)
    
    async def _generate_content_requirements(
        self,
        input_data: ChapterSpecInput,
        plot_goals: List[str]
    ) -> Dict:
        """生成内容要求"""
        # 确定出场角色
        involved_characters = self._determine_involved_characters(
            input_data.characterStates,
            plot_goals
        )
        
        # 确定场景地点
        scene_locations = await self._determine_scene_locations(
            input_data.masterTimeline,
            input_data.chapterNumber,
            involved_characters
        )
        
        # 生成关键事件序列
        key_events = await self._generate_key_events(
            plot_goals,
            scene_locations
        )
        
        return {
            "wordCount": {
                "target": 3000,
                "min": 2700,
                "max": 3300
            },
            "keyEvents": key_events,
            "sceneLocations": scene_locations,
            "involvedCharacters": involved_characters
        }
```

## Prompt 模板

### 章节规格生成 Prompt

```python
CHAPTER_SPEC_PROMPT = """
你是一位资深玄幻小说编辑，擅长规划章节内容。

## 任务
生成第 {chapter_number} 章的详细创作规格。

## 上下文
- 故事核心：{story_core}
- 当前阶段：{phase}
- 前情提要：{previous_summary}

## 要求
1. 输出章节标题建议
2. 定义2-4个剧情目标
3. 明确主要冲突
4. 列出关键事件序列
5. 指定场景地点
6. 列出出场角色
7. 设定创作约束

## 输出格式
```json
{{
  "title": "章节标题",
  "plotGoals": ["目标1", "目标2"],
  "mainConflict": "主要冲突",
  "keyEvents": [
    {{"order": 1, "event": "事件1", "chapterPoint": 0.2}},
    {{"order": 2, "event": "事件2", "chapterPoint": 0.5}}
  ],
  "sceneLocations": [
    {{"location": "地点1", "duration": 0.3}},
    {{"location": "地点2", "duration": 0.7}}
  ]
}}
```
"""
```

## 配置说明

```python
class ChapterSpecConfig(BaseModel):
    """章节规格配置"""
    
    # 字数配置
    default_word_count: int = 3000
    word_count_tolerance: float = 0.1  # ±10%
    
    # 事件配置
    min_key_events: int = 2
    max_key_events: int = 5
    
    # 角色配置
    max_characters_per_chapter: int = 5
    
    # LLM配置
    model: str = "gpt-4o-mini"
    temperature: float = 0.7
```
