"""Espera a que el puerto TCP de MySQL esté abierto (útil tras depends_on healthy)."""
import os
import socket
import sys
import time


def main() -> None:
    host = os.environ.get("MYSQL_HOST", "db")
    port = int(os.environ.get("MYSQL_PORT", "3306"))
    timeout_sec = int(os.environ.get("MYSQL_WAIT_TIMEOUT", "120"))
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        try:
            with socket.create_connection((host, port), timeout=2):
                return
        except OSError:
            time.sleep(1)
    print(f"Timeout esperando MySQL en {host}:{port}", file=sys.stderr)
    sys.exit(1)


if __name__ == "__main__":
    main()
