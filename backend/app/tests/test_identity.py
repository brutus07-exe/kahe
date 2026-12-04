from app.utils.identity import InstitutionalEmailError, normalize_institutional_email

def test_domain_policy_normalizes_email():
    assert normalize_institutional_email('  Student@KAHEdu.edu.in ') == 'student@kahedu.edu.in'

def test_domain_policy_rejects_unrelated_email():
    try:
        normalize_institutional_email('student@example.com')
    except InstitutionalEmailError:
        return
    raise AssertionError('non-institutional address must be rejected')

def test_domain_policy_rejects_domain_suffix_attack():
    try:
        normalize_institutional_email('student@kahedu.edu.in.example.com')
    except InstitutionalEmailError:
        return
    raise AssertionError('lookalike email domain must be rejected')

def test_password_hash_verification():
    from app.services.auth_service import hash_password, verify_password
    hashed = hash_password('temporary-test-pass')
    assert hashed != 'temporary-test-pass'
    assert verify_password('temporary-test-pass', hashed)
    assert not verify_password('wrong-pass', hashed)
