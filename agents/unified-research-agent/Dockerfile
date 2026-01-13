# Dockerfile for Unified Research Agent
# Built for ARM64 architecture as required by AgentCore Runtime
# 
# Build context should be the agents/ directory to include framework/
# docker build -f unified-research-agent/Dockerfile -t unified-research-agent .

FROM public.ecr.aws/docker/library/python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY unified-research-agent/requirements.txt requirements.txt
RUN pip install --no-cache-dir -r requirements.txt && \
    pip install --no-cache-dir aws-opentelemetry-distro==0.10.1

# Set environment variables
ENV AWS_REGION=us-east-1
ENV AWS_DEFAULT_REGION=us-east-1
ENV PYTHONUNBUFFERED=1

# Create non-root user for security
RUN useradd -m -u 1000 bedrock_agentcore
USER bedrock_agentcore

# Expose ports for AgentCore Runtime
EXPOSE 8080
EXPOSE 8000

# Copy framework from parent directory and agent code
COPY framework/ ./framework/
COPY unified-research-agent/unified_research_agent.py .

# Health check for AgentCore Runtime
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8080/ping || exit 1

# Run with OpenTelemetry instrumentation
CMD ["opentelemetry-instrument", "python", "-m", "unified_research_agent"]
