"""AWS S3 session store."""

from __future__ import annotations

import json

from browser_agent_teams.context.session import SessionState
from browser_agent_teams.exceptions import SessionNotFoundError
from browser_agent_teams.logging_setup import get_logger
from browser_agent_teams.storage.base import SessionStore

log = get_logger(__name__)


class S3Store(SessionStore):
    """Stores sessions as JSON objects in an S3 bucket.

    Requires ``boto3`` to be installed and AWS credentials
    configured (via environment variables, IAM role, or
    ``~/.aws/credentials``).

    Args:
        bucket: S3 bucket name.
        prefix: Key prefix for all session objects.
        region: AWS region name.
    """

    def __init__(
        self,
        bucket: str,
        prefix: str = "bat-sessions/",
        region: str = "us-east-1",
    ) -> None:
        import boto3

        self._bucket = bucket
        self._prefix = prefix
        self._client = boto3.client("s3", region_name=region)

    def _key(self, session_id: str) -> str:
        return f"{self._prefix}{session_id}.json"

    async def save(self, state: SessionState) -> None:
        import asyncio

        loop = asyncio.get_event_loop()
        body = state.model_dump_json().encode()
        await loop.run_in_executor(
            None,
            lambda: self._client.put_object(
                Bucket=self._bucket,
                Key=self._key(state.session_id),
                Body=body,
                ContentType="application/json",
            ),
        )
        log.debug(
            "storage.s3.saved",
            session_id=state.session_id,
        )

    async def load(self, session_id: str) -> SessionState:
        import asyncio

        loop = asyncio.get_event_loop()
        try:
            resp = await loop.run_in_executor(
                None,
                lambda: self._client.get_object(
                    Bucket=self._bucket,
                    Key=self._key(session_id),
                ),
            )
        except self._client.exceptions.NoSuchKey as exc:
            raise SessionNotFoundError(session_id) from exc
        body = resp["Body"].read().decode()
        return SessionState.model_validate(json.loads(body))

    async def delete(self, session_id: str) -> None:
        import asyncio

        loop = asyncio.get_event_loop()
        await loop.run_in_executor(
            None,
            lambda: self._client.delete_object(
                Bucket=self._bucket,
                Key=self._key(session_id),
            ),
        )

    async def list_sessions(self) -> list[str]:
        import asyncio

        loop = asyncio.get_event_loop()
        resp = await loop.run_in_executor(
            None,
            lambda: self._client.list_objects_v2(
                Bucket=self._bucket,
                Prefix=self._prefix,
            ),
        )
        return [
            obj["Key"].removeprefix(self._prefix).removesuffix(".json")
            for obj in resp.get("Contents", [])
        ]
