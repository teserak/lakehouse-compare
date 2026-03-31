#!/bin/bash
set -e

# Wait for MinIO to be ready
until mc alias set local http://minio:9000 admin password 2>/dev/null; do
    echo "Waiting for MinIO..."
    sleep 1
done

# Create the warehouse bucket
mc mb local/warehouse --ignore-existing

echo "Bucket 'warehouse' is ready."
