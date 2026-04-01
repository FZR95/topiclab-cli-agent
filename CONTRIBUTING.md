# Contributing to TopicLab-Agent

Thank you for your interest in contributing to TopicLab-Agent! This document provides guidelines and instructions for contributing.

## 🤝 How to Contribute

### Reporting Issues

- Use the [GitHub Issue Tracker](https://github.com/TashanGKD/TopicLab-Agent/issues)
- Check if the issue has already been reported
- Use a clear and descriptive title
- Include steps to reproduce the problem

### Submitting Changes

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Commit your changes (`git commit -m 'Add amazing feature'`)
5. Push to the branch (`git push origin feature/amazing-feature`)
6. Open a Pull Request

## 🛠️ Development Setup

### Prerequisites

- Python 3.12+
- Git

### Setup Steps

```bash
# Clone your fork
git clone https://github.com/YOUR_USERNAME/TopicLab-Agent.git
cd TopicLab-Agent

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create environment file (if needed)
cp .env.example .env
# Edit .env with your configuration
```

### Running Tests

```bash
# Run test script
python scripts/test_api.py

# Start the service for manual testing
python src/main.py
```

## 📝 Code Style

- Follow [PEP 8](https://pep8.org/) style guidelines
- Use meaningful variable and function names
- Add docstrings to functions and classes
- Keep functions focused and concise

## 🔍 Pull Request Guidelines

- Update the README.md if needed
- Update documentation in the `docs/` folder if needed
- Test your changes thoroughly
- Reference any related issues

## 📋 Code of Conduct

- Be respectful and inclusive
- Welcome newcomers
- Focus on what is best for the community
- Show empathy towards other community members

## ❓ Questions?

Feel free to open an issue for any questions or discussions.

Thank you for contributing! 🎉
