"""软校验规则引擎 - 基于 LLM 的一致性检查。

该模块实现基于 LLM 的一致性检查，用于处理语义级冲突和主观质量判断。

与硬校验的区别：
- 硬校验：基于 SQL 的确定性检测，零幻觉
- 软校验：基于 LLM 的语义理解，处理复杂逻辑和主观判断
"""

import json
import logging
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from src.services.llm_client import LLMClient
from src.validators.hard_validator import Conflict, ConflictSeverity, ConflictType

logger = logging.getLogger(__name__)


class FactType(str, Enum):
    """事实类型。

    - character_state: 角色状态变化（境界、位置、关系等）
    - item_event: 物品事件（获得、消耗、损毁等）
    - location_info: 地点信息
    - plot_event: 剧情事件
    - technique_learned: 功法习得
    """

    CHARACTER_STATE = "character_state"
    ITEM_EVENT = "item_event"
    LOCATION_INFO = "location_info"
    PLOT_EVENT = "plot_event"
    TECHNIQUE_LEARNED = "technique_learned"


@dataclass
class Fact:
    """事实记录。

    Attributes:
        id: 事实ID
        type: 事实类型
        entities: 涉及的实体列表
        chapter: 章节号
        content: 事实内容描述
        is_active: 是否有效（某些事实可能被后续剧情覆盖）
        metadata: 额外的元数据
    """

    id: str
    type: FactType
    entities: list[str]
    chapter: int
    content: str
    is_active: bool = True
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """转换为字典格式。"""
        return {
            "id": self.id,
            "type": self.type.value,
            "entities": self.entities,
            "chapter": self.chapter,
            "content": self.content,
            "is_active": self.is_active,
            "metadata": self.metadata,
        }


@dataclass
class ConsistencyCheckResult:
    """一致性检查结果。

    Attributes:
        total_facts: 新增事实总数
        conflicts: 冲突列表
        conflict_rate: 冲突率（conflicts / total_facts）
        has_critical_conflict: 是否有致命冲突
        new_facts: 新提取的事实列表
    """

    total_facts: int
    conflicts: list[Conflict]
    conflict_rate: float
    has_critical_conflict: bool
    new_facts: list[Fact] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """转换为字典格式。"""
        return {
            "total_facts": self.total_facts,
            "conflicts": [c.to_dict() if hasattr(c, "to_dict") else c for c in self.conflicts],
            "conflict_rate": self.conflict_rate,
            "has_critical_conflict": self.has_critical_conflict,
            "new_facts": [f.to_dict() for f in self.new_facts],
        }


class ConsistencyChecker:
    """
    一致性检查器 - 基于 LLM 的软校验。

    功能：
    1. 从章节内容中提取事实
    2. 与事实库对比检测冲突
    3. 应用冲突检测规则
    4. 生成冲突报告
    """

    def __init__(
        self,
        llm_client: LLMClient | None = None,
        model: str = "qwen-plus",
    ) -> None:
        """
        初始化一致性检查器。

        Args:
            llm_client: LLM 客户端
            model: 使用的模型
        """
        self.llm = llm_client or LLMClient()
        self.model = model

    async def check(
        self,
        chapter_content: Any,
        fact_store: Any,
        chapter_number: int | None = None,
    ) -> ConsistencyCheckResult:
        """
        执行一致性检查。

        Args:
            chapter_content: 章节内容（需要有 content 和 chapter_number 属性，或传入纯文本）
            fact_store: 事实库
            chapter_number: 章节号（如果 chapter_content 没有 chapter_number 属性，必须提供此参数）

        Returns:
            ConsistencyCheckResult: 检查结果

        Raises:
            ValueError: 如果无法获取章节号
        """
        # 获取章节文本
        if hasattr(chapter_content, "content"):
            text = chapter_content.content
        else:
            text = str(chapter_content)

        # 获取章节号（优先级：参数 > 对象属性 > 报错）
        if chapter_number is not None:
            # 使用显式传入的章节号
            pass
        elif hasattr(chapter_content, "chapter_number"):
            chapter_number = chapter_content.chapter_number
        else:
            raise ValueError(
                "无法获取章节号：请传入包含 chapter_number 属性的对象，"
                "或通过 chapter_number 参数指定章节号"
            )

        # 1. 提取事实
        new_facts = await self._extract_facts(text, chapter_number)

        # 2. 检测冲突
        conflicts = await self._detect_conflicts(new_facts, fact_store)

        # 3. 计算冲突率
        total_facts = len(new_facts)
        conflict_rate = len(conflicts) / total_facts if total_facts > 0 else 0

        # 4. 检查是否有致命冲突
        has_critical = any(
            c.severity == ConflictSeverity.CRITICAL
            for c in conflicts
        )

        return ConsistencyCheckResult(
            total_facts=total_facts,
            conflicts=conflicts,
            conflict_rate=conflict_rate,
            has_critical_conflict=has_critical,
            new_facts=new_facts,
        )

    async def _extract_facts(self, chapter_text: str, chapter_number: int) -> list[Fact]:
        """
        从章节内容中提取事实。

        提取类型：
        - 角色境界变化
        - 角色位置变化
        - 角色关系变化
        - 新出现的物品/功法
        - 新出现的地点

        Args:
            chapter_text: 章节文本

        Returns:
            list[Fact]: 提取的事实列表
        """
        prompt = f"""请从以下章节内容中提取需要记录的事实信息。

章节内容：
```
{chapter_text}
```

请提取以下类型的事实：
1. **角色状态变化**：境界突破、位置变化、关系变化
2. **物品事件**：获得物品、消耗物品、物品损毁
3. **功法习得**：新学习的功法
4. **地点信息**：新出现的地点
5. **剧情事件**：重要的剧情转折

输出格式（JSON）：
```json
{{
  "facts": [
    {{
      "type": "character_state|item_event|technique_learned|location_info|plot_event",
      "entities": ["实体名称列表"],
      "content": "事实描述",
      "importance": "high|medium|low"
    }}
  ]
}}
```

请只输出 JSON，不要其他内容。"""

        try:
            llm_response = await self.llm.chat(
                messages=[
                    {
                        "role": "system",
                        "content": "你是一位专业的小说事实提取专家，擅长从文本中识别关键事实信息。",
                    },
                    {"role": "user", "content": prompt},
                ],
                model=self.model,
                temperature=0.1,
            )

            # 解析响应（llm_response 是 LLMResponse 对象，需要取 content 属性）
            result = self._parse_llm_response(llm_response.content)

            facts = []
            for i, fact_data in enumerate(result.get("facts", [])):
                facts.append(
                    Fact(
                        # 使用 UUID 确保唯一性，格式: fact-{chapter_number}-{uuid}
                        id=f"fact-{chapter_number}-{uuid.uuid4().hex[:8]}",
                        type=FactType(fact_data.get("type", "plot_event")),
                        entities=fact_data.get("entities", []),
                        chapter=chapter_number,
                        content=fact_data.get("content", ""),
                        metadata={"importance": fact_data.get("importance", "medium")},
                    )
                )

            logger.info(f"成功提取 {len(facts)} 个事实")
            return facts

        except Exception as e:
            logger.error(f"事实提取失败: {e}")
            return []

    def _parse_llm_response(self, response: str) -> dict[str, Any]:
        """解析 LLM 响应，提取 JSON。"""
        # 尝试直接解析
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            # 尝试提取 JSON 代码块
            import re

            json_match = re.search(r"```json\s*(.*?)\s*```", response, re.DOTALL)
            if json_match:
                try:
                    return json.loads(json_match.group(1))
                except json.JSONDecodeError:
                    pass

            # 尝试提取大括号内容
            brace_match = re.search(r"\{.*\}", response, re.DOTALL)
            if brace_match:
                try:
                    return json.loads(brace_match.group(0))
                except json.JSONDecodeError:
                    pass

            # 解析失败，返回空结果
            logger.warning(f"无法解析 LLM 响应: {response[:200]}")
            return {"facts": []}

    async def _detect_conflicts(
        self,
        new_facts: list[Fact],
        fact_store: Any,
    ) -> list[Conflict]:
        """
        检测事实冲突。

        Args:
            new_facts: 新提取的事实列表
            fact_store: 事实库

        Returns:
            list[Conflict]: 检测到的冲突列表
        """
        conflicts = []

        for fact in new_facts:
            # 应用冲突检测规则
            fact_conflicts = await self._apply_rules(fact, fact_store)
            conflicts.extend(fact_conflicts)

        return conflicts

    async def _apply_rules(
        self,
        fact: Fact,
        fact_store: Any,
    ) -> list[Conflict]:
        """
        对单个事实应用冲突检测规则。

        规则类型：
        - 语义级矛盾检测（需要 LLM 判断）
        - 逻辑一致性检查
        - 合理性评估

        Args:
            fact: 待检测的事实
            fact_store: 事实库

        Returns:
            list[Conflict]: 检测到的冲突列表
        """
        conflicts = []

        # 获取相关历史事实
        historical_facts = await self._get_related_facts(fact, fact_store)

        # 如果没有相关历史，跳过检查
        if not historical_facts:
            return conflicts

        # 使用 LLM 检测语义级冲突
        prompt = f"""请判断以下新事实与历史事实是否存在冲突。

历史事实：
{self._format_facts(historical_facts)}

新事实：
- 类型：{fact.type.value}
- 实体：{', '.join(fact.entities)}
- 内容：{fact.content}

请检查是否存在以下类型的冲突：
1. **矛盾冲突**：新事实与历史事实直接矛盾
2. **逻辑冲突**：新事实违反已建立的逻辑
3. **合理性问题**：新事实在当前语境下不合理

输出格式（JSON）：
```json
{{
  "has_conflict": true/false,
  "conflicts": [
    {{
      "type": "contradiction|logic|plausibility",
      "severity": "critical|major|minor",
      "description": "冲突描述",
      "related_fact": "相关历史事实内容",
      "suggestion": "修复建议"
    }}
  ]
}}
```

请只输出 JSON，不要其他内容。"""

        try:
            llm_response = await self.llm.chat(
                messages=[
                    {
                        "role": "system",
                        "content": "你是一位专业的小说一致性检查专家，擅长识别内容中的冲突和矛盾。",
                    },
                    {"role": "user", "content": prompt},
                ],
                model=self.model,
                temperature=0.1,
            )

            result = self._parse_llm_response(llm_response.content)

            if result.get("has_conflict", False):
                for conflict_data in result.get("conflicts", []):
                    # 映射冲突类型
                    type_mapping = {
                        "contradiction": ConflictType.REALM_REGRESSION,
                        "logic": ConflictType.LOCATION_PLAUSIBILITY,
                        "plausibility": ConflictType.ITEM_CONSUMPTION,
                    }

                    # 映射严重程度
                    severity_mapping = {
                        "critical": ConflictSeverity.CRITICAL,
                        "major": ConflictSeverity.MAJOR,
                        "minor": ConflictSeverity.MINOR,
                    }

                    conflicts.append(
                        Conflict(
                            rule=f"CSR-{fact.type.value.upper()}",
                            type=type_mapping.get(
                                conflict_data.get("type", "logic"),
                                ConflictType.LOCATION_PLAUSIBILITY,
                            ),
                            severity=severity_mapping.get(
                                conflict_data.get("severity", "minor"),
                                ConflictSeverity.MINOR,
                            ),
                            description=conflict_data.get("description", ""),
                            entity_name=fact.entities[0] if fact.entities else None,
                            suggested_fix=conflict_data.get("suggestion"),
                            metadata={
                                "fact_id": fact.id,
                                "related_fact": conflict_data.get("related_fact"),
                            },
                        )
                    )

        except Exception as e:
            logger.error(f"冲突检测失败: {e}")

        return conflicts

    async def _get_related_facts(
        self,
        fact: Fact,
        fact_store: Any,
    ) -> list[Any]:
        """
        从事实库中获取与当前事实相关的历史事实。

        Args:
            fact: 当前事实
            fact_store: 事实库

        Returns:
            list: 相关的历史事实列表
        """
        # 如果 fact_store 有查询方法，使用它
        if hasattr(fact_store, "get_related_facts"):
            # 判断是同步还是异步方法
            import inspect

            method = getattr(fact_store, "get_related_facts")
            if inspect.iscoroutinefunction(method):
                # 异步方法
                return await method(fact)
            else:
                # 同步方法
                return method(fact)

        # 否则返回空列表
        return []

    def _format_facts(self, facts: list[Any]) -> str:
        """格式化事实列表为文本。"""
        lines = []
        for fact in facts:
            if isinstance(fact, Fact):
                lines.append(
                    f"- [{fact.chapter}] {fact.type.value}: {fact.content}"
                )
            elif isinstance(fact, dict):
                lines.append(
                    f"- [{fact.get('chapter', '?')}] {fact.get('type', '?')}: {fact.get('content', '')}"
                )
            else:
                lines.append(f"- {fact}")
        return "\n".join(lines)


class FactStore:
    """
    事实库 - 存储和查询项目中的所有事实。

    提供方法：
    - add_fact: 添加新事实
    - get_related_facts: 获取相关事实
    - search: 搜索事实
    - deactivate: 停用事实（被新事实覆盖）
    """

    def __init__(self) -> None:
        """初始化事实库。"""
        self._facts: dict[str, Fact] = {}

    def add_fact(self, fact: Fact) -> None:
        """添加新事实。"""
        self._facts[fact.id] = fact

    def get_fact(self, fact_id: str) -> Fact | None:
        """获取单个事实。"""
        return self._facts.get(fact_id)

    def get_related_facts(
        self,
        fact: Fact,
        entity_name: str | None = None,
        fact_type: FactType | None = None,
    ) -> list[Fact]:
        """
        获取相关事实。

        Args:
            fact: 参考事实
            entity_name: 实体名称过滤
            fact_type: 事实类型过滤

        Returns:
            list[Fact]: 相关事实列表
        """
        related = []

        for f in self._facts.values():
            if not f.is_active:
                continue

            # 检查实体关联
            if entity_name and entity_name not in f.entities:
                continue

            # 检查类型关联
            if fact_type and f.type != fact_type:
                continue

            # 检查实体是否有关联
            if any(e in fact.entities for e in f.entities):
                related.append(f)

        return sorted(related, key=lambda f: f.chapter)

    def search(
        self,
        keyword: str,
        limit: int = 10,
    ) -> list[Fact]:
        """
        搜索事实。

        Args:
            keyword: 搜索关键词
            limit: 返回数量限制

        Returns:
            list[Fact]: 匹配的事实列表
        """
        results = []

        for fact in self._facts.values():
            if not fact.is_active:
                continue

            # 在内容中搜索关键词
            if keyword in fact.content or keyword in " ".join(fact.entities):
                results.append(fact)

        return results[:limit]

    def deactivate(self, fact_id: str) -> None:
        """停用事实。"""
        if fact_id in self._facts:
            self._facts[fact_id].is_active = False
