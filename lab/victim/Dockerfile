FROM python:3.13-slim
RUN pip install --no-cache-dir dnslib
WORKDIR /app
COPY client.py .
CMD ["python3", "client.py"]
