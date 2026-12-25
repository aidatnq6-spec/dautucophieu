"""Firestore Admin transaction adapter. No client-side or offline write path."""

import os
import time
from uuid import uuid4

from google.api_core.exceptions import GoogleAPICallError, RetryError, ServerError
from google.auth.exceptions import GoogleAuthError, TransportError
from google.cloud import firestore

from .personal import PersonalRepository, RepositoryUnavailable

SCHEDULED_ENV = "INVESTMENT_AGENT_SCHEDULED"  # set by jobs.step for the command it runs
READ_WAITS = (5, 15)
_NETWORK = (ServerError, RetryError, TransportError)  # DNS, no connection, no answer in time; a refusal is not one


def scheduled_read_waits() -> tuple[int, ...]:
    """Seconds before each new try of a read (owner, 25/12/2026): a scheduled step waits out a network blip, a web page does not."""
    return READ_WAITS if os.environ.get(SCHEDULED_ENV) == "1" else ()


def _unavailable(exc: Exception) -> RepositoryUnavailable:
    """The error's type only: its text or chained trace can contain request payloads or credentials."""
    return RepositoryUnavailable(f"Personal repository unavailable ({type(exc).__name__})")


class _FirestoreTransaction:
    def __init__(self, client, transaction):
        self.client, self.transaction = client, transaction

    def read(self, path):
        snapshot = self.client.document(path).get(transaction=self.transaction, retry=None, timeout=10)
        return snapshot.to_dict() if snapshot.exists else None

    def create(self, path, value):
        self.transaction.create(self.client.document(path), value)

    def put(self, path, value):
        self.transaction.set(self.client.document(path), value)


class FirestoreDocumentStore:
    def __init__(self, client, *, read_waits=(), sleep=time.sleep):
        self.client, self.read_waits, self.sleep = client, tuple(read_waits), sleep

    def dump(self, prefix):
        """Recursive read of a namespace for backups (not transactional; run while the app is idle)."""
        out = {}

        def walk(doc_ref):
            snapshot = doc_ref.get(timeout=30)
            if snapshot.exists:
                out[doc_ref.path] = snapshot.to_dict()
            for collection in doc_ref.collections():
                for child in collection.list_documents():
                    walk(child)
        try:
            walk(self.client.document(prefix.rstrip("/")))
        except (GoogleAPICallError, RetryError, GoogleAuthError) as exc:
            raise _unavailable(exc) from None
        return {p: d for p, d in out.items() if p.startswith(prefix)}

    def get_many(self, paths):
        """Several documents in one batch read, outside a transaction (heads and immutable revisions need none); a missing one is None.
        A network error is tried again after read_waits; once they are used up, later reads of this process are tried once."""
        while True:
            try:
                return self._get_many(paths)
            except (GoogleAPICallError, RetryError, GoogleAuthError) as exc:
                if not isinstance(exc, _NETWORK) or not self.read_waits:
                    raise _unavailable(exc) from None
            wait, *rest = self.read_waits
            self.read_waits = tuple(rest)
            self.sleep(wait)

    def _get_many(self, paths):
        out = {path: None for path in paths}
        for start in range(0, len(paths), 300):
            for snapshot in self.client.get_all([self.client.document(p) for p in paths[start:start + 300]], retry=None, timeout=10):
                if snapshot.exists:
                    out[snapshot.reference.path] = snapshot.to_dict()
        return out

    def atomic(self, operation):
        @firestore.transactional
        def execute(transaction):
            return operation(_FirestoreTransaction(self.client, transaction))
        try:
            return execute(self.client.transaction(max_attempts=3))
        except (GoogleAPICallError, RetryError, GoogleAuthError) as exc:  # a write is never tried again: it may have been committed
            raise _unavailable(exc) from None


def personal_repository_from_env() -> PersonalRepository:
    """Explicit production factory; never substitutes MemoryDocumentStore or ADC."""
    if os.environ.get("FIRESTORE_EMULATOR_HOST") or os.environ.get("FIREBASE_AUTH_EMULATOR_HOST"):
        raise RepositoryUnavailable("Production repository rejects emulator configuration")
    required = ("FIREBASE_PROJECT_ID", "FIREBASE_CLIENT_EMAIL", "FIREBASE_PRIVATE_KEY", "FIREBASE_OWNER_UID")
    values = {key: os.environ.get(key, "") for key in required}
    if not all(values.values()):
        raise RepositoryUnavailable("Personal repository configuration incomplete")
    # Validate namespace before creating a privileged client.
    from .personal import InvalidRecord
    try:
        PersonalRepository(values["FIREBASE_OWNER_UID"], None)
    except InvalidRecord:
        raise RepositoryUnavailable("Invalid owner configuration") from None
    try:
        import firebase_admin
        from firebase_admin import credentials, firestore as admin_firestore
        credential = credentials.Certificate({
            "type": "service_account", "project_id": values["FIREBASE_PROJECT_ID"],
            "client_email": values["FIREBASE_CLIENT_EMAIL"],
            "private_key": values["FIREBASE_PRIVATE_KEY"].replace("\\n", "\n"),
            "token_uri": "https://oauth2.googleapis.com/token",
        })
        app = firebase_admin.initialize_app(credential, {"projectId": values["FIREBASE_PROJECT_ID"]}, name=f"personal-{uuid4().hex}")
        try:
            client = admin_firestore.client(app=app)
        except Exception:
            firebase_admin.delete_app(app)
            raise
        # Caller constructs this once per worker; no HTTP/network call here.
        return PersonalRepository(values["FIREBASE_OWNER_UID"], FirestoreDocumentStore(client, read_waits=scheduled_read_waits()))
    except Exception:
        raise RepositoryUnavailable("Personal repository configuration unavailable") from None
