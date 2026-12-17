"""AI-generated tests (Claude) for app/registration.py - boundary values,
type confusion and security-style inputs. Prompt is stored in ci/ai_test_prompt.md."""
import math
import pytest
from app.registration import (StudentRepository, ValidationError,
                              validate_age, validate_marks, validate_name,
                              validate_phone, validate_email)

GOOD = dict(name="Ali Khan", email="ali@example.com", phone="03001234567",
            fsc_marks=950, age=18)


# ---- boundary values -------------------------------------------------------
@pytest.mark.parametrize("age", [16, 17, 29, 30])
def test_age_valid_boundaries(age):
    assert validate_age(age) == age


@pytest.mark.parametrize("age", [15, 31, -1, 0, 10**6])
def test_age_invalid_boundaries(age):
    with pytest.raises(ValidationError):
        validate_age(age)


@pytest.mark.parametrize("marks", [0, 1, 1099, 1100, 1100.0, 549.5])
def test_marks_valid_boundaries(marks):
    assert validate_marks(marks) == marks


@pytest.mark.parametrize("marks", [-0.01, 1100.01, 1101, float("inf"), float("-inf")])
def test_marks_invalid_boundaries(marks):
    with pytest.raises(ValidationError):
        validate_marks(marks)


def test_marks_nan_is_rejected():
    # NaN compares False with everything, so naive range checks let it through
    with pytest.raises(ValidationError):
        validate_marks(float("nan"))


@pytest.mark.parametrize("name", ["Al", "A" * 50])
def test_name_length_valid_boundaries(name):
    assert validate_name(name) == name


@pytest.mark.parametrize("name", ["A", "A" * 51, "   ", "1234", "Ali<script>"])
def test_name_invalid(name):
    with pytest.raises(ValidationError):
        validate_name(name)


# ---- type confusion --------------------------------------------------------
@pytest.mark.parametrize("bad", [None, True, False, "18", 18.5, [], {}])
def test_age_rejects_wrong_types(bad):
    with pytest.raises(ValidationError):
        validate_age(bad)


@pytest.mark.parametrize("bad", [None, True, "900", [], {}])
def test_marks_rejects_wrong_types(bad):
    with pytest.raises(ValidationError):
        validate_marks(bad)


@pytest.mark.parametrize("bad", [None, 3001234567, [], {}])
def test_phone_and_email_reject_non_strings(bad):
    with pytest.raises(ValidationError):
        validate_phone(bad)
    with pytest.raises(ValidationError):
        validate_email(bad)


# ---- phone / email formats -------------------------------------------------
@pytest.mark.parametrize("phone", ["03001234567", "+923001234567"])
def test_phone_valid_formats(phone):
    assert validate_phone(phone) == phone


@pytest.mark.parametrize("phone", ["0300123456", "030012345678", "+93001234567",
                                   "0300-1234567", "04001234567", ""])
def test_phone_invalid_formats(phone):
    with pytest.raises(ValidationError):
        validate_phone(phone)


@pytest.mark.parametrize("email", ["a@b", "@b.com", "a@.com", "a b@c.com",
                                   "a@b.c", "", "a@@b.com"])
def test_email_invalid_formats(email):
    with pytest.raises(ValidationError):
        validate_email(email)


# ---- behaviour -------------------------------------------------------------
def test_duplicate_detection_is_case_insensitive():
    r = StudentRepository()
    r.register(**GOOD)
    with pytest.raises(Exception):
        r.register(**{**GOOD, "email": "ALI@EXAMPLE.COM"})


def test_failed_registration_does_not_consume_id_or_store():
    r = StudentRepository()
    with pytest.raises(ValidationError):
        r.register(**{**GOOD, "age": 99})
    s = r.register(**GOOD)
    assert s.student_id == 1 and r.count() == 1


def test_phone_rejects_non_ascii_digits():
    with pytest.raises(ValidationError):
        validate_phone("03" + "\u0660" * 9)       # Arabic-Indic zeros
