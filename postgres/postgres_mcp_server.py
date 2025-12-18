#!/usr/bin/env python3
"""
PostgreSQL MCP Server
A Model Context Protocol server for querying PostgreSQL databases.
"""

import asyncio
import json
import os
import sys
from typing import Any, Sequence
import logging

try:
    import psycopg2
    from psycopg2 import sql
    from psycopg2.extras import RealDictCursor
except ImportError:
    print("Error: psycopg2 not installed. Install with: pip install psycopg2-binary", file=sys.stderr)
    sys.exit(1)

try:
    from mcp.server import Server
    from mcp.types import Tool, TextContent, ImageContent, EmbeddedResource
    import mcp.server.stdio
except ImportError:
    print("Error: mcp not installed. Install with: pip install mcp", file=sys.stderr)
    sys.exit(1)

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("postgres-mcp")

# Database configuration from environment variables
DB_HOST = os.getenv("POSTGRES_HOST", "localhost")
DB_PORT = int(os.getenv("POSTGRES_PORT", "5432"))
DB_USER = os.getenv("POSTGRES_USER", "postgres")
DB_PASSWORD = os.getenv("POSTGRES_PASSWORD", "")
DB_NAMES = os.getenv("POSTGRES_DATABASES", "postgres").split(",")

# Query timeout in seconds
QUERY_TIMEOUT = int(os.getenv("QUERY_TIMEOUT", "30"))
MAX_ROWS = int(os.getenv("MAX_ROWS", "1000"))

class PostgresConnection:
    """Manages PostgreSQL connections"""
    
    def __init__(self, host: str, port: int, user: str, password: str):
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.connections = {}
    
    def get_connection(self, database: str):
        """Get or create a connection to a specific database"""
        try:
            conn = psycopg2.connect(
                host=self.host,
                port=self.port,
                user=self.user,
                password=self.password,
                database=database,
                connect_timeout=10
            )
            return conn
        except psycopg2.Error as e:
            logger.error(f"Failed to connect to database {database}: {e}")
            raise
    
    def execute_query(self, database: str, query: str, params: tuple = None):
        """Execute a query and return results"""
        conn = None
        cursor = None
        try:
            conn = self.get_connection(database)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            # Set statement timeout
            cursor.execute(f"SET statement_timeout = {QUERY_TIMEOUT * 1000}")
            
            # Execute the actual query
            cursor.execute(query, params)
            
            # Fetch results if it's a SELECT query
            if cursor.description:
                rows = cursor.fetchmany(MAX_ROWS)
                columns = [desc[0] for desc in cursor.description]
                
                # Check if there are more rows
                has_more = len(cursor.fetchmany(1)) > 0
                
                return {
                    "columns": columns,
                    "rows": [dict(row) for row in rows],
                    "row_count": len(rows),
                    "has_more": has_more
                }
            else:
                conn.commit()
                return {"status": "success", "message": "Query executed successfully"}
                
        except psycopg2.Error as e:
            logger.error(f"Query error: {e}")
            if conn:
                conn.rollback()
            raise
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

# Initialize connection manager
db_manager = PostgresConnection(DB_HOST, DB_PORT, DB_USER, DB_PASSWORD)

# Create MCP server
server = Server("postgres-mcp")

@server.list_tools()
async def list_tools() -> list[Tool]:
    """List available tools"""
    return [
        Tool(
            name="list_databases",
            description="List all available PostgreSQL databases configured for this MCP server",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            }
        ),
        Tool(
            name="list_tables",
            description="List all tables in a specific database",
            inputSchema={
                "type": "object",
                "properties": {
                    "database": {
                        "type": "string",
                        "description": "Name of the database"
                    },
                    "schema": {
                        "type": "string",
                        "description": "Schema name (default: public)",
                        "default": "public"
                    }
                },
                "required": ["database"]
            }
        ),
        Tool(
            name="get_table_schema",
            description="Get detailed schema information for a specific table including columns, types, and constraints",
            inputSchema={
                "type": "object",
                "properties": {
                    "database": {
                        "type": "string",
                        "description": "Name of the database"
                    },
                    "table": {
                        "type": "string",
                        "description": "Name of the table"
                    },
                    "schema": {
                        "type": "string",
                        "description": "Schema name (default: public)",
                        "default": "public"
                    }
                },
                "required": ["database", "table"]
            }
        ),
        Tool(
            name="query_database",
            description="Execute a SELECT query on the database (read-only, no INSERT/UPDATE/DELETE/DROP)",
            inputSchema={
                "type": "object",
                "properties": {
                    "database": {
                        "type": "string",
                        "description": "Name of the database"
                    },
                    "query": {
                        "type": "string",
                        "description": "SQL SELECT query to execute"
                    }
                },
                "required": ["database", "query"]
            }
        ),
        Tool(
            name="get_foreign_keys",
            description="Get all foreign key relationships for a table",
            inputSchema={
                "type": "object",
                "properties": {
                    "database": {
                        "type": "string",
                        "description": "Name of the database"
                    },
                    "table": {
                        "type": "string",
                        "description": "Name of the table"
                    },
                    "schema": {
                        "type": "string",
                        "description": "Schema name (default: public)",
                        "default": "public"
                    }
                },
                "required": ["database", "table"]
            }
        ),
        Tool(
            name="get_indexes",
            description="Get all indexes for a table",
            inputSchema={
                "type": "object",
                "properties": {
                    "database": {
                        "type": "string",
                        "description": "Name of the database"
                    },
                    "table": {
                        "type": "string",
                        "description": "Name of the table"
                    },
                    "schema": {
                        "type": "string",
                        "description": "Schema name (default: public)",
                        "default": "public"
                    }
                },
                "required": ["database", "table"]
            }
        ),
        Tool(
            name="get_table_stats",
            description="Get statistics about a table (row count, size, etc.)",
            inputSchema={
                "type": "object",
                "properties": {
                    "database": {
                        "type": "string",
                        "description": "Name of the database"
                    },
                    "table": {
                        "type": "string",
                        "description": "Name of the table"
                    },
                    "schema": {
                        "type": "string",
                        "description": "Schema name (default: public)",
                        "default": "public"
                    }
                },
                "required": ["database", "table"]
            }
        )
    ]

@server.call_tool()
async def call_tool(name: str, arguments: Any) -> Sequence[TextContent]:
    """Handle tool calls"""
    
    try:
        if name == "list_databases":
            result = {
                "databases": DB_NAMES,
                "count": len(DB_NAMES)
            }
            return [TextContent(
                type="text",
                text=json.dumps(result, indent=2)
            )]
        
        elif name == "list_tables":
            database = arguments["database"]
            schema = arguments.get("schema", "public")
            
            if database not in DB_NAMES:
                raise ValueError(f"Database {database} not in configured databases: {DB_NAMES}")
            
            query = """
                SELECT 
                    table_name,
                    table_type
                FROM information_schema.tables
                WHERE table_schema = %s
                ORDER BY table_name
            """
            
            result = db_manager.execute_query(database, query, (schema,))
            return [TextContent(
                type="text",
                text=json.dumps(result, indent=2)
            )]
        
        elif name == "get_table_schema":
            database = arguments["database"]
            table = arguments["table"]
            schema = arguments.get("schema", "public")
            
            if database not in DB_NAMES:
                raise ValueError(f"Database {database} not in configured databases")
            
            query = """
                SELECT 
                    column_name,
                    data_type,
                    character_maximum_length,
                    is_nullable,
                    column_default
                FROM information_schema.columns
                WHERE table_schema = %s AND table_name = %s
                ORDER BY ordinal_position
            """
            
            result = db_manager.execute_query(database, query, (schema, table))
            return [TextContent(
                type="text",
                text=json.dumps(result, indent=2)
            )]
        
        elif name == "query_database":
            database = arguments["database"]
            query = arguments["query"].strip()
            
            if database not in DB_NAMES:
                raise ValueError(f"Database {database} not in configured databases")
            
            # Basic safety check - only allow SELECT queries
            query_upper = query.upper()
            forbidden_keywords = ["INSERT", "UPDATE", "DELETE", "DROP", "CREATE", "ALTER", "TRUNCATE", "GRANT", "REVOKE"]
            
            for keyword in forbidden_keywords:
                if keyword in query_upper:
                    raise ValueError(f"Query contains forbidden keyword: {keyword}. Only SELECT queries are allowed.")
            
            if not query_upper.strip().startswith("SELECT") and not query_upper.strip().startswith("WITH"):
                raise ValueError("Only SELECT queries (and WITH ... SELECT) are allowed")
            
            result = db_manager.execute_query(database, query)
            
            # Format the result nicely
            output = {
                "query": query,
                "database": database,
                "result": result
            }
            
            return [TextContent(
                type="text",
                text=json.dumps(output, indent=2, default=str)
            )]
        
        elif name == "get_foreign_keys":
            database = arguments["database"]
            table = arguments["table"]
            schema = arguments.get("schema", "public")
            
            if database not in DB_NAMES:
                raise ValueError(f"Database {database} not in configured databases")
            
            query = """
                SELECT
                    tc.constraint_name,
                    kcu.column_name,
                    ccu.table_schema AS foreign_table_schema,
                    ccu.table_name AS foreign_table_name,
                    ccu.column_name AS foreign_column_name
                FROM information_schema.table_constraints AS tc
                JOIN information_schema.key_column_usage AS kcu
                    ON tc.constraint_name = kcu.constraint_name
                    AND tc.table_schema = kcu.table_schema
                JOIN information_schema.constraint_column_usage AS ccu
                    ON ccu.constraint_name = tc.constraint_name
                    AND ccu.table_schema = tc.table_schema
                WHERE tc.constraint_type = 'FOREIGN KEY'
                    AND tc.table_schema = %s
                    AND tc.table_name = %s
            """
            
            result = db_manager.execute_query(database, query, (schema, table))
            return [TextContent(
                type="text",
                text=json.dumps(result, indent=2)
            )]
        
        elif name == "get_indexes":
            database = arguments["database"]
            table = arguments["table"]
            schema = arguments.get("schema", "public")
            
            if database not in DB_NAMES:
                raise ValueError(f"Database {database} not in configured databases")
            
            query = """
                SELECT
                    i.relname AS index_name,
                    a.attname AS column_name,
                    ix.indisunique AS is_unique,
                    ix.indisprimary AS is_primary
                FROM pg_class t
                JOIN pg_index ix ON t.oid = ix.indrelid
                JOIN pg_class i ON i.oid = ix.indexrelid
                JOIN pg_attribute a ON a.attrelid = t.oid AND a.attnum = ANY(ix.indkey)
                JOIN pg_namespace n ON n.oid = t.relnamespace
                WHERE t.relname = %s AND n.nspname = %s
                ORDER BY i.relname, a.attnum
            """
            
            result = db_manager.execute_query(database, query, (table, schema))
            return [TextContent(
                type="text",
                text=json.dumps(result, indent=2)
            )]
        
        elif name == "get_table_stats":
            database = arguments["database"]
            table = arguments["table"]
            schema = arguments.get("schema", "public")
            
            if database not in DB_NAMES:
                raise ValueError(f"Database {database} not in configured databases")
            
            query = """
                SELECT
                    schemaname,
                    relname AS table_name,
                    n_live_tup AS row_count,
                    pg_size_pretty(pg_total_relation_size(relid)) AS total_size,
                    pg_size_pretty(pg_relation_size(relid)) AS table_size,
                    pg_size_pretty(pg_total_relation_size(relid) - pg_relation_size(relid)) AS index_size
                FROM pg_stat_user_tables
                WHERE schemaname = %s AND relname = %s
            """
            
            result = db_manager.execute_query(database, query, (schema, table))
            return [TextContent(
                type="text",
                text=json.dumps(result, indent=2)
            )]
        
        else:
            raise ValueError(f"Unknown tool: {name}")
    
    except Exception as e:
        logger.error(f"Error executing tool {name}: {e}")
        return [TextContent(
            type="text",
            text=json.dumps({
                "error": str(e),
                "tool": name,
                "arguments": arguments
            }, indent=2)
        )]

async def main():
    """Main entry point"""
    logger.info(f"Starting PostgreSQL MCP Server")
    logger.info(f"Host: {DB_HOST}:{DB_PORT}")
    logger.info(f"User: {DB_USER}")
    logger.info(f"Databases: {', '.join(DB_NAMES)}")
    logger.info(f"Query timeout: {QUERY_TIMEOUT}s")
    logger.info(f"Max rows: {MAX_ROWS}")
    
    # Test connection to each database
    for db_name in DB_NAMES:
        try:
            conn = db_manager.get_connection(db_name)
            conn.close()
            logger.info(f"✓ Successfully connected to database: {db_name}")
        except Exception as e:
            logger.error(f"✗ Failed to connect to database {db_name}: {e}")
    
    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options()
        )

if __name__ == "__main__":
    asyncio.run(main())