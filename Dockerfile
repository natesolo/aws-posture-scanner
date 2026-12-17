# Small, pinned base image. Same Python version as CI.
# Pulled from the AWS ECR Public mirror of Docker Hub: no Docker Hub login or rate limits.
FROM public.ecr.aws/docker/library/python:3.12-slim

# Don't write .pyc files; send logs straight to stdout (CloudWatch reads stdout).
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Pull in Debian security fixes released since the base image was built.
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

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
