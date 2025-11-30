-- ============================================
-- CityAirQ Database Schema - Users Management
-- ============================================

-- Create database (executed automatically by PostgreSQL container)
-- CREATE DATABASE cityairq;

-- Connect to database
\c cityairq;

-- Enable UUID extension for generating unique IDs
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- ============================================
-- USERS TABLE
-- ============================================

CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    keycloak_id VARCHAR(255) UNIQUE NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    username VARCHAR(255),
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    role VARCHAR(50) NOT NULL DEFAULT 'viewer',
    active BOOLEAN DEFAULT TRUE,
    email_verified BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    last_login TIMESTAMP WITH TIME ZONE,
    
    CONSTRAINT valid_role CHECK (role IN ('viewer', 'editor', 'admin'))
);

-- ============================================
-- USER PROFILE METADATA TABLE
-- ============================================

CREATE TABLE IF NOT EXISTS user_profiles (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    alerts_enabled BOOLEAN DEFAULT TRUE,
    alert_threshold_pm10 INTEGER DEFAULT 50,
    alert_threshold_pm25 INTEGER DEFAULT 25,
    alert_threshold_no2 INTEGER DEFAULT 40,
    preferred_language VARCHAR(10) DEFAULT 'en',
    timezone VARCHAR(50) DEFAULT 'Europe/Bucharest',
    notification_email BOOLEAN DEFAULT TRUE,
    notification_push BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    UNIQUE(user_id)
);

-- ============================================
-- USER ACTIVITY LOG TABLE
-- ============================================

CREATE TABLE IF NOT EXISTS user_activity (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    activity_type VARCHAR(50) NOT NULL,
    activity_description TEXT,
    ip_address INET,
    user_agent TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT valid_activity_type CHECK (activity_type IN (
        'login', 'logout', 'register', 'role_change', 
        'profile_update', 'data_submission', 'data_query'
    ))
);

-- ============================================
-- INDEXES FOR PERFORMANCE
-- ============================================

-- Index on keycloak_id for fast JWT validation lookups
CREATE INDEX idx_users_keycloak_id ON users(keycloak_id);

-- Index on email for user searches
CREATE INDEX idx_users_email ON users(email);

-- Index on role for filtering users by role
CREATE INDEX idx_users_role ON users(role);

-- Index on active for filtering active users
CREATE INDEX idx_users_active ON users(active) WHERE active = TRUE;

-- Index on user_id in profiles for fast joins
CREATE INDEX idx_user_profiles_user_id ON user_profiles(user_id);

-- Index on user_id and created_at for activity logs
CREATE INDEX idx_user_activity_user_id_created_at ON user_activity(user_id, created_at DESC);

-- Index on activity_type for filtering
CREATE INDEX idx_user_activity_type ON user_activity(activity_type);

-- ============================================
-- TRIGGERS FOR AUTOMATIC TIMESTAMP UPDATES
-- ============================================

-- Function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger for users table
CREATE TRIGGER update_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Trigger for user_profiles table
CREATE TRIGGER update_user_profiles_updated_at
    BEFORE UPDATE ON user_profiles
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- ============================================
-- TRIGGER FOR AUTOMATIC PROFILE CREATION
-- ============================================

-- Function to create default user profile when user is created
CREATE OR REPLACE FUNCTION create_default_user_profile()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO user_profiles (user_id)
    VALUES (NEW.id);
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger to create profile automatically
CREATE TRIGGER create_user_profile_on_user_insert
    AFTER INSERT ON users
    FOR EACH ROW
    EXECUTE FUNCTION create_default_user_profile();

-- ============================================
-- DEMO DATA (FOR DEVELOPMENT/TESTING)
-- ============================================

-- Insert demo users (matching Keycloak users)
-- Note: keycloak_id should be replaced with actual IDs from Keycloak after first login

INSERT INTO users (keycloak_id, email, username, first_name, last_name, role, email_verified, active)
VALUES 
    ('keycloak-admin-id', 'admin@cityairq.com', 'admin', 'Admin', 'User', 'admin', TRUE, TRUE),
    ('keycloak-editor-id', 'editor@cityairq.com', 'editor', 'Editor', 'Cyclist', 'editor', TRUE, TRUE),
    ('keycloak-viewer-id', 'viewer@cityairq.com', 'viewer', 'Viewer', 'User', 'viewer', TRUE, TRUE)
ON CONFLICT (email) DO NOTHING;

-- Insert some demo activity logs
INSERT INTO user_activity (user_id, activity_type, activity_description)
SELECT 
    id,
    'register',
    'User registered through Keycloak'
FROM users
WHERE email IN ('admin@cityairq.com', 'editor@cityairq.com', 'viewer@cityairq.com')
ON CONFLICT DO NOTHING;

-- ============================================
-- VIEWS FOR CONVENIENT QUERIES
-- ============================================

-- View for user details with profile information
CREATE OR REPLACE VIEW user_details AS
SELECT 
    u.id,
    u.keycloak_id,
    u.email,
    u.username,
    u.first_name,
    u.last_name,
    u.role,
    u.active,
    u.email_verified,
    u.created_at,
    u.updated_at,
    u.last_login,
    up.alerts_enabled,
    up.alert_threshold_pm10,
    up.alert_threshold_pm25,
    up.alert_threshold_no2,
    up.preferred_language,
    up.timezone,
    up.notification_email,
    up.notification_push
FROM users u
LEFT JOIN user_profiles up ON u.id = up.user_id;

-- View for active users count by role
CREATE OR REPLACE VIEW active_users_by_role AS
SELECT 
    role,
    COUNT(*) as user_count
FROM users
WHERE active = TRUE
GROUP BY role;

-- ============================================
-- FUNCTIONS FOR COMMON OPERATIONS
-- ============================================

-- Function to get or create user from Keycloak data
CREATE OR REPLACE FUNCTION upsert_user_from_keycloak(
    p_keycloak_id VARCHAR,
    p_email VARCHAR,
    p_username VARCHAR DEFAULT NULL,
    p_first_name VARCHAR DEFAULT NULL,
    p_last_name VARCHAR DEFAULT NULL,
    p_role VARCHAR DEFAULT 'viewer',
    p_email_verified BOOLEAN DEFAULT FALSE
)
RETURNS UUID AS $$
DECLARE
    v_user_id UUID;
BEGIN
    INSERT INTO users (keycloak_id, email, username, first_name, last_name, role, email_verified)
    VALUES (p_keycloak_id, p_email, p_username, p_first_name, p_last_name, p_role, p_email_verified)
    ON CONFLICT (keycloak_id) DO UPDATE SET
        email = EXCLUDED.email,
        username = COALESCE(EXCLUDED.username, users.username),
        first_name = COALESCE(EXCLUDED.first_name, users.first_name),
        last_name = COALESCE(EXCLUDED.last_name, users.last_name),
        role = EXCLUDED.role,
        email_verified = EXCLUDED.email_verified,
        updated_at = CURRENT_TIMESTAMP
    RETURNING id INTO v_user_id;
    
    RETURN v_user_id;
END;
$$ LANGUAGE plpgsql;

-- Function to log user activity
CREATE OR REPLACE FUNCTION log_user_activity(
    p_user_id UUID,
    p_activity_type VARCHAR,
    p_description TEXT DEFAULT NULL,
    p_ip_address INET DEFAULT NULL,
    p_user_agent TEXT DEFAULT NULL
)
RETURNS UUID AS $$
DECLARE
    v_activity_id UUID;
BEGIN
    INSERT INTO user_activity (user_id, activity_type, activity_description, ip_address, user_agent)
    VALUES (p_user_id, p_activity_type, p_description, p_ip_address, p_user_agent)
    RETURNING id INTO v_activity_id;
    
    RETURN v_activity_id;
END;
$$ LANGUAGE plpgsql;

-- ============================================
-- GRANTS (for application user)
-- ============================================

-- Note: This will be executed when POSTGRES_USER connects
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO cityairq_user;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO cityairq_user;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO cityairq_user;

-- ============================================
-- COMPLETION MESSAGE
-- ============================================

DO $$
BEGIN
    RAISE NOTICE 'CityAirQ database schema initialized successfully!';
    RAISE NOTICE 'Users table: %', (SELECT COUNT(*) FROM users);
    RAISE NOTICE 'User profiles table: %', (SELECT COUNT(*) FROM user_profiles);
END $$;
