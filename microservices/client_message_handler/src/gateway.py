"""
Client Message Handler (Gateway Service)
FastAPI Application
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging
import sys

from config import get_settings
from routes import events

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    stream=sys.stdout
)
logger = logging.getLogger(__name__)

# Get settings
settings = get_settings()
logger.info(f"Starting Gateway Service: {settings}")

# Initialize FastAPI app
app = FastAPI(
    title="CityAirQ Gateway Service",
    description="API Gateway and Kafka Producer for CityAirQ",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production: restrict to specific origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(events.router)

# Root endpoint
@app.get("/")
async def root():
    """Service information"""
    return {
        "service": "client-message-handler",
        "version": "1.0.0",
        "status": "running",
        "description": "API Gateway and Kafka Producer for CityAirQ",
        "kafka_topic": settings.KAFKA_USER_TOPIC,
        "endpoints": {
            "docs": "/docs",
            "health": "/health",
            "simulate_events": "/events/simulate/*"
        }
    }

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "client-message-handler",
        "kafka_bootstrap": settings.KAFKA_BOOTSTRAP_SERVERS,
        "kafka_topic": settings.KAFKA_USER_TOPIC
    }

# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize resources on startup"""
    logger.info("Gateway Service started successfully")
    logger.info(f"Kafka bootstrap: {settings.KAFKA_BOOTSTRAP_SERVERS}")
    logger.info(f"Publishing to topic: {settings.KAFKA_USER_TOPIC}")

# Shutdown event
@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup resources on shutdown"""
    logger.info("Gateway Service shutting down...")

    # Close Kafka producer
    try:
        from kafka_producer import get_kafka_producer
        producer = get_kafka_producer()
        producer.close()
    except Exception as e:
        logger.error(f"Error closing Kafka producer: {e}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host=settings.SERVICE_HOST,
        port=settings.SERVICE_PORT,
        log_level=settings.LOG_LEVEL.lower()
    )
