FROM python:3.13-slim AS build
WORKDIR /build
COPY pyproject.toml ./
COPY app/ app/
RUN pip install --no-cache-dir --prefix=/install .

FROM python:3.13-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /srv
RUN useradd --system --uid 10001 --no-create-home api
COPY --from=build /install/ /usr/local/
COPY --chown=api app/ app/
COPY --chown=api models/ models/
COPY --chown=api migrations/ migrations/
COPY --chown=api alembic.ini .
USER api
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
