# M01 实现指南

## 1.1 技术选型

| 组件 | 技术选型 | 版本 |
|------|----------|------|
| 语言 | Python | 3.11+ |
| 框架 | FastAPI | 0.109+ |
| 数据验证 | Pydantic | 2.0+ |
| 内容审核 | OpenAI Moderation API | - |

---

## 1.2 目录结构

```
src/engines/project-positioning/
├── __init__.py           # 引擎入口
├── core.py              # 核心逻辑
├── models.py            # 数据模型
├── api.py               # API接口
├── config.py            # 配置管理
├── validators.py        # 内容验证器
├── generators.py        # 配置生成器
└── tests/
    ├── __init__.py
    ├── test_core.py
    ├── test_api.py
    └── test_validators.py
```

---

## 1.3 核心类设计

### ProjectPositioningEngine

```python
class ProjectPositioningEngine(BaseEngine):
    """项目定位与约束定义引擎"""

    metadata = EngineMetadata(
        id='engine.project-position',
        name='项目定位引擎',
        version='1.0.0',
        category=EngineCategory.FOUNDATION,
        description='定义项目的基本属性和创作边界',
        author='System',
        tags=['foundation', 'config', 'constraints']
    )

    def __init__(self, config: EngineConfig):
        super().__init__(config)
        self.config_generator = ConfigGenerator()
        self.constraint_validator = ConstraintValidator()
        self.content_moderator = ContentModerator()

    async def generate_config(
        self,
        preferences: UserPreferences
    ) -> ProjectConfig:
        """生成项目配置"""
        # 1. 验证输入
        self._validate_preferences(preferences)

        # 2. 生成基础配置
        config = await self.config_generator.generate(preferences)

        # 3. 应用约束
        config = self._apply_constraints(config)

        # 4. 保存配置
        await self._save_config(config)

        return config

    async def validate_constraints(
        self,
        content: ContentToCheck
    ) -> ValidationResult:
        """验证约束条件"""
        return await self.constraint_validator.validate(
            content,
            self.current_config
        )
```

---

## 1.4 关键算法

### 算法1：配置生成算法

**描述**：根据用户偏好生成完整的项目配置

**步骤**：
1. 获取用户输入偏好
2. 根据题材类型填充默认配置
3. 根据目标受众调整风格参数
4. 根据篇幅要求计算更新节奏
5. 验证配置完整性
6. 返回完整配置

**复杂度**：O(1)

```python
async def generate_config(
    self,
    preferences: UserPreferences
) -> ProjectConfig:
    # 获取默认配置模板
    template = await self._get_template(preferences.genre)

    # 覆盖用户指定值
    config = self._merge_preferences(template, preferences)

    # 计算衍生值
    config.scale.total_words = (
        config.scale.total_chapters * config.scale.words_per_chapter
    )
    config.scale.update_schedule.expected_duration_days = (
        config.scale.total_chapters / config.scale.update_schedule.chapters_per_day
    )

    return config
```

### 算法2：约束检测算法

**描述**：检测内容是否违反约束条件

**步骤**：
1. 调用内容审核API检测敏感内容
2. 检查风格一致性
3. 检查题材适配性
4. 汇总违规结果
5. 生成修改建议

**复杂度**：O(n)，n为内容长度

```python
async def validate_constraints(
    self,
    content: str
) -> ValidationResult:
    violations = []

    # 并行执行各种检查
    results = await asyncio.gather(
        self._check_political(content),
        self._check_religious(content),
        self._check_violent(content),
        self._check_style(content)
    )

    # 汇总结果
    for result in results:
        violations.extend(result.violations)

    # 生成建议
    suggestions = self._generate_suggestions(violations)

    return ValidationResult(
        valid=len(violations) == 0,
        violations=violations,
        suggestions=suggestions
    )
```

---

## 1.5 配置说明

```python
class EngineConfig(BaseModel):
    """引擎配置"""
    # 内容审核配置
    moderation_api_key: str = Field(default="")
    moderation_threshold: float = Field(default=0.5)

    # 默认值配置
    default_chapters_per_day: int = Field(default=2)
    default_words_per_chapter: int = Field(default=3000)

    # 检测器开关
    enable_political_check: bool = Field(default=True)
    enable_religious_check: bool = Field(default=True)
    enable_violent_check: bool = Field(default=True)
```

**配置项**：

| 配置项 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| moderation_api_key | str | - | 内容审核API密钥 |
| moderation_threshold | float | 0.5 | 审核阈值 |
| enable_political_check | bool | true | 是否启用政治检测 |
| enable_religious_check | bool | true | 是否启用宗教检测 |

---

## 1.6 错误处理

```python
class ProjectPositioningError(Exception):
    """引擎基础错误"""
    pass

class InvalidGenreError(ProjectPositioningError):
    """无效的题材类型"""
    pass

class InvalidAudienceError(ProjectPositioningError):
    """无效的受众配置"""
    pass

class ConstraintViolationError(ProjectPositioningError):
    """约束违规错误"""
    def __init__(self, violations: List[Violation]):
        self.violations = violations
        super().__init__(f"检测到 {len(violations)} 个约束违规")
```

---

## 1.7 性能优化

| 优化项 | 优化方法 | 效果 |
|--------|----------|------|
| 配置生成 | 缓存默认配置模板 | 减少50%生成时间 |
| 约束检测 | 并行执行多种检测 | 减少70%检测时间 |
| 内容审核 | 批量API调用 | 减少80%网络开销 |

---

## 1.8 日志规范

```python
logger.info("生成项目配置", extra={
    "engine_id": self.metadata.id,
    "user_preferences": preferences.dict(),
})

logger.warning("检测到约束违规", extra={
    "engine_id": self.metadata.id,
    "violations_count": len(violations),
    "violation_types": [v.type for v in violations],
})
```

**日志级别**：

| 级别 | 使用场景 |
|------|----------|
| DEBUG | 配置生成详细步骤 |
| INFO | 关键操作（生成、验证） |
| WARNING | 检测到违规但不严重 |
| ERROR | 检测到严重违规或操作失败 |
