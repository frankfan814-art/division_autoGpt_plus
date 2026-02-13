"""Validators 规则引擎模块 - 双轨校验系统。

该模块提供质量审核的双轨校验机制：
- HardValidator: 基于规则的硬校验引擎，确定性地检测数值型和状态型冲突
- ConsistencyChecker: 基于 LLM 的软校验引擎，处理语义级冲突和主观质量判断

双轨校验并行执行，结果合并后提供完整的冲突报告。
"""

from src.validators.consistency_checker import (
    ConsistencyChecker,
    ConsistencyCheckResult,
    Fact,
    FactType,
    FactStore,
)
from src.validators.hard_validator import (
    Conflict,
    ConflictSeverity,
    ConflictType,
    DualTrackValidator,
    EntityExtractor,
    EntityMention,
    HardValidator,
)

__all__ = [
    # 硬校验
    "HardValidator",
    "EntityExtractor",
    "EntityMention",
    "Conflict",
    "ConflictSeverity",
    "ConflictType",
    # 软校验
    "ConsistencyChecker",
    "ConsistencyCheckResult",
    "Fact",
    "FactType",
    "FactStore",
    # 双轨校验
    "DualTrackValidator",
]

# 版本信息
__version__ = "0.1.0"
__author__ = "Novel AI Team"
