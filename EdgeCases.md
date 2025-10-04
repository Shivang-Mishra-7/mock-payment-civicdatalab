## Edge Case

1. Ensure idempotency: 
-> The same event_id should not be processed twice." This aligns with standard practices, where the event_id (a unique identifier in the payload) serves as the idempotency key.
-> Payment providers like Stripe or Razorpay guarantee delivery but not uniqueness, so retries are common (e.g., up to 3-5 attempts over hours or days).

2. Async Usage for Registering Payments
-> BackgroundTasks (Currently used) are fire-and-forget; they don't guarantee execution if the app crashes post-response. For critical payments, pair with a durable queue like Celery.
-> For scalability, enqueue events asynchronously using a task queue like Celery (with Redis/RabbitMQ backend). This decouples webhook receipt from heavy operations like database updates or external API calls.