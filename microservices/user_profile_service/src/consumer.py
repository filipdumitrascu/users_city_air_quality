"""
Kafka Consumer - Main Entry Point for User Profile Service

Subscribes to user_topic and processes events
"""
import asyncio
import logging
import sys
import signal

sys.path.insert(0, '/app/common')
from common import KafkaSubscriber

from config import get_settings
from event_processor import get_event_processor

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    stream=sys.stdout
)
logger = logging.getLogger(__name__)


class UserProfileConsumer:
    """
    Main consumer for User Profile Service
    Runs the Kafka subscriber and processes user events
    """

    def __init__(self):
        self.settings = get_settings()
        self.processor = get_event_processor()
        self.subscriber = None
        self.running = False

        logger.info(f"UserProfileConsumer initialized: {self.settings}")

    async def process_message(self, message):
        """
        Callback for processing Kafka messages

        Args:
            message: Kafka message object with .value (dict)
        """
        try:
            event_data = message.value

            logger.info(
                f"Received message: offset={message.offset}, "
                f"partition={message.partition}, "
                f"event_type={event_data.get('event_type')}"
            )

            # Process the event
            success = await self.processor.process_event(event_data)

            if success:
                logger.info(f"Event processed successfully: {event_data.get('event_id')}")
            else:
                logger.error(f"Failed to process event: {event_data.get('event_id')}")
                # Message will be retried (not committed)
                raise Exception("Event processing failed")

        except Exception as e:
            logger.error(f"Error in message callback: {e}", exc_info=True)
            raise

    async def start(self):
        """Start the Kafka consumer"""
        try:
            logger.info("Starting User Profile Service consumer...")

            # Create subscriber
            self.subscriber = KafkaSubscriber(
                topic=self.settings.KAFKA_USER_TOPIC,
                group_id=self.settings.KAFKA_CONSUMER_GROUP_ID,
                process_message=self.process_message,
                bootstrap_servers=self.settings.KAFKA_BOOTSTRAP_SERVERS,
                auto_offset_reset='earliest'
            )

            self.running = True

            # Start consuming (returns immediately after starting thread)
            await self.subscriber.start_subscriber()
            
            logger.info("Consumer running. Waiting for messages...")
            while self.running:
                await asyncio.sleep(1)

        except KeyboardInterrupt:
            logger.info("Consumer stopped by user (Ctrl+C)")
        except Exception as e:
            logger.error(f"Error in consumer: {e}", exc_info=True)
            raise
        finally:
            await self.stop()

    async def stop(self):
        """Stop the consumer gracefully"""
        logger.info("Stopping User Profile Service consumer...")

        if self.subscriber:
            self.subscriber.stop()

        self.running = False
        logger.info("Consumer stopped")


# Global consumer instance
consumer = None

def handle_shutdown(signum, frame):
    """Handle shutdown signals"""
    logger.info(f"Received signal {signum}, shutting down...")
    if consumer:
        asyncio.create_task(consumer.stop())


async def main():
    """Main entry point"""
    global consumer

    # Register signal handlers
    signal.signal(signal.SIGINT, handle_shutdown)
    signal.signal(signal.SIGTERM, handle_shutdown)

    # Create and start consumer
    consumer = UserProfileConsumer()

    logger.info("=" * 60)
    logger.info("User Profile Service - Kafka Consumer")
    logger.info("=" * 60)
    logger.info(f"Topic: {consumer.settings.KAFKA_USER_TOPIC}")
    logger.info(f"Group ID: {consumer.settings.KAFKA_CONSUMER_GROUP_ID}")
    logger.info(f"Kafka: {consumer.settings.KAFKA_BOOTSTRAP_SERVERS}")
    logger.info(f"Database Service: {consumer.settings.DATABASE_SERVICE_URL}")
    logger.info("=" * 60)
    
    await consumer.start()


if __name__ == "__main__":
    asyncio.run(main())
