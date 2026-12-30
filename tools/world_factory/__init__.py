"""Pilot 65 world factory: an isolated, offline, report-only prototype.

World spec + seed -> generated world (regions, routes, settlements, livelihoods, history, encounters,
optional discoveries, jobs in the WORLD_DATA step vocabulary, consequences) -> validation -> repair ->
bounded simulation -> save/migrate. Standard-library Python only. It never touches Unity, never edits
canon docs and never blocks a merge. See docs/research/living_universe/05_WORLD_FACTORY.md.
"""

GENERATOR_VERSION = "1.0.0"

# Each subsystem carries its own version so a change to one regenerates only that layer
# (see save.py: contentVersions). Keys are stable; never rename one.
SUBSYSTEM_VERSIONS = {
    "geography": 1,
    "routes": 1,
    "resources": 1,
    "utilities": 1,
    "settlements": 1,
    "history": 1,
    "species": 1,
    "encounters": 1,
    "discoveries": 1,
    "jobs": 1,
    "identity": 1,
    "agents": 1,
}
