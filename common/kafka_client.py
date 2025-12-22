"""
Kafka Client - Publisher/Subscriber pattern
Similar to Google Pub/Sub but using Apache Kafka

This provides a reusable abstraction for Kafka operations
"""
import json
import logging
import asyncio
from typing import Callable, Optional, Dict, Any
from kafka import KafkaProducer, KafkaConsumer
from kafka.errors import KafkaError
from pydantic import BaseModel
import threading

logger = logging.getLogger(__name__)

class KafkaPublisher:
    """
    Kafka Publisher - sends messages to topics

    Similar to PubSubClientPublisher from Google Pub/Sub
    Usage:
        publisher = KafkaPublisher(bootstrap_servers='kafka:29092')
        publisher.publish_message('user_topic', message_data)
    """

    def __init__(
        self,
        bootstrap_servers: str = 'kafka:29092',
        client_id: Optional[str] = None,
        **kwargs
    ):
        """
        Initialize Kafka Producer
        
        Args:
            bootstrap_servers: Kafka broker address (default: kafka:29092 for Docker network)
            client_id: Optional client identifier
            **kwargs: Additional KafkaProducer configuration
        """
        self.bootstrap_servers = bootstrap_servers
        self.client_id = client_id or 'cityairq-publisher'

        # Default producer configuration
        producer_config = {
            'bootstrap_servers': [self.bootstrap_servers],
            'client_id': self.client_id,
            'value_serializer': lambda v: json.dumps(v).encode('utf-8'),
            'key_serializer': lambda k: k.encode('utf-8') if k else None,
            'acks': 'all',  # Wait for all replicas to acknowledge
            'retries': 3,
            'max_in_flight_requests_per_connection': 1,  # Ensure ordering
            'compression_type': 'gzip',
        }
        producer_config.update(kwargs)

        try:
            self.producer = KafkaProducer(**producer_config)
            logger.info(f"KafkaPublisher initialized: {self.bootstrap_servers}")
        except KafkaError as e:
            logger.error(f"Failed to initialize KafkaProducer: {e}")
            raise

    def publish_message(
        self,
        topic_name: str,
        message_data: Dict[str, Any] | BaseModel,
        key: Optional[str] = None
    ) -> None:
        """
        Publish a message to a Kafka topic

        Args:
            topic_name: Name of the Kafka topic
            message_data: Message payload (dict or Pydantic model)
            key: Optional message key for partitioning

        Example:
            publisher.publish_message(
                'user_topic',
                {'event_type': 'USER_REGISTERED', 'keycloak_id': '123'}
            )
        """
        try:
            # Convert Pydantic model to dict if necessary
            if isinstance(message_data, BaseModel):
                message_dict = message_data.model_dump(mode='json')
            else:
                message_dict = message_data

            # Send message
            future = self.producer.send(
                topic=topic_name,
                value=message_dict,
                key=key
            )

            # Wait for send to complete (blocking)
            record_metadata = future.get(timeout=10)

            logger.info(
                f"Message published to {topic_name} "
                f"(partition={record_metadata.partition}, "
                f"offset={record_metadata.offset})"
            )

        except KafkaError as e:
            logger.error(f"Failed to publish message to {topic_name}: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error publishing message: {e}")
            raise

    def close(self):
        """Close the producer and flush remaining messages"""
        if self.producer:
            self.producer.flush()
            self.producer.close()
            logger.info("KafkaPublisher closed")


class KafkaSubscriber:
    """
    Kafka Subscriber - consumes messages from topics

    Similar to PubSubClientSubscriber from Google Pub/Sub
    Usage:
        async def process_message(message):
            print(f"Received: {message.value}")

        subscriber = KafkaSubscriber(
            topic='user_topic',
            group_id='user-profile-service',
            process_message=process_message
        )
        await subscriber.start_subscriber()
    """

    def __init__(
        self,
        topic: str,
        group_id: str,
        process_message: Callable,
        bootstrap_servers: str = 'kafka:29092',
        auto_offset_reset: str = 'earliest',
        **kwargs
    ):
        """
        Initialize Kafka Consumer

        Args:
            topic: Kafka topic to consume from
            group_id: Consumer group ID (important for parallel processing)
            process_message: Async callback function to process messages
            bootstrap_servers: Kafka broker address
            auto_offset_reset: Where to start reading ('earliest' or 'latest')
            **kwargs: Additional KafkaConsumer configuration
        """
        self.topic = topic
        self.group_id = group_id
        self.process_message = process_message
        self.bootstrap_servers = bootstrap_servers
        self.consumer = None

        # Default consumer configuration
        self.consumer_config = {
            'bootstrap_servers': [self.bootstrap_servers],
            'group_id': self.group_id,
            'auto_offset_reset': auto_offset_reset,
            'enable_auto_commit': False,  # Manual commit after processing
            'value_deserializer': lambda m: json.loads(m.decode('utf-8')),
            'key_deserializer': lambda k: k.decode('utf-8') if k else None,
            'max_poll_records': 10,  # Process in small batches
            'session_timeout_ms': 30000,
            'heartbeat_interval_ms': 10000,
        }
        self.consumer_config.update(kwargs)

        logger.info(
            f"KafkaSubscriber initialized: topic={topic}, "
            f"group_id={group_id}, bootstrap={bootstrap_servers}"
        )

    async def callback(self, message):
        """
        Process a single message with async support

        Wraps the user's process_message callback and handles
        acknowledgment (commit) or negative acknowledgment (no commit)
        """
        try:
            # Call user's async processing function
            await self.process_message(message)

            # Commit offset (acknowledge message)
            self.consumer.commit()
            logger.debug(f"Message processed and committed: offset={message.offset}")

        except Exception as e:
            logger.error(f"Error processing message: {e}", exc_info=True)
            # Don't commit - message will be reprocessed
            # In production, implement retry logic with dead letter queue

    async def start_subscriber(self):
        """Start consuming messages in background thread"""
        
        main_loop = asyncio.get_running_loop()
        
        def _consume_loop():
            """Blocking Kafka consumer loop"""
            try:
                self.consumer = KafkaConsumer(
                    self.topic,
                    **self.consumer_config
                )
                logger.info(f"Listening for messages on topic '{self.topic}'...")
                
                for message in self.consumer:
                    logger.debug(f"Received message: partition={message.partition}")
                    
                    # Process message in MAIN loop (FastAPI's loop)
                    future = asyncio.run_coroutine_threadsafe(
                        self.callback(message),
                        main_loop
                    )
                    
                    try:
                        future.result(timeout=30)  # Wait max 30s
                    except Exception as e:
                        logger.error(f"Message processing failed: {e}")
                    
            except Exception as e:
                logger.error(f"Kafka consumer thread error: {e}")
        
        # Start consumer thread
        consumer_thread = threading.Thread(target=_consume_loop, daemon=True)
        consumer_thread.start()
        logger.info(f"Kafka consumer thread started for topic '{self.topic}'")

    def stop(self):
        """Stop the subscriber (can be called from another thread)"""
        if self.consumer:
            self.consumer.close()
            logger.info("KafkaSubscriber stopped")


# Convenience functions for simple use cases

def create_publisher(bootstrap_servers: str = 'kafka:29092', **kwargs) -> KafkaPublisher:
    """Factory function to create a KafkaPublisher instance"""
    return KafkaPublisher(bootstrap_servers=bootstrap_servers, **kwargs)


def create_subscriber(
    topic: str,
    group_id: str,
    process_message: Callable,
    bootstrap_servers: str = 'kafka:29092',
    **kwargs
) -> KafkaSubscriber:
    """Factory function to create a KafkaSubscriber instance"""
    return KafkaSubscriber(
        topic=topic,
        group_id=group_id,
        process_message=process_message,
        bootstrap_servers=bootstrap_servers,
        **kwargs
    )
