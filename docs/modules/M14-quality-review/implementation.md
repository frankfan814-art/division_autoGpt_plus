# M14 实现指南

## 核心类设计

```python
class QualityReviewer:
    """质量审核器"""
    
    def __init__(self, config: QualityConfig):
        self.config = config
        self.scorers = {
            'plot': PlotScorer(),
            'character': CharacterScorer(),
            'writing': WritingScorer(),
            'foreshadowing': ForeshadowingScorer(),
            'pacing': PacingScorer()
        }
        self.consistency_checker = ConsistencyChecker()
    
    async def review(
        self,
        chapter_content: ChapterContent,
        chapter_spec: ChapterSpec,
        fact_store: FactStore
    ) -> QualityReport:
        """执行质量审核
        
        流程：
        1. 多维度评分
        2. 一致性检查
        3. 生成重写建议
        4. 做出决策
        """
        # 1. 并行执行各项评分
        scores = await self._score_all_dimensions(
            chapter_content,
            chapter_spec
        )
        
        # 2. 一致性检查
        consistency_check = await self.consistency_checker.check(
            chapter_content,
            fact_store
        )
        
        # 3. 计算总分
        total_score = self._calculate_total_score(scores)
        
        # 4. 生成重写建议
        rewrite_suggestions = self._generate_suggestions(
            scores,
            consistency_check
        )
        
        # 5. 做出决策
        decision = self._make_decision(
            total_score,
            consistency_check
        )
        
        return QualityReport(
            id=str(uuid4()),
            chapterId=chapter_content.id,
            chapterNumber=chapter_content.chapterNumber,
            scores=scores,
            totalScore=total_score,
            consistencyCheck=consistency_check,
            rewriteSuggestions=rewrite_suggestions,
            decision=decision,
            model=self.config.model,
            duration=0,  # TODO: 实际测量
            createdAt=datetime.now().isoformat()
        )
    
    async def _score_all_dimensions(
        self,
        chapter_content: ChapterContent,
        chapter_spec: ChapterSpec
    ) -> Dict:
        """多维度评分"""
        tasks = {
            name: scorer.score(chapter_content, chapter_spec)
            for name, scorer in self.scorers.items()
        }
        results = await asyncio.gather(*tasks)
        return dict(zip(self.scorers.keys(), results))
```

## 评分器实现

```python
class PlotScorer:
    """剧情推进评分器"""
    
    async def score(
        self,
        content: ChapterContent,
        spec: ChapterSpec
    ) -> DimensionScore:
        """评估剧情推进"""
        checks = await self._check_progress(content, spec)
        score = self._calculate_score(checks)
        return DimensionScore(
            score=score,
            weight=0.3,
            checks=checks,
            details=self._generate_details(checks)
        )
    
    async def _check_progress(self, content, spec):
        """检查剧情推进"""
        return {
            "has_progress": await self._has_progress(content),
            "has_conflict": await self._has_conflict(content),
            "follows_outline": await self._follows_outline(content, spec)
        }

class CharacterScorer:
    """人物塑造评分器"""
    pass

class WritingScorer:
    """文笔流畅评分器"""
    pass

class ForeshadowingScorer:
    """伏笔处理评分器"""
    pass

class PacingScorer:
    """节奏控制评分器"""
    pass
```

## 一致性检查器

> M14 采用**双轨校验**策略：规则引擎（硬校验，确定性）+ LLM 审核（软校验，主观判断）并行执行。

### 硬校验引擎（HardValidator）

```python
class HardValidator:
    """
    基于数据库的确定性校验 — 不依赖 LLM，零幻觉。

    设计理念：
    - 能用 SQL 精确查的问题，绝不交给 LLM 判断
    - 规则引擎抓住 80% 的 critical 冲突（数值型、状态型）
    - LLM 审核负责剩余的主观质量判断（文风、合理性）
    - 两者并行执行，不增加总耗时（规则引擎 < 1s）
    """

    def __init__(self, db_session, entity_extractor):
        self.db = db_session
        self.extractor = entity_extractor  # 轻量级 NER 或正则提取器

    async def validate_chapter(
        self, chapter_text: str, chapter_num: int, project_id: str
    ) -> list:
        """执行全部硬校验规则，返回冲突列表"""
        conflicts = []

        # 1. 从正文中提取实体提及（用小模型或正则，非主LLM）
        entities = await self.extractor.extract(chapter_text)

        # 2. 逐项校验
        conflicts.extend(
            await self._check_realm_consistency(entities, chapter_num, project_id, chapter_text)
        )
        conflicts.extend(
            await self._check_dead_characters(entities, chapter_num, project_id)
        )
        conflicts.extend(
            await self._check_technique_ownership(entities, chapter_num, project_id)
        )
        conflicts.extend(
            await self._check_item_consumption(entities, chapter_num, project_id)
        )
        conflicts.extend(
            await self._check_location_plausibility(entities, chapter_num, project_id)
        )

        return conflicts

    async def _check_realm_consistency(
        self, entities, chapter_num: int, project_id: str, chapter_text: str
    ) -> list:
        """CR-001: 角色境界不能倒退（除非有明确突破事件）"""
        conflicts = []
        for char in entities.characters:
            if not char.realm_mentioned:
                continue
            db_state = await self.db.fetch_one(
                """SELECT realm, sub_realm FROM character_state
                   WHERE project_id = :pid AND name = :name""",
                {"pid": project_id, "name": char.name}
            )
            if db_state and char.realm_mentioned != db_state.realm:
                # 检查是否本章有突破描写
                breakthrough_keywords = ["突破", "晋升", "踏入", "迈入", "成功渡劫"]
                has_breakthrough = any(
                    kw in chapter_text and char.name in chapter_text[
                        max(0, chapter_text.index(kw)-100):chapter_text.index(kw)+100
                    ]
                    for kw in breakthrough_keywords if kw in chapter_text
                )
                if not has_breakthrough:
                    conflicts.append({
                        "rule": "CR-001",
                        "severity": "critical",
                        "description": f"{char.name} 境界应为「{db_state.realm}」，正文写了「{char.realm_mentioned}」",
                        "suggestion": f"修正为「{db_state.realm}」或添加突破剧情"
                    })
        return conflicts

    async def _check_dead_characters(
        self, entities, chapter_num: int, project_id: str
    ) -> list:
        """CR-002: 已死亡角色不能无故出现"""
        conflicts = []
        for char in entities.characters:
            db_state = await self.db.fetch_one(
                """SELECT health_status, last_appeared_chapter FROM character_state
                   WHERE project_id = :pid AND name = :name""",
                {"pid": project_id, "name": char.name}
            )
            if db_state and db_state.health_status == 'dead':
                # 检查是否有复活设定
                has_revival = await self.db.fetch_one(
                    """SELECT 1 FROM fact_store
                       WHERE project_id = :pid AND :name = ANY(entities)
                         AND fact_type = 'event' AND content LIKE '%复活%'
                         AND is_active = TRUE""",
                    {"pid": project_id, "name": char.name}
                )
                if not has_revival:
                    conflicts.append({
                        "rule": "CR-002",
                        "severity": "critical",
                        "description": f"{char.name} 已在第{db_state.last_appeared_chapter}章死亡，本章不应出现",
                        "suggestion": "删除该角色出场，或添加复活/回忆剧情说明"
                    })
        return conflicts

    async def _check_technique_ownership(
        self, entities, chapter_num: int, project_id: str
    ) -> list:
        """CR-004: 角色使用的功法必须在已学列表内"""
        conflicts = []
        for char in entities.characters:
            if not char.techniques_used:
                continue
            db_state = await self.db.fetch_one(
                """SELECT techniques FROM character_state
                   WHERE project_id = :pid AND name = :name""",
                {"pid": project_id, "name": char.name}
            )
            if db_state:
                known = set(db_state.techniques or [])
                for tech in char.techniques_used:
                    if tech not in known:
                        conflicts.append({
                            "rule": "CR-004",
                            "severity": "major",
                            "description": f"{char.name} 使用了未习得的功法「{tech}」，已知功法：{known}",
                            "suggestion": f"替换为已学功法，或添加习得该功法的剧情"
                        })
        return conflicts

    async def _check_item_consumption(
        self, entities, chapter_num: int, project_id: str
    ) -> list:
        """CR-006: 已消耗的物品不能再次使用"""
        conflicts = []
        for item_use in entities.items_used:
            consumed = await self.db.fetch_one(
                """SELECT chapter, content FROM fact_store
                   WHERE project_id = :pid
                     AND :item = ANY(entities)
                     AND fact_type = 'event'
                     AND (content LIKE '%消耗%' OR content LIKE '%用完%' OR content LIKE '%碎裂%')
                     AND is_active = TRUE
                   ORDER BY chapter DESC LIMIT 1""",
                {"pid": project_id, "item": item_use.name}
            )
            if consumed:
                conflicts.append({
                    "rule": "CR-006",
                    "severity": "minor",
                    "description": f"「{item_use.name}」已在第{consumed.chapter}章消耗/损毁，不应再出现",
                    "suggestion": "删除该物品使用，或说明已重新获取"
                })
        return conflicts

    async def _check_location_plausibility(
        self, entities, chapter_num: int, project_id: str
    ) -> list:
        """CR-003: 同章内角色位移应合理"""
        # 简化版：检查角色是否在同一章从 A 地瞬移到距离极远的 B 地
        # 完整版需要维护一张地理距离矩阵
        return []  # TODO: 需要 M03 世界规则中的地理信息支持
```

### LLM 软校验（ConsistencyChecker — 原有）

```python
class ConsistencyChecker:
    """一致性检查器"""
    
    def __init__(self, config: QualityConfig):
        self.config = config
        self.rules = self._load_conflict_rules()
    
    async def check(
        self,
        chapter_content: ChapterContent,
        fact_store: FactStore
    ) -> ConsistencyCheckResult:
        """执行一致性检查
        
        流程：
        1. 提取章节中的事实
        2. 与事实库对比
        3. 应用冲突检测规则
        4. 生成冲突报告
        """
        # 1. 提取事实
        new_facts = await self._extract_facts(chapter_content)
        
        # 2. 检测冲突
        conflicts = []
        for fact in new_facts:
            rule_results = await self._apply_rules(fact, fact_store)
            conflicts.extend(rule_results)
        
        # 3. 计算冲突率
        total_facts = len(new_facts)
        conflict_rate = len(conflicts) / total_facts if total_facts > 0 else 0
        
        return ConsistencyCheckResult(
            totalFacts=total_facts,
            conflicts=conflicts,
            conflictRate=conflict_rate,
            hasCriticalConflict=any(
                c.severity == 'critical' for c in conflicts
            )
        )
    
    async def _extract_facts(
        self,
        content: ChapterContent
    ) -> List[Fact]:
        """提取章节中的事实"""
        prompt = f"""
        从以下章节内容中提取需要记录的事实信息：
        
        {content.content}
        
        提取类型：
        - 角色境界变化
        - 角色位置变化
        - 角色关系变化
        - 新出现的物品/功法
        - 新出现的地点
        
        输出JSON列表。
        """
        result = await self.llm.complete(prompt)
        return self._parse_facts(result)
```

## 双轨校验集成

> HardValidator（规则引擎）和 ConsistencyChecker（LLM 审核）**并行执行**，合并结果后交给 RewriteDecisionMaker。

```python
class DualTrackValidator:
    """双轨校验调度器 — 规则引擎 + LLM 并行执行"""

    def __init__(self, hard: HardValidator, soft: ConsistencyChecker):
        self.hard = hard
        self.soft = soft

    async def validate(
        self,
        chapter_content: ChapterContent,
        fact_store: FactStore,
        chapter_num: int,
        project_id: str
    ) -> ConsistencyCheckResult:
        """并行执行硬校验 + 软校验，合并结果"""
        hard_task = asyncio.create_task(
            self.hard.validate_chapter(chapter_content.content, chapter_num, project_id)
        )
        soft_task = asyncio.create_task(
            self.soft.check(chapter_content, fact_store)
        )

        hard_conflicts, soft_result = await asyncio.gather(hard_task, soft_task)

        # 合并：硬校验的 critical 冲突直接覆盖 LLM 判断
        merged_conflicts = hard_conflicts + [
            c for c in soft_result.conflicts
            if not self._is_duplicate(c, hard_conflicts)
        ]

        has_critical = any(
            c.get("severity") == "critical" or c.severity == "critical"
            for c in merged_conflicts
        )

        return ConsistencyCheckResult(
            totalFacts=soft_result.totalFacts,
            conflicts=merged_conflicts,
            conflictRate=len(merged_conflicts) / max(soft_result.totalFacts, 1),
            hasCriticalConflict=has_critical
        )

    @staticmethod
    def _is_duplicate(soft_conflict, hard_conflicts: list) -> bool:
        """去重：如果硬校验已发现同一实体的同类冲突，则去除软校验的重复项"""
        for hc in hard_conflicts:
            if (hc.get("rule", "")[:2] == getattr(soft_conflict, "rule", "")[:2]
                and any(e in str(hc) for e in getattr(soft_conflict, "entities", []))):
                return True
        return False
```

### 校验执行时序

```
┌─── validate() ─────────────────────────────────────────┐
│                                                         │
│  ┌─────────────────┐    ┌─────────────────────────┐    │
│  │  HardValidator   │    │  ConsistencyChecker     │    │
│  │  (规则引擎)       │    │  (LLM 审核)             │    │
│  │  ~0.5s           │    │  ~3-5s                  │    │
│  │  • 境界校验       │    │  • 事实提取              │    │
│  │  • 死亡校验       │    │  • 语义级冲突检测         │    │
│  │  • 功法归属       │    │  • 合理性评估            │    │
│  │  • 物品消耗       │    │  • 模糊匹配              │    │
│  └────────┬────────┘    └──────────┬──────────────┘    │
│           │                        │                    │
│           └──────── merge ─────────┘                    │
│                      │                                  │
│         ┌────────────▼───────────┐                      │
│         │  去重 + 优先级排序      │                      │
│         │  硬校验 > 软校验        │                      │
│         └────────────┬───────────┘                      │
│                      │                                  │
│         ConsistencyCheckResult                          │
└─────────────────────────────────────────────────────────┘
```

### 规则引擎覆盖范围

| 规则 ID | 检查项 | 严重级别 | 数据源 |
|---------|--------|---------|--------|
| CR-001 | 境界倒退 | critical | character_state |
| CR-002 | 死亡角色复活 | critical | character_state |
| CR-003 | 位置不合理 | major | fact_store + 地理信息 |
| CR-004 | 功法未习得 | major | character_state.techniques |
| CR-005 | 时间线倒退 | critical | fact_store.chapter |
| CR-006 | 物品已消耗 | minor | fact_store (event) |

> **设计原则**：规则引擎能覆盖的确定性冲突，绝不浪费 LLM token。LLM 只负责"人类语感"级别的判断（如「这段打斗描写是否适合当前角色性格」），这是规则引擎无法完成的。

## 重写决策器

```python
class RewriteDecisionMaker:
    """重写决策器"""
    
    def decide(
        self,
        report: QualityReport
    ) -> str:
        """做出重写决策"""
        # 检查是否需要重写
        if self._should_approve(report):
            return 'approve'
        
        # 检查是否需要人工介入
        if self._needs_manual_review(report):
            return 'manual_review'
        
        return 'rewrite'
    
    def _should_approve(self, report: QualityReport) -> bool:
        """判断是否通过"""
        return (
            report.totalScore >= self.config.quality_threshold and
            report.consistencyCheck.conflictRate <= self.config.conflict_threshold and
            not report.consistencyCheck.hasCriticalConflict
        )
    
    def _needs_manual_review(self, report: QualityReport) -> bool:
        """判断是否需要人工介入"""
        return report.decision == 'manual_review' or self._get_rewrite_count(report) >= 3
```

## 配置说明

```python
class QualityConfig(BaseModel):
    """质量审核配置"""
    
    # 评分配置
    quality_threshold: float = 75.0
    dimension_thresholds: Dict[str, float] = {
        "plot": 18.0,
        "character": 15.0,
        "writing": 12.0,
        "foreshadowing": 9.0,
        "pacing": 6.0
    }
    
    # 一致性配置
    conflict_threshold: float = 0.01  # 1%
    
    # 重写配置
    max_rewrite_times: int = 3
    
    # LLM配置
    scorer_model: str = "gpt-4o-mini"
    checker_model: str = "gpt-4o-mini"
```
