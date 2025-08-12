FROM python:3.10

ENV PYTHONUNBUFFERED=1

WORKDIR /app/

# Install uv
COPY --from=ghcr.io/astral-sh/uv:0.5.11 /uv /uvx /bin/

# Place executables in the environment at the front of the path
ENV PATH="/app/.venv/bin:$PATH"

# Compile bytecode
ENV UV_COMPILE_BYTECODE=1

# uv Cache
ENV UV_LINK_MODE=copy

# ensure base packages are installed
RUN pip install --upgrade pip setuptools wheel

# Install dependencies
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --frozen --no-install-project

ENV PYTHONPATH=/app

COPY ./pyproject.toml ./uv.lock ./alembic.ini /app/
COPY ./app /app/app
COPY ./model /app/model
COPY ./preprocess /app/preprocess
COPY ./tests /app/tests
# Sync the project
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync

# ensure virtual environment has setuptools
RUN /app/.venv/bin/python -m pip install --upgrade pip setuptools wheel || \
    /app/.venv/bin/python -m ensurepip --upgrade && \
    /app/.venv/bin/python -m pip install --upgrade pip setuptools wheel
    
CMD ["fastapi", "run", "--workers", "4", "app/main.py"]