import hashlib


class PasswordHasher:
    @staticmethod
    async def hash(password: str) -> str:
        return hashlib.sha256(password.encode('utf-8')).hexdigest()

    async def verify(self, password: str, hashed_password: str) -> bool:
        return await self.hash(password) == hashed_password
