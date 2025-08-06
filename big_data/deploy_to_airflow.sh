#!/bin/bash
"""
部署DAG和脚本到Airflow
"""

set -e  # 遇到错误立即退出

echo "🚀 开始部署到Airflow..."

# 配置路径
BIG_DATA_DIR="/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/big_data"
AIRFLOW_DAGS_DIR="../airflow/dags"  # 根据实际airflow路径调整

# 检查Airflow dags目录是否存在
if [ ! -d "$AIRFLOW_DAGS_DIR" ]; then
    echo "❌ Airflow dags目录不存在: $AIRFLOW_DAGS_DIR"
    echo "请设置正确的AIRFLOW_DAGS_DIR路径"
    exit 1
fi

echo "📁 复制DAG文件..."
cp "$BIG_DATA_DIR/airflow_dags/pg_to_hive_dag.py" "$AIRFLOW_DAGS_DIR/"

echo "📁 创建scripts目录..."
mkdir -p "$AIRFLOW_DAGS_DIR/scripts"

echo "📁 复制同步脚本..."
cp "$BIG_DATA_DIR/scripts/airflow_sync.py" "$AIRFLOW_DAGS_DIR/scripts/"
cp "$BIG_DATA_DIR/scripts/airflow_sync_config.json" "$AIRFLOW_DAGS_DIR/scripts/"

echo "🔧 设置脚本权限..."
chmod +x "$AIRFLOW_DAGS_DIR/scripts/airflow_sync.py"

echo "✅ 部署完成！"
echo ""
echo "📋 部署清单:"
echo "   - DAG文件: $AIRFLOW_DAGS_DIR/pg_to_hive_dag.py"
echo "   - 同步脚本: $AIRFLOW_DAGS_DIR/scripts/airflow_sync.py"
echo "   - 配置文件: $AIRFLOW_DAGS_DIR/scripts/airflow_sync_config.json"
echo ""
echo "🔍 下一步操作:"
echo "1. 重启Airflow服务以加载新DAG"
echo "2. 在Airflow Web UI中检查DAG是否正常加载"
echo "3. 手动触发测试运行"
echo ""
echo "📊 测试命令:"
echo "   cd $AIRFLOW_DAGS_DIR/scripts"
echo "   python3 airflow_sync.py iaq_fact_v2"