# Multi-stage Docker build for Plutus Validator Service
# Stage 1: Build stage with GHC and Cabal
FROM haskell:9.6 as builder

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

# Copy cabal project configuration files first for dependency caching
COPY cabal.project ./
COPY plutus-validator.cabal ./

# Update cabal and install dependencies (cached layer)
RUN cabal update
RUN cabal configure --enable-tests --enable-benchmarks
RUN cabal build --dependencies-only --enable-tests --enable-benchmarks

# Copy source code
COPY src/ ./src/
COPY app/ ./app/
COPY test/ ./test/

# Build the project
RUN cabal build plutus-validator-service

# Find and copy the executable to a known location
RUN find /build/dist-newstyle -name "plutus-validator-service" -type f -executable \
    -exec cp {} /build/plutus-validator-service \;

# Stage 2: Runtime stage with minimal base image
FROM debian:bookworm-slim as runtime

# Install runtime dependencies
RUN apt-get update && apt-get install -y \
    curl \
    ca-certificates \
    libgmp10 \
    libnuma1 \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user for security
RUN groupadd -r plutus && useradd -r -g plutus plutus

# Set working directory
WORKDIR /app

# Copy the executable from builder stage
COPY --from=builder /build/plutus-validator-service ./plutus-validator-service

# Make executable
RUN chmod +x ./plutus-validator-service

# Change ownership to non-root user
RUN chown -R plutus:plutus /app

# Switch to non-root user
USER plutus

# Expose the service port
EXPOSE 3001

# Health check endpoint
HEALTHCHECK --interval=30s --timeout=10s --start-period=90s --retries=3 \
    CMD curl -f http://localhost:3001/health || exit 1

# Run the service
CMD ["./plutus-validator-service"]