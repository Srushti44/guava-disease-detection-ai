import uvicorn
from app.database.db import init_db

if __name__ == "__main__":
    # Ensure database is initialized before starting
    print("Initializing Guava History Database...")
    init_db()
    
    print("Starting GuavaMD Backend on http://localhost:8000")
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
