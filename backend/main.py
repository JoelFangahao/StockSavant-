import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import openai
from dotenv import load_dotenv
import yfinance as yf
from typing import List
from fastapi.middleware.cors import CORSMiddleware

load_dotenv()

app = FastAPI(title="StockSavant API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# 初始化 OpenAI 客户端（兼容 DeepSeek）
client = openai.OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com"
)

class StockRequest(BaseModel):
    symbol: str

def get_financial_data(symbol):
    """获取最近几个季度的关键财务数据"""
    stock = yf.Ticker(symbol)
    info = stock.info
    # 获取季度财报
    quarterly = stock.quarterly_financials
    if quarterly.empty:
        return None
    # 简化提取最近一季数据
    latest = quarterly.iloc[:, 0]
    return {
        "company_name": info.get("longName", symbol),
        "sector": info.get("sector", ""),
        "revenue": latest.get("Total Revenue", "N/A"),
        "gross_profit": latest.get("Gross Profit", "N/A"),
        "operating_income": latest.get("Operating Income", "N/A"),
        "net_income": latest.get("Net Income", "N/A"),
        "eps": info.get("trailingEps", "N/A"),
        "forward_pe": info.get("forwardPE", "N/A"),
        "price": info.get("currentPrice", "N/A"),
        "fifty_day_average": info.get("fiftyDayAverage", "N/A"),
        "two_hundred_day_average": info.get("twoHundredDayAverage", "N/A"),
    }

@app.post("/analyze")
async def analyze_stock(req: StockRequest):
    symbol = req.symbol.upper()
    data = get_financial_data(symbol)
    if not data:
        raise HTTPException(status_code=404, detail="无法获取财务数据")

    system_prompt = """你是一位专业、独立、有洞察力的美股分析师...（此处填入我们之前设计的完整风格提示词）"""
    user_prompt = f"请根据以下数据生成{data['company_name']}({symbol})的分析报告：\n{data}"

    try:
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.7,
            max_tokens=4096
        )
        report = response.choices[0].message.content
        return {"symbol": symbol, "report": report, "data": data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/financials/{symbol}")
async def get_financials(symbol: str):
    """返回最近4次季报的关键财务数据"""
    stock = yf.Ticker(symbol)
    quarterly = stock.quarterly_financials
    
    if quarterly.empty:
        raise HTTPException(status_code=404, detail="无法获取财报数据")
    
    # 取最近4列（最近4个季度）
    recent = quarterly.iloc[:, :4]
    
    financials = []
    num_quarters = min(4, len(recent.columns))
    for i in range(num_quarters):
        q_data = recent.iloc[:, i]
        financials.append({
            "quarter": str(q_data.name),
            "revenue": q_data.get("Total Revenue", "N/A"),
            "net_income": q_data.get("Net Income", "N/A"),
            "eps": q_data.get("Basic EPS", "N/A"),
            "gross_margin": (q_data.get("Gross Profit", 0) / q_data.get("Total Revenue", 1)) if q_data.get("Total Revenue") else None,
            "operating_margin": (q_data.get("Operating Income", 0) / q_data.get("Total Revenue", 1)) if q_data.get("Total Revenue") else None,
        })
    
    return {"symbol": symbol.upper(), "financials": financials}