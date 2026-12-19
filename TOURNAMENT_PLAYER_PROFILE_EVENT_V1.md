# Tournament To Player Profile Result Event — Version 1

Approved implementation scope: 2026-12-18

## Boundary

Tournament remains the authority for brackets, matches, and placements. Player
Profile receives a bounded player-level projection and never reads a Tournament
database. Delivery failure never blocks Tournament scoring, completion, public
brackets, or retained history.

Only an Account-linked Tournament participant is eligible for this event. A
walk-in without a verified Account-owned `PersonId` produces no event. Names,
email addresses, contacts, credentials, payouts, brackets, and score sheets do
not cross this boundary.

## Envelope

`player.result.upsert` schema version `1` uses this JSON shape:

```json
{
  "eventId": "uuid",
  "eventType": "player.result.upsert",
  "schemaVersion": 1,
  "sourceProduct": "tournament",
  "tenantKey": "installation-key",
  "sourceEntityId": "participant-public-uuid",
  "personId": "account-person-uuid",
  "occurredAt": "RFC-3339 timestamp",
  "payload": {
    "sourceEventId": "competition-public-uuid",
    "sourceRevision": 1,
    "sourceLabel": "bounded installation display name",
    "eventName": "bounded competition display name",
    "discipline": "bounded Tournament discipline token",
    "playedOn": "YYYY-MM-DD",
    "placement": 1,
    "fieldSize": 16,
    "matchesWon": 5,
    "matchesLost": 0
  }
}
```

For a team entrant, each Account-linked member receives the entrant-level
placement and match totals. The event contains no assertion that an unlinked
name belongs to an Account person.

Elimination formats assign tied placements to entrants eliminated during the
same bracket round. Round-robin placement follows the Tournament standings.

## Authentication

Each installation owns an RSA signing key. Player Profile stores only the
installation's public keys and accepts an active key or a time-bounded overlap
key during rotation. The private key remains in the isolated Tournament secret
configuration.

Every request carries a compact RS256 proof with:

- key ID `kid`;
- issuer `pocketrankings-tournament`;
- audience `player-profile-events`;
- purpose `player_result_projection`;
- exact installation key;
- event ID;
- SHA-256 hash of the exact request body;
- unique attempt ID; and
- issued/expiry times no more than five minutes apart.

The proof is sent in the `Authorization: PR-Event <token>` header. Proofs,
signatures, private keys, and event bodies are never logged. Player Profile
validates the source registry, signature, purpose, tenant, event ID, body hash,
and time window before accepting or applying the event.

## Idempotency And Processing

The immutable event ID is the receiver idempotency key. A successful retry
returns the prior accepted result without adding another inbox or result row.
Tournament creates its outbox record in the same transaction that completes
the competition, then delivers asynchronously with bounded exponential retry.
Normal delivery requires no owner action; exhausted retries enter an
owner-visible `needs_attention` state and may be requeued with an audited
reason after the configuration or outage is corrected.

Player Profile requires an exact `PersonId` and checks any existing
`(sourceProduct, tenantKey, sourceEntityId)` link for agreement. When a matching profile
exists, an exact `PersonId` event may create or promote that source link to
verified and upsert the result by source identity and revision. If the person
has not signed in to Player Profile, the event remains `staged_unmatched`; the
first later verified Account sign-in reprocesses it automatically. Conflicting
links and unsupported or malformed events fail closed.

## Privacy And Availability

Tournament stores its `PersonId` only in the existing integration link. Its
outbox references that link and does not duplicate the identifier. Removing
the link removes pending deliveries. Player Profile erasure deletes results
and links, clears inbox identity and payload, and retains only the approved
keyed suppression and non-identifying receipt. A suppressed `PersonId` can
never be recreated by a later event.

Both sender and receiver are disabled by default. Key creation, secret
storage, public-key registration, routing, DNS, and Production activation are
separate owner-gated operations.
