from app.auth import create_access_token
from app import models


def get_auth_headers(db, email: str) -> dict:
    """Build Authorization headers with a valid JWT for the given user email."""
    user = db.query(models.User).filter(models.User.email == email).first()
    if not user:
        return {"Authorization": "Bearer invalid-token"}
    token = create_access_token(user.id)
    return {"Authorization": f"Bearer {token}"}
