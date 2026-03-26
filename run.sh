#!/usr/bin/with-contenv bash

# Load configuration from Home Assistant
PORT=$(jq -r '.port' /data/options.json)
HOST=$(jq -r '.host' /data/options.json)
DC_IP=$(jq -r '.dc_ip | join(",")' /data/options.json)
VERBOSE=$(jq -r '.verbose' /data/options.json)
LOG_LEVEL=$(jq -r '.log_level' /data/options.json)
BUFFER_SIZE=$(jq -r '.buffer_size_kb' /data/options.json)
POOL_SIZE=$(jq -r '.pool_size' /data/options.json)

# Export environment variables for Python
export TGWSPROXY_PORT=$PORT
export TGWSPROXY_HOST=$HOST
export TGWSPROXY_DC_IP=$DC_IP
export TGWSPROXY_VERBOSE=$VERBOSE
export TGWSPROXY_LOG_LEVEL=$LOG_LEVEL
export TGWSPROXY_BUFFER_SIZE=$BUFFER_SIZE
export TGWSPROXY_POOL_SIZE=$POOL_SIZE

# Start the proxy
exec python3 /app/tg_ws_proxy.py
