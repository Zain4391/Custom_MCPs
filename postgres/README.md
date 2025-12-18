# PostgreSQL MCP Server

A Model Context Protocol (MCP) server for connecting Claude to your PostgreSQL databases.

## Features

✅ **Multiple Database Support** - Connect to multiple PostgreSQL databases
✅ **Read-Only Safety** - Only SELECT queries allowed (no modifications)
✅ **Schema Inspection** - List tables, view schemas, relationships
✅ **Query Execution** - Run SELECT queries with results
✅ **Foreign Keys & Indexes** - View database relationships and indexes
✅ **Table Statistics** - Get row counts and table sizes
✅ **Query Timeout Protection** - Prevents long-running queries
✅ **Result Limiting** - Limits rows returned to prevent memory issues

## Installation

### 1. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment Variables

Create a `.env` file or set these environment variables:

```bash
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_USER=your_username
POSTGRES_PASSWORD=your_password
POSTGRES_DATABASES=db1,db2,db3  # Comma-separated list

# Optional settings
QUERY_TIMEOUT=30  # Query timeout in seconds (default: 30)
MAX_ROWS=1000     # Maximum rows to return (default: 1000)
```
## Additional testing:

```bash
$env:POSTGRES_HOST=localhost
$env:POSTGRES_PORT=5432
$env:POSTGRES_USER=your_username # default in Postgres is postgres
$env:POSTGRES_PASSWORD=your_password
$env:POSTGRES_DATABASES=<name of db1>, <name of db2>, ...
```

### 3. Configure Claude Desktop

Add this to your Claude Desktop config file:

**Mac:** `~/Library/Application Support/Claude/claude_desktop_config.json`
**Windows:** `%APPDATA%\Claude\claude_desktop_config.json`

```json
{
  "mcpServers": {
    "postgres": {
      "command": "<absolute_path>\\venv\\Scripts\\python.exe",
      "args": ["/absolute/path/to/postgres_mcp_server.py"],
      "env": {
        "POSTGRES_HOST": "localhost",
        "POSTGRES_PORT": "5432",
        "POSTGRES_USER": "your_username",
        "POSTGRES_PASSWORD": "your_password",
        "POSTGRES_DATABASES": "mydb1,mydb2,mydb3"
      }
    }
  }
}
```

### 4. Restart Claude Desktop

Completely quit and restart Claude Desktop for the changes to take effect.

## Security Best Practices

### 1. Create a Read-Only Database User

```sql
-- Create a read-only user
CREATE USER mcp_readonly WITH PASSWORD 'secure_password_here';

-- Grant connect permission
GRANT CONNECT ON DATABASE your_database TO mcp_readonly;

-- Grant usage on schema
GRANT USAGE ON SCHEMA public TO mcp_readonly;

-- Grant SELECT on all tables
GRANT SELECT ON ALL TABLES IN SCHEMA public TO mcp_readonly;

-- Grant SELECT on future tables
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT SELECT ON TABLES TO mcp_readonly;
```

### 2. Use Strong Passwords

Generate a strong password:
```bash
openssl rand -base64 32
```

### 3. Start with Dev/Staging

Test with non-production databases first before connecting to production.

### 4. Network Security

If connecting to remote databases:
- Use SSL/TLS connections
- Configure PostgreSQL `pg_hba.conf` appropriately
- Consider SSH tunneling for added security

## Available Tools

Once configured, Claude can use these tools:

### 1. list_databases
Lists all configured databases.

**Example:**
> "Show me all available databases"

### 2. list_tables
Lists all tables in a specific database.

**Example:**
> "What tables are in the mydb database?"

### 3. get_table_schema
Get detailed column information for a table.

**Example:**
> "Show me the schema for the users table in mydb"

### 4. query_database
Execute SELECT queries (read-only).

**Example:**
> "Query mydb: SELECT * FROM users WHERE created_at > '2024-01-01' LIMIT 10"

### 5. get_foreign_keys
View foreign key relationships for a table.

**Example:**
> "Show me all foreign keys for the orders table"

### 6. get_indexes
List all indexes on a table.

**Example:**
> "What indexes exist on the products table?"

### 7. get_table_stats
Get statistics about a table (row count, size).

**Example:**
> "How many rows are in the logs table and how much space does it use?"

## Example Usage

Once configured, you can ask Claude things like:

- "What tables are in my production database?"
- "Show me the schema for the users table"
- "How many active users do I have? Query: SELECT COUNT(*) FROM users WHERE status = 'active'"
- "What's the relationship between orders and customers tables?"
- "Generate TypeScript interfaces for my products table"
- "Find all tables that reference the users table"
- "What are the largest tables in my database?"

## Troubleshooting

### Connection Issues

If you can't connect to your database:

1. **Check credentials:**
   ```bash
   psql -h localhost -U your_user -d your_db
   ```

2. **Verify PostgreSQL is running:**
   ```bash
   pg_isready -h localhost -p 5432
   ```

3. **Check PostgreSQL logs:**
   - Linux: `/var/log/postgresql/`
   - Mac (Homebrew): `/usr/local/var/log/`

### Claude Desktop Not Recognizing the MCP

1. **Check config file location:**
   - Ensure you're editing the correct file
   - JSON must be valid (use a JSON validator)

2. **Check file paths:**
   - Use absolute paths, not relative paths
   - Verify the Python script exists at that location

3. **Check Python environment:**
   ```bash
   python --version  # Should be Python 3.7+
   pip list | grep psycopg2
   pip list | grep mcp
   ```

4. **View logs:**
   - Claude Desktop logs may show connection errors
   - Check the terminal/console output

### Query Errors

If queries fail:

1. **Verify read permissions:**
   ```sql
   SELECT * FROM information_schema.table_privileges 
   WHERE grantee = 'your_username';
   ```

2. **Check query syntax:**
   - Ensure it's a valid SELECT query
   - No forbidden keywords (INSERT, UPDATE, DELETE, etc.)

3. **Timeout issues:**
   - Increase QUERY_TIMEOUT if needed
   - Optimize slow queries

## Configuration Options

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| POSTGRES_HOST | localhost | Database host |
| POSTGRES_PORT | 5432 | Database port |
| POSTGRES_USER | postgres | Database user |
| POSTGRES_PASSWORD | (empty) | Database password |
| POSTGRES_DATABASES | postgres | Comma-separated database names |
| QUERY_TIMEOUT | 30 | Query timeout in seconds |
| MAX_ROWS | 1000 | Maximum rows to return |

## Multiple Databases Example

To connect to multiple databases:

```json
{
  "mcpServers": {
    "postgres-prod": {
      "command": "python",
      "args": ["/path/to/postgres_mcp_server.py"],
      "env": {
        "POSTGRES_HOST": "prod-db.example.com",
        "POSTGRES_USER": "readonly",
        "POSTGRES_PASSWORD": "prod_password",
        "POSTGRES_DATABASES": "production"
      }
    },
    "postgres-dev": {
      "command": "python",
      "args": ["/path/to/postgres_mcp_server.py"],
      "env": {
        "POSTGRES_HOST": "localhost",
        "POSTGRES_USER": "dev",
        "POSTGRES_PASSWORD": "dev_password",
        "POSTGRES_DATABASES": "development,testing"
      }
    }
  }
}
```

## Limitations

- **Read-only:** No INSERT, UPDATE, DELETE, or DDL operations
- **Result size:** Limited to MAX_ROWS (default 1000)
- **Query timeout:** Long queries are terminated after QUERY_TIMEOUT seconds
- **No binary data:** Binary columns may not display correctly
- **Schema support:** Currently optimized for 'public' schema

## Contributing

Feel free to submit issues or pull requests to improve this MCP server!

## License

MIT License - Feel free to use and modify as needed.