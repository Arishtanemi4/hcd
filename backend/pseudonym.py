"""Turns a real identity string into a stable, non-reversible pseudonym so
respondents can be tracked across survey rounds without ever storing who
they are. Its own module, alongside config.py/data_store.py/scope.py,
because it's an anonymity primitive any service can use -- not survey-
specific logic, and it's a single stateless function so it doesn't need a
class."""
import hashlib
import hmac

from backend.config import HCD_SECRET


def pseudonymize(identity: str, survey_id: str) -> str:
    """Hashes identity+survey_id with HCD_SECRET so the same person in the
    same survey always gets the same pseudonym, and nobody without the
    secret can reverse it back to who they are."""
    msg = f"{identity}:{survey_id}".encode()
    return hmac.new(HCD_SECRET.encode(), msg, hashlib.sha256).hexdigest()[:12]
