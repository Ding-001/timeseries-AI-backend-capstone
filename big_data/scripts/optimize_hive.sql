-- Hive performance optimization configuration
-- Run these settings before Superset queries

-- 1. Enable vectorized queries (improve query speed)
SET hive.vectorized.execution.enabled = true;
SET hive.vectorized.execution.reduce.enabled = true;

-- 2. Enable CBO (cost-based optimizer)
SET hive.cbo.enable=true;
SET hive.compute.query.using.stats=true;
SET hive.stats.fetch.column.stats=true;
SET hive.stats.fetch.partition.stats=true;

-- 3. Parallel execution optimization
SET hive.exec.parallel=true;
SET hive.exec.parallel.thread.number=8;

-- 4. MapReduce optimization
SET mapreduce.map.memory.mb=2048;
SET mapreduce.reduce.memory.mb=2048;
SET mapreduce.map.java.opts=-Xmx1536m;
SET mapreduce.reduce.java.opts=-Xmx1536m;

-- 5. Enable local mode (small datasets)
SET hive.exec.mode.local.auto=true;
SET hive.exec.mode.local.auto.inputbytes.max=134217728;
SET hive.exec.mode.local.auto.input.files.max=4;

-- 6. Compress intermediate data
SET hive.exec.compress.intermediate=true;
SET hive.intermediate.compression.codec=org.apache.hadoop.io.compress.SnappyCodec;

-- 7. Dynamic partition optimization
SET hive.exec.dynamic.partition=true;
SET hive.exec.dynamic.partition.mode=nonstrict;
SET hive.exec.max.dynamic.partitions=1000;
SET hive.exec.max.dynamic.partitions.pernode=100;

-- 8. Join optimization
SET hive.auto.convert.join=true;
SET hive.mapjoin.smalltable.filesize=25000000;

-- 9. Reduce Map count (merge small files)
SET hive.input.format=org.apache.hadoop.hive.ql.io.CombineHiveInputFormat;
SET mapreduce.input.fileinputformat.split.maxsize=256000000;
SET mapreduce.input.fileinputformat.split.minsize=128000000;

-- 10. Increase Reducer parallelism
SET hive.exec.reducers.bytes.per.reducer=256000000;
SET hive.exec.reducers.max=100;