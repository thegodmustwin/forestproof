from __future__ import annotations

from dataclasses import FrozenInstanceError
from types import SimpleNamespace

import pytest

from services.worker.trusted_validators import (
    TrustedSourceValidatorRegistry,
    TrustedValidatorError,
    ValidatorRegistration,
)


def receipt(**overrides):
    values = {
        "source_id": "provider-a",
        "product_id": "product-v1",
        "source_record_id": "record-one",
        "source_version": "release-1",
        "policy_id": "policy-one",
        "policy_revision": 1,
        "area_id": "area-one",
        "area_sha256": "a" * 64,
        "validator_id": "provider-a-validator",
        "validator_version": "1.0.0",
        "payload": b"trusted-by-fixture",
        "quality_checks": ("PAYLOAD_VALID", "NORMALIZED_VALID"),
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def registration(validate):
    return ValidatorRegistration(
        source_id="provider-a",
        product_id="product-v1",
        validator_id="provider-a-validator",
        validator_version="1.0.0",
        validate=validate,
    )


def test_exact_registered_source_product_validator_and_checks_are_required():
    calls = []

    def validate(source_receipt, normalized):
        calls.append((source_receipt, normalized))
        if source_receipt.payload != b"trusted-by-fixture" or normalized != {"record": "one"}:
            raise ValueError("fixture mismatch")
        if (source_receipt.source_record_id, source_receipt.source_version,
                source_receipt.policy_id, source_receipt.area_id) != (
                "record-one", "release-1", "policy-one", "area-one"):
            raise ValueError("receipt identity was not preserved")
        return ("PAYLOAD_VALID", "NORMALIZED_VALID")

    registry = TrustedSourceValidatorRegistry((registration(validate),))
    source_receipt = receipt()
    registry.validate(source_receipt, {"record": "one"})
    assert calls == [(source_receipt, {"record": "one"})]

    with pytest.raises(TrustedValidatorError, match="No trusted source validator"):
        registry.validate(receipt(product_id="product-v2"), {"record": "one"})

    with pytest.raises(TrustedValidatorError, match="rejected or could not verify"):
        registry.validate(receipt(), {"record": "unverified"})


@pytest.mark.parametrize(
    "checks",
    [(), ("PAYLOAD_VALID",), ("PAYLOAD_VALID", "PAYLOAD_VALID"), ("lowercase", "NORMALIZED_VALID")],
)
def test_validator_must_return_exact_unique_safe_receipt_checks(checks):
    registry = TrustedSourceValidatorRegistry((registration(lambda _payload, _normalized: checks),))
    with pytest.raises(TrustedValidatorError, match="checks do not match"):
        registry.validate(receipt(), {"record": "one"})


def test_empty_registry_fails_closed_and_registry_is_immutable():
    registry = TrustedSourceValidatorRegistry()
    with pytest.raises(TrustedValidatorError):
        registry.validate(receipt(), {"record": "one"})
    with pytest.raises(FrozenInstanceError):
        registry._validators = {}  # type: ignore[misc]
    populated = TrustedSourceValidatorRegistry((
        registration(lambda _payload, _normalized: ("PAYLOAD_VALID", "NORMALIZED_VALID")),
    ))
    with pytest.raises(TypeError):
        populated._validators[("other", "product", "validator", "1.0.0")] = lambda *_: ()


def test_duplicate_registrations_and_unstable_identifiers_are_rejected():
    item = registration(lambda _payload, _normalized: ("PAYLOAD_VALID", "NORMALIZED_VALID"))
    with pytest.raises(ValueError, match="Duplicate"):
        TrustedSourceValidatorRegistry((item, item))

    with pytest.raises(ValueError, match="exact validator release"):
        ValidatorRegistration("provider-a", "product-v1", "validator", "latest", lambda *_: ())
