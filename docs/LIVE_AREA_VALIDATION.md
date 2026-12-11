# LIVE import area and validator contract

**Engineering state — 11 December 2026.** This contract strengthens the disabled LIVE import candidate. It does not approve an operating area, authorize a source, or activate a feed.

## Why both checks exist

A receipt that says `PASS` is data supplied by the retrieval pipeline. By itself, it does not prove that the source bytes support the normalized record, that the source uses the interpretation ForestProof claims, or that the record belongs inside the approved operating area. LIVE entry therefore requires two separate checks:

1. A source/area policy revision that pins the exact area geometry.
2. A code-reviewed validator registered for the exact source, product, validator ID, and validator version.

The policy supplies the permission and spatial scope. The validator supplies source-specific interpretation. Neither can substitute for the other.

## Versioned area policy

`services/worker/source_policy.py` reads policy schema v1 for historical compatibility. V1 policies do not contain geometry and cannot authorize a new LIVE import. Schema v2 adds `area_geometry`; its `area_sha256` must equal the SHA-256 digest of canonical, bounded GeoJSON stored in that same immutable revision.

`services/worker/area_geometry.py` accepts only two-dimensional WGS84 `Polygon` and `MultiPolygon` operating areas. It rejects extra GeoJSON fields, malformed coordinates, non-finite or out-of-range positions, invalid topology, open rings, and oversized geometry. A polygon part spanning 180 degrees or more must be split at the antimeridian, avoiding the planar interpretation of a wrapped boundary.

Every normalized observation geometry must be wholly covered by the pinned area. Boundary contact counts as covered. A partially overlapping polygon fails. Antimeridian-crossing observation polygons must also be split into valid parts. The check proves containment in the geometry recorded by the policy; it does not prove that the geometry is an official forest, legal, administrative, or community boundary. Geta remains unapproved until a source-linked area and its authorized use are independently established.

## Code-trusted source validators

`services/worker/trusted_validators.py` defines a frozen registry keyed by the exact `(source_id, product_id, validator_id, validator_version)` tuple. Registrations are application code, never values uploaded in a policy or submitted by a browser. Validator versions such as `latest` are rejected. A validator inspects the retained receipt bytes and normalized values, then returns unique uppercase check codes; the result must exactly equal the receipt's recorded quality checks.

API import and owner provenance reads use `configured_live_source_validators()`. Encrypted recovery calls the same function and reruns the exact validator against every imported row and its original receipt. If the source validator is missing, changes version, or rejects the bytes, import/read/recovery fails closed. This makes validator code part of the reproducibility requirement.

The production registry is deliberately empty. The offline API tests inject an explicitly named test-only validator; that fixture cannot be selected by production source policy. No real source has a registered validator, and this change does not make the LIVE import route usable for real data.

## What this does not establish

It does not verify external source terms, access costs or quotas; approve Geta or any other geometry; implement a provider adapter; fetch data; prove recurring coverage; provide policy expiry deletion; perform an independent backup restore; or authorize public publication. Those gates remain distinct and must be evidenced before the owner-only pilot or public live monitoring can be called ready.
