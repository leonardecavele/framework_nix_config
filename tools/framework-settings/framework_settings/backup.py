"""One private backup destination. Only encrypted Restic data crosses SMB."""

import fcntl
import ipaddress
import json
import os
import re
import secrets
import signal
import subprocess
import tempfile
import time
from contextlib import closing, contextmanager
from datetime import datetime
from pathlib import Path

from .local import Local
from .model import Values
from .session import query, run
from .storage import private

INTERVAL = 14 * 86400
LOCKED = "Unlock the Login keyring and try again."
OFFLINE = "NAS unavailable or connection interrupted"
TRUST = "Waiting for the trusted local network"


def secret(kind: str, value: str | None = None) -> str:
    """An empty value forgets this local credential. Never prompt from a timer."""
    import secretstorage
    from jeepney.wrappers import DBusErrorResponse
    from secretstorage.exceptions import SecretStorageException

    try:
        with closing(secretstorage.dbus_init()) as bus:
            collection = secretstorage.get_collection_by_alias(bus, "default")
            if collection.is_locked():
                raise RuntimeError(LOCKED)
            attrs = {"application": "framework-backups", "purpose": kind}
            if value:
                collection.create_item(
                    "Framework backups / " + kind, attrs, value.encode(), replace=True
                )
                return ""
            items = list(collection.search_items(attrs))
            if value == "":
                for item in items:
                    item.delete()
                return ""
            if len(items) != 1 or items[0].is_locked():
                raise RuntimeError(LOCKED)
            return items[0].get_secret().decode()
    except (
        SecretStorageException,
        DBusErrorResponse,
        OSError,
        RuntimeError,
        ValueError,
        EOFError,
    ):
        # Never expose transport exceptions, item content or unlock prompts.
        raise RuntimeError(LOCKED) from None


def validate(data: Values) -> None:
    addr = ipaddress.ip_address(data["host"])
    if not any(
        addr in ipaddress.ip_network(net)
        for net in ("192.168.0.0/16", "10.0.0.0/8", "172.16.0.0/12")
    ):
        raise ValueError("Use a private LAN IPv4 address")
    for item in (data["share"], *data["folder"].split("/")):
        if not re.fullmatch(r"[\w-][\w .-]{0,80}", item) or item.endswith((" ", ".")):
            raise ValueError(
                "Use a dedicated folder and plain share names, without dot segments"
            )
    if not data["user"] or any(ord(c) < 32 for c in data["user"] + data["domain"]):
        raise ValueError("Enter a valid SMB user and optional domain")


def network(host: str) -> str:
    try:
        route = json.loads(run("ip", "-j", "route", "get", host))[0]
        if "gateway" not in route and route.get("dev") != "lo":
            uuid = run(
                "nmcli", "-g", "GENERAL.CON-UUID", "device", "show", route["dev"]
            )
            if re.fullmatch("[0-9a-f-]{36}", uuid):
                return uuid
    except (RuntimeError, ValueError, IndexError, KeyError):
        pass
    raise RuntimeError(TRUST)


@contextmanager
def locked():
    path = private(Path(os.environ["XDG_RUNTIME_DIR"]) / "framework-backup")
    with (path / "job").open("a") as file:
        try:
            fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError("Backup operation already running") from None
        yield


def failure(error: bytes, code: int) -> str:
    text = error.lower()
    for terms, message in (
        (
            (b"quota", b"disk full", b"no space", b"disk_full"),
            "NAS quota or disk space exhausted",
        ),
        ((b"wrong password", b"no key found"), "Recovery key refused"),
        (
            (
                b"logon",
                b"log in",
                b"authentication",
                b"login",
                b"password",
                b"access denied",
                b"access_denied",
                b"permission denied",
            ),
            "SMB credentials or access refused",
        ),
        (
            (
                b"repository does not exist",
                b"not a repository",
                b"unable to open config",
            ),
            "Repository not found. Check the destination.",
        ),
        ((b"already locked", b"exclusive lock"), "Repository in use"),
        (
            (b"corrupt", b"invalid data", b"integrity", b"hash does not match"),
            "Integrity error. Keep previous snapshots.",
        ),
        ((b"timeout", b"connection", b"unreachable", b"broken pipe", b"eof"), OFFLINE),
    ):
        if any(term in text for term in terms):
            return message
    if code == 3:
        return "Partial copy. Some files could not be read."
    if code < 0:
        return "Transfer interrupted"
    return f"Backup operation failed (exit {code}). Check the share and local folders."


def invoke(
    argv: list[str], env: dict[str, str], source: bytes = b"", timeout: int = 65
) -> bytes:
    try:
        with subprocess.Popen(
            argv,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
            start_new_session=True,
        ) as proc:
            try:
                out, err = proc.communicate(source, timeout=timeout)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.communicate()
                raise RuntimeError(OFFLINE) from None
            if proc.returncode:
                raise RuntimeError(failure(err, proc.returncode))
            return out
    except OSError:
        raise RuntimeError("Could not start backup tools") from None


class Repository:
    def __init__(self, data: Values, password: str):
        self.data = data
        self.target = "nas:" + data["share"] + "/" + data["folder"]
        self.env = {
            key: os.environ[key]
            for key in ("PATH", "HOME", "TMPDIR", "XDG_RUNTIME_DIR")
            if key in os.environ
        }
        masked = (
            invoke(["rclone", "obscure", "-"], self.env, password.encode())
            .decode()
            .strip()
        )
        self.env.update(
            RCLONE_CONFIG="/dev/null",
            RCLONE_CONFIG_NAS_TYPE="smb",
            RCLONE_CONFIG_NAS_HOST=data["host"],
            RCLONE_CONFIG_NAS_USER=data["user"],
            RCLONE_CONFIG_NAS_DOMAIN=data["domain"] or "WORKGROUP",
            RCLONE_CONFIG_NAS_PASS=masked,
            RCLONE_CONNECT_TIMEOUT="10s",
            RCLONE_TIMEOUT="45s",
            RCLONE_RETRIES="1",
            RCLONE_LOW_LEVEL_RETRIES="2",
            GOMAXPROCS="2",
        )

    def remote(self, *args: str, source: bytes = b"") -> bytes:
        return invoke(["rclone", *args], self.env, source)

    def test(self) -> str:
        path = self.target + "/.probe-" + secrets.token_hex(18)
        data = secrets.token_bytes(32)
        self.remote("rcat", path, source=data)
        try:
            if self.remote("cat", path) != data:
                raise RuntimeError("SMB read-back failed")
        finally:
            self.remote("deletefile", path)
        return "Temporary write, read and removal verified"

    def restic(self, key: str, *args: str, timeout: int = 180) -> bytes:
        if not key:
            raise RuntimeError("Recovery key required")
        return invoke(
            [
                "restic",
                "--repo",
                "rclone:" + self.target,
                "--no-cache",
                "--password-file",
                "/dev/stdin",
                "-o",
                "rclone.timeout=30s",
                *args,
            ],
            self.env,
            key.encode() + b"\n",
            timeout,
        )

    def identity(self, key: str) -> str:
        identity = json.loads(self.restic(key, "cat", "config"))["id"]
        if (
            not re.fullmatch("[0-9a-f]{64}", identity)
            or self.data.get("id", identity) != identity
        ):
            raise RuntimeError(
                "Unexpected repository identity. No backup changes made."
            )
        return identity

    def initialize(self, key: str) -> str:
        if self.data.get("id"):
            raise RuntimeError("Already connected")
        self.remote("mkdir", self.target)
        if json.loads(self.remote("lsjson", self.target)):
            raise RuntimeError("Folder is not empty. Use Connect existing backup.")
        self.restic(key, "init")
        return self.identity(key)

    def action(self, key: str, task: str, value: str = "") -> str:
        if not self.data.get("id"):
            raise ValueError("First create or reconnect a repository")
        self.identity(key)
        if task == "copy":
            roots = folders(self.data)
            if any(
                Path.home() not in p.parents or not p.is_dir() or p.resolve() != p
                for p in roots
            ):
                raise ValueError("Missing or redirected source. Check covered folders.")
            self.restic(
                key,
                "backup",
                "--quiet",
                "--one-file-system",
                "--tag",
                "framework",
                "--",
                *map(str, roots),
                timeout=7200,
            )
            return "Backup completed"
        if task == "check":
            self.restic(key, "check", "--read-data", timeout=7200)
            return "Integrity check completed"
        if task == "snapshots":
            return self.restic(key, "snapshots", "--json").decode()
        if task == "restore":
            if not re.fullmatch("[a-f0-9]{64}", value):
                raise ValueError("Invalid snapshot")
            target = tempfile.mkdtemp(prefix="Restored-", dir=Path.home())
            self.restic(
                key, "restore", value, "--target", target, "--verify", timeout=7200
            )
            return "Restored and verified in " + target
        if task == "space":
            return self.remote("size", self.target).decode()
        if task == "preview":
            return self.restic(
                key,
                "forget",
                "--dry-run",
                "--json",
                "--tag",
                "framework",
                "--keep-last",
                "12",
                "--keep-monthly",
                "12",
            ).decode()
        if task == "forget":
            ids = value.split()
            if not ids or not all(re.fullmatch("[a-f0-9]{64}", s) for s in ids):
                raise ValueError("Invalid snapshot list")
            # The NAS is shared. Another client may have changed what should be kept.
            current = removals(self.action(key, "preview"))
            if sorted(ids) != sorted(item["id"] for item in current):
                raise ValueError("Snapshot selection changed. Review retention again.")
            self.restic(key, "forget", *ids)
            return "Selected snapshots forgotten. No pack pruning performed."
        raise ValueError("Unknown backup action")


def removals(preview: str) -> list[Values]:
    return [s for group in json.loads(preview) or [] for s in group.get("remove") or []]


def folders(data: Values) -> list[Path]:
    return [Path.home() / "Backup", *(Path(p) for p in data.get("extra", []))]


def stamp(ts: int) -> str:
    return datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M") if ts else "Never"


def description(data: Values) -> str:
    last = data.get("success", 0)
    return "\n".join(
        [
            (
                "Connected repository   " + data["id"][:12]
                if data.get("id")
                else "No repository linked"
            ),
            "SMB   " + (destination(data) if data.get("host") else "Not configured"),
            "Last success   " + stamp(last),
            "Next due   "
            + (stamp(last + INTERVAL) if last else "First backup pending"),
            "Last incident   " + data.get("incident", "None"),
            "Covered folders",
            *map(str, folders(data)),
            "Includes hidden files. Excludes other filesystems below these folders. Symlinks are saved as links.",
        ]
    )


def destination(data: Values) -> str:
    return "//" + data["host"] + "/" + data["share"] + "/" + data["folder"]


def operate(
    task: str,
    value: str = "",
    *,
    automatic: bool = False,
    reviewed: Local | None = None,
) -> str:
    with locked():
        profile = Local("backup")
        if reviewed is not None and profile.raw != reviewed.raw:
            raise ValueError("Backup profile changed. Review the destination again.")
        data = profile.data
        if automatic and (
            not data.get("id") or time.time() - data.get("success", 0) < INTERVAL
        ):
            return ""
        if not data.get("host"):
            raise ValueError("Connect NAS first")
        validate(data)
        try:
            if network(data["host"]) != data.get("network"):
                raise RuntimeError(TRUST)
            # is-active exits nonzero both for an inactive unit and an unavailable bus.
            if (
                automatic
                and query(
                    "systemctl",
                    "--user",
                    "show",
                    "swaylock.service",
                    "-p",
                    "ActiveState",
                    "--value",
                )
                != "inactive"
            ):
                raise RuntimeError("Waiting for an unlocked Sway session")
            repo = Repository(data, secret("SMB"))
            if task == "test":
                return repo.test()
            if task in ("init", "connect"):
                identity = (
                    repo.initialize(value) if task == "init" else repo.identity(value)
                )
                secret("Restic", value)
                data["id"] = identity
                profile.save()
                return "Repository linked   " + identity[:12]
            result = repo.action(secret("Restic"), task, value)
            if task == "copy":
                data["success"] = int(time.time())
                data.pop("incident", None)
                profile.save()
            return result
        except (RuntimeError, ValueError) as err:
            issue = (
                str(err)
                if isinstance(err, RuntimeError)
                else "Check source folders or repository metadata."
            )
            if task == "copy" and data.get("incident") != issue:
                data["incident"] = issue
                profile.save()
            raise


def scheduled() -> None:
    try:
        operate("copy", automatic=True)
    except (RuntimeError, OSError, ValueError, KeyError):
        raise SystemExit(1) from None
