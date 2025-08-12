# execute sql

import os
import asyncpg
from typing import List, Dict, Any, Optional
import logging
import re

logger = logging.getLogger(__name__)


async def execute_sql_async(sql: str) -> Optional[List[Dict[str, Any]]]:
    """
    execute sql with asyncpg, only allow SELECT, return structured result
    """
    # remove markdown code block
    sql = re.sub(r"^```sql\\s*|```$", "", sql.strip(),
                 flags=re.IGNORECASE | re.MULTILINE)
    # only allow SELECT
    if not sql.strip().lower().startswith("select"):
        logger.error(f"only allow SELECT, current sql: {sql}")

        return None

    # connection parameters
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
        # convert to dictionary list
        result = [dict(row) for row in rows]
        logger.info(f"SQL executed successfully, return {len(result)} rows")

        return result
    except Exception as e:
        logger.error(f"SQL execution failed: {e}")
        logger.error(f"SQL statement: {sql}")
        return None
