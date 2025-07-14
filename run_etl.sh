#!/bin/bash

echo "🚀 IAQ Wide Table ETL Manager"
echo "=============================="

# 默认参数
MODE="incremental"
BATCH_SIZE=10000
SHOW_STATS=false

# 解析命令行参数
while [[ $# -gt 0 ]]; do
    case $1 in
        --mode)
            MODE="$2"
            shift 2
            ;;
        --batch-size)
            BATCH_SIZE="$2"
            shift 2
            ;;
        --stats)
            SHOW_STATS=true
            shift
            ;;
        --full)
            MODE="full"
            shift
            ;;
        --incremental)
            MODE="incremental"
            shift
            ;;
        -h|--help)
            echo "用法: $0 [选项]"
            echo ""
            echo "选项:"
            echo "  --mode [incremental|full]  ETL模式 (默认: incremental)"
            echo "  --batch-size SIZE          批处理大小 (默认: 10000)"
            echo "  --stats                    显示宽表统计信息"
            echo "  --full                     全量同步模式"
            echo "  --incremental              增量同步模式"
            echo "  -h, --help                 显示帮助信息"
            echo ""
            echo "示例:"
            echo "  $0 --incremental          # 增量同步"
            echo "  $0 --full                 # 全量同步"
            echo "  $0 --stats                # 查看统计信息"
            exit 0
            ;;
        *)
            echo "未知参数: $1"
            echo "使用 -h 或 --help 查看帮助信息"
            exit 1
            ;;
    esac
done

# 检查Docker服务状态
echo "📊 检查Docker服务状态..."
if ! docker-compose ps | grep -q "backend.*healthy"; then
    echo "❌ Backend服务未运行或不健康，请先启动基础服务:"
    echo "   docker-compose up -d db backend"
    exit 1
fi

if ! docker-compose ps | grep -q "db.*healthy"; then
    echo "❌ 数据库服务未运行或不健康，请先启动数据库:"
    echo "   docker-compose up -d db"
    exit 1
fi

echo "✅ Docker服务状态正常"

# 启动ETL服务（如果未运行）
if ! docker-compose ps | grep -q "iaq-etl"; then
    echo "🚀 启动ETL服务..."
    docker-compose --profile etl up -d iaq-etl
    echo "⏳ 等待ETL服务启动..."
    sleep 5
fi

# 构建ETL命令
ETL_COMMAND="python etl_wide_v2.py"

if [ "$SHOW_STATS" = true ]; then
    ETL_COMMAND="$ETL_COMMAND --stats"
    echo "📈 获取宽表统计信息..."
else
    ETL_COMMAND="$ETL_COMMAND --mode $MODE --batch-size $BATCH_SIZE"
    echo "🔄 开始ETL处理..."
    echo "   模式: $MODE"
    echo "   批大小: $BATCH_SIZE"
fi

# 执行ETL命令
echo "⚙️  执行命令: $ETL_COMMAND"
echo "================================"

docker-compose exec iaq-etl $ETL_COMMAND

EXIT_CODE=$?

if [ $EXIT_CODE -eq 0 ]; then
    echo "================================"
    echo "✅ ETL处理完成成功！"
else
    echo "================================"
    echo "❌ ETL处理失败，退出码: $EXIT_CODE"
fi

echo ""
echo "💡 其他有用的命令:"
echo "   查看ETL日志: docker-compose logs iaq-etl"
echo "   进入ETL容器: docker-compose exec iaq-etl bash"
echo "   停止ETL服务: docker-compose stop iaq-etl"

exit $EXIT_CODE