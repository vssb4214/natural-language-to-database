#!/usr/bin/env python3
"""
Web Interface for AI Agent
Simple web interface for testing natural language to SQL queries
"""

import asyncio
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from ai_agent import AIAgent, SQLQueryRequest
import uvicorn
from config import WEB_CONFIG

app = FastAPI(title="AI Agent Web Interface", version="1.0.0")

# Global agent instance
agent_instance = None

# Templates
templates = Jinja2Templates(directory="templates")

@app.on_event("startup")
async def startup_event():
    """Initialize the AI agent on startup"""
    global agent_instance
    agent_instance = AIAgent()
    success = await agent_instance.initialize()
    
    if not success:
        raise Exception("Failed to initialize AI Agent")

@app.on_event("shutdown")
async def shutdown_event():
    """Clean up on shutdown"""
    global agent_instance
    if agent_instance:
        await agent_instance.close()

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Home page with query interface"""
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/query")
async def process_query(
    request: Request,
    query: str = Form(...),
    max_results: int = Form(100)
):
    """Process a natural language query"""
    try:
        # Create request object
        sql_request = SQLQueryRequest(
            query=query,
            max_results=max_results
        )
        
        # Process the query
        result = await agent_instance.process_query(query)
        
        # Format response
        response_data = {
            "success": result.success,
            "sql": result.sql,
            "data": result.data[:max_results] if result.data else None,
            "error": result.error,
            "execution_time": result.execution_time,
            "complexity": result.complexity.value if result.complexity else None,
            "row_count": len(result.data) if result.data else 0
        }
        
        return templates.TemplateResponse("results.html", {
            "request": request,
            "query": query,
            "result": response_data
        })
        
    except Exception as e:
        return templates.TemplateResponse("error.html", {
            "request": request,
            "error": str(e)
        })

@app.get("/schema")
async def get_schema(request: Request):
    """Get database schema information"""
    try:
        schema_info = await agent_instance.get_schema_info()
        return templates.TemplateResponse("schema.html", {
            "request": request,
            "schema": schema_info
        })
    except Exception as e:
        return templates.TemplateResponse("error.html", {
            "request": request,
            "error": str(e)
        })

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "agent_initialized": agent_instance.initialized if agent_instance else False
    }

if __name__ == "__main__":
    uvicorn.run(app, host=WEB_CONFIG["host"], port=WEB_CONFIG["port"])
