@echo off
echo Starting Private Chatbot...
echo.

echo Checking if Ollama is running...
curl -s http://localhost:11434/api/tags >nul 2>&1
if %errorlevel% neq 0 (
    echo WARNING: Ollama is not running or not accessible at localhost:11434
    echo Please start Ollama and ensure you have a model installed (e.g., ollama pull llama2)
    echo.
)

echo Activating Python virtual environment...
cd backend
call private-chatbot-env\Scripts\activate.bat

echo Starting backend server...
start "Private Chatbot Backend" cmd /c "private-chatbot-env\Scripts\activate.bat && python main.py"

echo Waiting for backend to start...
timeout /t 3 /nobreak >nul

echo Starting frontend...
cd ..\frontend
start "Private Chatbot Frontend" cmd /c "npm start"

echo.
echo Private Chatbot is starting up!
echo Backend: http://localhost:8000
echo Frontend: http://localhost:3000
echo.
echo Press any key to shut down all services and exit...
pause >nul

echo.
echo Shutting down services...
taskkill /f /im python.exe >nul 2>&1
taskkill /f /im node.exe >nul 2>&1
echo All services stopped.
timeout /t 2 /nobreak >nul
