FROM python:3.11-slim

ARG WETERAI_PRECACHE_RESNET18=0

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONFAULTHANDLER=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    TORCH_HOME=/opt/torch-cache

LABEL org.opencontainers.image.title="WeterAIlocal" \
      org.opencontainers.image.description="Local-first rabbit disease classification pipeline with CLI, health checks, and release artifacts."

WORKDIR /app

COPY requirements.txt ./
RUN python -m pip install --upgrade pip && python -m pip install -r requirements.txt && python -m pip check
RUN if [ "$WETERAI_PRECACHE_RESNET18" = "1" ]; then \
      python -c "from torchvision.models import ResNet18_Weights, resnet18; resnet18(weights=ResNet18_Weights.DEFAULT); print('resnet18 weights cached')" ; \
    fi

COPY audit_data.py clean_data.py demo.py predict.py doctor.py ./
COPY rabbit_demo ./rabbit_demo

HEALTHCHECK --interval=30s --timeout=10s --start-period=20s --retries=3 CMD ["python", "doctor.py", "--project-root", ".", "--skip-source-dataset", "--skip-output-artifacts", "--strict"]

CMD ["python", "doctor.py", "--project-root", ".", "--skip-output-artifacts"]
