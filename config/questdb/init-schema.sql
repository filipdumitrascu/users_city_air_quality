-- QuestDB Schema for Air Quality Monitoring
-- Time-series optimized table for sensor readings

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

-- WHO Air Quality Guidelines (for reference):
-- PM10:  <= 50 µg/m^3 (24-hour mean)
-- PM2.5: <= 25 µg/m^3 (24-hour mean)
-- NO2:   <= 200 µg/m^3 (1-hour mean)
-- SO2:   <= 500 µg/m^3 (10-minute mean)
-- O3:    <= 100 µg/m^3 (8-hour mean)
