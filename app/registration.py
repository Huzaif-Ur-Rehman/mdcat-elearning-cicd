"""Student Registration module - Smart MDCAT E-Learning Platform."""
import math
import re
from dataclasses import dataclass, field, asdict
from datetime import date

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
PHONE_RE = re.compile(r"^(03\d{9}|\+923\d{9})$")
NAME_RE = re.compile(r"^[A-Za-z][A-Za-z .'-]{1,49}$")
MAX_FSC_MARKS = 1100


class ValidationError(ValueError):
    """Raised when registration data is invalid."""


class DuplicateStudentError(Exception):
    """Raised when an e-mail is already registered."""


def validate_name(name):
    if not isinstance(name, str) or not NAME_RE.match(name.strip()):
        raise ValidationError("Invalid name")
    return name.strip()


def validate_email(email):
    if not isinstance(email, str) or not EMAIL_RE.match(email.strip()):
        raise ValidationError("Invalid email")
    return email.strip().lower()


def validate_phone(phone):
    if not isinstance(phone, str) or not PHONE_RE.match(phone.strip()):
        raise ValidationError("Invalid phone number")
    return phone.strip()


def validate_marks(marks):
    if isinstance(marks, bool) or not isinstance(marks, (int, float)):
        raise ValidationError("Marks must be a number")
    if math.isnan(marks) or marks < 0 or marks > MAX_FSC_MARKS:
        raise ValidationError("Marks out of range (0-1100)")
    return marks


def validate_age(age):
    if isinstance(age, bool) or not isinstance(age, int):
        raise ValidationError("Age must be an integer")
    if age < 16 or age > 30:
        raise ValidationError("Age must be between 16 and 30")
    return age


@dataclass
class Student:
    student_id: int
    name: str
    email: str
    phone: str
    fsc_marks: float
    age: int
    registered_on: str = field(default_factory=lambda: date.today().isoformat())

    def to_dict(self):
        return asdict(self)


class StudentRepository:
    def __init__(self):
        self._by_email = {}
        self._next_id = 1

    def register(self, name, email, phone, fsc_marks, age):
        name = validate_name(name)
        email = validate_email(email)
        phone = validate_phone(phone)
        fsc_marks = validate_marks(fsc_marks)
        age = validate_age(age)
        if email in self._by_email:
            raise DuplicateStudentError(email)
        student = Student(self._next_id, name, email, phone, fsc_marks, age)
        self._by_email[email] = student
        self._next_id += 1
        return student

    def get(self, student_id):
        for s in self._by_email.values():
            if s.student_id == student_id:
                return s
        return None

    def count(self):
        return len(self._by_email)
# change
