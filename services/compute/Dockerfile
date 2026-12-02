FROM python:3.12-slim

WORKDIR /srv/compute

# Build context = repo kökü (Koyeb varsayılanı). Kaynaklar services/compute/ altında,
# hedefler paket yapısını KORUR (from api import ... için ./api/ kalmalı).
COPY services/compute/requirements.txt .
ENV PIP_NO_CACHE_DIR=1
RUN pip install --no-cache-dir -r requirements.txt

COPY services/compute/main.py .
COPY services/compute/api ./api/
COPY services/compute/analyses ./analyses/
COPY services/compute/rules ./rules/
COPY services/compute/data ./data/
COPY services/compute/project ./project/

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s CMD python3 -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:'+__import__('os').environ.get('PORT','8000')+'/health', timeout=2).status==200 else 1)"

ENV PORT=8000
CMD uvicorn main:app --host 0.0.0.0 --port ${PORT}