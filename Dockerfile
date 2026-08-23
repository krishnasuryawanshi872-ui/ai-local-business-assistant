# Production Dockerfile for AI LOCAL BUSINESS ASSISTANT
FROM python:3.13-slim

WORKDIR /app

# Install curl for container healthcheck
RUN apt-get update && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

# Copy project files
COPY . /app

# Ensure correct permissions
RUN chmod +x server.py

# Expose default port
EXPOSE 8080

ENV PORT=8080
ENV PYTHONUNBUFFERED=1

# Healthcheck to ensure server is live
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:${PORT}/api/auth/me || exit 1

# Start the AI Assistant REST server
CMD ["python3", "server.py"]
