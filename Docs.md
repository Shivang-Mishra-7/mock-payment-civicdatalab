## API Documentation

### POST /webhook/payments

Receives webhook payload. Validates signature synchronously, checks idempotency, then stores asynchronously.

**Headers:**
- `Content-Type: application/json`
- `X-Razorpay-Signature: <hmac-sha256 of raw body with secret 'test_secret'>`

**Body:** JSON as per mock examples (single event object).

**Responses:**
- 200: Success or idempotent.
- 400: Invalid JSON or missing fields.
- 403: Missing or invalid signature.

### GET /payments/{payment_id}/events

Fetches events for a payment.

**Responses:**
- 200: Array of `{"event_type": str, "received_at": str}` sorted by received_at.