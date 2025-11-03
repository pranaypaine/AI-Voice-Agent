# Ollama Dockerfile
FROM ollama/ollama:latest

# Set environment variables
ENV OLLAMA_HOST=0.0.0.0

# Create models directory
RUN mkdir -p /root/.ollama

# Expose port
EXPOSE 11434

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:11434/api/version || exit 1

# Start ollama
CMD ["ollama", "serve"]