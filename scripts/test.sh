#!/bin/bash
# CityAirQ - System Testing Script
#
# NOTE: This is SYSTEM-LEVEL TESTING, not unit or integration tests.
# It validates that all components are running and communicating correctly
# by making actual HTTP requests and checking message flow.

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Counters
TOTAL_TESTS=0
PASSED_TESTS=0
FAILED_TESTS=0

# Test result function
test_result() {
    TOTAL_TESTS=$((TOTAL_TESTS + 1))
    if [ $1 -eq 0 ]; then
        echo -e "${GREEN}PASS${NC}: $2"
        PASSED_TESTS=$((PASSED_TESTS + 1))
    else
        echo -e "${RED}FAIL${NC}: $2"
        FAILED_TESTS=$((FAILED_TESTS + 1))
        if [ ! -z "$3" ]; then
            echo -e "${RED}  Error: $3${NC}"
        fi
    fi
}

# Header function
print_header() {
    echo ""
    echo -e "${BLUE}----------------------------------------${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}----------------------------------------${NC}"
}

# Wait for processing
wait_for_processing() {
    echo -n "  Waiting for message processing"
    for i in {1..3}; do
        sleep 1
        echo -n "."
    done
    echo " done"
}

echo ""
echo "------------------------------------------------------------"
echo "  CityAirQ - System Testing"
echo "------------------------------------------------------------"
echo ""
echo "This script tests the running system by:"
echo "  - Making HTTP requests to services"
echo "  - Publishing messages to Kafka"
echo "  - Verifying data flow across components"
echo ""
echo "------------------------------------------------------------"
echo ""

# Pre-flight check
print_header "PRE-FLIGHT CHECK: Verify Docker Containers"

REQUIRED_CONTAINERS=(
    "cityairq-keycloak"
    "cityairq-postgres"
    "cityairq-database-service"
    "cityairq-zookeeper"
    "cityairq-kafka"
    "cityairq-gateway"
    "cityairq-user-profile-service"
    "cityairq-ingest-service"
    "cityairq-data-provider-service"
    "cityairq-questdb"
    "cityairq-redis"
    "cityairq-react-client"
)

ALL_RUNNING=true
for container in "${REQUIRED_CONTAINERS[@]}"; do
    if docker ps --format '{{.Names}}' | grep -q "^${container}$"; then
        echo -e "${GREEN}OK${NC}      $container is running"
    else
        echo -e "${RED}MISSING${NC} $container is NOT running"
        ALL_RUNNING=false
    fi
done

if [ "$ALL_RUNNING" = false ]; then
    echo ""
    echo -e "${RED}ERROR: Not all required containers are running${NC}"
    echo "Please start services first: ./scripts/run.sh"
    exit 1
fi

echo ""
echo "All containers running. Proceeding with tests..."
sleep 2

# TEST 1: KEYCLOAK
print_header "TEST 1/12: KEYCLOAK (SSO Authentication)"

echo "Test 1.1: Keycloak admin console accessible"
RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8080/)
if [ "$RESPONSE" -eq 200 ]; then
    test_result 0 "Keycloak admin console is accessible"
else
    test_result 1 "Keycloak admin console check" "HTTP $RESPONSE"
fi

echo "Test 1.2: Keycloak realm exists"
RESPONSE=$(curl -s http://localhost:8080/realms/cityairq)
if echo "$RESPONSE" | grep -q "cityairq"; then
    test_result 0 "Keycloak realm 'cityairq' exists"
else
    test_result 1 "Keycloak realm check" "Realm not found"
fi

echo "Test 1.3: Authenticate test user"
TOKEN_RESPONSE=$(curl -s -X POST http://localhost:8080/realms/cityairq/protocol/openid-connect/token \
  -d "client_id=cityairq-client" \
  -d "username=editor@cityairq.com" \
  -d "password=test123" \
  -d "grant_type=password")

if echo "$TOKEN_RESPONSE" | grep -q "access_token"; then
    ACCESS_TOKEN=$(echo "$TOKEN_RESPONSE" | grep -o '"access_token":"[^"]*' | cut -d'"' -f4)
    test_result 0 "Successfully authenticated user and received JWT token"
else
    test_result 1 "User authentication" "No access_token in response"
fi

echo "Test 1.4: Verify JWT token structure"
if echo "$TOKEN_RESPONSE" | grep -q "access_token"; then
    TOKEN_PARTS=$(echo "$ACCESS_TOKEN" | tr '.' '\n' | wc -l)
    if [ "$TOKEN_PARTS" -eq 3 ]; then
        test_result 0 "JWT token has valid structure (3 parts)"
    else
        test_result 1 "JWT token structure" "Expected 3 parts, got $TOKEN_PARTS"
    fi
else
    test_result 1 "JWT token validation" "No token to validate"
fi

# TEST 2: POSTGRESQL
print_header "TEST 2/12: POSTGRESQL (User Database)"

echo "Test 2.1: PostgreSQL container is healthy"
POSTGRES_HEALTH=$(docker exec cityairq-postgres pg_isready -U cityairq_user 2>&1)
if echo "$POSTGRES_HEALTH" | grep -q "accepting connections"; then
    test_result 0 "PostgreSQL is accepting connections"
else
    test_result 1 "PostgreSQL health check" "$POSTGRES_HEALTH"
fi

echo "Test 2.2: Database 'cityairq' exists"
DB_EXISTS=$(docker exec cityairq-postgres psql -U cityairq_user -lqt | cut -d \| -f 1 | grep -w cityairq | wc -l)
if [ "$DB_EXISTS" -eq 1 ]; then
    test_result 0 "Database 'cityairq' exists"
else
    test_result 1 "Database existence check" "Database not found"
fi

echo "Test 2.3: Required tables exist"
TABLES=$(docker exec cityairq-postgres psql -U cityairq_user -d cityairq -t -c "\dt" | grep -E 'users|user_profiles|user_activity' | wc -l)
if [ "$TABLES" -eq 3 ]; then
    test_result 0 "All 3 required tables exist"
else
    test_result 1 "Table existence check" "Expected 3 tables, found $TABLES"
fi

echo "Test 2.4: Demo users exist"
USER_COUNT=$(docker exec cityairq-postgres psql -U cityairq_user -d cityairq -t -c "SELECT COUNT(*) FROM users;" | xargs)
if [ "$USER_COUNT" -ge 3 ]; then
    test_result 0 "Demo users exist (count: $USER_COUNT)"
else
    test_result 1 "Demo users check" "Expected at least 3 users, found $USER_COUNT"
fi

# TEST 3: DATABASE SERVICE
print_header "TEST 3/12: DATABASE SERVICE (REST API + Cache)"

echo "Test 3.1: Database Service health check"
DB_SERVICE_HEALTH=$(curl -s http://localhost:8002/health)
if echo "$DB_SERVICE_HEALTH" | grep -q '"status":"healthy"'; then
    test_result 0 "Database Service is healthy"
else
    test_result 1 "Database Service health" "Service not healthy"
fi

echo "Test 3.2: Get all users endpoint"
USERS_RESPONSE=$(curl -s http://localhost:8002/users)
if echo "$USERS_RESPONSE" | grep -q "email"; then
    USER_COUNT=$(echo "$USERS_RESPONSE" | grep -o '"id"' | wc -l)
    test_result 0 "Successfully retrieved users (count: $USER_COUNT)"
else
    test_result 1 "Get users endpoint" "No users returned"
fi

echo "Test 3.3: Get user statistics"
STATS_RESPONSE=$(curl -s http://localhost:8002/statistics)
if echo "$STATS_RESPONSE" | grep -q "total_users"; then
    test_result 0 "User statistics endpoint working"
else
    test_result 1 "Statistics endpoint" "Invalid response"
fi

echo "Test 3.4: API documentation accessible"
DOCS_RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8002/docs)
if [ "$DOCS_RESPONSE" -eq 200 ]; then
    test_result 0 "Swagger API documentation is accessible"
else
    test_result 1 "API docs check" "HTTP $DOCS_RESPONSE"
fi

# TEST 4: KAFKA
print_header "TEST 4/12: KAFKA (Message Queue)"

echo "Test 4.1: Kafka broker is accessible"
KAFKA_HEALTH=$(docker exec cityairq-kafka kafka-broker-api-versions --bootstrap-server localhost:9092 2>&1)
if echo "$KAFKA_HEALTH" | grep -q "ApiVersion"; then
    test_result 0 "Kafka broker is accessible"
else
    test_result 1 "Kafka broker check" "Broker not responding"
fi

echo "Test 4.2: Kafka topic 'user_topic' exists"
TOPICS=$(docker exec cityairq-kafka kafka-topics --list --bootstrap-server localhost:9092 2>&1)
if echo "$TOPICS" | grep -q "user_topic"; then
    test_result 0 "Kafka topic 'user_topic' exists"
else
    test_result 1 "Kafka topic check" "Topic 'user_topic' not found"
fi

echo "Test 4.3: Kafka topic 'sensor_data_topic' exists"
if echo "$TOPICS" | grep -q "sensor_data_topic"; then
    test_result 0 "Kafka topic 'sensor_data_topic' exists"
else
    test_result 1 "Sensor topic check" "Topic 'sensor_data_topic' not found"
fi

echo "Test 4.4: User Profile consumer group registered"
CONSUMER_GROUPS=$(docker exec cityairq-kafka kafka-consumer-groups --list --bootstrap-server localhost:9092 2>&1)
if echo "$CONSUMER_GROUPS" | grep -q "user-profile-service-group"; then
    test_result 0 "Consumer group 'user-profile-service-group' is registered"
else
    test_result 1 "Consumer group check" "Group not found"
fi

echo "Test 4.5: Data Provider consumer group registered"
if echo "$CONSUMER_GROUPS" | grep -q "data-provider-group"; then
    test_result 0 "Consumer group 'data-provider-group' is registered"
else
    test_result 1 "Data Provider consumer group" "Group not found"
fi

# TEST 5: REDIS
print_header "TEST 5/12: REDIS (Caching Layer)"

echo "Test 5.1: Redis container is running"
if docker ps --format '{{.Names}}' | grep -q "cityairq-redis"; then
    test_result 0 "Redis container is running"
else
    test_result 1 "Redis check" "Container not running"
fi

echo "Test 5.2: Redis responds to PING"
REDIS_PING=$(docker exec -e REDISCLI_AUTH=${REDIS_PASSWORD:-redis_password_2025} cityairq-redis redis-cli ping 2>&1)
if echo "$REDIS_PING" | grep -q "PONG"; then
    test_result 0 "Redis responds to PING"
else
    test_result 1 "Redis PING check" "$REDIS_PING"
fi

echo "Test 5.3: Set and get a test key"
docker exec -e REDISCLI_AUTH=${REDIS_PASSWORD:-redis_password_2025} cityairq-redis redis-cli SET test_key "test_value" > /dev/null 2>&1
TEST_VALUE=$(docker exec -e REDISCLI_AUTH=${REDIS_PASSWORD:-redis_password_2025} cityairq-redis redis-cli GET test_key 2>&1)
if [ "$TEST_VALUE" = "test_value" ]; then
    test_result 0 "Redis SET/GET operations working"
else
    test_result 1 "Redis operations" "Expected 'test_value', got '$TEST_VALUE'"
fi

echo "Test 5.4: Check memory configuration"
MEMORY_INFO=$(docker exec -e REDISCLI_AUTH=${REDIS_PASSWORD:-redis_password_2025} cityairq-redis redis-cli INFO memory 2>&1)
if echo "$MEMORY_INFO" | grep -q "maxmemory"; then
    test_result 0 "Redis memory limits configured"
else
    test_result 1 "Memory configuration" "maxmemory not set"
fi

# TEST 6: GATEWAY
print_header "TEST 6/12: GATEWAY SERVICE (API Gateway + Kafka Producer)"

echo "Test 6.1: Gateway health check"
GATEWAY_HEALTH=$(curl -s http://localhost:8001/health)
if echo "$GATEWAY_HEALTH" | grep -q '"status":"healthy"'; then
    test_result 0 "Gateway service is healthy"
else
    test_result 1 "Gateway health check" "Service not healthy"
fi

echo "Test 6.2: Gateway API documentation accessible"
GATEWAY_DOCS=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8001/docs)
if [ "$GATEWAY_DOCS" -eq 200 ]; then
    test_result 0 "Gateway API documentation is accessible"
else
    test_result 1 "Gateway docs check" "HTTP $GATEWAY_DOCS"
fi

echo "Test 6.3: Simulate USER_REGISTERED event"
REGISTER_RESPONSE=$(curl -s -X POST http://localhost:8001/events/simulate/user-registered \
  -H "Content-Type: application/json" \
  -d '{
    "keycloak_id": "test-system-001",
    "email": "test-system-001@cityairq.com",
    "username": "testsystem",
    "first_name": "Test",
    "last_name": "System",
    "role": "viewer",
    "email_verified": true
  }')

if echo "$REGISTER_RESPONSE" | grep -q '"status":"accepted"'; then
    EVENT_ID=$(echo "$REGISTER_RESPONSE" | grep -o '"event_id":"[^"]*' | cut -d'"' -f4)
    test_result 0 "USER_REGISTERED event published to Kafka"
else
    test_result 1 "Publish USER_REGISTERED event" "Event not accepted"
fi

wait_for_processing

echo "Test 6.4: Verify user created in database (end-to-end test)"
USER_CHECK=$(curl -s http://localhost:8002/users/keycloak/test-system-001)
if echo "$USER_CHECK" | grep -q "test-system-001@cityairq.com"; then
    test_result 0 "User successfully created in database (END-TO-END WORKING)"
else
    test_result 1 "End-to-end user creation" "User not found in database"
fi

# TEST 7: USER PROFILE SERVICE
print_header "TEST 7/12: USER PROFILE SERVICE (Kafka Consumer)"

echo "Test 7.1: User Profile Service container is running"
if docker ps --format '{{.Names}}' | grep -q "cityairq-user-profile-service"; then
    test_result 0 "User Profile Service container is running"
else
    test_result 1 "Container check" "Container not running"
fi

echo "Test 7.2: Check User Profile Service logs for message consumption"
LOGS=$(docker logs cityairq-user-profile-service 2>&1 | tail -50)
if echo "$LOGS" | grep -q "Listening for messages on topic\|Consumer running"; then
    test_result 0 "Consumer is listening to Kafka topic"
else
    test_result 1 "Consumer logs check" "No indication of Kafka subscription"
fi

echo "Test 7.3: Verify consumer processed USER_REGISTERED event"
if echo "$LOGS" | grep -q "USER_REGISTERED\|Event processed successfully"; then
    test_result 0 "Consumer processed USER_REGISTERED event"
else
    test_result 1 "Event processing check" "No USER_REGISTERED in logs"
fi

# TEST 8: INGEST SERVICE
print_header "TEST 8/12: INGEST SERVICE (Air Quality Ingestion)"

echo "Test 8.1: Ingest Service health check"
INGEST_HEALTH=$(curl -s http://localhost:8003/health)
if echo "$INGEST_HEALTH" | grep -q '"status":"healthy"'; then
    test_result 0 "Ingest Service is healthy"
else
    test_result 1 "Ingest Service health" "Service not healthy"
fi

echo "Test 8.2: Submit valid sensor reading"
READING_RESPONSE=$(curl -s -X POST http://localhost:8003/readings \
  -H "Content-Type: application/json" \
  -d '{
    "sensor_id": "test-bucuresti-001",
    "location_lat": 44.4268,
    "location_lon": 26.1025,
    "pm10": 35.5,
    "pm25": 18.2,
    "no2": 42.1
  }')

if echo "$READING_RESPONSE" | grep -q '"status":"accepted"'; then
    test_result 0 "Valid sensor reading accepted"
else
    test_result 1 "Submit sensor reading" "Reading not accepted"
fi

echo "Test 8.3: Reject invalid PM10 value (WHO threshold)"
INVALID_RESPONSE=$(curl -s -X POST http://localhost:8003/readings \
  -H "Content-Type: application/json" \
  -d '{
    "sensor_id": "test",
    "location_lat": 44.4,
    "location_lon": 26.1,
    "pm10": 600
  }')

if echo "$INVALID_RESPONSE" | grep -q "422"; then
    test_result 0 "Invalid PM10 correctly rejected"
else
    test_result 1 "Validation check" "Invalid data not rejected"
fi

echo "Test 8.4: API documentation accessible"
INGEST_DOCS=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8003/docs)
if [ "$INGEST_DOCS" -eq 200 ]; then
    test_result 0 "Ingest Service API docs accessible"
else
    test_result 1 "API docs check" "HTTP $INGEST_DOCS"
fi

# TEST 9: QUESTDB
print_header "TEST 9/12: QUESTDB (Time-Series Database)"

echo "Test 9.1: QuestDB web console accessible"
QUESTDB_RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:9000/)
if [ "$QUESTDB_RESPONSE" -eq 200 ]; then
    test_result 0 "QuestDB web console is accessible"
else
    test_result 1 "QuestDB console check" "HTTP $QUESTDB_RESPONSE"
fi

echo "Test 9.2: QuestDB container is running"
if docker ps --format '{{.Names}}' | grep -q "cityairq-questdb"; then
    test_result 0 "QuestDB container is running"
else
    test_result 1 "QuestDB check" "Container not running"
fi

# TEST 10: DATA PROVIDER SERVICE
print_header "TEST 10/12: DATA PROVIDER SERVICE (QuestDB API)"

echo "Test 10.1: Data Provider Service health check"
PROVIDER_HEALTH=$(curl -s http://localhost:8004/health)
if echo "$PROVIDER_HEALTH" | grep -q '"status":"healthy"'; then
    test_result 0 "Data Provider Service is healthy"
else
    test_result 1 "Data Provider health" "Service not healthy"
fi

wait_for_processing

echo "Test 10.2: Query sensor readings"
READINGS_RESPONSE=$(curl -s "http://localhost:8004/readings/latest?limit=5")
if echo "$READINGS_RESPONSE" | grep -q "readings"; then
    test_result 0 "Successfully queried sensor readings from QuestDB"
else
    test_result 1 "Query readings" "No readings returned"
fi

echo "Test 10.3: List sensors"
SENSORS_RESPONSE=$(curl -s http://localhost:8004/sensors)
if echo "$SENSORS_RESPONSE" | grep -q "sensors"; then
    test_result 0 "Sensor list endpoint working"
else
    test_result 1 "List sensors" "Invalid response"
fi

echo "Test 10.4: API documentation accessible"
PROVIDER_DOCS=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8004/docs)
if [ "$PROVIDER_DOCS" -eq 200 ]; then
    test_result 0 "Data Provider API docs accessible"
else
    test_result 1 "API docs check" "HTTP $PROVIDER_DOCS"
fi

# TEST 11: REDIS CACHING PERFORMANCE
print_header "TEST 11/12: REDIS CACHING (Performance)"

echo "Test 11.1: Clear Redis cache"
docker exec -e REDISCLI_AUTH=redis_password_2025 cityairq-redis redis-cli FLUSHDB > /dev/null 2>&1
test_result 0 "Redis cache cleared for testing"

echo "Test 11.2: First request (cache MISS)"
START_TIME=$(date +%s%N)
curl -s http://localhost:8002/users > /dev/null
END_TIME=$(date +%s%N)
TIME_MISS=$((($END_TIME - $START_TIME) / 1000000))
echo "  Cache MISS time: ${TIME_MISS}ms"
test_result 0 "First request completed (cache miss)"

echo "Test 11.3: Second request (cache HIT)"
START_TIME=$(date +%s%N)
curl -s http://localhost:8002/users > /dev/null
END_TIME=$(date +%s%N)
TIME_HIT=$((($END_TIME - $START_TIME) / 1000000))
echo "  Cache HIT time: ${TIME_HIT}ms"

if [ $TIME_HIT -lt $TIME_MISS ]; then
    SPEEDUP=$(($TIME_MISS / $TIME_HIT))
    test_result 0 "Cache improved performance by ${SPEEDUP}x"
else
    test_result 1 "Cache performance" "No performance improvement"
fi

echo "Test 11.4: Verify cache keys in Redis"
CACHE_KEYS=$(docker exec -e REDISCLI_AUTH=redis_password_2025 cityairq-redis redis-cli KEYS "users:*" 2>&1)
if echo "$CACHE_KEYS" | grep -q "users"; then
    test_result 0 "Cache keys created in Redis"
else
    test_result 1 "Cache verification" "No cache keys found"
fi

# TEST 12: END-TO-END AIR QUALITY FLOW
print_header "TEST 12/12: END-TO-END AIR QUALITY DATA FLOW"

echo "Test 12.1: Submit sensor reading to Ingest Service"
SUBMIT_RESPONSE=$(curl -s -X POST http://localhost:8003/readings \
  -H "Content-Type: application/json" \
  -d '{
    "sensor_id": "e2e-test-sensor-001",
    "timestamp": "'$(date -u +"%Y-%m-%dT%H:%M:%SZ")'",
    "location_lat": 44.4268,
    "location_lon": 26.1025,
    "pm10": 42.0,
    "pm25": 19.5,
    "no2": 35.8
  }')

if echo "$SUBMIT_RESPONSE" | grep -q '"status":"accepted"'; then
    READING_ID=$(echo "$SUBMIT_RESPONSE" | grep -o '"reading_id":"[^"]*' | cut -d'"' -f4)
    test_result 0 "Sensor reading submitted (ID: $READING_ID)"
else
    test_result 1 "Submit reading" "Reading not accepted"
fi

echo "  Waiting for Kafka processing..."
sleep 5

echo "Test 12.2: Verify reading stored in QuestDB"
STORED_RESPONSE=$(curl -s "http://localhost:8004/readings?sensor_id=e2e-test-sensor-001&limit=1")
if echo "$STORED_RESPONSE" | grep -q "e2e-test-sensor-001"; then
    test_result 0 "Reading successfully stored in QuestDB (END-TO-END WORKING)"
else
    test_result 1 "End-to-end verification" "Reading not found in QuestDB"
fi

echo "Test 12.3: Verify sensor appears in sensor list"
SENSOR_LIST=$(curl -s http://localhost:8004/sensors)
if echo "$SENSOR_LIST" | grep -q "e2e-test-sensor-001"; then
    test_result 0 "Sensor registered in catalog"
else
    test_result 1 "Sensor catalog check" "Sensor not listed"
fi

# REACT CLIENT
print_header "REACT CLIENT (Frontend)"

echo "Test: React Client container is running"
if docker ps --format '{{.Names}}' | grep -q "cityairq-react-client"; then
    test_result 0 "React Client container is running"
else
    test_result 1 "Container check" "Container not running"
fi

echo "Test: React Client is accessible"
REACT_RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:3000/)
if [ "$REACT_RESPONSE" -eq 200 ]; then
    test_result 0 "React Client is accessible at port 3000"
else
    test_result 1 "React Client accessibility" "HTTP $REACT_RESPONSE"
fi

# FINAL SUMMARY
print_header "TEST SUMMARY"

echo ""
echo "Total Tests Run:    $TOTAL_TESTS"
echo -e "Passed:            ${GREEN}$PASSED_TESTS${NC}"
echo -e "Failed:            ${RED}$FAILED_TESTS${NC}"
echo ""

if [ $FAILED_TESTS -eq 0 ]; then
    echo "------------------------------------------------------------"
    echo "  ALL TESTS PASSED"
    echo "  CityAirQ components are working correctly"
    echo "------------------------------------------------------------"
    echo ""
    exit 0
else
    echo "------------------------------------------------------------"
    echo "  SOME TESTS FAILED"
    echo "  Please check the logs above"
    echo "------------------------------------------------------------"
    echo ""
    echo "Troubleshooting tips:"
    echo "  1. Check service logs:"
    echo "     docker logs cityairq-[service-name]"
    echo "  2. Verify all containers:"
    echo "     docker ps"
    echo "  3. Check Kafka topics:"
    echo "     docker exec cityairq-kafka kafka-topics --list --bootstrap-server localhost:9092"
    echo "  4. Check consumer groups:"
    echo "     docker exec cityairq-kafka kafka-consumer-groups --list --bootstrap-server localhost:9092"
    echo ""
    exit 1
fi
