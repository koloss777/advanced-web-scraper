#!/bin/bash
set -e

echo "🔧 Installing browser dependencies..."

# Update package list
apt-get update

# Install browser dependencies
apt-get install -y \
    libnss3 \
    libatk-bridge2.0-0 \
    libdrm2 \
    libxkbcommon0 \
    libxcomposite1 \
    libxdamage1 \
    libxrandr2 \
    libgbm1 \
    libxss1 \
    libasound2 \
    libatspi2.0-0 \
    libgtk-3-0

# Clean up
rm -rf /var/lib/apt/lists/*

echo "🌐 Installing Playwright browsers..."

# Install Playwright browsers
playwright install chromium firefox webkit
playwright install-deps chromium firefox webkit

echo "✅ Browser installation completed!"