import jwt
import datetime
from uuid import UUID
from exceptions import UnauthorizedError


class JwtService:
    def __init__(self, secret):
        self.secret = secret

    def encode(self, user_id: str | UUID, role: str) -> str:
        payload = {
            "sub": str(user_id),
            "role": role,
            "iat": datetime.datetime.utcnow(),
            "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=1)
        }

        return jwt.encode(payload, self.secret, algorithm="HS256")

    def decode(self, token: str) -> dict:
        try:
            payload = jwt.decode(
                token,
                self.secret,
                algorithms=["HS256"]
            )
        except jwt.ExpiredSignatureError:
            raise UnauthorizedError("TOKEN_EXPIRED", {})
        except jwt.InvalidTokenError:
            raise UnauthorizedError("INVALID_TOKEN", {})

        return payload
