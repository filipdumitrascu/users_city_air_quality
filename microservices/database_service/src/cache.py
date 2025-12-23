"""
Redis Cache Module for Database Service

Provides caching layer to reduce database load and improve response times.
Implements cache-aside pattern with TTL and invalidation strategies.
"""
import redis
import json
import logging
from typing import Optional, Any, Callable
from functools import wraps
from datetime import timedelta

logger = logging.getLogger(__name__)


class RedisCache:
    """Redis cache client with helper methods"""
    
    def __init__(self, host: str, port: int, password: str, db: int = 0):
        """
        Initialize Redis cache client
        
        Args:
            host: Redis hostname
            port: Redis port
            password: Redis password
            db: Redis database number (default 0)
        """
        self.client = redis.Redis(
            host=host,
            port=port,
            password=password,
            db=db,
            decode_responses=True,
            socket_connect_timeout=5,
            socket_timeout=5
        )
        self.connected = False
        self._test_connection()
    
    def _test_connection(self):
        """Test Redis connection"""
        try:
            self.client.ping()
            self.connected = True
            logger.info("Redis cache connected successfully")
        except Exception as e:
            self.connected = False
            logger.warning(f"Redis connection failed: {e}")
    
    def get(self, key: str) -> Optional[Any]:
        """
        Get value from cache
        
        Args:
            key: Cache key
        
        Returns:
            Cached value or None if not found
        """
        if not self.connected:
            return None
        
        try:
            value = self.client.get(key)
            if value:
                logger.debug(f"Cache HIT: {key}")
                return json.loads(value)
            logger.debug(f"Cache MISS: {key}")
            return None
        except Exception as e:
            logger.error(f"Cache get error for key {key}: {e}")
            return None
    
    def set(self, key: str, value: Any, ttl: int = 300):
        """
        Set value in cache with TTL
        
        Args:
            key: Cache key
            value: Value to cache (will be JSON serialized)
            ttl: Time to live in seconds (default 5 minutes)
        """
        if not self.connected:
            return
        
        try:
            serialized = json.dumps(value, default=str)
            self.client.setex(key, ttl, serialized)
            logger.debug(f"Cache SET: {key} (TTL: {ttl}s)")
        except Exception as e:
            logger.error(f"Cache set error for key {key}: {e}")
    
    def delete(self, key: str):
        """
        Delete key from cache
        
        Args:
            key: Cache key to delete
        """
        if not self.connected:
            return
        
        try:
            self.client.delete(key)
            logger.debug(f"Cache DELETE: {key}")
        except Exception as e:
            logger.error(f"Cache delete error for key {key}: {e}")
    
    def invalidate_pattern(self, pattern: str):
        """
        Invalidate all keys matching pattern
        
        Args:
            pattern: Pattern to match (e.g., "users:*")
        """
        if not self.connected:
            return
        
        try:
            keys = self.client.keys(pattern)
            if keys:
                self.client.delete(*keys)
                logger.info(f"Cache invalidated {len(keys)} keys matching: {pattern}")
        except Exception as e:
            logger.error(f"Cache invalidation error for pattern {pattern}: {e}")
    
    def flush_all(self):
        """Flush all cache (use with caution!)"""
        if not self.connected:
            return
        
        try:
            self.client.flushdb()
            logger.warning("Cache flushed - all keys deleted")
        except Exception as e:
            logger.error(f"Cache flush error: {e}")


# Global cache instance
_cache_instance: Optional[RedisCache] = None


def init_cache(host: str, port: int, password: str) -> RedisCache:
    """
    Initialize global cache instance
    
    Args:
        host: Redis hostname
        port: Redis port
        password: Redis password
    
    Returns:
        RedisCache instance
    """
    global _cache_instance
    _cache_instance = RedisCache(host, port, password)
    return _cache_instance


def get_cache() -> Optional[RedisCache]:
    """Get global cache instance"""
    return _cache_instance


def cache_result(key_prefix: str, ttl: int = 300):
    """
    Decorator for caching function results
    
    Usage:
        @cache_result("users:all", ttl=300)
        def get_all_users():
            return db.query(User).all()
    
    Args:
        key_prefix: Cache key prefix
        ttl: Time to live in seconds
    
    Returns:
        Decorator function
    """
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            cache = get_cache()
            
            # Generate cache key from function args
            key_parts = [key_prefix]
            if args:
                key_parts.extend([str(arg) for arg in args if arg is not None])
            if kwargs:
                key_parts.extend([f"{k}={v}" for k, v in sorted(kwargs.items()) if v is not None])
            cache_key = ":".join(key_parts)
            
            # Try cache first
            if cache:
                cached_value = cache.get(cache_key)
                if cached_value is not None:
                    return cached_value
            
            # Cache miss - execute function
            result = await func(*args, **kwargs)
            
            # Store in cache
            if cache and result is not None:
                cache.set(cache_key, result, ttl)
            
            return result
        
        return wrapper
    return decorator


def invalidate_cache(*patterns: str):
    """
    Invalidate cache for given patterns
    
    Usage:
        invalidate_cache("users:*", "statistics:*")
    
    Args:
        patterns: Cache key patterns to invalidate
    """
    cache = get_cache()
    if cache:
        for pattern in patterns:
            cache.invalidate_pattern(pattern)


# Cache key builders
def user_cache_key(user_id: str) -> str:
    """Build cache key for single user"""
    return f"user:{user_id}"


def users_list_cache_key(role: Optional[str] = None, active: Optional[bool] = None) -> str:
    """Build cache key for user list"""
    key = "users:list"
    if role:
        key += f":role={role}"
    if active is not None:
        key += f":active={active}"
    return key


def statistics_cache_key() -> str:
    """Build cache key for statistics"""
    return "statistics:users"
