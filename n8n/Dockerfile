# n8n + Python numa imagem so (spec.md secao 6). Montagem reaproveitada da Fase 1.
#
# Por que nao a imagem oficial do n8n? Ela e uma "hardened image": nao tem apk/apt nem
# Python, e o no Execute Command precisa de Python para rodar o pipeline. Por isso a base
# e Debian com Node, e o n8n entra pelo npm.
#
# O codigo NAO entra na imagem: o repositorio e montado em /opt/radar pelo compose. So as
# dependencias (requirements.txt) sao instaladas aqui, num venv em /opt/venv.

# O n8n 2.x exige Node >= 24 e se recusa a iniciar com versao menor.
FROM node:24-bookworm-slim

# Versao do n8n. "latest" acompanha a Fase 1; para fixar: --build-arg N8N_VERSION=2.x.y
ARG N8N_VERSION=latest

USER root

RUN apt-get update && apt-get install -y --no-install-recommends \
        python3 python3-venv ca-certificates build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /tmp/requirements.txt
RUN python3 -m venv /opt/venv \
    && /opt/venv/bin/pip install --no-cache-dir -r /tmp/requirements.txt \
    && /opt/venv/bin/python -c "import sqlalchemy, psycopg2, requests, dotenv"

RUN npm install -g "n8n@${N8N_VERSION}" && n8n --version

ENV N8N_USER_FOLDER=/home/node \
    N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS=false \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN mkdir -p /home/node/.n8n && chown -R node:node /home/node

EXPOSE 5678
USER node
CMD ["n8n"]
