"""Code-registered source validators required before a receipt may enter LIVE."""
from __future__ import annotations

import re
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Callable, Iterable, Mapping

from services.worker.source_receipts import SourceReceipt


_IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}\Z")
_CHECK_CODE = re.compile(r"[A-Z][A-Z0-9_]{0,63}\Z")
Validator = Callable[[SourceReceipt, Mapping[str, Any]], Iterable[str]]


class TrustedValidatorError(ValueError):
    """No code-trusted validator accepted the exact source receipt."""


@dataclass(frozen=True)
class ValidatorRegistration:
    source_id: str
    product_id: str
    validator_id: str
    validator_version: str
    validate: Validator

    def __post_init__(self) -> None:
        for field_name in ("source_id", "product_id", "validator_id", "validator_version"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not _IDENTIFIER.fullmatch(value):
                raise ValueError(f"{field_name} must be a stable non-secret identifier.")
            if field_name.endswith("version") and value.strip().lower() == "latest":
                raise ValueError(f"{field_name} must identify an exact validator release, not latest.")
        if not callable(self.validate):
            raise ValueError("A source validator implementation is required.")


@dataclass(frozen=True, slots=True, init=False)
class TrustedSourceValidatorRegistry:
    """Immutable allowlist assembled by application code; empty means imports fail closed."""

    _validators: Mapping[tuple[str, str, str, str], Validator]

    def __init__(self, registrations: Iterable[ValidatorRegistration] = ()):
        validators: dict[tuple[str, str, str, str], Validator] = {}
        for registration in registrations:
            if not isinstance(registration, ValidatorRegistration):
                raise TypeError("Only explicit validator registrations are accepted.")
            key = (registration.source_id, registration.product_id,
                   registration.validator_id, registration.validator_version)
            if key in validators:
                raise ValueError("Duplicate source validator registration.")
            validators[key] = registration.validate
        object.__setattr__(self, "_validators", MappingProxyType(validators))

    def validate(self, receipt: SourceReceipt, normalized: Mapping[str, Any]) -> None:
        key = (receipt.source_id, receipt.product_id, receipt.validator_id, receipt.validator_version)
        validator = self._validators.get(key)
        if validator is None:
            raise TrustedValidatorError("No trusted source validator is registered for this source version.")
        try:
            # The trusted implementation receives the immutable receipt envelope,
            # not just its payload, so it can bind the bytes to the exact source
            # record, version, policy and area asserted by the worker.
            returned = validator(receipt, normalized)
            if isinstance(returned, (str, bytes)):
                raise ValueError("The validator returned an invalid check collection.")
            checks = tuple(returned)
        except Exception:
            raise TrustedValidatorError("The registered source validator rejected or could not verify the receipt.") from None
        if (not checks or any(not isinstance(code, str) or not _CHECK_CODE.fullmatch(code) for code in checks)
                or len(checks) != len(set(checks)) or set(checks) != set(receipt.quality_checks)):
            raise TrustedValidatorError("The source receipt checks do not match the trusted validator result.")


def configured_live_source_validators() -> TrustedSourceValidatorRegistry:
    """Return the code-reviewed production registry shared by import and recovery.

    It is intentionally empty until an exact source adapter and its validator are
    implemented and reviewed together. Never populate it from runtime policy data.
    """
    return TrustedSourceValidatorRegistry()
