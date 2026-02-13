#!/bin/bash
# 本地测试执行脚本
# 用于快速运行不同类型的测试

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 函数：打印带颜色的消息
print_message() {
    local color=$1
    local message=$2
    echo -e "${color}${message}${NC}"
}

# 函数：显示使用说明
show_usage() {
    cat << EOF
使用方法: ./scripts/test.sh [选项] [测试路径]

选项:
    -u, --unit         运行单元测试
    -i, --integration  运行集成测试
    -e, --e2e          运行 E2E 测试
    -m, --m13          运行 M13 生成流水线测试
    -a, --all          运行所有测试
    -c, --coverage     生成覆盖率报告
    -v, --verbose      详细输出
    -h, --help         显示此帮助信息

示例:
    ./scripts/test.sh --unit                                    # 运行单元测试
    ./scripts/test.sh --integration tests/modules/m13_          # 运行 M13 集成测试
    ./scripts/test.sh --m13 --coverage                          # 运行 M13 测试并生成覆盖率
    ./scripts/test.sh --all --coverage                          # 运行所有测试并生成覆盖率

EOF
}

# 默认值
RUN_UNIT=false
RUN_INTEGRATION=false
RUN_E2E=false
RUN_M13=false
RUN_ALL=false
GENERATE_COVERAGE=false
VERBOSE=false
TEST_PATH=""

# 解析命令行参数
while [[ $# -gt 0 ]]; do
    case $1 in
        -u|--unit)
            RUN_UNIT=true
            shift
            ;;
        -i|--integration)
            RUN_INTEGRATION=true
            shift
            ;;
        -e|--e2e)
            RUN_E2E=true
            shift
            ;;
        -m|--m13)
            RUN_M13=true
            shift
            ;;
        -a|--all)
            RUN_ALL=true
            shift
            ;;
        -c|--coverage)
            GENERATE_COVERAGE=true
            shift
            ;;
        -v|--verbose)
            VERBOSE=true
            shift
            ;;
        -h|--help)
            show_usage
            exit 0
            ;;
        *)
            TEST_PATH="$1"
            shift
            ;;
    esac
done

# 构建 pytest 命令
PYTEST_CMD="pytest"

if [ "$VERBOSE" = true ]; then
    PYTEST_CMD="$PYTEST_CMD -vv"
else
    PYTEST_CMD="$PYTEST_CMD -v"
fi

if [ "$GENERATE_COVERAGE" = true ]; then
    PYTEST_CMD="$PYTEST_CMD --cov=src --cov-report=html --cov-report=term-missing"
fi

# 如果未指定任何测试类型，默认运行单元测试
if [ "$RUN_UNIT" = false ] && [ "$RUN_INTEGRATION" = false ] && [ "$RUN_E2E" = false ] && [ "$RUN_M13" = false ] && [ "$RUN_ALL" = false ]; then
    RUN_UNIT=true
fi

# 执行测试
if [ "$RUN_ALL" = true ]; then
    print_message "$BLUE" "🚀 运行所有测试..."
    $PYTEST_CMD tests/
elif [ "$RUN_UNIT" = true ]; then
    print_message "$BLUE" "📋 运行单元测试..."
    $PYTEST_CMD tests/unit/ $TEST_PATH
fi

if [ "$RUN_INTEGRATION" = true ]; then
    print_message "$BLUE" "🔗 运行集成测试..."
    $PYTEST_CMD tests/integration/ $TEST_PATH
fi

if [ "$RUN_M13" = true ]; then
    print_message "$BLUE" "🤖 运行 M13 生成流水线测试..."
    $PYTEST_CMD tests/modules/m13_chapter_generation/integration/ $TEST_PATH
fi

if [ "$RUN_E2E" = true ]; then
    print_message "$BLUE" "🎯 运行 E2E 测试..."
    $PYTEST_CMD tests/e2e/ $TEST_PATH --timeout=600
fi

# 生成覆盖率报告
if [ "$GENERATE_COVERAGE" = true ]; then
    print_message "$GREEN" "📊 生成覆盖率报告..."
    if [ -d "htmlcov" ]; then
        print_message "$YELLOW" "覆盖率报告已生成: htmlcov/index.html"
        if [[ "$OSTYPE" == "darwin"* ]]; then
            open htmlcov/index.html
        else
            xdg-open htmlcov/index.html 2>/dev/null || firefox htmlcov/index.html 2>/dev/null || echo "请手动打开 htmlcov/index.html"
        fi
    fi
fi

print_message "$GREEN" "✅ 测试完成！"
