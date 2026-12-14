FROM python:3.11-slim

WORKDIR /app

COPY pyproject.toml README.md LICENSE ./
COPY opencode_nanobrowser_proxy ./opencode_nanobrowser_proxy
RUN pip install --no-cache-dir .

# Dentro del contenedor hay que escuchar en 0.0.0.0; docker-compose solo
# publica el puerto en 127.0.0.1 del host.
ENV PROXY_HOST=0.0.0.0 \
    PROXY_PORT=8080 \
    PYTHONUNBUFFERED=1

EXPOSE 8080

CMD ["opencode-proxy", "run"]
