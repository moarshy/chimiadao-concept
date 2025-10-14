# Multi-stage Docker build for Mol-ADT Service
# Stage 1: Build stage with GHC and Cabal
FROM haskell:9.6 AS builder

# Install system dependencies for building
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    libgmp-dev \
    zlib1g-dev \
    libnuma-dev \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /build

# Copy cabal project configuration files and vendor dependencies first
COPY cabal.project ./
COPY mol-adt.cabal ./
COPY vendor/ ./vendor/

# Update cabal and install dependencies (cached layer)
RUN cabal update
RUN cabal configure --enable-tests --enable-benchmarks
RUN cabal build --dependencies-only --enable-tests --enable-benchmarks

# Copy source code
COPY src/ ./src/
COPY app/ ./app/
COPY test/ ./test/

# Build the project
RUN cabal build mol-adt-service

# Find and copy the executable to a known location
RUN find /build/dist-newstyle -name "mol-adt-service" -type f -executable \
    -exec cp {} /build/mol-adt-service \;

# Stage 2: Runtime stage with minimal base image
FROM debian:bookworm-slim AS runtime

# Install runtime dependencies
RUN apt-get update && apt-get install -y \
    curl \
    ca-certificates \
    libgmp10 \
    libnuma1 \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user for security
RUN groupadd -r moladt && useradd -r -g moladt moladt

# Set working directory
WORKDIR /app

# Copy the executable from builder stage
COPY --from=builder /build/mol-adt-service ./mol-adt-service

# Make executable
RUN chmod +x ./mol-adt-service

# Change ownership to non-root user
RUN chown -R moladt:moladt /app

# Switch to non-root user
USER moladt

# Expose the service port
EXPOSE 3002

# Health check endpoint
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:3002/health || exit 1

# Run the service
CMD ["./mol-adt-service"]