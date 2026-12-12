FROM python:3.14.11-slim-bookworm@sha256:b295aff0442bf828c71e01c8e6f4eab2076635fd84acc31099132efda6baffb7

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 UV_LINK_MODE=copy UV_PROJECT_ENVIRONMENT=/opt/venv PATH="/opt/venv/bin:$PATH"
RUN pip install --no-cache-dir uv==0.13.14 && useradd --create-home --uid 10001 evently
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked && uv pip check && chown evently:evently /app
COPY --chown=evently:evently . .
USER evently
EXPOSE 8000
CMD ["uvicorn", "app.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
