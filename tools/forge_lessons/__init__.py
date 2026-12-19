"""Game Forge lessons: validation and reconciliation around GPT's lessons.json.

Does not store lessons. See docs/production/game_forge/LESSON_VERIFICATION_CONTRACT.md.
Standard library only.
"""

from .core import (  # noqa: F401
    CONTRACT_PATH,
    CURRENT,
    OTHER_BRANCH,
    STALE,
    UNVERIFIABLE,
    Finding,
    GitOracle,
    LessonError,
    applicable,
    check_gaps,
    check_lessons,
    contradictions,
    effectiveness,
    history,
    load_contract,
    load_lessons,
    obsolete,
    promotion,
    provenance_state,
    search_gaps,
    stamp,
    verify_stamp,
)
