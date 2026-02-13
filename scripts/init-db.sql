-- AI 长篇玄幻小说创作系统 - 数据库初始化脚本
-- 用途: Docker Compose 启动时自动执行
-- 版本: 1.0.0

-- ========================================
-- 扩展安装
-- ========================================

-- 启用 pgvector 扩展（用于向量搜索）
CREATE EXTENSION IF NOT EXISTS vector;

-- 启用 uuid-ossp 扩展（用于 UUID 生成）
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 启用 btree_gin 扩展（用于全文搜索索引优化）
CREATE EXTENSION IF NOT EXISTS btree_gin;

-- ========================================
-- 基础枚举类型
-- ========================================

-- 项目状态枚举
CREATE TYPE project_status AS ENUM (
    'draft',          -- 草稿
    'in_progress',    -- 进行中
    'completed',      -- 已完成
    'paused',         -- 暂停
    'cancelled'       -- 已取消
);

-- 章节状态枚举
CREATE TYPE chapter_status AS ENUM (
    'draft',          -- 草稿
    'generating',     -- 生成中
    'reviewing',      -- 审核中
    'completed',      -- 已完成
    'failed',         -- 失败
    'needs_rewrite'   -- 需要重写
);

-- 引擎状态枚举
CREATE TYPE engine_status AS ENUM (
    'pending',        -- 待执行
    'running',        -- 运行中
    'success',        -- 成功
    'failed',         -- 失败
    'skipped'         -- 已跳过
);

-- 质量报告状态枚举
CREATE TYPE quality_status AS ENUM (
    'pending',        -- 待审核
    'passed',         -- 已通过
    'failed',         -- 未通过
    'needs_rewrite'   -- 需要重写
);

-- 伏笔状态枚举
CREATE TYPE foreshadowing_status AS ENUM (
    'planted',        -- 已埋设
    'developing',     -- 发展中
    'resolved',       -- 已回收
    'abandoned'       -- 已废弃
);

-- 记忆层级枚举
CREATE TYPE memory_level AS ENUM (
    'l1',             -- 热记忆 (Redis)
    'l2',             -- 温记忆 (最近 N 章)
    'l3'              -- 冷记忆 (全书设定)
);

-- ========================================
-- 基础函数
-- ========================================

-- 自动更新 updated_at 字段的函数
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- 自动生成项目 ID 的函数
CREATE OR REPLACE FUNCTION generate_project_id()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.id IS NULL OR NEW.id = '' THEN
        NEW.id := 'proj_' || encode(gen_random_bytes(12), 'hex');
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- 自动生成章节 ID 的函数
CREATE OR REPLACE FUNCTION generate_chapter_id()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.id IS NULL OR NEW.id = '' THEN
        NEW.id := 'chap_' || encode(gen_random_bytes(12), 'hex');
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- ========================================
-- 初始数据（可选）
-- ========================================

-- 插入默认质量规则
INSERT INTO quality_rules (id, rule_id, name, category, description, check_type, severity, config, weight, created_at)
VALUES
    (gen_random_uuid(), 'coherence_min_score', '连贯性最低分', 'coherence', '章节内容必须保持逻辑连贯，前后呼应', 'automated', 'high', '{"min_score": 70}'::jsonb, 2.0, NOW()),
    (gen_random_uuid(), 'character_consistency', '人物一致性检查', 'character', '人物性格、能力、行为必须与之前设定一致', 'llm_based', 'critical', '{"check_attributes": ["personality", "abilities", "relationships"], "tolerance": "low"}'::jsonb, 3.0, NOW()),
    (gen_random_uuid(), 'world_consistency', '世界观一致性', 'world', '必须遵循已设定的世界观规则', 'automated', 'critical', '{"check_rules": true}'::jsonb, 3.0, NOW()),
    (gen_random_uuid(), 'min_word_count', '最小字数检查', 'length', '章节字数必须达到目标要求', 'automated', 'medium', '{"min_ratio": 0.8}'::jsonb, 1.0, NOW()),
    (gen_random_uuid(), 'max_repetition', '重复率检查', 'style', '避免过度重复的内容', 'automated', 'low', '{"max_ratio": 0.3}'::jsonb, 0.5, NOW())
ON CONFLICT DO NOTHING;

-- ========================================
-- 索引优化
-- ========================================

-- 注意: 实际表索引会在 Alembic 迁移中创建
-- 这里只创建一些额外的优化索引

-- pgvector 向量相似度搜索优化索引
CREATE INDEX IF NOT EXISTS idx_vector_chunk_embedding_vector
ON vector_chunk
USING ivfflat (embedding vector_cosine_ops)
WITH (lists = 100);

-- 全文搜索索引
CREATE INDEX IF NOT EXISTS idx_chapter_content_fts
ON chapter
USING gin(to_tsvector('simple', content));

-- 项目统计查询优化
CREATE INDEX IF NOT EXISTS idx_chapter_project_status
ON chapter(project_id, status, deleted_at);

-- 引擎追踪查询优化
CREATE INDEX IF NOT EXISTS idx_engine_trace_project_status
ON engine_trace(project_id, engine_id, status);

-- ========================================
-- 数据库版本标记
-- ========================================

-- 创建版本控制表
CREATE TABLE IF NOT EXISTS schema_version (
    id SERIAL PRIMARY KEY,
    version VARCHAR(20) NOT NULL UNIQUE,
    description TEXT,
    applied_at TIMESTAMP DEFAULT NOW()
);

-- 插入当前版本
INSERT INTO schema_version (version, description)
VALUES ('1.0.0', '初始数据库架构')
ON CONFLICT (version) DO NOTHING;

-- ========================================
-- 权限设置
-- ========================================

-- 确保应用用户有必要的权限
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO postgres;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO postgres;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO postgres;

-- ========================================
-- 完成信息
-- ========================================

-- 记录初始化完成时间
DO $$
BEGIN
    RAISE NOTICE '数据库初始化完成! 版本: 1.0.0';
    RAISE NOTICE '已安装扩展: vector, uuid-ossp, btree_gin';
    RAISE NOTICE '已创建枚举类型: project_status, chapter_status, engine_status, quality_status, foreshadowing_status, memory_level';
    RAISE NOTICE '已创建触发器函数: update_updated_at_column, generate_project_id, generate_chapter_id';
    RAISE NOTICE '已插入默认质量规则: 5 条';
END $$;
