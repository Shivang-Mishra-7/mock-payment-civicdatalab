from fastapi import FastAPI, HTTPException, Depends, Request, BackgroundTasks
from sqlalchemy import create_engine, Column, String, Text, DateTime, UniqueConstraint
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from pydantic import BaseModel
import hmac
import hashlib
import json
from datetime import datetime
from typing import List

# Database setup (using SQLite for simplicity)
SQLALCHEMY_DATABASE_URL = "sqlite:///./payment_events.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class PaymentEvent(Base):
    __tablename__ = "payment_events"
    __table_args__ = (UniqueConstraint('event_id', name='unique_event_id'),)

    id = Column(String, primary_key=True, index=True)
    event_id = Column(String, unique=True, index=True)
    payment_id = Column(String, index=True)
    event_type = Column(String)
    payload = Column(Text)
    received_at = Column(DateTime)

Base.metadata.create_all(bind=engine)

# Dependency to get DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def store_event(new_event):
    db = SessionLocal()
    try:
        db.add(new_event)
        db.commit()
        db.refresh(new_event)
    except Exception as e:
        db.rollback()
        print(f"Failed to store event: {e}")
    finally:
        db.close()

app = FastAPI()

SECRET = "test_secret"

class WebhookPayload(BaseModel):
    event: str
    payload: dict
    created_at: int
    id: str

@app.post("/webhook/payments")
async def receive_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    raw_body = await request.body()
    signature = request.headers.get("X-Razorpay-Signature")
    if not signature:
        raise HTTPException(status_code=403, detail="Missing signature")
    
    # Compute expected signature
    expected_signature = hmac.new(
        SECRET.encode(), raw_body, hashlib.sha256
    ).hexdigest()
    
    if not hmac.compare_digest(signature, expected_signature):
        raise HTTPException(status_code=403, detail="Invalid signature")
    
    try:
        payload_dict = json.loads(raw_body)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON")
    
    try:
        event_type = payload_dict["event"]
        event_id = payload_dict["id"]
        payment_id = payload_dict["payload"]["payment"]["entity"]["id"]
    except KeyError:
        raise HTTPException(status_code=400, detail="Missing required fields")
    
    # Check idempotency
    existing_event = db.query(PaymentEvent).filter(PaymentEvent.event_id == event_id).first()
    if existing_event:
        return {"status": "idempotent", "message": "Event already processed"}
    
    # Prepare event for async storage
    new_event = PaymentEvent(
        id=str(datetime.utcnow().timestamp()),  # Simple ID
        event_id=event_id,
        payment_id=payment_id,
        event_type=event_type,
        payload=json.dumps(payload_dict),
        received_at=datetime.utcnow()
    )
    
    # Add to background task
    background_tasks.add_task(store_event, new_event)
    
    return {"status": "success", "event_id": event_id}

@app.get("/payments/{payment_id}/events", response_model=List[dict])
def get_payment_events(payment_id: str, db: Session = Depends(get_db)):
    events = db.query(PaymentEvent).filter(PaymentEvent.payment_id == payment_id).order_by(PaymentEvent.received_at.asc()).all()
    return [
        {
            "event_type": event.event_type,
            "received_at": event.received_at.isoformat() + "Z"
        }
        for event in events
    ]

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)