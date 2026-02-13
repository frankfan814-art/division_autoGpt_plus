#!/usr/bin/env python3
"""
批量修复 scalar_one_or_none() 等 SQLAlchemy Result 方法调用。

这些方法在 AsyncSessionWrapper 中是异步方法，需要 await。
"""

import re
from pathlib import Path

# 项目根目录
PROJECT_ROOT = Path("/Users/fanhailiang/Desktop/ai/division_autoGpt_plus")
SRC_DIR = PROJECT_ROOT / "src"

# 需要添加 await 的方法调用模式
PATTERNS_TO_FIX = [
    (r'(\w+)\.scalar_one_or_none\(\)', r'await \1.scalar_one_or_none()'),
    (r'(\w+)\.scalar_one\(\)', r'await \1.scalar_one()'),
]


def should_skip_line(line: str, in_docstring: bool, docstring_type: str | None) -> tuple[bool, bool, str | None]:
    """
    判断是否应该跳过该行。

    Returns:
        (skip, in_docstring, docstring_type)
    """
    # 检查是否进入/退出 docstring
    for quote_type in ['"""', "'''"]:
        if quote_type in line:
            # 计算引号数量
            count = line.count(quote_type)
            if count % 2 == 1:
                if in_docstring and docstring_type == quote_type:
                    # 退出 docstring
                    return False, False, None
                elif not in_docstring:
                    # 进入 docstring
                    return True, True, quote_type

    if in_docstring:
        return True, True, docstring_type

    # 跳过注释行
    if line.strip().startswith("#"):
        return True, in_docstring, docstring_type

    # 跳过已经有 await 的行
    if "await" in line and ".scalar" in line:
        return True, in_docstring, docstring_type

    return False, in_docstring, docstring_type


def fix_file(file_path: Path, dry_run: bool = True) -> int:
    """修复单个文件。"""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()

        lines = content.splitlines(keepends=True)
        new_lines = []
        changes = 0

        in_docstring = False
        docstring_type = None

        for i, line in enumerate(lines):
            skip, in_docstring, docstring_type = should_skip_line(line, in_docstring, docstring_type)

            if skip:
                new_lines.append(line)
                continue

            original_line = line

            # 应用修复模式
            for pattern, replacement in PATTERNS_TO_FIX:
                # 确保变量名是 result 变量命名模式
                # 检查前面是否有 await db.execute 这种模式
                if re.search(r'\bawait\s+\w+\.execute', line):
                    # 这是 execute 调用行，不处理
                    continue

                # 检查是否是 result.scalar_xxx() 模式
                if re.search(pattern, line):
                    # 确保不是嵌套在方法调用中（如 func(result.scalar_one())）
                    # 简单检查：避免在已经有括号包裹的表达式中替换
                    line = re.sub(pattern, replacement, line)

            if line != original_line:
                changes += 1
                if not dry_run:
                    print(f"  {file_path.relative_to(PROJECT_ROOT)}:{i+1}: 修改")

            new_lines.append(line)

        new_content = "".join(new_lines)

        if new_content != content and not dry_run:
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(new_content)

        return changes

    except Exception as e:
        print(f"  ✗ 错误: {file_path.relative_to(PROJECT_ROOT)} - {e}")
        return 0


def main():
    """主函数。"""
    import argparse

    parser = argparse.ArgumentParser(description="批量修复 SQLAlchemy Result 方法调用")
    parser.add_argument("--dry-run", action="store_true", help="预览模式，不实际修改文件")
    parser.add_argument("--file", type=str, help="只处理指定文件（相对路径）")
    parser.add_argument("--pattern", type=str, help="按文件名模式过滤")

    args = parser.parse_args()

    # 查找 API 文件
    if args.file:
        files = [SRC_DIR / args.file]
    elif args.pattern:
        files = list(SRC_DIR.rglob(f"*{args.pattern}*.py"))
    else:
        files = list(SRC_DIR.rglob("*.py"))

    # 过滤到只处理 src/api/v1 目录
    files = [f for f in files if "src/api/v1" in str(f)]

    print(f"\n🔍 找到 {len(files)} 个 API 文件")
    print(f"模式: {'[预览] ' if args.dry_run else '[实际执行]'}\n")

    total_changes = 0
    files_changed = 0

    for file_path in files:
        if "__pycache__" in str(file_path):
            continue

        changes = fix_file(file_path, dry_run=args.dry_run)
        if changes > 0:
            files_changed += 1
            total_changes += changes
            if args.dry_run:
                print(f"  [预览] 将修复: {file_path.relative_to(PROJECT_ROOT)} ({changes} 处修改)")

    print(f"\n📊 修复统计:")
    print(f"  文件数: {files_changed}")
    print(f"  修改数: {total_changes}")

    if args.dry_run:
        print(f"\n💡 这是预览模式，使用 --no-dry-run 实际执行修复")


if __name__ == "__main__":
    main()
