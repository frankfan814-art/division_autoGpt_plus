#!/usr/bin/env python3
"""检查 Prompt 模板版本一致性。

扫描所有 jinja2 模板，提取版本信息并生成清单报告。
"""

import re
from pathlib import Path
from typing import Dict, Optional


PROMPTS_DIR = Path("src/prompts")


def extract_version(template_path: Path) -> Optional[str]:
    """
    从模板中提取版本号。

    Args:
        template_path: 模板文件路径

    Returns:
        版本号字符串，如果未找到则返回 None
    """
    try:
        content = template_path.read_text(encoding="utf-8")
    except Exception:
        return None

    # 尝试匹配各种版本格式
    patterns = [
        r"版本:\s*([\d.]+)",  # 版本: 1.0.0
        r"version:\s*([\d.]+)",  # version: 1.0.0
        r"@version\s+([\d.]+)",  # @version 1.0.0
    ]

    for pattern in patterns:
        match = re.search(pattern, content, re.IGNORECASE)
        if match:
            return match.group(1)

    return None


def extract_engine_id(template_path: Path) -> Optional[str]:
    """
    从模板中提取引擎 ID。

    Args:
        template_path: 模板文件路径

    Returns:
        引擎 ID，如果未找到则返回 None
    """
    try:
        content = template_path.read_text(encoding="utf-8")
    except Exception:
        return None

    # 匹配 engine_id 格式
    match = re.search(r"engine[_-]?id:\s*([a-zA-Z0-9._-]+)", content, re.IGNORECASE)
    if match:
        return match.group(1)

    return None


def extract_template_name(template_path: Path) -> Optional[str]:
    """
    从模板中提取模板名称。

    Args:
        template_path: 模板文件路径

    Returns:
        模板名称，如果未找到则返回 None
    """
    try:
        content = template_path.read_text(encoding="utf-8")
    except Exception:
        return None

    # 匹配模板名称格式（在注释中）
    patterns = [
        r"模板名称:\s*([^\n]+)",
        r"Template:\s*([^\n]+)",
    ]

    for pattern in patterns:
        match = re.search(pattern, content, re.IGNORECASE)
        if match:
            return match.group(1).strip()

    return None


def check_output_format(template_path: Path) -> Dict[str, bool]:
    """
    检查模板的输出格式。

    Args:
        template_path: 模板文件路径

    Returns:
        格式检查结果字典
    """
    try:
        content = template_path.read_text(encoding="utf-8")
    except Exception:
        return {
            "has_version_field": False,
            "has_engine_id_field": False,
            "has_timestamp_field": False,
            "uses_standard_format": False,
        }

    return {
        "has_version_field": '"version"' in content or "'version'" in content,
        "has_engine_id_field": '"engine_id"' in content or "'engine_id'" in content,
        "has_timestamp_field": '"timestamp"' in content or "'timestamp'" in content,
        "uses_standard_format": '"version": "1.0"' in content,
    }


def check_variable_consistency(template_path: Path) -> Dict[str, int]:
    """
    检查模板变量命名一致性。

    Args:
        template_path: 模板文件路径

    Returns:
        变量统计结果
    """
    try:
        content = template_path.read_text(encoding="utf-8")
    except Exception:
        return {"snake_case": 0, "camelCase": 0, "PascalCase": 0}

    # 统计不同命名风格的变量
    snake_case = len(re.findall(r'\{\{\s*[a-z][a-z0-9_]*\s*\}\}', content))
    camel_case = len(re.findall(r'\{\{\s*[a-z][a-zA-Z0-9]*[A-Z][a-zA-Z0-9]*\s*\}\}', content))
    pascal_case = len(re.findall(r'\{\{\s*[A-Z][a-zA-Z0-9]*\s*\}\}', content))

    return {
        "snake_case": snake_case,
        "camelCase": camel_case,
        "PascalCase": pascal_case,
    }


def scan_templates() -> Dict[str, Dict]:
    """
    扫描所有模板文件。

    Returns:
        模板信息字典
    """
    if not PROMPTS_DIR.exists():
        return {}

    templates = {}
    for template_path in PROMPTS_DIR.rglob("*.jinja2"):
        # 跳过 _base 目录
        if "_base" in str(template_path):
            continue

        relative_path = template_path.relative_to(PROMPTS_DIR)

        templates[str(relative_path)] = {
            "path": str(template_path),
            "relative_path": str(relative_path),
            "version": extract_version(template_path),
            "engine_id": extract_engine_id(template_path),
            "template_name": extract_template_name(template_path),
            "output_format": check_output_format(template_path),
            "variables": check_variable_consistency(template_path),
        }

    return templates


def print_report(templates: Dict[str, Dict]) -> None:
    """打印版本检查报告。"""
    print("=" * 80)
    print("Prompt 模板版本检查报告")
    print("=" * 80)
    print()

    # 汇总统计
    total = len(templates)
    with_version = sum(1 for t in templates.values() if t["version"])
    without_version = total - with_version

    print(f"总模板数: {total}")
    print(f"有版本号: {with_version} ({with_version/total*100:.1f}%)")
    print(f"无版本号: {without_version} ({without_version/total*100:.1f}%)")
    print()

    # 详细列表
    print("-" * 80)
    print("模板详情:")
    print("-" * 80)

    # 按目录分组
    by_category: Dict[str, Dict[str, Dict]] = {}
    for path, info in templates.items():
        category = path.split("/")[0]
        if category not in by_category:
            by_category[category] = {}
        by_category[category][path] = info

    for category, items in sorted(by_category.items()):
        print(f"\n## {category.upper()}")
        print()

        for path, info in sorted(items.items()):
            status = "✅" if info["version"] else "❌"
            version = info["version"] or "未定义版本"

            print(f"{status} {path}")
            print(f"   版本: {version}")

            if info["template_name"]:
                print(f"   名称: {info['template_name']}")

            if info["engine_id"]:
                print(f"   引擎: {info['engine_id']}")

            # 输出格式检查
            fmt = info["output_format"]
            if not fmt["uses_standard_format"]:
                print(f"   ⚠️  使用非标准输出格式")

            # 变量命名检查
            vars = info["variables"]
            if vars["camelCase"] > 0 or vars["PascalCase"] > 0:
                print(f"   ⚠️  发现非 snake_case 变量: camelCase={vars['camelCase']}, PascalCase={vars['PascalCase']}")

            print()

    # 建议
    print("-" * 80)
    print("建议:")
    print("-" * 80)
    print()

    if without_version > 0:
        print(f"1. 为 {without_version} 个模板添加版本号")
        print("   在模板头部添加:")
        print("   {#")
        print("     版本: 1.0.0")
        print("     最后更新: 2026-02-09")
        print("   #}")
        print()

    non_standard = sum(1 for t in templates.values() if not t["output_format"]["uses_standard_format"])
    if non_standard > 0:
        print(f"2. 为 {non_standard} 个模板统一输出格式")
        print("   使用标准格式:")
        print('   {"version": "1.0", "engine_id": "...", "data": {...}}')
        print()

    bad_vars = sum(1 for t in templates.values() if t["variables"]["camelCase"] > 0 or t["variables"]["PascalCase"] > 0)
    if bad_vars > 0:
        print(f"3. 修复 {bad_vars} 个模板的变量命名")
        print("   统一使用 snake_case 命名")
        print()


def main():
    """主函数。"""
    templates = scan_templates()

    if not templates:
        print(f"错误: 未找到模板文件，目录: {PROMPTS_DIR}")
        return

    print_report(templates)


if __name__ == "__main__":
    main()
