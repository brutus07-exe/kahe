from datetime import datetime, timezone
from fastapi import APIRouter, Cookie, Depends, Header, HTTPException, Request, Response
from sqlalchemy import delete, select
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.auth import AuthSession, User
from app.schemas.auth import LoginRequest
from app.services.auth_service import domain_cookie_settings, hash_token, new_session_credentials, verify_password
from app.utils.identity import InstitutionalEmailError, normalize_institutional_email

router = APIRouter(prefix='/api/auth', tags=['Authentication'])

# A small per-process limiter protects the initial single-worker preview. For a multi-worker
# production deployment, move this counter to a shared durable/managed rate-limit backend.
_failures: dict[str, list[float]] = {}

def _rate_limited(key: str) -> bool:
    now = datetime.now(timezone.utc).timestamp()
    attempts = [t for t in _failures.get(key, []) if now - t < 900]
    _failures[key] = attempts
    return len(attempts) >= 5

def current_session(kahe_session: str | None = Cookie(default=None), db: Session = Depends(get_db)) -> tuple[User, AuthSession]:
    if not kahe_session:
        raise HTTPException(status_code=401, detail='Sign in required.')
    row = db.scalar(select(AuthSession).where(AuthSession.token_hash == hash_token(kahe_session)))
    if not row:
        raise HTTPException(status_code=401, detail='Session expired; sign in again.')
    expiry = row.expires_at.replace(tzinfo=timezone.utc) if row.expires_at.tzinfo is None else row.expires_at
    if expiry <= datetime.now(timezone.utc) or not row.user.is_active:
        raise HTTPException(status_code=401, detail='Session expired; sign in again.')
    return row.user, row

def require_roles(*roles: str):
    def dependency(identity: tuple[User, AuthSession] = Depends(current_session)) -> User:
        user, _ = identity
        if user.role not in roles:
            raise HTTPException(status_code=403, detail='Your role is not permitted to perform this action.')
        return user
    return dependency

def require_csrf(x_csrf_token: str | None = Header(default=None), kahe_csrf: str | None = Cookie(default=None), identity: tuple[User, AuthSession] = Depends(current_session)) -> tuple[User, AuthSession]:
    user, session = identity
    if not x_csrf_token or not kahe_csrf or x_csrf_token != kahe_csrf or hash_token(x_csrf_token) != session.csrf_hash:
        raise HTTPException(status_code=403, detail='CSRF token validation failed.')
    return user, session

def _user_json(user: User) -> dict:
    return {'id': user.id, 'email': user.email, 'display_name': user.display_name, 'role': user.role, 'must_change_password': user.must_change_password}

@router.post('/login')
def login(payload: LoginRequest, response: Response, request: Request, db: Session = Depends(get_db)):
    try:
        email = normalize_institutional_email(payload.email)
    except InstitutionalEmailError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    client = request.client.host if request.client else 'unknown'
    key = f'{client}:{email}'
    if _rate_limited(key):
        raise HTTPException(status_code=429, detail='Too many attempts. Wait 15 minutes and try again.')
    user = db.scalar(select(User).where(User.email == email))
    if not user or not user.is_active or not verify_password(payload.password, user.password_hash):
        _failures.setdefault(key, []).append(datetime.now(timezone.utc).timestamp())
        raise HTTPException(status_code=401, detail='Email or password is incorrect.')
    _failures.pop(key, None)
    raw_token, csrf_token, token_digest, expiry = new_session_credentials()
    db.add(AuthSession(user_id=user.id, token_hash=token_digest, csrf_hash=hash_token(csrf_token), expires_at=expiry))
    db.commit()
    cookie = domain_cookie_settings()
    response.set_cookie('kahe_session', raw_token, **cookie)
    response.set_cookie('kahe_csrf', csrf_token, httponly=False, secure=True, samesite='none', path='/', max_age=cookie['max_age'])
    return {'user': _user_json(user)}

@router.get('/me')
def me(identity: tuple[User, AuthSession] = Depends(current_session)):
    return {'user': _user_json(identity[0])}

@router.post('/logout')
def logout(response: Response, identity: tuple[User, AuthSession] = Depends(require_csrf), db: Session = Depends(get_db)):
    _, session = identity
    db.execute(delete(AuthSession).where(AuthSession.id == session.id))
    db.commit()
    response.delete_cookie('kahe_session', path='/', secure=True, httponly=True, samesite='none')
    response.delete_cookie('kahe_csrf', path='/', secure=True, httponly=False, samesite='none')
    return {'ok': True}
