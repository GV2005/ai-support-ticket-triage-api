
from dotenv import load_dotenv
from schema import TicketClassification
import logging
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)

from openai import (
    OpenAI,
    AuthenticationError,
    NotFoundError,
    APIStatusError,
    APIConnectionError,
    RateLimitError,
    APITimeoutError
)

import os
import time
import random

load_dotenv()

api_key = os.getenv("OPENROUTER_API_KEY")

if not api_key:
    raise ValueError("OPENROUTER_API_KEY is missing from .env")


client = OpenAI(
    timeout=30.0,
    base_url="https://openrouter.ai/api/v1",
    api_key=api_key,
    max_retries=0
)


MAX_ATTEMPTS = 3


def get_retry_after(error):
    retry_after = error.response.headers.get("retry-after")

    if not retry_after:
        return None

    try:
        return float(retry_after)

    except ValueError:
        try:
            retry_time = parsedate_to_datetime(retry_after)

            return max(
                0,
                (retry_time - datetime.now(timezone.utc)).total_seconds()
            )

        except (ValueError, TypeError):
            return None

def generate_response(user_input: str):

    try:
        for attempt in range(MAX_ATTEMPTS):

            try:
                start_time = time.perf_counter()

                response = client.chat.completions.create(
                    model="liquid/lfm-3-1.7b:free",
                    messages=[
                        {
                            "role": "system",
                            "content": "Classify the support ticket accurately."
                        },
                        {
                            "role": "user",
                            "content": user_input
                        }
                    ],
                    response_format={
                        "type": "json_schema",
                        "json_schema": {
                            "name": "ticket_classification",
                            "strict": True,
                            "schema": {
                                **TicketClassification.model_json_schema(),
                                "additionalProperties": False
                            }
                        }
                    },
                    max_tokens=500
                )

                latency = time.perf_counter() - start_time

                logger.info(
                    "AI request successful | request_id=%s | model=%s | latency=%.3fs",
                    response.id,
                    response.model,
                    latency
                )

                if response.usage:
                    logger.info(
                        "Token usage | prompt=%s | completion=%s | total=%s",
                        response.usage.prompt_tokens,
                        response.usage.completion_tokens,
                        response.usage.total_tokens
                    )

                    cost=getattr(response.usage,"cost",None)

                    if cost is not None:
                        logger.info("Request cost: %s OpenRouter credits", cost)
                    else:
                        logger.info("Request cost unavailable")

                break

            except RateLimitError as e:

                if attempt == MAX_ATTEMPTS - 1:
                    logger.error("Rate limit reached. Maximum retries exhausted.")
                    raise

                retry_delay = get_retry_after(e)

                if retry_delay is None:
                    retry_delay = min(2 ** attempt, 30) + random.uniform(0, 1)

                if retry_delay > 30:
                    logger.warning(
                        "Provider requested a retry delay of %.2f seconds. "
                        "Exceeds our 30-second retry limit.",
                        retry_delay
                    )
                    raise

                logger.warning(
                    "Rate limit received. Retrying in %.2f seconds. Attempt %s/%s",
                    retry_delay, attempt + 1, MAX_ATTEMPTS
                )

                time.sleep(retry_delay)

            except (APITimeoutError, APIConnectionError):
                if attempt == MAX_ATTEMPTS - 1:
                    raise

                delay = (2 ** attempt) + random.uniform(0, 0.5)

                

                print(
                    f"Temporary provider error. "
                    f"Retrying in {delay:.2f} seconds..."
                )

                time.sleep(delay)


            except APIStatusError as e:

                if e.status_code not in (500, 502, 503, 504):
                    raise

                if attempt == MAX_ATTEMPTS - 1:
                    logger.error(
                        "Provider server error. Maximum retries exhausted. Status=%s",
                        e.status_code
                    )
                    raise

                delay = (2 ** attempt) + random.uniform(0, 0.5)

                logger.warning(
                    "Provider server error %s. Retrying in %.2f seconds. Attempt %s/%s",
                    e.status_code,
                    delay,
                    attempt + 1,
                    MAX_ATTEMPTS
                )

                time.sleep(delay)

        choice = response.choices[0]

        if choice.finish_reason == "length":
            raise RuntimeError("The model response was truncated.")

        if not choice.message.content:
            raise RuntimeError("The model returned no text response.")

        # Return complete response and measured latency.
        return response, latency

    except AuthenticationError:
        print("Invalid or missing API key")
        raise

    except RateLimitError:
        print("Rate limit or quota reached")
        raise

    except NotFoundError:
        print("Model or resource not found")
        raise

    except APITimeoutError:
        print("AI provider request timed out")
        raise

    except APIConnectionError:
        print("Unable to connect with AI provider")
        raise

    except APIStatusError as e:
        print(f"HTTP status error: {e.status_code}")
        raise


if __name__ == "__main__":

    user_input = "I was charged twice for my subscription."

    response, latency = generate_response(user_input)

    choice = response.choices[0]

    print("\nAI Classification:")
    print(choice.message.content)

    print("\n--- API Metadata ---")

    print("Request ID:", response.id)
    print("Model:", response.model)
    print("Latency:", round(latency, 3), "seconds")

    if response.usage:
        print("Prompt Tokens:", response.usage.prompt_tokens)
        print("Completion Tokens:", response.usage.completion_tokens)
        print("Total Tokens:", response.usage.total_tokens)
    else:
        print("Token usage unavailable.")

    print("Finish Reason:", choice.finish_reason)
