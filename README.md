# Custom Local MCPs

This repository contains custom Model Context Protocol (MCP) servers and examples intended for local development, testing, and experimentation only. These MCPs are designed to run locally and are not production services.

Developed by Claude Sonnet 4.5

Repository structure
- `postgres/`: PostgreSQL-based MCP example, configuration, and helper scripts.
- Other folders: project-specific MCP implementations and examples.

Quick start
1. Inspect the `postgres/` folder for examples and documentation.
2. Install dependencies for the example: `pip install -r postgres/requirements.txt`.
3. Run an example MCP locally: `python postgres/postgres_mcp_server.py` (see `postgres/README.md` for details).

Notes
- These MCPs are intended for local use only. Do not expose them to public networks without review.
- If you want changes, request them by replying here and I'll update this file.
