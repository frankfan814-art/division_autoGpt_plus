#!/usr/bin/env python3
"""
批量修复测试文件中的 API 序列化字段问题。

将测试中 API 响应断言的 snake_case 字段名转换为 camelCase。
"""

import re
import os
from pathlib import Path
from typing import Dict, List

# 项目根目录
PROJECT_ROOT = Path("/Users/fanhailiang/Desktop/ai/division_autoGpt_plus")
TEST_DIR = PROJECT_ROOT / "tests"

# snake_case -> camelCase 字段映射表
FIELD_MAPPINGS: Dict[str, str] = {
    # 认证相关
    "access_token": "accessToken",
    "token_type": "tokenType",
    "refresh_token": "refreshToken",
    "expires_in": "expiresIn",

    # 项目相关
    "project_id": "projectId",
    "target_chapters": "targetChapters",
    "target_words_per_chapter": "targetWordsPerChapter",
    "created_at": "createdAt",
    "updated_at": "updatedAt",
    "deleted_at": "deletedAt",

    # 章节相关
    "chapter_number": "chapterNumber",
    "word_count": "wordCount",
    "chapter_id": "chapterId",

    # 引擎相关
    "engine_id": "engineId",
    "engine_type": "engineType",
    "engine_name": "engineName",

    # 质量相关
    "quality_score": "qualityScore",
    "overall_score": "overallScore",
    "grammar_score": "grammarScore",
    "coherence_score": "coherenceScore",
    "creativity_score": "creativityScore",

    # 用户相关
    "user_id": "userId",
    "full_name": "fullName",
    "is_active": "isActive",
    "last_login": "lastLogin",

    # 时间线相关
    "timeline_id": "timelineId",
    "event_date": "eventDate",

    # 角色相关
    "character_id": "characterId",
    "character_name": "characterName",

    # 伏笔相关
    "foreshadowing_id": "foreshadowingId",
    "is_resolved": "isResolved",
    "resolved_at": "resolvedAt",

    # 分卷相关
    "volume_id": "volumeId",
    "volume_number": "volumeNumber",

    # 势力相关
    "faction_id": "factionId",
    "faction_name": "factionName",

    # 通用字段
    "request_id": "requestId",
    "page_size": "pageSize",
    "total_pages": "totalPages",
    "current_page": "currentPage",
    "items_count": "itemsCount",
    "has_next": "hasNext",
    "has_prev": "hasPrev",
}


def find_test_files() -> List[Path]:
    """查找所有测试文件。"""
    test_files = []
    for pattern in ["**/*.py"]:
        test_files.extend(TEST_DIR.rglob(pattern))
    return [f for f in test_files if f.is_file()]


def should_skip_line(line: str) -> bool:
    """判断是否应该跳过该行（不进行替换）。"""
    # 跳过注释行
    if line.strip().startswith("#"):
        return True
    # 跳过 docstring
    if line.strip().startswith('"""') or line.strip().startswith("'''"):
        return True
    # 跳过模型属性访问（如 model.chapter_number）
    if re.search(r'\b[a-z_]+\.([a-z_]+):?', line) and not '"' in line and not "'" in line:
        return True
    # 跳过 SQLAlchemy 模型字段（如 Chapter.project_id）
    if re.search(r'\bChapter\.|Project\.|User\.|Volume\.|Faction\.|TimelineEvent\.|Foreshadowing\.', line):
        return True
    return False


def replace_field_in_line(line: str, snake_field: str, camel_field: str) -> str:
    """在单行中替换字段名。"""
    # 替换字典访问形式: data["field"]
    pattern1 = rf'(?<="){re.escape(snake_field)}(?=")'
    line = re.sub(pattern1, camel_field, line)

    # 替换字典访问形式: data['field']
    pattern2 = rf"(?<='){re.escape(snake_field)}(?=')"
    line = re.sub(pattern2, camel_field, line)

    return line


def fix_file(file_path: Path, dry_run: bool = True) -> Dict[str, int]:
    """修复单个测试文件。"""
    stats = {
        "lines_processed": 0,
        "replacements_made": 0,
        "lines_modified": 0,
    }

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            original_content = f.read()
            lines = original_content.splitlines(keepends=True)

        new_lines = []
        for line in lines:
            stats["lines_processed"] += 1
            original_line = line

            if should_skip_line(line):
                new_lines.append(line)
                continue

            # 对每个字段映射进行替换
            for snake_field, camel_field in FIELD_MAPPINGS.items():
                line = replace_field_in_line(line, snake_field, camel_field)

            new_lines.append(line)

            if line != original_line:
                stats["replacements_made"] += 1
                stats["lines_modified"] += 1

        new_content = "".join(new_lines)

        if new_content != original_content:
            if not dry_run:
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(new_content)
                print(f"  ✓ 已修复: {file_path.relative_to(PROJECT_ROOT)}")
            else:
                print(f"  [预览] 将修复: {file_path.relative_to(PROJECT_ROOT)} ({stats['lines_modified']} 行)")

    except Exception as e:
        print(f"  ✗ 错误: {file_path.relative_to(PROJECT_ROOT)} - {e}")

    return stats


def main():
    """主函数。"""
    import argparse

    parser = argparse.ArgumentParser(description="批量修复测试文件中的 API 序列化字段")
    parser.add_argument("--dry-run", action="store_true", help="预览模式，不实际修改文件")
    parser.add_argument("--file", type=str, help="只处理指定文件（相对路径）")
    parser.add_argument("--pattern", type=str, help="按文件名模式过滤")
    parser.add_argument("--dir", type=str, help="只处理指定目录")

    args = parser.parse_args()

    # 查找测试文件
    if args.file:
        test_files = [TEST_DIR / args.file]
    elif args.dir:
        test_files = list((TEST_DIR / args.dir).rglob("*.py"))
    elif args.pattern:
        test_files = [f for f in TEST_DIR.rglob("*.py") if args.pattern in f.name]
    else:
        test_files = find_test_files()

    print(f"\n🔍 找到 {len(test_files)} 个测试文件")
    print(f"模式: {'[预览] ' if args.dry_run else '[实际执行]'}\n")

    total_stats = {
        "files_processed": 0,
        "lines_modified": 0,
    }

    for file_path in test_files:
        if file_path.name == "__pycache__":
            continue
        if "__pycache__" in str(file_path):
            continue

        stats = fix_file(file_path, dry_run=args.dry_run)
        if stats["lines_modified"] > 0:
            total_stats["files_processed"] += 1
            total_stats["lines_modified"] += stats["lines_modified"]

    print(f"\n📊 修复统计:")
    print(f"  文件数: {total_stats['files_processed']}")
    print(f"  修改行数: {total_stats['lines_modified']}")

    if args.dry_run:
        print(f"\n💡 这是预览模式，使用 --no-dry-run 实际执行修复")


if __name__ == "__main__":
    main()
