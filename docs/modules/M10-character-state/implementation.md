# M10 - 人物状态追踪器 - 实现指南

## 1.1 技术选型

| 组件 | 技术选型 | 版本 | 说明 |
|------|----------|------|------|
| 语言 | Python | 3.11+ | 异步支持 |
| 框架 | FastAPI | 0.109+ | API框架 |
| 数据库 | PostgreSQL | 15+ | JSONB存储 |
| LLM | OpenAI/DeepSeek | - | 状态提取 |
| 缓存 | Redis | 7+ | 状态缓存 |

---

## 1.2 目录结构

```
src/modules/character_state/
├── __init__.py                # 模块入口
├── core.py                    # 核心状态机
├── models.py                  # Pydantic数据模型
├── api.py                     # FastAPI路由
├── state_machine.py           # 状态机定义
├── extractors/                # 状态提取器
│   ├── __init__.py
│   ├── base.py                # 基类
│   ├── realm.py               # 境界提取
│   ├── location.py            # 位置提取
│   ├── relationship.py        # 关系提取
│   └── mental.py              # 心理状态提取
├── snapshot.py                # 快照管理
├── transition.py              # 状态变迁追踪
├── relationship.py            # 关系图构建
├── validator.py               # 状态验证器
├── config.py                  # 配置管理
├── prompts.py                 # LLM提示词模板
└── tests/
    ├── __init__.py
    ├── test_state_machine.py
    ├── test_extractors.py
    └── test_relationship.py
```

---

## 1.3 核心类设计

### CharacterStateMachine

```python
from typing import Dict, List, Optional
from datetime import datetime
import asyncio

class CharacterStateMachine:
    """人物状态机核心类

    职责：
    - 管理人物状态的初始化、更新、查询
    - 维护状态快照和变迁历史
    - 提供状态回溯能力
    """

    def __init__(
        self,
        config: CharacterStateConfig,
        llm_client: LLMClient,
        state_repo: StateRepository,
        snapshot_repo: SnapshotRepository,
        relationship_repo: RelationshipRepository
    ):
        self.config = config
        self.llm = llm_client
        self.state_repo = state_repo
        self.snapshot_repo = snapshot_repo
        self.relationship_repo = relationship_repo

        # 提取器
        self.realm_extractor = RealmExtractor(llm_client, config)
        self.location_extractor = LocationExtractor(llm_client, config)
        self.relationship_extractor = RelationshipExtractor(llm_client, config)
        self.mental_extractor = MentalStateExtractor(llm_client, config)

        # 状态验证器
        self.validator = StateValidator(config)

        # 缓存（内存）
        self._state_cache: Dict[str, CharacterState] = {}
        self._snapshot_cache: Dict[int, Dict[str, CharacterState]] = {}

    async def initialize(
        self,
        characters: List[Character],
        factions: List[Faction],
        cultivation_system: CultivationSystem,
        project_id: str
    ) -> Dict[str, CharacterState]:
        """初始化所有人物状态

        Args:
            characters: 角色列表（M05生成）
            factions: 势力列表（M04生成）
            cultivation_system: 修炼体系（M03生成）
            project_id: 项目ID

        Returns:
            Dict[str, CharacterState]: 角色ID到状态的映射
        """
        logger.info(f"初始化人物状态，角色数: {len(characters)}")

        initial_states = {}

        for char in characters:
            # 确定初始势力
            faction_id = char.factionId
            faction_name = None
            if faction_id:
                faction = next((f for f in factions if f.id == faction_id), None)
                faction_name = faction.name if faction else None

            # 初始化关系网络
            relationships = await self._init_relationships(
                char, characters, factions
            )

            state = CharacterState(
                id=self._generate_state_id(),
                characterId=char.id,
                projectId=project_id,
                name=char.name,
                realm=char.initialRealm or "凡人",
                realmLevel=0,  # 境界层级
                age=char.initialAge,
                location=char.initialLocation,
                factionId=faction_id,
                factionName=faction_name,
                status=CharacterStatus.ACTIVE,
                health=HealthStatus.HEALTHY,
                mentalState=char.initialMentalState or MentalState.STABLE,
                relationships=relationships,
                currentGoals=char.initialGoals or [],
                motivation=char.motivation,
                possessions={},  # 物品持有
                skills={},  # 技能掌握
                chapter=0,
                createdAt=datetime.now(),
                updatedAt=datetime.now()
            )

            initial_states[char.id] = state

            # 持久化
            await self.state_repo.create(state)

        # 保存初始快照
        await self._save_snapshot(0, initial_states, project_id)

        logger.info(f"人物状态初始化完成: {len(initial_states)}个角色")
        return initial_states

    async def update_state(
        self,
        character_id: str,
        chapter_content: str,
        chapter_number: int,
        previous_state: CharacterState,
        context: Optional[ChapterContext] = None
    ) -> CharacterState:
        """更新人物状态

        Args:
            character_id: 角色ID
            chapter_content: 章节内容
            chapter_number: 章节号
            previous_state: 上一章的状态
            context: 章节上下文（可选，包含其他角色、场景等）

        Returns:
            CharacterState: 新的状态

        Raises:
            StateExtractError: 状态提取失败
            StateValidationError: 状态验证失败
        """
        logger.info(
            f"更新人物状态: {character_id}, 章节: {chapter_number}",
            extra={"character_id": character_id, "chapter": chapter_number}
        )

        # 1. 并行提取各类状态变化
        extraction_tasks = [
            self.realm_extractor.extract(chapter_content, previous_state.name),
            self.location_extractor.extract(chapter_content, previous_state.name),
            self.mental_extractor.extract(chapter_content, previous_state.name),
        ]

        # 如果有上下文，提取关系变化
        if context and context.other_characters:
            extraction_tasks.append(
                self.relationship_extractor.extract(
                    chapter_content,
                    previous_state.name,
                    [oc.name for oc in context.other_characters]
                )
            )

        results = await asyncio.gather(*extraction_tasks, return_exceptions=True)

        # 2. 解析提取结果
        realm_result, location_result, mental_result = results[:3]
        relationship_result = results[3] if len(results) > 3 else None

        # 3. 应用变化到新状态
        new_state = CharacterState(**previous_state.dict())
        new_state.chapter = chapter_number
        new_state.updatedAt = datetime.now()

        if isinstance(realm_result, str) and realm_result != previous_state.realm:
            new_state.realm = realm_result
            logger.debug(f"境界变化: {previous_state.realm} -> {realm_result}")

        if isinstance(location_result, str) and location_result != previous_state.location:
            new_state.location = location_result
            logger.debug(f"位置变化: {previous_state.location} -> {location_result}")

        if isinstance(mental_result, MentalState):
            new_state.mentalState = mental_result

        if isinstance(relationship_result, dict):
            new_state.relationships.update(relationship_result)

        # 4. 状态验证
        validation_errors = await self.validator.validate(
            new_state, previous_state
        )
        if validation_errors:
            error_msg = f"状态验证失败: {validation_errors}"
            logger.error(error_msg)
            raise StateValidationError(error_msg)

        # 5. 记录状态变迁
        transition = StateTransition(
            id=self._generate_transition_id(),
            characterId=character_id,
            fromState=previous_state,
            toState=new_state,
            chapterNumber=chapter_number,
            changes=self._compute_changes(previous_state, new_state),
            createdAt=datetime.now()
        )
        await self.transition_repo.create(transition)

        # 6. 缓存新状态
        cache_key = f"{character_id}_{chapter_number}"
        self._state_cache[cache_key] = new_state

        # 7. 定期保存快照
        if chapter_number % self.config.snapshot_interval == 0:
            await self._save_snapshot(
                chapter_number,
                await self._get_all_states(chapter_number),
                previous_state.projectId
            )

        return new_state

    async def get_state(
        self,
        character_id: str,
        chapter_number: int
    ) -> Optional[CharacterState]:
        """获取指定章节的人物状态

        查询策略：
        1. 检查内存缓存
        2. 检查数据库最新状态
        3. 从最近快照恢复 + 增量回溯

        Args:
            character_id: 角色ID
            chapter_number: 章节号

        Returns:
            Optional[CharacterState]: 状态对象，不存在返回None
        """
        # 检查缓存
        cache_key = f"{character_id}_{chapter_number}"
        if cache_key in self._state_cache:
            return self._state_cache[cache_key]

        # 从数据库查询
        state = await self.state_repo.get_at_chapter(character_id, chapter_number)
        if state:
            self._state_cache[cache_key] = state
            return state

        # 尝试从快照恢复
        return await self._rollback_from_snapshot(character_id, chapter_number)

    async def get_relationship_graph(
        self,
        character_id: str,
        chapter_number: int,
        depth: int = 2
    ) -> RelationshipGraph:
        """获取人物关系图

        Args:
            character_id: 中心角色ID
            chapter_number: 章节号
            depth: 关系深度（默认2层）

        Returns:
            RelationshipGraph: 关系图对象
        """
        state = await self.get_state(character_id, chapter_number)
        if not state:
            raise CharacterNotFoundError(f"角色不存在: {character_id}")

        # 获取相关角色
        related_ids = set(state.relationships.keys())

        # 根据深度扩展
        if depth > 1:
            for _ in range(depth - 1):
                new_ids = set()
                for rid in related_ids:
                    rstate = await self.get_state(rid, chapter_number)
                    if rstate:
                        new_ids.update(rstate.relationships.keys())
                related_ids.update(new_ids)

        # 获取所有相关角色状态
        all_states = {character_id: state}
        for rid in related_ids:
            if rid != character_id:
                rstate = await self.get_state(rid, chapter_number)
                if rstate:
                    all_states[rid] = rstate

        # 构建关系图
        return self._build_graph(character_id, all_states)

    async def _rollback_from_snapshot(
        self,
        character_id: str,
        target_chapter: int
    ) -> Optional[CharacterState]:
        """从快照回溯状态

        策略：
        1. 找到最近的前序快照
        2. 从快照状态开始
        3. 逐章应用变迁到目标章节
        """
        # 查找最近快照
        snapshot = await self.snapshot_repo.find_nearest(
            character_id, target_chapter
        )

        if not snapshot:
            logger.warning(f"无快照可回溯: {character_id}, 章节{target_chapter}")
            return None

        # 从快照状态开始
        current_state = snapshot.states.get(character_id)
        if not current_state:
            return None

        # 增量回溯
        for ch in range(snapshot.chapter + 1, target_chapter + 1):
            transition = await self.transition_repo.get(
                character_id, ch
            )
            if transition:
                current_state = self._apply_transition(
                    current_state, transition
                )

        return current_state

    def _build_graph(
        self,
        center_id: str,
        all_states: Dict[str, CharacterState]
    ) -> RelationshipGraph:
        """构建关系图"""
        nodes = []
        edges = []

        # 添加节点
        for cid, state in all_states.items():
            nodes.append({
                "id": cid,
                "name": state.name,
                "realm": state.realm,
                "faction": state.factionName,
                "isCenter": cid == center_id
            })

        # 添加边
        center_state = all_states.get(center_id)
        if center_state:
            for other_id, relation in center_state.relationships.items():
                if other_id in all_states:
                    edges.append({
                        "from": center_id,
                        "to": other_id,
                        "type": relation.value,
                        "weight": self._calculate_relation_weight(relation)
                    })

        return RelationshipGraph(
            nodes=nodes,
            edges=edges,
            centerId=center_id
        )

    def _calculate_relation_weight(self, relation: RelationType) -> float:
        """计算关系权重（用于图可视化）"""
        weights = {
            RelationType.FAMILY: 1.0,
            RelationType.MENTOR: 0.9,
            RelationType.DISCIPLINE: 0.8,
            RelationType.FRIEND: 0.7,
            RelationType.ENEMY: 0.9,
            RelationType.ALLY: 0.6,
            RelationType.NEUTRAL: 0.3,
        }
        return weights.get(relation, 0.5)
```

---

### StateSnapshotManager

```python
class StateSnapshotManager:
    """状态快照管理器

    职责：
    - 定期保存人物状态快照
    - 管理快照的生命周期
    - 提供快照查询和恢复
    """

    def __init__(
        self,
        snapshot_repo: SnapshotRepository,
        config: CharacterStateConfig
    ):
        self.repo = snapshot_repo
        self.config = config
        self._snapshot_index: Dict[int, SnapshotMetadata] = {}

    async def save_snapshot(
        self,
        chapter: int,
        states: Dict[str, CharacterState],
        project_id: str
    ) -> Snapshot:
        """保存快照

        Args:
            chapter: 章节号
            states: 所有角色的当前状态
            project_id: 项目ID

        Returns:
            Snapshot: 保存的快照对象
        """
        logger.info(f"保存状态快照: 章节{chapter}, 角色数{len(states)}")

        # 创建快照
        snapshot = Snapshot(
            id=self._generate_snapshot_id(),
            chapter=chapter,
            project_id=project_id,
            states={cid: state for cid, state in states.items()},
            metadata=SnapshotMetadata(
                characterCount=len(states),
                createdAt=datetime.now(),
                sizeBytes=sys.getsizeof(states)
            )
        )

        # 持久化
        await self.repo.create(snapshot)

        # 更新索引
        self._snapshot_index[chapter] = snapshot.metadata

        # 清理旧快照
        await self._cleanup_old_snapshots(chapter)

        return snapshot

    async def find_nearest(
        self,
        character_id: str,
        target_chapter: int
    ) -> Optional[Snapshot]:
        """查找最近的前序快照

        Args:
            character_id: 角色ID
            target_chapter: 目标章节

        Returns:
            Optional[Snapshot]: 快照对象，无则返回None
        """
        # 获取所有快照
        snapshots = await self.repo.list_by_character(character_id)

        # 找到最近的前序快照
        nearest = None
        for snapshot in snapshots:
            if snapshot.chapter <= target_chapter:
                if nearest is None or snapshot.chapter > nearest.chapter:
                    nearest = snapshot

        return nearest

    async def restore_snapshot(
        self,
        snapshot_id: str
    ) -> Optional[Snapshot]:
        """恢复指定快照"""
        return await self.repo.get(snapshot_id)

    async def _cleanup_old_snapshots(self, current_chapter: int):
        """清理过期快照

        保留策略：
        - 保留最近N个快照
        - 每100章保留一个永久快照
        """
        snapshots = await self.repo.list_all()

        to_delete = []

        for snapshot in snapshots:
            # 保留永久快照点
            if snapshot.chapter % 100 == 0:
                continue

            # 检查是否超出保留数量
            recent_snapshots = [
                s for s in snapshots
                if s.chapter > snapshot.chapter
            ]
            if len(recent_snapshots) >= self.config.max_recent_snapshots:
                to_delete.append(snapshot.id)

        # 删除过期快照
        for snapshot_id in to_delete:
            await self.repo.delete(snapshot_id)
```

---

### StateTransitionTracker

```python
class StateTransitionTracker:
    """状态变迁追踪器

    职责：
    - 记录所有状态变化
    - 分析状态变化趋势
    - 检测异常变化
    """

    def __init__(self, transition_repo: TransitionRepository):
        self.repo = transition_repo

    async def record_transition(
        self,
        character_id: str,
        from_state: CharacterState,
        to_state: CharacterState,
        chapter_number: int
    ) -> StateTransition:
        """记录状态变迁"""
        # 计算变化
        changes = self._compute_changes(from_state, to_state)

        transition = StateTransition(
            id=self._generate_transition_id(),
            characterId=character_id,
            fromStateSnapshot=from_state,
            toStateSnapshot=to_state,
            chapterNumber=chapter_number,
            changes=changes,
            isSignificant=self._is_significant_change(changes),
            createdAt=datetime.now()
        )

        await self.repo.create(transition)

        # 检测异常
        if transition.isSignificant:
            await self._check_anomalies(transition)

        return transition

    def _compute_changes(
        self,
        from_state: CharacterState,
        to_state: CharacterState
    ) -> List[StateChange]:
        """计算状态变化"""
        changes = []

        # 检查各个字段
        field_checks = [
            ('realm', from_state.realm, to_state.realm),
            ('location', from_state.location, to_state.location),
            ('status', from_state.status, to_state.status),
            ('health', from_state.health, to_state.health),
            ('mentalState', from_state.mentalState, to_state.mentalState),
        ]

        for field, old_val, new_val in field_checks:
            if old_val != new_val:
                changes.append(StateChange(
                    field=field,
                    fromValue=old_val,
                    toValue=new_val,
                    changeType=self._determine_change_type(field, old_val, new_val)
                ))

        # 检查关系变化
        old_relations = set(from_state.relationships.items())
        new_relations = set(to_state.relationships.items())

        added = new_relations - old_relations
        removed = old_relations - new_relations

        for other_id, relation in added:
            changes.append(StateChange(
                field='relationship',
                fromValue=None,
                toValue=f"{other_id}:{relation.value}",
                changeType=ChangeType.ADD
            ))

        for other_id, relation in removed:
            changes.append(StateChange(
                field='relationship',
                fromValue=f"{other_id}:{relation.value}",
                toValue=None,
                changeType=ChangeType.REMOVE
            ))

        return changes

    def _is_significant_change(self, changes: List[StateChange]) -> bool:
        """判断是否为重要变化

        重要变化标准：
        - 境界变化
        - 状态变化（活跃/死亡）
        - 健康状态变化
        """
        significant_fields = {'realm', 'status', 'health'}
        return any(c.field in significant_fields for c in changes)

    async def _check_anomalies(self, transition: StateTransition):
        """检测异常变化

        异常情况：
        - 境界退化
        - 死亡后复活
        - 瞬移
        """
        for change in transition.changes:
            # 境界退化检测
            if change.field == 'realm':
                if self._is_realm_regression(change.fromValue, change.toValue):
                    logger.warning(
                        f"境界退化异常: {transition.characterId}, "
                        f"{change.fromValue} -> {change.toValue}"
                    )

            # 复活检测
            if change.field == 'status':
                if change.fromValue == CharacterStatus.DEAD and change.toValue != CharacterStatus.DEAD:
                    logger.warning(
                        f"角色复活: {transition.characterId}, "
                        f"章节{transition.chapterNumber}"
                    )
```

---

### RelationshipGraphBuilder

```python
class RelationshipGraphBuilder:
    """关系图构建器

    职责：
    - 构建完整的人物关系网络
    - 计算关系强度
    - 分析关系类型分布
    """

    def __init__(
        self,
        state_repo: StateRepository,
        relationship_repo: RelationshipRepository
    ):
        self.state_repo = state_repo
        self.relationship_repo = relationship_repo

    async def build_full_graph(
        self,
        project_id: str,
        chapter_number: int
    ) -> FullRelationshipGraph:
        """构建完整关系图"""
        # 获取所有角色状态
        all_states = await self.state_repo.get_all_at_chapter(
            project_id, chapter_number
        )

        if not all_states:
            return FullRelationshipGraph(nodes=[], edges=[], clusters=[])

        # 构建节点
        nodes = [
            {
                "id": cid,
                "name": state.name,
                "realm": state.realm,
                "faction": state.factionName,
                "status": state.status.value
            }
            for cid, state in all_states.items()
        ]

        # 构建边
        edges = []
        for cid, state in all_states.items():
            for other_id, relation in state.relationships.items():
                if other_id in all_states:
                    edges.append({
                        "from": cid,
                        "to": other_id,
                        "type": relation.value,
                        "weight": self._calculate_weight(relation)
                    })

        # 检测社群聚类
        clusters = self._detect_clusters(all_states)

        return FullRelationshipGraph(
            nodes=nodes,
            edges=edges,
            clusters=clusters
        )

    def _calculate_weight(self, relation: RelationType) -> float:
        """计算关系权重"""
        weights = {
            RelationType.FAMILY: 1.0,
            RelationType.MENTOR: 0.9,
            RelationType.DISCIPLINE: 0.8,
            RelationType.FRIEND: 0.7,
            RelationType.ENEMY: 0.9,
            RelationType.ALLY: 0.6,
            RelationType.NEUTRAL: 0.3,
        }
        return weights.get(relation, 0.5)

    def _detect_clusters(
        self,
        all_states: Dict[str, CharacterState]
    ) -> List[Cluster]:
        """检测关系聚类（基于势力）"""
        faction_groups = {}

        for cid, state in all_states.items():
            faction = state.factionName or "无势力"
            if faction not in faction_groups:
                faction_groups[faction] = []
            faction_groups[faction].append(cid)

        return [
            Cluster(
                name=faction,
                members=member_ids,
                type="faction"
            )
            for faction, member_ids in faction_groups.items()
        ]
```

---

### StateValidator

```python
class StateValidator:
    """状态验证器

    职责：
    - 验证状态合法性
    - 检测状态冲突
    - 验证与事实库的一致性
    """

    def __init__(self, config: CharacterStateConfig):
        self.config = config
        self.realm_order = [
            "凡人", "练气期", "筑基期", "金丹期", "元婴期", "化神期"
        ]

    async def validate(
        self,
        new_state: CharacterState,
        previous_state: CharacterState
    ) -> List[str]:
        """验证新状态

        Returns:
            List[str]: 错误列表，空则验证通过
        """
        errors = []

        # 1. 境界单调性检查
        if self.config.strict_realm_monotonic:
            realm_error = self._validate_realm_progression(
                previous_state.realm,
                new_state.realm
            )
            if realm_error:
                errors.append(realm_error)

        # 2. 状态流转检查
        status_error = self._validate_status_transition(
            previous_state.status,
            new_state.status
        )
        if status_error:
            errors.append(status_error)

        # 3. 年龄合理性
        if new_state.age < previous_state.age:
            errors.append("年龄不能减少")

        # 4. 章节单调性
        if new_state.chapter <= previous_state.chapter:
            errors.append("章节号必须递增")

        return errors

    def _validate_realm_progression(
        self,
        from_realm: str,
        to_realm: str
    ) -> Optional[str]:
        """验证境界进度（只能前进，不能后退）"""
        try:
            from_idx = self.realm_order.index(from_realm)
            to_idx = self.realm_order.index(to_realm)

            if to_idx < from_idx:
                return f"境界退化: {from_realm} -> {to_realm}"

            # 检查是否跳级太多（最多跳1级）
            if to_idx > from_idx + 1:
                return f"境界跳级过多: {from_realm} -> {to_realm}"

        except ValueError:
            return f"未知境界: {from_realm} 或 {to_realm}"

        return None

    def _validate_status_transition(
        self,
        from_status: CharacterStatus,
        to_status: CharacterStatus
    ) -> Optional[str]:
        """验证状态流转"""
        valid_transitions = {
            CharacterStatus.ACTIVE: [
                CharacterStatus.INACTIVE,
                CharacterStatus.DEAD,
                CharacterStatus.MISSING
            ],
            CharacterStatus.INACTIVE: [
                CharacterStatus.ACTIVE,
                CharacterStatus.DEAD
            ],
            CharacterStatus.DEAD: [],  # 死亡不可逆
            CharacterStatus.MISSING: [
                CharacterStatus.ACTIVE,
                CharacterStatus.DEAD,
                CharacterStatus.INACTIVE
            ]
        }

        if to_status not in valid_transitions.get(from_status, []):
            return f"非法状态流转: {from_status} -> {to_status}"

        return None
```

---

## 1.4 状态提取器详细实现

### RealmExtractor

```python
class RealmExtractor(BaseExtractor):
    """境界提取器"""

    REALM_PATTERNS = [
        r'突破(?:至|到)?\s*(\w+期)',
        r'晋升?\s*(\w+期)',
        r'进入?\s*(\w+期)',
        r'达到\s*(\w+期)(?:的?境界)?',
        r'(\w+期)(?:初期|中期|后期|圆满)?',
    ]

    async def extract(
        self,
        content: str,
        character_name: str,
        cultivation_system: Optional[CultivationSystem] = None
    ) -> Optional[str]:
        """提取境界信息

        策略：
        1. 正则表达式匹配
        2. LLM辅助确认边界情况
        3. 与修炼体系对照验证
        """
        # 1. 正则匹配
        for pattern in self.REALM_PATTERNS:
            matches = re.finditer(pattern, content)
            for match in matches:
                # 确认匹配的是指定角色
                context = self._get_match_context(content, match)
                if character_name not in context:
                    continue

                realm = match.group(1)
                if cultivation_system:
                    if self._is_valid_realm(realm, cultivation_system):
                        return realm
                else:
                    return realm

        # 2. LLM辅助提取
        prompt = self._build_extract_prompt(
            content, character_name, "境界"
        )
        result = await self.llm.complete(prompt)

        # 3. 解析结果
        return self._parse_realm_result(result)

    def _is_valid_realm(
        self,
        realm: str,
        cultivation_system: CultivationSystem
    ) -> bool:
        """验证境界是否在修炼体系中"""
        valid_realms = [r.name for r in cultivation_system.realms]
        return realm in valid_realms

    def _build_extract_prompt(
        self,
        content: str,
        character_name: str,
        extract_type: str
    ) -> str:
        """构建LLM提取提示词"""
        return f"""请分析以下章节内容，提取角色【{character_name}】的{extract_type}信息。

章节内容：
{content[:2000]}

请按以下格式回复（如果未找到相关信息，回复"未找到"）：
{extract_type}：[具体值]

注意：
- 只提取明确的{extract_type}信息
- 如果有多个可能的值，选择最明确的一个
- 境界信息通常包含"期"字
"""
```

### RelationshipExtractor

```python
class RelationshipExtractor(BaseExtractor):
    """关系提取器"""

    RELATION_KEYWORDS = {
        RelationType.FRIEND: ['朋友', '挚友', '好友', '同伴', '伙伴'],
        RelationType.ENEMY: ['敌人', '仇人', '死敌', '对手', '敌对'],
        RelationType.MENTOR: ['师父', '师傅', '老师', '前辈', '恩师'],
        RelationType.DISCIPLINE: ['弟子', '徒弟', '后辈', '门徒'],
        RelationType.FAMILY: ['父亲', '母亲', '兄弟', '姐妹', '亲人', '家人'],
        RelationType.ALLY: ['盟友', '盟军', '同盟'],
        RelationType.LOVER: ['恋人', '情人', '伴侣', '道侣'],
    }

    async def extract(
        self,
        content: str,
        character_name: str,
        other_characters: List[str]
    ) -> Dict[str, RelationType]:
        """提取关系信息

        策略：
        1. 定位角色互动段落
        2. 分析互动情感倾向
        3. 映射到关系类型
        """
        relationships = {}

        for other_name in other_characters:
            # 查找互动段落
            interactions = self._find_interactions(
                content, character_name, other_name
            )
            if not interactions:
                continue

            # 分析关系类型
            relation_type = await self._classify_relation(
                interactions, character_name, other_name
            )
            if relation_type:
                relationships[other_name] = relation_type

        return relationships

    def _find_interactions(
        self,
        content: str,
        char1: str,
        char2: str
    ) -> List[str]:
        """查找两个角色的互动段落"""
        interactions = []

        # 分段处理
        paragraphs = content.split('\n\n')

        for para in paragraphs:
            if char1 in para and char2 in para:
                interactions.append(para)

        return interactions

    async def _classify_relation(
        self,
        interactions: List[str],
        char1: str,
        char2: str
    ) -> Optional[RelationType]:
        """分类关系类型

        策略：
        1. 关键词匹配
        2. LLM情感分析
        """
        combined_text = '\n'.join(interactions)

        # 1. 关键词匹配
        for relation_type, keywords in self.RELATIONATION_KEYWORDS.items():
            for keyword in keywords:
                if keyword in combined_text:
                    return relation_type

        # 2. LLM分析
        prompt = f"""请分析以下角色互动内容，判断【{char1}】对【{char2}】的关系类型。

互动内容：
{combined_text[:1000]}

请从以下类型中选择一个：
- 朋友（friend）
- 敌人（enemy）
- 师父（mentor）
- 弟子（discipline）
- 家人（family）
- 盟友（ally）
- 恋人（lover）
- 中立（neutral）

只回复类型名称。
"""

        result = await self.llm.complete(prompt)

        # 映射到关系类型
        return self._map_relation_result(result.strip())
```

### MentalStateExtractor

```python
class MentalStateExtractor(BaseExtractor):
    """心理状态提取器"""

    MENTAL_KEYWORDS = {
        MentalState.STABLE: ['平静', '安稳', '淡定'],
        MentalState.ANXIOUS: ['焦虑', '不安', '担心'],
        MentalState.EXCITED: ['兴奋', '激动', '欣喜'],
        MentalState.DEPRESSED: ['沮丧', '失落', '悲伤'],
        MentalState.ANGRY: ['愤怒', '生气', '恼怒'],
        MentalState.CONFUSED: ['困惑', '迷茫', '不解'],
        MentalState.DETERMINED: ['坚定', '决绝', '执着'],
    }

    async def extract(
        self,
        content: str,
        character_name: str
    ) -> MentalState:
        """提取心理状态

        策略：
        1. 关键词匹配
        2. LLM情感分析
        """
        # 1. 关键词匹配
        for mental_state, keywords in self.MENTAL_KEYWORDS.items():
            for keyword in keywords:
                # 检查是否与角色相关
                pattern = f"{character_name}.*{keyword}|{keyword}.*{character_name}"
                if re.search(pattern, content):
                    return mental_state

        # 2. LLM分析
        prompt = f"""请分析【{character_name}】在以下内容中的心理状态。

内容：
{content[:1500]}

请从以下状态中选择一个：
- 平稳（stable）
- 焦虑（anxious）
- 兴奋（excited）
- 沮丧（depressed）
- 愤怒（angry）
- 困惑（confused）
- 坚定（determined）

只回复状态名称。
"""

        result = await self.llm.complete(prompt)
        return self._map_mental_result(result.strip())
```

---

## 1.5 关键算法

### 算法1：状态回溯优化

**描述**：从快照快速恢复历史状态

**步骤**：
1. 查找最近的前序快照
2. 加载快照状态
3. 逐章应用状态变迁
4. 返回目标章节状态

**复杂度**：O(n)，n为快照到目标章节数

```python
async def optimized_rollback(
    character_id: str,
    target_chapter: int
) -> CharacterState:
    # 查找最近快照
    snapshot = await find_nearest_snapshot(character_id, target_chapter)

    if not snapshot:
        return await full_rollback(character_id, target_chapter)

    # 从快照恢复
    state = snapshot.states[character_id]

    # 增量应用
    for ch in range(snapshot.chapter + 1, target_chapter + 1):
        transition = await get_transition(character_id, ch)
        state = apply_transition(state, transition)

    return state
```

### 算法2：关系图聚类

**描述**：基于势力划分关系聚类

**步骤**：
1. 按势力分组角色
2. 计算势力内关系密度
3. 合并高密度聚类
4. 标记关键角色

**复杂度**：O(n²)，n为角色数

---

## 1.6 配置说明

```python
class CharacterStateConfig(BaseModel):
    """人物状态追踪配置"""

    # LLM配置
    extract_model: str = "gpt-4o-mini"
    analysis_model: str = "gpt-4o"

    # 验证配置
    strict_realm_monotonic: bool = True
    allow_resurrection: bool = False
    max_age_growth: int = 200  # 最大年龄增长

    # 快照配置
    snapshot_interval: int = 10  # 每10章快照
    max_recent_snapshots: int = 50

    # 缓存配置
    cache_ttl_seconds: int = 3600

    # 提取配置
    enable_llm_extraction: bool = True
    llm_fallback_enabled: bool = True
```

---

## 1.7 错误处理

```python
class CharacterStateError(Exception):
    """基础错误"""
    pass

class StateExtractError(CharacterStateError):
    """状态提取失败"""
    pass

class StateValidationError(CharacterStateError):
    """状态验证失败"""
    pass

class CharacterNotFoundError(CharacterStateError):
    """角色不存在"""
    pass

class SnapshotNotFoundError(CharacterStateError):
    """快照不存在"""
    pass
```

---

## 1.8 性能优化

| 优化项 | 方法 | 效果 |
|--------|------|------|
| 状态缓存 | Redis缓存最近状态 | 减少DB查询 |
| 批量提取 | 并行提取多个角色 | 降低LLM调用 |
| 快照策略 | 定期快照+增量回溯 | 加速历史查询 |
| 关系图缓存 | 缓存完整关系图 | 减少重复计算 |
