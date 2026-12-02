FROM python:3.13-slim
RUN apt-get update && apt-get install -y --no-install-recommends iproute2 tcpdump iputils-ping \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir dnslib
WORKDIR /app
COPY client.py .
CMD ["python3", "client.py"]
