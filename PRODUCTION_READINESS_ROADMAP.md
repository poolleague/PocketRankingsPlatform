# Pocket Rankings production-readiness roadmap

Reviewed 2026-12-22 (America/New_York). This is a development and launch
gate record for the separate products, with owner-approved hardening locally
validated, followed by approved Tournament Owner access, privacy delivery, Website public catalog, and least-privilege private remote Sandbox acceptance.
These development candidates do not authorize deployment, DNS changes, persistent
Production secrets, payments, real email, or a shared proxy modification.

## Current verified situation

- The shared droplet currently hosts the three existing League environments.
  A read-only snapshot showed two CPUs, approximately 4 GiB RAM with 2.4 GiB
  available, and 30 GiB available disk space. There are no separate Account,
  Tournament or Player Profile workloads running on it. This is a point
  measurement, not a capacity certification or permission to prune existing
  images and build cache.
- The parent and www website return HTTP 200 after redirects. The Account,
  Player/Profile and Tournament proposed subdomains did not return A/CNAME
  answers. Email MX, sending SPF/TXT, DMARC and Resend DKIM records exist;
  this is DNS evidence only, not a verified provider/delivery test.
- Every separate product retains its own checkout, immutable application
  image, isolated PostgreSQL database, private network, credentials and backups.
- The Account email/identity and Tournament player-registration changes,
  Profile identity handoff, and signed Tournament-to-Profile result projection
  have draft pull requests and local evidence. A public release is not
  inferred from an open pull request.
- Related League work remains outside this roadmap's implementation:
  [#19](https://github.com/poolleague/PoolLeagueWeb/issues/19) (cross-product
  rankings frontend), [#194](https://github.com/poolleague/PoolLeagueWeb/issues/194)
  (League security headers), and
  [#196](https://github.com/poolleague/PoolLeagueWeb/issues/196) (parent-domain
  trust surface). They remain open and are not completed by this work.

## Hardening candidates for review

| Product | Draft candidate | Release tests |
|---|---|---:|
| Account 0.7.0 | [PR #5](https://github.com/poolleague/PocketRankingsAccount/pull/5) | 36 passed |
| Player Profile 0.6.0 | [PR #4](https://github.com/poolleague/PocketRankingsPlayerProfile/pull/4) | 48 passed |
| Tournament 0.10.0 | [PR #4](https://github.com/poolleague/PocketRankingsTournament/pull/4) | 88 passed |

All three candidates passed isolated local Production-mode hosting checks.
Verified session continuity after app recreation, refusal of spoofed forwarding
and wrong hosts, separate database readiness during outages and recovery, and
restoration of protected fictional-data backups. The final private HTTPS
load delivered and applied 250 signed Tournament events in 125.8 seconds
with zero failures. Maximum observed Account readiness, Profile directory
and Tournament readiness response times were 65, 23 and 10 ms respectively.
Mobile Lighthouse scored 100 in all four categories for the five reviewed
public screens. The test containers, networks, volumes and temporary
credentials were removed after validation. These are local fixture results.
Remote Sandbox capacity, public routing and provider activation remain
separate launch gates. All three hardening pull requests are drafts stacked
on their respective preceding feature branches.


## Tournament Owner access candidates

| Product | Draft pull request | Release tests |
|---|---|---:|
| Account 0.8.0 | [PR #6](https://github.com/poolleague/PocketRankingsAccount/pull/6) | 48 passed |
| Tournament 0.11.0 | [PR #5](https://github.com/poolleague/PocketRankingsTournament/pull/5) | 100 passed |

Both candidates passed the local private Production-mode gate. Browser-bound
Organizer sign-in, concurrent replay refusal, exact Owner and installation,
current live decision, cancellation, revoked key/generation, outage denial,
local logout and session expiry all passed. A real verified Owner created a
private event and competition and opened registration; a separate free
player registered in an actual phone browser and was refused Organizer
reads and writes. The browser tested 1440x900, 390x844 and 844x390 with no
overflow or script errors, and the mobile menu worked from the keyboard.
Lighthouse reported 100 in every scored category on sign-in and authenticated
dashboard. A final fifty-request protected load completed with zero
failures, median 12.6 ms and maximum 38.5 ms. Mode-0600 database backups
restored with matching contents; fictional resources and temporary keys were
removed. The exact product handoffs record image identity and validation.

The approved phase is implemented and remains disabled until the private
gateway, registry and keys are provisioned under a separate validated
deployment. The following privacy delivery phase is now implemented and
locally validated. League targets remain pending.


## Privacy delivery candidates

| Product | Draft pull request | Release tests |
|---|---|---:|
| Account 0.9.0 | [PR #7](https://github.com/poolleague/PocketRankingsAccount/pull/7) | 55 passed |
| Player Profile 0.7.0 | [PR #5](https://github.com/poolleague/PocketRankingsPlayerProfile/pull/5) | 50 passed |
| Tournament 0.12.0 | [PR #6](https://github.com/poolleague/PocketRankingsTournament/pull/6) | 102 passed |

The isolated local Production-mode fixture used one Account, one Profile
and two independent Tournament installations. Verified actual irreversible opt-out,
concurrent first request, separate registration and Profile sign-in, anonymization
and aggregate deletion, revoked player sessions, future-result suppression,
signed wrong-purpose/installation/person and receipt refusal, outage/retry,
expired lease recovery, dead-letter at the eighth attempt and controlled
requeue. Replayed completed directives to restored pre-erasure Profile and
Tournament databases. Final protected backups matched all four inventories.
Newly discovered unconfigured installations remain pending and the private
aggregate status returns 503 for operator attention. League remains pending.

A 20-request/60-receipt local load completed in 40.4 seconds with zero failures.
Maximum observed readiness responses were Account 32.8 ms, Profile 28.3 ms,
and Tournament 25.4 and 19.8 ms. The authenticated consent/status pages passed
keyboard and desktop/mobile layout checks. Lighthouse Performance,
Accessibility and Best Practices were 100, SEO was 90 for an authenticated
page without meta description. Temporary fixture resources were removed.
These are local results; private server capacity and live routing remain
separate gates.

## Website and Tournament catalog candidates

| Product | Draft pull request | Release tests |
|---|---|---:|
| Account 0.10.0 | [PR #8](https://github.com/poolleague/PocketRankingsAccount/pull/8) | 70 passed |
| Website 0.1.0 | [PR #1](https://github.com/poolleague/PocketRankingsWeb/pull/1) | 15 passed |

An independent responsive Website now connects visitors to Account registration
and login, Player Profile, existing League discovery and an explicit Owner-managed
public Tournament directory. The fixed introductory $5.99 monthly offer and
optional coupon entry use a no-charge preview; Website holds no identity,
payment or entitlement state. Account protects listing eligibility and consent,
validates the exact installed HTTPS origin and exposes only slug, title and
public URL.

The four isolated Production-mode products passed actual Account migration
from 0.9.0, default-private installation preservation, Owner authorization,
eligibility/withdrawal, CSRF, audit, pagination, browser navigation, checkout
tampering, key-ring restart, Account outage and protected backup/restore.
All six public Website pages and listing management passed 1440x900, 390x844
and 844x390. Final mobile Lighthouse results for the home, catalog, pricing
and checkout reached 100 in all four standard categories. The 100-request
read load at concurrency eight had zero failures, 17ms median, 47ms p95 and
51ms maximum. Temporary fixture resources were removed. These are local
observations, and public routing, actual paid provisioning, live billing,
real email and remote capacity remain separate gates.

## Least-privilege and private Sandbox candidates

| Product | Draft pull request | Release tests |
|---|---|---:|
| Account 0.11.0 | [PR #9](https://github.com/poolleague/PocketRankingsAccount/pull/9) | 74 passed |
| Player Profile 0.8.0 | [PR #6](https://github.com/poolleague/PocketRankingsPlayerProfile/pull/6) | 54 passed |
| Tournament 0.13.0 | [PR #7](https://github.com/poolleague/PocketRankingsTournament/pull/7) | 106 passed |
| Website 0.1.0 | [PR #1](https://github.com/poolleague/PocketRankingsWeb/pull/1) | 15 passed |

The approved phase separates migration/bootstrap credentials from the normal
application runtime. Each isolated PostgreSQL installation has a non-superuser
migration owner, explicit runtime DML grants and a migration-owned version
marker. Runtime refuses elevated roles, schema ownership and extra database
CONNECT access. The one-shot services handle schema and grants before normal
hosting, and the corrected production manifest waits for private TCP rather
than socket-only PostgreSQL readiness. A flaky signature tampering test was
made deterministic without changing the production verifier.

The disposable local predecessor upgrade preserved existing fictional
Account, Profile and Tournament records. Fresh private remote stacks ran
on the existing droplet with independent ingress, databases and temporary
keys plus a separate loopback-only proxy. Actual Owner setup, Account and
Profile sign-in, phone registration, catalog listing, signed erasure and
two acknowledgements succeeded. Restricted runtime DDL, role and recovery
database access were denied. Three protected remote backups restored with
matching representative inventories. Account database outage correctly
degraded only dependent functionality and recovered after restart.

Resource certification used 160 MiB per app, 128 MiB per database and 80 MiB
for the proxy (1,104 MiB steady-state combined limit). Admission had 2,448 MiB
available, and minimum sampled headroom during rehearsal was 2,023 MiB.
At concurrency six the remote loopback directory read test completed 60/60,
median 291 ms, p95 1,397 ms, max 1,596 ms. The separate tunneled client
test completed 60/60, median 327 ms, p95 545 ms, max 1,279 ms. Initial cold
catalog and Organizer access failed closed and succeeded after warm-up.
Final public cold-start and capacity checks remain required with the actual
Production settings. These bounded observations are not an estimate of
maximum customer throughput.

Representative mobile Lighthouse scores were 100 in Performance,
Accessibility, Best Practices and SEO for Website directory, Account login,
Player Profile directory and Tournament home. The populated Website
catalog label-in-name issue was fixed and re-audited successfully. Actual
browser checks covered desktop and two mobile orientations.

All temporary local/remote stacks, volumes, keys, backup files, and dedicated
remote routes were removed. The shared host had 2,433 MiB available after
cleanup; all seven existing League containers were up. The private path and
listener were absent. Public routing, live provider activation, payment/
coupon/refund and automated provisioning remain independent launch decisions.
## Automated billing and provisioning-plan candidates

| Product | Draft pull request | Release tests |
|---|---|---:|
| Account 0.12.0 | [PR #10](https://github.com/poolleague/PocketRankingsAccount/pull/10) | 90 passed |
| Website 0.2.0 | [PR #2](https://github.com/poolleague/PocketRankingsWeb/pull/2) | 15 passed |

The authorized payment workflow uses a $5.99 USD monthly introductory plan, a test-mode Stripe-compatible provider and deterministic fixture, one-time first-invoice coupon reservation, verified provider snapshots, exact per-installation paid periods, customer cancellation and audited Admin full invoice refunds. Account owns protected billing records. The Website offers a fixed link to authenticated Account billing. The runtime remains restricted through registry functions and scoped grants. The durable worker validates unique custom subdomain names and isolated provisioning plans. Expired, cancelled and refunded installations enter a 61-day retention workflow and legal holds block deletion eligibility.

Local isolated Production-mode acceptance verified predecessor data preservation, restricted database roles, protected pre/post backup restores, idempotent migrations, concurrent coupon capacity and payment confirmation, independent subscription expiry, legacy entitlement compatibility, audit and retention, fail-closed DB outage and recovery. Desktop, mobile portrait and landscape workflows passed. Lighthouse checkout scored 100 in all four categories; private billing and Admin scored 100 Performance, Accessibility and Best Practices, with SEO 60 because they disallow indexing. The fictional bounded catalog load passed 60/60, median 10 ms, p95 25 ms, max 32 ms.

The next scoped development milestone is an actual isolated Tournament provisioning executor, with immutable candidate images, per-installation network/database/secrets, health and authenticated owner checks, bounded retries, rollback, backup and retention recovery. The current worker is dry-run only. Actual Stripe test-account acceptance, external delivery, exact changed-candidate remote certification, operational alerting, Production credentials, public DNS/routing and live activation require their applicable separate approvals. No League work is included in this milestone.

## Supported .NET 10 LTS runtime candidates

| Product | Draft pull request | Release tests |
|---|---|---:|
| Account 0.12.1 | [PR #11](https://github.com/poolleague/PocketRankingsAccount/pull/11) | 90 passed |
| Player Profile 0.8.1 | [PR #7](https://github.com/poolleague/PocketRankingsPlayerProfile/pull/7) | 54 passed |
| Tournament 0.13.1 | [PR #8](https://github.com/poolleague/PocketRankingsTournament/pull/8) | 106 passed |
| Website 0.2.1 | [PR #3](https://github.com/poolleague/PocketRankingsWeb/pull/3) | 15 passed |

All application and test projects, CI and independent Linux images target .NET 10 LTS. SDK 10.0.405 ran all 265 Release tests and the exact app images use ASP.NET Core and .NET 10.0.16. The existing dependency set is unchanged. The current .NET 10 LTS lifecycle ends November 14, 2028 ([Microsoft support policy](https://dotnet.microsoft.com/en-us/platform/support/policy/dotnet-core)). The official Linux images and SDK have no commercial runtime license fee. New paid dependencies, subscriptions or infrastructure require explicit owner approval.

The local private rehearsal started the .NET 8 predecessors with a fictional verified Account, paid test order, signed Player Profile handoff and Organizer-created private event. Protected 0600 pre/post backups restored into separate runtime-denied databases. The schema did not change, and release markers advanced through the existing migration entrypoint. Predecessor rollback and repeat forward migration preserved records, Account/Profile/Organizer authenticated cookies and Website antiforgery state. Fresh .NET 10 signed Profile and Organizer handoffs, simulated checkout/cancellation, spoofed-HTTPS denial, missing CSRF, private path refusal, and Account DB outage/recovery all passed.

Representative desktop/portrait/landscape browser workflows passed. Account login, Player Profile directory, Tournament directory and Website checkout each scored 100 across Performance, Accessibility, Best Practices and SEO in mobile Lighthouse. The bounded local catalog load at concurrency six passed 60/60, median 12.7 ms, p95 28.1 ms, max 29.6 ms. These are local fictional observations. All resources and temporary keys were removed after the rehearsal. The prior remote Sandbox certification applies to its earlier exact images; the new four-product .NET 10 candidate still requires remote certification and public activation approval before launch. League was outside the upgrade scope.

## Recommended launch sequence

| Step | Scope and acceptance |
|---|---|
| 1. Harden hosting | Account 0.7, Player Profile 0.6 and Tournament 0.10 use encrypted persistent, separately scoped session key rings, required stable cryptographic configuration, exact host and proxy trust, no published app/database ports, protected read-only secret files, non-root apps and database-aware readiness. No schema additions. Verify authenticated session recovery, spoofed-header/host refusal, DB outage, migration repeatability, protected backup/restore, bounded cross-product delivery and responsive/accessibility evidence. |
| 2. Organizer access | Account issues an installation-bound organizer-purpose proof only after verified identity, ready installation ownership/assignment and entitlement checks. Tournament uses existing local role/event/match assignments, a replay-safe local handoff and revocable organizer session. Establish the first Owner explicitly and keep the existing free-player registration purpose separate. Design live access validation so cancellation and revocation immediately deny privileged access; fail closed if Account is unavailable. Approve the detailed schema, UI, permission and testing phase before coding. |
| 3. Privacy completion | Account's queued privacy requests gain a signed delivery/acknowledgement worker, retry/dead-letter and operational alerting; Tournament and Profile prove anonymization/erasure, suppression and recovery replay. League remains a separate planned consumer. Claim completion only when every in-scope target acknowledges. |
| 4. Public front door | Website owns product discovery, Account signup, pricing/entitlement entry and customer-safe link routing to isolated products. Complete parent-domain trust and accessibility requirements; privacy/legal copy, brand and policy require owner review. |
| 5. Private Sandbox | Freeze exact commits and images after passing applicable local checks. Allocate only the authorized private workloads, prove host capacity without affecting League, use independent secret directories, protected backups, dedicated app-only proxy networks, isolated PostgreSQL, fictional email and no public DNS. Run exact candidate end-to-end and release gates. |
| 6. Activate | After passing Sandbox, approve exact production hostnames, immutable image, settings, keys, controlled rotation, provider sender/account and operational ownership. Route the public names without exposing internal integration routes or databases. Release production access only after post-deployment smoke and recovery evidence. |
| 7. Automated purchases | Separate paid-entitlement/Stripe webhook, coupon and refund workflows; automated provisioning and customer setup, bounded failure handling, 61-day retention and evidenced deletion. Payment/test-mode work and any live charge, cloud resource, secret or DNS activation follow the separately approved phase. |

The first useful public launch can be a controlled, no-real-charge beta,
subject to the documented entitlement policy and a separate owner decision.
Paid isolated Tournament installations and custom names require the
provisioning and billing workflow, not manual changes for every customer.

## Implemented first Tournament Owner access

The owner approved this phase. The implemented scope is the installation
Owner, with Tournament's existing delegated role/assignment model preserved
for the separately reviewed invitation/role-management phase.

- Account: add an owner-only organizer connection purpose distinct from
  free player registration. Resolve an exact, ready installation and its
  separate configured organizer callback from the registry. Require a
  current verified Account identity, exact installation ownership and a
  current Tournament entitlement. Do not grant organizer entitlement on
  free-player signup or assume one installation's purchase covers another.
  Issue a five-minute installation/audience/purpose-bound proof in a form body.
- Account: add an additive organizer callback field and per-installation
  public-key registry with validity/revocation. Implement a private
  read-only organizer-access endpoint verifying a short-lived, body-bound
  installation-specific RSA request proof. Each privileged access check
  confirms ready installation, ownership and unexpired entitlement against
  Account; no stale entitlement cache or public entitlement endpoint.
  Tournament keeps the private check-signing key separate from result
  projection keys. Public Profile/Tournament reads and existing player
  sessions do not require an organizer access check.
- Tournament: create an additive migration for hashed short-lived
  one-time organizer connection state and revocable product-local organizer
  sessions, using existing local-account/link/role and consumed-handoff
  contracts. On successful proof, atomically establish or reuse only the
  matching first Owner and record an audit. A conflicting Owner identity
  fails closed; ownership transfer is separate. Revalidate the local
  account/role/session and Account decision on privileged organizer
  access. Account outage/cancellation/revocation denies organizer access.
  Free-player sessions never gain organizer roles or query the access endpoint.
- UI: show an Organizer sign-in link and local sign-out; preserve existing
  Owner operations, player registration and role policy boundaries. Display
  clear neutral unavailable/expired-entitlement guidance without exposing
  account state or accepting client-supplied callbacks. Add Help, access
  navigation and current release/version documents.
- Migration/recovery: additive idempotent Account and Tournament changes
  with schema inventories, local protected restore and forward-recovery
  review. Keep session/proof/key material isolated, preserve existing
  competition data and do not delete a live session/key ledger as rollback.
- Validation: exact installation/owner/entitlement, wrong purpose/audience,
  source key/tamper/expiry, concurrent replay, CSRF, duplicate first-Owner,
  player-to-organizer denial, cancellation/revocation and Account outage,
  role and event/match permission negatives. Test private TLS,
  app recreation and session expiry, mobile/desktop organizer workflows,
  accessibility and Lighthouse, bounded organizer-access performance/load,
  schema/backup/restore and candidate CI. Fixtures only; no real provider,
  DNS, Production secret generation or host changes in this phase without
  separate approvals.

Implemented development versions: Account 0.8.0 and Tournament 0.11.0.
The review branches and local validation evidence are linked above.
Delegated access and private activation remain separate launch gates.

## Routing, cost and migration plan

Recommended proposed public names for owner review:

- `pocketrankings.com`: independent Website public front door.
- `account.pocketrankings.com`: shared Account signup/login.
- `player.pocketrankings.com`: shared Player Profile directory and sign-in.
- `tournament.pocketrankings.com`: tournament discovery and entry.
- `<reserved-slug>.tournament.pocketrankings.com`: isolated Tournament
  installation selected only from the approved ready installation registry.

Do not configure a wildcard route to an arbitrary container based on
unsanitized browser host text. Slug uniqueness and ownership are durable;
the registry and validated provisioning executor determine the exact
installation route. A paid custom name is just a reserved installation slug,
never a separate customer source branch, build or database credential reuse.

The present shared proxy owns ports 80/443 and is operated with League.
Coordinating a new routed application network and hostname requires an
approved proxy change through the owner/League agent. Do not edit or reload
that proxy from a separate product task. Each proxy-to-app connection uses its
own dedicated network and one trusted address; cross-product backend calls
use an explicitly approved private gateway. Both database networks remain
internal and inaccessible from the gateway. Do not publish an internal event
or privacy endpoint through the public host.

Cloudflare's standard Universal SSL on a full DNS zone covers the apex and
first-level names. The desired nested Tournament wildcard requires a
separate certificate strategy. A DNS-only nested wildcard with a
Let's Encrypt DNS-01 certificate is a possible no-new-subscription design,
but it changes the edge security model because traffic reaches the origin.
An expanded proxied edge-certificate plan may have a provider cost.
Confirm the actual Cloudflare zone and selected certificate strategy with
the owner before changing DNS or creating any provider credential. Do not
assume the first-level wildcard covers nested names.

References: [Cloudflare Universal SSL limitations](https://developers.cloudflare.com/ssl/edge-certificates/universal-ssl/limitations/),
[Let's Encrypt DNS-01 challenge](https://letsencrypt.org/docs/challenge-types/),
[Caddy wildcard HTTPS](https://caddyserver.com/docs/automatic-https#wildcard-certificates).

Initially use the current droplet only after a separately approved capacity
review. Confirm resource peak headroom during League's representative activity
and run the new product workload in a private bounded validation rather than
assuming an idle snapshot represents a play night. Record disk/backup growth,
memory and CPU contention, latency and restart behavior before public access.
If growth requires additional capacity, move the individual immutable
product stack, database, backups, secret inventory and approved ingress
destination as a unit; keep Account and Profile IDs and product contracts
stable. Never move League as a collateral step or automatically expand a paid
droplet.

## Owner decisions still needed for live launch

- Exact public/Sandbox hostnames and proxy coordination method.
- Security and secret custody owners, stable signing key/certificate
  management and rotation, operational alert recipient, access review,
  incident response and recovery targets.
- Provision the already validated separate PostgreSQL migration/runtime
  roles and protected recovery procedure under the exact approved public
  installation and its Production credentials.
- Real email provider credentials, verified sender/return path, delivery and
  suppression testing, receiving workflow and approved contact/privacy policy.
- Private Organizer activation, privacy delivery activation and League acknowledgement,
  account recovery abuse controls and final public security/header review.
- Terms, privacy and retention/legal-hold policy, moderation, support and
  payment/refund/coupon handling. Tags and public releases follow separate
  approval.

Use the individual product `docs/PRODUCTION_HOSTING.md`,
`docs/TESTING.md` and `docs/CURRENT_RELEASE_HANDOFF.md` for exact
candidate evidence, resource ownership, key file settings and recovery
instructions. The roadmap records the outstanding work rather than
certifying any incomplete control.

## Isolated Tournament executor candidate

Account 0.13.0 and the separate fixture executor deliver automated installation setup on a local Docker host. Account leases only currently paid exact installations. The executor creates unique PostgreSQL roles and volumes, network, protected keys, backups and a gated loopback route, using the immutable Tournament 0.13.1 image. The shared League proxy, public DNS and provider accounts are outside this scope. The executor introduces no paid dependency or automatic cloud allocation.

The local rehearsal preserved predecessor dry-run order state and recovered protected pre/post Account archives. Two independently authenticated Tournament Owners provisioned isolated installations and the first Owner created a private event. The 101 Account Release tests and four executor contract tests passed. The local job tests denied unsigned, altered, replayed, expired and out-of-order requests, permitted one concurrent claim, enforced capacity and five-attempt retry limits, and proved a verified Administrator can recover exhausted work. Catalog listing required Owner opt-in. A cancellation race invalidated its lease; canceling a ready subscription immediately denied the public route and removed the catalog entry, then stopped its application. A protected retained archive restored the original event. Legal holds prevented deletion eligibility, and later eligibility preserved all resources.

The final private gateway correctly returned 503 during Account database outage and recovered on restart. Representative desktop, portrait and landscape browser and keyboard checks passed. Mobile Lighthouse Performance, Accessibility and Best Practices scored 100 on billing and the Tournament directory. SEO scored 60 for the private noindex billing page and 100 for the directory. Final local gated reads completed 60/60 at concurrency six with 8.2 ms median, 18.9 ms p95 and 26.5 ms maximum.

The executor remains fixture-only. Exact remote Sandbox verification with the Linux host permissions and capacity envelope, live provider testing, off-host backup policy, public routing and Production promotion still require separate approval. See the provisioning runbook for admission, failure handling and recovery.
