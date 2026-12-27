#!/bin/bash
# Sourced by the official MariaDB entrypoint on a new volume.
if [[ ! "${TB_APP_DB_PASSWORD:-}" =~ ^[0-9a-f]{64}$ ]]; then
    echo "TB_APP_DB_PASSWORD must contain 64 hexadecimal characters." >&2
    exit 1
fi
docker_process_sql <<SQL
CREATE USER IF NOT EXISTS 'tb_app'@'%' IDENTIFIED BY '${TB_APP_DB_PASSWORD}';
GRANT SELECT, INSERT, UPDATE, DELETE ON turmabolao_local.* TO 'tb_app'@'%';
SQL
