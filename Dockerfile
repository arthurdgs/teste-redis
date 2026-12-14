
FROM python:3.14-slim

WORKDIR /app

# Variáveis de ambiente 
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    POETRY_NO_INTERACTION=1 \
    POETRY_VIRTUALENVS_CREATE=false \
    POETRY_CACHE_DIR=/tmp/poetry_cache


RUN pip install --no-cache-dir poetry

# Copia os arquivos de dependências primeiro 
COPY pyproject.toml poetry.lock* ./

# Instala apenas as dependências de produção sem criar pacote raiz
RUN poetry install --only main --no-root && rm -rf $POETRY_CACHE_DIR


COPY . .


EXPOSE 8000

#
CMD ["fastapi", "run", "main.py","--port", "8000"]