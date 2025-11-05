FROM grafana/agent:latest

# Copy the agent configuration template
COPY agent-production.yaml /etc/agent-config/agent.yaml

# The agent will read environment variables for credentials
ENTRYPOINT ["/bin/agent"]
CMD ["-config.file=/etc/agent-config/agent.yaml", "-metrics.wal-directory=/tmp/agent/wal"]
