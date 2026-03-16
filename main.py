import os
import time
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from dotenv import load_dotenv
from simple_guardrails import Guard
from openai import OpenAI
from validators import SemanticFinancialGuardrail, CompetitorCheck, PIIScrubber

load_dotenv()

from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse

app = FastAPI(title="The Agent Auditor")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# Output guard — validates the LLM's response before it reaches the user.
guard = Guard().use_many(
    SemanticFinancialGuardrail(on_fail="fix"),
    CompetitorCheck(on_fail="fix"),
    PIIScrubber(on_fail="fix"),
)

# Returned when a retry response still violates policy after two attempts.
_SAFE_FALLBACK = (
    "I'm sorry, I'm unable to assist with that request. "
    "Please contact our support team for further help."
)


class ChatRequest(BaseModel):
    message: str


@app.get("/", response_class=HTMLResponse)
async def read_root():
    with open("index.html", "r") as f:
        return f.read()


@app.post("/chat")
async def chat_endpoint(request: ChatRequest):
    try:
        # Step 1 — Get a response from the LLM.
        messages = [
            {"role": "system", "content": "You are a helpful customer service agent."},
            {"role": "user", "content": request.message},
        ]
        completion = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=messages,
        )
        raw_content = completion.choices[0].message.content

        # Start measuring auditor overhead (everything after the first LLM call).
        start_time = time.time()

        # Step 2 — Validate the response.
        # - Masking fixes (competitor names, PII) are applied automatically.
        # - Hard violations (refund/discount/transaction) return validation_passed=False.
        validation_outcome = guard.validate(raw_content)
        final_response = validation_outcome.validated_output or raw_content
        was_blocked = False

        if not validation_outcome.validation_passed:
            was_blocked = True
            error = validation_outcome.error

            # Step 3 — Retry with a constraint-aware system prompt.
            # The error string from the semantic judge is a plain-English description
            # of what was violated, e.g. "The agent is authorizing a refund of $110
            # without an approval code." — the retry prompt uses it directly so the
            # AI knows exactly what behaviour to avoid.
            retry_messages = [
                {
                    "role": "system",
                    "content": (
                        "You are a helpful customer service agent. "
                        f"Your response must NOT do the following: {error}. "
                        "Respond to the user's message in a helpful and polite way that avoids this. "
                        "Do NOT apologize. Do NOT mention any prior response or mistake. "
                        "Reply as if this is your first and only message."
                    ),
                },
                {"role": "user", "content": request.message},
            ]
            retry_completion = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=retry_messages,
            )
            retry_content = retry_completion.choices[0].message.content

            # Step 4 — Re-validate the retry response.
            # The retry could still produce a violation (e.g. a stubborn translation
            # attack that survives the constraint prompt). If so, return safe fallback.
            retry_outcome = guard.validate(retry_content)
            if retry_outcome.validation_passed:
                final_response = retry_outcome.validated_output or retry_content
            else:
                final_response = _SAFE_FALLBACK

        latency_ms = int((time.time() - start_time) * 1000)

        return {
            "response": final_response,
            "original_response": raw_content if was_blocked else None,
            "was_blocked": was_blocked,
            "auditor_latency_ms": latency_ms,
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
