from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """All configuration comes from environment variables (see .env.example).

    There are no defaults on purpose: a missing variable should fail loudly
    at startup instead of silently pointing at the wrong database.
    """

    database_url: str
    web_origin: str
    # Secret mixed into viewer hashes, so stored hashes cannot be turned back
    # into IP addresses by someone who gets a copy of the database.
    view_hash_salt: str
    # True only when the API sits behind our own reverse proxy (Caddy), which
    # sets X-Forwarded-For. Anywhere else a client could fake that header.
    trusted_proxy: bool = False


settings = Settings()
