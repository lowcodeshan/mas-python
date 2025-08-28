import pymysql
import logging
from typing import List, Dict, Any, Optional
from config import Config

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DatabaseManager:
    def __init__(self):
        self.config = Config()
        self.connection = None
    
    def get_connection(self):
        """Get database connection"""
        try:
            if self.connection is None or not self.connection.open:
                self.connection = pymysql.connect(
                    host=self.config.DB_HOST,
                    port=self.config.DB_PORT,
                    user=self.config.DB_USER,
                    password=self.config.DB_PASSWORD,
                    database=self.config.DB_NAME,
                    charset='utf8mb4',
                    cursorclass=pymysql.cursors.DictCursor
                )
            return self.connection
        except Exception as e:
            logger.error(f"Database connection error: {e}")
            raise
    
    def execute_query(self, query: str, params: tuple = None) -> List[Dict[str, Any]]:
        """Execute SELECT query and return results"""
        try:
            conn = self.get_connection()
            with conn.cursor() as cursor:
                cursor.execute(query, params)
                return cursor.fetchall()
        except Exception as e:
            logger.error(f"Query execution error: {e}")
            raise
    
    def execute_update(self, query: str, params: tuple = None) -> int:
        """Execute INSERT/UPDATE/DELETE query and return affected rows"""
        try:
            conn = self.get_connection()
            with conn.cursor() as cursor:
                affected_rows = cursor.execute(query, params)
                conn.commit()
                return affected_rows
        except Exception as e:
            logger.error(f"Update execution error: {e}")
            if conn:
                conn.rollback()
            raise
    
    def get_sibs_fields(self) -> List[Dict[str, Any]]:
        """Get all SIBS fields from reference table"""
        query = """
        SELECT field_id, field_name, field_category, data_type, description
        FROM sibs_fields_reference
        ORDER BY field_category, field_name
        """
        return self.execute_query(query)
    
    def get_brands(self) -> List[Dict[str, Any]]:
        """Get all brands"""
        query = "SELECT brand_id, brand_code, brand_name FROM brands ORDER BY brand_name"
        return self.execute_query(query)
    
    def get_brand_mappings(self, brand_id: int) -> List[Dict[str, Any]]:
        """Get existing mappings for a specific brand"""
        query = """
        SELECT DISTINCT source_pattern, target_sibs_field, success_count, failure_count
        FROM brand_learning_patterns
        WHERE brand_id = %s
        ORDER BY success_count DESC
        """
        return self.execute_query(query, (brand_id,))
    
    def create_mapping_session(self, brand_id: int, session_name: str, file_name: str, 
                             file_size: int, total_rows: int, total_columns: int, 
                             started_by: str) -> int:
        """Create a new mapping session"""
        query = """
        INSERT INTO mapping_sessions 
        (brand_id, session_name, file_name, file_size, total_rows, total_columns, started_by)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        self.execute_update(query, (brand_id, session_name, file_name, file_size, 
                                   total_rows, total_columns, started_by))
        
        # Get the session ID
        query = "SELECT LAST_INSERT_ID() as session_id"
        result = self.execute_query(query)
        return result[0]['session_id']
    
    def save_recommendations(self, session_id: int, recommendations: List[Dict[str, Any]]) -> None:
        """Save AI recommendations to database"""
        for rec in recommendations:
            query = """
            INSERT INTO mapping_recommendations 
            (session_id, source_column, source_column_index, suggested_sibs_field, 
             confidence_score, ai_model_version, recommendation_type)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """
            self.execute_update(query, (
                session_id, rec['source_column'], rec['column_index'],
                rec['suggested_sibs_field'], rec['confidence_score'],
                rec['ai_model_version'], rec['recommendation_type']
            ))
    
    def save_feedback(self, recommendation_id: int, user_action: str, 
                     modified_sibs_field: str = None, feedback_notes: str = None,
                     user_id: str = None) -> None:
        """Save user feedback for recommendations"""
        query = """
        INSERT INTO mapping_feedback 
        (recommendation_id, user_action, modified_sibs_field, feedback_notes, user_id)
        VALUES (%s, %s, %s, %s, %s)
        """
        self.execute_update(query, (recommendation_id, user_action, modified_sibs_field,
                                   feedback_notes, user_id))
    
    def update_learning_pattern(self, brand_id: int, source_pattern: str, 
                              target_sibs_field: str, success: bool) -> None:
        """Update brand learning patterns based on feedback"""
        if success:
            query = """
            INSERT INTO brand_learning_patterns 
            (brand_id, source_pattern, target_sibs_field, success_count, last_used)
            VALUES (%s, %s, %s, 1, NOW())
            ON DUPLICATE KEY UPDATE 
            success_count = success_count + 1, last_used = NOW()
            """
        else:
            query = """
            INSERT INTO brand_learning_patterns 
            (brand_id, source_pattern, target_sibs_field, failure_count, last_used)
            VALUES (%s, %s, %s, 1, NOW())
            ON DUPLICATE KEY UPDATE 
            failure_count = failure_count + 1, last_used = NOW()
            """
        
        self.execute_update(query, (brand_id, source_pattern, target_sibs_field))
    
    def get_mapping_history(self, brand_id: int = None, limit: int = 100) -> List[Dict[str, Any]]:
        """Get mapping history for analysis"""
        if brand_id:
            query = """
            SELECT ms.session_name, ms.file_name, ms.created_at, ms.status,
                   COUNT(mr.recommendation_id) as total_recommendations,
                   COUNT(mf.feedback_id) as total_feedback
            FROM mapping_sessions ms
            LEFT JOIN mapping_recommendations mr ON ms.session_id = mr.session_id
            LEFT JOIN mapping_feedback mf ON mr.recommendation_id = mf.recommendation_id
            WHERE ms.brand_id = %s
            GROUP BY ms.session_id
            ORDER BY ms.created_at DESC
            LIMIT %s
            """
            return self.execute_query(query, (brand_id, limit))
        else:
            query = """
            SELECT ms.session_name, ms.file_name, ms.created_at, ms.status,
                   b.brand_name,
                   COUNT(mr.recommendation_id) as total_recommendations,
                   COUNT(mf.feedback_id) as total_feedback
            FROM mapping_sessions ms
            LEFT JOIN brands b ON ms.brand_id = b.brand_id
            LEFT JOIN mapping_recommendations mr ON ms.session_id = mr.session_id
            LEFT JOIN mapping_feedback mf ON mr.recommendation_id = mf.recommendation_id
            GROUP BY ms.session_id
            ORDER BY ms.created_at DESC
            LIMIT %s
            """
            return self.execute_query(query, (limit,))
    
    def close_connection(self):
        """Close database connection"""
        if self.connection and self.connection.open:
            self.connection.close()
            self.connection = None

# Global database manager instance
db_manager = DatabaseManager()
