#!/usr/bin/env python3
"""
System Design AI - Startup Script
Run this script to start the FastAPI server
"""

import sys
import os
import uvicorn

# Add the backend directory to the Python path
backend_dir = os.path.join(os.path.dirname(__file__), 'backend')
sys.path.insert(0, backend_dir)

if __name__ == "__main__":
    print("🚀 Starting System Design AI Server...")
    print("📍 Server will be available at: http://localhost:8000")
    print("📝 Logs will be written to: logs/system_design_ai.log")
    print("🌐 Frontend available at: frontend/index.html")
    print("-" * 50)
    
    # Import and run the FastAPI app
    from main import app
    uvicorn.run(app, host="0.0.0.0", port=8000)
