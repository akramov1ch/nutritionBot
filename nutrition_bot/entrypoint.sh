#!/bin/bash
set -e

echo "Waiting for database ($DB_HOST:$DB_PORT)..."

# Python orqali bazaga ulanishni tekshirish (nc o'rniga)
python << END
import socket
import time
import os

host = os.environ.get('DB_HOST')
port = int(os.environ.get('DB_PORT'))

while True:
    try:
        with socket.create_connection((host, port), timeout=1):
            print("Database is up!")
            break
    except OSError:
        print("Database is unavailable - sleeping")
        time.sleep(1)
END

# Alembic orqali bazani yangilaymiz
alembic upgrade head

echo "Starting bot..."
python -m src.main