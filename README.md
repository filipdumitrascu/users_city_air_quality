# CityAirQ - Distributed Air Quality Monitoring System
## Table of Contents

1. [Project Description](#project-description)
2. [Context and Motivation](#context-and-motivation)
3. [System Architecture](#system-architecture)
4. [Data Flows](#data-flows)
5. [Docker Swarm Infrastructure](#docker-swarm-infrastructure)
6. [Monitoring and Observability](#monitoring-and-observability)
7. [Testing and Validation](#testing-and-validation)

---

## 1. Project Description

### 1.1 General Context

CityAirQ is a distributed real-time air quality monitoring system for Bucharest, built on a scalable microservices architecture. The project enables data collection from mobile sensors mounted on bicycles and provides users access to this information through a mobile application.

### 1.2 Monitored Pollutants

The system measures the concentration of the following atmospheric pollutants:

- **PM10** – Particulate matter with diameter ≤ 10 microns (threshold: 50 µg/m³)
- **PM2.5** – Fine particulate matter with diameter ≤ 2.5 microns (threshold: 25 µg/m³)
- **NO2** – Nitrogen dioxide (threshold: 40 µg/m³)
- **SO2** – Sulfur dioxide (threshold: 125 µg/m³)
- **O3** – Tropospheric ozone (threshold: 120 µg/m³)

In addition to pollutants, the system collects auxiliary meteorological data: temperature, humidity, atmospheric pressure.

### 1.3 User Types

The system supports three categories of users with differentiated permissions:

1. **VIEWER (Visitor)** – Simple user who can only view pollution maps and consult historical data. Cannot contribute measurements.

2. **EDITOR (Cyclist)** – User who owns a mobile sensor mounted on a bicycle. Has the right to send sensor data and view their own and public measurements. Since the project has an educational purpose and there are no real air quality sensors, the database will be populated with demonstration data.

3. **ADMIN** – Administrator with full access: user management, mass data export, system monitoring, alert configuration.

---

## 2. Context and Motivation

As web applications become increasingly complex and users demand high performance, distributed and concurrent systems become essential. They enable simultaneous processing of a large number of requests, ensure scalability and service continuity, as well as efficient resource management.

This project aims to familiarize the student with technologies specific to distributed systems: microservices, containers, centralized authentication, and virtual networks between services.

Developing a high-performance web platform will allow practical application of concepts presented in courses and laboratories, offering experience in designing, integrating, and testing robust and scalable solutions.

---

## 3. System Architecture

### 3.1 High-Level Component Diagram

![alt text](<docs/SCD Design.png>)

The system architecture is structured into five distinct levels:

1. **Client Level** – Mobile applications (iOS/Android)

2. **Security Level** – Keycloak SSO for role-based authentication and authorization

3. **Gateway Level** – Client-Message-Handler (entry point, JWT token validation)

4. **Microservices Level** – Dedicated services: Ingest, Data-Provider, User-Profile, Alerts

5. **Storage Level** – QuestDB (time-series), PostgreSQL (users), Redis (cache), Pub/Sub (queue)

6. **Monitoring Level** – Prometheus (metric collection), Grafana (visualization)

### 3.2 Communication Protocols

- **Client ↔ Keycloak**: HTTPS (OAuth 2.0 / OpenID Connect)
- **Client ↔ Gateway**: HTTPS (REST API - POST/GET)
- **Gateway → Keycloak**: HTTPS (JWT validation)
- **Gateway ↔ Pub/Sub**: Publish/Subscribe (asynchronous messages)
- **Microservices ↔ Pub/Sub**: Subscriber pattern (pull messages)
- **Microservices ↔ Database-Service**: HTTP REST (private endpoints)
- **Database-Service ↔ Databases**: SQL over HTTPS (QuestDB), PostgreSQL wire protocol, Redis RESP
- **Microservices → Prometheus**: HTTP GET /metrics (passive scraping)
- **Grafana ↔ Prometheus**: HTTP (PromQL queries)

---

## 4. Data Flows

### 4.1 Flow 0: Initialization

In the initialization phase, the following actions occur simultaneously:

1. **Connection to Google Pub/Sub Service**
   - Services involved in the message queue system (Client Message Handler, Ingest Service, Data Provider Service, User Profile Service, Alerts Service) connect to the Google Pub(lish)/Sub(scribe) service.

2. **Subscription to Topics**
   - Each service subscribes to corresponding topics and starts listening continuously in separate threads for received tasks.

3. **Connection Pool Initialization**
   - Database Service initializes a pool with database connection sessions:
     - QuestDB: 20 permanent connections
     - PostgreSQL: 10 permanent connections
     - Redis: 5 permanent connections

4. **Connection to Keycloak**
   - Client Message Handler establishes connection with Keycloak for JWT token validation and receives webhooks for user events (USER_REGISTERED, ROLE_UPDATED).

### 4.2 Flow 1: Ingestion - Data Collection from Users

This flow describes how data from EDITOR role users reaches the time-series database.

**Ingestion flow stages:**

1. **Packet Arrival at Client Message Handler**
   - Packet from client (EDITOR role user) arrives at Client Message Handler service through dedicated HTTP endpoint for ingestion.

2. **Authorization Process**
   - Packet goes through authorization process including JWT token validation with Keycloak and role extraction.

3. **Publication in Message Queue**
   - If packet is authorized, it is published in the message queue on the ingest topic. Client Message Handler returns 202 Accepted (asynchronous processing).

4. **Reception by Ingest Service**
   - Due to continuous listening, Ingest Service immediately receives the packet and prepares data for database ingestion.

5. **Forward to Database Service**
   - Using the private endpoint exposed by Database Service, packet is transmitted to this service through internal HTTP POST.

6. **Query Construction**
   - Database Service constructs the query needed for data ingestion.

7. **Query Execution in QuestDB**
   - Database Service connects to QuestDB using one of the connection pool sessions and executes the query.

### 4.3 Flow 2: Retrieval - Data Query by Users

Similar to the ingestion flow, the retrieval flow has the following stages:

1. **Packet Arrival at Client Message Handler**
2. **Authorization Process**
3. **Publication in Message Queue** (fetch topic)
4. **Reception by Data Provider Service**
   - Validates parameters and checks Redis cache
   - Cache HIT → returns result immediately
   - Cache MISS → continues processing
5. **Forward to Database Service**
6. **Query Construction** (includes geospatial filtering and time-based aggregations)
7. **Query Execution in QuestDB**
8. **Forward Result to Data Provider Service**
9. **Encapsulation in Response Packet**
   - Calculates statistics (avg_pm10_1h, avg_pm10_6h, avg_pm10_24h)
   - Determines air quality status: GOOD/MODERATE/UNHEALTHY/DANGEROUS
   - Stores in Redis cache (TTL: 5 minutes)
10. **Reception and Transmission to Client**

### 4.4 Flow 3: Authentication and Authorization

**Authentication steps:**

1. **User Initiates Login**
   - Mobile application redirects user to Keycloak.

2. **Authentication through Keycloak SSO**
   - Keycloak displays login page with email and password.

3. **Generate and Return JWT Token**
   - After successful authentication, Keycloak generates a signed JWT token with RS256 algorithm.

4. **Role Verification at Each Request**
   - Client Message Handler verifies JWT token for each received request and applies authorization policies.

### 4.5 Flow 4: Automatic Alert System

**Alert system stages:**

1. **Trigger: New Data in System**
   - Alerts Service functions as subscriber to ingest topic, receiving each new measurement entering the system in real-time.

2. **WHO Threshold Evaluation**
   - For each received measurement, service checks World Health Organization thresholds.

3. **Alert Storage in PostgreSQL**
   - Alerts Service sends alert to Database Service for registration.

4. **Prometheus Metrics Exposure**
   - Service increments counters for monitoring.

5. **Rate Limiting and Anti-Duplication**
   - To avoid duplicate alerts, Alerts Service checks Redis cache.
   - Rule: max 1 alert per zone (5km radius) per hour for same pollutant.

6. **User Access to Alerts**
   - In mobile application via GET /alerts endpoint
   - Grafana Dashboard for real-time graphical visualization
   - Complete history via PostgreSQL query

### 4.6 Flow 5: User Profile Management

**Keycloak ↔ PostgreSQL Synchronization through Message Queue:**

1. **Create New User**
   - When new user registers in system, Keycloak emits webhook to Client Message Handler
   - Gateway publishes event in Pub/Sub on topic: user_events_topic
   - User Profile Service receives event and sends request to Database Service
   - Database Service creates record in PostgreSQL with default role: viewer

2. **Role Update**
   - When administrator modifies user role, Keycloak emits webhook to Gateway
   - User Profile Service receives event and sends update to Database Service
   - Database Service updates PostgreSQL and User Profile invalidates Redis cache

3. **Permissions Cache in Redis**
   - For optimal performance, permissions are cached with TTL: 15 minutes
   - Automatic invalidation at each Keycloak event of type ROLE_UPDATED

4. **Periodic Synchronization**
   - A cron job runs daily in User Profile Service to ensure consistency
   - Compares users from Keycloak with those in PostgreSQL
   - Identifies discrepancies and marks inactive users

---

## 5. Docker Swarm Infrastructure

### 5.1 Deployment with Docker Stack

The system is deployed using Docker Swarm for orchestration and automatic scaling.

**Swarm Cluster Configuration:**
- 3 Manager Nodes – Coordinate deployment and maintain desired state
- 5 Worker Nodes – Execute service containers
- Internal Load Balancer – Distributes traffic to replicas (round-robin)

### 5.2 Replicated Services

The following services run with replication for high availability:

1. **Client-Message-Handler**
   - Replicas: 5 instances
   - Reason: Entry point, receives all HTTP traffic
   - Resources: 512MB RAM, 0.5 CPU per instance

2. **Data-Provider-Service**
   - Replicas: 3 instances
   - Reason: Complex queries to QuestDB, risk of bottleneck
   - Resources: 1GB RAM, 1 CPU per instance

3. **User-Profile-Service**
   - Replicas: 3 instances
   - Reason: Accessed at each authentication (permissions verification)
   - Resources: 256MB RAM, 0.25 CPU per instance

4. **Alerts-Service**
   - Replicas: 3 instances
   - Reason: Continuous processing of data stream for threshold detection
   - Resources: 512MB RAM, 0.5 CPU per instance

**Single-Instance Services:**
- Ingest-Service (1 instance) – sequential processing for consistency
- Database-Service (1 instance) – centralized connection pooling
- Keycloak (1 instance) – stateful, requires persistent sessions
- QuestDB (1 master instance + 1 read replica) – asynchronous replication
- PostgreSQL (1 master instance + 1 standby) – synchronous replication
- Prometheus (1 instance) – centralized metric collection
- Grafana (1 instance) – visualization dashboards

### 5.3 Isolated Docker Networks

The system uses 3 Docker networks for segmentation:

1. **frontend-network (overlay)**
   - Connects: Client-Message-Handler ↔ Keycloak
   - Exposed: Port 443 (HTTPS)

2. **backend-network (overlay)**
   - Connects: All microservices ↔ Pub/Sub ↔ Database-Service
   - NOT accessible from outside
   - Internal DNS: http://data-provider-service:8080

3. **database-network (overlay)**
   - Connects: Database-Service ↔ QuestDB ↔ PostgreSQL ↔ Redis
   - Completely isolated, only Database-Service can access databases

---

## 6. Monitoring and Observability

### 6.1 Prometheus + Grafana Stack

The system uses Prometheus for metric collection and Grafana for visualization.

**Metrics Collected by Prometheus:**

1. **Service Metrics**
   - Request rate: requests/second per endpoint
   - Latency: p50, p95, p99 (milliseconds)
   - Error rate: percentage of failed requests (4xx, 5xx)
   - Pub/Sub Throughput: messages processed/second

2. **Infrastructure Metrics**
   - CPU usage per container (core-seconds)
   - Memory usage: RSS, heap size (MB)
   - Network I/O: bytes in/out per service
   - Disk I/O: read/write operations on QuestDB

3. **Business Metrics**
   - Ingestion rate: measurements/hour per zone
   - Active users: unique requests in last 5 minutes
   - Alerts sent: alerts/hour per severity
   - Cache hit rate: percentage of queries served from Redis

### 6.2 Prometheus Alerts

The following alerting rules are configured:
- **HighErrorRate**: If error rate > 5% for 5 minutes
- **ServiceDown**: If service doesn't respond to health check for 3 minutes
- **HighLatency**: If p95 latency > 2 seconds
- **DiskAlmostFull**: If QuestDB disk usage > 85%
- **LowIngestionRate**: If no new data entered for 30 minutes

### 6.3 Grafana Dashboards

Grafana queries Prometheus using PromQL queries and displays the following dashboards:

1. **Overview Dashboard**
   - Total request rate (timeline)
   - Error rate per service (heatmap)
   - Active users (gauge)
   - System metrics: CPU, RAM, disk

2. **Ingestion Dashboard**
   - Measurements/hour per zone (bar chart)
   - Ingestion pipeline latency (line chart)
   - Pub/Sub Queue depth (gauge)
   - Top 10 zones with most data

3. **User Activity Dashboard**
   - Requests per user type (viewer/editor/admin)
   - Popular top queries
   - Authentications/hour
   - Alerts sent (real-time graph)

---

## 7. Testing and Validation

### 7.1 Unit Tests

Each microservice includes test suites:

- **User-Profile-Service**: 45 tests
  - Test Keycloak event processing (USER_REGISTERED, ROLE_UPDATED)
  - Test cache invalidation on role update
  - Test permissions check for each endpoint

- **Alerts-Service**: 32 tests
  - Test PM10 > 50 threshold detection
  - Test rate limiting (max 1 alert/hour)
  - Test alert storage in PostgreSQL via Database-Service

- **Data-Provider-Service**: 28 tests
  - Test query builder for different filters
  - Test data aggregation (average over 1h, 6h, 24h)
  - Test Redis cache hit/miss

**Coverage**: Target 80% code coverage for each service.

### 7.2 Integration Tests

End-to-end tests for complete flows:

1. **Test Ingestion Flow**
   - Simulates POST /ingest with valid data
   - Verifies data appears in QuestDB in <5 seconds
   - Validates alerts trigger correctly when thresholds are exceeded

2. **Test Retrieval Flow**
   - Authenticate user with viewer role
   - Query data within 5km radius
   - Verify response contains correct data and is <500ms

3. **Test Authorization**
   - Viewer tries POST /ingest → expect 403 Forbidden
   - Editor tries DELETE /users → expect 403 Forbidden
   - Admin can do anything → expect 200 OK

4. **Test User Management Flow**
   - Create new user in Keycloak → verify appearance in PostgreSQL
   - Update role in Keycloak → verify PostgreSQL update and Redis cache invalidation
   - Delete user in Keycloak → verify marked inactive in PostgreSQL
