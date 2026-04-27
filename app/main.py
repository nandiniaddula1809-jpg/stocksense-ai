import os
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from app.database import init_db
from app.routes import auth, stocks, chat

app = FastAPI(
    title="StockSense AI",
    description="Intelligent Stock Market Assistant",
    version="1.0.0",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router)
app.include_router(stocks.router)
app.include_router(chat.router)

@app.on_event("startup")
def startup_event():
    """Initialize database on startup."""
    print("🚀 StockSense AI starting up...")
    init_db()
    print("✅ Database initialized")

@app.get("/api/health")
def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "StockSense AI"}

# In production, you would serve the built frontend here
# app.mount("/", StaticFiles(directory="frontend/dist", html=True), name="frontend")
