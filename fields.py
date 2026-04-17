import datetime

class ValidationError(Exception):
    """Custom exception for field validation errors."""
    pass

class Field:
    """Base class for all request fields."""
    def __init__(self, required=False, nullable=False):
        self.required = required
        self.nullable = nullable

    def validate(self, value):
        if value is None:
            if self.required:
                raise ValidationError("Field is required")
            if not self.nullable:
                raise ValidationError("Field cannot be null")
        return value

class CharField(Field):
    def validate(self, value):
        value = super().validate(value)
        if value is not None and not isinstance(value, str):
            raise ValidationError("Must be a string")
        return value

class ArgumentsField(Field):
    def validate(self, value):
        value = super().validate(value)
        if value is not None and not isinstance(value, dict):
            raise ValidationError("Must be a dictionary")
        return value

class EmailField(CharField):
    def validate(self, value):
        value = super().validate(value)
        if value is not None and "@" not in value:
            raise ValidationError("Invalid email format: missing @")
        return value

class PhoneField(Field):
    def validate(self, value):
        value = super().validate(value)
        if value is None:
            return value
        str_val = str(value)
        if not isinstance(value, (str, int)):
            raise ValidationError("Must be string or int")
        if len(str_val) != 11:
            raise ValidationError("Length must be exactly 11 characters")
        if not str_val.startswith("7"):
            raise ValidationError("Must start with 7")
        return value

class DateField(Field):
    def validate(self, value):
        value = super().validate(value)
        if value is None:
            return value
        try:
            return datetime.datetime.strptime(value, "%d.%m.%Y")
        except (ValueError, TypeError):
            raise ValidationError("Invalid date format. Use DD.MM.YYYY")

class BirthDayField(DateField):
    def validate(self, value):
        date_val = super().validate(value)
        if date_val is None:
            return date_val
        if (datetime.datetime.now() - date_val).days / 365.25 > 70:
            raise ValidationError("Age must be less than 70 years")
        return date_val

class GenderField(Field):
    def validate(self, value):
        value = super().validate(value)
        if value is None:
            return value
        if not isinstance(value, int) or value not in [0, 1, 2]:
            raise ValidationError("Gender must be 0, 1, or 2")
        return value

class ClientIDsField(Field):
    def validate(self, value):
        value = super().validate(value)
        if value is None:
            return value
        if not isinstance(value, list) or not value:
            raise ValidationError("Must be a non-empty list")
        if not all(isinstance(i, int) for i in value):
            raise ValidationError("All client IDs must be integers")
        return value
