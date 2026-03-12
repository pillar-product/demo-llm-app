FROM python:3.11-slim

# Create a non-root user
RUN useradd -m -s /bin/bash appuser

# Install required system dependencies for building
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    git \
    build-essential \
    libffi-dev \
    && rm -rf /var/lib/apt/lists/*

# Set environment variables for Poetry
ENV POETRY_VERSION=2.0.1 \
    POETRY_HOME=/usr/local/bin \
    PATH="${PATH}:/usr/local/bin/bin" \
    PYTHONPATH="/app" \
    POETRY_VENV_IN_PROJECT=false \
    POETRY_VIRTUALENVS_CREATE=false \
    POETRY_CACHE_DIR=/tmp/poetry_cache

# Install Poetry
RUN curl -sSL https://install.python-poetry.org | python -

# Create a directory for the application code
WORKDIR /app

# Clean and copy dependency files
COPY ./pyproject.toml ./poetry.lock* ./

# Install dependencies as root
RUN poetry install && rm -rf $POETRY_CACHE_DIR

# Copy all application files while still root
COPY . .

# Change ownership of entire app directory to appuser and ensure database directory has proper permissions
RUN chown -R appuser:appuser /app && \
    mkdir -p /app/api/agents/medical/data && \
    chown -R appuser:appuser /app/api/agents/medical/data && \
    chmod -R 755 /app/api/agents/medical/data
    
# Switch to non-root user
USER appuser

# Expose both ports
EXPOSE 8501 8111

# Use the start script as the entry point
CMD ["./start_services.sh"]