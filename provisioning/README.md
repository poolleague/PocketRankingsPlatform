# Isolated Tournament provisioning

The host executor turns a verified fictional Account purchase into an independent
Tournament installation. It uses the approved Tournament Compose manifest and
preloaded immutable .NET 10 and PostgreSQL images. The Account web app retains the
billing and lease state. The host executor has no Account database connection.
The local gateway listens on loopback and checks current Account access before
forwarding each request.

## Requirements

- Python 3.11 or later, OpenSSL, Docker Engine with Compose, and a dedicated Caddy
  fixture gateway. No Python package installation or paid service is required.
- Separate operator-owned fixture storage and a local Docker context. Use a
  protected fixture-only directory with a marker named .provisioning-fixture.
  On Linux use mode 0700, mode 0600 files, and a trusted local executor account
  authorized for Docker and the app UID 1654. Windows operation is for disposable
  fictional tests in the operator's private temporary directory.
- Account in fixture billing mode with provisioning and Organizer access enabled.
  Account public and distinct private HTTPS names, Tournament domain, and all
  certificate SANs end in .example.test. The executor makes TLS requests
  directly to loopback with the exact private name and pinned fixture CA.
- Use a separate proxy container named pr-provision-test-gateway with label
  com.pocketrankings.provision.gateway=fixture, only loopback port bindings,
  and an internal Caddy administration listener at 127.0.0.1:2019. The executor
  verifies the dedicated container before it can change routing.

## Configuration

Put the configuration and credential material in operator-owned storage.
The executor takes an absolute-path configuration file and a boolean --watch
flag. One-shot execution is the default.

    python -B provisioning/executor.py /protected/fixture/agent.json --watch

| JSON field | Example or requirement |
|---|---|
| mode | fixture |
| root | Absolute path to the fixture root containing .provisioning-fixture |
| template | Absolute path to the approved Tournament checkout, frozen during execution |
| templateSha256 | SHA-256 over each UTF-8 relative name, a zero byte and file bytes in this order: docker-compose.production.yml, deployment/postgres/bootstrap.sh, deployment/postgres/roles.sql |
| accountPublicOrigin | https://account.provision.example.test:55460 |
| accountPrivateOrigin | https://private.provision.example.test:55461 |
| accountUpstream | Unique Account app alias on the gateway's dedicated Account ingress, such as pocketrankingsaccount |
| tournamentDomain | tournament.provision.example.test |
| publicPort | 55460, matching the shared loopback HTTPS listener and Account catalog |
| tournamentImage, postgresImage | Exact local image IDs in sha256: form, preloaded and verified separately |
| fixtureCa, accountPublicKey, executorKeyFile | Absolute paths to fixture CA, pinned Account public RSA PEM and the protected base64 executor key file |
| instanceLimit, reserveMiB, diskMiB | 4, 256, 256 for the isolated fixture, with admission also checking actual disk and engine memory |

Configure the fixture gateway with an owner-managed /etc/caddy/Caddyfile
that imports /etc/caddy/managed/*.caddy. Mount the runner's root/routes there
read-only. Mount the temporary wildcard certificate and key at
/run/provisioning/tls.crt and tls.key. Mount the separate route credential in
/run/provisioning/route-header.caddy with the following directive, replacing
the placeholder within the protected file.

    header_up X-PR-Provision-Route <base64-route-key>

Keep Account public ingress closed to /internal/*. Route only
/internal/provisioning/claim, /internal/provisioning/report and
/internal/organizer-access/check over the dedicated private HTTPS fixture
listener. The fixture gateway calls the Account route-access check directly
using its private Host value and route key. Restrict app networks to the
gateway and their own app. Keep the gateway ports on 127.0.0.1. No process should
log signed request headers, bodies, cookie values or provider references.

## Operation and recovery

- A paid, current exact order can claim one five-minute lease. Each sequential
  host report renews that lease. Lost leases cannot mark an installation ready.
  Failure backoff starts at 15 seconds and caps at five attempts. Account billing
  admins can confirm a targeted retry using their current password.
- The host runner uses one local lock and deterministic instance identifiers.
  It provisions isolated database volume, ingress, app and database resource
  limits, unique database roles and bind-mounted keys. It refuses existing
  resources with conflicting ownership labels. Timeouts leave labeled resources
  available for a bounded retry instead of replacing the database or credentials.
- App readiness, migration status, and the initial PostgreSQL archive are
  verified before a protected report records the exact origin, callback and
  Organizer public key. The proxy denies access until that transaction commits.
- Cancellation or expiry immediately closes the Account access gate. The
  executor stops the exact application, retains the database and keys, and
  takes a protected retained archive. The route gives the payment/support
  message. Legal holds still prevent eligibility for deletion. This executor
  does not physically delete resources. Retained instances count toward
  the local admission limit.
- In the fixture, protect recovery archives under the separate installation
  directory. Restore archives to an alternate private database, deny the
  runtime role CONNECT, verify the migration marker and representative records,
  and replay applicable privacy directives before any reopening. A production
  backup policy requires separately approved off-host custody and restore
  retention. This phase allocates no extra cloud resource.
- Before rolling back Account, stop the executor and quiesce Account. Preserve
  a protected dump and leave all fixture routes gated. When host execution
  rows already exist, use a reviewed forward correction or restore a protected
  predecessor backup into a private rehearsal. Reconcile installations and
  billing evidence before reopening. Do not run an older schema entrypoint
  against execution state it cannot represent.

The local fixture is the only enabled execution mode. Public DNS, shared proxy
configuration, live payments, real email, persistent Production credentials,
actual deletion and promotion all require separately approved work.
