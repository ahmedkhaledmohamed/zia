FROM grafana/agent:latest

# Copy the agent configuration template
COPY agent-production.yaml /etc/agent-config/agent.yaml

# The agent will read environment variables for credentials
CMD ["-config.file=/etc/agent-config/agent.yaml", "-config.expand-env", "-metrics.wal-directory=/tmp/agent/wal"]
