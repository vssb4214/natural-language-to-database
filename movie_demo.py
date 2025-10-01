#!/usr/bin/env python3
"""
Movie Database Demo
Creates and manages a sample movie database for the AI agent demo
"""

import asyncio
import clickhouse_connect
from typing import List, Dict, Any, Optional
import logging
from config import DATABASE_CONFIG

logger = logging.getLogger(__name__)

class MovieDatabaseManager:
    def __init__(self):
        self.client = None
        self.database_name = DATABASE_CONFIG["database"]
        
    async def initialize(self) -> bool:
        """Initialize database connection and create demo tables"""
        try:
            # Connect to ClickHouse
            self.client = clickhouse_connect.get_client(
                host=DATABASE_CONFIG["host"],
                port=DATABASE_CONFIG["port"],
                database=self.database_name
            )
            
            # Test connection
            self.client.command("SELECT 1")
            logger.info("Connected to ClickHouse successfully")
            
            # Create demo tables
            await self._create_demo_tables()
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize database: {e}")
            return False
    
    async def _create_demo_tables(self):
        """Create demo movie database tables"""
        try:
            # Create movies table
            movies_table_sql = """
            CREATE TABLE IF NOT EXISTS movies (
                id UInt32,
                title String,
                year UInt16,
                genre String,
                director String,
                rating Float32,
                runtime UInt16,
                budget UInt64,
                revenue UInt64,
                created_at DateTime DEFAULT now()
            ) ENGINE = MergeTree()
            ORDER BY id
            """
            
            self.client.command(movies_table_sql)
            logger.info("Created movies table")
            
            # Create actors table
            actors_table_sql = """
            CREATE TABLE IF NOT EXISTS actors (
                id UInt32,
                name String,
                birth_year UInt16,
                nationality String,
                created_at DateTime DEFAULT now()
            ) ENGINE = MergeTree()
            ORDER BY id
            """
            
            self.client.command(actors_table_sql)
            logger.info("Created actors table")
            
            # Create movie_actors table (many-to-many relationship)
            movie_actors_table_sql = """
            CREATE TABLE IF NOT EXISTS movie_actors (
                movie_id UInt32,
                actor_id UInt32,
                role String,
                created_at DateTime DEFAULT now()
            ) ENGINE = MergeTree()
            ORDER BY (movie_id, actor_id)
            """
            
            self.client.command(movie_actors_table_sql)
            logger.info("Created movie_actors table")
            
            # Insert sample data
            await self._insert_sample_data()
            
        except Exception as e:
            logger.error(f"Failed to create demo tables: {e}")
            raise e
    
    async def _insert_sample_data(self):
        """Insert sample movie data"""
        try:
            # Check if data already exists
            count_result = self.client.query("SELECT COUNT(*) FROM movies")
            if count_result.result_rows[0][0] > 0:
                logger.info("Sample data already exists, skipping insertion")
                return
            
            # Sample movies data
            movies_data = [
                (1, "The Shawshank Redemption", 1994, "Drama", "Frank Darabont", 9.3, 142, 25000000, 28800000),
                (2, "The Godfather", 1972, "Crime", "Francis Ford Coppola", 9.2, 175, 6000000, 287000000),
                (3, "The Dark Knight", 2008, "Action", "Christopher Nolan", 9.0, 152, 185000000, 1004558444),
                (4, "Pulp Fiction", 1994, "Crime", "Quentin Tarantino", 8.9, 154, 8000000, 213928762),
                (5, "Forrest Gump", 1994, "Drama", "Robert Zemeckis", 8.8, 142, 55000000, 677387716),
                (6, "Inception", 2010, "Sci-Fi", "Christopher Nolan", 8.8, 148, 160000000, 836836967),
                (7, "The Matrix", 1999, "Sci-Fi", "Lana Wachowski", 8.7, 136, 63000000, 463517383),
                (8, "Goodfellas", 1990, "Crime", "Martin Scorsese", 8.7, 146, 25000000, 46836194),
                (9, "The Lord of the Rings: The Fellowship of the Ring", 2001, "Fantasy", "Peter Jackson", 8.8, 178, 93000000, 871530324),
                (10, "Fight Club", 1999, "Drama", "David Fincher", 8.8, 139, 63000000, 100853753)
            ]
            
            # Insert movies
            self.client.insert("movies", movies_data, column_names=[
                "id", "title", "year", "genre", "director", "rating", "runtime", "budget", "revenue"
            ])
            
            # Sample actors data
            actors_data = [
                (1, "Morgan Freeman", 1937, "American"),
                (2, "Tim Robbins", 1958, "American"),
                (3, "Marlon Brando", 1924, "American"),
                (4, "Al Pacino", 1940, "American"),
                (5, "Christian Bale", 1974, "British"),
                (6, "Heath Ledger", 1979, "Australian"),
                (7, "John Travolta", 1954, "American"),
                (8, "Samuel L. Jackson", 1948, "American"),
                (9, "Tom Hanks", 1956, "American"),
                (10, "Leonardo DiCaprio", 1974, "American")
            ]
            
            # Insert actors
            self.client.insert("actors", actors_data, column_names=[
                "id", "name", "birth_year", "nationality"
            ])
            
            # Sample movie_actors data
            movie_actors_data = [
                (1, 1, "Narrator"),
                (1, 2, "Andy Dufresne"),
                (2, 3, "Don Vito Corleone"),
                (2, 4, "Michael Corleone"),
                (3, 5, "Bruce Wayne"),
                (3, 6, "Joker"),
                (4, 7, "Vincent Vega"),
                (4, 8, "Jules Winnfield"),
                (5, 9, "Forrest Gump"),
                (6, 10, "Dom Cobb")
            ]
            
            # Insert movie_actors
            self.client.insert("movie_actors", movie_actors_data, column_names=[
                "movie_id", "actor_id", "role"
            ])
            
            logger.info("Inserted sample data successfully")
            
        except Exception as e:
            logger.error(f"Failed to insert sample data: {e}")
            raise e
    
    async def get_table_info(self, table_name: str) -> Optional[Dict[str, Any]]:
        """Get information about a specific table"""
        try:
            # Get table structure
            describe_result = self.client.query(f"DESCRIBE {table_name}")
            columns = []
            
            for row in describe_result.result_rows:
                columns.append({
                    "name": row[0],
                    "type": row[1],
                    "default": row[2] if len(row) > 2 else None,
                    "comment": row[3] if len(row) > 3 else None
                })
            
            # Get row count
            count_result = self.client.query(f"SELECT COUNT(*) FROM {table_name}")
            row_count = count_result.result_rows[0][0]
            
            return {
                "name": table_name,
                "columns": columns,
                "row_count": row_count
            }
            
        except Exception as e:
            logger.error(f"Failed to get table info for {table_name}: {e}")
            return None
    
    async def execute_query(self, sql: str) -> List[Dict[str, Any]]:
        """Execute a SQL query and return results"""
        try:
            result = self.client.query(sql)
            
            # Convert result to list of dictionaries
            columns = [desc[0] for desc in result.column_names]
            data = []
            
            for row in result.result_rows:
                row_dict = {}
                for i, value in enumerate(row):
                    row_dict[columns[i]] = value
                data.append(row_dict)
            
            return data
            
        except Exception as e:
            logger.error(f"Query execution failed: {e}")
            raise e
    
    async def close(self):
        """Close database connection"""
        if self.client:
            self.client.close()
            logger.info("Database connection closed")

async def setup_demo_database():
    """Setup the demo database with sample data"""
    manager = MovieDatabaseManager()
    
    try:
        success = await manager.initialize()
        if success:
            print("Demo database setup completed successfully!")
            return manager
        else:
            print("Failed to setup demo database")
            return None
    except Exception as e:
        print(f"Error setting up demo database: {e}")
        return None

if __name__ == "__main__":
    # Run the demo database setup
    asyncio.run(setup_demo_database())
