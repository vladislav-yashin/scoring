import unittest
import datetime
from fields import (
    CharField, EmailField, PhoneField, DateField,
    BirthDayField, GenderField, ClientIDsField, ValidationError
)
from request_models import OnlineScoreRequest

class TestFields(unittest.TestCase):
    def test_char_field(self):
        f = CharField(required=True)
        with self.assertRaises(ValidationError): f.validate(123)
        self.assertEqual(f.validate("test"), "test")

    def test_email_field(self):
        f = EmailField(nullable=False)
        with self.assertRaises(ValidationError): f.validate("invalid_email")
        self.assertEqual(f.validate("test@otus.ru"), "test@otus.ru")

    def test_phone_field(self):
        f = PhoneField()
        with self.assertRaises(ValidationError): f.validate("89175002040")
        with self.assertRaises(ValidationError): f.validate(7917500204)
        self.assertEqual(f.validate("79175002040"), "79175002040")

    def test_date_field(self):
        f = DateField()
        with self.assertRaises(ValidationError): f.validate("2023-01-01")
        self.assertIsInstance(f.validate("01.01.2023"), datetime.datetime)

class TestModels(unittest.TestCase):
    def test_online_score_validation(self):
        req = OnlineScoreRequest({"phone": "79175002040"})
        self.assertTrue(req.is_valid())
        with self.assertRaises(ValidationError):
            req.validate_logic()

        req = OnlineScoreRequest({"phone": "79175002040", "email": "a@b.c"})
        self.assertTrue(req.is_valid())
        req.validate_logic()

if __name__ == "__main__":
    unittest.main()
