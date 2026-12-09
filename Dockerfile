# Small, pinned base image. Same Python version as CI.
FROM python:3.12-slim

# Don't write .pyc files; send logs straight to stdout (CloudWatch reads stdout).
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install dependencies first so Docker caches this layer when only code changes.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY scanner/ scanner/
# Files keep their host permissions (owner-only on this Mac). Make the code
# readable by everyone but leave it owned by root, so the app user can't change it.
RUN chmod -R a+rX /app

# Never run as root inside the container.
RUN useradd --create-home --uid 10001 scanner
USER scanner

ENTRYPOINT ["python", "-m", "scanner.main"]
