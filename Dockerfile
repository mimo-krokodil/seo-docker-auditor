FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY seo_auditor/ ./seo_auditor/
COPY pyproject.toml ./

RUN useradd --create-home --shell /bin/bash auditor \
    && chown -R auditor:auditor /app

USER auditor

ENTRYPOINT ["python", "-m", "seo_auditor.cli"]
CMD ["--help"]
