-- =============================================
-- SIBS Database Schema - Step 4: Relationship Design
-- Created: August 27, 2025
-- Purpose: Comprehensive relationships, constraints, and performance optimization
-- =============================================

-- Additional Foreign Key Constraints for Data Integrity
ALTER TABLE column_mappings 
ADD CONSTRAINT fk_column_mappings_brand 
    FOREIGN KEY (brand_id) REFERENCES brands(brand_id) 
    ON DELETE CASCADE ON UPDATE CASCADE;

ALTER TABLE column_mappings 
ADD CONSTRAINT fk_column_mappings_sibs 
    FOREIGN KEY (sibs_field_id) REFERENCES sibs_fields_reference(field_id) 
    ON DELETE RESTRICT ON UPDATE CASCADE;

ALTER TABLE mapping_training_data 
ADD CONSTRAINT fk_training_brand 
    FOREIGN KEY (brand_id) REFERENCES brands(brand_id) 
    ON DELETE CASCADE ON UPDATE CASCADE;

ALTER TABLE mapping_training_data 
ADD CONSTRAINT fk_training_sibs 
    FOREIGN KEY (sibs_field_id) REFERENCES sibs_fields_reference(field_id) 
    ON DELETE RESTRICT ON UPDATE CASCADE;

ALTER TABLE mapping_sessions 
ADD CONSTRAINT fk_sessions_brand 
    FOREIGN KEY (brand_id) REFERENCES brands(brand_id) 
    ON DELETE CASCADE ON UPDATE CASCADE;

ALTER TABLE column_analysis_cache 
ADD CONSTRAINT fk_cache_brand 
    FOREIGN KEY (brand_id) REFERENCES brands(brand_id) 
    ON DELETE CASCADE ON UPDATE CASCADE;

ALTER TABLE processed_buy_data 
ADD CONSTRAINT fk_processed_brand 
    FOREIGN KEY (brand_id) REFERENCES brands(brand_id) 
    ON DELETE RESTRICT ON UPDATE CASCADE;

ALTER TABLE processed_buy_data 
ADD CONSTRAINT fk_processed_session 
    FOREIGN KEY (session_id) REFERENCES mapping_sessions(session_id) 
    ON DELETE SET NULL ON UPDATE CASCADE;

ALTER TABLE data_validation_rules 
ADD CONSTRAINT fk_validation_sibs 
    FOREIGN KEY (sibs_field_id) REFERENCES sibs_fields_reference(field_id) 
    ON DELETE CASCADE ON UPDATE CASCADE;

ALTER TABLE processing_audit_log 
ADD CONSTRAINT fk_audit_record 
    FOREIGN KEY (record_id) REFERENCES processed_buy_data(record_id) 
    ON DELETE CASCADE ON UPDATE CASCADE;

-- Advanced Performance Indexes
-- Composite indexes for common query patterns
CREATE INDEX idx_brand_status_date ON processed_buy_data (brand_id, record_status, processing_timestamp);
CREATE INDEX idx_validation_status_brand ON processed_buy_data (validation_status, brand_id);
CREATE INDEX idx_session_brand_status ON mapping_sessions (brand_id, session_status, started_at);
CREATE INDEX idx_mapping_confidence_type ON column_mappings (confidence_score, mapping_type, is_confirmed);
CREATE INDEX idx_training_feedback_date ON mapping_training_data (user_feedback, created_at);

-- Covering indexes for frequently accessed data
CREATE INDEX idx_processed_summary ON processed_buy_data (
    brand_id, source_file_name, record_status, 
    `F2_Customer_Style_Number`, `O9_Customer_Purchase_Order`, 
    processing_timestamp
);

CREATE INDEX idx_mapping_lookup ON column_mappings (
    brand_id, source_column_name, sibs_field_id, 
    confidence_score, is_confirmed
);

-- Full-text search indexes for text fields
CREATE FULLTEXT INDEX ft_style_description ON processed_buy_data (`F5_Style_Description`);
CREATE FULLTEXT INDEX ft_color_description ON processed_buy_data (`F7_Color_Description`);
CREATE FULLTEXT INDEX ft_material_description ON processed_buy_data (`F44_Material_description`);

-- JSON indexes for metadata fields
CREATE INDEX idx_validation_errors ON processed_buy_data ((CAST(validation_errors->'$.error_count' AS UNSIGNED)));
CREATE INDEX idx_pattern_analysis ON column_analysis_cache ((CAST(pattern_analysis->'$.confidence' AS DECIMAL(3,2))));

-- Partitioning Strategy for Large Tables
-- Partition processed_buy_data by brand_id for better performance
ALTER TABLE processed_buy_data 
PARTITION BY HASH(brand_id) 
PARTITIONS 8;

-- Partition processing_audit_log by date for efficient archiving
ALTER TABLE processing_audit_log 
PARTITION BY RANGE (YEAR(performed_at)) (
    PARTITION p2024 VALUES LESS THAN (2025),
    PARTITION p2025 VALUES LESS THAN (2026),
    PARTITION p2026 VALUES LESS THAN (2027),
    PARTITION p_future VALUES LESS THAN MAXVALUE
);

-- Database Triggers for Automation
-- Auto-update mapping session statistics
DELIMITER //
CREATE TRIGGER tr_mapping_stats_update 
AFTER INSERT ON column_mappings
FOR EACH ROW
BEGIN
    UPDATE mapping_sessions 
    SET mapped_columns = (
        SELECT COUNT(*) 
        FROM column_mappings 
        WHERE session_id = NEW.brand_id
    ),
    confirmed_mappings = (
        SELECT COUNT(*) 
        FROM column_mappings 
        WHERE session_id = NEW.brand_id AND is_confirmed = TRUE
    )
    WHERE session_id = (
        SELECT session_id 
        FROM mapping_sessions 
        WHERE brand_id = NEW.brand_id 
        AND session_status = 'in_progress' 
        LIMIT 1
    );
END//

-- Auto-log data changes for audit trail
CREATE TRIGGER tr_processed_data_audit 
AFTER UPDATE ON processed_buy_data
FOR EACH ROW
BEGIN
    INSERT INTO processing_audit_log (
        record_id, action_type, performed_by, notes
    ) VALUES (
        NEW.record_id, 'update', USER(), 
        CONCAT('Record updated at ', NOW())
    );
END//

DELIMITER ;

-- Views for Common Queries
-- Brand mapping summary view
CREATE VIEW v_brand_mapping_summary AS
SELECT 
    b.brand_id,
    b.brand_code,
    b.brand_name,
    COUNT(cm.mapping_id) as total_mappings,
    COUNT(CASE WHEN cm.is_confirmed = TRUE THEN 1 END) as confirmed_mappings,
    AVG(cm.confidence_score) as avg_confidence,
    MAX(cm.updated_at) as last_mapping_update
FROM brands b
LEFT JOIN column_mappings cm ON b.brand_id = cm.brand_id
WHERE b.is_active = TRUE
GROUP BY b.brand_id, b.brand_code, b.brand_name;

-- Data quality dashboard view
CREATE VIEW v_data_quality_dashboard AS
SELECT 
    b.brand_code,
    COUNT(pbd.record_id) as total_records,
    COUNT(CASE WHEN pbd.validation_status = 'valid' THEN 1 END) as valid_records,
    COUNT(CASE WHEN pbd.validation_status = 'error' THEN 1 END) as error_records,
    COUNT(CASE WHEN pbd.validation_status = 'warning' THEN 1 END) as warning_records,
    ROUND((COUNT(CASE WHEN pbd.validation_status = 'valid' THEN 1 END) * 100.0 / COUNT(pbd.record_id)), 2) as quality_percentage
FROM brands b
LEFT JOIN processed_buy_data pbd ON b.brand_id = pbd.brand_id
WHERE pbd.record_status = 'active'
GROUP BY b.brand_id, b.brand_code;

-- SIBS field usage analysis view
CREATE VIEW v_sibs_field_usage AS
SELECT 
    sfr.field_id,
    sfr.field_name,
    sfr.field_category,
    COUNT(cm.mapping_id) as mapping_count,
    COUNT(DISTINCT cm.brand_id) as brand_count,
    AVG(cm.confidence_score) as avg_mapping_confidence
FROM sibs_fields_reference sfr
LEFT JOIN column_mappings cm ON sfr.field_id = cm.sibs_field_id
GROUP BY sfr.field_id, sfr.field_name, sfr.field_category
ORDER BY mapping_count DESC;

-- Check Constraints for Data Integrity
ALTER TABLE processed_buy_data 
ADD CONSTRAINT chk_source_row_positive 
    CHECK (source_row_number > 0);

ALTER TABLE column_mappings 
ADD CONSTRAINT chk_confidence_range 
    CHECK (confidence_score >= 0.00 AND confidence_score <= 1.00);

ALTER TABLE mapping_sessions 
ADD CONSTRAINT chk_mapping_counts 
    CHECK (mapped_columns >= 0 AND confirmed_mappings >= 0 AND confirmed_mappings <= mapped_columns);

-- Stored Procedures for Common Operations
DELIMITER //

-- Procedure to initialize a new brand
CREATE PROCEDURE sp_initialize_brand(
    IN p_brand_code VARCHAR(20),
    IN p_brand_name VARCHAR(100)
)
BEGIN
    DECLARE v_brand_id INT;
    
    INSERT INTO brands (brand_code, brand_name) 
    VALUES (p_brand_code, p_brand_name);
    
    SET v_brand_id = LAST_INSERT_ID();
    
    SELECT v_brand_id as brand_id, p_brand_code as brand_code, 'Brand initialized successfully' as message;
END//

-- Procedure to get mapping recommendations
CREATE PROCEDURE sp_get_mapping_recommendations(
    IN p_brand_id INT,
    IN p_column_name VARCHAR(255)
)
BEGIN
    SELECT 
        sfr.field_id,
        sfr.field_name,
        sfr.field_category,
        AVG(mtd.user_feedback = 'correct') as recommendation_score
    FROM sibs_fields_reference sfr
    LEFT JOIN mapping_training_data mtd ON sfr.field_id = mtd.sibs_field_id
    WHERE mtd.brand_id = p_brand_id 
    AND mtd.source_column_name LIKE CONCAT('%', p_column_name, '%')
    GROUP BY sfr.field_id, sfr.field_name, sfr.field_category
    ORDER BY recommendation_score DESC
    LIMIT 5;
END//

DELIMITER ;
