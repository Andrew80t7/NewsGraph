FROM python:3.10-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --upgrade pip

RUN pip install \
    numpy==1.24.3 \
    faiss-cpu==1.7.4 \
    torch==2.0.1 \
    sentence-transformers==2.2.2 \
    spacy==3.5.3 \
    ujson==5.7.0 \
    tqdm==4.65.0 \
    requests==2.31.0

COPY . .

ENV SBERT_MODEL=all-MiniLM-L6-v2

CMD ["python", "poc_prepare_kag.py"]
