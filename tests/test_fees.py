import pytest
from app.fees import compute_fee


def test_basic_plan():
    assert compute_fee("basic") == 5000


def test_discount_applied():
    assert compute_fee("premium", discount_percent=25) == 9000


def test_late_fee_two_weeks():
    assert compute_fee("basic", late_days=14) == 5200


def test_unknown_plan():
    with pytest.raises(ValueError):
        compute_fee("gold")
