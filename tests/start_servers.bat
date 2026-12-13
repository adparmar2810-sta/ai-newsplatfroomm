@"
@echo off
TITLE AI News Platform - Launcher
COLOR 0A
echo ==============================================
echo    AI News Platform - Server Launcher
echo ==============================================
echo.
echo [1/2] Starting Backend (FastAPI)...
start "AI-Backend" cmd /k "cd /d C:\Users\ASUS\ai_news_platform && venv\Scripts\activate && python run.py"
echo Waiting 4 seconds for backend to initialize...
timeout /t 4 /nobreak >nul
echo [2/2] Starting Frontend (Streamlit)...
start "AI-Frontend" cmd /k "cd /d C:\Users\ASUS\ai_news_platform && venv\Scripts\activate && streamlit run dashboard/streamlit_app.py"
echo.
echo ==============================================
echo ✅ Servers are starting!
echo.
echo 🌐 Backend:  http://localhost:8000
echo 🌐 Frontend: http://localhost:8501
echo.
echo Close this window to stop the launcher.
echo (The servers will keep running in their own windows)
echo ==============================================
pause
"@ | Out-File -FilePath .\start_servers.bat -Encoding ascii