FROM python:3.14-slim

ARG UID=1000
ARG GID=1000

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV VIRTUAL_ENV=/opt/venv
ENV PATH="/opt/venv/bin:${PATH}"

WORKDIR /app

RUN groupadd -g ${GID} appgroup \
    && useradd -m -u ${UID} -g appgroup -s /usr/sbin/nologin appuser \
    && python -m venv /opt/venv \
    && chown -R appuser:appgroup /opt/venv /app

USER appuser

COPY --chown=appuser:appgroup requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=appuser:appgroup main.py .

EXPOSE 8001

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]