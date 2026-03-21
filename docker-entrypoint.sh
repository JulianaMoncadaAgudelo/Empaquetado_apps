#!/bin/sh
set -e
if [ -n "$WAIT_FOR_MYSQL" ] && [ "$WAIT_FOR_MYSQL" != "0" ]; then
  python scripts/wait_for_mysql.py
fi
exec "$@"
