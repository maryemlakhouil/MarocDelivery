FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Utilisateur sans privilèges 
RUN useradd --create-home --uid 10001 --shell /usr/sbin/nologin app

# 1) Les dépendances d'abord : cette couche est mise en cache tant que
#    requirements.txt ne change pas (les rebuilds restent rapides)
COPY requirements.txt .
RUN pip install -r requirements.txt

# 2) Puis le code. On copie uniquement ce qui sert à l'exécution
COPY --chown=app:app app ./app
COPY --chown=app:app alembic ./alembic
COPY --chown=app:app alembic.ini ./
COPY --chown=app:app scripts ./scripts

USER app
EXPOSE 8000

# 0.0.0.0 est obligatoire dans un conteneur : sinon l'API n'écoute qu'en interne
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]