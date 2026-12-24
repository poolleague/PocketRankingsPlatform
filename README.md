# Pocket Rankings Platform

Shared governance and architecture documentation for the Pocket Rankings
product family: `PoolLeagueWeb`, `PocketRankingsAccount`,
`PocketRankingsWeb`, `PocketRankingsTournament`, and
`PocketRankingsPlayerProfile`.

This repo is intentionally **docs-only**. It holds the rules and
conventions every product repo inherits — not shared runtime code. See
`PLATFORM_AGENTS.md` for the full set of shared rules.

Shared runtime code (session/token verification, audit logging, event
envelope) is deliberately deferred until a second product actually needs
it, so the interface is designed against real usage rather than a guess.
Until then, each product implements its own local version of that logic,
matching the pattern already established in `PoolLeagueWeb`.

The first versioned event contract is
[`TOURNAMENT_PLAYER_PROFILE_EVENT_V1.md`](TOURNAMENT_PLAYER_PROFILE_EVENT_V1.md).
It projects only Account-linked player-level Tournament results and does not
authorize database access, contact transfer, or Production activation.

See [PRODUCTION_READINESS_ROADMAP.md](PRODUCTION_READINESS_ROADMAP.md)
for the separately gated product launch sequence, hosting isolation,
public discovery, and deferred owner decisions.

## Status

Draft. `PLATFORM_AGENTS.md` is pending final owner review — see its
"Status" line and Section 10 (Open Items) before treating it as final.

## Local Tournament provisioning

The [fixture executor runbook](provisioning/README.md) describes how an approved Account purchase can provision an isolated Tournament, validate its backup and expose it through a dedicated loopback gateway. It introduces no paid dependency and uses fictional fixture configuration.
