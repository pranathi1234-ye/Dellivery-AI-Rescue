import os
import unittest
from starlette.requests import Request
from fastapi import HTTPException
from app.main import require_admin, operator_login, OperatorLoginRequest, BrandRequest, upsert_brand, list_brands
from app.database import SessionLocal, BrandConfiguration

def request_with_session():
    scope={"type":"http","method":"POST","path":"/","headers":[],"session":{}}
    return Request(scope)

class OperatorSecurityTests(unittest.TestCase):
    def test_login_failures_are_rate_limited(self):
        os.environ["ADMIN_API_KEY"] = "t" * 32
        request = request_with_session()
        request.scope["client"] = ("test-client", 1234)
        operator_login_module = __import__("app.main", fromlist=["_login_attempts"])
        operator_login_module._login_attempts.clear()
        try:
            for _ in range(5):
                with self.assertRaises(HTTPException) as error:
                    operator_login(OperatorLoginRequest(api_key="x" * 32), request)
                self.assertEqual(error.exception.status_code, 401)
            with self.assertRaises(HTTPException) as error:
                operator_login(OperatorLoginRequest(api_key="x" * 32), request)
            self.assertEqual(error.exception.status_code, 429)
            self.assertEqual(error.exception.headers["Retry-After"], "300")
        finally:
            operator_login_module._login_attempts.clear()
            os.environ.pop("ADMIN_API_KEY", None)

    def test_login_and_admin_guard(self):
        os.environ["ADMIN_API_KEY"]="t"*32
        request=request_with_session()
        self.assertTrue(operator_login(OperatorLoginRequest(api_key="t"*32),request)["authenticated"])
        require_admin(request)
        request.session.clear()
        with self.assertRaises(HTTPException) as error: require_admin(request)
        self.assertEqual(error.exception.status_code,401)
        os.environ.pop("ADMIN_API_KEY",None)

    def test_brand_validation_and_storage(self):
        req=request_with_session(); req.session["operator"]=True
        result=upsert_brand("test_brand",BrandRequest(id="test_brand",display_name="Test Brand",default_language="ta"),req)
        self.assertEqual(result["default_language"],"ta")
        self.assertEqual(list_brands()["items"][0]["display_name"],"Test Brand")
        with SessionLocal() as db:
            row=db.get(BrandConfiguration,"test_brand")
            if row: db.delete(row); db.commit()

if __name__=="__main__": unittest.main()
