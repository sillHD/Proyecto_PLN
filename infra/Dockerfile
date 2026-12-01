FROM python:3.11.18-slim
WORKDIR /project
COPY requirements.lock requirements.lock
RUN pip install --no-cache-dir -r requirements.lock
COPY backend/ backend/
COPY db/ db/
COPY data/demo/ data/demo/
COPY procedures/ procedures/
COPY infra/gateway/ infra/gateway/
COPY infra/bootstrap.py infra/bootstrap.py
COPY n8n/prompts/ n8n/prompts/
COPY contracts/ contracts/
RUN mkdir -p /data && chown 1000:1000 /data
USER 1000:1000
