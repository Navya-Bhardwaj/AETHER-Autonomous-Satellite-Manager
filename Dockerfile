# Dockerfile as per National Space Hackathon requirements
FROM ubuntu:22.04

# Avoid frontend prompts during apt installations
ENV DEBIAN_FRONTEND=noninteractive

# Update and install required dependencies
RUN apt-get update && apt-get install -y \
    python3 \
    python3-pip \
    python3-venv \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Node.js (for building frontend)
RUN curl -fsSL https://deb.nodesource.com/setup_22.x | bash - \
    && apt-get install -y nodejs

# Set working directory
WORKDIR /app

# Copy the entire workspace
COPY . /app

# Setup Backend dependencies
WORKDIR /app/backend
RUN pip3 install --no-cache-dir -r requirements.txt

# Setup Frontend dependencies and build
WORKDIR /app/frontend
# Note: we use --legacy-peer-deps just in case there are version mismatches in standard react tooling
RUN npm install --legacy-peer-deps && npm run build

# Switch back to backend directory for the execution
WORKDIR /app/backend

# Binding to 0.0.0.0 and Port 8000 as required
EXPOSE 8000

# Execute backend API natively in the background and kick off the physics driver script
CMD sh -c "python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000 & sleep 3 && python3 driver.py"
