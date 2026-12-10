"""Per-feature pipeline state: ``.bdd/features/FEAT-n-slug/state.json``.

The state records how far a feature has got, which gates passed (and what proved it), the
assumptions an autonomous run made, what each phase cost, and the git position at which the
tests were proven red. Human approvals live in the same file but are written only by the
approve hook (they are deliberately not part of this module's write API).
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

from . import enforcement, productmap, store
from .config import BDD_DIR
from .errors import UsageError
from .issues import HIDDEN_CELL, safe_cell

STATE_FILE = "state.json"
PHASES = ("discover", "specify", "test-design", "examples", "system-map", "refine", "bind",
          "tasks", "implement", "verify", "done")
HUMAN_GATES = ("rules", "examples")
MACHINE_GATES = ("discover", "test-design", "system-map", "refine", "bind", "tasks", "implement", "verify")
# Phase a feature moves to once the named gate has passed.
GATE_NEXT = {"discover": "specify", "rules": "test-design", "test-design": "examples",
             "examples": "system-map", "system-map": "refine", "refine": "bind", "bind": "tasks",
             "tasks": "implement", "implement": "verify", "verify": "done"}
AUTONOMY = ("guided", "standard", "auto", "autopilot")
RESULTS = ("pass", "fail")


def slug(title: str) -> str:
    """ASCII, lower-case, hyphenated folder suffix for a feature title ('feature' if nothing is left)."""
    ascii_text = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")[:40] or "feature"


def path_of(feature_dir: Path) -> Path:
    return feature_dir / STATE_FILE


KINDS = ("feature", "adopt")        # adopt: describes behaviour the system already has; production code stays as it is


def new_state(feature_id: str, title: str, autonomy: str, kind: str = "feature") -> dict:
    """A new feature is held to the technical design (``designsections``) and its tasks to the design and their risks
    (``route.MARKER``); a feature from before has no marker, and an adoption describes code that already exists."""
    return {"schema": store.SCHEMA, "feature": feature_id, "kind": kind, "title": title, "created_at": store.utc_now(),
            "phase": PHASES[0], "autonomy": {"level": autonomy, "switches": []}, "gates": {},
            "approvals": [], "assumptions": [], "cost": {}, "red": None, "hooks_seen": False,
            "changes": [], "technical_design": kind == "feature", "against_design": kind == "feature"}


def observe_hooks(root: Path, feature_dir: Path) -> bool:
    """Copy 'hooks have run in this project' into the feature's state, one way only.

    The marker files can be deleted; the state is CLI-managed and checked at the gates. Once a
    feature has been built where hooks ran, it stays recorded as such."""
    if enforcement.hooks_seen(root) and not load(feature_dir).get("hooks_seen"):
        update(feature_dir, lambda current: current.__setitem__("hooks_seen", True))
    return bool(load(feature_dir).get("hooks_seen"))


def used_numbers(root: Path) -> list[int]:
    base = store.features_dir(root)
    return [int(m.group(1)) for p in base.iterdir() if (m := re.match(r"FEAT-(\d+)(?:-|$)", p.name))] if base.is_dir() else []


def next_id(root: Path) -> str:
    """The next free feature id: one more than the highest in use, at least FEAT-001 (FEAT-000 is the sample)."""
    return f"FEAT-{max([0, *used_numbers(root)]) + 1:03d}"


def mapped_features(root: Path) -> tuple[list[productmap.Feature], str]:
    """The features of ``.bdd/product.md`` in build order, and a note when the map is there but cannot be used.

    A map that has problems is ignored as a whole (``bdd gallery --check`` reports them) and never raises: starting a
    feature must not fail on a file the person has not finished."""
    path = root / BDD_DIR / productmap.FILE
    if not path.is_file():
        return [], ""
    try:
        features, issues = productmap.read(path)
    except (OSError, UnicodeError):
        return [], f"the feature map is ignored: .bdd/{productmap.FILE} cannot be read"
    if issues:
        codes = ", ".join(sorted({issue.code for issue in issues}))
        return [], (f"the feature map is ignored: .bdd/{productmap.FILE} has problems ({codes}); "
                    "`bdd gallery --check` lists them")
    return sorted(features, key=lambda f: (int(f.order), f.id)), ""


def number_of(feature_id: str) -> int:
    return int(feature_id.rpartition("-")[2])


def next_feature(root: Path, outside_map: bool = False) -> tuple[str, str, str]:
    """(id, the map's name for it or '', a note for the person): the first map feature with no folder yet, in build order;
    without a usable map, or when every map feature is started, the plain next id. ``outside_map`` asks for an id above
    every folder and every map feature, for work the map does not list (an adoption)."""
    features, note = mapped_features(root)
    used = set(used_numbers(root))
    if outside_map:
        return f"FEAT-{max([0, *used, *(number_of(f.id) for f in features)]) + 1:03d}", "", note
    for feature in features:
        if number_of(feature.id) not in used:
            name = safe_cell(feature.name)
            return feature.id, "" if name == HIDDEN_CELL else name, note
    if features:
        note = "every feature of the map is started; this id is not in the map"
    return next_id(root), "", note


def map_warning(root: Path, feature_id: str, title: str) -> str:
    """What to tell the person who starts ``feature_id`` as ``title`` while a feature map exists ('' when nothing is amiss)."""
    features, note = mapped_features(root)
    if not features:
        return note
    mapped = next((f for f in features if number_of(f.id) == number_of(feature_id)), None)
    if mapped is None:
        return (f"{feature_id} is not in the feature map (.bdd/{productmap.FILE}); its design rows will not find it. The map is "
                "read-only once the design is approved: add the feature with `/greenlight:change design` first")
    if mapped.name.casefold() != title.strip().casefold():
        name = safe_cell(mapped.name)
        return f"the feature map calls {mapped.id} '{name}'" if name != HIDDEN_CELL else f"the feature map gives {mapped.id} another name"
    return ""


def create(root: Path, feature_id: str, title: str, autonomy: str, kind: str = "feature") -> Path:
    store.parse_feature_id(feature_id)
    if autonomy not in AUTONOMY:
        raise UsageError(f"autonomy must be one of {', '.join(AUTONOMY)}")
    if kind not in KINDS:
        raise UsageError(f"kind must be one of {', '.join(KINDS)}")
    if not title.strip():
        raise UsageError("a feature needs a title")
    base = store.features_dir(root)
    existing = [p.name for p in base.glob(feature_id + "*") if p.name == feature_id or p.name.startswith(feature_id + "-")]
    if existing:
        raise UsageError(f"{feature_id} already exists ({existing[0]})")
    feature_dir = base / f"{feature_id}-{slug(title)}"
    store.write_json(path_of(feature_dir), new_state(feature_id, title.strip(), autonomy, kind))
    return feature_dir


def _missing(feature_dir: Path) -> UsageError:
    return UsageError(f"{feature_dir.name} has no {STATE_FILE}; create the feature with `bdd state init`")


def load(feature_dir: Path) -> dict:
    try:
        return store.read_json(path_of(feature_dir), "state file")
    except FileNotFoundError:
        raise _missing(feature_dir) from None


def update(feature_dir: Path, mutate) -> dict:
    """Apply ``mutate`` to the feature's state under the file lock."""
    try:
        return store.update_json(path_of(feature_dir), "state file", mutate)
    except FileNotFoundError:
        raise _missing(feature_dir) from None


def advance_phase(state: dict, gate: str) -> None:
    target = GATE_NEXT.get(gate)
    if target and PHASES.index(target) > PHASES.index(state["phase"]):
        state["phase"] = target


def add_assumption(feature_dir: Path, text: str, rationale: str, alternatives: list[str]) -> str:
    if not text.strip() or not rationale.strip():
        raise UsageError("an assumption needs both text and a rationale")
    created: list[str] = []

    def mutate(state: dict) -> None:
        digits = state["feature"].split("-", 1)[1]
        assumption_id = f"A-{digits}.{len(state['assumptions']) + 1}"
        state["assumptions"].append({"id": assumption_id, "text": text.strip(), "rationale": rationale.strip(),
                                     "alternatives": alternatives, "at": store.utc_now()})
        created.append(assumption_id)

    update(feature_dir, mutate)
    return created[0]


def add_cost(feature_dir: Path, phase: str, tokens: int, seconds: float) -> dict:
    if phase not in PHASES:
        raise UsageError(f"unknown phase '{phase}'; phases are: {', '.join(PHASES)}")
    if tokens < 0 or seconds < 0:
        raise UsageError("tokens and seconds cannot be negative")

    def mutate(state: dict) -> None:
        entry = state["cost"].setdefault(phase, {"tokens": 0, "seconds": 0.0, "runs": 0})
        entry["tokens"] += tokens
        entry["seconds"] = round(entry["seconds"] + seconds, 3)
        entry["runs"] += 1

    return update(feature_dir, mutate)


def amend_cost(feature_dir: Path, phase: str, tokens: int | None, seconds: float | None, reason: str) -> dict:
    """Correct the recorded cost of a phase. The figures it replaces stay in ``cost_amendments`` with the reason, so a
    correction is never silent. Returns that amendment."""
    if not reason.strip():
        raise UsageError("a correction needs --reason: say why the recorded figure is wrong and where the right one comes from")
    if tokens is None and seconds is None:
        raise UsageError("a correction needs --tokens, --seconds or both: the figures the phase should have")
    if (tokens or 0) < 0 or (seconds or 0) < 0:
        raise UsageError("tokens and seconds cannot be negative")
    amendment: dict = {}

    def mutate(state: dict) -> None:
        entry = state["cost"].get(phase)
        if entry is None:
            recorded = ", ".join(state["cost"]) or "none"
            raise UsageError(f"{state['feature']} has no cost recorded for {phase}; phases with a cost: {recorded}")
        was = {"tokens": entry["tokens"], "seconds": entry["seconds"]}
        entry["tokens"] = entry["tokens"] if tokens is None else tokens
        entry["seconds"] = entry["seconds"] if seconds is None else round(seconds, 3)
        amendment.update(phase=phase, was=was, now={"tokens": entry["tokens"], "seconds": entry["seconds"]},
                         reason=reason.strip(), at=store.utc_now())
        state.setdefault("cost_amendments", []).append(dict(amendment))

    update(feature_dir, mutate)
    return amendment


def switch_autonomy(feature_dir: Path, level: str, reason: str) -> dict:
    if level not in AUTONOMY:
        raise UsageError(f"autonomy must be one of {', '.join(AUTONOMY)}")
    if not reason.strip():
        raise UsageError("a mode switch needs --reason: quote what the user said")

    def mutate(state: dict) -> None:
        current = state["autonomy"]["level"]
        if current == level:
            raise UsageError(f"autonomy is already {level}")
        state["autonomy"]["switches"].append({"from": current, "to": level, "reason": reason.strip(),
                                              "at": store.utc_now(), "phase": state["phase"]})
        state["autonomy"]["level"] = level

    return update(feature_dir, mutate)
