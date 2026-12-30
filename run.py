"""
Employee Health Intelligence Platform - Server Runner
Run with: python run.py
"""
import sys
import uvicorn
from app.core.config import settings
from app.core.database import init_db

def main():
    print("=" * 70)
    print("  EMPLOYEE HEALTH INTELLIGENCE PLATFORM")
    print("=" * 70)
    print(f"  * Project:     {settings.PROJECT_NAME}")
    print(f"  * Database:    {settings.DATABASE_URL.split('@')[-1] if '@' in settings.DATABASE_URL else settings.DATABASE_URL}")
    print(f"  * Gemini Model:{settings.GEMINI_MODEL} (RPM: {settings.GEMINI_RPM_LIMIT})")
    print("=" * 70)
    
    print("\n[1/2] Initializing database & clinical guidelines tables...")
    try:
        init_db()
        print("      -> Database initialized successfully!")
    except Exception as e:
        print(f"      -> Warning during DB initialization: {e}")

    print("\n[2/2] Starting Web Server on http://127.0.0.1:8080 ...")
    print("      * Executive Dashboard:  http://127.0.0.1:8080")
    print("      * Board Report:         http://127.0.0.1:8080/report")
    print("      * API Documentation:    http://127.0.0.1:8080/docs")
    print("=" * 70)
    print("Press CTRL+C to stop the server.\n")

    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=8080,
        reload=False
    )

if __name__ == "__main__":
    main()
