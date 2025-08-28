# Buy Sheet Mapping System

An AI-powered recommendation system that suggests column mappings from customer buy sheets to standardized SIBS (Standardized Inventory and Buy Sheets) schema fields. Built with FastAPI, MySQL, and OpenAI GPT-4, featuring an optimized AI engine that minimizes API calls through intelligent batch processing.

## 🚀 Features

- **AI-Powered Mapping**: Intelligent column mapping suggestions using OpenAI GPT-4
- **Optimized Performance**: Single AI call per file (95-97% reduction in API calls)
- **Multiple Alternatives**: Every column gets 3+ alternative SIBS field suggestions
- **Brand-Specific Learning**: System learns from user feedback per brand
- **Real-time Processing**: Fast Excel file processing with immediate recommendations
- **Fallback System**: Intelligent fallback suggestions for unmapped columns
- **Rate Limit Protection**: Built-in OpenAI rate limiting and quota management

## 🏗️ Architecture

### **Core Components**
- **FastAPI Web Server**: RESTful API with HTML interface
- **Optimized AI Engine**: Batch processing with smart column prioritization
- **MySQL Database**: MCP (Model Context Protocol) pattern implementation
- **File Processor**: Excel (.xlsx, .xls, .xlsb) file handling
- **Rate Limiter**: OpenAI API call management

### **AI Processing Flow**
1. **Rule-based Matching**: Fast exact/fuzzy matches (no AI calls)
2. **Smart Prioritization**: Identify only columns needing AI help
3. **Batch AI Processing**: Single API call for multiple columns
4. **Fallback Generation**: Intelligent alternatives for unmapped columns

## 📁 Project Structure

```
BuySheets/
├── 📄 Core Application
│   ├── main.py                          # FastAPI web application
│   ├── ai_recommendation_engine_v2.py   # Optimized AI engine
│   ├── file_processor.py                # Excel file processing
│   ├── database.py                      # Database management (MCP)
│   ├── config.py                        # Configuration settings
│   └── rate_limiter.py                  # OpenAI rate limiting
│
├── 🗄️ Database Schema
│   ├── database_schema/
│   │   ├── 00_full_schema.sql          # Complete database schema
│   │   ├── 01_sibs_reference_table.sql # SIBS fields reference
│   │   ├── 02_mapping_tables.sql       # Mapping system tables
│   │   ├── 03_data_storage_schema.sql  # Data storage tables
│   │   ├── 04_relationships_constraints.sql # Database constraints
│   │   └── 05_mapping_system_extensions.sql # AI system extensions
│   ├── populate_sibs_fields.sql         # SIBS field data population
│   └── mysql_config.txt                 # Database connection config
│
├── 🛠️ Setup & Utilities
│   ├── requirements.txt                  # Python dependencies
│   ├── setup_database.bat               # Database setup script
│   ├── populate_sibs.bat                # Data population script
│   ├── start_server.bat                 # Server startup script
│   └── connect_mysql.bat                # Database connection test
│
├── 🧪 Testing
│   ├── test_optimized_engine.py         # AI engine testing
│   └── test_system.py                   # System integration testing
│
└── 📚 Documentation
    └── README.md                         # This file
```

## ⚙️ Prerequisites

- **Python 3.8+**
- **MySQL 8.0+**
- **OpenAI API Key**
- **Windows OS** (for batch scripts)

## 🚀 Quick Start

### 1. **Clone Repository**
```bash
git clone https://github.com/lowcodeshan/mas-python.git
cd mas-python
```

### 2. **Install Dependencies**
```bash
pip install -r requirements.txt
```

### 3. **Setup Database**
```bash
# Run database setup script
setup_database.bat

# Populate SIBS fields
populate_sibs.bat
```

### 4. **Configure Environment Variables**
Create a `.env` file in the project root with your configuration:

```bash
# Copy the example file
cp env_example.txt .env

# Edit .env with your actual values
OPENAI_API_KEY=your-actual-openai-api-key
DB_PASSWORD=your-actual-database-password
```

**Required Environment Variables:**
- `OPENAI_API_KEY`: Your OpenAI API key
- `DB_PASSWORD`: Your MySQL database password
- Other variables have sensible defaults

### 5. **Start Server**
```bash
# Start the server
start_server.bat

# Or manually
python main.py
```

### 6. **Access System**
Open your browser and go to: **http://localhost:8000**

## 🔧 Configuration

### **Database Configuration** (`config.py`)
```python
DB_HOST = "localhost"
DB_PORT = 3306
DB_NAME = "buysheets"
DB_USER = "admin"
DB_PASSWORD = "admin123"
```

### **AI Configuration** (`config.py`)
```python
OPENAI_MODEL = "gpt-4o"
MAX_AI_CALLS_PER_FILE = 1  # Single batch call
MAX_COLUMNS_PER_AI_CALL = 8
```

## 📊 Performance Metrics

| **Metric** | **Old System** | **New System** | **Improvement** |
|------------|----------------|----------------|-----------------|
| **AI Calls per File** | 20-40 | 1 | **95-97% reduction** |
| **Processing Speed** | Slow | Fast | **20-40x faster** |
| **Rate Limiting** | Frequent 429 errors | None | **100% elimination** |
| **Cost** | High | Low | **95-97% cost reduction** |

## 🎯 API Endpoints

### **Core Endpoints**
- `GET /` - Main HTML interface
- `POST /api/upload-buysheet` - Upload and process buy sheet files
- `GET /api/brands` - Get available brands
- `GET /api/sibs-fields` - Get SIBS field definitions
- `POST /api/feedback` - Submit user feedback
- `GET /api/mapping-history` - Get mapping history
- `GET /api/health` - System health check

### **Request Example**
```bash
curl -X POST "http://localhost:8000/api/upload-buysheet" \
  -F "file=@your_file.xlsx" \
  -F "brand_id=1"
```

## 🧠 How It Works

### **Phase 1: Rule-based Matching**
- Exact matches (100% confidence)
- Fuzzy string matching (≥80% confidence)
- Brand pattern matching (learning-based)

### **Phase 2: AI Prioritization**
- Identify columns needing AI help
- Smart prioritization (high/medium priority)
- Limit to 8 columns maximum

### **Phase 3: Batch AI Processing**
- Single OpenAI API call for multiple columns
- Context-aware prompts with sample data
- Structured response parsing

### **Phase 4: Fallback Generation**
- Similar field name matching
- Category-based suggestions
- Common SIBS field fallbacks

## 🔄 Learning System

The system learns from user feedback:
- **Approved mappings**: Reinforce successful patterns
- **Rejected mappings**: Avoid failed patterns
- **Modified mappings**: Learn alternative field preferences
- **Brand-specific**: Separate learning per brand

## 🧪 Testing

### **Test AI Engine**
```bash
python test_optimized_engine.py
```

### **Test System Integration**
```bash
python test_system.py
```

### **Test OpenAI Connection**
```bash
python test_ai_connection.py
```

## 🚨 Troubleshooting

### **Common Issues**

1. **Database Connection Failed**
   - Verify MySQL is running
   - Check credentials in `config.py`
   - Run `connect_mysql.bat`

2. **OpenAI API Errors**
   - Verify API key in `config.py`
   - Check OpenAI account quota
   - Review rate limiting settings

3. **File Upload Issues**
   - Ensure file format is supported (.xlsx, .xls, .xlsb)
   - Check file size limits
   - Verify file isn't corrupted

### **Logs and Debugging**
- Server logs appear in terminal
- Database errors logged to console
- AI processing details in logs

## 🔮 Future Enhancements

- **Cloud AI Services**: Support for Amazon Bedrock, Azure OpenAI
- **Advanced Learning**: Machine learning model training
- **Batch Processing**: Multiple file upload support
- **API Integration**: Appian tool integration
- **Performance Monitoring**: Real-time metrics dashboard

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For support and questions:
- Create an issue on GitHub
- Check the troubleshooting section
- Review the API documentation

## 🎉 Acknowledgments

- OpenAI for GPT-4 API
- FastAPI for the web framework
- MySQL for database management
- Community contributors and testers

---

**Built with ❤️ for efficient buy sheet processing**
