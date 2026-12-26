
"""Deterministic delivery rescue conversation flows in English, Hindi and Tamil."""

import re
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")


def today_ist():
    return datetime.now(IST).date()


LANGUAGE_MESSAGES = {
    "en": {
        "greeting": "Hello {name}. Your delivery attempt was unsuccessful. Would you like another attempt or to correct your address?",
        "ask_date": "What date works for delivery? You can say today, tomorrow, Monday, or use YYYY-MM-DD.",
        "ask_slot": "Which slot works: morning, afternoon, or evening?",
        "ask_address": "Please share the corrected street address, area and city, separated by commas.",
        "ask_pincode": "Please provide the six-digit PIN code.",
        "ask_landmark": "Please share a nearby landmark.",
        "confirm_address": "Please confirm: {address}, PIN {pincode}, near {landmark}. Reply YES or NO.",
        "address_saved": "Thank you. Your address update is being submitted for verification.",
        "refused": "Understood. I will record that you do not want this delivery.",
        "confirm": "Thank you. Your reattempt request is being submitted for {date}, {slot}.",
        "opt_out": "You are opted out of further messages.",
        "cod": "Will you have the cash payment ready for another delivery attempt?",
        "invalid_date": "That date is unavailable. Please choose a date within the next three days, excluding Sunday.",
        "invalid_reply": "Please reply YES or NO to confirm the address.",
    },
    "hi": {
        "greeting": "नमस्ते {name}। आपकी डिलीवरी नहीं हो पाई। क्या आप दोबारा डिलीवरी चाहते हैं या पता ठीक करना चाहते हैं?",
        "ask_date": "डिलीवरी के लिए कौन सी तारीख ठीक रहेगी? कल या YYYY-MM-DD लिखें।",
        "ask_slot": "कौन सा समय ठीक रहेगा: सुबह, दोपहर या शाम?",
        "ask_address": "कृपया सही सड़क, क्षेत्र और शहर का पता कॉमा से अलग करके भेजें।",
        "ask_pincode": "कृपया छह अंकों का पिन कोड भेजें।",
        "ask_landmark": "पास का कोई पहचान चिन्ह बताएं।",
        "confirm_address": "कृपया पुष्टि करें: {address}, पिन {pincode}, पास में {landmark}। हाँ या नहीं लिखें।",
        "address_saved": "धन्यवाद। आपका पता अपडेट सत्यापन के लिए भेजा जा रहा है।",
        "refused": "समझ गया। मैं दर्ज करूँगा कि आप यह डिलीवरी नहीं चाहते।",
        "confirm": "धन्यवाद। {date}, {slot} के लिए दोबारा डिलीवरी का अनुरोध भेजा जा रहा है।",
        "opt_out": "आपके लिए आगे संदेश बंद कर दिए गए हैं।",
        "cod": "क्या अगली डिलीवरी के समय नकद भुगतान तैयार रहेगा?",
        "invalid_date": "कृपया अगले तीन दिनों में रविवार के अलावा कोई तारीख चुनें।",
        "invalid_reply": "कृपया पते की पुष्टि के लिए हाँ या नहीं लिखें।",
    },
    "ta": {
        "greeting": "வணக்கம் {name}. உங்கள் பொருளை வழங்க முடியவில்லை. மீண்டும் வழங்கவா அல்லது முகவரியைத் திருத்தவா?",
        "ask_date": "எந்த தேதி உங்களுக்கு வசதியாக இருக்கும்? நாளை அல்லது YYYY-MM-DD என அனுப்பவும்.",
        "ask_slot": "எந்த நேரம் வசதி: காலை, மதியம் அல்லது மாலை?",
        "ask_address": "சரியான தெரு, பகுதி மற்றும் நகர முகவரியை கமாவால் பிரித்து அனுப்பவும்.",
        "ask_pincode": "ஆறு இலக்க அஞ்சல் குறியீட்டை அனுப்பவும்.",
        "ask_landmark": "அருகிலுள்ள அடையாள இடத்தைப் பகிரவும்.",
        "confirm_address": "உறுதிப்படுத்தவும்: {address}, அஞ்சல் குறியீடு {pincode}, அருகில் {landmark}. ஆம் அல்லது இல்லை என பதிலளிக்கவும்.",
        "address_saved": "நன்றி. முகவரி மாற்றம் சரிபார்ப்புக்கு அனுப்பப்படுகிறது.",
        "refused": "புரிந்தது. இந்தப் பொருள் வேண்டாம் என்று பதிவு செய்கிறேன்.",
        "confirm": "நன்றி. {date}, {slot} நேரத்திற்கான மறுமுயற்சி அனுப்பப்படுகிறது.",
        "opt_out": "இனி செய்திகளைப் பெறாமல் விலக்கப்பட்டுள்ளீர்கள்.",
        "cod": "மீண்டும் வரும்போது பணமாக செலுத்தத் தயாராக இருப்பீர்களா?",
        "invalid_date": "அடுத்த மூன்று நாட்களில் ஞாயிற்றுக்கிழமை தவிர வேறு தேதியைத் தேர்ந்தெடுக்கவும்.",
        "invalid_reply": "முகவரியை உறுதிப்படுத்த ஆம் அல்லது இல்லை என பதிலளிக்கவும்.",
    },
}


WEEKDAYS = {
    "monday": 0,
    "tuesday": 1,
    "wednesday": 2,
    "thursday": 3,
    "friday": 4,
    "saturday": 5,
    "sunday": 6,
}


class ConversationEngine:

    def valid_reattempt_date(self, requested_date):
        today = today_ist()

        return (
            today <= requested_date <= today + timedelta(days=3)
            and requested_date.weekday() != 6
        )

    def start(self, ndr):
        customer = ndr.get("customer") or {}
        lang = customer.get("preferred_language") or "en"

        if lang not in LANGUAGE_MESSAGES:
            lang = "en"

        t = LANGUAGE_MESSAGES[lang]
        reason = ndr.get("reason_code", "")

        if reason == "CUSTOMER_REFUSED":
            message = t["refused"]
            status = "closed"

        elif reason == "FUTURE_DELIVERY_REQUESTED":
            message = t["ask_date"]
            status = "collecting_date"

        elif reason == "COD_NOT_READY":
            message = t["cod"]
            status = "waiting_for_customer"

        else:
            message = t["greeting"].format(
                name=customer.get("name", "Customer")
            )
            status = "waiting_for_customer"

        return {
            "awb": ndr.get("awb"),
            "reason": reason,
            "language": lang,
            "status": status,
            "requested_date": None,
            "requested_slot": None,
            "corrected_address": None,
            "corrected_pincode": None,
            "corrected_landmark": None,
            "messages": [{"sender": "agent", "text": message}],
        }

    def is_address_change_request(self, text):
        s = text.casefold()

        keywords = (
            "wrong address",
            "incorrect address",
            "change address",
            "update address",
            "address is wrong",
            "address is incorrect",
            "पता बदल",
            "गलत पता",
            "முகவரியை மாற்ற",
            "தவறான முகவரி",
        )

        return any(keyword in s for keyword in keywords)

    def extract_date(self, text):
        s = text.casefold().strip()
        today = today_ist()

        if re.search(r"\b(today|आज|இன்று)\b", s):
            return today

        if re.search(r"\b(tomorrow|कल|நாளை)\b", s):
            return today + timedelta(days=1)

        # Accept ISO date, for example 2026-12-28.
        match = re.search(r"\b(20\d{2}-\d{1,2}-\d{1,2})\b", s)

        if match:
            try:
                return date.fromisoformat(match.group(1))
            except ValueError:
                return None

        # Accept weekday names, including "next Monday".
        for weekday, number in WEEKDAYS.items():
            if re.search(rf"\b{weekday}\b", s):
                days_ahead = (number - today.weekday()) % 7

                if days_ahead == 0:
                    days_ahead = 7

                return today + timedelta(days=days_ahead)

        return None

    def extract_slot(self, text):
        s = text.casefold()

        if any(word in s for word in ("morning", "सुबह", "காலை")):
            return "morning"

        if any(word in s for word in ("afternoon", "दोपहर", "மதியம்")):
            return "afternoon"

        if any(word in s for word in ("evening", "night", "शाम", "மாலை")):
            return "evening"

        return None

    def reply(self, c, text):
        lang = c.get("language", "en")
        t = LANGUAGE_MESSAGES.get(lang, LANGUAGE_MESSAGES["en"])

        s = text.casefold().strip()
        c.pop("action", None)

        c.setdefault("messages", []).append({
            "sender": "customer",
            "text": text,
        })

        status = c.get("status")

        # CUSTOMER OPT-OUT
        if (
            re.search(r"\b(stop|unsubscribe|opt out)\b", s)
            or "बंद" in s
            or "நிறுத்து" in s
        ):
            c.update(status="opted_out", action="opt_out")
            reply_text = t["opt_out"]

        # ADDRESS CONFIRMATION
        elif status == "confirming_address":

            if s in ("yes", "y", "ஆம்", "ஆமாம்", "हाँ", "हां"):
                c.update(status="address_confirmed", action="address")
                reply_text = t["address_saved"]

            elif s in ("no", "n", "இல்லை", "नहीं"):
                c.update(
                    status="collecting_address",
                    corrected_address=None,
                    corrected_pincode=None,
                    corrected_landmark=None,
                )
                reply_text = t["ask_address"]

            else:
                reply_text = t["invalid_reply"]

        # ADDRESS COLLECTION
        elif status == "collecting_address":

            if len(text.strip()) >= 8:
                c.update(
                    corrected_address=text.strip(),
                    status="collecting_pincode",
                )
                reply_text = t["ask_pincode"]

            else:
                reply_text = t["ask_address"]

        # PINCODE COLLECTION
        elif status == "collecting_pincode":

            match = re.search(r"\b\d{6}\b", text)

            if match:
                c.update(
                    corrected_pincode=match.group(),
                    status="collecting_landmark",
                )
                reply_text = t["ask_landmark"]

            else:
                reply_text = t["ask_pincode"]

        # LANDMARK COLLECTION
        elif status == "collecting_landmark":

            if len(text.strip()) >= 2:
                c.update(
                    corrected_landmark=text.strip(),
                    status="confirming_address",
                )

                reply_text = t["confirm_address"].format(
                    address=c["corrected_address"],
                    pincode=c["corrected_pincode"],
                    landmark=c["corrected_landmark"],
                )

            else:
                reply_text = t["ask_landmark"]

        # ADDRESS CHANGE REQUEST
        elif self.is_address_change_request(text):

            c.update(
                status="collecting_address",
                corrected_address=None,
                corrected_pincode=None,
                corrected_landmark=None,
            )

            reply_text = t["ask_address"]

        # CUSTOMER REFUSES DELIVERY
        elif s in (
            "no",
            "cancel",
            "refuse",
            "don't want",
            "வேண்டாம்",
            "नहीं",
        ):
            c.update(status="closed", action="rto")
            reply_text = t["refused"]

        # DELIVERY REATTEMPT
        else:
            requested_date = self.extract_date(text)
            requested_slot = self.extract_slot(text)

            if requested_date is not None:

                if not self.valid_reattempt_date(requested_date):
                    # Clear old date and slot so invalid input cannot
                    # accidentally submit an earlier selected date.
                    c["requested_date"] = None
                    c["requested_slot"] = None
                    c["status"] = "collecting_date"
                    reply_text = t["invalid_date"]

                else:
                    c["requested_date"] = requested_date.isoformat()
                    c["requested_slot"] = None
                    c["status"] = "collecting_slot"
                    reply_text = t["ask_slot"]

            elif requested_slot:
                if not c.get("requested_date"):
                    c["status"] = "collecting_date"
                    reply_text = t["ask_date"]
                else:
                    c["requested_slot"] = requested_slot
                    c.update(
                        status="ready_for_reattempt",
                        action="reattempt",
                    )
                    reply_text = t["confirm"].format(
                        date=c["requested_date"],
                        slot=c["requested_slot"],
                    )

            else:
                c["status"] = "collecting_date"
                reply_text = t["ask_date"]

        c["messages"].append({
            "sender": "agent",
            "text": reply_text,
        })

        return c
