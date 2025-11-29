"""
Simple DB connection tester that reads environment variables and attempts to connect.

This script is DB-agnostic (Postgres by default). It reads common env vars and is
backwards-compatible with lowercase keys (`user`, `password`, `host`, `port`, `dbname`).

Set environment variables in a `.env` file in the project root. Example keys:

For PostgreSQL (recommended if you're using `psycopg2`):
  DB_TYPE=postgres
  DB_USER=your_user
  DB_PASSWORD=your_password
  DB_HOST=your_host
  DB_PORT=5432
  DB_NAME=your_dbname

For MySQL (if you later want to test MySQL with SQLAlchemy + pymysql):
  DB_TYPE=mysql
  DB_USER=your_user
  DB_PASSWORD=your_password
  DB_HOST=your_host
  DB_PORT=3306
  DB_NAME=your_dbname

This script will not attempt to connect if required variables are missing; it prints
clear instructions instead.
"""

import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError


# Load environment variables from .env (if present). Use override=True so values in .env
# take precedence over any existing OS-level environment variables for this process.
load_dotenv(override=True)


def get_env_var(*keys):
    """Return the first found env var value for the provided keys (case-insensitive list).

    Example: get_env_var('DB_USER', 'user') -> returns value of DB_USER or user if present.
    """
    for k in keys:
        v = os.getenv(k)
        if v:
            return v
    return None


def build_sqlalchemy_url(db_type, user, password, host, port, dbname, ssl_required=False):
    if db_type == 'postgres' or db_type == 'postgresql':
        # Use psycopg2 driver
        # If the user needs SSL, set ssl_required=True or add ?sslmode=require
        ssl_part = '?sslmode=require' if ssl_required else ''
        return f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{dbname}{ssl_part}"
    elif db_type == 'mysql':
        # Example using pymysql driver (install pymysql if you need this)
        return f"mysql+pymysql://{user}:{password}@{host}:{port}/{dbname}"
    else:
        raise ValueError(f"Unsupported DB_TYPE: {db_type}")


def main():
    # Prefer canonical uppercase names but accept legacy lowercase names from older scripts
    db_type = get_env_var('DB_TYPE', 'db_type') or 'postgres'

    user = get_env_var('DB_USER', 'user')
    password = get_env_var('DB_PASSWORD', 'password')
    host = get_env_var('DB_HOST', 'host', 'localhost') or 'localhost'
    port = get_env_var('DB_PORT', 'port')
    dbname = get_env_var('DB_NAME', 'dbname', 'DB_NAME')

    # Basic validation and helpful messages
    missing = []
    if not user:
        missing.append('DB_USER (or user)')
    if not password:
        missing.append('DB_PASSWORD (or password)')
    if not port:
        missing.append('DB_PORT (or port)')
    if not dbname:
        missing.append('DB_NAME (or dbname)')

    if missing:
        print('\nMissing required environment variables:')
        for m in missing:
            print(f' - {m}')
        print('\nCreate a `.env` file in the project root with these variables. Example:')
        print('DB_TYPE=postgres')
        print('DB_USER=your_user')
        print('DB_PASSWORD=your_password')
        print('DB_HOST=your_host')
        print('DB_PORT=5432')
        print('DB_NAME=your_dbname')
        return

    try:
        port_int = int(port)
    except ValueError:
        print(f'Invalid DB_PORT: {port} (must be an integer)')
        return

    # Build URL
    try:
        sqlalchemy_url = build_sqlalchemy_url(db_type.lower(), user, password, host, port_int, dbname, ssl_required=(db_type.lower() in ('postgres','postgresql')))
    except ValueError as e:
        print(e)
        return

    print(f'Attempting to connect using: DB_TYPE={db_type} host={host} port={port_int} db={dbname}')

    # Create engine and try to connect
    try:
        engine = create_engine(sqlalchemy_url)
        with engine.connect() as conn:
            print('Connection successful!')
    except SQLAlchemyError as e:
        print('Failed to connect using SQLAlchemy:')
        # Print the underlying DBAPI error if available
        print(str(e))
    except Exception as e:
        print('Unexpected error while trying to connect:')
        print(str(e))


if __name__ == '__main__':
    main()