-- =============================================
-- SIBS Database Schema - Step 5: Mapping System Extensions
-- Created: December 2024
-- Purpose: AI-powered mapping recommendations and learning system
-- =============================================

-- Mapping Sessions Table (if not exists)
CREATE TABLE IF NOT EXISTS mapping_sessions (
    session_id INT PRIMARY KEY AUTO_INCREMENT,
    brand_id INT,
    session_name VARCHAR(255) NOT NULL,
    file_name VARCHAR(500),
    file_size BIGINT,
    total_rows INT,
    total_columns INT,
    started_by VARCHAR(100),
    status ENUM('uploaded', 'processing', 'mapped', 'completed', 'error') DEFAULT 'uploaded',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    FOREIGN KEY (brand_id) REFERENCES brands(brand_id),
    INDEX idx_brand (brand_id),
    INDEX idx_status (status),
    INDEX idx_created (created_at)
);

-- Mapping Recommendations Table
CREATE TABLE IF NOT EXISTS mapping_recommendations (
    recommendation_id INT PRIMARY KEY AUTO_INCREMENT,
    session_id INT NOT NULL,
    source_column VARCHAR(255) NOT NULL,
    source_column_index INT,
    suggested_sibs_field VARCHAR(10),
    confidence_score DECIMAL(3,2) DEFAULT 0.00,
    ai_model_version VARCHAR(50),
    recommendation_type ENUM('exact_match', 'fuzzy_match', 'ai_suggestion', 'pattern_based') DEFAULT 'ai_suggestion',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (session_id) REFERENCES mapping_sessions(session_id),
    FOREIGN KEY (suggested_sibs_field) REFERENCES sibs_fields_reference(field_id),
    INDEX idx_session (session_id),
    INDEX idx_confidence (confidence_score),
    INDEX idx_type (recommendation_type)
);

-- User Feedback Table
CREATE TABLE IF NOT EXISTS mapping_feedback (
    feedback_id INT PRIMARY KEY AUTO_INCREMENT,
    recommendation_id INT NOT NULL,
    user_action ENUM('approved', 'rejected', 'modified') NOT NULL,
    modified_sibs_field VARCHAR(10),
    feedback_notes TEXT,
    user_id VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (recommendation_id) REFERENCES mapping_recommendations(recommendation_id),
    FOREIGN KEY (modified_sibs_field) REFERENCES sibs_fields_reference(field_id),
    INDEX idx_recommendation (recommendation_id),
    INDEX idx_action (user_action)
);

-- AI Service Configuration Table
CREATE TABLE IF NOT EXISTS ai_service_config (
    service_id INT PRIMARY KEY AUTO_INCREMENT,
    service_name VARCHAR(100) NOT NULL,
    service_type ENUM('openai', 'bedrock', 'custom') DEFAULT 'openai',
    service_url VARCHAR(500),
    api_key_encrypted TEXT,
    model_name VARCHAR(100),
    is_active BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    INDEX idx_service_type (service_type),
    INDEX idx_active (is_active)
);

-- Brand-Specific Learning Patterns Table
CREATE TABLE IF NOT EXISTS brand_learning_patterns (
    pattern_id INT PRIMARY KEY AUTO_INCREMENT,
    brand_id INT NOT NULL,
    source_pattern VARCHAR(255) NOT NULL,
    target_sibs_field VARCHAR(10) NOT NULL,
    success_count INT DEFAULT 1,
    failure_count INT DEFAULT 0,
    last_used TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (brand_id) REFERENCES brands(brand_id),
    FOREIGN KEY (target_sibs_field) REFERENCES sibs_fields_reference(field_id),
    UNIQUE KEY unique_brand_pattern (brand_id, source_pattern),
    INDEX idx_brand (brand_id),
    INDEX idx_success (success_count)
);

-- Column Mapping History Table
CREATE TABLE IF NOT EXISTS column_mapping_history (
    history_id INT PRIMARY KEY AUTO_INCREMENT,
    session_id INT NOT NULL,
    source_column VARCHAR(255) NOT NULL,
    final_sibs_field VARCHAR(10),
    mapping_method ENUM('manual', 'ai_suggested', 'pattern_based') NOT NULL,
    confidence_score DECIMAL(3,2),
    processing_time_ms INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (session_id) REFERENCES mapping_sessions(session_id),
    FOREIGN KEY (final_sibs_field) REFERENCES sibs_fields_reference(field_id),
    INDEX idx_session (session_id),
    INDEX idx_method (mapping_method)
);

-- Insert default AI service configuration
INSERT INTO ai_service_config (service_name, service_type, service_url, model_name, is_active) 
VALUES ('OpenAI GPT-4', 'openai', 'https://api.openai.com/v1', 'gpt-4-turbo-preview', TRUE)
ON DUPLICATE KEY UPDATE is_active = TRUE;

-- Create indexes for performance
CREATE INDEX idx_mapping_sessions_brand_status ON mapping_sessions(brand_id, status);
CREATE INDEX idx_recommendations_session_confidence ON mapping_recommendations(session_id, confidence_score);
CREATE INDEX idx_feedback_recommendation_action ON mapping_feedback(recommendation_id, user_action);
CREATE INDEX idx_learning_brand_success ON brand_learning_patterns(brand_id, success_count);
