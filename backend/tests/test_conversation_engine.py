import unittest
from app.conversation import ConversationEngine, LANGUAGE_MESSAGES

class ConversationFlows(unittest.TestCase):
 def setUp(self): self.engine=ConversationEngine()
 def test_all_reasons_start(self):
  reasons=["CUSTOMER_NOT_REACHABLE","WRONG_ADDRESS","CUSTOMER_REFUSED","COD_NOT_READY","FUTURE_DELIVERY_REQUESTED"]
  for reason in reasons:
   c=self.engine.start({"awb":"X","reason_code":reason,"customer":{"name":"A","preferred_language":"en"}})
   self.assertTrue(c["messages"][0]["text"]); self.assertEqual(c["reason"],reason)
 def test_templates_are_valid_utf8_in_three_languages(self):
  for lang in ("en","hi","ta"):
   c=self.engine.start({"reason_code":"WRONG_ADDRESS","customer":{"preferred_language":lang}})
   self.assertNotIn("�",c["messages"][0]["text"])
   c=self.engine.reply(c,"wrong address"); self.assertEqual(c["status"],"collecting_address")
 def test_address_and_confirmation_flow(self):
  c=self.engine.start({"reason_code":"WRONG_ADDRESS","customer":{"preferred_language":"en"}})
  for msg in ("wrong address","12 Example Street Hyderabad","500081","Near Central Mall"):
   c=self.engine.reply(c,msg)
  self.assertEqual(c["status"],"confirming_address")
  c=self.engine.reply(c,"YES"); self.assertEqual(c.get("action"),"address")
 def test_optout_works(self):
  c=self.engine.start({"reason_code":"WRONG_ADDRESS","customer":{}})
  self.assertEqual(self.engine.reply(c,"STOP").get("action"),"opt_out")

if __name__=="__main__": unittest.main()
