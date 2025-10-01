#!/usr/bin/env python3
"""
AI Agent with LangChain Integration
Simplified version that works reliably with ClickHouse
"""

import os
import json
import asyncio
from typing import Dict, List, Any, Optional, Union, Callable
from dataclasses import dataclass, field
from datetime import datetime, date
from enum import Enum
import logging

import clickhouse_connect
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser, JsonOutputParser
from langchain_ollama import OllamaLLM
from pydantic import BaseModel, Field
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse

from config import OLLAMA_CONFIG, WEB_CONFIG, DATABASE_CONFIG
from movie_demo import MovieDatabaseManager

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ToolType(Enum):
    SQL_GENERATOR = "sql_generator"
    SCHEMA_DISCOVERY = "schema_discovery"
    DATA_ANALYZER = "data_analyzer"
    GIT_TABLE_MANAGER = "git_table_manager"
    ROUTING_ENGINE = "routing_engine"

class QueryComplexity(Enum):
    SIMPLE = "simple"
    MODERATE = "moderate"
    COMPLEX = "complex"
    ADVANCED = "advanced"

@dataclass
class TableInfo:
    name: str
    columns: List[Dict[str, Any]]
    engine: str
    primary_key: Optional[str] = None
    foreign_keys: List[Dict[str, str]] = field(default_factory=list)

@dataclass
class QueryResult:
    success: bool
    data: Optional[List[Dict[str, Any]]] = None
    sql: Optional[str] = None
    error: Optional[str] = None
    execution_time: Optional[float] = None
    complexity: Optional[QueryComplexity] = None

class SQLQueryRequest(BaseModel):
    query: str = Field(..., description="Natural language query")
    context: Optional[Dict[str, Any]] = Field(None, description="Additional context")
    max_results: Optional[int] = Field(100, description="Maximum number of results")

class SQLQueryResponse(BaseModel):
    success: bool
    sql: Optional[str] = None
    data: Optional[List[Dict[str, Any]]] = None
    error: Optional[str] = None
    execution_time: Optional[float] = None
    complexity: Optional[str] = None

class AIAgent:
    def __init__(self):
        self.llm = None
        self.db_manager = None
        self.tool_registry: Dict[ToolType, Callable] = {}
        self.schema_cache: Dict[str, TableInfo] = {}
        self.initialized = False
        
    async def initialize(self) -> bool:
        """Initialize the AI agent with all components"""
        try:
            # Initialize LLM
            self.llm = OllamaLLM(
                model=OLLAMA_CONFIG["model"],
                base_url=OLLAMA_CONFIG["base_url"],
                temperature=OLLAMA_CONFIG["temperature"]
            )
            
            # Initialize database manager
            self.db_manager = MovieDatabaseManager()
            await self.db_manager.initialize()
            
            # Register tools
            self._register_tools()
            
            # Load schema information
            await self._load_schema_info()
            
            self.initialized = True
            logger.info("AI Agent initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize AI Agent: {e}")
            return False
    
    def _register_tools(self):
        """Register all available tools"""
        self.tool_registry = {
            ToolType.SQL_GENERATOR: self._generate_sql,
            ToolType.SCHEMA_DISCOVERY: self._discover_schema,
            ToolType.DATA_ANALYZER: self._analyze_data,
            ToolType.GIT_TABLE_MANAGER: self._manage_git_tables,
            ToolType.ROUTING_ENGINE: self._route_query
        }
    
    async def _load_schema_info(self):
        """Load database schema information"""
        try:
            if self.db_manager and self.db_manager.client:
                # Get table information
                tables_result = self.db_manager.client.query("SHOW TABLES")
                tables = [row[0] for row in tables_result.result_rows]
                
                for table_name in tables:
                    # Get column information
                    columns_result = self.db_manager.client.query(f"DESCRIBE {table_name}")
                    columns = []
                    
                    for row in columns_result.result_rows:
                        columns.append({
                            "name": row[0],
                            "type": row[1],
                            "default": row[2] if len(row) > 2 else None,
                            "comment": row[3] if len(row) > 3 else None
                        })
                    
                    # Get table engine
                    engine_result = self.db_manager.client.query(f"SHOW CREATE TABLE {table_name}")
                    engine_info = engine_result.result_rows[0][0] if engine_result.result_rows else ""
                    
                    self.schema_cache[table_name] = TableInfo(
                        name=table_name,
                        columns=columns,
                        engine="MergeTree"  # Default for ClickHouse
                    )
                
                logger.info(f"Loaded schema for {len(tables)} tables")
                
        except Exception as e:
            logger.error(f"Failed to load schema info: {e}")
    
    async def process_query(self, query: str, context: Optional[Dict[str, Any]] = None) -> QueryResult:
        """Process a natural language query and return results"""
        if not self.initialized:
            return QueryResult(success=False, error="Agent not initialized")
        
        try:
            # Route the query to appropriate tool
            complexity = self._assess_complexity(query)
            
            # Generate SQL using the routing engine
            sql_result = await self.tool_registry[ToolType.ROUTING_ENGINE](query, context)
            
            if not sql_result.get("success", False):
                return QueryResult(
                    success=False, 
                    error=sql_result.get("error", "Failed to generate SQL"),
                    complexity=complexity
                )
            
            sql = sql_result["sql"]
            
            # Execute the query
            start_time = datetime.now()
            data = await self._execute_sql(sql)
            execution_time = (datetime.now() - start_time).total_seconds()
            
            return QueryResult(
                success=True,
                data=data,
                sql=sql,
                execution_time=execution_time,
                complexity=complexity
            )
            
        except Exception as e:
            logger.error(f"Query processing failed: {e}")
            return QueryResult(success=False, error=str(e))
    
    def _assess_complexity(self, query: str) -> QueryComplexity:
        """Assess the complexity of a natural language query"""
        query_lower = query.lower()
        
        # Simple queries
        if any(word in query_lower for word in ["show", "list", "get", "find"]):
            if "where" not in query_lower and "join" not in query_lower:
                return QueryComplexity.SIMPLE
        
        # Complex queries
        if any(word in query_lower for word in ["join", "group by", "having", "subquery"]):
            return QueryComplexity.COMPLEX
        
        # Advanced queries
        if any(word in query_lower for word in ["window", "cte", "recursive", "pivot"]):
            return QueryComplexity.ADVANCED
        
        return QueryComplexity.MODERATE
    
    async def _generate_sql(self, query: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Generate SQL from natural language using LLM"""
        try:
            # Build schema context
            schema_context = self._build_schema_context()
            
            prompt = ChatPromptTemplate.from_messages([
                ("system", f"""You are a SQL expert. Generate ClickHouse SQL queries from natural language.

Database Schema:
{schema_context}

Rules:
1. Use ClickHouse syntax
2. Return ONLY the SQL query, no explanations
3. Use proper table and column names from the schema
4. Handle date/time functions appropriately
5. Use LIMIT for large result sets
6. Be precise with data types

Example:
User: "Show me all movies from 2020"
SQL: SELECT * FROM movies WHERE year = 2020 LIMIT 100"""),
                ("human", "Generate SQL for: {query}")
            ])
            
            chain = prompt | self.llm | StrOutputParser()
            sql = await chain.ainvoke({"query": query})
            
            # Clean up the SQL
            sql = sql.strip()
            if sql.startswith("```sql"):
                sql = sql[6:]
            if sql.endswith("```"):
                sql = sql[:-3]
            sql = sql.strip()
            
            return {"success": True, "sql": sql}
            
        except Exception as e:
            logger.error(f"SQL generation failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def _discover_schema(self, query: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Discover relevant schema information for a query"""
        try:
            # Analyze query to find relevant tables
            relevant_tables = []
            query_lower = query.lower()
            
            for table_name, table_info in self.schema_cache.items():
                if table_name.lower() in query_lower:
                    relevant_tables.append(table_info)
                else:
                    # Check if any column names match
                    for column in table_info.columns:
                        if column["name"].lower() in query_lower:
                            relevant_tables.append(table_info)
                            break
            
            return {
                "success": True,
                "relevant_tables": [
                    {
                        "name": table.name,
                        "columns": table.columns,
                        "engine": table.engine
                    }
                    for table in relevant_tables
                ]
            }
            
        except Exception as e:
            logger.error(f"Schema discovery failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def _analyze_data(self, query: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Analyze data patterns and provide insights"""
        try:
            # This is a placeholder for data analysis
            # In a real implementation, you might run statistical queries
            return {
                "success": True,
                "insights": [
                    "Data analysis feature not fully implemented",
                    "Would analyze patterns, trends, and anomalies"
                ]
            }
            
        except Exception as e:
            logger.error(f"Data analysis failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def _manage_git_tables(self, query: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Manage Git-based table operations"""
        try:
            # This is a placeholder for Git table management
            return {
                "success": True,
                "message": "Git table management not implemented in this demo"
            }
            
        except Exception as e:
            logger.error(f"Git table management failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def _route_query(self, query: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Route query to appropriate processing pipeline"""
        try:
            # First discover relevant schema
            schema_result = await self._discover_schema(query, context)
            
            # Then generate SQL
            sql_result = await self._generate_sql(query, context)
            
            return sql_result
            
        except Exception as e:
            logger.error(f"Query routing failed: {e}")
            return {"success": False, "error": str(e)}
    
    def _build_schema_context(self) -> str:
        """Build a string representation of the database schema"""
        if not self.schema_cache:
            return "No schema information available"
        
        schema_text = ""
        for table_name, table_info in self.schema_cache.items():
            schema_text += f"\nTable: {table_name}\n"
            schema_text += f"Engine: {table_info.engine}\n"
            schema_text += "Columns:\n"
            
            for column in table_info.columns:
                schema_text += f"  - {column['name']}: {column['type']}\n"
            
            schema_text += "\n"
        
        return schema_text
    
    async def _execute_sql(self, sql: str) -> List[Dict[str, Any]]:
        """Execute SQL query and return results"""
        try:
            if not self.db_manager or not self.db_manager.client:
                raise Exception("Database not connected")
            
            result = self.db_manager.client.query(sql)
            
            # Convert result to list of dictionaries
            columns = [desc[0] for desc in result.column_names]
            data = []
            
            for row in result.result_rows:
                row_dict = {}
                for i, value in enumerate(row):
                    # Handle different data types
                    if isinstance(value, (datetime, date)):
                        row_dict[columns[i]] = value.isoformat()
                    else:
                        row_dict[columns[i]] = value
                data.append(row_dict)
            
            return data
            
        except Exception as e:
            logger.error(f"SQL execution failed: {e}")
            raise e
    
    async def get_schema_info(self) -> Dict[str, Any]:
        """Get current schema information"""
        return {
            "tables": [
                {
                    "name": table.name,
                    "columns": table.columns,
                    "engine": table.engine
                }
                for table in self.schema_cache.values()
            ]
        }
    
    async def close(self):
        """Clean up resources"""
        if self.db_manager:
            await self.db_manager.close()

# FastAPI app for web interface
app = FastAPI(title="AI Agent - Natural Language to SQL", version="1.0.0")

# Global agent instance
agent_instance = None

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

@app.post("/query", response_model=SQLQueryResponse)
async def process_natural_language_query(request: SQLQueryRequest):
    """Process a natural language query and return SQL results"""
    try:
        result = await agent_instance.process_query(request.query, request.context)
        
        return SQLQueryResponse(
            success=result.success,
            sql=result.sql,
            data=result.data[:request.max_results] if result.data else None,
            error=result.error,
            execution_time=result.execution_time,
            complexity=result.complexity.value if result.complexity else None
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/schema")
async def get_schema():
    """Get database schema information"""
    try:
        schema_info = await agent_instance.get_schema_info()
        return JSONResponse(content=schema_info)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "agent_initialized": agent_instance.initialized if agent_instance else False,
        "timestamp": datetime.now().isoformat()
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=WEB_CONFIG["host"], port=WEB_CONFIG["port"])
