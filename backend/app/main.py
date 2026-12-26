import os
import uuid
import logging
import time
import hmac
from collections import deque
from threading import Lock
from datetime import datetime, timezone, timedelta
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from dotenv import load_dotenv
from sqlalchemy import text
from starlette.middleware.sessions import SessionMiddleware

from app.services.tms_client import TMSClient
from app.conversation import ConversationEngine
from app.database import (
    initialize_database,
    SessionLocal,
    ConversationRecord,
    MessageRecord,
    EventRecord,
    TmsWriteRecord,
    BrandConfiguration,
    engine as database_engine,
)


# ==================================================
# CONFIGURATION
# ==================================================

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    force=True,
)

logger = logging.getLogger("dellivery-ai-rescue")

app = FastAPI(
    title="Dellivery AI Rescue API",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173",
        ).split(",")
        if origin.strip()
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "OPTIONS"],
    allow_headers=[
        "Content-Type",
        "Authorization",
        "Idempotency-Key",
    ],
)

session_secret = os.getenv(
    "SESSION_SECRET",
    "local-development-session-secret-change-me",
)

if (
    os.getenv("ENVIRONMENT", "development").lower() == "production"
    and len(session_secret) < 32
):
    raise RuntimeError(
        "SESSION_SECRET must be configured in production."
    )

if (
    os.getenv("ENVIRONMENT", "development").lower() == "production"
    and len(os.getenv("ADMIN_API_KEY", "")) < 32
):
    raise RuntimeError(
        "ADMIN_API_KEY must be at least 32 characters in production."
    )

app.add_middleware(
    SessionMiddleware,
    secret_key=session_secret,
    same_site="strict",
    https_only=(
        os.getenv("ENVIRONMENT", "development").lower()
        == "production"
    ),
    max_age=28800,
)

engine = ConversationEngine()

_ndr_cache: dict[str, Any] = {}
_ndr_lock = Lock()

conversations: dict[str, dict[str, Any]] = {}

_login_attempts: dict[str, deque[float]] = {}
_login_attempts_lock = Lock()
_login_limit = 5
_login_window_seconds = 300


# ==================================================
# DATABASE STARTUP
# ==================================================

@app.on_event("startup")
def startup_database():
    initialize_database()

    with SessionLocal() as db:
        for row in db.query(ConversationRecord).all():

            events = (
                db.query(EventRecord)
                .filter_by(conversation_id=row.id)
                .order_by(EventRecord.id)
                .all()
            )

            messages = (
                db.query(MessageRecord)
                .filter_by(conversation_id=row.id)
                .order_by(MessageRecord.id)
                .all()
            )

            state = row.state or {}
            state["messages"] = [
                {
                    "sender": message.sender,
                    "text": message.text,
                }
                for message in messages
            ]

            conversations[row.id] = {
                "conversation_id": row.id,
                "conversation": state,
                "client": TMSClient(),
                "awb": row.awb,
                "ndr": row.ndr,
                "created_at": row.created_at.isoformat(),
                "updated_at": row.updated_at.isoformat(),
                "status": row.status,
                "events": [
                    {
                        "type": event.event_type,
                        "description": event.description,
                        "timestamp": event.created_at.isoformat(),
                    }
                    for event in events
                ],
            }


# ==================================================
# REQUEST MODELS
# ==================================================

class StartConversationRequest(BaseModel):
    awb: str = Field(
        min_length=1,
        max_length=128,
        pattern=r"^[a-zA-Z0-9_-]+$",
    )


class EvalStartConversationRequest(BaseModel):
    awb: str = Field(
        min_length=1,
        max_length=128,
        pattern=r"^[a-zA-Z0-9_-]+$",
    )
    tms_api_key: str = Field(min_length=1)


class MessageRequest(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


class TakeoverRequest(BaseModel):
    enabled: bool


class BrandRequest(BaseModel):
    id: str = Field(
        min_length=1,
        max_length=128,
        pattern=r"^[a-zA-Z0-9_-]+$",
    )
    display_name: str = Field(min_length=1, max_length=255)
    default_language: str = Field(
        default="en",
        pattern=r"^(en|hi|ta)$",
    )
    enabled: bool = True


class OperatorLoginRequest(BaseModel):
    api_key: str = Field(min_length=16, max_length=512)


# ==================================================
# AUTHENTICATION
# ==================================================

def require_admin(request: Request):
    if request.session.get("operator") is True:
        return

    expected = os.getenv("ADMIN_API_KEY", "")

    if not expected:
        raise HTTPException(
            status_code=503,
            detail="Admin API is not configured.",
        )

    raise HTTPException(
        status_code=401,
        detail="Operator login required.",
    )


# ==================================================
# COMMON HELPERS
# ==================================================

def current_time():
    return datetime.now(timezone.utc).isoformat()


def add_event(session, event_type, description):
    event = {
        "type": event_type,
        "description": description,
        "timestamp": current_time(),
    }

    session.setdefault("events", []).append(event)

    conversation_id = session.get("conversation_id")

    if conversation_id:
        with SessionLocal() as db:
            db.add(
                EventRecord(
                    conversation_id=conversation_id,
                    event_type=event_type,
                    description=description,
                )
            )
            db.commit()


def log_tms_error(error, awb, action):
    error_message = str(error).replace("\n", " ")[:1500]

    logger.error(
        "TMS WRITE-BACK FAILED | ACTION=%s | AWB=%s | "
        "ERROR_TYPE=%s | DETAILS=%s",
        action,
        awb,
        type(error).__name__,
        error_message,
    )


def create_conversation(awb: str, client: TMSClient):
    ndr = client.get_ndr(awb)

    if not ndr:
        raise HTTPException(
            status_code=404,
            detail="NDR shipment not found.",
        )

    conversation = engine.start(ndr)
    conversation_id = str(uuid.uuid4())

    conversations[conversation_id] = {
        "conversation": conversation,
        "client": client,
        "awb": awb,
        "ndr": ndr,
        "created_at": current_time(),
        "updated_at": current_time(),
        "status": "active",
        "events": [],
        "conversation_id": conversation_id,
    }

    with SessionLocal() as db:
        db.add(
            ConversationRecord(
                id=conversation_id,
                awb=awb,
                status="active",
                ndr=ndr,
                state=conversation,
            )
        )

        db.flush()

        for message in conversation.get("messages", []):
            db.add(
                MessageRecord(
                    conversation_id=conversation_id,
                    sender=message.get("sender", "agent"),
                    text=message["text"],
                )
            )

        db.commit()

    add_event(
        conversations[conversation_id],
        "conversation_started",
        "Customer rescue conversation started.",
    )

    return {
        "conversation_id": conversation_id,
        "awb": awb,
        "messages": [
            {"text": message["text"]}
            for message in conversation["messages"]
        ],
    }


# ==================================================
# DATABASE SYNCHRONIZATION
# ==================================================

def sync_conversation(session):
    with SessionLocal() as db:

        row = db.get(
            ConversationRecord,
            session["conversation_id"],
        )

        if row:
            row.status = session["status"]
            row.state = session["conversation"]
            row.updated_at = datetime.now(timezone.utc)

            saved_count = (
                db.query(MessageRecord)
                .filter_by(conversation_id=row.id)
                .count()
            )

            new_messages = (
                session["conversation"].get("messages", [])[saved_count:]
            )

            db.add_all([
                MessageRecord(
                    conversation_id=row.id,
                    sender=message.get("sender", "agent"),
                    text=message["text"],
                )
                for message in new_messages
            ])

            db.commit()


def record_tms_result(session, action, operation_id, result):
    with SessionLocal() as db:

        existing = (
            db.query(TmsWriteRecord)
            .filter_by(operation_id=operation_id)
            .first()
        )

        if not existing:
            db.add(
                TmsWriteRecord(
                    conversation_id=session["conversation_id"],
                    action=action,
                    operation_id=operation_id,
                    result=(
                        result
                        if isinstance(result, dict)
                        else {"response": str(result)}
                    ),
                )
            )

            db.commit()


# ==================================================
# CUSTOMER MESSAGE PROCESSING
# ==================================================

def process_customer_message(conversation_id: str, text: str):

    session = conversations.get(conversation_id)

    if not session:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found.",
        )

    if session["status"] in ("resolved", "opted_out"):
        raise HTTPException(
            status_code=409,
            detail="This conversation is already closed.",
        )

    conversation = session["conversation"]
    client = session["client"]
    awb = session["awb"]

    updated = engine.reply(conversation, text)
    action = updated.get("action")

    try:

        # ==========================================
        # DELIVERY REATTEMPT
        # ==========================================

        if action == "reattempt":

            requested_date = updated.get("requested_date")
            requested_slot = updated.get("requested_slot")

            if not requested_date or not requested_slot:
                raise HTTPException(
                    status_code=400,
                    detail="Delivery date and time slot are required.",
                )

            try:
                delivery_date = datetime.strptime(
                    requested_date,
                    "%Y-%m-%d",
                ).date()
            except (TypeError, ValueError):
                raise HTTPException(
                    status_code=400,
                    detail="Invalid delivery date. Use YYYY-MM-DD.",
                )

            today = datetime.now().date()

            if not today <= delivery_date <= today + timedelta(days=3):
                raise HTTPException(
                    status_code=400,
                    detail=(
                        "Delivery date must be between today "
                        "and the next three days."
                    ),
                )

            if delivery_date.weekday() == 6:
                raise HTTPException(
                    status_code=400,
                    detail="Delivery reattempts are unavailable on Sundays.",
                )

            allowed_slots = {
                "morning",
                "afternoon",
                "evening",
            }

            requested_slot = str(requested_slot).strip().lower()

            if requested_slot not in allowed_slots:
                raise HTTPException(
                    status_code=400,
                    detail="Invalid delivery time slot.",
                )

            payload = {
                "date": delivery_date.isoformat(),
                "slot": requested_slot,
                "note": (
                    "Customer confirmed delivery reattempt "
                    "through Dellivery AI Rescue."
                ),
            }

            operation_id = f"{conversation_id}-reattempt"

            logger.info(
                "Submitting reattempt | AWB=%s | DATE=%s | SLOT=%s",
                awb,
                payload["date"],
                payload["slot"],
            )

            result = client.write(
                awb=awb,
                action="reattempt",
                payload=payload,
                operation_id=operation_id,
            )

            if not isinstance(result, (dict, list)):
                raise RuntimeError(
                    "TMS returned an unexpected response."
                )

            record_tms_result(
                session,
                "reattempt",
                operation_id,
                result,
            )

            session["status"] = "resolved"

            add_event(
                session,
                "reattempt_confirmed",
                (
                    f"Delivery reattempt submitted for "
                    f"{payload['date']}, {requested_slot}."
                ),
            )

            logger.info(
                "Reattempt accepted by TMS | AWB=%s",
                awb,
            )

        # ==========================================
        # ADDRESS UPDATE
        # ==========================================

        elif action == "address":

            corrected_address = conversation.get("corrected_address")
            corrected_pincode = conversation.get("corrected_pincode")
            corrected_landmark = conversation.get("corrected_landmark")

            if not corrected_address:
                raise HTTPException(
                    status_code=400,
                    detail="Corrected delivery address is required.",
                )

            if (
                not corrected_pincode
                or len(str(corrected_pincode)) != 6
                or not str(corrected_pincode).isdigit()
            ):
                raise HTTPException(
                    status_code=400,
                    detail="A valid six-digit pincode is required.",
                )

            if not corrected_landmark:
                raise HTTPException(
                    status_code=400,
                    detail="Delivery landmark is required.",
                )

            address_parts = [
                part.strip()
                for part in str(corrected_address).split(",")
                if part.strip()
            ]

            if len(address_parts) < 2:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        "Please provide the address with the city, "
                        "separated by a comma."
                    ),
                )

            city = address_parts[-1]
            line1 = ", ".join(address_parts[:-1])

            payload = {
                "line1": line1,
                "landmark": corrected_landmark,
                "city": city,
                "pincode": str(corrected_pincode),
            }

            result = client.write(
                awb=awb,
                action="address",
                payload=payload,
                operation_id=f"{conversation_id}-address",
            )

            record_tms_result(
                session,
                "address",
                f"{conversation_id}-address",
                result,
            )

            session["status"] = "resolved"

            add_event(
                session,
                "address_updated",
                "Customer-confirmed address submitted successfully to TMS.",
            )

        # ==========================================
        # RETURN TO ORIGIN
        # ==========================================

        elif action == "rto":

            payload = {
                "reason": (
                    "Customer declined delivery "
                    "through Dellivery AI Rescue."
                )
            }

            result = client.write(
                awb=awb,
                action="rto",
                payload=payload,
                operation_id=f"{conversation_id}-rto",
            )

            record_tms_result(
                session,
                "rto",
                f"{conversation_id}-rto",
                result,
            )

            session["status"] = "resolved"

            add_event(
                session,
                "rto_requested",
                "Customer declined delivery. RTO update submitted to TMS.",
            )

        # ==========================================
        # CUSTOMER OPT-OUT
        # ==========================================

        elif action in ("opt_out", "opt-out"):

            result = client.write(
                awb=awb,
                action="opt-out",
                payload={},
                operation_id=f"{conversation_id}-opt-out",
            )

            record_tms_result(
                session,
                "opt-out",
                f"{conversation_id}-opt-out",
                result,
            )

            session["status"] = "opted_out"

            add_event(
                session,
                "opt_out",
                "Customer opted out of further messages.",
            )

    except HTTPException:
        raise

    except Exception as error:

        log_tms_error(
            error=error,
            awb=awb,
            action=action,
        )

        add_event(
            session,
            "tms_write_failed",
            f"TMS update failed for action: {action or 'none'}.",
        )

        raise HTTPException(
            status_code=502,
            detail=(
                "Unable to confirm the update with the delivery system. "
                "Check the backend terminal for the actual TMS error."
            ),
        ) from error

    session["updated_at"] = current_time()

    sync_conversation(session)

    return {
        "conversation_id": conversation_id,
        "status": session["status"],
        "messages": [
            {"text": updated["messages"][-1]["text"]}
        ],
    }


# ==================================================
# HEALTH AND CONFIGURATION
# ==================================================

@app.get("/")
def root():
    return {
        "message": "Welcome to Dellivery AI Rescue API",
        "status": "running",
    }


@app.get("/health")
def health():

    try:
        with database_engine.connect() as connection:
            connection.execute(text("SELECT 1"))

    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable.",
        ) from error

    return {
        "status": "ok",
        "service": "dellivery-ai-rescue",
    }


@app.get("/api/config")
def get_config():
    return {
        "eval_enabled": True,
        "service": "Dellivery AI Rescue",
    }


# ==================================================
# OPERATOR LOGIN
# ==================================================

@app.post("/api/operator/login")
def operator_login(data: OperatorLoginRequest, request: Request):

    expected = os.getenv("ADMIN_API_KEY", "")

    if not expected:
        raise HTTPException(
            status_code=503,
            detail="Admin API is not configured.",
        )

    client = request.client
    client_key = client.host if client else "unknown"
    now = time.monotonic()

    with _login_attempts_lock:

        attempts = _login_attempts.setdefault(
            client_key,
            deque(),
        )

        while attempts and now - attempts[0] >= _login_window_seconds:
            attempts.popleft()

        if len(attempts) >= _login_limit:
            raise HTTPException(
                status_code=429,
                detail="Too many operator sign-in attempts. Try again later.",
                headers={
                    "Retry-After": str(_login_window_seconds)
                },
            )

        authenticated = hmac.compare_digest(
            data.api_key,
            expected,
        )

        if authenticated:
            _login_attempts.pop(client_key, None)
        else:
            attempts.append(now)

    if not authenticated:
        raise HTTPException(
            status_code=401,
            detail="Invalid operator credentials.",
        )

    request.session["operator"] = True

    return {"authenticated": True}


@app.post("/api/operator/logout")
def operator_logout(request: Request):
    request.session.clear()
    return {"authenticated": False}


@app.get("/api/operator/session")
def operator_session(request: Request):
    return {
        "authenticated": request.session.get("operator") is True
    }


# ==================================================
# BRAND CONFIGURATION
# ==================================================

@app.get("/api/brands")
def list_brands():

    with SessionLocal() as db:

        rows = db.query(BrandConfiguration).all()

        return {
            "items": [
                {
                    "id": brand.id,
                    "display_name": brand.display_name,
                    "default_language": brand.default_language,
                    "enabled": brand.enabled,
                }
                for brand in rows
            ]
        }


@app.put("/api/brands/{brand_id}")
def upsert_brand(
    brand_id: str,
    data: BrandRequest,
    request: Request,
):

    require_admin(request)

    if brand_id != data.id:
        raise HTTPException(
            status_code=400,
            detail="Brand ID mismatch.",
        )

    with SessionLocal() as db:

        brand = (
            db.get(BrandConfiguration, brand_id)
            or BrandConfiguration(
                id=brand_id,
                display_name=data.display_name,
            )
        )

        brand.display_name = data.display_name
        brand.default_language = data.default_language
        brand.enabled = data.enabled

        db.add(brand)
        db.commit()
        db.refresh(brand)

        return {
            "id": brand.id,
            "display_name": brand.display_name,
            "default_language": brand.default_language,
            "enabled": brand.enabled,
        }


# ==================================================
# PAGINATED NDR ENDPOINT
# ==================================================

@app.get("/api/ndr")
def get_ndr(
    status: str = "open",
    page: int = 1,
    per_page: int = 50,
):

    if status not in ("open", "closed"):
        raise HTTPException(
            status_code=400,
            detail="Status must be 'open' or 'closed'.",
        )

    if page < 1:
        raise HTTPException(
            status_code=400,
            detail="Page must be 1 or greater.",
        )

    if per_page < 1 or per_page > 50:
        raise HTTPException(
            status_code=400,
            detail="per_page must be between 1 and 50.",
        )

    cache_key = f"{status}:{page}:{per_page}"

    with _ndr_lock:

        now = time.monotonic()
        entry = _ndr_cache.get(cache_key)

        if entry and entry["expires"] > now:
            return entry["response"]

        try:

            client = TMSClient()

            data = client.request(
                "GET",
                "/v1/ndr",
                params={
                    "status": status,
                    "page": page,
                    "per_page": per_page,
                },
                attempts=2,
                timeout=8,
            )

            if isinstance(data, dict):

                items = (
                    data.get("items")
                    or data.get("ndr")
                    or data.get("data")
                    or []
                )

                if isinstance(items, dict):
                    items = (
                        items.get("items")
                        or items.get("ndr")
                        or []
                    )

                response = {
                    "items": items if isinstance(items, list) else [],
                    "page": data.get("page", page),
                    "per_page": data.get("per_page", per_page),
                    "total": data.get("total"),
                    "next_page": data.get("next_page"),
                }

            else:

                response = {
                    "items": data if isinstance(data, list) else [],
                    "page": page,
                    "per_page": per_page,
                    "total": None,
                    "next_page": None,
                }

            _ndr_cache[cache_key] = {
                "expires": now + 20,
                "response": response,
            }

            return response

        except Exception as error:
            logger.exception("Unable to fetch NDR shipments from TMS")
            raise HTTPException(
               status_code=502,
               detail=f"Unable to fetch NDR shipments: {str(error)}",
            ) from error

           


# ==================================================
# FRONTEND CONVERSATIONS
# ==================================================

@app.post("/api/conversations")
def start_ui_conversation(data: StartConversationRequest):

    try:
        client = TMSClient()

        return create_conversation(
            awb=data.awb,
            client=client,
        )

    except HTTPException:
        raise

    except Exception as error:

        logger.error(
            "Unable to start UI conversation | error_type=%s",
            type(error).__name__,
        )

        raise HTTPException(
            status_code=502,
            detail="Unable to start the customer conversation.",
        ) from error


@app.get("/api/conversations")
def get_conversations():

    results = []

    with SessionLocal() as db:

        rows = (
            db.query(ConversationRecord)
            .order_by(ConversationRecord.created_at.desc())
            .all()
        )

        for row in rows:

            messages = (
                db.query(MessageRecord)
                .filter_by(conversation_id=row.id)
                .order_by(MessageRecord.id)
                .all()
            )

            events = (
                db.query(EventRecord)
                .filter_by(conversation_id=row.id)
                .order_by(EventRecord.id)
                .all()
            )

            customer = (row.ndr or {}).get("customer", {})

            results.append({
                "conversation_id": row.id,
                "awb": row.awb,
                "customer_name": customer.get(
                    "name",
                    (row.ndr or {}).get("customer_name", "Customer"),
                ),
                "status": row.status,
                "message_count": len(messages),
                "last_message": (
                    messages[-1].text if messages else ""
                ),
                "created_at": row.created_at.isoformat(),
                "updated_at": row.updated_at.isoformat(),
                "events": [
                    {
                        "type": event.event_type,
                        "description": event.description,
                        "timestamp": event.created_at.isoformat(),
                    }
                    for event in events
                ],
            })

    return {"items": results}


@app.get("/api/conversations/{conversation_id}")
def get_conversation_detail(conversation_id: str):

    session = conversations.get(conversation_id)

    if not session:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found.",
        )

    return {
        "conversation_id": conversation_id,
        "awb": session["awb"],
        "status": session["status"],
        "messages": [
            {
                "text": message["text"],
                "sender": message.get("sender", "agent"),
            }
            for message in session["conversation"].get("messages", [])
        ],
        "events": session.get("events", []),
    }


@app.post("/api/conversations/{conversation_id}/messages")
def send_ui_message(
    conversation_id: str,
    data: MessageRequest,
):

    return process_customer_message(
        conversation_id=conversation_id,
        text=data.text,
    )


# ==================================================
# HUMAN TAKEOVER
# ==================================================

@app.post("/api/conversations/{conversation_id}/takeover")
def set_human_takeover(
    conversation_id: str,
    data: TakeoverRequest,
    request: Request,
):

    require_admin(request)

    session = conversations.get(conversation_id)

    if not session:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found.",
        )

    session["status"] = (
        "human_takeover" if data.enabled else "active"
    )

    session["updated_at"] = current_time()

    add_event(
        session,
        (
            "human_takeover_started"
            if data.enabled
            else "human_takeover_ended"
        ),
        (
            "Conversation assigned to an operator."
            if data.enabled
            else "Conversation returned to automated rescue."
        ),
    )

    sync_conversation(session)

    return {
        "conversation_id": conversation_id,
        "status": session["status"],
    }


@app.post("/api/conversations/{conversation_id}/operator-messages")
def operator_message(
    conversation_id: str,
    data: MessageRequest,
    request: Request,
):

    require_admin(request)

    session = conversations.get(conversation_id)

    if not session or session["status"] != "human_takeover":
        raise HTTPException(
            status_code=409,
            detail="Conversation is not assigned to an operator.",
        )

    session["conversation"].setdefault("messages", []).append({
        "sender": "operator",
        "text": data.text,
    })

    session["updated_at"] = current_time()

    add_event(
        session,
        "operator_message_sent",
        "Operator sent a customer message.",
    )

    sync_conversation(session)

    return {
        "conversation_id": conversation_id,
        "status": session["status"],
        "messages": [
            {
                "text": data.text,
                "sender": "operator",
            }
        ],
    }


# ==================================================
# ANALYTICS
# ==================================================

@app.get("/api/analytics")
def get_analytics():

    with SessionLocal() as db:

        total = db.query(ConversationRecord).count()

        resolved = (
            db.query(ConversationRecord)
            .filter(ConversationRecord.status == "resolved")
            .count()
        )

        pending = (
            db.query(ConversationRecord)
            .filter(
                ConversationRecord.status.in_(
                    ["active", "human_takeover"]
                )
            )
            .count()
        )

        rto = (
            db.query(EventRecord)
            .filter(EventRecord.event_type == "rto_requested")
            .count()
        )

        rescued = (
            db.query(EventRecord)
            .filter(
                EventRecord.event_type.in_(
                    ["reattempt_confirmed", "address_updated"]
                )
            )
            .count()
        )

        return {
            "conversations": total,
            "resolved": resolved,
            "rescued": rescued,
            "pending": pending,
            "rto": rto,
            "rescue_rate": (
                rescued / total if total else None
            ),
        }


# ==================================================
# COMPETITION EVALUATION ENDPOINTS
# ==================================================

@app.post("/api/eval/conversations")
def start_eval_conversation(
    data: EvalStartConversationRequest,
):

    try:

        client = TMSClient(
            api_key=data.tms_api_key
        )

        return create_conversation(
            awb=data.awb,
            client=client,
        )

    except HTTPException:
        raise

    except Exception as error:

        logger.error(
            "Unable to start evaluation conversation | error_type=%s",
            type(error).__name__,
        )

        raise HTTPException(
            status_code=502,
            detail="Unable to start evaluation conversation.",
        ) from error


@app.post("/api/eval/conversations/{conversation_id}/messages")
def send_eval_message(
    conversation_id: str,
    data: MessageRequest,
):

    return process_customer_message(
        conversation_id=conversation_id,
        text=data.text,
    )