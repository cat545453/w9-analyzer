# Quick Start Guide

Get up and running with W9 Analyzer in 5 minutes!

## Prerequisites

- Python 3.9+
- OpenAI API key

## Installation

1. **Clone and setup**
   ```bash
   git clone <repository-url>
   cd w9-analyzer
   python -m venv venv
   source venv/bin/activate  # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **Configure**
   ```bash
   cp .env.example .env
   # Edit .env and add your OpenAI API key
   ```

3. **Initialize database**
   ```bash
   python -m src.cli db --init
   ```

## Generate Sample Data

```bash
python scripts/generate_sample_data.py -n 100
```

This creates 100 sample W9 forms in your database.

## Start the API

```bash
uvicorn src.api.main:app --reload
```

Visit http://localhost:8000/docs for the interactive API documentation.

## Try Some Queries

### Using the CLI

```bash
# View summary
python -m src.cli query --summary

# Ask a question
python -m src.cli query -q "How many LLCs are in Indiana?"

# List all forms
python -m src.cli list --limit 10
```

### Using the API

```bash
# Get summary
curl http://localhost:8000/analytics/summary | jq

# Count by business type
curl http://localhost:8000/analytics/business-types | jq

# Ask a question
curl -X POST "http://localhost:8000/analytics/query?question=How many LLCs are in Indiana?" | jq
```

### Run Sample Queries

```bash
python scripts/sample_queries.py
```

This runs 10 different types of queries to demonstrate the system's capabilities.

## Upload a W9 Form

```bash
curl -X POST "http://localhost:8000/w9/upload" \
  -F "file=@path/to/your/w9_form.pdf"
```

## Run Tests

```bash
pytest -v --cov=src
```

## Docker Deployment

```bash
# Build and start
docker-compose up -d

# View logs
docker-compose logs -f w9-analyzer

# Stop
docker-compose down
```

## Next Steps

- Read the full [README.md](README.md) for detailed documentation
- Explore the API at http://localhost:8000/docs
- Check out the test files in `tests/` for usage examples
- Review `scripts/sample_queries.py` for query examples

## Common Issues

**Import Error**: Make sure you've activated the virtual environment and installed dependencies.

**OpenAI API Error**: Verify your API key in `.env` and that you have credits.

**Database Error**: Run `python -m src.cli db --init` to initialize the database.

## Help

For more help, see the [README.md](README.md) or open an issue.

