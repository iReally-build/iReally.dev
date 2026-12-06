from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """All configuration comes from environment variables (see .env.example).

    There are no defaults on purpose: a missing variable should fail loudly
    at startup instead of silently pointing at the wrong database.
    """

    database_url: str
    web_origin: str


settings = Settings()
