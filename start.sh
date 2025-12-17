#!/bin/bash

# Start Seolink Project
cd /Users/admin/HieuTo/Base/Seolink

echo "🚀 Starting Seolink..."

# Start Docker (PostgreSQL + pgAdmin)
echo "🐳 Starting Docker containers..."
docker-compose up -d

# Wait for DB to be ready
echo "⏳ Waiting for database..."
sleep 3

# Kill existing processes on ports
lsof -ti:8080 | xargs kill -9 2>/dev/null
lsof -ti:3002 | xargs kill -9 2>/dev/null

# Start Backend
echo "📡 Starting Backend (port 8080)..."
source .venv/bin/activate
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8080 &

# Wait for backend
sleep 2

# Start Frontend
echo "🎨 Starting Frontend (port 3002)..."
cd seo-dashboard
npm run dev &

echo ""
echo "✅ Seolink is running!"
echo "   Backend:  http://localhost:8080"
echo "   Frontend: http://localhost:3002"
echo "   pgAdmin:  http://localhost:5050"
echo ""
echo "Press Ctrl+C to stop all services"

wait
