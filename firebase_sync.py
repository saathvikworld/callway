"""Optional Firebase Firestore & FCM integration adapter.

When FIREBASE_CREDENTIALS_PATH is configured and firebase-admin is installed,
tasks and family alerts can be mirrored to Cloud Firestore and pushed via FCM.
In local/self-hosted mode, this gracefully no-ops while SQLite serves as the primary store.
"""

from __future__ import annotations

import logging
from typing import Any, Dict

logger = logging.getLogger(__name__)


class FirebaseSyncAdapter:
    def __init__(self, credentials_path: str = "") -> None:
        self.enabled = False
        self._db = None
        if not credentials_path:
            return
        try:
            import firebase_admin  # type: ignore
            from firebase_admin import credentials, firestore  # type: ignore

            if not firebase_admin._apps:
                cred = credentials.Certificate(credentials_path)
                firebase_admin.initialize_app(cred)
            self._db = firestore.client()
            self.enabled = True
        except Exception as exc:
            logger.warning("Firebase adapter disabled (%s); running on SQLite.", exc)

    def sync_task(self, task_data: Dict[str, Any]) -> None:
        if not self.enabled or self._db is None:
            return
        try:
            self._db.collection("tasks").document(task_data["id"]).set(task_data, merge=True)
        except Exception as exc:
            logger.warning("Firestore sync failed for task %s: %s", task_data.get("id"), exc)
