#!/bin/bash
# Athena Verification Script
set -e
echo "🔍 Running Athena Streaming Tests..."
venv/bin/pytest
echo "✅ Athena Verification Passed!"
