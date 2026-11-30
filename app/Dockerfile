FROM python:3.11.18-slim
WORKDIR /project
COPY requirements.lock requirements.lock
RUN pip install --no-cache-dir -r requirements.lock
COPY app/ app/
COPY .streamlit/ .streamlit/
USER 1000:1000
CMD ["python", "-m", "streamlit", "run", "app/app.py", "--server.address", "0.0.0.0", "--server.port", "8501", "--browser.gatherUsageStats", "false"]
