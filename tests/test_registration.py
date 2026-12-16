import pytest
from app.registration import (StudentRepository, ValidationError,
                              DuplicateStudentError, validate_email)

GOOD = dict(name="Ali Khan", email="ali@example.com", phone="03001234567",
            fsc_marks=950, age=18)


def test_register_success():
    s = StudentRepository().register(**GOOD)
    assert s.student_id == 1 and s.email == "ali@example.com"


def test_ids_increment():
    r = StudentRepository()
    r.register(**GOOD)
    s2 = r.register(**{**GOOD, "email": "b@example.com"})
    assert s2.student_id == 2 and r.count() == 2


def test_duplicate_email_rejected():
    r = StudentRepository()
    r.register(**GOOD)
    with pytest.raises(DuplicateStudentError):
        r.register(**GOOD)


def test_email_is_normalised():
    assert validate_email("  ALI@Example.COM ") == "ali@example.com"


@pytest.mark.parametrize("field,value", [
    ("name", ""), ("email", "not-an-email"), ("phone", "12345"),
    ("fsc_marks", -1), ("age", 5)])
def test_invalid_fields(field, value):
    with pytest.raises(ValidationError):
        StudentRepository().register(**{**GOOD, field: value})


def test_get_unknown_student_returns_none():
    assert StudentRepository().get(99) is None
