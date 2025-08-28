# Deployment Guide - Buy Sheet Mapping System

This guide provides step-by-step instructions for deploying the Buy Sheet Mapping System in various environments.

## 🚀 Production Deployment

### **Prerequisites**
- **Server**: Windows Server 2019+ or Linux (Ubuntu 20.04+)
- **Python**: 3.8+ with pip
- **MySQL**: 8.0+ with proper security configuration
- **OpenAI API**: Active account with sufficient credits
- **Domain/SSL**: For production web access

### **Step 1: Server Setup**

#### **Windows Server**
```bash
# Install Python 3.8+
# Download from python.org or use winget
winget install Python.Python.3.11

# Install MySQL 8.0
# Download from mysql.com and follow installation wizard
```

#### **Linux (Ubuntu)**
```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Python and pip
sudo apt install python3 python3-pip python3-venv -y

# Install MySQL
sudo apt install mysql-server -y
sudo mysql_secure_installation
```

### **Step 2: Clone Repository**
```bash
# Clone the repository
git clone https://github.com/lowcodeshan/mas-python.git
cd mas-python

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux
# or
venv\Scripts\activate     # Windows
```

### **Step 3: Install Dependencies**
```bash
# Install Python packages
pip install -r requirements.txt

# Install system dependencies (Linux)
sudo apt install python3-dev default-libmysqlclient-dev build-essential -y
```

### **Step 4: Database Configuration**
```bash
# Create database and user
mysql -u root -p
```

```sql
CREATE DATABASE buysheets CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'buysheets_user'@'localhost' IDENTIFIED BY 'strong_password_here';
GRANT ALL PRIVILEGES ON buysheets.* TO 'buysheets_user'@'localhost';
FLUSH PRIVILEGES;
EXIT;
```

### **Step 5: Environment Configuration**
```bash
# Create environment file
cp config.py config.py.backup
```

Edit `config.py` with production settings:
```python
# Production Database Configuration
DB_HOST = "localhost"
DB_PORT = 3306
DB_NAME = "buysheets"
DB_USER = "buysheets_user"
DB_PASSWORD = "strong_password_here"

# OpenAI Configuration
OPENAI_API_KEY = "your-production-api-key"

# Security Settings
ALLOWED_ORIGINS = ["https://yourdomain.com", "https://www.yourdomain.com"]
```

### **Step 6: Database Schema Setup**
```bash
# Run database setup
mysql -u buysheets_user -p buysheets < database_schema/00_full_schema.sql
mysql -u buysheets_user -p buysheets < database_schema/01_sibs_reference_table.sql
mysql -u buysheets_user -p buysheets < database_schema/02_mapping_tables.sql
mysql -u buysheets_user -p buysheets < database_schema/03_data_storage_schema.sql
mysql -u buysheets_user -p buysheets < database_schema/04_relationships_constraints.sql
mysql -u buysheets_user -p buysheets < database_schema/05_mapping_system_extensions.sql

# Populate SIBS fields
mysql -u buysheets_user -p buysheets < populate_sibs_fields.sql
```

### **Step 7: Systemd Service (Linux)**
```bash
# Create service file
sudo nano /etc/systemd/system/buysheets.service
```

```ini
[Unit]
Description=Buy Sheets Mapping System
After=network.target mysql.service

[Service]
Type=simple
User=buysheets
WorkingDirectory=/opt/buysheets
Environment=PATH=/opt/buysheets/venv/bin
ExecStart=/opt/buysheets/venv/bin/python main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
# Enable and start service
sudo systemctl daemon-reload
sudo systemctl enable buysheets
sudo systemctl start buysheets
sudo systemctl status buysheets
```

### **Step 8: Windows Service (Windows Server)**
```bash
# Install NSSM (Non-Sucking Service Manager)
# Download from: https://nssm.cc/download

# Create service
nssm install BuySheets "C:\path\to\venv\Scripts\python.exe" "C:\path\to\main.py"
nssm set BuySheets AppDirectory "C:\path\to\buysheets"
nssm set BuySheets Description "Buy Sheets Mapping System"
nssm start BuySheets
```

## 🔒 Security Configuration

### **Firewall Rules**
```bash
# Allow only necessary ports
sudo ufw allow 22/tcp    # SSH
sudo ufw allow 3306/tcp  # MySQL (restrict to internal network)
sudo ufw allow 8000/tcp  # Application (or use reverse proxy)
sudo ufw enable
```

### **MySQL Security**
```sql
-- Restrict MySQL to localhost only
UPDATE mysql.user SET Host='localhost' WHERE User='buysheets_user';
FLUSH PRIVILEGES;

-- Create application-specific user with minimal privileges
CREATE USER 'buysheets_app'@'localhost' IDENTIFIED BY 'app_password';
GRANT SELECT, INSERT, UPDATE, DELETE ON buysheets.* TO 'buysheets_app'@'localhost';
```

### **Reverse Proxy (Nginx)**
```nginx
server {
    listen 80;
    server_name yourdomain.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name yourdomain.com;
    
    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;
    
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

## 📊 Monitoring & Logging

### **Log Rotation**
```bash
# Create logrotate configuration
sudo nano /etc/logrotate.d/buysheets
```

```
/opt/buysheets/logs/*.log {
    daily
    missingok
    rotate 30
    compress
    delaycompress
    notifempty
    create 644 buysheets buysheets
    postrotate
        systemctl reload buysheets
    endscript
}
```

### **Health Monitoring**
```bash
# Create health check script
nano /opt/buysheets/health_check.sh
```

```bash
#!/bin/bash
HEALTH_URL="http://localhost:8000/api/health"
RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" $HEALTH_URL)

if [ $RESPONSE -eq 200 ]; then
    echo "OK: Service is healthy"
    exit 0
else
    echo "ERROR: Service returned $RESPONSE"
    exit 1
fi
```

```bash
# Make executable and add to cron
chmod +x /opt/buysheets/health_check.sh
crontab -e

# Add this line for every 5 minutes
*/5 * * * * /opt/buysheets/health_check.sh
```

## 🔄 Backup Strategy

### **Database Backup**
```bash
# Create backup script
nano /opt/buysheets/backup_db.sh
```

```bash
#!/bin/bash
BACKUP_DIR="/opt/backups/buysheets"
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="$BACKUP_DIR/buysheets_$DATE.sql"

mkdir -p $BACKUP_DIR

# Create backup
mysqldump -u buysheets_user -p buysheets > $BACKUP_FILE

# Compress backup
gzip $BACKUP_FILE

# Keep only last 30 days
find $BACKUP_DIR -name "*.sql.gz" -mtime +30 -delete

echo "Backup completed: $BACKUP_FILE.gz"
```

```bash
# Add to cron for daily backup
chmod +x /opt/buysheets/backup_db.sh
crontab -e

# Add this line for daily backup at 2 AM
0 2 * * * /opt/buysheets/backup_db.sh
```

## 🚨 Troubleshooting

### **Common Issues**

1. **Service Won't Start**
   ```bash
   # Check logs
   sudo journalctl -u buysheets -f
   
   # Check permissions
   sudo chown -R buysheets:buysheets /opt/buysheets
   ```

2. **Database Connection Issues**
   ```bash
   # Test connection
   mysql -u buysheets_user -p buysheets
   
   # Check MySQL status
   sudo systemctl status mysql
   ```

3. **Port Already in Use**
   ```bash
   # Find process using port 8000
   sudo netstat -tlnp | grep :8000
   
   # Kill process
   sudo kill -9 <PID>
   ```

### **Performance Tuning**

1. **MySQL Optimization**
   ```sql
   -- Add to my.cnf
   [mysqld]
   innodb_buffer_pool_size = 1G
   max_connections = 200
   query_cache_size = 64M
   ```

2. **Python Optimization**
   ```bash
   # Install performance packages
   pip install uvicorn[standard] gunicorn
   
   # Use multiple workers
   gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker
   ```

## 📈 Scaling Considerations

### **Horizontal Scaling**
- Use load balancer (HAProxy, Nginx)
- Multiple application instances
- Database read replicas
- Redis for session storage

### **Vertical Scaling**
- Increase server resources
- Optimize database queries
- Use connection pooling
- Implement caching layers

## 🔐 SSL/TLS Configuration

### **Let's Encrypt (Free)**
```bash
# Install certbot
sudo apt install certbot python3-certbot-nginx -y

# Get certificate
sudo certbot --nginx -d yourdomain.com

# Auto-renewal
sudo crontab -e
# Add: 0 12 * * * /usr/bin/certbot renew --quiet
```

### **Custom Certificate**
```bash
# Place certificates in /etc/ssl/certs/
# Update Nginx configuration
# Restart Nginx service
```

---

**For production support, contact the development team or create an issue on GitHub.**
