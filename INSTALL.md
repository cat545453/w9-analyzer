# Installation Guide

Complete installation instructions for W9 Analyzer on various platforms.

## Table of Contents

- [System Requirements](#system-requirements)
- [Installation Methods](#installation-methods)
- [Post-Installation](#post-installation)
- [Verification](#verification)
- [Troubleshooting](#troubleshooting)

## System Requirements

### Minimum Requirements
- **OS**: Linux, macOS, or Windows 10+
- **Python**: 3.9 or higher
- **RAM**: 2 GB minimum, 4 GB recommended
- **Disk Space**: 500 MB for application, 1+ GB for data
- **Internet**: Required for OpenAI API access

### Software Dependencies
- Python 3.9+
- pip (Python package manager)
- Git (for cloning repository)
- OpenAI API key ([Get one here](https://platform.openai.com/api-keys))

### Optional
- Docker & Docker Compose (for containerized deployment)
- PostgreSQL or MySQL (for production database)
- Nginx (for reverse proxy in production)

## Installation Methods

### Method 1: Standard Installation (Recommended for Development)

#### Linux / macOS

```bash
# 1. Clone repository
git clone <repository-url>
cd w9-analyzer

# 2. Create virtual environment
python3 -m venv venv
source venv/bin/activate

# 3. Upgrade pip
pip install --upgrade pip

# 4. Install dependencies
pip install -r requirements.txt

# 5. Install package in development mode
pip install -e .

# 6. Configure environment
cp .env.example .env
# Edit .env and add your OpenAI API key
nano .env  # or use your preferred editor

# 7. Initialize database
python -m src.cli db --init

# 8. Verify installation
python -c "from src.api.main import app; print('Installation successful!')"
```

#### Windows

```cmd
# 1. Clone repository
git clone <repository-url>
cd w9-analyzer

# 2. Create virtual environment
python -m venv venv
venv\Scripts\activate

# 3. Upgrade pip
python -m pip install --upgrade pip

# 4. Install dependencies
pip install -r requirements.txt

# 5. Install package in development mode
pip install -e .

# 6. Configure environment
copy .env.example .env
# Edit .env and add your OpenAI API key
notepad .env

# 7. Initialize database
python -m src.cli db --init

# 8. Verify installation
python -c "from src.api.main import app; print('Installation successful!')"
```

### Method 2: Docker Installation (Recommended for Production)

#### Prerequisites
- Docker 20.10+
- Docker Compose 2.0+

#### Steps

```bash
# 1. Clone repository
git clone <repository-url>
cd w9-analyzer

# 2. Configure environment
cp .env.example .env
# Edit .env and configure settings
nano .env

# 3. Build and start containers
docker-compose up -d

# 4. Initialize database
docker-compose exec w9-analyzer python -m src.cli db --init

# 5. Verify installation
curl http://localhost:8000/health
```

### Method 3: Using Make (Linux/macOS)

```bash
# 1. Clone repository
git clone <repository-url>
cd w9-analyzer

# 2. Setup everything automatically
make install
make setup-env
# Edit .env and add your OpenAI API key

# 3. Initialize database
python -m src.cli db --init

# 4. Run application
make run
```

### Method 4: Direct from PyPI (Future)

```bash
# Once published to PyPI:
pip install w9-analyzer
w9-analyzer --version
```

## Detailed Setup Steps

### 1. Python Installation

#### Linux (Ubuntu/Debian)
```bash
sudo apt update
sudo apt install -y python3.9 python3.9-venv python3-pip git
```

#### Linux (CentOS/RHEL)
```bash
sudo yum install -y python39 python39-pip git
```

#### macOS (using Homebrew)
```bash
brew install python@3.9 git
```

#### Windows
Download and install from [python.org](https://www.python.org/downloads/)

### 2. OpenAI API Key Setup

1. Visit [OpenAI Platform](https://platform.openai.com/api-keys)
2. Sign up or log in
3. Navigate to API Keys section
4. Create a new API key
5. Copy the key (you won't be able to see it again)
6. Add to `.env` file:
   ```
   OPENAI_API_KEY=sk-...your-key-here...
   ```

### 3. Database Setup

#### SQLite (Default - Development)
No additional setup needed. Database file will be created automatically.

#### PostgreSQL (Production)

**Linux:**
```bash
sudo apt install -y postgresql postgresql-contrib
sudo -u postgres createuser w9user
sudo -u postgres createdb w9_analyzer -O w9user
sudo -u postgres psql -c "ALTER USER w9user WITH PASSWORD 'your_password';"
```

**Update .env:**
```
DATABASE_URL=postgresql://w9user:your_password@localhost:5432/w9_analyzer
```

#### MySQL (Production)

**Linux:**
```bash
sudo apt install -y mysql-server
sudo mysql
CREATE DATABASE w9_analyzer;
CREATE USER 'w9user'@'localhost' IDENTIFIED BY 'your_password';
GRANT ALL PRIVILEGES ON w9_analyzer.* TO 'w9user'@'localhost';
FLUSH PRIVILEGES;
```

**Update .env:**
```
DATABASE_URL=mysql://w9user:your_password@localhost:3306/w9_analyzer
```

### 4. Docker Setup (Optional)

#### Linux
```bash
# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Add user to docker group
sudo usermod -aG docker $USER
newgrp docker
```

#### macOS
Download and install [Docker Desktop for Mac](https://www.docker.com/products/docker-desktop)

#### Windows
Download and install [Docker Desktop for Windows](https://www.docker.com/products/docker-desktop)

## Post-Installation

### Generate Sample Data (Optional)

```bash
# Activate virtual environment if not already active
source venv/bin/activate  # Linux/macOS
# or
venv\Scripts\activate  # Windows

# Generate 100 sample W9 forms
python scripts/generate_sample_data.py -n 100
```

### Start the Application

#### Development Mode
```bash
# Using uvicorn directly
uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000

# Or using make
make run
```

#### Production Mode
```bash
# Multiple workers for better performance
uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --workers 4

# Or using make
make run-prod
```

#### Docker
```bash
docker-compose up -d
```

### Access the Application

- **API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **ReDoc Documentation**: http://localhost:8000/redoc
- **Health Check**: http://localhost:8000/health

## Verification

### Test Installation

```bash
# 1. Check Python version
python --version
# Should show 3.9 or higher

# 2. Check packages installed
pip list | grep -E "(fastapi|sqlalchemy|openai)"

# 3. Run health check
curl http://localhost:8000/health

# 4. Run tests
pytest -v

# 5. Try CLI
python -m src.cli query --summary
```

### Verify Features

```bash
# 1. Test API endpoints
bash scripts/test_api.sh

# 2. Test sample queries
python scripts/sample_queries.py

# 3. Test file upload (if you have a sample W9)
curl -X POST http://localhost:8000/w9/upload \
  -F "file=@path/to/sample_w9.pdf"
```

## Troubleshooting

### Common Issues

#### Issue: `command not found: python`
**Solution:**
```bash
# Try python3 instead
python3 --version

# Or create alias
alias python=python3
```

#### Issue: `ModuleNotFoundError`
**Solution:**
```bash
# Ensure virtual environment is activated
source venv/bin/activate  # Linux/macOS
venv\Scripts\activate     # Windows

# Reinstall dependencies
pip install -r requirements.txt
pip install -e .
```

#### Issue: `OpenAI API key not set`
**Solution:**
```bash
# Check .env file exists
ls -la .env

# Verify key is set
grep OPENAI_API_KEY .env

# If missing, copy from example and edit
cp .env.example .env
nano .env
```

#### Issue: `Database connection error`
**Solution:**
```bash
# For SQLite (default)
python -m src.cli db --init

# For PostgreSQL
# Check if PostgreSQL is running
sudo systemctl status postgresql

# Check connection
psql -h localhost -U w9user -d w9_analyzer
```

#### Issue: `Permission denied` (Linux/macOS)
**Solution:**
```bash
# Make scripts executable
chmod +x scripts/*.py scripts/*.sh

# Or run with python
python scripts/generate_sample_data.py
```

#### Issue: `Port already in use`
**Solution:**
```bash
# Find process using port 8000
lsof -ti:8000  # Linux/macOS
netstat -ano | findstr :8000  # Windows

# Kill process or use different port
uvicorn src.api.main:app --port 8001
```

### Getting Help

1. **Check logs**
   ```bash
   # Application logs
   tail -f w9_analyzer.log
   
   # Docker logs
   docker-compose logs -f w9-analyzer
   ```

2. **Enable debug mode**
   ```bash
   # In .env file
   LOG_LEVEL=DEBUG
   API_DEBUG=true
   ```

3. **Review documentation**
   - [README.md](README.md) - Main documentation
   - [ARCHITECTURE.md](ARCHITECTURE.md) - System architecture
   - [DEPLOYMENT.md](DEPLOYMENT.md) - Deployment guide

4. **Open an issue**
   - Include error messages
   - Include steps to reproduce
   - Include system information

## Next Steps

After successful installation:

1. **Read the documentation**
   - [README.md](README.md) for overview
   - [QUICKSTART.md](QUICKSTART.md) for quick guide
   - [ARCHITECTURE.md](ARCHITECTURE.md) for deep dive

2. **Try the examples**
   ```bash
   # Generate and query sample data
   python scripts/generate_sample_data.py -n 50
   python scripts/sample_queries.py
   ```

3. **Explore the API**
   - Visit http://localhost:8000/docs
   - Try different endpoints
   - Test with sample files

4. **Run the tests**
   ```bash
   make test
   # or
   pytest -v --cov=src
   ```

5. **Customize for your needs**
   - Adjust configuration in `.env`
   - Modify models if needed
   - Add custom queries

## Uninstallation

### Standard Installation
```bash
# 1. Deactivate virtual environment
deactivate

# 2. Remove virtual environment
rm -rf venv

# 3. Remove database (optional)
rm -f w9_data.db

# 4. Remove logs (optional)
rm -f w9_analyzer.log

# 5. Remove repository
cd ..
rm -rf w9-analyzer
```

### Docker Installation
```bash
# 1. Stop and remove containers
docker-compose down -v

# 2. Remove images
docker rmi w9-analyzer:latest

# 3. Remove repository
cd ..
rm -rf w9-analyzer
```

## Support

For additional help:
- Read [TROUBLESHOOTING](README.md#troubleshooting) section
- Check [GitHub Issues](repository-url/issues)
- Review test files for usage examples

---

**Installation complete! You're ready to analyze W9 forms with AI.**

