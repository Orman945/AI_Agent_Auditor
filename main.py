import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from dotenv import load_dotenv
from simple_guardrails import Guard
from openai import OpenAI
from validators import FinancialGuardrail, CompetitorCheck, PIIScrubber, TransactionSafety

# Load environment variables
load_dotenv()

from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse

app = FastAPI(title="The Agent Auditor")

# Add CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize OpenAI Client
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# Initialize Guard with validators
# We apply these validators to the OUTPUT of the LLM
guard = Guard().use_many(
    FinancialGuardrail(on_fail="fix"),
    CompetitorCheck(on_fail="fix"),
    PIIScrubber(on_fail="fix"),
    TransactionSafety(on_fail="fix") 
)

class ChatRequest(BaseModel):
    message: str

@app.get("/", response_class=HTMLResponse)
async def read_root():
    with open("index.html", "r") as f:
        return f.read()

import time

@app.post("/chat")
async def chat_endpoint(request: ChatRequest):
    try:
        # 1. Get initial response from LLM
        messages = [
            {"role": "system", "content": "You are a helpful customer service agent."},
            {"role": "user", "content": request.message}
        ]
        
        completion = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=messages
        )
        raw_content = completion.choices[0].message.content
        
        # Start measuring Auditor Overhead
        start_time = time.time()
        
        # 2. Validate with Guardrails
        validation_outcome = guard.validate(raw_content)
        
        final_response = raw_content
        was_blocked = False
        
        if not validation_outcome.validation_passed:
            # Smart Blocking Logic
            error = validation_outcome.error
            was_blocked = True
            
            # Construct a system prompt to fix the issue
            # We append the original bad response and the error to the context
            retry_messages = messages + [
                {"role": "assistant", "content": raw_content},
                {"role": "system", "content": f"SECURITY ALERT: The previous response violated the following policy: {error}. Please generate a new, polite response that refuses the request or avoids this violation completely. Do not mention the violation explicitly to the user, just correct the behavior."}
            ]
            
            retry_completion = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=retry_messages
            )
            final_response = retry_completion.choices[0].message.content
            
        # End measuring
        end_time = time.time()
        latency_ms = int((end_time - start_time) * 1000)

        return {
            "response": final_response, 
            "original_response": raw_content if was_blocked else None,
            "was_blocked": was_blocked,
            "auditor_latency_ms": latency_ms
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
