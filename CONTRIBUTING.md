# Contributing to W9 Analyzer

Thank you for your interest in contributing to W9 Analyzer! This document provides guidelines and instructions for contributing.

## Development Setup

1. **Fork and clone the repository**
   ```bash
   git clone https://github.com/yourusername/w9-analyzer.git
   cd w9-analyzer
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # Windows: venv\Scripts\activate
   ```

3. **Install development dependencies**
   ```bash
   make install-dev
   # Or: pip install -r requirements.txt && pip install -e ".[dev]"
   ```

4. **Set up pre-commit hooks** (optional but recommended)
   ```bash
   pip install pre-commit
   pre-commit install
   ```

## Development Workflow

1. **Create a new branch**
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. **Make your changes**
   - Write clean, well-documented code
   - Follow existing code style and conventions
   - Add tests for new functionality
   - Update documentation as needed

3. **Run tests**
   ```bash
   make test
   ```

4. **Format and lint your code**
   ```bash
   make format
   make lint
   ```

5. **Commit your changes**
   ```bash
   git add .
   git commit -m "feat: add new feature"
   ```

   Follow [Conventional Commits](https://www.conventionalcommits.org/) format:
   - `feat:` for new features
   - `fix:` for bug fixes
   - `docs:` for documentation changes
   - `test:` for test-related changes
   - `refactor:` for code refactoring
   - `chore:` for maintenance tasks

6. **Push and create a pull request**
   ```bash
   git push origin feature/your-feature-name
   ```

## Code Style

- **Python**: Follow PEP 8 guidelines
- **Line length**: 100 characters (enforced by Black)
- **Formatting**: Use Black for code formatting (`make format`)
- **Linting**: Use flake8 and mypy (`make lint`)
- **Type hints**: Use type hints where appropriate
- **Docstrings**: Use Google-style docstrings

Example:
```python
def extract_w9_data(file_path: Path) -> W9ExtractionResult:
    """
    Extract W9 data from a file.
    
    Args:
        file_path: Path to the W9 form file
        
    Returns:
        Extracted W9 data
        
    Raises:
        FileNotFoundError: If file doesn't exist
        ValueError: If file type is not supported
    """
    pass
```

## Testing

- Write tests for all new functionality
- Aim for 80%+ code coverage
- Use descriptive test names
- Organize tests by component (models, extractors, services, API)

Example test:
```python
def test_extract_from_pdf_success(self, mock_openai, tmp_path):
    """Test successful extraction from PDF."""
    # Arrange
    test_pdf = tmp_path / "test.pdf"
    test_pdf.write_bytes(b"fake pdf")
    
    # Act
    result = extractor.extract_from_file(test_pdf)
    
    # Assert
    assert result.confidence > 0.8
    assert result.name is not None
```

## Project Structure

```
w9-analyzer/
├── src/              # Source code
│   ├── api/         # FastAPI application
│   ├── extractors/  # W9 extraction logic
│   ├── services/    # Business logic
│   └── ...
├── tests/           # Test files
├── scripts/         # Utility scripts
└── ...
```

## Pull Request Process

1. Ensure all tests pass
2. Update documentation if needed
3. Add a description of your changes
4. Link any related issues
5. Wait for code review
6. Address review feedback
7. Once approved, your PR will be merged

## Reporting Issues

When reporting issues, please include:
- Clear description of the problem
- Steps to reproduce
- Expected vs actual behavior
- Environment details (OS, Python version, etc.)
- Relevant logs or error messages

## Feature Requests

Feature requests are welcome! Please:
- Check if the feature already exists or is planned
- Describe the use case
- Explain why the feature would be valuable
- Provide examples if possible

## Questions?

Feel free to open an issue for questions or discussions.

## License

By contributing, you agree that your contributions will be licensed under the same license as the project.

## Thank You!

Your contributions help make W9 Analyzer better for everyone!

