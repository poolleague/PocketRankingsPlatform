"""Create independent fictional Tournament stacks under one operator-owned Docker context."""
import argparse
import base64
import contextlib
import hashlib
import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path
from urllib.parse import urlsplit

from contract import Account, GATEWAY, LABEL, LeaseLost, ProvisioningError, Settings

MIB = 1024 * 1024
APP_UID = 1654
APP = "tournament-app"
DATABASE = "tournament-db"
PROJECT_PREFIX = "pr-provision-test-"


def command(arguments, reason, *, timeout=60, input_stream=None, output_stream=None, allow_missing=False):
    """Never emit subprocess arguments, inspection data or tool errors carrying secrets."""
    try:
        result = subprocess.run(arguments, stdin=input_stream, stdout=output_stream or subprocess.PIPE,
                                stderr=subprocess.PIPE, timeout=timeout, check=False)
    except (OSError, subprocess.TimeoutExpired) as exception:
        raise ProvisioningError(reason) from exception
    if result.returncode and not allow_missing:
        raise ProvisioningError(reason)
    return result


def atomic_file(path, content, *, app=False):
    """Keep generated configuration and private files bounded to the owner-controlled root."""
    if path.is_symlink():
        raise ProvisioningError("configuration")
    fd, temporary = tempfile.mkstemp(prefix=".provision-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(content.encode("utf-8") if isinstance(content, str) else content)
        if os.name == "posix":
            os.chmod(temporary, 0o600)
            if app:
                os.chown(temporary, APP_UID, APP_UID)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def directory(path, *, app=False):
    if path.is_symlink():
        raise ProvisioningError("configuration")
    path.mkdir(mode=0o700, exist_ok=True)
    if os.name == "posix":
        os.chmod(path, 0o700)
        if app:
            os.chown(path, APP_UID, APP_UID)
    return path


def secret(path, value, *, app=False):
    """Persist one credential generation so interrupted and resumed installations stay compatible."""
    if path.is_symlink():
        raise ProvisioningError("configuration")
    if not path.exists():
        atomic_file(path, value, app=app)
    return path.read_text(encoding="utf-8")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def openssl(*arguments):
    executable = shutil.which("openssl")
    if not executable and os.name == "nt":
        executable = r"C:\Program Files\Git\usr\bin\openssl.exe"
    command([executable or "openssl", *map(str, arguments)], "configuration")


@contextlib.contextmanager
def exclusive_runner(root):
    """Prevent overlapping executor processes on this host, including across restarts."""
    path = root / ".executor.lock"
    if path.is_symlink():
        raise ProvisioningError("configuration")
    with path.open("a+b") as stream:
        if stream.tell() == 0:
            stream.write(b"\0")
            stream.flush()
        stream.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exception:
            raise ProvisioningError("configuration") from exception
        yield


class Host:
    def __init__(self, settings):
        self.settings = settings
        self.account = Account(settings)
        self.installations = directory(settings.root / "installations")
        self.routes = directory(settings.root / "routes")

    @staticmethod
    def docker(*args, reason="container", **kwargs):
        return command(["docker", *map(str, args)], reason, **kwargs)

    def inspect(self, kind, name, *, required=True):
        result = self.docker(kind, "inspect", name, allow_missing=True)
        if result.returncode:
            if not required and (b"no such" in result.stderr.lower() or b"not found" in result.stderr.lower()):
                return None
            raise ProvisioningError("container")
        return json.loads(result.stdout)[0]

    def verify_host(self):
        """Require a local engine and a dedicated loopback-only, explicitly labeled fixture gateway."""
        context = self.docker("context", "show").stdout.decode().strip()
        info = json.loads(self.docker("context", "inspect", context).stdout)[0]
        endpoint = os.environ.get("DOCKER_HOST") or info["Endpoints"]["docker"]["Host"]
        if not endpoint.startswith(("unix://", "npipe://")):
            raise ProvisioningError("configuration")
        gateway = self.inspect("container", GATEWAY)
        ports = [binding for bindings in gateway["NetworkSettings"]["Ports"].values()
                 for binding in (bindings or [])]
        if (gateway["Config"]["Labels"].get("com.pocketrankings.provision.gateway") != "fixture"
                or not gateway["State"]["Running"] or not ports
                or any(binding["HostIp"] not in ("127.0.0.1", "::1") for binding in ports)
                or not any(mount["Destination"] == "/etc/caddy/managed" and not mount["RW"]
                           for mount in gateway["Mounts"])):
            raise ProvisioningError("configuration")
        for image in (self.settings.image, self.settings.postgres):
            if self.inspect("image", image)["Id"] != image:
                raise ProvisioningError("configuration")

    def capacity(self, current):
        """Apply an admission ceiling to this local host without creating or resizing cloud resources."""
        installations = sum(1 for path in self.installations.iterdir()
                            if path != current and path.is_dir() and (path / "identity.json").is_file())
        memory = int(self.docker("info", "--format", "{{.MemTotal}}").stdout)
        expected = (self.settings.reserve_mib + (installations + 1) * 352) * MIB
        linux_available = None
        meminfo = Path("/proc/meminfo")
        if meminfo.is_file():
            for line in meminfo.read_text().splitlines():
                if line.startswith("MemAvailable:"):
                    linux_available = int(line.split()[1]) * 1024
                    break
        if (installations >= self.settings.instance_limit or memory < expected
                or (linux_available is not None and linux_available < (self.settings.reserve_mib + 352) * MIB)
                or shutil.disk_usage(self.settings.root).free < self.settings.disk_mib * MIB):
            raise ProvisioningError("capacity")

    def compose(self, installation, *args, reason="container"):
        return self.docker("compose", "--project-name", installation.project, "--env-file", installation.root / "compose.env",
                           "-f", self.settings.template / "docker-compose.production.yml", "-f", installation.root / "overlay.json",
                           *args, timeout=110, reason=reason)

    def owned_container(self, installation, name, *, required=True):
        info = self.inspect("container", f"{installation.project}-{name}-1", required=required)
        if info is not None:
            labels = info["Config"]["Labels"]
            if labels.get(LABEL) != installation.claim.installation or labels.get("com.docker.compose.project") != installation.project:
                raise ProvisioningError("configuration")
        return info

    def ensure_network(self, installation):
        """Join only this installation's isolated ingress to the dedicated fixture gateway."""
        net = self.inspect("network", installation.network, required=False)
        if net is None:
            self.docker("network", "create", "--internal", "--label", f"{LABEL}={installation.claim.installation}", installation.network)
            net = self.inspect("network", installation.network)
        if not net["Internal"] or net["Labels"].get(LABEL) != installation.claim.installation:
            raise ProvisioningError("configuration")
        gateway = self.inspect("container", GATEWAY)
        settings = gateway["NetworkSettings"]["Networks"]
        if installation.network not in settings:
            self.docker("network", "connect", "--alias", urlsplit(self.settings.account_private).hostname,
                        installation.network, GATEWAY)
            settings = self.inspect("container", GATEWAY)["NetworkSettings"]["Networks"]
        return settings[installation.network]["IPAddress"]

    def check_project(self, installation):
        """Refuse existing containers and volumes that do not prove installation ownership."""
        for service in (APP, DATABASE, "database-roles", "database-migrate"):
            self.owned_container(installation, service, required=False)
        volume = self.inspect("volume", installation.project + "_postgres_data", required=False)
        if volume is not None and volume["Labels"].get(LABEL) != installation.claim.installation:
            raise ProvisioningError("configuration")

    def check_manifest(self, installation):
        data = json.loads(self.compose(installation, "config", "--format", "json", reason="configuration").stdout)
        services = data["services"]
        if set(services) != {APP, DATABASE, "database-roles", "database-migrate"}:
            raise ProvisioningError("configuration")
        for name, service in services.items():
            image = self.settings.image if name in (APP, "database-migrate") else self.settings.postgres
            if service.get("ports") or service.get("privileged") or service.get("build") or service["image"] != image:
                raise ProvisioningError("configuration")
            if service["labels"].get(LABEL) != installation.claim.installation:
                raise ProvisioningError("configuration")
        if (not data["networks"]["database-private"]["internal"]
                or set(services[DATABASE]["networks"]) != {"database-private"}
                or set(services[APP]["networks"]) != {"database-private", "app-ingress"}
                or not services[APP]["read_only"]):
            raise ProvisioningError("configuration")

    def backup(self, installation, filename):
        """Capture a PostgreSQL archive without host port, database password or raw records in output."""
        db = self.owned_container(installation, DATABASE)
        if not db["State"]["Running"]:
            raise ProvisioningError("backup")
        target = installation.backups / filename
        fd, temporary = tempfile.mkstemp(prefix=".backup-", dir=installation.backups)
        try:
            # Check size while streaming instead of accepting an unbounded archive on the shared disk.
            with os.fdopen(fd, "wb") as stream:
                with subprocess.Popen(
                    ["docker", "exec", db["Id"], "pg_dump", "-Fc", "--no-password",
                     "-U", "tournament_app", "-d", "pocketrankings_tournament"],
                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL
                ) as process:
                    try:
                        # The app's initial archive is small. A timeout bounds stalled daemons and database calls.
                        import threading
                        timeout = threading.Timer(80, process.kill)
                        timeout.daemon = True
                        timeout.start()
                        size = 0
                        while chunk := process.stdout.read(64 * 1024):
                            size += len(chunk)
                            if size > 128 * MIB:
                                raise ProvisioningError("backup")
                            stream.write(chunk)
                        if process.wait(timeout=5) or size < 5:
                            raise ProvisioningError("backup")
                    finally:
                        timeout.cancel()
                        if process.poll() is None:
                            process.kill()
            with open(temporary, "rb", buffering=0) as stream:
                if stream.read(5) != b"PGDMP":
                    raise ProvisioningError("backup")
                stream.seek(0)
                self.docker("exec", "-i", db["Id"], "pg_restore", "--list", input_stream=stream, reason="backup")
            os.replace(temporary, target)
            return digest(target)
        except (OSError, subprocess.SubprocessError) as exception:
            raise ProvisioningError("backup") from exception
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)

    def publish_route(self, installation):
        """Install a fixture route that remains closed until Account permits the exact installation."""
        claim = installation.claim
        target = self.routes / (installation.project + ".caddy")
        previous = target.read_bytes() if target.is_file() else None
        atomic_file(target, f"""
{claim.origin} {{
    tls /run/provisioning/tls.crt /run/provisioning/tls.key
    @internal path /internal/* /health/*
    handle @internal {{
        respond 404
    }}
    handle {{
        forward_auth {self.settings.account_upstream}:8080 {{
            uri /internal/provisioning/access/{claim.installation}
            header_up Host {urlsplit(self.settings.account_private).hostname}
            import /run/provisioning/route-header.caddy
            @withdrawn status 403
            handle_response @withdrawn {{
                respond "Please update payment or contact support." 403
            }}
        }}
        reverse_proxy {installation.alias}:8080
    }}
}}
""".lstrip())
        try:
            self.docker("exec", GATEWAY, "caddy", "validate", "--config", "/etc/caddy/Caddyfile", reason="route")
            self.docker("exec", GATEWAY, "caddy", "reload", "--config", "/etc/caddy/Caddyfile", reason="route")
        except ProvisioningError:
            if previous is None:
                target.unlink()
            else:
                atomic_file(target, previous)
            raise

    def install(self, installation):
        claim = installation.claim
        self.capacity(installation.root)
        installation.prepare()
        self.check_project(installation)
        address = self.ensure_network(installation)
        installation.write_compose(address)
        self.check_manifest(installation)
        self.account.report(claim, "infrastructure")
        self.compose(installation, "up", "-d", "--pull", "never", APP, reason="migration")
        application = self.owned_container(installation, APP)
        migration = self.owned_container(installation, "database-migrate")
        if application["Image"] != self.settings.image or migration["Image"] != self.settings.image or migration["State"]["ExitCode"] != 0:
            raise ProvisioningError("migration")
        self.account.report(claim, "migration")
        for attempt in range(15):
            try:
                self.docker("exec", GATEWAY, "wget", "-qO", "/dev/null", "-T", "4",
                            "--header", "Host: " + urlsplit(claim.origin).netloc,
                            "--header", "X-Forwarded-Proto: https",
                            f"http://{installation.alias}:8080/health/ready", reason="health", timeout=6)
                break
            except ProvisioningError:
                if attempt == 14:
                    raise
                time.sleep(1)
        self.account.report(claim, "validation")
        backup = self.backup(installation, "baseline.dump")
        self.account.report(claim, "check")
        self.publish_route(installation)
        self.account.report(claim, "ready", organizerKeyId=installation.organizer_id,
                            organizerPublicKey=installation.organizer_public.read_text(), backupSha256=backup)

    def suspend(self, installation):
        """Stop application activity and preserve the exact database, keys and protected backup."""
        backup = None
        if installation.root.exists():
            installation.assert_identity()
            self.check_project(installation)
            app = self.owned_container(installation, APP, required=False)
            if app is not None and app["State"]["Running"]:
                self.compose(installation, "stop", APP)
            db = self.owned_container(installation, DATABASE, required=False)
            if db is not None and db["State"]["Running"]:
                backup = self.backup(installation, "retained.dump")
            elif db is not None:
                raise ProvisioningError("backup")
        self.account.report(installation.claim, "retained", backupSha256=backup)

    def once(self):
        claim = self.account.claim()
        if claim is None:
            return "idle"
        installation = Installation(self.settings, claim)
        try:
            self.verify_host()
            self.account.report(claim, "check")
            if claim.action == "install":
                self.install(installation)
                return "ready"
            self.suspend(installation)
            return "retained"
        except LeaseLost:
            return "lease_changed"
        except ProvisioningError as exception:
            try:
                self.account.report(claim, "fault", failure=str(exception))
            except LeaseLost:
                return "lease_changed"
            return "retry_" + str(exception)
        except (OSError, ValueError, KeyError):
            try:
                self.account.report(claim, "fault", failure="configuration")
            except LeaseLost:
                return "lease_changed"
            return "retry_configuration"


class Installation:
    def __init__(self, settings, claim):
        self.settings = settings
        self.claim = claim
        self.project = PROJECT_PREFIX + uuid.UUID(claim.installation).hex
        self.root = settings.root / "installations" / self.project
        self.network = self.project + "-ingress"
        self.alias = self.project + "-app"
        self.backups = self.root / "backups"
        self.organizer_public = self.root / "organizer.pub"
        self.organizer_id = None

    @property
    def identity(self):
        return {"installation": self.claim.installation, "slug": self.claim.slug, "origin": self.claim.origin,
                "image": self.settings.image, "postgres": self.settings.postgres}

    def assert_identity(self):
        path = self.root / "identity.json"
        if self.root.is_symlink() or path.is_symlink() or not path.is_file() or json.loads(path.read_text()) != self.identity:
            raise ProvisioningError("configuration")

    def prepare(self):
        """Create separately scoped database, session, player and Organizer credentials once."""
        if self.root.exists():
            self.assert_identity()
        else:
            directory(self.root)
            atomic_file(self.root / "identity.json", json.dumps(self.identity))
        protected = directory(self.root / "secrets")
        app = directory(protected / "app", app=True)
        cert = directory(protected / "certificates", app=True)
        database = directory(protected / "postgres")
        migration = directory(protected / "migration", app=True)
        directory(self.root / "data-protection", app=True)
        directory(self.backups)

        secret(database / "password", secrets.token_hex(32))
        migrator = secret(database / "migrator-password", secrets.token_hex(32))
        runtime = secret(database / "runtime-password", secrets.token_hex(32))
        secret(migration / "connection", f"Host={DATABASE};Database=pocketrankings_tournament;Username=pocketrankings_migrator;Password={migrator}", app=True)
        secret(app / "ConnectionStrings__TournamentDatabase", f"Host={DATABASE};Database=pocketrankings_tournament;Username=pocketrankings_runtime;Password={runtime}", app=True)
        for name in ("Privacy__SuppressionHashKey", "OrganizerAccess__HashKey", "PlayerAccess__HashKey"):
            secret(app / name, base64.b64encode(secrets.token_bytes(32)), app=True)
        self.organizer_id = secret(app / "OrganizerAccess__KeyId", str(uuid.uuid4()), app=True)
        organizer_key = app / "OrganizerAccess__PrivateKeyPem"
        if organizer_key.is_symlink() or self.organizer_public.is_symlink():
            raise ProvisioningError("configuration")
        with tempfile.TemporaryDirectory(dir=self.root) as temporary:
            temp = Path(temporary)
            if not organizer_key.exists():
                openssl("genpkey", "-algorithm", "RSA", "-pkeyopt", "rsa_keygen_bits:2048", "-out", temp / "organizer.key")
                atomic_file(organizer_key, (temp / "organizer.key").read_bytes(), app=True)
            openssl("pkey", "-in", organizer_key, "-pubout", "-out", temp / "organizer.pub")
            atomic_file(self.organizer_public, (temp / "organizer.pub").read_bytes())
            pw = app / "Deployment__DataProtectionCertificatePassword"
            secret(pw, secrets.token_hex(24), app=True)
            if not (cert / "current.pfx").is_file():
                openssl("req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "14",
                        "-subj", "/CN=" + self.project, "-keyout", temp / "session.key", "-out", temp / "session.crt")
                openssl("pkcs12", "-export", "-inkey", temp / "session.key", "-in", temp / "session.crt",
                        "-passout", f"file:{pw}", "-out", temp / "session.pfx")
                atomic_file(cert / "current.pfx", (temp / "session.pfx").read_bytes(), app=True)
        atomic_file(cert / "fixture-ca.pem", self.settings.ca.read_bytes(), app=True)
        for name, value in {
            "Installation__Key": self.claim.slug, "AccountIdentity__PublicKeyPem": self.settings.account_public_key.read_text(),
            "OrganizerAccess__Enabled": "true", "OrganizerAccess__AccountConnectUrl": self.settings.account_public + "/organizer-access/connect",
            "OrganizerAccess__AccountCheckUrl": self.settings.account_private + "/internal/organizer-access/check",
            "PlayerAccess__Enabled": "true", "PlayerAccess__AccountConnectUrl": self.settings.account_public + "/Account/Connect",
        }.items():
            atomic_file(app / name, value, app=True)

    def write_compose(self, address):
        """Bind the locked template to unique ingress, mount root and read-only image references."""
        env = {
            "COMPOSE_PROJECT_NAME": self.project, "DEPLOYMENT_INSTANCE_ID": self.project,
            "DEPLOYMENT_ROOT": self.root.as_posix(), "DEPLOYMENT_ALLOWED_HOSTS": urlsplit(self.claim.origin).hostname,
            "DEPLOYMENT_TRUSTED_PROXY_ADDRESS": address, "DEPLOYMENT_INGRESS_NETWORK": self.network,
            "TOURNAMENT_IMAGE": self.settings.image, "POSTGRES_IMAGE": self.settings.postgres,
        }
        if any("\r" in str(value) or "\n" in str(value) or "$" in str(value) for value in env.values()):
            raise ProvisioningError("configuration")
        atomic_file(self.root / "compose.env", "".join(f"{key}={value}\n" for key, value in env.items()))
        labels = {LABEL: self.claim.installation}
        services = {name: {"labels": labels} for name in (APP, DATABASE, "database-roles", "database-migrate")}
        services[APP].update({
            "networks": {"database-private": {}, "app-ingress": {"aliases": [self.alias]}},
            "environment": {"SSL_CERT_FILE": "/run/secrets/pocketrankings/certificates/fixture-ca.pem"},
            "mem_limit": "192m", "cpus": 0.75,
        })
        services[DATABASE].update({"mem_limit": "160m", "cpus": 0.75})
        atomic_file(self.root / "overlay.json", json.dumps(
            {"services": services, "volumes": {"postgres_data": {"labels": labels}}}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("configuration", type=Path)
    parser.add_argument("--watch", action="store_true", help="Poll the private Account queue continuously.")
    args = parser.parse_args()
    if os.name == "posix":
        os.umask(0o077)
    try:
        settings = Settings.load(args.configuration)
        with exclusive_runner(settings.root):
            host = Host(settings)
            host.verify_host()
            while True:
                try:
                    result = host.once()
                    if result != "idle" or not args.watch:
                        print(result, flush=True)
                except ProvisioningError:
                    print("account_unavailable", flush=True)
                    if not args.watch:
                        return 1
                if not args.watch:
                    return 0
                time.sleep(5)
    except KeyboardInterrupt:
        return 0
    except (ProvisioningError, OSError, KeyError, ValueError, TypeError):
        print("executor_configuration_or_host_unavailable", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
