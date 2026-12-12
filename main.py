from pydantic import ValidationError,BaseModel
from ai_service import generate_response
from schema import TicketClassification,ChatRequest
import json
from dotenv import load_dotenv
from openai import (OpenAI,AsyncClient,
                    AuthenticationError,
                    NotFoundError,
                    APIStatusError,
                    APIConnectionError,
                    RateLimitError,
                    APITimeoutError)
import os
from tools import TOOL_DEFINITIONS,execute_tool
import asyncio
from fastapi import FastAPI
from fastapi.responses import StreamingResponse

app=FastAPI()

load_dotenv()

api_key=os.getenv("OPENROUTER_API_KEY")

if not api_key:
    raise ValueError("OPENROUTER_API_KEY is missing from .env")

client=OpenAI(timeout=30.0,
              base_url="https://openrouter.ai/api/v1",
              api_key=api_key)

async_client=AsyncClient(timeout=30.0,
              base_url="https://openrouter.ai/api/v1",
              api_key=api_key)

def test_tool_request():

    messages = [
        {
            "role": "user",
            "content": (
                "Assign this duplicate payment ticket to billing support and look up the duplicate payment policy."
            )
        }
    ]

    # First LLM request
    response = client.chat.completions.create(
        model="liquid/lfm-3-1.7b:free",
        messages=messages,
        tools=TOOL_DEFINITIONS,
        tool_choice="auto"
    )

    assistant_message = response.choices[0].message

    # Add assistant tool-call message to conversation
    messages.append(
        assistant_message.model_dump(exclude_none=True)
    )

    # Execute requested tools
    if assistant_message.tool_calls:

        for tool_call in assistant_message.tool_calls:

            result = execute_tool(tool_call)

            # Send tool result back to conversation
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(result)
            })

    # Second LLM request
    final_response = client.chat.completions.create(
        model="liquid/lfm-3-1.7b:free",
        messages=messages
    )

    print("\nFinal AI response:")
    print(final_response.choices[0].message.content)


async def test_async_request():

    response = await async_client.chat.completions.create(
        model="liquid/lfm-3-1.7b:free",
        messages=[
            {
                "role": "user",
                "content": "Explain what a duplicate payment is in one sentence."
            }
        ]
    )

    print("\nAsync AI response:")
    print(response.choices[0].message.content)

async def test_streaming():

    stream = await async_client.chat.completions.create(
        model="liquid/lfm-3-1.7b:free",
        messages=[
            {
                "role": "user",
                "content": "Explain how an AI support ticket system works."
            }
        ],
        stream=True
    )

    print("\nStreaming AI response:\n")

    async for chunk in stream:
        content = chunk.choices[0].delta.content

        if content:
            print(content, end="", flush=True)

    print()

@app.post("/chat/stream")
async def chat_stream(request: ChatRequest):

    async def generate():

        stream = await async_client.chat.completions.create(
            model="liquid/lfm-3-1.7b:free",
            messages=[
                {
                    "role": "user",
                    "content": request.message
                }
            ],
            stream=True
        )

        async for chunk in stream:
            content = chunk.choices[0].delta.content

            if content:
                yield content

    return StreamingResponse(
        generate(),
        media_type="text/plain"
    )





if __name__ == "__main__":
    # test_tool_request()
    # asyncio.run(test_async_request())
    # asyncio.run(test_streaming())
    generate_response("I was charged twice for my subscription.")
