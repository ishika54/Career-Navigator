import os
import subprocess
import sys

def main():
    print("=== Starting Career Navigator Project Setup ===")
    
    # 1. Initialize Database
    try:
        from database.db_manager import init_db
        init_db()
        print("[✓] SQLite Database initialized successfully.")
    except Exception as e:
        print(f"[✗] Failed to initialize database: {e}")
    
    # 2. Check dependencies
    print("\nTo set up your virtual environment and install packages, please run:")
    print("  python -m venv venv")
    print("  .\\venv\\Scripts\\activate  (on Windows)")
    print("  pip install -r requirements.txt")
    print("\nMake sure to add your GEMINI_API_KEY in the D:\\career-navigator\\.env file.")
    print("==============================================")

if __name__ == "__main__":
    main()
