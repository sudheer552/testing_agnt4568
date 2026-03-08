#!/bin/sh
echo "Starting Confluence MCP on Port 8080..."
# Use socat to bridge TCP to the stdio of our node app
# We use -- to separate the socat options from the command and its args
socat TCP-LISTEN:8080,fork,reuseaddr EXEC:"answerai-confluence-mcp"
