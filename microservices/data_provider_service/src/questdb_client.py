"""
QuestDB Client - Wrapper for QuestDB operations

Uses PostgreSQL wire protocol for compatibility with psycopg2.
QuestDB is fully compatible with PostgreSQL protocol.
"""
import psycopg2
from psycopg2.extras import RealDictCursor
from typing import Optional, List, Dict, Any
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class QuestDBClient:
    """Client for QuestDB time-series database operations"""
    
    def __init__(self, host: str, port: int):
        """
        Initialize QuestDB client
        
        Args:
            host: QuestDB hostname
            port: PostgreSQL wire protocol port (default 8812)
        """
        self.host = host
        self.port = port
        self.conn = None
        self._connect()
    
    def _connect(self):
        """Establish connection to QuestDB"""
        try:
            self.conn = psycopg2.connect(
                host=self.host,
                port=self.port,
                user='admin',
                password='quest',
                database='qdb'
            )
            self.conn.autocommit = True
            logger.info(f"Connected to QuestDB at {self.host}:{self.port}")
        except Exception as e:
            logger.error(f"Failed to connect to QuestDB: {e}")
            raise
    
    def close(self):
        """Close connection"""
        if self.conn:
            self.conn.close()
            logger.info("QuestDB connection closed")
    
    async def ensure_table_exists(self):
        """Create table if it doesn't exist"""
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS air_quality_readings (
                    sensor_id SYMBOL,
                    timestamp TIMESTAMP,
                    location_lat DOUBLE,
                    location_lon DOUBLE,
                    pm10 DOUBLE,
                    pm25 DOUBLE,
                    no2 DOUBLE,
                    so2 DOUBLE,
                    o3 DOUBLE,
                    co DOUBLE,
                    temperature DOUBLE,
                    humidity DOUBLE,
                    pressure DOUBLE
                ) timestamp(timestamp) PARTITION BY DAY;
            """)
            logger.info("QuestDB table ensured")
        except Exception as e:
            logger.error(f"Failed to create table: {e}")
            raise
    
    async def insert_reading(self, data: Dict[str, Any]):
        """Insert sensor reading into QuestDB"""
        try:
            cursor = self.conn.cursor()
            
            # Parse timestamp
            timestamp = data.get('timestamp')
            if not timestamp:
                from datetime import datetime, timezone
                timestamp = datetime.now(timezone.utc)
            elif isinstance(timestamp, str):
                timestamp = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
            
            # Convert datetime to STRING for QuestDB
            if hasattr(timestamp, 'isoformat'):
                timestamp_str = timestamp.isoformat()
            else:
                timestamp_str = str(timestamp)
            
            query = """
                INSERT INTO air_quality_readings (
                    sensor_id, timestamp, location_lat, location_lon,
                    pm10, pm25, no2, so2, o3, co,
                    temperature, humidity, pressure
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            values = (
                data.get('sensor_id'),
                timestamp_str,
                data.get('location_lat'),
                data.get('location_lon'),
                data.get('pm10'),
                data.get('pm25'),
                data.get('no2'),
                data.get('so2'),
                data.get('o3'),
                data.get('co'),
                data.get('temperature'),
                data.get('humidity'),
                data.get('pressure')
            )
            
            cursor.execute(query, values)
            logger.debug(f"Inserted reading: sensor={data.get('sensor_id')}")
            
        except Exception as e:
            logger.error(f"Failed to insert reading: {e}")
            raise
    
    async def query_readings(
        self,
        sensor_id: Optional[str] = None,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """
        Query sensor readings with filters
        
        Returns list of readings as dictionaries
        """
        try:
            cursor = self.conn.cursor(cursor_factory=RealDictCursor)
            
            query = "SELECT * FROM air_quality_readings WHERE 1=1"
            params = []
            
            if sensor_id:
                query += " AND sensor_id = %s"
                params.append(sensor_id)
            
            if start_time:
                query += " AND timestamp >= %s"
                params.append(start_time)
            
            if end_time:
                query += " AND timestamp <= %s"
                params.append(end_time)
            
            query += " ORDER BY timestamp DESC LIMIT %s"
            params.append(limit)
            
            cursor.execute(query, params)
            results = cursor.fetchall()
            
            # Convert to list of dicts
            readings = [dict(row) for row in results]
            
            return readings
            
        except Exception as e:
            logger.error(f"Query failed: {e}")
            raise
    
    async def get_latest_readings(
        self,
        sensor_id: Optional[str] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Get latest readings"""
        return await self.query_readings(
            sensor_id=sensor_id,
            limit=limit
        )

    async def get_statistics(
        self,
        sensor_id: str,
        period: str = "day",
        start_time: Optional[str] = None,
        end_time: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Get aggregated statistics
        
        Returns average, min, max values for pollutants
        """
        try:
            cursor = self.conn.cursor(cursor_factory=RealDictCursor)
            
            # Map period to sample interval
            sample_map = {
                "hour": "1h",
                "day": "1d",
                "week": "1w",
                "month": "1M"
            }
            sample_interval = sample_map.get(period, "1d")
            
            query = f"""
                SELECT 
                    sample_by({sample_interval}, timestamp) as time_bucket,
                    AVG(pm10) as avg_pm10,
                    MIN(pm10) as min_pm10,
                    MAX(pm10) as max_pm10,
                    AVG(pm25) as avg_pm25,
                    MIN(pm25) as min_pm25,
                    MAX(pm25) as max_pm25,
                    AVG(no2) as avg_no2,
                    MIN(no2) as min_no2,
                    MAX(no2) as max_no2,
                    COUNT(*) as reading_count
                FROM air_quality_readings
                WHERE sensor_id = %s
            """
            
            params = [sensor_id]
            
            if start_time:
                query += " AND timestamp >= %s"
                params.append(start_time)
            
            if end_time:
                query += " AND timestamp <= %s"
                params.append(end_time)
            
            query += f" SAMPLE BY {sample_interval}"
            
            cursor.execute(query, params)
            results = cursor.fetchall()
            
            stats = [dict(row) for row in results]
            
            return stats
            
        except Exception as e:
            logger.error(f"Statistics query failed: {e}")
            raise
    
    async def list_sensors(self) -> List[str]:
        """Get list of unique sensors"""
        try:
            cursor = self.conn.cursor()
            
            query = "SELECT DISTINCT sensor_id FROM air_quality_readings ORDER BY sensor_id"
            cursor.execute(query)
            
            results = cursor.fetchall()
            sensors = [row[0] for row in results]
            
            return sensors
            
        except Exception as e:
            logger.error(f"Failed to list sensors: {e}")
            raise
    
    async def delete_readings(
        self,
        sensor_id: Optional[str] = None,
        before_time: Optional[str] = None
    ) -> int:
        """
        Delete readings (for data retention)
        
        Returns number of deleted rows
        """
        try:
            cursor = self.conn.cursor()
            
            query = "DELETE FROM air_quality_readings WHERE 1=1"
            params = []
            
            if sensor_id:
                query += " AND sensor_id = %s"
                params.append(sensor_id)
            
            if before_time:
                query += " AND timestamp < %s"
                params.append(before_time)
            
            cursor.execute(query, params)
            deleted_count = cursor.rowcount
            
            logger.info(f"Deleted {deleted_count} readings")
            return deleted_count
            
        except Exception as e:
            logger.error(f"Delete failed: {e}")
            raise