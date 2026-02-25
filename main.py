import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger as log

from app.router import router as email_router


app = FastAPI(
    title="SMTP AI Email Service",
    version="1.0.1",
    description="Сервис генерации и отправки писем через ИИ",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(
    email_router, 
    prefix="/email"
)

if __name__ == "__main__":
    log.info("Starting SMTP AI Email service")

    uvicorn.run(
        "main:app",
        host="127.0.0.1",
        port=8080,
        reload=True,
        log_level="info",
    )