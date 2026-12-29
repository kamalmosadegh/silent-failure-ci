FROM python:3.12-slim
WORKDIR /app
COPY silent_failure_ci.py silent_failure_gate.py mcp_server.py ./
LABEL io.modelcontextprotocol.server.name="io.github.kamalmosadegh/silent-failure-ci"
LABEL org.opencontainers.image.source="https://github.com/kamalmosadegh/silent-failure-ci"
ENTRYPOINT ["python3", "/app/mcp_server.py"]
