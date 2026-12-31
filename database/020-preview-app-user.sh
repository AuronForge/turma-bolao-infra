#!/bin/bash
# Sourced by the MariaDB entrypoint only for a fresh, dedicated preview volume.
if [[ ! "${TB_APP_DB_PASSWORD:-}" =~ ^[0-9a-f]{64}$ ]]; then
    echo "Preview application password must contain 64 hexadecimal characters." >&2
    exit 1
fi
docker_process_sql <<SQL
CREATE USER IF NOT EXISTS 'tb_app'@'%' IDENTIFIED BY '${TB_APP_DB_PASSWORD}';
GRANT SELECT, INSERT, UPDATE, DELETE ON turmabolao_preview.* TO 'tb_app'@'%';
SQL
