@echo off
cd /d "D:\Quantized Finance\StockSavant-\backend"
call venv\Scripts\activate
echo 🚀 Starting StockSavant Backend...
python -m uvicorn main:app --reload
pause