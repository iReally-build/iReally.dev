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

    # The GitHub OAuth App used for "Sign in with GitHub".
    github_client_id: str
    github_client_secret: str
    # Signs our login tokens. Anyone who knows it can sign in as any user.
    jwt_secret: str

    # App addresses a phone sign-in may end at, separated by commas. The
    # built app uses ireally://; Expo Go, in development, uses exp://.
    mobile_redirect_prefixes: str = "ireally://"

    # Where the API fetches the website's index.html, to fill in page titles
    # and link-preview tags (services/page_html.py). Only set in production,
    # where Caddy serves the built site; without it those routes answer 503.
    index_html_url: str | None = None

    @property
    def secure_cookies(self) -> bool:
        """Browsers only send Secure cookies over HTTPS, so use them in
        production but not on http://localhost."""
        return self.web_origin.startswith("https://")


settings = Settings()
