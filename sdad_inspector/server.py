from __future__ import annotations

import hmac
import json
import mimetypes
import os
import secrets
import subprocess
import sys
import threading
import time
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable
from urllib.parse import unquote, urlsplit

from .corrections import MAX_ACTIVE_RECORDS, MAX_STORAGE_BYTES, CorrectionError, CorrectionStore
from .dialogs import normalize_clipboard_path, read_clipboard_text, select_markdown_export_path, select_project_directory
from .engine import EngineInfo
from .errors import InspectorError, ProjectRequiredError
from .paths import canonical_directory, safe_project_path
from .preferences import PREFERENCES_SCHEMA_VERSION, RecentProjectsStore
from .progress import InspectionProgress
from .protocols import ProtocolAdapterReference, resolve_protocol_adapter
from .rule5 import write_rule5_export
from .snapshot import SNAPSHOT_SCHEMA_VERSION, inspect_project
from .updater import ProductUpdateManager

MAX_REQUEST_BYTES = 64 * 1024
REJECTED_BODY_DRAIN_SECONDS = 0.2
REPOSITORY_URL = "https://github.com/LiveTrack-X/sdad-inspector"


class InspectorService:
    def __init__(
        self,
        project_root: str | Path | None,
        sdad_checkout: str | Path,
        *,
        timeout: float = 30,
        engine_info: EngineInfo | None = None,
        protocol_adapter: ProtocolAdapterReference = None,
        project_picker: Callable[[str | None], str | None] | None = None,
        clipboard_reader: Callable[[], str] | None = None,
        preferences_store: RecentProjectsStore | None = None,
        rule_export_picker: Callable[[str], str | None] | None = None,
        update_manager: ProductUpdateManager | None = None,
    ) -> None:
        self._lock = threading.RLock()
        self._operation_lock = threading.Lock()
        self._progress = InspectionProgress()
        self.timeout = timeout
        self.sdad_checkout = canonical_directory(sdad_checkout, label="SDAD checkout")
        self.protocol_adapter = resolve_protocol_adapter(protocol_adapter)
        self.engine = engine_info or self.protocol_adapter.probe_engine(
            self.sdad_checkout,
            timeout=min(timeout, 10),
        )
        self.protocol_adapter.validate_engine(self.engine)
        self._project_picker = project_picker
        self._clipboard_reader = clipboard_reader
        self._recent_projects = preferences_store or RecentProjectsStore()
        self._corrections = CorrectionStore(self._recent_projects.path.with_name("corrections-v1.json"))
        from .resume_store import ResumeStore
        self._resume_store = ResumeStore(self._recent_projects.path.with_name("resume-comparison-v1.sqlite3"))
        self._rule_export_picker = rule_export_picker
        self._updates = update_manager or ProductUpdateManager()
        self._update_exit_callback: Callable[[], None] | None = None
        self._project_root: Path | None = None
        self._snapshot: dict[str, Any] | None = None
        if project_root is not None:
            root = canonical_directory(project_root, label="Project root")
            snapshot = self._inspect(root, kind="initial")
            self._project_root = root
            self._snapshot = snapshot
            try:
                self._recent_projects.remember(((root, root.name),))
            except OSError:
                pass

    def _inspect(self, root: Path, *, kind: str) -> dict[str, Any]:
        self._progress.start(kind)
        try:
            snapshot = inspect_project(
                root,
                self.sdad_checkout,
                timeout=self.timeout,
                _engine_info=self.engine,
                protocol_adapter=self.protocol_adapter,
                progress_callback=self._progress.emit,
            )
        except Exception as exc:
            self._progress.fail(type(exc).__name__)
            raise
        self._progress.complete()
        return snapshot

    @property
    def project_root(self) -> Path:
        with self._lock:
            root = self._project_root
        if root is None:
            raise ProjectRequiredError("Choose an SDAD project to begin inspection.")
        return root

    @property
    def optional_project_root(self) -> Path | None:
        with self._lock:
            return self._project_root

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            snapshot = self._snapshot
        if snapshot is None:
            raise ProjectRequiredError("Choose an SDAD project to begin inspection.")
        return snapshot

    def progress(self) -> dict[str, Any]:
        return self._progress.snapshot()

    def set_project_picker(
        self, picker: Callable[[str | None], str | None] | None
    ) -> None:
        self._project_picker = picker

    def set_clipboard_reader(self, reader: Callable[[], str] | None) -> None:
        self._clipboard_reader = reader

    def set_rule_export_picker(
        self, picker: Callable[[str], str | None] | None
    ) -> None:
        self._rule_export_picker = picker

    def set_update_exit_callback(self, callback: Callable[[], None] | None) -> None:
        self._update_exit_callback = callback

    def update_status(self) -> dict[str, Any]:
        return self._updates.status()

    def check_product_update(self, *, force: bool = False) -> dict[str, Any]:
        return self._updates.start_background_check(force=force)

    def apply_product_update(self) -> dict[str, Any]:
        callback = self._update_exit_callback
        if callback is None:
            raise InspectorError("The desktop restart bridge is unavailable.")
        status = self._updates.launch_apply(project_root=self.project_root)
        timer = threading.Timer(0.35, callback)
        timer.daemon = True
        timer.start()
        return status

    def acknowledge_product_update(self) -> dict[str, Any]:
        return self._updates.acknowledge_successful_update()

    def documents(self) -> dict[str, Any]:
        root = self.project_root
        return self.protocol_adapter.load_live_documents(root)

    def verification_receipts(self, payload: dict[str, Any]) -> dict[str, Any]:
        from .receipts import load_verification_receipts

        with self._operation_lock:
            root = self.project_root
            if payload.get("project_root") != str(root):
                raise InspectorError("The selected project changed; read verification records again.")
            return load_verification_receipts(root)

    def verification_receipt_list(self, payload: dict[str, Any]) -> dict[str, Any]:
        from .receipts import ReceiptNavigationError, list_verification_receipts

        with self._operation_lock:
            root = self.project_root
            if payload.get("project_root") != str(root):
                raise ReceiptNavigationError("The selected project changed; reload receipt routes.", "receipt_navigation_project")
            return list_verification_receipts(root, offset=payload.get("offset", 0), revision=payload.get("revision"))

    def verification_receipt_inspect(self, payload: dict[str, Any]) -> dict[str, Any]:
        from .receipts import ReceiptNavigationError, inspect_verification_receipt

        with self._operation_lock:
            root = self.project_root
            if payload.get("project_root") != str(root):
                raise ReceiptNavigationError("The selected project changed; reload receipt routes.", "receipt_navigation_project")
            return inspect_verification_receipt(root, path=payload.get("path"), revision=payload.get("revision"))

    def resume_comparison(self, payload: dict[str, Any]) -> dict[str, Any]:
        with self._operation_lock:
            snapshot = self.snapshot()
            if payload.get("project_root") != snapshot["project"]["root"]:
                raise InspectorError("The selected project changed; reopen resume comparison.")
            action = payload.get("action")
            if not isinstance(action, str):
                raise InspectorError("A resume comparison action is required.")
            if action in {"enable", "observe", "replace"} and payload.get("inspection_id") != snapshot["inspection_id"]:
                raise InspectorError("The inspection changed; refresh before saving an observation.")
            return self._resume_store.apply(snapshot, action)

    def instruction_audit(self, payload: dict[str, Any]) -> dict[str, Any]:
        from .instruction_audit import AuditProjectChangedError, audit_instruction

        with self._operation_lock:
            root = self.project_root
            if payload.get("project_root") != str(root):
                raise AuditProjectChangedError("The selected project changed. Reopen the instruction audit.")
            return audit_instruction(root, self.engine, self.protocol_adapter, payload.get("path"), timeout=min(self.timeout, 10))

    def document_page(self, payload: dict[str, Any]) -> dict[str, Any]:
        from .document_pages import DocumentPageError, read_document_page

        # Serialize with project switches so a delayed request cannot read from
        # whichever project happened to become selected in the meantime.
        with self._operation_lock:
            root = self.project_root
            if payload.get("project_root") != str(root):
                raise DocumentPageError("The selected project changed; reopen this document.", "document_page_project")
            return read_document_page(root, self.engine, self.protocol_adapter, payload, timeout=min(self.timeout, 10))

    def corrections(self) -> dict[str, Any]:
        with self._lock:
            root = self._correction_root({"project_root": str(self.project_root)})
            return self._corrections.history(root, page_size=MAX_ACTIVE_RECORDS)

    def _correction_root(self, payload):
        root = self.project_root
        paths = (self._corrections.path, self._corrections.database_path, self._corrections.backup_path, self._corrections.path.with_name(self._corrections.path.name + ".lock"))
        if any(path.resolve().is_relative_to(root.resolve()) for path in paths):
            raise CorrectionError("Correction storage must be outside the inspected project.", "correction_storage")
        if payload.get("project_root") != str(root):
            raise CorrectionError("Project changed; correction operation was cancelled.", "correction_project")
        return str(root)

    def save_correction(self, payload: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            return self._corrections.save(self._correction_root(payload), payload)

    def correction_history(self, payload: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            root = self._correction_root(payload)
            return self._corrections.history(root, offset=payload.get("offset", 0), archived=payload.get("archived", False), packet=payload.get("packet"), request_id=payload.get("request_id"))

    def manage_correction(self, operation: str, payload: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            root = self._correction_root(payload)
            if operation == "import":
                return self._corrections.import_record(root, payload.get("bundle"))
            if payload.get("confirmed") is not True:
                raise CorrectionError("Confirm the selected history action first.", "correction_invalid")
            return self._corrections.set_archived(root, payload.get("draft"), operation == "archive")

    def activity(self) -> dict[str, Any]:
        root = self.project_root
        return self.protocol_adapter.load_development_activity(root)

    def recent_projects(self) -> dict[str, Any]:
        records = self._recent_projects.load()
        with self._lock:
            current = self._project_root
        if current is not None:
            current_key = os.path.normcase(str(current))
            records = [
                record
                for record in records
                if os.path.normcase(record["path"]) != current_key
            ]
        return {
            "schema_version": PREFERENCES_SCHEMA_VERSION,
            "recent_projects": records,
        }

    def ui_preferences(self) -> dict[str, Any]:
        preferences = self._recent_projects.load_ui_preferences()
        return {
            "schema_version": PREFERENCES_SCHEMA_VERSION,
            "theme": preferences.get("theme"),
            "locale": preferences.get("locale"),
            "scale": preferences.get("scale"),
        }

    def update_ui_preferences(self, payload: dict[str, Any]) -> dict[str, Any]:
        theme = payload.get("theme")
        locale = payload.get("locale")
        scale = payload.get("scale")
        if theme is None and locale is None and scale is None:
            raise InspectorError("A theme, locale, or scale preference is required.")
        if theme is not None and not isinstance(theme, str):
            raise InspectorError("The UI theme preference is invalid.")
        if locale is not None and not isinstance(locale, str):
            raise InspectorError("The UI locale preference is invalid.")
        if scale is not None and (
            not isinstance(scale, int) or isinstance(scale, bool)
        ):
            raise InspectorError("The UI scale preference is invalid.")
        try:
            preferences = self._recent_projects.update_ui_preferences(
                theme=theme,
                locale=locale,
                scale=scale,
            )
        except ValueError as exc:
            raise InspectorError(str(exc)) from exc
        return {
            "schema_version": PREFERENCES_SCHEMA_VERSION,
            "theme": preferences.get("theme"),
            "locale": preferences.get("locale"),
            "scale": preferences.get("scale"),
        }

    def open_repository(self) -> dict[str, Any]:
        return {"opened": bool(webbrowser.open(REPOSITORY_URL, new=2)), "url": REPOSITORY_URL}

    def clear_recent_projects(self) -> dict[str, Any]:
        self._recent_projects.clear()
        return {
            "schema_version": PREFERENCES_SCHEMA_VERSION,
            "recent_projects": [],
        }

    def rule5_candidates(self) -> dict[str, Any]:
        with self._lock:
            root = self._project_root
        return self.protocol_adapter.extract_rule5_candidates(root)

    def rule5_preview(self, payload: dict[str, Any]) -> dict[str, str]:
        current = self.rule5_candidates()
        if payload.get("source_sha256") != current["source_sha256"]:
            raise InspectorError("The Rule 5 finding source changed. Extract it again.")
        finding_id = payload.get("finding_id")
        if finding_id not in {candidate["finding_id"] for candidate in current["candidates"]}:
            raise InspectorError("The Rule 5 finding is no longer active.")
        return self.protocol_adapter.build_rule5_proposal(payload)

    def export_rule5(self, payload: dict[str, Any]) -> dict[str, Any]:
        if payload.get("confirmed") is not True:
            raise InspectorError("Review and explicitly confirm the Rule 5 preview before saving.")
        preview_sha256 = payload.get("preview_sha256")
        if not isinstance(preview_sha256, str):
            raise InspectorError("The Rule 5 preview identity is required.")
        with self._operation_lock:
            preview = self.rule5_preview(payload)
            if not hmac.compare_digest(preview["sha256"], preview_sha256):
                raise InspectorError("The Rule 5 preview changed. Review it again before saving.")
            picker = self._rule_export_picker
            if picker is None:
                raise InspectorError("The system Save As dialog is unavailable.")
            selected = picker(preview["suggested_filename"])
            if not selected:
                return {"saved": False, "cancelled": True, "path": None, **preview}
            destination = write_rule5_export(
                selected,
                preview["markdown"],
                forbidden_root=self.project_root,
            )
            return {
                "saved": True,
                "cancelled": False,
                "path": str(destination),
                **preview,
            }

    def pick_project(self, initial_path: str | None = None) -> dict[str, Any]:
        picker = self._project_picker
        if picker is None:
            raise InspectorError("The system folder picker is unavailable.")
        selected = picker(initial_path or str(self.project_root))
        return {
            "selected": bool(selected),
            "project_root": str(selected) if selected else None,
        }

    def paste_project_path(self) -> dict[str, Any]:
        reader = self._clipboard_reader
        if reader is None:
            raise InspectorError("Clipboard access is unavailable.")
        return {"project_root": normalize_clipboard_path(reader())}

    def rescan(self) -> dict[str, Any]:
        with self._operation_lock:
            root = self.project_root
            try:
                snapshot = self._inspect(root, kind="rescan")
            except Exception:
                # Retain the original observation, but do not serve it as current
                # after an attempted refresh failed. The original error propagates.
                with self._lock:
                    if self._snapshot is not None:
                        self._snapshot = {**self._snapshot, "inspection_status": "stale"}
                raise
            with self._lock:
                self._snapshot = snapshot
            return snapshot

    def open_project(self, project_root: str) -> dict[str, Any]:
        candidate = canonical_directory(project_root, label="Project root")
        with self._operation_lock:
            with self._lock:
                previous = self._project_root
            snapshot = self._inspect(candidate, kind="open_project")
            with self._lock:
                self._project_root = candidate
                self._snapshot = snapshot
            try:
                projects = [(candidate, candidate.name)]
                if previous is not None:
                    projects.insert(0, (previous, previous.name))
                self._recent_projects.remember(projects)
            except OSError:
                # Preference persistence must never block an otherwise valid
                # read-only project switch.
                pass
            return snapshot

    def reveal(self, relative_path: str) -> Path:
        root = self.project_root
        if relative_path in {"", "."}:
            target = root
        else:
            target = safe_project_path(
                root,
                relative_path,
                purpose="revealed file",
                must_exist=True,
                regular_file=True,
            )
        if sys.platform == "win32":
            if target.is_dir():
                os.startfile(str(target))  # type: ignore[attr-defined]
            else:
                subprocess.Popen(["explorer.exe", f"/select,{target}"], shell=False)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", "-R", str(target)], shell=False)
        else:
            location = target if target.is_dir() else target.parent
            subprocess.Popen(["xdg-open", str(location)], shell=False)
        return target


class InspectorHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False

    def __init__(
        self,
        address: tuple[str, int],
        service: InspectorService,
        static_root: Path,
        session_token: str,
    ) -> None:
        self.service = service
        self.static_root = static_root
        self.session_token = session_token
        super().__init__(address, InspectorRequestHandler)

    @property
    def origin(self) -> str:
        host, port = self.server_address[:2]
        return f"http://{host}:{port}"

    @property
    def authority(self) -> str:
        host, port = self.server_address[:2]
        return f"{host}:{port}"


class InspectorRequestHandler(BaseHTTPRequestHandler):
    server: InspectorHTTPServer

    def log_message(self, format: str, *args: object) -> None:
        return

    def _security_headers(self, *, api: bool = False) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header(
            "Permissions-Policy",
            "camera=(), microphone=(), geolocation=(), payment=(), usb=()",
        )
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self'; style-src 'self'; "
            "img-src 'self' data:; connect-src 'self'; font-src 'self'; "
            "object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'",
        )
        self.send_header("Cache-Control", "no-store" if api else "no-cache")

    def _send_json(self, status: HTTPStatus, payload: dict[str, Any]) -> None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self._security_headers(api=True)
        self.end_headers()
        self.wfile.write(data)

    def _valid_host(self) -> bool:
        return hmac.compare_digest(self.headers.get("Host", ""), self.server.authority)

    def _valid_origin(self, *, required: bool) -> bool:
        origin = self.headers.get("Origin")
        if origin is None:
            return not required
        return hmac.compare_digest(origin, self.server.origin)

    def _valid_token(self) -> bool:
        supplied = self.headers.get("X-SDAD-Session", "")
        return bool(supplied) and hmac.compare_digest(supplied, self.server.session_token)

    def _discard_rejected_body(self, max_bytes: int = MAX_REQUEST_BYTES) -> None:
        """Bound socket cleanup after rejection, without parsing request data.

        Closing with a small unread POST body can reset Windows loopback TCP
        before the client receives the denial. Never trust an unbounded length
        or wait indefinitely for a sender that has not finished its body.
        """
        if self.command != "POST" or self.headers.get("Transfer-Encoding"):
            return
        lengths = self.headers.get_all("Content-Length", [])
        if len(lengths) != 1:
            return
        try:
            remaining = int(lengths[0])
        except ValueError:
            return
        if not 0 < remaining <= max_bytes:
            return
        previous_timeout = self.connection.gettimeout()
        deadline = time.monotonic() + REJECTED_BODY_DRAIN_SECONDS
        try:
            while remaining:
                available = deadline - time.monotonic()
                if available <= 0:
                    break
                self.connection.settimeout(available)
                chunk = self.rfile.read1(min(remaining, 8192))
                if not chunk:
                    break
                remaining -= len(chunk)
        except OSError:
            pass  # The fixed rejection still stands; this connection closes.
        finally:
            self.connection.settimeout(previous_timeout)

    def _reject_api(self, status: HTTPStatus, code: str, *, drain_limit: int = MAX_REQUEST_BYTES) -> bool:
        self.close_connection = True
        self._discard_rejected_body(drain_limit)
        self._send_json(status, {"error": {"code": code}})
        return False

    def _authorize_api(self, *, mutation: bool) -> bool:
        if not self._valid_host():
            return self._reject_api(HTTPStatus.BAD_REQUEST, "invalid_host")
        if not self._valid_origin(required=mutation):
            return self._reject_api(HTTPStatus.FORBIDDEN, "invalid_origin")
        if not self._valid_token():
            return self._reject_api(HTTPStatus.FORBIDDEN, "invalid_session")
        return True

    def _read_json(self, limit: int = MAX_REQUEST_BYTES) -> dict[str, Any] | None:
        if self.headers.get_content_type() != "application/json":
            self._send_json(
                HTTPStatus.UNSUPPORTED_MEDIA_TYPE,
                {"error": {"code": "json_required"}},
            )
            return None
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = -1
        if length < 0 or length > limit:
            # This is already an authenticated rejection. Drain a small bounded
            # excess without parsing it so Windows can deliver the 413 response.
            # This cleanup allowance never changes the accepted request limit.
            self._reject_api(
                HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
                "request_too_large",
                drain_limit=limit + MAX_REQUEST_BYTES,
            )
            return None
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
        except (UnicodeError, json.JSONDecodeError):
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": {"code": "invalid_json"}})
            return None
        if not isinstance(payload, dict):
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": {"code": "object_required"}})
            return None
        return payload

    def do_GET(self) -> None:  # noqa: N802
        path = urlsplit(self.path).path
        if path.startswith("/api/"):
            if not self._authorize_api(mutation=False):
                return
            if path == "/api/health":
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "status": "ok",
                        "read_only": True,
                        "snapshot_schema_version": SNAPSHOT_SCHEMA_VERSION,
                    },
                )
                return
            if path == "/api/snapshot":
                try:
                    snapshot = self.server.service.snapshot()
                except InspectorError as exc:
                    self._send_json(HTTPStatus.UNPROCESSABLE_ENTITY, exc.to_payload())
                    return
                self._send_json(HTTPStatus.OK, snapshot)
                return
            if path == "/api/progress":
                self._send_json(HTTPStatus.OK, self.server.service.progress())
                return
            try:
                if path == "/api/corrections":
                    self._send_json(HTTPStatus.OK, self.server.service.corrections())
                    return
                if path == "/api/documents":
                    self._send_json(HTTPStatus.OK, self.server.service.documents())
                    return
                if path == "/api/activity":
                    self._send_json(HTTPStatus.OK, self.server.service.activity())
                    return
                if path == "/api/recent-projects":
                    self._send_json(HTTPStatus.OK, self.server.service.recent_projects())
                    return
                if path == "/api/preferences":
                    self._send_json(HTTPStatus.OK, self.server.service.ui_preferences())
                    return
                if path == "/api/rule5-candidates":
                    self._send_json(HTTPStatus.OK, self.server.service.rule5_candidates())
                    return
                if path == "/api/update":
                    self._send_json(HTTPStatus.OK, self.server.service.update_status())
                    return
            except InspectorError as exc:
                self._send_json(HTTPStatus.UNPROCESSABLE_ENTITY, exc.to_payload())
                return
            self._send_json(HTTPStatus.NOT_FOUND, {"error": {"code": "not_found"}})
            return
        self._serve_static(path)

    def do_POST(self) -> None:  # noqa: N802
        path = urlsplit(self.path).path
        if not self._authorize_api(mutation=True):
            return
        payload = self._read_json(MAX_STORAGE_BYTES + 1024 if path == "/api/corrections/import" else MAX_REQUEST_BYTES)
        if payload is None:
            return
        try:
            if path == "/api/instruction-audit":
                self._send_json(HTTPStatus.OK, self.server.service.instruction_audit(payload))
                return
            if path == "/api/documents/page":
                self._send_json(HTTPStatus.OK, self.server.service.document_page(payload))
                return
            if path == "/api/verification-receipts":
                self._send_json(HTTPStatus.OK, self.server.service.verification_receipts(payload))
                return
            if path == "/api/verification-receipt-list":
                self._send_json(HTTPStatus.OK, self.server.service.verification_receipt_list(payload))
                return
            if path == "/api/verification-receipt-inspect":
                self._send_json(HTTPStatus.OK, self.server.service.verification_receipt_inspect(payload))
                return
            if path == "/api/resume-comparison":
                self._send_json(HTTPStatus.OK, self.server.service.resume_comparison(payload))
                return
            if path == "/api/corrections/history":
                self._send_json(HTTPStatus.OK, self.server.service.correction_history(payload))
                return
            if path in {"/api/corrections/archive", "/api/corrections/restore", "/api/corrections/import"}:
                self._send_json(HTTPStatus.OK, self.server.service.manage_correction(path.rsplit("/", 1)[1], payload))
                return
            if path == "/api/corrections":
                self._send_json(HTTPStatus.OK, self.server.service.save_correction(payload))
                return
            if path == "/api/rescan":
                self._send_json(HTTPStatus.OK, self.server.service.rescan())
                return
            if path == "/api/project":
                project_root = payload.get("project_root")
                if not isinstance(project_root, str) or not project_root.strip():
                    self._send_json(
                        HTTPStatus.BAD_REQUEST,
                        {"error": {"code": "project_root_required"}},
                    )
                    return
                self._send_json(
                    HTTPStatus.OK, self.server.service.open_project(project_root)
                )
                return
            if path == "/api/project-picker":
                initial_path = payload.get("initial_path")
                if initial_path is not None and not isinstance(initial_path, str):
                    self._send_json(
                        HTTPStatus.BAD_REQUEST,
                        {"error": {"code": "initial_path_invalid"}},
                    )
                    return
                self._send_json(
                    HTTPStatus.OK, self.server.service.pick_project(initial_path)
                )
                return
            if path == "/api/clipboard/project-path":
                self._send_json(
                    HTTPStatus.OK, self.server.service.paste_project_path()
                )
                return
            if path == "/api/recent-projects/clear":
                try:
                    result = self.server.service.clear_recent_projects()
                except OSError:
                    self._send_json(
                        HTTPStatus.SERVICE_UNAVAILABLE,
                        {"error": {"code": "preferences_unavailable"}},
                    )
                    return
                self._send_json(HTTPStatus.OK, result)
                return
            if path == "/api/preferences":
                try:
                    result = self.server.service.update_ui_preferences(payload)
                except OSError:
                    self._send_json(
                        HTTPStatus.SERVICE_UNAVAILABLE,
                        {"error": {"code": "preferences_unavailable"}},
                    )
                    return
                self._send_json(HTTPStatus.OK, result)
                return
            if path == "/api/open-repository":
                self._send_json(HTTPStatus.OK, self.server.service.open_repository())
                return
            if path == "/api/rule5/preview":
                self._send_json(HTTPStatus.OK, self.server.service.rule5_preview(payload))
                return
            if path == "/api/rule5/export":
                self._send_json(HTTPStatus.OK, self.server.service.export_rule5(payload))
                return
            if path == "/api/update/check":
                force = payload.get("force", False)
                if not isinstance(force, bool):
                    self._send_json(
                        HTTPStatus.BAD_REQUEST,
                        {"error": {"code": "update_force_invalid"}},
                    )
                    return
                self._send_json(
                    HTTPStatus.OK,
                    self.server.service.check_product_update(force=force),
                )
                return
            if path == "/api/update/apply":
                self._send_json(HTTPStatus.OK, self.server.service.apply_product_update())
                return
            if path == "/api/update/acknowledge":
                self._send_json(
                    HTTPStatus.OK,
                    self.server.service.acknowledge_product_update(),
                )
                return
            if path == "/api/reveal":
                relative_path = payload.get("relative_path")
                if not isinstance(relative_path, str):
                    self._send_json(
                        HTTPStatus.BAD_REQUEST,
                        {"error": {"code": "relative_path_required"}},
                    )
                    return
                target = self.server.service.reveal(relative_path)
                self._send_json(
                    HTTPStatus.OK,
                    {"revealed": True, "relative_path": relative_path, "name": target.name},
                )
                return
        except InspectorError as exc:
            self._send_json(HTTPStatus.UNPROCESSABLE_ENTITY, exc.to_payload())
            return
        except OSError:
            self._send_json(
                HTTPStatus.SERVICE_UNAVAILABLE,
                {"error": {"code": "reveal_unavailable"}},
            )
            return
        self._send_json(HTTPStatus.NOT_FOUND, {"error": {"code": "not_found"}})

    def do_OPTIONS(self) -> None:  # noqa: N802
        self._send_json(HTTPStatus.METHOD_NOT_ALLOWED, {"error": {"code": "not_allowed"}})

    def _serve_static(self, request_path: str) -> None:
        if not self._valid_host():
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": {"code": "invalid_host"}})
            return
        relative = "index.html" if request_path in {"", "/"} else unquote(request_path.lstrip("/"))
        candidate = (self.server.static_root / relative).resolve(strict=False)
        try:
            candidate.relative_to(self.server.static_root)
        except ValueError:
            self._send_json(HTTPStatus.NOT_FOUND, {"error": {"code": "not_found"}})
            return
        if not candidate.is_file() or candidate.is_symlink():
            self._send_json(HTTPStatus.NOT_FOUND, {"error": {"code": "not_found"}})
            return
        try:
            data = candidate.read_bytes()
        except OSError:
            self._send_json(HTTPStatus.NOT_FOUND, {"error": {"code": "not_found"}})
            return
        if candidate.name == "index.html":
            data = data.replace(
                b"__SDAD_SESSION_TOKEN__", self.server.session_token.encode("ascii")
            )
            preferences = self.server.service.ui_preferences()
            data = data.replace(
                b"__SDAD_THEME__", str(preferences.get("theme") or "").encode("ascii")
            )
            data = data.replace(
                b"__SDAD_LOCALE__", str(preferences.get("locale") or "").encode("ascii")
            )
            data = data.replace(
                b"__SDAD_UI_SCALE__", str(preferences.get("scale") or "").encode("ascii")
            )
        content_type, _ = mimetypes.guess_type(candidate.name)
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type or "application/octet-stream")
        self.send_header("Content-Length", str(len(data)))
        self._security_headers(api=False)
        self.end_headers()
        self.wfile.write(data)


def create_server(
    service: InspectorService,
    static_root: str | Path,
    *,
    port: int = 0,
    session_token: str | None = None,
) -> InspectorHTTPServer:
    root = canonical_directory(static_root, label="Web bundle")
    if not (root / "index.html").is_file():
        raise InspectorError(
            "The web bundle does not contain index.html.", details={"path": str(root)}
        )
    token = session_token or secrets.token_urlsafe(32)
    return InspectorHTTPServer(("127.0.0.1", port), service, root, token)


def serve_browser(
    project_root: str | Path,
    sdad_checkout: str | Path,
    static_root: str | Path,
    *,
    port: int = 0,
    open_browser: bool = True,
    protocol_adapter: ProtocolAdapterReference = None,
) -> int:
    service = InspectorService(
        project_root,
        sdad_checkout,
        project_picker=lambda initial: select_project_directory(initial),
        clipboard_reader=read_clipboard_text,
        rule_export_picker=select_markdown_export_path,
        protocol_adapter=protocol_adapter,
    )
    server = create_server(service, static_root, port=port)
    url = server.origin + "/"
    print(url, flush=True)
    if open_browser:
        webbrowser.open(url, new=1)
    try:
        server.serve_forever(poll_interval=0.25)
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0
