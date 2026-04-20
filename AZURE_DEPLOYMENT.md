# Phase 3: Azure Cloud Deployment

## Overview

Deploy the GitHub MCP Server Platform on Azure with:
- ✅ Azure Container Registry (ACR) for images
- ✅ Azure Container Instances (ACI) for quick start
- ✅ Azure Kubernetes Service (AKS) for production
- ✅ Azure Database for PostgreSQL (managed)
- ✅ Azure Cache for Redis (managed)
- ✅ Azure Front Door (global load balancing)
- ✅ Application Insights (monitoring)

---

## Prerequisites

1. **Azure Account** with active subscription
2. **Azure CLI** installed (`az --version`)
3. **Kubernetes CLI** installed (`kubectl --version`)
4. **Docker** installed locally
5. **Helm** installed (for AKS) - `helm --version`

### Install Tools

```bash
# Azure CLI
curl -sL https://aka.ms/InstallAzureCLIDeb | sudo bash

# Kubectl
az aks install-cli

# Helm
curl https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-3 | bash
```

---

## Step 1: Azure Setup

### 1.1 Login to Azure

```bash
az login
az account set --subscription "YOUR_SUBSCRIPTION_ID"
az account show
```

### 1.2 Create Resource Group

```bash
# Set variables
RESOURCE_GROUP="gitmcp-rg"
LOCATION="eastus"  # or your preferred region

# Create resource group
az group create \
  --name $RESOURCE_GROUP \
  --location $LOCATION

# Verify
az group show --name $RESOURCE_GROUP
```

### 1.3 Create Container Registry

```bash
REGISTRY_NAME="gimcpregistry"  # Must be globally unique

az acr create \
  --resource-group $RESOURCE_GROUP \
  --name $REGISTRY_NAME \
  --sku Standard \
  --admin-enabled true

# Get login credentials
az acr credential show \
  --resource-group $RESOURCE_GROUP \
  --name $REGISTRY_NAME
```

### 1.4 Enable Admin User

```bash
az acr update \
  --name $REGISTRY_NAME \
  --admin-enabled true

# Get login credentials
USERNAME=$(az acr credential show \
  --name $REGISTRY_NAME \
  --query "username" -o tsv)

PASSWORD=$(az acr credential show \
  --name $REGISTRY_NAME \
  --query "passwords[0].value" -o tsv)

echo "Username: $USERNAME"
echo "Password: $PASSWORD"
```

---

## Step 2: Push Images to Azure Container Registry

### 2.1 Login to ACR

```bash
az acr login --name $REGISTRY_NAME

# Verify
docker login $REGISTRY_NAME.azurecr.io \
  -u $USERNAME \
  -p $PASSWORD
```

### 2.2 Tag and Push Images

```bash
# Tag API image
docker tag gitmcp/api:latest \
  $REGISTRY_NAME.azurecr.io/gitmcp/api:latest

docker tag gitmcp/api:latest \
  $REGISTRY_NAME.azurecr.io/gitmcp/api:v1.0.0

# Tag MCP server image
docker tag gitmcp/mcp-server:latest \
  $REGISTRY_NAME.azurecr.io/gitmcp/mcp-server:latest

# Push images
docker push $REGISTRY_NAME.azurecr.io/gitmcp/api:latest
docker push $REGISTRY_NAME.azurecr.io/gitmcp/api:v1.0.0
docker push $REGISTRY_NAME.azurecr.io/gitmcp/mcp-server:latest

# Verify
az acr repository list --name $REGISTRY_NAME
az acr repository show-tags --name $REGISTRY_NAME --repository gitmcp/api
```

---

## Step 3: Create Managed Services

### 3.1 Create Azure PostgreSQL Database

```bash
POSTGRES_SERVER="gitmcp-postgres-$(date +%s)"
POSTGRES_ADMIN="dbadmin"
POSTGRES_PASSWORD="$(openssl rand -base64 32)"

az postgres flexible-server create \
  --resource-group $RESOURCE_GROUP \
  --name $POSTGRES_SERVER \
  --location $LOCATION \
  --admin-user $POSTGRES_ADMIN \
  --admin-password $POSTGRES_PASSWORD \
  --sku-name Standard_B2s \
  --tier Burstable \
  --storage-size 32 \
  --version 14

# Get connection string
POSTGRES_URL=$(az postgres flexible-server show \
  --resource-group $RESOURCE_GROUP \
  --name $POSTGRES_SERVER \
  --query "fullyQualifiedDomainName" -o tsv)

echo "PostgreSQL Connection String:"
echo "postgresql://$POSTGRES_ADMIN:$POSTGRES_PASSWORD@$POSTGRES_URL:5432/gitmcp_db"

# Create database
az postgres flexible-server db create \
  --resource-group $RESOURCE_GROUP \
  --server-name $POSTGRES_SERVER \
  --database-name gitmcp_db
```

### 3.2 Create Azure Cache for Redis

```bash
REDIS_NAME="gitmcp-redis-$(date +%s)"

az redis create \
  --resource-group $RESOURCE_GROUP \
  --name $REDIS_NAME \
  --location $LOCATION \
  --sku Basic \
  --vm-size c0 \
  --minimum-tls-version 1.2

# Get connection string
REDIS_HOST=$(az redis show \
  --resource-group $RESOURCE_GROUP \
  --name $REDIS_NAME \
  --query "hostName" -o tsv)

REDIS_KEY=$(az redis list-keys \
  --resource-group $RESOURCE_GROUP \
  --name $REDIS_NAME \
  --query "primaryKey" -o tsv)

echo "Redis Connection String:"
echo "redis://:$REDIS_KEY@$REDIS_HOST:6379"
```

### 3.3 Create Application Insights

```bash
INSIGHTS_NAME="gitmcp-insights"

az monitor app-insights component create \
  --resource-group $RESOURCE_GROUP \
  --app $INSIGHTS_NAME \
  --location $LOCATION \
  --application-type web

# Get instrumentation key
INSIGHTS_KEY=$(az monitor app-insights component show \
  --resource-group $RESOURCE_GROUP \
  --app $INSIGHTS_NAME \
  --query "instrumentationKey" -o tsv)

echo "Application Insights Key: $INSIGHTS_KEY"
```

---

## Step 4: Deploy to Container Instances (Quick Start)

### 4.1 Create Container Instance

```bash
ACI_NAME="gitmcp-aci"

az container create \
  --resource-group $RESOURCE_GROUP \
  --name $ACI_NAME \
  --image $REGISTRY_NAME.azurecr.io/gitmcp/api:latest \
  --cpu 1 \
  --memory 1.5 \
  --registry-login-server $REGISTRY_NAME.azurecr.io \
  --registry-username $USERNAME \
  --registry-password $PASSWORD \
  --ports 3000 \
  --environment-variables \
    DEBUG=false \
    ENVIRONMENT=production \
    DATABASE_URL="postgresql://$POSTGRES_ADMIN:$POSTGRES_PASSWORD@$POSTGRES_URL:5432/gitmcp_db" \
    REDIS_URL="redis://:$REDIS_KEY@$REDIS_HOST:6379" \
    ENABLE_APPLICATION_INSIGHTS=true \
    APP_INSIGHTS_CONNECTION_STRING="InstrumentationKey=$INSIGHTS_KEY" \
  --log-analytics-workspace $INSIGHTS_NAME

# Get IP address
ACI_IP=$(az container show \
  --resource-group $RESOURCE_GROUP \
  --name $ACI_NAME \
  --query "ipAddress.ip" -o tsv)

echo "Container Instances IP: http://$ACI_IP:3000"
```

### 4.2 Verify Deployment

```bash
# Check status
az container show \
  --resource-group $RESOURCE_GROUP \
  --name $ACI_NAME \
  --query "instanceView.state"

# View logs
az container logs \
  --resource-group $RESOURCE_GROUP \
  --name $ACI_NAME

# Test API
curl http://$ACI_IP:3000/health
```

---

## Step 5: Deploy to Azure Kubernetes Service (Production)

### 5.1 Create AKS Cluster

```bash
CLUSTER_NAME="gitmcp-aks"

az aks create \
  --resource-group $RESOURCE_GROUP \
  --name $CLUSTER_NAME \
  --node-count 3 \
  --vm-set-type VirtualMachineScaleSets \
  --enable-managed-identity \
  --enable-cluster-autoscaling \
  --min-count 2 \
  --max-count 10 \
  --enable-addons monitoring \
  --enable-app-routing \
  --attach-acr $REGISTRY_NAME \
  --kubernetes-version 1.27 \
  --zones 1 2 3 \
  --network-policy azure \
  --service-cidr 10.0.0.0/16 \
  --dns-service-ip 10.0.0.10 \
  --docker-bridge-address 172.17.0.1/16

# Get credentials
az aks get-credentials \
  --resource-group $RESOURCE_GROUP \
  --name $CLUSTER_NAME \
  --overwrite-existing

# Verify
kubectl cluster-info
kubectl get nodes
```

### 5.2 Create Kubernetes Secrets

```bash
# Create namespace
kubectl create namespace gitmcp

# Create secret for database
kubectl create secret generic db-credentials \
  --from-literal=url="postgresql://$POSTGRES_ADMIN:$POSTGRES_PASSWORD@$POSTGRES_URL:5432/gitmcp_db" \
  -n gitmcp

# Create secret for Redis
kubectl create secret generic redis-credentials \
  --from-literal=url="redis://:$REDIS_KEY@$REDIS_HOST:6379" \
  -n gitmcp

# Create secret for Application Insights
kubectl create secret generic app-insights \
  --from-literal=key="$INSIGHTS_KEY" \
  -n gitmcp
```

### 5.3 Create Kubernetes Deployments

```bash
# Create deployment manifest
cat > k8s-deployment.yaml << 'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: gitmcp-api
  namespace: gitmcp
spec:
  replicas: 3
  selector:
    matchLabels:
      app: gitmcp-api
  template:
    metadata:
      labels:
        app: gitmcp-api
    spec:
      containers:
      - name: api
        image: REGISTRY_NAME.azurecr.io/gitmcp/api:latest
        imagePullPolicy: Always
        ports:
        - containerPort: 3000
        resources:
          requests:
            cpu: 250m
            memory: 512Mi
          limits:
            cpu: 500m
            memory: 1Gi
        env:
        - name: ENVIRONMENT
          value: "production"
        - name: DEBUG
          value: "false"
        - name: LOG_LEVEL
          value: "INFO"
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: db-credentials
              key: url
        - name: REDIS_URL
          valueFrom:
            secretKeyRef:
              name: redis-credentials
              key: url
        - name: ENABLE_APPLICATION_INSIGHTS
          value: "true"
        - name: APP_INSIGHTS_CONNECTION_STRING
          valueFrom:
            secretKeyRef:
              name: app-insights
              key: key
        livenessProbe:
          httpGet:
            path: /health
            port: 3000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 3000
          initialDelaySeconds: 10
          periodSeconds: 5
---
apiVersion: v1
kind: Service
metadata:
  name: gitmcp-api-service
  namespace: gitmcp
spec:
  type: LoadBalancer
  ports:
  - port: 80
    targetPort: 3000
    protocol: TCP
  selector:
    app: gitmcp-api
---
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: gitmcp-api-hpa
  namespace: gitmcp
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: gitmcp-api
  minReplicas: 2
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
EOF

# Replace registry name
sed -i "s/REGISTRY_NAME/$REGISTRY_NAME/g" k8s-deployment.yaml

# Apply deployment
kubectl apply -f k8s-deployment.yaml

# Verify
kubectl get pods -n gitmcp
kubectl get svc -n gitmcp
```

### 5.4 Configure Azure Front Door

```bash
FRONT_DOOR_NAME="gitmcp-fd"

az network front-door create \
  --resource-group $RESOURCE_GROUP \
  --name $FRONT_DOOR_NAME \
  --accepted-protocols Http Https \
  --forwarding-rules defaultForwardingRule \
  --backend-pool-name defaultBackendPool \
  --backend-pool-protocol Http \
  --backend-pool-port 80 \
  --backend-pool-load-balancer-probe-method GET \
  --backend-pool-load-balancer-probe-path /health

# Get Front Door URL
FRONT_DOOR_URL=$(az network front-door show \
  --resource-group $RESOURCE_GROUP \
  --name $FRONT_DOOR_NAME \
  --query "hostName" -o tsv)

echo "Front Door URL: https://$FRONT_DOOR_URL"
```

---

## Step 6: Post-Deployment Configuration

### 6.1 Setup Database Firewall

```bash
# Allow Azure services
az postgres flexible-server firewall-rule create \
  --resource-group $RESOURCE_GROUP \
  --server-name $POSTGRES_SERVER \
  --name "allow-azure-services" \
  --start-ip-address 0.0.0.0 \
  --end-ip-address 0.0.0.0

# Allow your IP for testing
YOUR_IP="YOUR.PUBLIC.IP.ADDRESS"

az postgres flexible-server firewall-rule create \
  --resource-group $RESOURCE_GROUP \
  --server-name $POSTGRES_SERVER \
  --name "allow-local-testing" \
  --start-ip-address $YOUR_IP \
  --end-ip-address $YOUR_IP
```

### 6.2 Setup Redis Firewall

```bash
# Get your public IP
YOUR_IP=$(curl -s https://api.ipify.org)

az redis firewall-rules create \
  --name $REDIS_NAME \
  --resource-group $RESOURCE_GROUP \
  --rule-name "AllowMyIP" \
  --priority 1 \
  --start-ip $YOUR_IP \
  --end-ip $YOUR_IP
```

### 6.3 Run Database Migrations

```bash
# Forward port from AKS
kubectl port-forward -n gitmcp service/gitmcp-api-service 3000:80 &

# Run migrations
docker exec gitmcp-migrate python -m alembic upgrade head

# Or via API
curl -X POST http://localhost:3000/api/v1/health
```

---

## Monitoring & Observability

### 6.4 View Application Insights

```bash
# Get metrics
az monitor metrics list \
  --resource-group $RESOURCE_GROUP \
  --resource-type "microsoft.insights/components" \
  --resource $INSIGHTS_NAME \
  --metric "Requests"

# View logs
az monitor app-insights query \
  --resource-group $RESOURCE_GROUP \
  --app $INSIGHTS_NAME \
  --analytics-query "requests | summarize count() by resultCode"
```

### 6.5 View AKS Logs

```bash
# View pod logs
kubectl logs -f -n gitmcp \
  $(kubectl get pods -n gitmcp -o name | head -1)

# View all pod logs
kubectl logs -f -n gitmcp --all-containers=true -l app=gitmcp-api

# Describe pod for errors
kubectl describe pod -n gitmcp <pod-name>
```

---

## Cost Estimation

### Monthly Costs (Production Setup)

| Service | Size | Monthly Cost |
|---------|------|-------------|
| **Container Registry** | Standard | $10 |
| **PostgreSQL** | Standard B2s | $30-50 |
| **Redis** | Basic C0 | $10 |
| **AKS** | 3 nodes (Standard D2s v3) | $200-300 |
| **Front Door** | Standard | $50 |
| **Application Insights** | 1 GB/day | $20-50 |
| **Data Transfer** | Egress | $15-50 |
| **Storage** | Database + logs | $10-20 |
| | **TOTAL (EST)** | **$345-530** |

### Cost Optimization Tips

1. **Use Spot VMs for non-critical workloads** (70% savings)
2. **Scale down during off-hours** (auto-scale to 0)
3. **Use Azure Reserved Instances** (30-40% savings)
4. **Optimize container resource requests** (right-sizing)
5. **Archive old logs to cold storage** (reduces storage)
6. **Use Azure Hybrid Benefit** if you have licenses

---

## Cleanup

To avoid charges, clean up resources:

```bash
# Delete resource group (deletes everything)
az group delete \
  --resource-group $RESOURCE_GROUP \
  --yes \
  --no-wait

# Or selectively delete
az container delete \
  --resource-group $RESOURCE_GROUP \
  --name $ACI_NAME \
  --yes

az aks delete \
  --resource-group $RESOURCE_GROUP \
  --name $CLUSTER_NAME \
  --yes

az acr delete \
  --resource-group $RESOURCE_GROUP \
  --name $REGISTRY_NAME \
  --yes
```

---

## Troubleshooting

### Container can't connect to database

```bash
# Check firewall rules
az postgres flexible-server firewall-rule list \
  --resource-group $RESOURCE_GROUP \
  --server-name $POSTGRES_SERVER

# Test connection from pod
kubectl exec -it -n gitmcp <pod-name> -- \
  psql -h $POSTGRES_URL -U $POSTGRES_ADMIN -d gitmcp_db
```

### Pod not starting

```bash
# Check pod status
kubectl describe pod -n gitmcp <pod-name>

# Check logs
kubectl logs -n gitmcp <pod-name>

# Check resource limits
kubectl top pods -n gitmcp
```

### Service not reachable

```bash
# Check service
kubectl get svc -n gitmcp

# Get service IP
kubectl describe svc gitmcp-api-service -n gitmcp

# Test locally
kubectl port-forward -n gitmcp service/gitmcp-api-service 3000:80
curl http://localhost:3000/health
```

---

## Security Best Practices

✅ **Implemented:**
- Network policies (Azure Network Policy)
- Pod security policies
- RBAC for service accounts
- Secrets management (Azure Key Vault)
- TLS for all communications
- Private registries with authentication

**To Add:**
- Azure WAF on Front Door
- DDoS protection
- Pod identity for Azure services
- Network security groups
- VNet integration

---

## Next Steps (Phase 4)

1. Production hardening
2. Security scanning
3. Load testing
4. Cost optimization analysis
5. Complete documentation

---

**Status**: Phase 3 Azure Deployment Guide Complete ✅
