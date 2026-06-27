FROM python:3.11-slim

WORKDIR /app

# Install z3 system package (native binary)
RUN apt-get update && apt-get install -y z3 curl && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "atlas.main:app", "--host", "0.0.0.0", "--port", "8000"]
