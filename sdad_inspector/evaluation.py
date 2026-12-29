"""Compare a selected receipt using only the app's pinned Protocol library."""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from .errors import InspectorError
from .version import __version__


@lru_cache(maxsize=1)
def _readers():
    # Never import the inspected project or a user-selected engine. The two
    # pure readers ship with this app, including in the frozen executable.
    from .engine import authenticate_release_archive, bundled_engine_root

    if authenticate_release_archive(bundled_engine_root()).doctor_version != __version__:
        raise ValueError("The comparison library does not match this Inspector.")
    from .bundled_engine.scripts.sdad_validator.evaluation import evaluate
    from .bundled_engine.scripts.sdad_validator.state_contract import inspect_state

    return inspect_state, evaluate


@dataclass(frozen=True)
class EvaluationContext:
    state_text: str
    packet: str
    validation_relation: str
    active_spec: str | None

    def compare(self, *, path: str, receipt: dict, spec: bytes | None,
                source_match: str, log_match: str, retained: bytes | None) -> dict:
        try:
            inspect_state, evaluate = _readers()
        except (InspectorError, ImportError, OSError, ValueError, RuntimeError):
            return {"status": "unverified", "reason": "reader"}

        # The navigation reader accepts general YAML. A measured result needs
        # the narrower Protocol contract on the very same bounded state bytes.
        state = inspect_state(self.state_text)
        snapshot = state.snapshot
        if state.state_version != 2 or snapshot is None or any(issue.severity == "error" for issue in state.issues):
            return {"status": "unverified", "reason": "state"}
        packet = snapshot.active_packet.get("id")
        spec_path = snapshot.scalar("active_spec")
        if (packet is None or packet.value != self.packet
                or spec_path is None or spec_path.value != self.active_spec
                or snapshot.validation_packet_relation() != self.validation_relation
                or path not in {route.value for route in snapshot.routed_docs}):
            return {"status": "unverified", "reason": "state"}
        return evaluate(receipt=receipt, packet=self.packet, validation_relation=self.validation_relation,
                        active_spec=self.active_spec, spec=spec, source_match=source_match,
                        log_match=log_match, retained=retained)
