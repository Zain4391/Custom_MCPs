#!/usr/bin/env python3
"""
Test script to verify PostgreSQL connection before running MCP server
"""

import os
import sys

try:
    import psycopg2
except ImportError:
    print("Error: psycopg2 not installed")
    print("   Install with: pip install psycopg2-binary")
    sys.exit(1)

try:
    import mcp
except ImportError:
    print("Error: mcp not installed")
    print("   Install with: pip install mcp")
    sys.exit(1)

print("✓ All required packages are installed\n")

# Get configuration
DB_HOST = os.getenv("POSTGRES_HOST", "localhost")
DB_PORT = int(os.getenv("POSTGRES_PORT", "5432"))
DB_USER = os.getenv("POSTGRES_USER", "postgres")
DB_PASSWORD = os.getenv("POSTGRES_PASSWORD", "")
DB_NAMES = os.getenv("POSTGRES_DATABASES", "postgres").split(",")

print("Configuration:")
print(f"  Host: {DB_HOST}:{DB_PORT}")
print(f"  User: {DB_USER}")
print(f"  Password: {'*' * len(DB_PASSWORD) if DB_PASSWORD else '(not set)'}")
print(f"  Databases: {', '.join(DB_NAMES)}")
print()

# Test connection to each database
print("Testing connections...")
success_count = 0
for db_name in DB_NAMES:
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
            database=db_name,
            connect_timeout=10
        )
        
        # Get PostgreSQL version
        cursor = conn.cursor()
        cursor.execute("SELECT version()")
        version = cursor.fetchone()[0]
        
        # Count tables
        cursor.execute("""
            SELECT COUNT(*) 
            FROM information_schema.tables 
            WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
        """)
        table_count = cursor.fetchone()[0]
        
        cursor.close()
        conn.close()
        
        print(f"  ✓ {db_name}: Connected successfully ({table_count} tables)")
        success_count += 1
        
    except psycopg2.Error as e:
        print(f"  ✗ {db_name}: Connection failed")
        print(f"     Error: {e}")

print()
if success_count == len(DB_NAMES):
    print(f"All {success_count} database(s) connected successfully!")
    print("\nYou're ready to run the MCP server:")
    print("  python postgres_mcp_server.py")
else:
    print(f"Only {success_count}/{len(DB_NAMES)} database(s) connected successfully")
    print("\nPlease fix the connection issues before running the MCP server")
    sys.exit(1)