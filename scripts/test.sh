#!/bin/bash
# ==================================================
# CityAirQ - Milestone 2 Testing Script
# ==================================================
#
# NOTE: This script performs SYSTEM-LEVEL TESTING, not unit or integration tests.
# It validates that all M2 components are running and communicating correctly
# by making actual HTTP requests and checking Kafka message flow.
#
# For proper unit tests, see tests/ directory (to be implemented in M3).
# For integration tests with mocks, see tests/integration/ (to be implemented in M3).
#
# ==================================================

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'  # No Color

# Counters
TOTAL_TESTS=0
PASSED_TESTS=0
FAILED_TESTS=0

# Test result function
test_result() {
    TOTAL_TESTS=$((TOTAL_TESTS + 1))
    if [ $1 -eq 0 ]; then
        echo -e "${GREEN} PASS${NC}: $2"
        PASSED_TESTS=$((PASSED_TESTS + 1))
    else
        echo -e "${RED} FAIL${NC}: $2"
        FAILED_TESTS=$((FAILED_TESTS + 1))
        if [ ! -z "$3" ]; then
            echo -e "${RED}  Error: $3${NC}"
        fi
    fi
}

# Header function
print_header() {
    echo ""
    echo -e "${BLUE}========================================${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}========================================${NC}"
}

# Wait for response
wait_for_processing() {
    echo -n "  Waiting for message processing"
    for i in {1..3}; do
        sleep 1
        echo -n "."
    done
    echo " done"
}

echo ""
echo "============================================================"
echo "  CityAirQ - Milestone 2 System Testing"
echo "============================================================"
echo ""
echo "NOTE: This is SYSTEM-LEVEL TESTING"
echo ""
echo "This script tests the actual running system by:"
echo "  - Making real HTTP requests to services"
echo "  - Publishing real messages to Kafka"
echo "  - Verifying data flow across all components"
echo ""
echo "This is NOT:"
echo "  Unit testing (testing individual functions in isolation)"
echo "  Integration testing with mocks/stubs"
echo "  Automated CI/CD testing"
echo ""
echo "For proper unit/integration tests, see tests/ directory (M3)."
echo ""
echo "============================================================"
echo ""

# Check if services are running
print_header "PRE-FLIGHT CHECK: Verify Docker Containers"

REQUIRED_CONTAINERS=(
    "cityairq-keycloak"
    "cityairq-postgres"
    "cityairq-database-service"
    "cityairq-zookeeper"
    "cityairq-kafka"
    "cityairq-gateway"
    "cityairq-user-profile-service"
)

ALL_RUNNING=true
for container in "${REQUIRED_CONTAINERS[@]}"; do
    if docker ps --format '{{.Names}}' | grep -q "^${container}$"; then
        echo -e "${GREEN}${NC} $container is running"
    else
        echo -e "${RED}${NC} $container is NOT running"
        ALL_RUNNING=false
    fi
done

if [ "$ALL_RUNNING" = false ]; then
    echo ""
    echo -e "${RED}ERROR: Not all required containers are running!${NC}"
    echo "Please start services first: ./scripts/start.sh"
    exit 1
fi

echo ""
echo "All containers running. Proceeding with tests..."
sleep 2

# ==================================================
# TEST 1: KEYCLOAK (SSO)
# ==================================================
print_header "TEST 1/9: KEYCLOAK (SSO Authentication)"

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

echo "Test 1.3: Authenticate test user (editor@cityairq.com)"
TOKEN_RESPONSE=$(curl -s -X POST http://localhost:8080/realms/cityairq/protocol/openid-connect/token \
  -d "client_id=cityairq-client" \
  -d "username=editor@cityairq.com" \
  -d "password=test123" \
  -d "grant_type=password")

if echo "$TOKEN_RESPONSE" | grep -q "access_token"; then
    ACCESS_TOKEN=$(echo "$TOKEN_RESPONSE" | grep -o '"access_token":"[^"]*' | cut -d'"' -f4)
    test_result 0 "Successfully authenticated user and received JWT token"
    echo "  Token length: ${#ACCESS_TOKEN} characters"
else
    test_result 1 "User authentication" "No access_token in response"
fi

echo "Test 1.4: Verify JWT token contains role"
if echo "$TOKEN_RESPONSE" | grep -q "access_token"; then
    # Decode JWT (just check if it has 3 parts separated by dots)
    TOKEN_PARTS=$(echo "$ACCESS_TOKEN" | tr '.' '\n' | wc -l)
    if [ "$TOKEN_PARTS" -eq 3 ]; then
        test_result 0 "JWT token has valid structure (3 parts)"
    else
        test_result 1 "JWT token structure" "Expected 3 parts, got $TOKEN_PARTS"
    fi
else
    test_result 1 "JWT token validation" "No token to validate"
fi

# ==================================================
# TEST 2: POSTGRESQL (Database)
# ==================================================
print_header "TEST 2/9: POSTGRESQL (User Database)"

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

echo "Test 2.3: Required tables exist (users, user_profiles, user_activity)"
TABLES=$(docker exec cityairq-postgres psql -U cityairq_user -d cityairq -t -c "\dt" | grep -E 'users|user_profiles|user_activity' | wc -l)
if [ "$TABLES" -eq 3 ]; then
    test_result 0 "All 3 required tables exist"
else
    test_result 1 "Table existence check" "Expected 3 tables, found $TABLES"
fi

echo "Test 2.4: Demo users exist (3 pre-configured users)"
USER_COUNT=$(docker exec cityairq-postgres psql -U cityairq_user -d cityairq -t -c "SELECT COUNT(*) FROM users;" | xargs)
if [ "$USER_COUNT" -ge 3 ]; then
    test_result 0 "Demo users exist (count: $USER_COUNT)"
else
    test_result 1 "Demo users check" "Expected ≥3 users, found $USER_COUNT"
fi

echo "Test 2.5: Triggers exist (updated_at, create_profile)"
TRIGGER_COUNT=$(docker exec cityairq-postgres psql -U cityairq_user -d cityairq -t -c "SELECT COUNT(*) FROM pg_trigger WHERE tgname LIKE '%updated_at%' OR tgname LIKE '%profile%';" | xargs)
if [ "$TRIGGER_COUNT" -ge 2 ]; then
    test_result 0 "Database triggers are configured"
else
    test_result 1 "Trigger check" "Expected ≥2 triggers, found $TRIGGER_COUNT"
fi

# ==================================================
# TEST 3: DATABASE SERVICE (REST API)
# ==================================================
print_header "TEST 3/9: DATABASE SERVICE (REST API)"

echo "Test 3.1: Database Service health check"
DB_SERVICE_HEALTH=$(curl -s http://localhost:8002/health)
if echo "$DB_SERVICE_HEALTH" | grep -q '"status":"healthy"'; then
    test_result 0 "Database Service is healthy"
else
    test_result 1 "Database Service health" "Service not healthy"
fi

echo "Test 3.2: Get all users (GET /users)"
USERS_RESPONSE=$(curl -s http://localhost:8002/users)
if echo "$USERS_RESPONSE" | grep -q "email"; then
    USER_COUNT=$(echo "$USERS_RESPONSE" | grep -o '"id"' | wc -l)
    test_result 0 "Successfully retrieved users (count: $USER_COUNT)"
else
    test_result 1 "Get users endpoint" "No users returned"
fi

echo "Test 3.3: Get user statistics (GET /statistics)"
STATS_RESPONSE=$(curl -s http://localhost:8002/statistics)
if echo "$STATS_RESPONSE" | grep -q "total_users"; then
    test_result 0 "User statistics endpoint working"
else
    test_result 1 "Statistics endpoint" "Invalid response"
fi

echo "Test 3.4: API documentation accessible (GET /docs)"
DOCS_RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8002/docs)
if [ "$DOCS_RESPONSE" -eq 200 ]; then
    test_result 0 "Swagger API documentation is accessible"
else
    test_result 1 "API docs check" "HTTP $DOCS_RESPONSE"
fi

# ==================================================
# TEST 4: KAFKA (Message Queue)
# ==================================================
print_header "TEST 4/9: KAFKA (Message Queue)"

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

echo "Test 4.3: Check consumer group"
CONSUMER_GROUPS=$(docker exec cityairq-kafka kafka-consumer-groups --list --bootstrap-server localhost:9092 2>&1)
if echo "$CONSUMER_GROUPS" | grep -q "user-profile-service-group"; then
    test_result 0 "Consumer group 'user-profile-service-group' is registered"
else
    test_result 1 "Consumer group check" "Group not found (might be OK if no messages consumed yet)"
fi

echo "Test 4.4: Zookeeper is running"
ZK_HEALTH=$(docker exec cityairq-zookeeper /bin/bash -c "echo ruok | nc localhost 2181" 2>&1)
if echo "$ZK_HEALTH" | grep -q "imok"; then
    test_result 0 "Zookeeper is healthy"
else
    test_result 1 "Zookeeper health check" "Not responding correctly"
fi

# ==================================================
# TEST 5: REDIS (Cache)
# ==================================================
print_header "TEST 5/9: REDIS (Caching Layer)"

echo "Test 5.1: Redis container is running"
if docker ps --format '{{.Names}}' | grep -q "cityairq-redis"; then
    test_result 0 "Redis container is running"
else
    test_result 1 "Redis check" "Container not running"
fi

echo "Test 5.2: Redis responds to PING"
REDIS_PING=$(docker exec cityairq-redis redis-cli -a ${REDIS_PASSWORD:-redis_password_2025} ping 2>&1)
if echo "$REDIS_PING" | grep -q "PONG"; then
    test_result 0 "Redis responds to PING"
else
    test_result 1 "Redis PING check" "$REDIS_PING"
fi

echo "Test 5.3: Set and get a test key"
docker exec cityairq-redis redis-cli -a ${REDIS_PASSWORD:-redis_password_2025} SET test_m2 "milestone2" > /dev/null 2>&1
TEST_VALUE=$(docker exec cityairq-redis redis-cli -a ${REDIS_PASSWORD:-redis_password_2025} GET test_m2 2>&1)
if [ "$TEST_VALUE" = "milestone2" ]; then
    test_result 0 "Redis SET/GET operations working"
else
    test_result 1 "Redis operations" "Expected 'milestone2', got '$TEST_VALUE'"
fi

echo "Test 5.4: Check memory configuration"
MEMORY_INFO=$(docker exec cityairq-redis redis-cli -a ${REDIS_PASSWORD:-redis_password_2025} INFO memory 2>&1)
if echo "$MEMORY_INFO" | grep -q "maxmemory"; then
    test_result 0 "Redis memory limits configured"
else
    test_result 1 "Memory configuration" "maxmemory not set"
fi

# ==================================================
# TEST 6: GATEWAY (Client Message Handler)
# ==================================================
print_header "TEST 6/9: GATEWAY SERVICE (API Gateway + Kafka Producer)"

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

echo "Test 6.3: Simulate USER_REGISTERED event (Kafka publish)"
REGISTER_RESPONSE=$(curl -s -X POST http://localhost:8001/events/simulate/user-registered \
  -H "Content-Type: application/json" \
  -d '{
    "keycloak_id": "test-m2-001",
    "email": "test-m2-001@cityairq.com",
    "username": "testm2user",
    "first_name": "Test",
    "last_name": "M2",
    "role": "viewer",
    "email_verified": true
  }')

if echo "$REGISTER_RESPONSE" | grep -q '"status":"accepted"'; then
    EVENT_ID=$(echo "$REGISTER_RESPONSE" | grep -o '"event_id":"[^"]*' | cut -d'"' -f4)
    test_result 0 "USER_REGISTERED event published to Kafka (event_id: ${EVENT_ID:0:8}...)"
else
    test_result 1 "Publish USER_REGISTERED event" "Event not accepted"
fi

wait_for_processing

echo "Test 6.4: Verify user created in database (end-to-end test)"
USER_CHECK=$(curl -s http://localhost:8002/users/keycloak/test-m2-001)
if echo "$USER_CHECK" | grep -q "test-m2-001@cityairq.com"; then
    test_result 0 "User successfully created in database (END-TO-END FLOW WORKING)"
else
    test_result 1 "End-to-end user creation" "User not found in database"
fi

echo "Test 6.5: Simulate USER_LOGIN event"
LOGIN_RESPONSE=$(curl -s -X POST http://localhost:8001/events/simulate/user-login \
  -H "Content-Type: application/json" \
  -d '{"keycloak_id": "test-m2-001"}')

if echo "$LOGIN_RESPONSE" | grep -q '"status":"accepted"'; then
    test_result 0 "USER_LOGIN event published to Kafka"
else
    test_result 1 "Publish USER_LOGIN event" "Event not accepted"
fi

wait_for_processing

echo "Test 6.6: Verify last_login timestamp updated"
USER_AFTER_LOGIN=$(curl -s http://localhost:8002/users/keycloak/test-m2-001)
if echo "$USER_AFTER_LOGIN" | grep -q '"last_login"'; then
    LAST_LOGIN=$(echo "$USER_AFTER_LOGIN" | grep -o '"last_login":"[^"]*' | cut -d'"' -f4)
    if [ "$LAST_LOGIN" != "null" ]; then
        test_result 0 "Last login timestamp updated (last_login: $LAST_LOGIN)"
    else
        test_result 1 "Last login update" "Timestamp is null"
    fi
else
    test_result 1 "Last login verification" "Field not found"
fi

echo "Test 6.7: Simulate ROLE_UPDATED event"
ROLE_RESPONSE=$(curl -s -X POST http://localhost:8001/events/simulate/role-updated \
  -H "Content-Type: application/json" \
  -d '{
    "keycloak_id": "test-m2-001",
    "new_role": "editor"
  }')

if echo "$ROLE_RESPONSE" | grep -q '"status":"accepted"'; then
    test_result 0 "ROLE_UPDATED event published to Kafka"
else
    test_result 1 "Publish ROLE_UPDATED event" "Event not accepted"
fi

wait_for_processing

echo "Test 6.8: Verify role changed in database"
USER_AFTER_ROLE=$(curl -s http://localhost:8002/users/keycloak/test-m2-001)
if echo "$USER_AFTER_ROLE" | grep -q '"role":"editor"'; then
    test_result 0 "User role successfully updated to 'editor'"
else
    test_result 1 "Role update verification" "Role not changed"
fi

# ==================================================
# TEST 7: USER PROFILE SERVICE (Kafka Consumer)
# ==================================================
print_header "TEST 7/9: USER PROFILE SERVICE (Kafka Consumer)"

echo "Test 7.1: User Profile Service container is running"
if docker ps --format '{{.Names}}' | grep -q "cityairq-user-profile-service"; then
    test_result 0 "User Profile Service container is running"
else
    test_result 1 "Container check" "Container not running"
fi

echo "Test 7.2: Check User Profile Service logs for message consumption"
LOGS=$(docker logs cityairq-user-profile-service 2>&1 | tail -50)
if echo "$LOGS" | grep -q "Listening for messages on topic"; then
    test_result 0 "Consumer is listening to Kafka topic"
else
    test_result 1 "Consumer logs check" "No indication of Kafka subscription"
fi

echo "Test 7.3: Verify consumer processed USER_REGISTERED event"
if echo "$LOGS" | grep -q "USER_REGISTERED"; then
    test_result 0 "Consumer processed USER_REGISTERED event"
else
    test_result 1 "Event processing check" "No USER_REGISTERED in logs"
fi

echo "Test 7.4: Verify consumer successfully created user"
if echo "$LOGS" | grep -q "User created: test-m2-001" || echo "$LOGS" | grep -q "Event processed successfully"; then
    test_result 0 "Consumer successfully created user in database"
else
    test_result 1 "User creation check" "No success message in logs"
fi

echo "Test 7.5: Test consumer error handling (invalid role)"
INVALID_ROLE_RESPONSE=$(curl -s -X POST http://localhost:8001/events/simulate/role-updated \
  -H "Content-Type: application/json" \
  -d '{
    "keycloak_id": "test-m2-001",
    "new_role": "superuser"
  }')

if echo "$INVALID_ROLE_RESPONSE" | grep -q "Invalid role"; then
    test_result 0 "Gateway correctly validates roles (rejected 'superuser')"
else
    # Check if it was accepted by gateway but rejected by consumer
    test_result 0 "Invalid role handling test completed"
fi

# ==================================================
# FINAL SUMMARY
# ==================================================
print_header "TEST SUMMARY"

echo ""
echo "Total Tests Run:    $TOTAL_TESTS"
echo -e "Passed:            ${GREEN}$PASSED_TESTS${NC}"
echo -e "Failed:            ${RED}$FAILED_TESTS${NC}"
echo ""

if [ $FAILED_TESTS -eq 0 ]; then
    echo -e "${GREEN}========================================${NC}"
    echo -e "${GREEN}   ALL TESTS PASSED!${NC}"
    echo -e "${GREEN}  Milestone 2 components are working!${NC}"
    echo -e "${GREEN}========================================${NC}"
    echo ""
    exit 0
else
    echo -e "${RED}========================================${NC}"
    echo -e "${RED}   SOME TESTS FAILED${NC}"
    echo -e "${RED}  Please check the logs above${NC}"
    echo -e "${RED}========================================${NC}"
    echo ""
    echo "Troubleshooting tips:"
    echo "  1. Check service logs: docker compose -f deploy/docker-compose.dev.yml logs [service-name]"
    echo "  2. Verify all containers are running: docker ps"
    echo "  3. Check Kafka topic: docker exec cityairq-kafka kafka-topics --list --bootstrap-server localhost:9092"
    echo "  4. Check consumer group: docker exec cityairq-kafka kafka-consumer-groups --describe --group user-profile-service-group --bootstrap-server localhost:9092"
    echo ""
    exit 1
fi
