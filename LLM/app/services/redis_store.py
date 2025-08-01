"""
Redis Memory Store - Redis存储实现
提供异步Redis连接和操作
"""

import json
import logging
import asyncio
from typing import Optional, Any, Union
import aioredis
from app.services.memory_manager import BaseMemoryStore


class RedisStore(BaseMemoryStore):
    """Redis存储实现"""
    
    def __init__(self, redis_url: str = "redis://localhost:6379", db: int = 0):
        self.redis_url = redis_url
        self.db = db
        self.redis = None
        self.logger = logging.getLogger(__name__)
        self._connection_lock = asyncio.Lock()
    
    async def _ensure_connection(self) -> bool:
        """确保Redis连接"""
        if self.redis is None:
            async with self._connection_lock:
                if self.redis is None:  # Double-check locking
                    try:
                        self.redis = aioredis.from_url(
                            self.redis_url, 
                            db=self.db,
                            decode_responses=True,
                            socket_timeout=5,
                            socket_connect_timeout=5
                        )
                        
                        # 测试连接
                        await self.redis.ping()
                        self.logger.info(f"Redis connection established: {self.redis_url}")
                        return True
                        
                    except Exception as e:
                        self.logger.error(f"Failed to connect to Redis: {e}")
                        self.redis = None
                        return False
        return True
    
    async def get(self, key: str) -> Optional[Any]:
        """获取数据"""
        try:
            if not await self._ensure_connection():
                return None
            
            value = await self.redis.get(key)
            if value is None:
                return None
            
            # 尝试JSON反序列化
            try:
                return json.loads(value)
            except (json.JSONDecodeError, TypeError):
                return value
                
        except Exception as e:
            self.logger.error(f"Failed to get key {key}: {e}")
            return None
    
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """存储数据"""
        try:
            if not await self._ensure_connection():
                return False
            
            # JSON序列化
            if isinstance(value, (dict, list, tuple)):
                serialized_value = json.dumps(value, default=str)
            else:
                serialized_value = str(value)
            
            if ttl:
                await self.redis.setex(key, ttl, serialized_value)
            else:
                await self.redis.set(key, serialized_value)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to set key {key}: {e}")
            return False
    
    async def delete(self, key: str) -> bool:
        """删除数据"""
        try:
            if not await self._ensure_connection():
                return False
            
            result = await self.redis.delete(key)
            return result > 0
            
        except Exception as e:
            self.logger.error(f"Failed to delete key {key}: {e}")
            return False
    
    async def exists(self, key: str) -> bool:
        """检查键是否存在"""
        try:
            if not await self._ensure_connection():
                return False
            
            result = await self.redis.exists(key)
            return result > 0
            
        except Exception as e:
            self.logger.error(f"Failed to check existence of key {key}: {e}")
            return False
    
    async def get_keys_pattern(self, pattern: str) -> list:
        """根据模式获取键列表"""
        try:
            if not await self._ensure_connection():
                return []
            
            keys = await self.redis.keys(pattern)
            return keys
            
        except Exception as e:
            self.logger.error(f"Failed to get keys with pattern {pattern}: {e}")
            return []
    
    async def set_hash(self, key: str, field: str, value: Any, ttl: Optional[int] = None) -> bool:
        """设置哈希字段"""
        try:
            if not await self._ensure_connection():
                return False
            
            serialized_value = json.dumps(value, default=str) if isinstance(value, (dict, list)) else str(value)
            
            await self.redis.hset(key, field, serialized_value)
            
            if ttl:
                await self.redis.expire(key, ttl)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to set hash {key}:{field}: {e}")
            return False
    
    async def get_hash(self, key: str, field: str) -> Optional[Any]:
        """获取哈希字段"""
        try:
            if not await self._ensure_connection():
                return None
            
            value = await self.redis.hget(key, field)
            if value is None:
                return None
            
            try:
                return json.loads(value)
            except (json.JSONDecodeError, TypeError):
                return value
                
        except Exception as e:
            self.logger.error(f"Failed to get hash {key}:{field}: {e}")
            return None
    
    async def get_all_hash(self, key: str) -> dict:
        """获取哈希的所有字段"""
        try:
            if not await self._ensure_connection():
                return {}
            
            hash_data = await self.redis.hgetall(key)
            
            # 尝试反序列化所有值
            result = {}
            for field, value in hash_data.items():
                try:
                    result[field] = json.loads(value)
                except (json.JSONDecodeError, TypeError):
                    result[field] = value
            
            return result
            
        except Exception as e:
            self.logger.error(f"Failed to get all hash {key}: {e}")
            return {}
    
    async def increment(self, key: str, amount: int = 1) -> Optional[int]:
        """递增计数器"""
        try:
            if not await self._ensure_connection():
                return None
            
            result = await self.redis.incrby(key, amount)
            return result
            
        except Exception as e:
            self.logger.error(f"Failed to increment key {key}: {e}")
            return None
    
    async def add_to_list(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """添加到列表"""
        try:
            if not await self._ensure_connection():
                return False
            
            serialized_value = json.dumps(value, default=str) if isinstance(value, (dict, list)) else str(value)
            
            await self.redis.lpush(key, serialized_value)
            
            if ttl:
                await self.redis.expire(key, ttl)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to add to list {key}: {e}")
            return False
    
    async def get_list(self, key: str, start: int = 0, end: int = -1) -> list:
        """获取列表"""
        try:
            if not await self._ensure_connection():
                return []
            
            values = await self.redis.lrange(key, start, end)
            
            result = []
            for value in values:
                try:
                    result.append(json.loads(value))
                except (json.JSONDecodeError, TypeError):
                    result.append(value)
            
            return result
            
        except Exception as e:
            self.logger.error(f"Failed to get list {key}: {e}")
            return []
    
    async def get_connection_info(self) -> dict:
        """获取连接信息"""
        try:
            if not await self._ensure_connection():
                return {"status": "disconnected"}
            
            info = await self.redis.info()
            return {
                "status": "connected",
                "redis_version": info.get("redis_version"),
                "used_memory": info.get("used_memory_human"),
                "connected_clients": info.get("connected_clients"),
                "total_commands_processed": info.get("total_commands_processed")
            }
            
        except Exception as e:
            self.logger.error(f"Failed to get connection info: {e}")
            return {"status": "error", "error": str(e)}
    
    async def close(self):
        """关闭Redis连接"""
        if self.redis:
            try:
                await self.redis.close()
                self.logger.info("Redis connection closed")
            except Exception as e:
                self.logger.error(f"Error closing Redis connection: {e}")
            finally:
                self.redis = None


class RedisMemoryStoreFactory:
    """Redis存储工厂"""
    
    @staticmethod
    def create_store(redis_url: str = "redis://localhost:6379", db: int = 0) -> RedisStore:
        """创建Redis存储实例"""
        return RedisStore(redis_url, db)
    
    @staticmethod
    async def test_connection(redis_url: str = "redis://localhost:6379") -> bool:
        """测试Redis连接"""
        store = RedisStore(redis_url)
        try:
            # 测试基本操作
            test_key = "test_connection"
            await store.set(test_key, "test_value", ttl=10)
            value = await store.get(test_key)
            await store.delete(test_key)
            
            await store.close()
            return value == "test_value"
            
        except Exception as e:
            logging.getLogger(__name__).error(f"Redis connection test failed: {e}")
            return False