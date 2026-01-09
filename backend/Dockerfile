FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY configs/prod.yaml /app/config.yaml
COPY . .

ENV FLASK_APP=manage.py
ENV FLASK_DEBUG=0

EXPOSE 5000

CMD ["sh", "-c", "flask deploy && gunicorn -b 0.0.0.0:5000 manage:app"]
