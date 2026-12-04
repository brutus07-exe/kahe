from datetime import datetime, timezone
from fastapi import APIRouter

router = APIRouter(tags=['Health'])

@router.get('/health')
def health():
    return {'status': 'healthy', 'time': datetime.now(timezone.utc).isoformat()}
