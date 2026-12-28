# Changelog

## 3.1.0 — unreleased candidate

- Show the actual 24/36-hour RSS collection window and label older AI stories by URL. Distinguish empty industry feeds, failed feeds and filtered items.
- Compare business metrics only when recorded goal and attribution definitions agree. Historical records without definitions retain totals and Direct metrics but omit business percentage changes. Supply confirmed ATTRIBUTION_MODEL and ATTRIBUTION_WINDOW in the project configuration for new source days.
- Treat explicit unknown attribution definitions as missing in both the Direct engine and the management report.
- Label raw industry RSS output as an unverified draft, including fallback after failed model processing.
- Report absolute monthly changes alongside relative Wordstat trends.
- Refine email privacy, contact restrictions, content, SEO and analysis instructions. Keep vendor payloads pinned.

### Included fixes from the 3.0.2 release candidate

- Require valid publication timestamps for AI digest RSS entries, excluding undated, future and stale items while retaining later valid entries after a malformed date.
- Record the actual RSS collection count before an early exit.
- Serialize prepared digest entries with their publication timestamp string, excluding the internal datetime used for scoring.

## 3.0.0 — 2026-11-16

- Strengthen email URL personal-data checks, draft-state handling, Direct analytics and research evidence validation.
- Harden SEO demand data and HTML reports, the SEO auditor robots handling, article URL checks, news digest HTML and cover exports.
- Update the Telegram content rubric and review adaptations of the optional Autopilot and Turnstile skills.
- Compatibility: SEO demand output and SEO auditor behavior changed. Previously prepared AI news digest bundles must be prepared again before delivery.
- Offline and scoped OpenBot checks do not establish native platform execution or live integration behavior.

## 2.0.7 — 2026-10-12

- AI digest preparation no longer sends Telegram messages or starts background subscription processes. Delivery uses a separate command with explicit recipients, confirmation, quality checks and per-recipient receipts.
- External OpenAI processing is opt-in; the industry digest keeps business profiles outside skill packages and preserves an unverified fallback without LLM.
- Digest skill versions: 3.0.1. Other skills and vendor packages are unchanged.


## 2.0.5

- Rename the plugin display name to Marketing Skill Cheremisina in manifests and installation guides. Skill contents are unchanged.

## 2.0.4

- Brand the marketing plugin as Marketing Skill Черемисина and expand its bilingual overview.
- Add English and Russian instructions for installing 34 marketing skills with one plugin ZIP in Claude and ChatGPT.
- Skill instructions and individual skill archives are unchanged.

## 2.0.2 — public documentation cleanup, 2026-10-07

- Keep installation instructions, platform requirements, attribution, licenses and reusable quality guidance in public documentation.
- Exclude internal maintenance reports, account-specific installation details and promotion planning from public files and new bundles.
- Add public-content checks that reject internal report paths and account-installation metadata in source files and release archives.
- Preserve all 48 individual skill packages byte-for-byte relative to 2.0.1.

## 2.0.1 — cloud adapter compatibility, 2026-10-07

- Remove the unsupported `policy.products` field from CHE_research-loop's adapter.
- Preserve its methodology and all other individual skill packages.

## 2.0.0 — universal CHE library, 2026-10-07

- Provide 34 authored workflows and 14 licensed engineering workflows.
- Add portable che- IDs, CHE_ display names and a migration map.
- Add seven universal workflows for skill optimization, source discovery, brand presence, competitive monitoring and email marketing.
- Keep business profiles and credentials as user-supplied inputs; preserve methodologist attribution and original source licenses.
- Combine article/news cover production and provide configurable PNG/WebP export.
- Improve email aggregate calculations and source-verification guidance.
- Add optional MCP Panel setup guidance when a required connection is missing.

## 1.0.2 — discovery metadata, 2026-10-06

- Serialize Research Loop's description as a quoted YAML line with unchanged parsed text and resources.
- Synchronize plugin package versions and add a discovery-format regression check.

## 1.0.1 — plugin packaging, 2026-10-06

- Shorten plugin subtitles to meet the provider's length limit.
- Preserve individual skill contents.

## 1.0.0 — initial library, 2026-10-06

- Provide 27 original marketing workflows and 14 license-permitted third-party packages.
- Add YAML validation, deterministic archives, manifests, checksums and a verified installer with rollback.

Runtime availability depends on the selected platform and connections. Package validation does not establish full native execution.
