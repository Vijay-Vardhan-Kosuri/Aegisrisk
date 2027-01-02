from app.core.security import hash_password, mask_account_number, mask_email, mask_pan, mask_phone, verify_password


def test_bcrypt_hashing_and_verification():
    hashed = hash_password("StrongBank@2026")
    assert hashed != "StrongBank@2026"
    assert verify_password("StrongBank@2026", hashed) is True
    assert verify_password("WrongPass", hashed) is False


def test_pii_masking_helpers():
    assert mask_pan("ABCDE1234F") == "AB******4F"
    assert mask_account_number("123456789012") == "********9012"
    assert mask_phone("+91-9820012345").endswith("2345")
    assert mask_email("arjun.mehta@bank.in").startswith("a")
