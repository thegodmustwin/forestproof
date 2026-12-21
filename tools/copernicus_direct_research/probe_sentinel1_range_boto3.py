"""Bounded, in-memory Sentinel-1 COG range check using CDSE's documented S3 SDK path.

Input is one base64-encoded UTF-8 JSON line on stdin. It contains short-lived S3
credentials and one object key; no values are accepted on command-line args or
environment variables. Output is one sanitized JSON line and never includes the
key, credentials, object path, provider message, or response body.
"""

from __future__ import annotations

import base64
import json
import re
import sys
from typing import Any

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

MAX_BYTES = 16_384
ALLOWED_ERROR_CODES = {
    "AccessDenied",
    "ExpiredToken",
    "InvalidAccessKeyId",
    "InvalidArgument",
    "InvalidRequest",
    "NoSuchKey",
    "AuthorizationHeaderMalformed",
    "RequestTimeTooSkewed",
    "SignatureDoesNotMatch",
}


def emit(**fields: Any) -> None:
    print("PROBE_RESULT:" + json.dumps(fields, separators=(",", ":")))


def main() -> int:
    response: dict[str, Any] | None = None
    sample = bytearray()
    client: Any = None
    try:
        encoded = sys.stdin.buffer.readline(32_768).strip()
        request = json.loads(base64.b64decode(encoded, validate=True).decode("utf-8"))
        access_id = request.get("access_id")
        secret = request.get("secret")
        object_key = request.get("object_key")
        if (
            not isinstance(access_id, str)
            or not access_id
            or not isinstance(secret, str)
            or not secret
            or not isinstance(object_key, str)
            or not object_key
            or ".." in object_key.split("/")
            or "\x00" in object_key
            or request.get("max_bytes") != MAX_BYTES
        ):
            emit(outcome="invalid_input")
            return 0

        client = boto3.client(
            "s3",
            endpoint_url="https://eodata.dataspace.copernicus.eu",
            aws_access_key_id=access_id,
            aws_secret_access_key=secret,
            region_name="default",
            config=Config(
                signature_version="s3v4",
                s3={"addressing_style": "path"},
                retries={"total_max_attempts": 1},
            ),
        )
        response = client.get_object(
            Bucket="eodata",
            Key=object_key,
            Range=f"bytes=0-{MAX_BYTES - 1}",
        )
        status = int(response.get("ResponseMetadata", {}).get("HTTPStatusCode", 0))
        content_range = response.get("ContentRange", "")
        match = re.fullmatch(r"bytes 0-(\d+)/(?:\d+|\*)", content_range)
        end = int(match.group(1)) if match else MAX_BYTES
        content_length = response.get("ContentLength")
        expected = end + 1
        if (
            status != 206
            or not match
            or end >= MAX_BYTES
            or (content_length is not None and int(content_length) != expected)
        ):
            emit(outcome="range_rejected", http_status=status)
            return 0

        sample.extend(response["Body"].read(expected))
        if len(sample) != expected:
            emit(outcome="range_truncated", http_status=status)
            return 0
        is_tiff = len(sample) >= 4 and bytes(sample[:4]) in {
            b"II*\x00",
            b"MM\x00*",
        }
        emit(outcome="range_ok", http_status=status, bytes=len(sample), is_tiff=is_tiff)
        return 0
    except ClientError as exc:
        error = exc.response.get("Error", {})
        code = str(error.get("Code", ""))
        safe_code = code if code in ALLOWED_ERROR_CODES else "unclassified"
        status = int(exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode", 0))
        emit(outcome="provider_error", http_status=status, error_code=safe_code)
        return 0
    except (BotoCoreError, ValueError, TypeError, OSError):
        emit(outcome="sdk_or_transport_error")
        return 0
    except Exception:
        # Suppress tracebacks: they may include request metadata.
        emit(outcome="helper_error")
        return 0
    finally:
        if response and response.get("Body"):
            response["Body"].close()
        if sample:
            sample[:] = b"\x00" * len(sample)
        if client:
            client.close()


if __name__ == "__main__":
    raise SystemExit(main())
