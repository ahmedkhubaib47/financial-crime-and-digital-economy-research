# Cryptocurrency Scams — Methodology Notes

Research area: scam typologies in cryptocurrency markets (fraudulent
investment schemes, impersonation, fake platforms) and their
relationship to user trust, literacy and platform choice.

## Public-data implementation (real data)

`src/fincrime_research/ic3.py` transcribes FBI Internet Crime
Complaint Center (IC3) cryptocurrency-fraud aggregates for 2022–2025
directly from the primary report PDFs (2022/2023/2024/2025 annual
reports and the 2023 Cryptocurrency Fraud Report; URLs and access date
in `docs/public_data_sources.md`). Every figure carries source, URL,
access date and a precision flag in
`data/sample/ic3_crypto_aggregates.csv`.

Key measurement issues, handled explicitly rather than smoothed over:

- **Descriptor change.** 2022–2023 split crypto involvement across
  "Cryptocurrency" and "Cryptocurrency Wallet" descriptors; from 2024
  there is a single descriptor. The two early descriptors are summed
  (the 2023 sum reproduces the published 69,468 complaints exactly),
  and the 2023→2024 complaint jump is flagged as partly a
  reporting/classification artefact.
- **Reported, not incidence.** IC3 counts are victim-filed complaints
  with self-reported losses. They understate true fraud and move with
  reporting propensity and awareness campaigns as well as incidence.
- **Rounded totals.** Annual total losses are published rounded
  ("more than $10.2 billion" etc.), so crypto shares of total losses
  are labeled approximate; descriptor-level crypto figures are exact.

`src/fincrime_research/digital_adoption.py` adds World Bank
digital-adoption context for Pakistan (internet use, Findex account
ownership, mobile subscriptions, secure servers; India/Bangladesh
comparators). This is descriptive exposure context only — no causal
link between adoption and fraud is estimated, and US-reported IC3 data
are not merged with Pakistan aggregates into a fraud model.

## Recovery status

Original typology notes, case material and survey items specific to
crypto holding are still being recovered. The demonstration
questionnaire's `holds_crypto` item and trust-in-platforms scale item
are template items for exercising the survey toolkit on synthetic
data, not recovered originals, and synthetic results are never
presented as survey findings.
