FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/app/shared:/app/collector
WORKDIR /app
COPY deploy/physical-lab/demo_web.py deploy/physical-lab/prepare_victim.py /app/shared/
COPY virtual-lab/guest-agent/vm_telemetry_collector.py /app/collector/
COPY deploy/docker-lab/node.py /app/node.py
USER 10001:10001
ENTRYPOINT ["python", "/app/node.py"]
