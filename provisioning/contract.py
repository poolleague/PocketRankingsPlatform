"""The host worker accepts only exact private fixture origins and signed lease operations."""
import base64
import hashlib
import hmac
import http.client
import json
import re
import socket
import ssl
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

SLUG = re.compile(r"[a-z0-9][a-z0-9-]{1,38}[a-z0-9]\Z")
IMAGE = re.compile(r"sha256:[0-9a-f]{64}\Z")
PRIVATE_HOST = re.compile(r"(?:[a-z0-9][a-z0-9-]*\.)+example\.test\Z")
GATEWAY = "pr-provision-test-gateway"
LABEL = "com.pocketrankings.provision.installation"


class ProvisioningError(Exception):
    """A bounded reason that can safely be logged or sent to Account."""


class LeaseLost(Exception):
    """A cancellation or competing lease forbids any further host work."""


def private_origin(value):
    """Keep all network access on the isolated HTTPS fixture."""
    parsed = urlsplit(value)
    if (parsed.scheme != "https" or not parsed.hostname or not PRIVATE_HOST.fullmatch(parsed.hostname)
            or parsed.path or parsed.query or parsed.fragment or parsed.username is not None
            or parsed.port is None or value != f"https://{parsed.hostname}:{parsed.port}"):
        raise ProvisioningError("configuration")
    return parsed


def configured_path(config, name):
    """Separate owner-controlled paths from the signed job payload."""
    path = Path(config[name])
    if not path.is_absolute():
        raise ProvisioningError("configuration")
    return path.resolve(strict=True)


@dataclass(frozen=True)
class Settings:
    root: Path
    template: Path
    account_private: str
    account_public: str
    account_upstream: str
    tournament_domain: str
    public_port: int
    image: str
    postgres: str
    ca: Path
    account_public_key: Path
    executor_key: bytes
    instance_limit: int
    reserve_mib: int
    disk_mib: int

    @classmethod
    def load(cls, path):
        raw = json.loads(path.read_text(encoding="utf-8"))
        if raw.get("mode") != "fixture":
            raise ProvisioningError("configuration")
        private = private_origin(raw["accountPrivateOrigin"])
        public = private_origin(raw["accountPublicOrigin"])
        if private.hostname == public.hostname or not PRIVATE_HOST.fullmatch(raw["tournamentDomain"]):
            raise ProvisioningError("configuration")
        if not IMAGE.fullmatch(raw["tournamentImage"]) or not IMAGE.fullmatch(raw["postgresImage"]):
            raise ProvisioningError("configuration")
        if (not re.fullmatch(r"[a-z0-9][a-z0-9-]{2,50}", raw["accountUpstream"])
                or type(raw["publicPort"]) is not int or not 1024 <= raw["publicPort"] <= 65535
                or raw["publicPort"] != public.port or raw["publicPort"] == private.port):
            raise ProvisioningError("configuration")
        limits = [raw[name] for name in ("instanceLimit", "reserveMiB", "diskMiB")]
        if any(type(value) is not int for value in limits):
            raise ProvisioningError("configuration")
        if not 1 <= limits[0] <= 50 or limits[1] < 256 or limits[2] < 256:
            raise ProvisioningError("configuration")
        root = configured_path(raw, "root")
        template = configured_path(raw, "template")
        if root == root.parent or root == template or not (root / ".provisioning-fixture").is_file():
            raise ProvisioningError("configuration")
        digest = hashlib.sha256()
        for name in ("docker-compose.production.yml", "deployment/postgres/bootstrap.sh", "deployment/postgres/roles.sql"):
            digest.update(name.encode() + b"\0" + (template / name).read_bytes())
        if digest.hexdigest() != raw["templateSha256"]:
            raise ProvisioningError("configuration")
        key = base64.b64decode(configured_path(raw, "executorKeyFile").read_text().strip(), validate=True)
        ca = configured_path(raw, "fixtureCa")
        account_key = configured_path(raw, "accountPublicKey")
        if len(key) != 32 or not account_key.read_text().startswith("-----BEGIN PUBLIC KEY-----"):
            raise ProvisioningError("configuration")
        return cls(root, template, raw["accountPrivateOrigin"], raw["accountPublicOrigin"], raw["accountUpstream"],
                   raw["tournamentDomain"], raw["publicPort"], raw["tournamentImage"], raw["postgresImage"],
                   ca, account_key, key, *limits)


@dataclass(frozen=True)
class Claim:
    installation: str
    slug: str
    action: str
    origin: str
    lease: str

    @classmethod
    def parse(cls, data, settings):
        identifier = str(uuid.UUID(data["installation"]))
        slug = data["slug"]
        expected_origin = f"https://{slug}.{settings.tournament_domain}:{settings.public_port}"
        if (identifier != data["installation"] or not SLUG.fullmatch(slug)
                or data["action"] not in ("install", "suspend") or data["origin"] != expected_origin
                or data["imageId"] != settings.image or not re.fullmatch(r"[a-f0-9]{64}", data["lease"])):
            raise ProvisioningError("configuration")
        return cls(identifier, slug, data["action"], expected_origin, data["lease"])


class LocalTls(http.client.HTTPSConnection):
    """TLS validates the private name while socket access stays on loopback."""

    def connect(self):
        peer = socket.create_connection(("127.0.0.1", self.port), self.timeout)
        try:
            self.sock = self._context.wrap_socket(peer, server_hostname=self.host)
        except BaseException:
            peer.close()
            raise


class Account:
    def __init__(self, settings):
        self.settings = settings
        self.target = private_origin(settings.account_private)
        self.tls = ssl.create_default_context(cafile=str(settings.ca))

    def request(self, operation, body):
        issued = str(int(time.time()))
        nonce = str(uuid.uuid4())
        digest = hashlib.sha256(body).hexdigest()
        canonical = f"pr-provision-v1\n{operation}\n{issued}\n{nonce}\n{digest}".encode("ascii")
        signature = hmac.new(self.settings.executor_key, canonical, hashlib.sha256).hexdigest()
        connection = LocalTls(self.target.hostname, self.target.port, context=self.tls, timeout=12)
        try:
            connection.request("POST", f"/internal/provisioning/{operation}", body, {
                "Content-Type": "application/json", "X-PR-Provision-Time": issued,
                "X-PR-Provision-Nonce": nonce, "X-PR-Provision-Signature": signature,
            })
            response = connection.getresponse()
            raw = response.read(8193)
            if len(raw) > 8192:
                raise ProvisioningError("interrupted")
            if response.status == 409:
                raise LeaseLost()
            if response.status == 204:
                return None
            if response.status != 200 or operation != "claim":
                raise ProvisioningError("interrupted")
            return json.loads(raw)
        except (OSError, http.client.HTTPException, ValueError) as exception:
            raise ProvisioningError("interrupted") from exception
        finally:
            connection.close()

    def claim(self):
        body = self.request("claim", b"")
        return Claim.parse(body, self.settings) if body is not None else None

    def report(self, claim, step, **evidence):
        payload = dict(installation=claim.installation, lease=claim.lease, step=step, **evidence)
        self.request("report", json.dumps(payload, separators=(",", ":")).encode())
