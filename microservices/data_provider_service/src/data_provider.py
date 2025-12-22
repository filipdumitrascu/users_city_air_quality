"""
Data Provider Service - Kafka Consumer + QuestDB Writer + REST API

Consumes sensor readings from Kafka, writes to QuestDB time-series database,
and provides REST API for querying historical data.
"""
from fastapi import FastAPI, HTTPException, Query
from typing import Optional, List
from datetime import datetime, timedelta
import asyncio
import logging
import sys

# Add common library to path
sys.path.insert(0, '/app/common')
from common import KafkaSubscriber

from .config import settings
from .questdb_client import QuestDBClient

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="CityAirQ Data Provider Service",
    description="Air quality data storage and retrieval API",
    version="1.0.0"
)

# Initialize QuestDB client
questdb_client = None


@app.on_event("startup")
async def startup_event():
    """Initialize QuestDB and Kafka consumer on startup"""
    global questdb_client
    
    try:
        # Initialize QuestDB client
        questdb_client = QuestDBClient(
            host=settings.QUESTDB_HOST,
            port=settings.QUESTDB_PORT
        )
        logger.info(f"Connected to QuestDB at {settings.QUESTDB_HOST}:{settings.QUESTDB_PORT}")
        
        # Initialize table if needed
        await questdb_client.ensure_table_exists()
        
        # Start Kafka consumer in background
        async def process_sensor_reading(message):
            """Process sensor reading from Kafka"""
            try:
                data = message.value
                logger.info(f"Received reading: sensor={data.get('sensor_id')}, reading_id={data.get('reading_id')}")
                
                # Write to QuestDB
                await questdb_client.insert_reading(data)
                
                logger.info(f"Stored reading in QuestDB: {data.get('reading_id')}")
                return True
                
            except Exception as e:
                logger.error(f"Failed to process reading: {e}")
                return False
        
        subscriber = KafkaSubscriber(
            topic=settings.KAFKA_SENSOR_TOPIC,
            group_id=settings.KAFKA_CONSUMER_GROUP,
            process_message=process_sensor_reading,
            bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS
        )
        
        # Start consumer in background task
        asyncio.create_task(subscriber.start_subscriber())
        logger.info(f"Kafka consumer started: topic={settings.KAFKA_SENSOR_TOPIC}")
        
    except Exception as e:
        logger.error(f"Startup failed: {e}")
        raise


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("Data Provider Service shutting down...")
    if questdb_client:
        questdb_client.close()


@app.get("/")
async def root():
    """Service information"""
    return {
        "service": "data-provider-service",
        "version": "1.0.0",
        "status": "running",
        "database": "QuestDB"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "data-provider-service",
        "questdb_connected": questdb_client is not None
    }


@app.get("/readings")
async def get_readings(
    sensor_id: Optional[str] = Query(None, description="Filter by sensor ID"),
    start_time: Optional[str] = Query(None, description="Start time (ISO 8601)"),
    end_time: Optional[str] = Query(None, description="End time (ISO 8601)"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum results to return"),
    offset: int = Query(0, ge=0, description="Number of results to skip")
):
    """
    Query sensor readings from QuestDB
    
    Supports filtering by sensor, time range, with pagination.
    """
    if not questdb_client:
        raise HTTPException(503, "Database not available")
    
    try:
        readings = await questdb_client.query_readings(
            sensor_id=sensor_id,
            start_time=start_time,
            end_time=end_time,
            limit=limit,
            offset=offset
        )
        
        return {
            "status": "success",
            "count": len(readings),
            "readings": readings,
            "filters": {
                "sensor_id": sensor_id,
                "start_time": start_time,
                "end_time": end_time
            },
            "pagination": {
                "limit": limit,
                "offset": offset
            }
        }
        
    except Exception as e:
        logger.error(f"Query failed: {e}")
        raise HTTPException(500, f"Query failed: {str(e)}")


@app.get("/readings/latest")
async def get_latest_readings(
    sensor_id: Optional[str] = Query(None, description="Filter by sensor ID"),
    limit: int = Query(10, ge=1, le=100, description="Number of latest readings")
):
    """
    Get latest sensor readings
    
    Returns most recent readings, optionally filtered by sensor.
    """
    if not questdb_client:
        raise HTTPException(503, "Database not available")
    
    try:
        readings = await questdb_client.get_latest_readings(
            sensor_id=sensor_id,
            limit=limit
        )
        
        return {
            "status": "success",
            "count": len(readings),
            "readings": readings
        }
        
    except Exception as e:
        logger.error(f"Query failed: {e}")
        raise HTTPException(500, f"Query failed: {str(e)}")


@app.get("/readings/statistics")
async def get_statistics(
    sensor_id: str = Query(..., description="Sensor ID"),
    period: str = Query("day", regex="^(hour|day|week|month)$", description="Aggregation period"),
    start_time: Optional[str] = Query(None, description="Start time (ISO 8601)"),
    end_time: Optional[str] = Query(None, description="End time (ISO 8601)")
):
    """
    Get aggregated statistics for sensor
    
    Returns average, min, max values for specified time period.
    """
    if not questdb_client:
        raise HTTPException(503, "Database not available")
    
    try:
        stats = await questdb_client.get_statistics(
            sensor_id=sensor_id,
            period=period,
            start_time=start_time,
            end_time=end_time
        )
        
        return {
            "status": "success",
            "sensor_id": sensor_id,
            "period": period,
            "statistics": stats
        }
        
    except Exception as e:
        logger.error(f"Statistics query failed: {e}")
        raise HTTPException(500, f"Query failed: {str(e)}")


@app.get("/sensors")
async def list_sensors():
    """
    List all unique sensors that have submitted data
    """
    if not questdb_client:
        raise HTTPException(503, "Database not available")
    
    try:
        sensors = await questdb_client.list_sensors()
        
        return {
            "status": "success",
            "count": len(sensors),
            "sensors": sensors
        }
        
    except Exception as e:
        logger.error(f"Query failed: {e}")
        raise HTTPException(500, f"Query failed: {str(e)}")


@app.delete("/readings")
async def delete_readings(
    sensor_id: Optional[str] = Query(None, description="Delete by sensor ID"),
    before_time: Optional[str] = Query(None, description="Delete before this time")
):
    """
    Delete old readings (admin endpoint - should be protected)
    
    Useful for data retention policies.
    """
    if not questdb_client:
        raise HTTPException(503, "Database not available")
    
    if not sensor_id and not before_time:
        raise HTTPException(400, "Must specify sensor_id or before_time")
    
    try:
        deleted_count = await questdb_client.delete_readings(
            sensor_id=sensor_id,
            before_time=before_time
        )
        
        return {
            "status": "success",
            "deleted_count": deleted_count,
            "sensor_id": sensor_id,
            "before_time": before_time
        }
        
    except Exception as e:
        logger.error(f"Delete failed: {e}")
        raise HTTPException(500, f"Delete failed: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8004)
