# 本文件对应需求：
# 4. sql查询分析数据
# - 用SQLModel执行sql，只允许select
# - 结构化查询结果，如表格、数值列表

import os
import asyncpg
from typing import List, Dict, Any, Optional
import logging
import re

logger = logging.getLogger(__name__)

async def execute_sql_async(sql: str) -> Optional[List[Dict[str, Any]]]:
    """
    用asyncpg异步执行SQL，只允许SELECT，返回结构化结果
    """
    # 去除 markdown 代码块标记
    sql = re.sub(r"^```sql\\s*|```$", "", sql.strip(), flags=re.IGNORECASE | re.MULTILINE)
    # 只允许SELECT
    if not sql.strip().lower().startswith("select"):
        logger.error(f"只允许SELECT语句，当前SQL: {sql}")
        return None

    # 连接参数
    db_host = os.getenv("POSTGRES_SERVER", "localhost")
    db_port = int(os.getenv("POSTGRES_PORT", 5432))
    db_user = os.getenv("POSTGRES_USER", "postgres")
    db_password = os.getenv("POSTGRES_PASSWORD", "")
    db_name = os.getenv("POSTGRES_DB", "postgres")

    try:
        conn = await asyncpg.connect(
            host=db_host,
            port=db_port,
            user=db_user,
            password=db_password,
            database=db_name,
        )
        rows = await conn.fetch(sql)
        await conn.close()
        # 转为字典列表
        result = [dict(row) for row in rows]
        logger.info(f"SQL执行成功，返回 {len(result)} 行数据")
        return result
    except Exception as e:
        logger.error(f"SQL执行失败: {e}")
        logger.error(f"SQL语句: {sql}")
        return None

# 示例用法
if __name__ == "__main__":
    import asyncio
    async def test():
        test_sql = "SELECT 1 as test_value"
        result = await execute_sql_async(test_sql)
        print(result)
    asyncio.run(test())