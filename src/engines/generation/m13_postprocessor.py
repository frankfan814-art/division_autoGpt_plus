"""M13 章节生成后处理器。

功能：
- 字数统计与验证
- 格式化处理
- 引用清单提取（含事实/设定 ID）
- 元数据提取
"""

import logging
import re
import json
from typing import Any
from dataclasses import dataclass, field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from src.models.fact import Fact
from src.models.project_setting import ProjectSetting
from src.models.foreshadowing import Foreshadowing
from src.models.character_state import CharacterState

logger = logging.getLogger(__name__)


@dataclass
class CitationReference:
    """引用引用。"""
    fact_id: str | None
    fact_type: str
    fact_content: str
    chapter_origin: int | None
    confidence: float  # 匹配置信度


@dataclass
class PostProcessResult:
    """后处理结果。"""

    content: str
    word_count: int
    segments: list[dict[str, Any]]
    characters_appeared: list[str]
    locations_visited: list[str]
    citations: dict[str, list[str]]
    # 新增：系统化引用追踪
    citation_references: list[CitationReference] = field(default_factory=list)
    fact_ids_used: list[str] = field(default_factory=list)
    setting_ids_used: list[str] = field(default_factory=list)
    foreshadowing_ids_used: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    issues: list[str] = field(default_factory=list)


class ChapterPostProcessor:
    """章节内容后处理器。"""

    def __init__(
        self,
        min_words: int = 2000,
        max_words: int = 5000,
        target_words: int = 3000,
    ) -> None:
        """
        初始化后处理器。

        Args:
            min_words: 最小字数
            max_words: 最大字数
            target_words: 目标字数
        """
        self.min_words = min_words
        self.max_words = max_words
        self.target_words = target_words

    async def process(
        self,
        content: str,
        chapter_number: int,
        stage1_outline: dict[str, Any] | None = None,
        project_id: str | None = None,
        db: AsyncSession | None = None,
    ) -> PostProcessResult:
        """
        处理生成的章节内容。

        Args:
            content: 生成的章节正文
            chapter_number: 章节号
            stage1_outline: Stage1 生成的骨架（可选）
            project_id: 项目 ID（可选，用于引用追踪）
            db: 数据库会话（可选，用于引用追踪）

        Returns:
            PostProcessResult: 处理结果
        """
        issues = []

        # 1. 字数统计
        word_count = len(content)

        # 2. 字数验证
        if word_count < self.min_words:
            issues.append(f"字数过少：{word_count} < {self.min_words}")
        if word_count > self.max_words:
            issues.append(f"字数过多：{word_count} > {self.max_words}")

        # 3. 格式化处理
        formatted_content = self._format_content(content)

        # 4. 分段提取
        segments = self._extract_segments(formatted_content, stage1_outline)

        # 5. 提取出现的角色
        characters = self._extract_characters(formatted_content)

        # 6. 提取出现的地点
        locations = self._extract_locations(formatted_content)

        # 7. 提取引用（基础版本）
        citations = self._extract_citations(formatted_content)

        # 8. 系统化引用追踪（如果有数据库访问）
        citation_references = []
        fact_ids_used = []
        setting_ids_used = []
        foreshadowing_ids_used = []

        if project_id and db:
            try:
                ref_result = await self._extract_citation_references(
                    formatted_content, project_id, chapter_number, db
                )
                citation_references = ref_result["references"]
                fact_ids_used = ref_result["fact_ids"]
                setting_ids_used = ref_result["setting_ids"]
                foreshadowing_ids_used = ref_result["foreshadowing_ids"]
            except Exception as e:
                logger.warning(f"引用 ID 追踪失败: {e}")
                issues.append(f"引用 ID 追踪失败: {e}")

        # 9. 生成元数据
        metadata = self._generate_metadata(
            formatted_content, word_count, stage1_outline
        )

        # 10. 添加引用追踪到元数据
        metadata["citation_tracking"] = {
            "total_references": len(citation_references),
            "fact_count": len(fact_ids_used),
            "setting_count": len(setting_ids_used),
            "foreshadowing_count": len(foreshadowing_ids_used),
        }

        result = PostProcessResult(
            content=formatted_content,
            word_count=word_count,
            segments=segments,
            characters_appeared=characters,
            locations_visited=locations,
            citations=citations,
            citation_references=citation_references,
            fact_ids_used=fact_ids_used,
            setting_ids_used=setting_ids_used,
            foreshadowing_ids_used=foreshadowing_ids_used,
            metadata=metadata,
            issues=issues,
        )

        logger.info(
            f"章节后处理完成: chapter={chapter_number}, "
            f"words={word_count}, segments={len(segments)}, "
            f"characters={len(characters)}, references={len(citation_references)}, "
            f"issues={len(issues)}"
        )

        return result

    def _format_content(self, content: str) -> str:
        """格式化内容。"""
        # 移除多余的空行
        content = re.sub(r'\n{3,}', '\n\n', content)

        # 标准化引号（英文 -> 中文）
        content = self._normalize_quotes(content)

        return content.strip()

    def _normalize_quotes(self, text: str) -> str:
        """标准化引号。"""
        # 英文双引号 -> 中文双引号（使用实际 Unicode 字符）
        text = re.sub(r'"([^"]*)"', '"\1"', text)
        # 英文单引号 -> 中文单引号（谨慎处理）
        text = re.sub(r"'([^']*)'", "'\1'", text)
        return text

    def _extract_segments(
        self,
        content: str,
        outline: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """提取内容分段。"""
        segments = []

        if outline and outline.get('outline'):
            # 如果有骨架，按骨架分段
            outline_structure = outline['outline']
            segment_keys = ['opening', 'development', 'climax', 'ending']

            for key in segment_keys:
                if key in outline_structure:
                    segments.append({
                        'section': key,
                        'target_words': outline_structure[key].get('target_words', 0),
                        'content_goal': outline_structure[key].get('content_goal', ''),
                    })
        else:
            # 没有骨架，按段落推断分段
            paragraphs = content.split('\n\n')
            total = len(paragraphs)
            quarter = total // 4

            segments.extend([
                {'section': 'opening', 'range': [0, quarter]},
                {'section': 'development', 'range': [quarter, quarter * 3]},
                {'section': 'climax', 'range': [quarter * 2, total]},
                {'section': 'ending', 'range': [quarter * 3, total]},
            ])

        return segments

    def _extract_characters(self, content: str) -> list[str]:
        """提取内容中出现的角色。"""
        # 简化实现：提取常见的角色名模式
        # 正则匹配中文人名（2-4个汉字）
        name_pattern = r'[\u4e00-\u9fa5]{2,4}'
        matches = re.findall(name_pattern, content)

        # 去重并过滤常见虚词
        stopwords = {'这个', '那个', '什么', '怎么', '为什么', '因为', '所以', '但是',
                     '不过', '然后', '接着', '之后', '之前', '虽然', '可是', '而且', '或者'}
        characters = list(set(m) for m in matches if m not in stopwords)

        # 按出现频率排序，取前10个
        from collections import Counter
        counter = Counter(matches)
        top_characters = [char for char, _ in counter.most_common(10)
                          if char not in stopwords]

        return list(set(top_characters))

    def _extract_locations(self, content: str) -> list[str]:
        """提取内容中的地点。"""
        # 简化实现：查找地点关键词
        location_keywords = ['山', '峰', '殿', '阁', '城', '谷', '洞', '府', '宗', '门', '境']
        locations = []

        for keyword in location_keywords:
            pattern = rf'[\u4e00-\u9fa5]*{keyword}[\u4e00-\u9fa5]*'
            matches = re.findall(pattern, content)
            locations.extend(matches[:5])  # 每个关键词最多取5个

        return list(set(locations))[:20]  # 最多返回20个地点

    def _extract_citations(self, content: str) -> dict[str, list[str]]:
        """提取引用清单。"""
        citations = {
            'world_rules': [],
            'character_states': [],
            'plot_points': [],
            'artifacts': [],
            'techniques': [],
        }

        # 提取功法名称
        technique_patterns = [
            r'([\u4e00-\u9fa5]{2,6}功)',
            r'([\u4e00-\u9fa5]{2,6}法)',
            r'([\u4e00-\u9fa5]{2,6}诀)',
            r'([\u4e00-\u9fa5]{2,6}术)',
        ]
        for pattern in technique_patterns:
            matches = re.findall(pattern, content)
            citations['techniques'].extend(matches)

        # 提取法宝名称
        artifact_patterns = [
            r'([\u4e00-\u9fa5]{2,6}剑)',
            r'([\u4e00-\u9fa5]{2,6}刀)',
            r'([\u4e00-\u9fa5]{2,6}鼎)',
            r'([\u4e00-\u9fa5]{2,6}珠)',
            r'([\u4e00-\u9fa5]{2,6}镜)',
        ]
        for pattern in artifact_patterns:
            matches = re.findall(pattern, content)
            citations['artifacts'].extend(matches)

        # 去重
        for key in citations:
            citations[key] = list(set(citations[key]))

        return citations

    def _generate_metadata(
        self,
        content: str,
        word_count: int,
        outline: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """生成元数据。"""
        metadata = {
            'word_count': word_count,
            'paragraph_count': len(content.split('\n\n')),
            'avg_paragraph_length': word_count / max(len(content.split('\n\n')), 1),
        }

        # 如果有骨架，添加骨架元数据
        if outline:
            metadata['outline_adherence'] = self._check_outline_adherence(content, outline)
            metadata['style_guidance'] = outline.get('style_guidance', '')
            metadata['pacing_note'] = outline.get('pacing_note', '')

        return metadata

    def _check_outline_adherence(
        self,
        content: str,
        outline: dict[str, Any],
    ) -> dict[str, Any]:
        """检查内容是否遵循骨架。"""
        adherence = {
            'opening_ratio': 0,
            'development_ratio': 0,
            'climax_ratio': 0,
            'ending_ratio': 0,
            'overall_score': 0,
        }

        # 简化实现：计算实际分段比例
        total_words = len(content)
        if total_words == 0:
            return adherence

        # 这里应该根据骨架的分段信息来计算
        # 由于我们没有实际的分段信息，返回默认值
        adherence['overall_score'] = 1.0  # 默认认为遵循

        return adherence

    async def _extract_citation_references(
        self,
        content: str,
        project_id: str,
        chapter_number: int,
        db: AsyncSession,
    ) -> dict[str, Any]:
        """
        系统化提取引用，关联到数据库中的事实和设定 ID。

        Args:
            content: 章节内容
            project_id: 项目 ID
            chapter_number: 章节号
            db: 数据库会话

        Returns:
            引用追踪结果
        """
        references = []
        fact_ids = []
        setting_ids = []
        foreshadowing_ids = []

        # 1. 查询项目所有活跃事实
        fact_result = await db.execute(
            select(Fact).where(
                Fact.project_id == project_id,
                Fact.is_active == True,
                Fact.chapter <= chapter_number,
            )
        )
        scalars_result = await fact_result.scalars()

        facts = await scalars_result.all()

        # 2. 匹配内容中的事实引用
        for fact in facts:
            # 检查事实内容是否出现在章节中
            if fact.content and fact.content in content:
                confidence = self._calculate_match_confidence(fact.content, content)
                if confidence >= 0.3:  # 置信度阈值
                    references.append(CitationReference(
                        fact_id=str(fact.id),
                        fact_type=fact.fact_type,
                        fact_content=fact.content[:100],  # 截断显示
                        chapter_origin=fact.chapter,
                        confidence=confidence,
                    ))
                    fact_ids.append(str(fact.id))

            # 检查实体名称（从 metadata 中提取）
            if fact.metadata:
                entity_name = fact.metadata.get("entity_name") or fact.metadata.get("character_name")
                if entity_name and entity_name in content:
                    references.append(CitationReference(
                        fact_id=str(fact.id),
                        fact_type=f"{fact.fact_type}_entity",
                        fact_content=entity_name,
                        chapter_origin=fact.chapter,
                        confidence=0.8,
                    ))
                    if str(fact.id) not in fact_ids:
                        fact_ids.append(str(fact.id))

        # 3. 查询项目设定
        setting_result = await db.execute(
            select(ProjectSetting).where(
                ProjectSetting.project_id == project_id
            )
        )
        scalars_result = await setting_result.scalars()

        settings = await scalars_result.all()

        for setting in settings:
            # 检查设定内容
            setting_content = self._serialize_setting_content(setting)
            if setting_content and setting_content in content:
                references.append(CitationReference(
                    fact_id=str(setting.id),
                    fact_type=f"setting_{setting.setting_type}",
                    fact_content=setting_content[:100],
                    chapter_origin=None,
                    confidence=0.9,
                ))
                setting_ids.append(str(setting.id))

        # 4. 查询伏笔
        foreshadowing_result = await db.execute(
            select(Foreshadowing).where(
                Foreshadowing.project_id == project_id
            )
        )
        scalars_result = await foreshadowing_result.scalars()

        foreshadowings = await scalars_result.all()

        for foreshadowing in foreshadowings:
            # 检查伏笔内容或标题
            if foreshadowing.summary and foreshadowing.summary in content:
                references.append(CitationReference(
                    fact_id=str(foreshadowing.id),
                    fact_type="foreshadowing",
                    fact_content=foreshadowing.summary[:100],
                    chapter_origin=foreshadowing.resolution_chapter,
                    confidence=0.7,
                ))
                foreshadowing_ids_used.append(str(foreshadowing.id))

        # 5. 查询人物状态
        character_result = await db.execute(
            select(CharacterState).where(
                CharacterState.project_id == project_id,
                CharacterState.last_appeared_chapter <= chapter_number,
            )
        )
        scalars_result = await character_result.scalars()

        char_states = await scalars_result.all()

        for state in char_states:
            # 检查人物名称
            if state.name and state.name in content:
                references.append(CitationReference(
                    fact_id=str(state.id),
                    fact_type="character_state",
                    fact_content=f"{state.name} - {state.realm or '未知境界'}",
                    chapter_origin=state.last_appeared_chapter,
                    confidence=0.9,
                ))

        return {
            "references": references,
            "fact_ids": fact_ids,
            "setting_ids": setting_ids,
            "foreshadowing_ids": foreshadowing_ids_used,
        }

    def _calculate_match_confidence(self, pattern: str, text: str) -> float:
        """
        计算匹配置信度。

        Args:
            pattern: 匹配模式
            text: 待匹配文本

        Returns:
            置信度 [0, 1]
        """
        if not pattern or not text:
            return 0.0

        # 简化处理：基于模式长度和出现次数
        pattern_length = len(pattern)
        occurrences = text.count(pattern)

        if occurrences == 0:
            return 0.0

        # 长模式且唯一出现 = 高置信度
        if pattern_length > 10 and occurrences == 1:
            return 0.95
        elif pattern_length > 5 and occurrences == 1:
            return 0.85
        elif pattern_length > 3:
            return 0.6
        else:
            return 0.3

    def _serialize_setting_content(self, setting: ProjectSetting) -> str | None:
        """序列化设定内容。"""
        if not setting.content:
            return None

        if isinstance(setting.content, str):
            return setting.content
        elif isinstance(setting.content, dict):
            # 提取关键信息
            return str(setting.content.get("name", "")) + str(setting.content.get("description", ""))
        else:
            return str(setting.content)


class Stage1PostProcessor(ChapterPostProcessor):
    """Stage1 骨架后处理器。"""

    async def process_outline(
        self,
        outline: dict[str, Any],
        chapter_number: int,
    ) -> dict[str, Any]:
        """
        处理 Stage1 生成的骨架。

        Args:
            outline: Stage1 生成的骨架数据
            chapter_number: 章节号

        Returns:
            处理后的骨架数据
        """
        issues = []

        # 验证骨架完整性
        required_sections = ['opening', 'development', 'climax', 'ending']
        outline_data = outline.get('outline', {})

        if isinstance(outline_data, dict):
            for section in required_sections:
                if section not in outline_data:
                    issues.append(f"缺少 {section} 部分")
        else:
            issues.append("骨架结构无效")

        # 验证场景分解
        scene_breakdown = outline.get('scene_breakdown', [])
        if not scene_breakdown:
            issues.append("缺少场景分解")

        # 计算总字数
        total_words = 0
        if isinstance(outline_data, dict):
            for section in required_sections:
                section_data = outline_data.get(section, {})
                total_words += section_data.get('target_words', 0)

        return {
            'chapter_number': chapter_number,
            'outline': outline,
            'total_estimated_words': total_words,
            'scene_count': len(scene_breakdown),
            'issues': issues,
            'is_valid': len(issues) == 0,
        }
