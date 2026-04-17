from fields import (
    Field, CharField, ArgumentsField, EmailField,
    PhoneField, DateField, BirthDayField, GenderField,
    ClientIDsField, ValidationError
)
from constants import ADMIN_LOGIN

class BaseRequest:
    def __init__(self, data):
        self._errors = []
        self._fields = {k: v for k, v in self.__class__.__dict__.items() if isinstance(v, Field)}
        for name, field in self._fields.items():
            val = data.get(name)
            try:
                setattr(self, name, field.validate(val))
            except ValidationError as e:
                self._errors.append(f"{name}: {str(e)}")

    def is_valid(self):
        return not self._errors

    def errors(self):
        return ", ".join(self._errors)

class ClientsInterestsRequest(BaseRequest):
    client_ids = ClientIDsField(required=True, nullable=False)
    date = DateField(required=False, nullable=True)

class OnlineScoreRequest(BaseRequest):
    first_name = CharField(required=False, nullable=True)
    last_name = CharField(required=False, nullable=True)
    email = EmailField(required=False, nullable=True)
    phone = PhoneField(required=False, nullable=True)
    birthday = BirthDayField(required=False, nullable=True)
    gender = GenderField(required=False, nullable=True)

    def validate_logic(self):
        pairs = [
            (self.phone, self.email),
            (self.first_name, self.last_name),
            (self.gender, self.birthday)
        ]
        if not any(a is not None and b is not None for a, b in pairs):
            raise ValidationError(
                "At least one valid pair required: phone-email, "
                "first_name-last_name, or gender-birthday"
            )

class MethodRequest(BaseRequest):
    account = CharField(required=False, nullable=True)
    login = CharField(required=True, nullable=True)
    token = CharField(required=True, nullable=True)
    arguments = ArgumentsField(required=True, nullable=True)
    method = CharField(required=True, nullable=False)

    @property
    def is_admin(self) -> bool:
        return self.login == ADMIN_LOGIN
