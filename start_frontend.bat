@echo off
cd /d "D:\Quantized Finance\StockSavant-\"
echo 🌐 Opening StockSavant in browser...
start http://127.0.0.1:8080/stock_savant.html
python -m http.server 8080
pause