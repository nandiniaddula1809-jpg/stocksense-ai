import uvicorn
import os
from app.database import init_db

if __name__ == "__main__":
    # Ensure database is initialized
    init_db()
    
    # Start the server
    print("🚀 Starting StockSense AI Backend...")
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
