FROM python:3.12-slim AS builder
RUN python -m venv /opt/serve
COPY requirements-serving.txt /tmp/requirements.txt
RUN /opt/serve/bin/pip install --no-cache-dir -r /tmp/requirements.txt
FROM python:3.12-slim
RUN useradd --system --create-home app
WORKDIR /app
COPY --from=builder /opt/serve /opt/serve
COPY src /app/src
COPY build/champion.joblib /app/build/champion.joblib
ENV PYTHONPATH=/app/src PATH=/opt/serve/bin:$PATH
USER app
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s CMD python -c "import urllib.request;urllib.request.urlopen('http://localhost:8000/health')"
CMD ["uvicorn","smartmaintain.api:app","--host","0.0.0.0","--port","8000"]
