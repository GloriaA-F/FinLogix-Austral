
import os
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel

app = FastAPI(
    title="LogixPay-API",
    description="API de liquidaciones y trazabilidad FinLogix Austral",
    version="1.0.0"
)

security = HTTPBearer()

JWT_SECRET = os.environ.get("JWT_SECRET")
DEMO_USER = os.environ.get("DEMO_USER")
DEMO_PASSWORD = os.environ.get("DEMO_PASSWORD")

if not all([JWT_SECRET, DEMO_USER, DEMO_PASSWORD]):
    raise RuntimeError("Faltan variables de entorno de seguridad")


class LoginRequest(BaseModel):
    username: str
    password: str


def verify_token(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    try:
        payload = jwt.decode(
            credentials.credentials,
            JWT_SECRET,
            algorithms=["HS256"]
        )
        return payload
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=401,
            detail="Token inválido o expirado"
        )


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "LogixPay-API"
    }


@app.post("/api/v1/auth/login")
def login(data: LoginRequest):
    if (
        data.username != DEMO_USER
        or data.password != DEMO_PASSWORD
    ):
        raise HTTPException(
            status_code=401,
            detail="Credenciales incorrectas"
        )

    expiration = datetime.now(timezone.utc) + timedelta(minutes=30)

    token = jwt.encode(
        {
            "sub": data.username,
            "exp": expiration
        },
        JWT_SECRET,
        algorithm="HS256"
    )

    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": 1800
    }


@app.get("/api/v1/liquidaciones")
def liquidaciones(user=Depends(verify_token)):
    return {
        "mensaje": "Consulta autorizada",
        "usuario": user["sub"],
        "liquidaciones": [
            {
                "id": "LQ-001",
                "transportista": "Transportes Austral",
                "estado": "Pendiente"
            },
            {
                "id": "LQ-002",
                "transportista": "Logistica del Sur",
                "estado": "Pagada"
            }
        ]
    }
