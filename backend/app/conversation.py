"""Deterministic delivery rescue conversation flows in English, Hindi and Tamil."""
import re
from datetime import date, timedelta

LANGUAGE_MESSAGES = {
 "en": {"greeting":"Hello {name}. Your delivery attempt was unsuccessful. Would you like another attempt or to correct your address?", "ask_date":"What date works for delivery? You can say tomorrow or use YYYY-MM-DD.", "ask_slot":"Which slot works: morning, afternoon, or evening?", "ask_address":"Please share the corrected street address, area and city.", "ask_pincode":"Please provide the six-digit PIN code.", "ask_landmark":"Please share a nearby landmark.", "confirm_address":"Please confirm: {address}, PIN {pincode}, near {landmark}. Reply YES or NO.", "address_saved":"Thank you. Your address update is being submitted for verification.", "refused":"Understood. I will record that you do not want this delivery.", "confirm":"Thank you. Your reattempt request is being submitted for {date}, {slot}.", "opt_out":"You are opted out of further messages.", "cod":"Will you have the cash payment ready for another delivery attempt?", "invalid_date":"That date is invalid or in the past. Please enter a future date."},
 "hi": {"greeting":"नमस्ते {name}। आपकी डिलीवरी नहीं हो पाई। क्या आप दोबारा डिलीवरी चाहते हैं या पता ठीक करना चाहते हैं?", "ask_date":"डिलीवरी के लिए कौन सी तारीख ठीक रहेगी? कल या YYYY-MM-DD लिखें।", "ask_slot":"कौन सा समय ठीक रहेगा: सुबह, दोपहर या शाम?", "ask_address":"कृपया सही सड़क, क्षेत्र और शहर का पता भेजें।", "ask_pincode":"कृपया छह अंकों का पिन कोड भेजें।", "ask_landmark":"पास का कोई पहचान चिन्ह बताएं।", "confirm_address":"कृपया पुष्टि करें: {address}, पिन {pincode}, पास में {landmark}। हाँ या नहीं लिखें।", "address_saved":"धन्यवाद। आपका पता अपडेट सत्यापन के लिए भेजा जा रहा है।", "refused":"समझ गया। मैं दर्ज करूँगा कि आप यह डिलीवरी नहीं चाहते।", "confirm":"धन्यवाद। {date}, {slot} के लिए दोबारा डिलीवरी का अनुरोध भेजा जा रहा है।", "opt_out":"आपके लिए आगे संदेश बंद कर दिए गए हैं।", "cod":"क्या अगली डिलीवरी के समय नकद भुगतान तैयार रहेगा?", "invalid_date":"तारीख गलत है या बीत चुकी है। कृपया भविष्य की तारीख भेजें।"},
 "ta": {"greeting":"வணக்கம் {name}. உங்கள் பொருளை வழங்க முடியவில்லை. மீண்டும் வழங்கவா அல்லது முகவரியைத் திருத்தவா?", "ask_date":"எந்த தேதி உங்களுக்கு வசதியாக இருக்கும்? நாளை அல்லது YYYY-MM-DD என அனுப்பவும்.", "ask_slot":"எந்த நேரம் வசதி: காலை, மதியம் அல்லது மாலை?", "ask_address":"சரியான தெரு, பகுதி மற்றும் நகர முகவரியை அனுப்பவும்.", "ask_pincode":"ஆறு இலக்க அஞ்சல் குறியீட்டை அனுப்பவும்.", "ask_landmark":"அருகிலுள்ள அடையாள இடத்தைப் பகிரவும்.", "confirm_address":"உறுதிப்படுத்தவும்: {address}, அஞ்சல் குறியீடு {pincode}, அருகில் {landmark}. ஆம் அல்லது இல்லை என பதிலளிக்கவும்.", "address_saved":"நன்றி. முகவரி மாற்றம் சரிபார்ப்புக்கு அனுப்பப்படுகிறது.", "refused":"புரிந்தது. இந்தப் பொருள் வேண்டாம் என்று பதிவு செய்கிறேன்.", "confirm":"நன்றி. {date}, {slot} நேரத்திற்கான மறுமுயற்சி அனுப்பப்படுகிறது.", "opt_out":"இனி செய்திகளைப் பெறாமல் விலக்கப்பட்டுள்ளீர்கள்.", "cod":"மீண்டும் வரும்போது பணமாக செலுத்தத் தயாராக இருப்பீர்களா?", "invalid_date":"தேதி தவறானது அல்லது கடந்துவிட்டது. எதிர்கால தேதியை அனுப்பவும்."}
}

class ConversationEngine:
 def start(self, ndr):
  customer=ndr.get("customer") or {}; lang=customer.get("preferred_language") or "en"
  lang=lang if lang in LANGUAGE_MESSAGES else "en"; t=LANGUAGE_MESSAGES[lang]; reason=ndr.get("reason_code","")
  if reason=="CUSTOMER_REFUSED": text=t["refused"]; status="closed"
  elif reason=="FUTURE_DELIVERY_REQUESTED": text=t["ask_date"]; status="collecting_date"
  elif reason=="COD_NOT_READY": text=t["cod"]; status="waiting_for_customer"
  else: text=t["greeting"].format(name=customer.get("name","Customer")); status="waiting_for_customer"
  return {"awb":ndr.get("awb"),"reason":reason,"language":lang,"status":status,"requested_date":None,"requested_slot":None,"corrected_address":None,"corrected_pincode":None,"corrected_landmark":None,"messages":[{"sender":"agent","text":text}]}

 def is_address_change_request(self,text):
  s=text.casefold()
  return any(x in s for x in ("wrong address","incorrect address","change address","update address","address is wrong","address is incorrect","पता बदल","गलत पता","முகவரியை மாற்ற","தவறான முகவரி"))

 def extract_date(self,text):
  s=text.casefold(); today=date.today()
  if any(x in s for x in ("tomorrow","कल","நாளை")): return (today+timedelta(days=1)).isoformat()
  if any(x in s for x in ("today","आज","இன்று")): return today.isoformat()
  m=re.search(r"\b(20\d{2}-\d{1,2}-\d{1,2})\b",s)
  if m:
   try:
    d=date.fromisoformat(m.group(1)); return d.isoformat() if d>=today else None
   except ValueError: return None
  return None

 def extract_slot(self,text):
  s=text.casefold()
  if any(x in s for x in ("morning","सुबह","காலை")): return "morning"
  if any(x in s for x in ("afternoon","दोपहर","மதியம்")): return "afternoon"
  if any(x in s for x in ("evening","night","शाम","மாலை")): return "evening"
  return None

 def reply(self,c,text):
  lang=c.get("language","en"); t=LANGUAGE_MESSAGES.get(lang,LANGUAGE_MESSAGES["en"]); s=text.casefold().strip(); c.pop("action",None)
  c.setdefault("messages",[]).append({"sender":"customer","text":text}); status=c.get("status")
  if re.search(r"\b(stop|unsubscribe|opt out)\b",s) or "बंद" in s or "நிறுத்து" in s: c.update(status="opted_out",action="opt_out"); reply=t["opt_out"]
  elif status=="confirming_address":
   if s in ("yes","y","ஆம்","ஆமாம்","हाँ","हां"): c.update(status="address_confirmed",action="address"); reply=t["address_saved"]
   elif s in ("no","n","இல்லை","नहीं"): c.update(status="collecting_address",corrected_address=None,corrected_pincode=None,corrected_landmark=None); reply=t["ask_address"]
   else: reply=t["confirm_address"].format(**{k:c.get(k) for k in ("address","pincode","landmark")}) if False else t["ask_address"]
  elif status=="collecting_address":
   if len(text.strip())>=8: c.update(corrected_address=text.strip(),status="collecting_pincode"); reply=t["ask_pincode"]
   else: reply=t["ask_address"]
  elif status=="collecting_pincode":
   m=re.search(r"\b\d{6}\b",text)
   if m: c.update(corrected_pincode=m.group(),status="collecting_landmark"); reply=t["ask_landmark"]
   else: reply=t["ask_pincode"]
  elif status=="collecting_landmark":
   if len(text.strip())>=2: c.update(corrected_landmark=text.strip(),status="confirming_address"); reply=t["confirm_address"].format(address=c["corrected_address"],pincode=c["corrected_pincode"],landmark=c["corrected_landmark"])
   else: reply=t["ask_landmark"]
  elif self.is_address_change_request(text): c.update(status="collecting_address",corrected_address=None,corrected_pincode=None,corrected_landmark=None); reply=t["ask_address"]
  elif s in ("no","cancel","refuse","don't want","வேண்டாம்","नहीं"): c.update(status="closed",action="rto"); reply=t["refused"]
  else:
   d=self.extract_date(text); slot=self.extract_slot(text)
   if d: c["requested_date"]=d
   if slot: c["requested_slot"]=slot
   if not c.get("requested_date"): c["status"]="collecting_date"; reply=t["ask_date"]
   elif not c.get("requested_slot"): c["status"]="collecting_slot"; reply=t["ask_slot"]
   else: c.update(status="ready_for_reattempt",action="reattempt"); reply=t["confirm"].format(date=c["requested_date"],slot=c["requested_slot"])
  c["messages"].append({"sender":"agent","text":reply}); return c
