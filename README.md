# The Agent Auditor

A secure proxy layer for AI Agents that enforces business policies in real-time.

## Features

- **Financial Guardrail**: Blocks discounts > 20% and unapproved refunds.
- **Competitor Check**: Masks mentions of Amazon or eBay.
- **PII Scrubber**: Redacts emails and phone numbers.
- **Transaction Safety**: Blocks transactions over $100.

## Setup

1.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

2.  **Environment Variables**:
    - Ensure `.env` contains your `OPENAI_API_KEY`.

3.  **Run the Server**:
    ```bash
    uvicorn main:app --reload
    ```

4.  **Access the Demo UI**:
    - Open [http://localhost:8000](http://localhost:8000) in your browser.

## Testing

Run the included test suite to verify the guardrails:

```bash
python test_suite.py
```
