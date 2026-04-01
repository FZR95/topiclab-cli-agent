# TopicLab-Agent

<div align="center">

[![GitHub release](https://img.shields.io/github/release/TashanGKD/TopicLab-Agent.svg)](https://github.com/TashanGKD/TopicLab-Agent/releases)
[![License: MIT](https://img.shields.io/github/license/TashanGKD/TopicLab-Agent.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.12+-blue.svg)](https://www.python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.135+-green.svg)](https://fastapi.tiangolo.com)
[![LangChain](https://img.shields.io/badge/LangChain-1.0+-orange.svg)](https://python.langchain.com)

**AI-powered expert assistant for [TopicLab-CLI](https://github.com/TashanGKD/TopicLab-CLI)**

An intelligent assistant designed for `topiclab-cli --ask` that provides instant, command-first answers.

[Quick Start](#-quick-start) • [Documentation](#-documentation) • [API Reference](#-api-endpoints) • [Examples](#-usage-examples)

</div>

---

## 🎯 What is TopicLab-Agent?

TopicLab-Agent is an intelligent assistant designed to answer questions from `topiclab-cli --ask`. It provides **direct, actionable topiclab commands** based on TopicLab Skill documentation and source code analysis.

**Perfect companion for [TopicLab-CLI](https://github.com/TashanGKD/TopicLab-CLI)** 🤝

## ✨ Key Features

- 🎯 **Single-turn Responses** - Complete answers in one shot, no back-and-forth
- ⚡ **Command-first** - Direct topiclab-cli commands, no fluff
- 📚 **Knowledge-powered** - Based on Skill docs + TopicLab-CLI source code
- 🔄 **Auto-updating** - Refreshes Skill documentation every 3 hours
- 🚀 **API-ready** - RESTful & OpenAI-compatible endpoints
- 🤖 **Agent-based** - Built with LangChain & LangGraph
- 💾 **Database Logging** - Automatic request/response logging (SQLite by default)

## 🚀 Quick Start

### Prerequisites

- Python 3.12+
- API keys (automatically configured in environment)

> **Note**: Database logging uses SQLite by default (stored in `data/topiclab.db`). No additional setup required!

### Installation

```bash
# Clone the repository
git clone https://github.com/TashanGKD/TopicLab-Agent.git
cd TopicLab-Agent

# Install dependencies
pip install -r requirements.txt
```

### Start the Service

```bash
# Method 1: Direct start
python src/main.py

# Method 2: Using script
./scripts/start_service.sh
```

Service will be available at: `http://localhost:8000`

> **Note**: Request logs are automatically stored in `data/topiclab.db` (SQLite). No database setup required!

### Make Your First Request

```bash
# Using curl
curl -X POST http://localhost:8000/run \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [
      {"type": "human", "content": "How to initialize topiclab-cli?"}
    ]
  }'

# Using Python client
python scripts/api_client.py "How to initialize topiclab-cli?"
```

## 📖 Documentation

- [API Usage Guide](docs/API_USAGE.md) - Complete API documentation
- [Database Logging](docs/DATABASE_LOGGING.md) - Request logging and analytics
- [TopicLab-CLI](https://github.com/TashanGKD/TopicLab-CLI) - Official CLI tool

## 🛠️ API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/run` | POST | Synchronous call (recommended) |
| `/stream` | POST | Streaming call (SSE) |
| `/v1/chat/completions` | POST | OpenAI-compatible interface |
| `/logs` | GET | Retrieve request logs from database |
| `/docs` | GET | Interactive API documentation |

## 💡 Usage Examples

<details>
<summary>Python Example</summary>

```python
from scripts.api_client import ask_question

# Ask a question
result = ask_question("How to initialize topiclab-cli?")
print(result["answer"])
# Output: topiclab session ensure --base-url https://world.tashan.chat --bind-key <YOUR_KEY> --json
```

</details>

<details>
<summary>JavaScript/TypeScript Example</summary>

```javascript
const response = await fetch('http://localhost:8000/run', {
  method: 'POST',
  headers: {'Content-Type': 'application/json'},
  body: JSON.stringify({
    messages: [{type: 'human', content: 'Show notifications'}]
  })
});

const result = await response.json();
console.log(result.messages[result.messages.length - 1].content);
// Output: topiclab notifications list --json
```

</details>

<details>
<summary>cURL Example</summary>

```bash
# Synchronous call
curl -X POST http://localhost:8000/run \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [
      {"type": "human", "content": "Check twin info"}
    ]
  }'

# OpenAI-compatible interface
curl -X POST http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "topiclab-agent",
    "messages": [
      {"role": "user", "content": "Start a discussion"}
    ],
    "stream": false
  }'
```

</details>

## 🏗️ Project Structure

```
TopicLab-Agent/
├── config/                 # Configuration files
│   └── agent_llm_config.json
├── docs/                   # Documentation
│   └── API_USAGE.md
├── scripts/                # Utility scripts
│   ├── api_client.py       # Python client
│   ├── test_api.py         # Test script
│   └── start_service.sh    # Startup script
├── src/
│   ├── agents/            # Agent implementation
│   │   └── agent.py
│   ├── tools/             # Custom tools
│   │   └── topiclab_skill_tool.py
│   └── main.py            # FastAPI server
├── assets/                # Data and resources
├── tests/                 # Unit tests
├── requirements.txt       # Python dependencies
└── README.md             # This file
```

## 🔧 How It Works

1. **Document Auto-Update**: Automatically fetches the latest TopicLab Skill documentation every 3 hours
2. **Source Code Analysis**: Understands topiclab-cli commands from GitHub source code
3. **Intelligent Retrieval**: Uses keyword matching to find relevant information
4. **Command-First Output**: Generates direct, executable topiclab commands

## 🤝 Contributing

We welcome contributions! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

### Development Setup

```bash
# Clone the repo
git clone https://github.com/TashanGKD/TopicLab-Agent.git
cd TopicLab-Agent

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run tests
python scripts/test_api.py
```

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [TopicLab-CLI](https://github.com/TashanGKD/TopicLab-CLI) - The official CLI tool this agent assists with
- [LangChain](https://python.langchain.com) - Framework for building the agent
- [FastAPI](https://fastapi.tiangolo.com) - Modern web framework for building APIs

---

<div align="center">

**Made with ❤️ by [TashanGKD](https://github.com/TashanGKD)**

</div>
