#!/usr/bin/env python3
"""
AI Agent Demo
Demonstrates the enhanced AI agent with custom tooling integration
"""

import asyncio
import json
from datetime import datetime
from ai_agent import AIAgent, ToolType
from movie_demo import setup_demo_database

async def demo_ai_agent():
    """Demonstrate AI agent features"""
    
    print("="*80)
    print("AI AGENT - NATURAL LANGUAGE TO SQL DEMO")
    print("="*80)
    print()
    
    # Initialize the AI agent
    print("Initializing AI Agent...")
    agent = AIAgent()
    
    if not await agent.initialize():
        print("Failed to initialize AI Agent")
        return
    
    print("AI Agent initialized successfully!")
    print()
    
    # Demo 1: Available Tools
    print("DEMO 1: Available Tools")
    print("-" * 50)
    
    try:
        print("Available Tools:")
        for tool_type in agent.tool_registry.keys():
            print(f"  • {tool_type.value}")
        print()
    except Exception as e:
        print(f"Tools demo failed: {e}")
        print()
    
    # Demo 2: Query Processing
    print("DEMO 2: Intelligent Query Processing")
    print("-" * 50)
    
    demo_queries = [
        "Show me all movies",  # Simple query
        "Find movies from 1994",  # With WHERE clause
        "Show me the highest rated movies",  # With ORDER BY
        "What are the most profitable movies?",  # Complex query
        "Find movies directed by Christopher Nolan"  # Text search
    ]
    
    for i, query in enumerate(demo_queries, 1):
        print(f"\nQuery {i}: {query}")
        print("-" * 40)
        
        try:
            result = await agent.process_query(query)
            
            if result.success:
                print(f"SQL Generated: {result.sql}")
                print(f"Complexity: {result.complexity.value}")
                print(f"Execution Time: {result.execution_time:.3f}s")
                print(f"Results: {len(result.data) if result.data else 0} rows")
                
                # Show first few results
                if result.data and len(result.data) > 0:
                    print("\nFirst few results:")
                    for j, row in enumerate(result.data[:3]):
                        print(f"  {j+1}. {row}")
                    if len(result.data) > 3:
                        print(f"  ... and {len(result.data) - 3} more rows")
            else:
                print(f"Error: {result.error}")
                
        except Exception as e:
            print(f"Query failed: {e}")
        
        print()
    
    # Demo 3: Schema Information
    print("DEMO 3: Schema Discovery")
    print("-" * 50)
    
    try:
        schema_info = await agent.get_schema_info()
        print("Database Schema:")
        for table in schema_info["tables"]:
            print(f"\nTable: {table['name']}")
            print(f"Engine: {table['engine']}")
            print("Columns:")
            for column in table["columns"]:
                print(f"  - {column['name']}: {column['type']}")
    except Exception as e:
        print(f"Schema discovery failed: {e}")
    
    print()
    
    # Demo 4: Interactive Mode
    print("DEMO 4: Interactive Query Mode")
    print("-" * 50)
    print("Enter your natural language queries (type 'exit' to quit)")
    print("Example queries:")
    print("  - Show me all movies from 2000s")
    print("  - Find the longest movies")
    print("  - What movies have the highest budget?")
    print()
    
    while True:
        try:
            user_query = input("Enter query: ").strip()
            
            if user_query.lower() in ['exit', 'quit', 'q']:
                break
            
            if not user_query:
                continue
            
            print(f"\nProcessing: {user_query}")
            result = await agent.process_query(user_query)
            
            if result.success:
                print(f"SQL: {result.sql}")
                print(f"Results ({len(result.data) if result.data else 0} rows):")
                
                if result.data:
                    for i, row in enumerate(result.data[:5]):  # Show first 5 rows
                        print(f"  {i+1}. {row}")
                    if len(result.data) > 5:
                        print(f"  ... and {len(result.data) - 5} more rows")
                else:
                    print("  No data returned")
            else:
                print(f"Error: {result.error}")
            
            print()
            
        except KeyboardInterrupt:
            print("\nExiting interactive mode...")
            break
        except Exception as e:
            print(f"Error: {e}")
            print()
    
    # Cleanup
    await agent.close()
    print("\nDemo completed!")

async def main():
    """Main function"""
    print("Setting up demo database...")
    db_manager = await setup_demo_database()
    
    if not db_manager:
        print("Failed to setup demo database. Please ensure ClickHouse is running.")
        return
    
    print("Starting AI Agent demo...")
    await demo_ai_agent()
    
    # Cleanup database connection
    await db_manager.close()

if __name__ == "__main__":
    asyncio.run(main())
