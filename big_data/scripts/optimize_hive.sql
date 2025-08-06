-- Hive性能优化配置
-- 在Superset查询前运行这些设置

-- 1. 启用向量化查询（提升查询速度）
SET hive.vectorized.execution.enabled = true;
SET hive.vectorized.execution.reduce.enabled = true;

-- 2. 启用CBO（成本优化器）
SET hive.cbo.enable=true;
SET hive.compute.query.using.stats=true;
SET hive.stats.fetch.column.stats=true;
SET hive.stats.fetch.partition.stats=true;

-- 3. 并行执行优化
SET hive.exec.parallel=true;
SET hive.exec.parallel.thread.number=8;

-- 4. MapReduce优化
SET mapreduce.map.memory.mb=2048;
SET mapreduce.reduce.memory.mb=2048;
SET mapreduce.map.java.opts=-Xmx1536m;
SET mapreduce.reduce.java.opts=-Xmx1536m;

-- 5. 启用本地模式（小数据集）
SET hive.exec.mode.local.auto=true;
SET hive.exec.mode.local.auto.inputbytes.max=134217728;
SET hive.exec.mode.local.auto.input.files.max=4;

-- 6. 压缩中间数据
SET hive.exec.compress.intermediate=true;
SET hive.intermediate.compression.codec=org.apache.hadoop.io.compress.SnappyCodec;

-- 7. 动态分区优化
SET hive.exec.dynamic.partition=true;
SET hive.exec.dynamic.partition.mode=nonstrict;
SET hive.exec.max.dynamic.partitions=1000;
SET hive.exec.max.dynamic.partitions.pernode=100;

-- 8. Join优化
SET hive.auto.convert.join=true;
SET hive.mapjoin.smalltable.filesize=25000000;

-- 9. 减少Map数量（合并小文件）
SET hive.input.format=org.apache.hadoop.hive.ql.io.CombineHiveInputFormat;
SET mapreduce.input.fileinputformat.split.maxsize=256000000;
SET mapreduce.input.fileinputformat.split.minsize=128000000;

-- 10. 提高Reducer并行度
SET hive.exec.reducers.bytes.per.reducer=256000000;
SET hive.exec.reducers.max=100;