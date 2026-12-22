# Discovery note — Dellivery NDR Rescue

> Draft based on the challenge statement. Validate and refine after reviewing the client brief, kickoff transcript, and pilot dataset.

## Users and workflow
- **Primary user — delivery operations agent:** currently calls customers manually after a non-delivery report (NDR), records the response, and coordinates a reattempt, address correction, prepaid conversion, or return-to-origin (RTO).
- **Customer:** receives an outreach message, explains the delivery issue, chooses a resolution, and receives confirmation.
- **Operations lead:** monitors recovery performance, exceptions, safety, and agent workload; can take over a conversation.
- **Transport management system (TMS):** source of NDR/shipment state and destination for validated outcome write-backs.

## Problem and success metrics
The brief states that about 18% of cash-on-delivery orders fail on the first attempt and an RTO costs ₹150–₹200. The pilot should measure:
- **Contacted rate:** unique NDR shipments with a customer response / eligible NDR shipments contacted.
- **Resolution rate:** conversations ending in a validated outcome / conversations started.
- **Rescue rate:** eligible failed deliveries converted to a confirmed reattempt or other non-RTO resolution / eligible NDR shipments.
- **Reattempt success:** rescued shipments subsequently delivered / rescued shipments with a completed reattempt.
- **Time to resolve:** time from conversation start to confirmed outcome.
- **Safety and reliability:** opt-out compliance, human handoff rate, invalid address/pincode rate, duplicate write-backs, and failed TMS writes.

## Scope
- Read paginated NDR events from the mock TMS and start the correct conversation for an AWB.
- Offer a WhatsApp-style web chat supporting English, Hindi, Hinglish, and Tamil.
- Collect and validate a new delivery slot, corrected address plus pincode, landmark, prepaid switch, or explicit refusal/RTO confirmation.
- Confirm the selected outcome to the customer and write it to the TMS.
- Maintain a per-shipment event timeline and operations console with filters, conversation view, metrics, and human takeover.
- Provide one reminder for no response; respect STOP immediately; close politely on refusal or abuse.
- Mask PII before LLM prompts and application logs; never promise refunds or discounts.

## Non-scope for the 48-hour pilot
- Production WhatsApp Business onboarding or real carrier dispatch integrations.
- Autonomous refunds, discounts, or policy exceptions.
- Replacing the TMS as the system of record.
- Unverified voice calls. Voice is a bonus only after mandatory flows pass live tests.

## Risks and mitigations
- **TMS latency, 429s, and intermittent 5xx:** conservative rate limiting, Retry-After handling, exponential backoff, timeouts, and visible failure states.
- **Lost write response / duplicate actions:** stable idempotency key per logical shipment action; reconcile shipment state before retrying ambiguous writes.
- **Incorrect agent interpretation:** structured outcomes, explicit customer confirmation, validation, and human takeover for uncertainty.
- **Address quality:** require pincode and serviceability validation before writing corrected address.
- **Language and abusive/off-topic content:** preserve customer language, use safe fallback responses, and close or hand off according to policy.
- **PII exposure:** mask phone/address in prompts and logs; keep secrets in environment variables.

## Pilot decision principle
Prefer a smaller set of end-to-end flows that work reliably against the live sandbox over a broad set of simulated features. All mandatory evaluation endpoints and customer journeys must be exercised against the deployed application.
