FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY mcp_server/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY data /app/data
COPY skills /app/skills
COPY evaluation /app/evaluation
COPY scripts /app/scripts
COPY mcp_server /app/mcp_server

EXPOSE 8000

CMD ["python", "-m", "mcp_server.entrypoint"]
