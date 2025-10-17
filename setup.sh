#!/bin/bash
# Setup script for Taquara Weather Pipeline
# Run this script to set up your development environment

set -e

echo "🌤️  Taquara Weather Pipeline - Setup Script"
echo "==========================================="
echo ""

# Check Python version
echo "📦 Checking Python version..."
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
REQUIRED_VERSION="3.11"

if [[ "$(printf '%s\n' "$REQUIRED_VERSION" "$PYTHON_VERSION" | sort -V | head -n1)" != "$REQUIRED_VERSION" ]]; then
    echo "❌ Python 3.11+ required. Found: $PYTHON_VERSION"
    echo "Please install Python 3.11 or higher"
    exit 1
fi
echo "✓ Python $PYTHON_VERSION detected"
echo ""

# Create virtual environment
echo "🔧 Creating virtual environment..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "✓ Virtual environment created"
else
    echo "✓ Virtual environment already exists"
fi
echo ""

# Activate virtual environment
echo "🔌 Activating virtual environment..."
source venv/bin/activate
echo "✓ Virtual environment activated"
echo ""

# Upgrade pip
echo "⬆️  Upgrading pip..."
pip install --upgrade pip > /dev/null 2>&1
echo "✓ Pip upgraded"
echo ""

# Install dependencies
echo "📚 Installing dependencies..."
pip install -r requirements.txt
echo "✓ Dependencies installed"
echo ""

# Create necessary directories
echo "📁 Creating project directories..."
mkdir -p data
mkdir -p logs
mkdir -p plugins
mkdir -p include/weather
mkdir -p include/database
mkdir -p include/notifications
mkdir -p tests
mkdir -p config
echo "✓ Directories created"
echo ""

# Create __init__.py files
echo "📝 Creating __init__.py files..."
touch include/__init__.py
touch include/weather/__init__.py
touch include/database/__init__.py
touch include/notifications/__init__.py
touch tests/__init__.py
echo "✓ __init__.py files created"
echo ""

# Copy environment file
echo "🔐 Setting up environment file..."
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "✓ .env file created from template"
    echo "⚠️  IMPORTANT: Edit .env file with your credentials!"
else
    echo "✓ .env file already exists"
fi
echo ""

# Initialize Airflow
echo "🚀 Initializing Airflow..."
export AIRFLOW_HOME=$(pwd)

# Set Airflow config
export AIRFLOW__CORE__DAGS_FOLDER=$(pwd)/dags
export AIRFLOW__CORE__LOAD_EXAMPLES=False

# Initialize database
airflow db init > /dev/null 2>&1
echo "✓ Airflow database initialized"
echo ""

# Create admin user (if not exists)
echo "👤 Creating Airflow admin user..."
airflow users create \
    --username admin \
    --firstname Admin \
    --lastname User \
    --role Admin \
    --email admin@example.com \
    --password admin 2>/dev/null || echo "✓ Admin user already exists"
echo ""

# Run tests
echo "🧪 Running tests..."
if pytest tests/ -v --tb=short 2>/dev/null; then
    echo "✓ All tests passed!"
else
    echo "⚠️  Some tests failed (this is expected if .env is not configured)"
fi
echo ""

# Display summary
echo "==========================================="
echo "✅ Setup complete!"
echo "==========================================="
echo ""
echo "📋 Next steps:"
echo ""
echo "1. Configure your credentials:"
echo "   nano .env"
echo ""
echo "2. Update Snowflake schema (optional):"
echo "   - Open config/snowflake_schema.sql in Snowflake"
echo "   - Run the SQL script"
echo ""
echo "3. Start Airflow:"
echo "   # Terminal 1 - Webserver"
echo "   source venv/bin/activate"
echo "   airflow webserver -p 8080"
echo ""
echo "   # Terminal 2 - Scheduler"
echo "   source venv/bin/activate"
echo "   airflow scheduler"
echo ""
echo "4. Access Airflow UI:"
echo "   http://localhost:8080"
echo "   Username: admin"
echo "   Password: admin"
echo ""
echo "5. Enable and trigger the DAG:"
echo "   - Find 'taquara_weather_pipeline'"
echo "   - Toggle it ON"
echo "   - Click 'Trigger DAG' to run"
echo ""
echo "🔧 Troubleshooting:"
echo "   - Check logs in: logs/"
echo "   - Run tests: pytest tests/ -v"
echo "   - View README.md for detailed instructions"
echo ""
echo "Happy weather tracking! 🌤️"