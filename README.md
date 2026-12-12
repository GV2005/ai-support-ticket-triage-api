# AI Support Ticket Triage API

An AI-powered support ticket system built with **Python, FastAPI, and OpenRouter**. It demonstrates LLM API integration, structured outputs, tool calling, asynchronous requests, streaming responses, and API reliability.

## Features

- **LLM API Integration:** Connects to OpenRouter using the OpenAI Python SDK.
- **Structured Outputs:** Uses Pydantic and JSON Schema to validate AI-generated ticket classifications.
- **Tool Calling:** Supports policy lookup and support team assignment using allowlisted Python functions.
- **Async API Calls:** Uses asynchronous requests for non-blocking AI operations.
- **Streaming Responses:** Streams AI-generated responses through FastAPI.
- **Error Handling:** Handles authentication errors, rate limits, connection failures, timeouts, and provider errors.
- **Retry Mechanism:** Implements bounded retries with exponential backoff and Retry-After support.
- **Usage Monitoring:** Logs request IDs, model information, latency, token usage, and available request cost.
- **Unit Testing:** Uses Python's unittest and mocked provider responses to test retry and error-handling behavior.

## Tech Stack

- Python
- FastAPI
- OpenAI Python SDK
- OpenRouter API
- Pydantic
- Uvicorn
- python-dotenv
- unittest

## Project Structure

```text
ai_ticket_api/
│
├── main.py
├── ai_service.py
├── schema.py
├── tools.py
├── test_ai_service.py
├── requirements.txt
├── .env
├── .gitignore
└── README.md
```

## Setup Instructions

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/ai_ticket_api.git
cd ai_ticket_api
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```env
OPENROUTER_API_KEY=your_api_key_here
```

Never commit your API key.

### 5. Start the application

```bash
uvicorn main:app --reload
```

## API Endpoint

### POST `/chat/stream`

Generates and streams an AI response.

**Request:**

```json
{
  "message": "Explain how a duplicate payment is handled."
}
```

**Response:** A streamed text response from the AI model.

### Interactive API Documentation

After starting the server, visit:

http://127.0.0.1:8000/docs

## Running Tests

Run the unit tests:

```bash
python -m unittest test_ai_service -v
```

The tests cover:

- Rate-limit retry behavior (HTTP 429).
- Provider server-error retry behavior (HTTP 503).
- Authentication failure without retry (HTTP 401).
- Maximum retry exhaustion.

Provider calls are mocked in these unit tests.

## Security Considerations

- API keys are loaded through environment variables.
- `.env` is excluded from Git.
- Tool execution uses an allowlisted function registry.
- Tool arguments are validated before execution.
- AI-generated outputs should be treated as untrusted data.

## Project Objective

This project was developed as a practical exercise in building reliable AI-powered backend applications using external LLM APIs and Python backend technologies.

**Learning focus:** AI API integration and production-oriented backend fundamentals.