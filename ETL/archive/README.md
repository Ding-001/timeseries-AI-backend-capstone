# Archive 文件夹

## 📁 存放的文件类型
这个文件夹存放可选择清理的文件，这些文件可能在将来需要，但目前不是核心生产环境必需的。

## 🗂️ 文件分类

### 数据库表创建脚本
- `create_tables.py` - 如果数据库表已建好，这个脚本可以归档

### 一次性检查脚本  
- `check_academic_columns.py` - 检查学术相关列的完整信息
- `detailed_comparison.py` - 详细对比最优数据集与导出宽表
- `verify_30min_quality.py` - 验证30分钟聚合数据集质量

### 数据集过滤脚本
- `filter_optimal_dataset.py` - 过滤最优数据集
- `filter_optimal_dataset_30min.py` - 过滤并聚合到30分钟的最优数据集

## 🔄 恢复使用
如果需要重新使用这些文件，只需要将它们从archive文件夹移回到ETL根目录即可。

## 📝 备注
- 这些文件都是完整可用的
- 主要用于历史数据分析和质量验证
- 如果确定不再需要，可以考虑删除