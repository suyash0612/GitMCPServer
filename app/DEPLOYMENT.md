# Production Deployment Guide

This guide covers deploying the GitHub Repository Q&A MCP Server to production environments.

## Overview

The server can be deployed in several ways:

1. **Local Development** - Single machine, local use
2. **Self-Hosted** - Your own server (AWS EC2, etc.)
3. **Serverless** - AWS Lambda, Google Cloud Run, etc.
4. **Container** - Docker on any cloud platform

## Deployment Options

### Option 1: Local Development (Recommended for Testing)

```bash
# Clone repository
git clone <repo>
cd github-repo-qa-mcp

# Install dependencies
pip install -r requirements.txt

# Run interactive CLI
python cli.py

# Or run server directly
python mcp-github-server.py
```

### Option 2: Docker Deployment

#### Dockerfile

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    git \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY mcp-github-server.py .
COPY cli.py .

# Expose port for API
EXPOSE 3000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:3000/health')"

# Run server
CMD ["python", "mcp-github-server.py"]
```

#### Build and Run

```bash
# Build image
docker build -t github-repo-qa-mcp:latest .

# Run container
docker run -d \
  --name github-mcp \
  -p 3000:3000 \
  -v ~/.ssh:/root/.ssh:ro \
  -e GITHUB_TOKEN=${GITHUB_TOKEN} \
  github-repo-qa-mcp:latest

# View logs
docker logs -f github-mcp
```

### Option 3: AWS Lambda (Serverless)

#### 1. Create Lambda Function

```python
# lambda_handler.py
import json
import asyncio
from mcp_github_server import (
    generate_config,
    fetch_github_repo_info,
    clone_and_analyze_repo
)

async def configure_repo_handler(event):
    """Lambda handler for repository configuration"""
    try:
        body = json.loads(event.get('body', '{}'))
        repo_url = body.get('repo_url')
        platform = body.get('platform', 'claude-code')
        
        # Validate repo
        repo_info = fetch_github_repo_info(repo_url)
        if "error" in repo_info:
            return {
                'statusCode': 400,
                'body': json.dumps({'error': repo_info['error']})
            }
        
        # Generate config
        config = generate_config(repo_url, platform)
        
        return {
            'statusCode': 200,
            'body': json.dumps(config, default=str)
        }
    except Exception as e:
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }

def lambda_handler(event, context):
    """Main Lambda handler"""
    return asyncio.run(configure_repo_handler(event))
```

#### 2. Package Dependencies

```bash
# Create deployment package
pip install -r requirements.txt -t package/
cp mcp-github-server.py package/
cp lambda_handler.py package/
cd package && zip -r ../lambda-deployment.zip . && cd ..

# Upload to Lambda
aws lambda create-function \
  --function-name github-repo-qa-mcp \
  --runtime python3.11 \
  --role arn:aws:iam::YOUR_ACCOUNT:role/lambda-role \
  --handler lambda_handler.lambda_handler \
  --zip-file fileb://lambda-deployment.zip \
  --timeout 300 \
  --memory-size 512
```

#### 3. Create API Gateway

```bash
# Create REST API
aws apigateway create-rest-api \
  --name github-repo-qa-mcp \
  --description "GitHub Repository Q&A Configuration API"

# Create resource and method
# Configure to invoke your Lambda function
```

### Option 4: Google Cloud Run

#### 1. Create main.py for Cloud Run

```python
from flask import Flask, request, jsonify
import asyncio
from mcp_github_server import (
    generate_config,
    fetch_github_repo_info
)

app = Flask(__name__)

@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'healthy'})

@app.route('/configure', methods=['POST'])
def configure():
    try:
        data = request.get_json()
        repo_url = data.get('repo_url')
        platform = data.get('platform', 'claude-code')
        
        # Validate
        repo_info = fetch_github_repo_info(repo_url)
        if "error" in repo_info:
            return jsonify({'error': repo_info['error']}), 400
        
        # Configure
        config = generate_config(repo_url, platform)
        return jsonify(config)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/analyze', methods=['POST'])
def analyze():
    try:
        data = request.get_json()
        repo_url = data.get('repo_url')
        
        repo_info = fetch_github_repo_info(repo_url)
        return jsonify(repo_info)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 8080)))
```

#### 2. Create Dockerfile for Cloud Run

```dockerfile
FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y git && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt flask gunicorn

COPY . .

CMD exec gunicorn --bind :$PORT --workers 1 --threads 8 main:app
```

#### 3. Deploy to Cloud Run

```bash
gcloud builds submit --tag gcr.io/PROJECT_ID/github-repo-qa-mcp

gcloud run deploy github-repo-qa-mcp \
  --image gcr.io/PROJECT_ID/github-repo-qa-mcp \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars GITHUB_TOKEN=${GITHUB_TOKEN}
```

### Option 5: Azure Container Instances

```bash
# Create resource group
az group create --name github-mcp-rg --location eastus

# Build and push to ACR
az acr build --registry mymcpregistry --image github-repo-qa-mcp:latest .

# Deploy container
az container create \
  --resource-group github-mcp-rg \
  --name github-mcp-container \
  --image mymcpregistry.azurecr.io/github-repo-qa-mcp:latest \
  --ports 3000 \
  --environment-variables GITHUB_TOKEN=${GITHUB_TOKEN}
```

## Database Setup (Production)

Replace in-memory storage with PostgreSQL:

```python
# db.py
import psycopg2
from psycopg2.extras import RealDictCursor
import os

class RepoDatabase:
    def __init__(self):
        self.conn = psycopg2.connect(
            dbname=os.getenv('DB_NAME'),
            user=os.getenv('DB_USER'),
            password=os.getenv('DB_PASSWORD'),
            host=os.getenv('DB_HOST'),
            port=os.getenv('DB_PORT', 5432)
        )
    
    def create_tables(self):
        with self.conn.cursor() as cur:
            cur.execute('''
                CREATE TABLE IF NOT EXISTS repo_configs (
                    repo_id VARCHAR(12) PRIMARY KEY,
                    repo_url TEXT NOT NULL,
                    api_key VARCHAR(255) UNIQUE NOT NULL,
                    platform VARCHAR(50),
                    tools_available TEXT[],
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            self.conn.commit()
    
    def save_config(self, repo_id, config):
        with self.conn.cursor() as cur:
            cur.execute('''
                INSERT INTO repo_configs 
                (repo_id, repo_url, api_key, platform, tools_available)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (repo_id) DO UPDATE SET
                    repo_url = EXCLUDED.repo_url,
                    platform = EXCLUDED.platform
            ''', (
                repo_id,
                config['repo_url'],
                config['api_key'],
                config['platform'],
                config['tools_available']
            ))
            self.conn.commit()
    
    def get_config(self, repo_id):
        with self.conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute('SELECT * FROM repo_configs WHERE repo_id = %s', (repo_id,))
            return cur.fetchone()
```

## Environment Variables

```bash
# .env
# GitHub
GITHUB_TOKEN=ghp_xxxxx  # For private repo access
GITHUB_API_URL=https://api.github.com

# Database (if using PostgreSQL)
DB_HOST=localhost
DB_PORT=5432
DB_NAME=github_mcp
DB_USER=postgres
DB_PASSWORD=secure_password

# Server
SERVER_PORT=3000
SERVER_HOST=0.0.0.0
LOG_LEVEL=INFO

# Security
API_KEY_SECRET=your_secret_key_for_hashing
ALLOWED_ORIGINS=http://localhost:3000,https://your-domain.com

# Optional: Vector DB for enhanced Q&A
PINECONE_API_KEY=pk_xxxxx
PINECONE_INDEX_NAME=github-repos

# Optional: LLM API
OPENAI_API_KEY=sk_xxxxx
```

## Monitoring & Logging

```python
# monitoring.py
import logging
from pythonjsonlogger import jsonlogger
import time

# JSON logging
logger = logging.getLogger()
logHandler = logging.StreamHandler()
formatter = jsonlogger.JsonFormatter()
logHandler.setFormatter(formatter)
logger.addHandler(logHandler)

# Metrics
from prometheus_client import Counter, Histogram, start_http_server

config_requests = Counter('config_requests_total', 'Total configuration requests')
config_duration = Histogram('config_request_duration_seconds', 'Configuration duration')
api_key_validations = Counter('api_key_validations_total', 'API key validations')

# Start metrics server
start_http_server(8000)
```

## Backup & Recovery

```bash
# PostgreSQL backup
pg_dump -h localhost -U postgres github_mcp > backup-$(date +%Y%m%d).sql

# Restore
psql -h localhost -U postgres github_mcp < backup-20240101.sql

# S3 backup (AWS)
aws s3 cp backup-latest.sql s3://my-bucket/backups/
```

## Security Checklist

- [ ] Enable HTTPS/TLS
- [ ] Implement rate limiting
- [ ] Add API authentication
- [ ] Hash API keys before storage
- [ ] Validate all inputs
- [ ] Implement CORS properly
- [ ] Use environment variables for secrets
- [ ] Enable audit logging
- [ ] Regular security audits
- [ ] Keep dependencies updated

## Performance Optimization

1. **Caching**
   ```python
   from functools import lru_cache
   
   @lru_cache(maxsize=128)
   def fetch_github_repo_info(repo_url: str):
       # Cached for 1 hour
       pass
   ```

2. **Connection Pooling**
   ```python
   from psycopg2 import pool
   
   connection_pool = pool.SimpleConnectionPool(
       1, 20, database="github_mcp", user="postgres"
   )
   ```

3. **Async Operations**
   ```python
   import asyncio
   
   async def parallel_analysis(repo_urls):
       tasks = [fetch_github_repo_info(url) for url in repo_urls]
       return await asyncio.gather(*tasks)
   ```

## Troubleshooting Deployment

**502 Bad Gateway**
- Check application logs
- Verify port binding
- Check database connectivity

**Timeout errors**
- Increase timeout settings
- Optimize slow queries
- Add caching layer

**High memory usage**
- Implement memory limits
- Add garbage collection
- Profile memory usage

---

For additional help, see README.md or contact support.
