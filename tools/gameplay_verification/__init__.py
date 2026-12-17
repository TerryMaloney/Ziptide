"""Gameplay verification: measurement contracts, evidence intake and verdicts.

See docs/production/gameplay_verification/GAMEPLAY_VERIFICATION_CONTRACT.md.
Standard library only.
"""

from .core import (  # noqa: F401
    CONTRACTS_PATH,
    FORGE_LIBRARY_PATH,
    GameplayVerificationError,
    Record,
    Verdict,
    check_contracts,
    forge_metrics,
    judge,
    load_contracts,
    read_jsonl,
    read_nunit,
)
