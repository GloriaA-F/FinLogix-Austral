#!/bin/bash
set -euo pipefail
exec > >(tee /var/log/finlogix-userdata.log) 2>&1
echo "Iniciando configuracion FinLogix..."
dnf update -y
dnf install -y docker jq
systemctl enable --now docker

ACCOUNT_ID="778416760264"
REGION="us-east-1"
ECR="$ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com"

# Obtener secretos desde Parameter Store
JWT_SECRET=$(aws ssm get-parameter --name /FinLogix/JWT_SECRET --with-decryption --region "$REGION" --query 'Parameter.Value' --output text)
DEMO_USER=$(aws ssm get-parameter --name /FinLogix/DEMO_USER --with-decryption --region "$REGION" --query 'Parameter.Value' --output text)
DEMO_PASSWORD=$(aws ssm get-parameter --name /FinLogix/DEMO_PASSWORD --with-decryption --region "$REGION" --query 'Parameter.Value' --output text)

# Guardar variables protegidas
install -d -m 700 /opt/finlogix
umask 077
cat > /opt/finlogix/backend.env <<EOF
JWT_SECRET=$JWT_SECRET
DEMO_USER=$DEMO_USER
DEMO_PASSWORD=$DEMO_PASSWORD
EOF
chmod 600 /opt/finlogix/backend.env
unset JWT_SECRET DEMO_USER DEMO_PASSWORD

# Acceso a ECR
aws ecr get-login-password --region "$REGION" | docker login --username AWS --password-stdin "$ECR"

# Descargar imágenes
docker pull "$ECR/finlogix-backend:latest"
docker pull "$ECR/finlogix-frontend:latest"

# Red interna y contenedores
docker network create finlogix-net || true

docker run -d \
  --name finlogix-api \
  --restart unless-stopped \
  --network finlogix-net \
  --network-alias backend \
  -p 8000:8000 \
  --env-file /opt/finlogix/backend.env \
  "$ECR/finlogix-backend:latest"

docker run -d \
  --name finlogix-web \
  --restart unless-stopped \
  --network finlogix-net \
  -p 80:80 \
  "$ECR/finlogix-frontend:latest"
echo "FinLogix desplegado correctamente"
docker ps