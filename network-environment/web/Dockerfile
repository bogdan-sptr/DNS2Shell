FROM python:3.13-slim
RUN apt-get update && apt-get install -y --no-install-recommends openssl iproute2 tcpdump \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app

# self-signed cert at build
RUN openssl req -x509 -newkey rsa:2048 -nodes -keyout key.pem -out cert.pem -days 365 -subj "/CN=site.lab" >/dev/null 2>&1
COPY server.py .
CMD ["python3", "server.py"] 