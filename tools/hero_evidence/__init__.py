"""Hero asset evidence checker for ZIPTIDE (see docs/project_art_plan/HERO_EVIDENCE_SYSTEM.md)."""

from .core import (  # noqa: F401
    FAILED,
    INSUFFICIENT,
    MISSING,
    PENDING,
    REJECTED,
    SATISFIED,
    STALE,
    VALIDATORS,
    VERDICT_ACCEPTED,
    VERDICT_INCOMPLETE,
    VERDICT_REJECTED,
    AssetResult,
    Context,
    Finding,
    HeroEvidenceError,
    Manifest,
    Policy,
    RequirementResult,
    check_manifests,
    evaluate_manifest,
    evidence_stub,
    load_manifest,
    load_policy,
    register_validator,
    requirement_hash,
    sha256_file,
    source_fingerprint,
)
from . import validators  # noqa: F401  (registers the built-in requirement kinds)
from . import semantics  # noqa: F401  (socket_roles, clip_roles and morphology checks)
from . import frametiming, ingest, templates  # noqa: F401,E402
