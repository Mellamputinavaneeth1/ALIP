# The backend as a Linux server image, for hosting services such as Railway.
FROM python:3.11-slim

# LightGBM needs this library
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*

# The server sees all processors of the host, but may use only two. More threads would only cost memory.
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MALLOC_ARENA_MAX=2

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

# Not as administrator
RUN useradd --no-create-home alip
USER alip

# One process: the login limits and the hourly checks are kept in its memory
CMD ["sh", "-c", "exec uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}"]