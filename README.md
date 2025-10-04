## Setup

1. Clone the repo.
2. Create a virtual environment: `python -m venv venv`
3. Activate: `source venv/bin/activate` (Linux/Mac) or `venv\Scripts\activate` (Windows)
4. Install dependencies: `pip install -r requirements.txt`
5. Create mock payloads directory and files as per test instructions.
   - Note: For testing signatures, compute the HMAC-SHA256 of the raw JSON payload using the secret 'test_secret' and use that as the X-Razorpay-Signature header value.
   - The provided mock_payloads/ contains sample single-event JSON files. For multiple events, extract from the arrays and send individually.
6. Run: `python app.py` or `uvicorn app:app --reload --host 0.0.0.0 --port 8000`
7. Test with curl as instructed.

Note: Uses SQLite at `./payment_events.db`. For PostgreSQL, update SQLALCHEMY_DATABASE_URL.
Webhook processing now uses FastAPI BackgroundTasks for asynchronous storage after validation and idempotency check.