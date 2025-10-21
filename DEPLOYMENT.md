# Deployment Guide

Complete guide for deploying W9 Analyzer to production environments.

## Table of Contents

- [Prerequisites](#prerequisites)
- [Local Development](#local-development)
- [Docker Deployment](#docker-deployment)
- [Cloud Deployment](#cloud-deployment)
- [Production Checklist](#production-checklist)
- [Monitoring](#monitoring)
- [Backup & Recovery](#backup--recovery)

## Prerequisites

### Required

- Python 3.9 or higher
- OpenAI API key with GPT-4 access
- Database (SQLite for dev, PostgreSQL/MySQL for production)

### Optional

- Docker & Docker Compose (for containerized deployment)
- Reverse proxy (Nginx, Traefik) for production
- SSL certificate for HTTPS

## Local Development

### Quick Start

```bash
# 1. Clone and setup
git clone <repository-url>
cd w9-analyzer
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt
pip install -e .

# 3. Configure
cp .env.example .env
# Edit .env with your OpenAI API key

# 4. Initialize database
python -m src.cli db --init

# 5. Run
uvicorn src.api.main:app --reload
```

Visit http://localhost:8000/docs

## Docker Deployment

### Using Docker Compose (Recommended)

1. **Setup environment**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

2. **Start services**
   ```bash
   docker-compose up -d
   ```

3. **Initialize database**
   ```bash
   docker-compose exec w9-analyzer python -m src.cli db --init
   ```

4. **View logs**
   ```bash
   docker-compose logs -f w9-analyzer
   ```

5. **Access services**
   - API: http://localhost:8000
   - API Docs: http://localhost:8000/docs
   - pgAdmin: http://localhost:5050

### Using Docker Only

1. **Build image**
   ```bash
   docker build -t w9-analyzer:latest .
   ```

2. **Run container**
   ```bash
   docker run -d \
     --name w9-analyzer \
     -p 8000:8000 \
     -e OPENAI_API_KEY=your_key \
     -e DATABASE_URL=sqlite:///./w9_data.db \
     -v $(pwd)/w9_data.db:/app/w9_data.db \
     w9-analyzer:latest
   ```

## Cloud Deployment

### AWS Deployment

#### Option 1: EC2 + Docker

1. **Launch EC2 instance**
   - Choose Ubuntu 22.04 LTS
   - Instance type: t3.medium or larger
   - Configure security group (ports 80, 443, 22)

2. **Install Docker**
   ```bash
   sudo apt update
   sudo apt install -y docker.io docker-compose
   sudo usermod -aG docker ubuntu
   ```

3. **Deploy application**
   ```bash
   git clone <repository-url>
   cd w9-analyzer
   cp .env.example .env
   # Edit .env
   docker-compose up -d
   ```

4. **Setup Nginx reverse proxy**
   ```bash
   sudo apt install -y nginx certbot python3-certbot-nginx
   
   # Create Nginx config
   sudo nano /etc/nginx/sites-available/w9-analyzer
   ```
   
   ```nginx
   server {
       listen 80;
       server_name your-domain.com;
       
       location / {
           proxy_pass http://localhost:8000;
           proxy_set_header Host $host;
           proxy_set_header X-Real-IP $remote_addr;
       }
   }
   ```
   
   ```bash
   sudo ln -s /etc/nginx/sites-available/w9-analyzer /etc/nginx/sites-enabled/
   sudo systemctl restart nginx
   
   # Setup SSL
   sudo certbot --nginx -d your-domain.com
   ```

#### Option 2: ECS + Fargate

1. **Push Docker image to ECR**
   ```bash
   aws ecr create-repository --repository-name w9-analyzer
   docker tag w9-analyzer:latest <account-id>.dkr.ecr.<region>.amazonaws.com/w9-analyzer:latest
   docker push <account-id>.dkr.ecr.<region>.amazonaws.com/w9-analyzer:latest
   ```

2. **Create RDS PostgreSQL database**
   - Engine: PostgreSQL 15
   - Instance class: db.t3.micro or larger
   - Storage: 20 GB minimum

3. **Create ECS task definition** (task-definition.json)
   ```json
   {
     "family": "w9-analyzer",
     "networkMode": "awsvpc",
     "containerDefinitions": [{
       "name": "w9-analyzer",
       "image": "<ecr-image-url>",
       "portMappings": [{
         "containerPort": 8000,
         "protocol": "tcp"
       }],
       "environment": [
         {"name": "API_HOST", "value": "0.0.0.0"},
         {"name": "API_PORT", "value": "8000"}
       ],
       "secrets": [
         {"name": "OPENAI_API_KEY", "valueFrom": "arn:aws:secretsmanager:..."},
         {"name": "DATABASE_URL", "valueFrom": "arn:aws:secretsmanager:..."}
       ]
     }],
     "requiresCompatibilities": ["FARGATE"],
     "cpu": "512",
     "memory": "1024"
   }
   ```

4. **Create ECS service**
   ```bash
   aws ecs create-service \
     --cluster w9-analyzer-cluster \
     --service-name w9-analyzer-service \
     --task-definition w9-analyzer \
     --desired-count 2 \
     --launch-type FARGATE
   ```

### Google Cloud Platform

#### Cloud Run Deployment

1. **Enable APIs**
   ```bash
   gcloud services enable run.googleapis.com
   gcloud services enable sqladmin.googleapis.com
   ```

2. **Create Cloud SQL PostgreSQL instance**
   ```bash
   gcloud sql instances create w9-analyzer-db \
     --database-version=POSTGRES_15 \
     --tier=db-f1-micro \
     --region=us-central1
   ```

3. **Build and deploy**
   ```bash
   # Build container
   gcloud builds submit --tag gcr.io/PROJECT_ID/w9-analyzer
   
   # Deploy to Cloud Run
   gcloud run deploy w9-analyzer \
     --image gcr.io/PROJECT_ID/w9-analyzer \
     --platform managed \
     --region us-central1 \
     --allow-unauthenticated \
     --set-env-vars OPENAI_API_KEY=your_key \
     --add-cloudsql-instances PROJECT_ID:us-central1:w9-analyzer-db
   ```

### Azure Deployment

#### Azure Container Instances

1. **Create resource group**
   ```bash
   az group create --name w9-analyzer-rg --location eastus
   ```

2. **Create PostgreSQL database**
   ```bash
   az postgres server create \
     --resource-group w9-analyzer-rg \
     --name w9-analyzer-db \
     --location eastus \
     --admin-user dbadmin \
     --admin-password <password> \
     --sku-name B_Gen5_1
   ```

3. **Deploy container**
   ```bash
   az container create \
     --resource-group w9-analyzer-rg \
     --name w9-analyzer \
     --image w9analyzer/w9-analyzer:latest \
     --dns-name-label w9-analyzer \
     --ports 8000 \
     --environment-variables \
       OPENAI_API_KEY=your_key \
       DATABASE_URL=postgresql://...
   ```

## Production Checklist

### Security

- [ ] Use HTTPS/TLS (SSL certificate)
- [ ] Set `API_DEBUG=false`
- [ ] Use strong database passwords
- [ ] Store secrets in secret manager (AWS Secrets Manager, GCP Secret Manager, etc.)
- [ ] Enable firewall rules (restrict database access)
- [ ] Implement rate limiting
- [ ] Add authentication/authorization
- [ ] Encrypt sensitive data (TIN/SSN)
- [ ] Regular security updates

### Performance

- [ ] Use PostgreSQL or MySQL (not SQLite)
- [ ] Configure multiple Uvicorn workers
- [ ] Set up database connection pooling
- [ ] Implement caching (Redis)
- [ ] Use CDN for static assets
- [ ] Configure load balancer
- [ ] Enable gzip compression
- [ ] Optimize database indexes

### Reliability

- [ ] Configure health checks
- [ ] Set up automated backups
- [ ] Implement retry logic
- [ ] Add error monitoring (Sentry)
- [ ] Configure log aggregation
- [ ] Set up alerting
- [ ] Document disaster recovery plan
- [ ] Test backup restoration

### Monitoring

- [ ] Application metrics (Prometheus, Datadog)
- [ ] Log aggregation (ELK, CloudWatch)
- [ ] Uptime monitoring
- [ ] Performance monitoring (APM)
- [ ] Cost monitoring
- [ ] Set up dashboards

### Compliance

- [ ] Data retention policy
- [ ] GDPR compliance (if applicable)
- [ ] Audit logging
- [ ] Privacy policy
- [ ] Terms of service

## Monitoring

### Logging

Configure centralized logging:

**ELK Stack (Elasticsearch, Logstash, Kibana)**
```yaml
# docker-compose.override.yml
version: '3.8'
services:
  w9-analyzer:
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"
```

**CloudWatch (AWS)**
```bash
# Install CloudWatch agent
docker run -d \
  --log-driver=awslogs \
  --log-opt awslogs-region=us-east-1 \
  --log-opt awslogs-group=w9-analyzer \
  w9-analyzer:latest
```

### Metrics

**Prometheus + Grafana**

1. Add prometheus-fastapi-instrumentator to requirements.txt
2. Update main.py:
   ```python
   from prometheus_fastapi_instrumentator import Instrumentator
   
   Instrumentator().instrument(app).expose(app)
   ```

### Health Checks

The application includes a health check endpoint at `/health`:

```bash
curl http://localhost:8000/health
```

Configure monitoring:

**Docker Compose:**
```yaml
healthcheck:
  test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
  interval: 30s
  timeout: 10s
  retries: 3
```

**Kubernetes:**
```yaml
livenessProbe:
  httpGet:
    path: /health
    port: 8000
  initialDelaySeconds: 30
  periodSeconds: 10
```

## Backup & Recovery

### Database Backup

**PostgreSQL (Automated)**
```bash
# Create backup script
cat > /usr/local/bin/backup-w9-db.sh << 'EOF'
#!/bin/bash
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
pg_dump -h localhost -U w9user w9_analyzer | gzip > /backups/w9_$TIMESTAMP.sql.gz
# Keep only last 30 days
find /backups -name "w9_*.sql.gz" -mtime +30 -delete
EOF

chmod +x /usr/local/bin/backup-w9-db.sh

# Add to crontab (daily at 2 AM)
0 2 * * * /usr/local/bin/backup-w9-db.sh
```

**PostgreSQL (Cloud)**
- AWS RDS: Enable automated backups
- GCP Cloud SQL: Enable automatic backups
- Azure: Configure backup retention

### Restore from Backup

```bash
# Restore PostgreSQL database
gunzip -c backup.sql.gz | psql -h localhost -U w9user w9_analyzer
```

### File Backup

If storing uploaded files locally:

```bash
# Backup files to S3
aws s3 sync /app/temp_uploads s3://w9-analyzer-backups/uploads/

# Restore files from S3
aws s3 sync s3://w9-analyzer-backups/uploads/ /app/temp_uploads
```

## Scaling

### Horizontal Scaling

1. **Multiple API instances**
   ```yaml
   # docker-compose.yml
   services:
     w9-analyzer:
       deploy:
         replicas: 3
   ```

2. **Load balancer**
   - Nginx
   - AWS ALB
   - GCP Load Balancer

### Database Scaling

1. **Read replicas** for analytics queries
2. **Connection pooling** (PgBouncer)
3. **Database partitioning** by date/state

### Caching

```python
# Add Redis caching
import redis
from functools import lru_cache

redis_client = redis.Redis(host='localhost', port=6379)

@lru_cache(maxsize=1000)
def get_business_type_counts(state: str = None):
    # Cache expensive queries
    pass
```

## Troubleshooting

### Common Issues

**Issue: OpenAI API timeout**
- Increase timeout in OpenAI client
- Implement retry logic
- Check API key and credits

**Issue: Database connection errors**
- Verify DATABASE_URL
- Check database is running
- Verify network connectivity

**Issue: High memory usage**
- Reduce Uvicorn workers
- Optimize database queries
- Clear temp files regularly

**Issue: Slow API responses**
- Add database indexes
- Implement caching
- Optimize OpenAI API calls

### Support

For additional help:
- Check logs: `docker-compose logs -f`
- Run health check: `curl /health`
- Review [ARCHITECTURE.md](ARCHITECTURE.md)
- Open an issue on GitHub

## Maintenance

### Regular Tasks

- **Daily**: Check logs for errors
- **Weekly**: Review metrics and alerts
- **Monthly**: Update dependencies
- **Quarterly**: Review and test backups
- **Annually**: Security audit

### Updates

```bash
# Update dependencies
pip install --upgrade -r requirements.txt

# Rebuild Docker image
docker-compose build --no-cache

# Restart with zero downtime
docker-compose up -d --no-deps --build w9-analyzer
```

