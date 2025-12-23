"""
Ingest Service - Air Quality Data Ingestion with Validation

Receives sensor readings via REST API, validates data against WHO thresholds,
and publishes to Kafka for asynchronous processing.
"""
from datetime import datetime, timezone
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field, validator
from typing import Optional
import logging
import uuid
import sys

# Add common library to path
sys.path.insert(0, '/app/common')
from common import KafkaPublisher

from .config import settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="CityAirQ Ingest Service",
    description="Air quality sensor data ingestion with validation",
    version="1.0.0"
)

# Initialize Kafka publisher
kafka_publisher = None


class SensorReading(BaseModel):
    """Sensor reading data model with WHO threshold validation"""
    
    sensor_id: str = Field(..., description="Unique sensor identifier", min_length=1, max_length=50)
    timestamp: Optional[str] = Field(default=None, description="Reading timestamp (ISO 8601)")
    location_lat: float = Field(..., ge=-90, le=90, description="Latitude (-90 to 90)")
    location_lon: float = Field(..., ge=-180, le=180, description="Longitude (-180 to 180)")
    
    # Air quality parameters
    pm10: float = Field(..., description="PM10 particulate matter (µg/m^3)")
    pm25: float = Field(..., description="PM2.5 particulate matter (µg/m^3)")
    no2: float = Field(..., description="Nitrogen dioxide (µg/m^3)")
    so2: Optional[float] = Field(default=None, description="Sulfur dioxide (µg/m^3)")
    o3: Optional[float] = Field(default=None, description="Ozone (µg/m^3)")
    co: Optional[float] = Field(default=None, description="Carbon monoxide (mg/m^3)")
    
    # Environmental parameters
    temperature: Optional[float] = Field(default=None, ge=-50, le=60, description="Temperature (°C)")
    humidity: Optional[float] = Field(default=None, ge=0, le=100, description="Humidity (%)")
    pressure: Optional[float] = Field(default=None, ge=800, le=1100, description="Pressure (hPa)")
    
    @validator('pm10')
    def validate_pm10(cls, v):
        """Validate PM10 within acceptable range (WHO: max 500 µg/m^3)"""
        if v < 0:
            raise ValueError('PM10 cannot be negative')
        if v > 500:
            raise ValueError('PM10 exceeds maximum threshold (500 µg/m^3)')
        return v
    
    @validator('pm25')
    def validate_pm25(cls, v):
        """Validate PM2.5 within acceptable range (WHO: max 250 µg/m^3)"""
        if v < 0:
            raise ValueError('PM2.5 cannot be negative')
        if v > 250:
            raise ValueError('PM2.5 exceeds maximum threshold (250 µg/m^3)')
        return v
    
    @validator('no2')
    def validate_no2(cls, v):
        """Validate NO2 within acceptable range (WHO: max 200 µg/m^3)"""
        if v < 0:
            raise ValueError('NO2 cannot be negative')
        if v > 400:
            raise ValueError('NO2 exceeds maximum threshold (400 µg/m^3)')
        return v
    
    @validator('so2')
    def validate_so2(cls, v):
        """Validate SO2 if provided (WHO: max 500 µg/m^3)"""
        if v is not None:
            if v < 0:
                raise ValueError('SO2 cannot be negative')
            if v > 500:
                raise ValueError('SO2 exceeds maximum threshold (500 µg/m^3)')
        return v
    
    @validator('o3')
    def validate_o3(cls, v):
        """Validate O3 if provided (WHO: max 240 µg/m^3)"""
        if v is not None:
            if v < 0:
                raise ValueError('O3 cannot be negative')
            if v > 240:
                raise ValueError('O3 exceeds maximum threshold (240 µg/m^3)')
        return v
    
    @validator('timestamp')
    def validate_timestamp(cls, v):
        """Validate timestamp format and not in future"""
        if v is None:
            return datetime.now(timezone.utc).isoformat()
        
        try:
            ts = datetime.fromisoformat(v.replace('Z', '+00:00'))
            if ts > datetime.now(timezone.utc):
                raise ValueError('Timestamp cannot be in the future')
            return v
        except ValueError as e:
            raise ValueError(f'Invalid timestamp format: {e}')
    
    class Config:
        json_schema_extra = {
            "example": {
                "sensor_id": "sensor_bucuresti_001",
                "timestamp": "2025-01-06T12:00:00Z",
                "location_lat": 44.4268,
                "location_lon": 26.1025,
                "pm10": 35.5,
                "pm25": 18.2,
                "no2": 42.1,
                "so2": 15.3,
                "o3": 65.8,
                "co": 0.8,
                "temperature": 22.5,
                "humidity": 65.0,
                "pressure": 1013.25
            }
        }


class IngestionResponse(BaseModel):
    """Response model for successful ingestion"""
    status: str = "accepted"
    reading_id: str
    sensor_id: str
    timestamp: str
    message: str = "Reading accepted for processing"


@app.on_event("startup")
async def startup_event():
    """Initialize Kafka publisher on startup"""
    global kafka_publisher
    
    try:
        kafka_publisher = KafkaPublisher(
            bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
            client_id=settings.SERVICE_NAME
        )
        logger.info(f"Ingest Service started - Publishing to topic: {settings.KAFKA_SENSOR_TOPIC}")
    except Exception as e:
        logger.error(f"Failed to initialize Kafka publisher: {e}")
        raise


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("Ingest Service shutting down...")
    if kafka_publisher:
        kafka_publisher.close()


@app.get("/")
async def root():
    """Service information"""
    return {
        "service": settings.SERVICE_NAME,
        "version": "1.0.0",
        "status": "running",
        "kafka_topic": settings.KAFKA_SENSOR_TOPIC
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": settings.SERVICE_NAME,
        "kafka_connected": kafka_publisher is not None
    }


@app.post("/readings", response_model=IngestionResponse, status_code=status.HTTP_202_ACCEPTED)
async def ingest_reading(reading: SensorReading):
    """
    Ingest air quality sensor reading
    
    Validates the reading against WHO thresholds and publishes to Kafka
    for asynchronous processing by Data Provider Service.
    
    Returns 202 Accepted as processing is asynchronous.
    """
    if not kafka_publisher:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Kafka publisher not available"
        )
    
    try:
        # Generate unique reading ID
        reading_id = str(uuid.uuid4())
        
        # Prepare message for Kafka
        message_data = {
            "reading_id": reading_id,
            **reading.dict()
        }
        
        # Publish to Kafka
        kafka_publisher.publish_message(
            topic_name=settings.KAFKA_SENSOR_TOPIC,
            message_data=message_data
        )
        
        logger.info(f"Reading ingested: sensor={reading.sensor_id}, reading_id={reading_id}")
        logger.info(reading.timestamp)

        curr_timestamp = reading.timestamp or datetime.now(timezone.utc).isoformat()

        return IngestionResponse(
            reading_id=reading_id,
            sensor_id=reading.sensor_id,
            timestamp=curr_timestamp
        )
        
    except Exception as e:
        logger.error(f"Failed to ingest reading: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ingestion failed: {str(e)}"
        )


@app.get("/readings/validate")
async def validate_reading(
    pm10: float,
    pm25: float,
    no2: float,
    so2: Optional[float] = None,
    o3: Optional[float] = None
):
    """
    Validate air quality values against WHO thresholds
    
    Useful for testing and pre-validation before sending actual readings.
    """
    validation_result = {
        "valid": True,
        "warnings": [],
        "errors": []
    }
    
    # WHO Guidelines (24-hour mean for PM, 1-hour for NO2)
    thresholds = {
        "pm10": {"warning": 50, "critical": 500},
        "pm25": {"warning": 25, "critical": 250},
        "no2": {"warning": 200, "critical": 400},
        "so2": {"warning": 500, "critical": 500},
        "o3": {"warning": 100, "critical": 240}
    }
    
    values = {"pm10": pm10, "pm25": pm25, "no2": no2}
    if so2 is not None:
        values["so2"] = so2
    if o3 is not None:
        values["o3"] = o3
    
    for param, value in values.items():
        if value < 0:
            validation_result["valid"] = False
            validation_result["errors"].append(f"{param.upper()} cannot be negative")
        elif value > thresholds[param]["critical"]:
            validation_result["valid"] = False
            validation_result["errors"].append(
                f"{param.upper()} exceeds critical threshold ({thresholds[param]['critical']} µg/m^3)"
            )
        elif value > thresholds[param]["warning"]:
            validation_result["warnings"].append(
                f"{param.upper()} exceeds WHO guideline ({thresholds[param]['warning']} µg/m^3)"
            )
    
    return validation_result


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8003)
