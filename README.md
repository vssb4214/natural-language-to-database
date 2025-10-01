# Natural Language to Database

An AI-powered system that converts natural language queries into SQL and executes them against a ClickHouse database. Features intelligent query processing, schema discovery, and a web interface.

## Features

- **Natural Language Processing**: Convert plain English to SQL queries
- **Intelligent Query Routing**: Automatically assess query complexity and route appropriately
- **Schema Discovery**: Automatically discover and understand database structure
- **Web Interface**: User-friendly web interface for testing queries
- **ClickHouse Integration**: Optimized for ClickHouse database
- **Ollama Integration**: Uses local Ollama LLM for query generation
- **Sample Database**: Includes movie database with sample data

## Quick Start

### Prerequisites

1. **ClickHouse**: Install and run ClickHouse locally
   ```bash
   # Install ClickHouse (macOS with Homebrew)
   brew install clickhouse
   
   # Start ClickHouse
   clickhouse server
   ```

2. **Ollama**: Install and run Ollama locally
   ```bash
   # Install Ollama
   curl -fsSL https://ollama.ai/install.sh | sh
   
   # Start Ollama
   ollama serve
   
   # Pull a model
   ollama pull llama2
   ```

3. **Python Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

### Running the Application

1. **Setup Demo Database**:
   ```bash
   python movie_demo.py
   ```

2. **Run Interactive Demo**:
   ```bash
   python demo.py
   ```

3. **Start Web Interface**:
   ```bash
   python web_interface.py
   ```
   Then open http://localhost:8000 in your browser

4. **Start API Server**:
   ```bash
   python ai_agent.py
   ```

## Usage

### Interactive Demo

The interactive demo provides a command-line interface for testing queries:

```bash
python demo.py
```

Example queries you can try:
- "Show me all movies"
- "Find movies from 1994"
- "Show me the highest rated movies"
- "What are the most profitable movies?"
- "Find movies directed by Christopher Nolan"

### Web Interface

The web interface provides a user-friendly way to test queries:

1. Start the web server: `python web_interface.py`
2. Open http://localhost:8000 in your browser
3. Enter natural language queries in the text area
4. View generated SQL and results

### API Usage

The system provides a REST API for programmatic access:

```python
import requests

# Process a natural language query
response = requests.post("http://localhost:8000/query", json={
    "query": "Show me all movies from 1994",
    "max_results": 50
})

result = response.json()
print(f"SQL: {result['sql']}")
print(f"Results: {result['data']}")
```

## Database Schema

The demo includes a movie database with three tables:

### Movies Table
- `id`: Movie ID
- `title`: Movie title
- `year`: Release year
- `genre`: Movie genre
- `director`: Director name
- `rating`: IMDB rating
- `runtime`: Runtime in minutes
- `budget`: Production budget
- `revenue`: Box office revenue

### Actors Table
- `id`: Actor ID
- `name`: Actor name
- `birth_year`: Birth year
- `nationality`: Actor nationality

### Movie Actors Table
- `movie_id`: Reference to movies table
- `actor_id`: Reference to actors table
- `role`: Character name

## Configuration

Configure the system using environment variables:

```bash
# Database configuration
export CLICKHOUSE_HOST=localhost
export CLICKHOUSE_PORT=8123
export CLICKHOUSE_DATABASE=default

# Ollama configuration
export OLLAMA_MODEL=llama2
export OLLAMA_BASE_URL=http://localhost:11434
export OLLAMA_TEMPERATURE=0.1

# Web server configuration
export WEB_HOST=0.0.0.0
export WEB_PORT=8000
export WEB_DEBUG=false
```

## Architecture

The system uses a modular architecture:

1. **AI Agent**: Core query processing engine
2. **Tool Registry**: Pluggable tools for different operations
3. **Schema Discovery**: Automatic database schema analysis
4. **Query Router**: Intelligent query complexity assessment
5. **Web Interface**: User-friendly frontend
6. **API Server**: RESTful API for programmatic access

## Query Processing Pipeline

1. **Input**: Natural language query
2. **Complexity Assessment**: Determine query complexity level
3. **Schema Discovery**: Find relevant tables and columns
4. **SQL Generation**: Use LLM to generate SQL
5. **Query Execution**: Execute against ClickHouse
6. **Result Formatting**: Format and return results

## Error Handling

The system gracefully handles:
- Invalid natural language queries
- SQL generation failures
- Database connection issues
- Query execution errors
- Schema discovery problems

## Development

### Adding New Tools

1. Create a new tool function
2. Register it in the tool registry
3. Add appropriate routing logic

### Extending Schema Discovery

1. Modify the `_load_schema_info` method
2. Add custom schema analysis logic
3. Update the schema context building

### Customizing Query Generation

1. Modify the LLM prompts in `_generate_sql`
2. Add domain-specific query patterns
3. Implement custom SQL validation

## Files

- `ai_agent.py`: Main AI agent with query processing
- `movie_demo.py`: Demo database setup and management
- `demo.py`: Interactive command-line demo
- `web_interface.py`: Web interface server
- `config.py`: Configuration management
- `templates/`: HTML templates for web interface
- `requirements.txt`: Python dependencies
- `README.md`: This documentation

## License

This is a demo application for educational purposes.
