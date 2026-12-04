from app.config import get_settings

class InstitutionalEmailError(ValueError):
    pass

def normalize_institutional_email(value: str) -> str:
    email = value.strip().lower()
    domain = get_settings().allowed_email_domain.lower().lstrip('@')
    if not email or email.count('@') != 1 or email.rsplit('@', 1)[1] != domain:
        raise InstitutionalEmailError(f'Use an institutional email ending in @{domain}.')
    return email
