#!/usr/bin/env bash
set -euo pipefail

BACKUP_DIR="${BACKUP_DIR:-./backups}"
DB_NAME="${POSTGRES_DB:-sgm_db}"
DB_USER="${POSTGRES_USER:-sgm}"
RETENTION_DAYS="${RETENTION_DAYS:-30}"
TIMESTAMP="$(date +%Y%m%d-%H%M%S)"
mkdir -p "$BACKUP_DIR"
docker exec sgm-postgres pg_dump -U "$DB_USER" -d "$DB_NAME" -Fc > "$BACKUP_DIR/sgm-$TIMESTAMP.dump"
find "$BACKUP_DIR" -type f -name 'sgm-*.dump' -mtime +"$RETENTION_DAYS" -delete
echo "Respaldo creado: $BACKUP_DIR/sgm-$TIMESTAMP.dump"
