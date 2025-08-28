import pandas as pd
import logging
from typing import List, Dict, Any, Tuple
import os
from config import Config
import re

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class FileProcessor:
    def __init__(self):
        self.config = Config()
        self.supported_formats = self.config.SUPPORTED_FORMATS
    
    def validate_file(self, file_path: str) -> Tuple[bool, str]:
        """Validate uploaded file"""
        try:
            # Check file exists
            if not os.path.exists(file_path):
                return False, "File does not exist"
            
            # Check file size
            file_size = os.path.getsize(file_path)
            if file_size > self.config.MAX_FILE_SIZE:
                return False, f"File size {file_size} exceeds maximum allowed size {self.config.MAX_FILE_SIZE}"
            
            # Check file extension
            file_ext = os.path.splitext(file_path)[1].lower()
            if file_ext not in self.supported_formats:
                return False, f"Unsupported file format: {file_ext}. Supported formats: {', '.join(self.supported_formats)}"
            
            return True, "File is valid"
            
        except Exception as e:
            logger.error(f"File validation error: {e}")
            return False, f"File validation error: {str(e)}"
    
    def extract_columns_and_sample_data(self, file_path: str, max_sample_rows: int = 5) -> Tuple[List[str], Dict[str, List[str]], Dict[str, Any]]:
        """Extract column names and sample data from Excel file"""
        try:
            # Read Excel file
            if file_path.endswith('.xlsb'):
                # Handle binary Excel files
                df = pd.read_excel(file_path, engine='pyxlsb')
            else:
                df = pd.read_excel(file_path, engine='openpyxl')
            
            # Get basic file info
            file_info = {
                'total_rows': len(df),
                'total_columns': len(df.columns),
                'file_size': os.path.getsize(file_path)
            }
            
            # Extract column names
            columns = df.columns.tolist()
            
            # Extract sample data for each column
            sample_data = {}
            for column in columns:
                # Get non-null values and convert to string
                non_null_values = df[column].dropna().astype(str)
                if len(non_null_values) > 0:
                    # Take first few sample values
                    sample_values = non_null_values.head(max_sample_rows).tolist()
                    sample_data[column] = sample_values
                else:
                    sample_data[column] = []
            
            logger.info(f"Successfully extracted {len(columns)} columns from {file_path}")
            return columns, sample_data, file_info
            
        except Exception as e:
            logger.error(f"File processing error: {e}")
            raise Exception(f"Failed to process file: {str(e)}")
    
    def get_column_statistics(self, file_path: str) -> Dict[str, Any]:
        """Get detailed statistics about columns in the file"""
        try:
            # Read Excel file
            if file_path.endswith('.xlsb'):
                df = pd.read_excel(file_path, engine='pyxlsb')
            else:
                df = pd.read_excel(file_path, engine='openpyxl')
            
            stats = {}
            for column in df.columns:
                col_data = df[column]
                
                # Basic statistics
                total_count = len(col_data)
                non_null_count = col_data.count()
                null_count = total_count - non_null_count
                null_percentage = (null_count / total_count) * 100 if total_count > 0 else 0
                
                # Data type analysis
                data_types = col_data.dtype
                
                # Unique values
                unique_count = col_data.nunique()
                unique_percentage = (unique_count / total_count) * 100 if total_count > 0 else 0
                
                # Sample values (first 3 non-null)
                sample_values = col_data.dropna().head(3).astype(str).tolist()
                
                stats[column] = {
                    'total_count': total_count,
                    'non_null_count': non_null_count,
                    'null_count': null_count,
                    'null_percentage': round(null_percentage, 2),
                    'data_type': str(data_types),
                    'unique_count': unique_count,
                    'unique_percentage': round(unique_percentage, 2),
                    'sample_values': sample_values
                }
            
            return stats
            
        except Exception as e:
            logger.error(f"Column statistics error: {e}")
            raise Exception(f"Failed to get column statistics: {str(e)}")
    
    def detect_brand_from_filename(self, filename: str) -> str:
        """Try to detect brand from filename"""
        filename_lower = filename.lower()
        
        brand_keywords = {
            'nike': ['nike', 'nike_', 'nike-'],
            'lululemon': ['lululemon', 'lulu', 'lululemon_', 'lulu_'],
            'lacoste': ['lacoste', 'lacoste_', 'lacoste-'],
            'haddad': ['haddad', 'haddad_', 'haddad-'],
            'vsi': ['vsi', 'vsi_', 'vsi-'],
            'calvin_klein': ['calvin', 'klein', 'ck', 'ck_', 'ck-']
        }
        
        for brand, keywords in brand_keywords.items():
            for keyword in keywords:
                if keyword in filename_lower:
                    return brand
        
        return 'unknown'
    
    def clean_column_name(self, column_name: str) -> str:
        """Clean and standardize column names"""
        if pd.isna(column_name):
            return "Unnamed_Column"
        
        # Convert to string and clean
        clean_name = str(column_name).strip()
        
        # Remove special characters and replace with underscores
        clean_name = re.sub(r'[^\w\s-]', '_', clean_name)
        
        # Replace multiple underscores with single
        clean_name = re.sub(r'_+', '_', clean_name)
        
        # Remove leading/trailing underscores
        clean_name = clean_name.strip('_')
        
        # Ensure it's not empty
        if not clean_name:
            return "Unnamed_Column"
        
        return clean_name
    
    def process_file_for_mapping(self, file_path: str) -> Dict[str, Any]:
        """Complete file processing for mapping system"""
        try:
            # Validate file
            is_valid, message = self.validate_file(file_path)
            if not is_valid:
                return {'error': message}
            
            # Extract columns and sample data
            columns, sample_data, file_info = self.extract_columns_and_sample_data(file_path)
            
            # Clean column names
            cleaned_columns = [self.clean_column_name(col) for col in columns]
            
            # Detect brand from filename
            filename = os.path.basename(file_path)
            detected_brand = self.detect_brand_from_filename(filename)
            
            # Get column statistics
            column_stats = self.get_column_statistics(file_path)
            
            return {
                'success': True,
                'filename': filename,
                'original_columns': columns,
                'cleaned_columns': cleaned_columns,
                'sample_data': sample_data,
                'file_info': file_info,
                'detected_brand': detected_brand,
                'column_statistics': column_stats
            }
            
        except Exception as e:
            logger.error(f"File processing error: {e}")
            return {
                'error': f"File processing failed: {str(e)}",
                'success': False
            }

# Global file processor instance
file_processor = FileProcessor()
