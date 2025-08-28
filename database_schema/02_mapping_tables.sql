-- =============================================
-- SIBS Database Schema - Step 2: Customer Mapping Tables
-- Created: August 27, 2025
-- Purpose: Brand management and column mapping with training data
-- =============================================

-- Brand/Customer Registry
CREATE TABLE brands (
    brand_id INT AUTO_INCREMENT PRIMARY KEY,
    brand_code VARCHAR(20) UNIQUE NOT NULL,
    brand_name VARCHAR(100) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    INDEX idx_brand_code (brand_code),
    INDEX idx_active (is_active)
);

-- Column Mapping Configurations
CREATE TABLE column_mappings (
    mapping_id INT AUTO_INCREMENT PRIMARY KEY,
    brand_id INT NOT NULL,
    source_column_name VARCHAR(255) NOT NULL,
    sibs_field_id VARCHAR(10) NOT NULL,
    confidence_score DECIMAL(3,2) DEFAULT 0.00 CHECK (confidence_score >= 0.00 AND confidence_score <= 1.00),
    mapping_type ENUM('automatic', 'manual', 'ai_suggested', 'user_confirmed') NOT NULL,
    is_confirmed BOOLEAN DEFAULT FALSE,
    confirmed_by VARCHAR(50) DEFAULT NULL,
    confirmed_at TIMESTAMP NULL,
    data_transformation_rule TEXT DEFAULT NULL,
    validation_pattern VARCHAR(500) DEFAULT NULL,
    notes TEXT DEFAULT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    FOREIGN KEY (brand_id) REFERENCES brands(brand_id) ON DELETE CASCADE,
    FOREIGN KEY (sibs_field_id) REFERENCES sibs_fields_reference(field_id) ON DELETE RESTRICT,
    
    UNIQUE KEY unique_brand_column (brand_id, source_column_name),
    INDEX idx_brand_field (brand_id, sibs_field_id),
    INDEX idx_confidence (confidence_score),
    INDEX idx_mapping_type (mapping_type),
    INDEX idx_confirmed (is_confirmed)
);

-- Training Data for ML/AI Mapping Improvements
CREATE TABLE mapping_training_data (
    training_id INT AUTO_INCREMENT PRIMARY KEY,
    brand_id INT NOT NULL,
    source_column_name VARCHAR(255) NOT NULL,
    sibs_field_id VARCHAR(10) NOT NULL,
    sample_data_values TEXT DEFAULT NULL,
    user_feedback ENUM('correct', 'incorrect', 'partial') NOT NULL,
    feedback_notes TEXT DEFAULT NULL,
    context_metadata JSON DEFAULT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (brand_id) REFERENCES brands(brand_id) ON DELETE CASCADE,
    FOREIGN KEY (sibs_field_id) REFERENCES sibs_fields_reference(field_id) ON DELETE RESTRICT,
    
    INDEX idx_brand_training (brand_id),
    INDEX idx_feedback (user_feedback),
    INDEX idx_created (created_at)
);

-- Mapping Sessions for Audit Trail
CREATE TABLE mapping_sessions (
    session_id INT AUTO_INCREMENT PRIMARY KEY,
    brand_id INT NOT NULL,
    session_name VARCHAR(100) NOT NULL,
    file_name VARCHAR(255) DEFAULT NULL,
    total_columns INT DEFAULT 0,
    mapped_columns INT DEFAULT 0,
    confirmed_mappings INT DEFAULT 0,
    session_status ENUM('in_progress', 'completed', 'cancelled', 'needs_review') DEFAULT 'in_progress',
    started_by VARCHAR(50) NOT NULL,
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP NULL,
    session_notes TEXT DEFAULT NULL,
    
    FOREIGN KEY (brand_id) REFERENCES brands(brand_id) ON DELETE CASCADE,
    
    INDEX idx_brand_session (brand_id),
    INDEX idx_status (session_status),
    INDEX idx_started (started_at)
);

-- Column Analysis Cache for Performance
CREATE TABLE column_analysis_cache (
    cache_id INT AUTO_INCREMENT PRIMARY KEY,
    brand_id INT NOT NULL,
    source_column_name VARCHAR(255) NOT NULL,
    data_type_detected ENUM('VARCHAR', 'TEXT', 'DECIMAL', 'INTEGER', 'DATE', 'DATETIME', 'BOOLEAN') DEFAULT NULL,
    sample_values JSON DEFAULT NULL,
    null_percentage DECIMAL(5,2) DEFAULT NULL,
    unique_value_count INT DEFAULT NULL,
    pattern_analysis JSON DEFAULT NULL,
    suggested_sibs_fields JSON DEFAULT NULL,
    last_analyzed TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    FOREIGN KEY (brand_id) REFERENCES brands(brand_id) ON DELETE CASCADE,
    
    UNIQUE KEY unique_brand_column_cache (brand_id, source_column_name),
    INDEX idx_last_analyzed (last_analyzed)
);
