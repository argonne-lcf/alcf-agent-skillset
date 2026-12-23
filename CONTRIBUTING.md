# Contributing to ALCF Agent Skills

Thank you for contributing to the ALCF agent skills library. This guide defines
the contract enforced by `scripts/build_registry.py` and the repository tests.

## Quick Start

1. Copy `SKILL_TEMPLATE.md` to the appropriate category directory.
2. Fill in every required frontmatter field and body section.
3. Use placeholders for accounts, usernames, project paths, and other
   user-specific values.
4. Run the tests, rebuild the registry, and verify freshness:

   ```bash
   python -m unittest discover -s tests -v
   python scripts/build_registry.py
   python scripts/build_registry.py --check
   ```

5. Review the generated diff and open a pull request.

Python 3.10 or newer is required. The builder and tests use only the standard
library.

## Frontmatter Requirements

Every skill file must begin with a YAML frontmatter block enclosed in `---`
delimiters. All fields below are required unless marked optional.

| Field | Type | Requirement |
|-------|------|-------------|
| `title` | string | Concise and unique across the repository, compared case-insensitively. |
| `category` | string | Exactly one of the nine values below. |
| `systems` | list | One or more valid system identifiers below. |
| `tags` | list | Lowercase, hyphenated keywords for agent filtering. |
| `description` | string | One or two sentences answering "should I load this skill now?" |
| `last_verified` | string | `YYYY-MM` or `YYYY-MM-DD`; cannot be malformed or in the future. |
| `alcf_docs_url` | string | Optional link to canonical ALCF documentation. |

### Valid `category` values

- `agents` — behavioral rules and conventions for AI agents on ALCF systems
- `ai-tools` — AI-related tooling, APIs, and inference infrastructure
- `containers` — container building, conversion, and execution
- `iri` — Integrated Research Infrastructure services and APIs
- `jobs` — PBS job submission, scheduling, monitoring, and templates
- `networking` — SSH access, tunneling, and proxy configuration
- `software` — modules, frameworks, compilers, and package installation
- `storage` — filesystems, data transfer, and storage best practices
- `systems` — hardware overviews, architecture, and system-specific configuration

### Valid `systems` values

- `aurora` — Intel GPU supercomputer
- `polaris` — NVIDIA A100 GPU supercomputer
- `crux` — AMD EPYC CPU-only HPE Cray EX system
- `all` — use only when the guidance genuinely applies to every ALCF system

## Tag Conventions

- Use lowercase, hyphenated terms such as `pbs-job`, `ssh-tunnel`, or `pytorch`.
- Prefer existing tags over creating new ones. Check `skills.yaml` for the
  current vocabulary before introducing a tag.
- Use specific technology and concept tags. `category` is already a separate
  registry field, so repeating it as a tag is optional.
- Tags drive agent filtering; choose terms an agent can use to decide whether to
  load the skill.

## Required Body Structure

Every skill must contain these exact level-two headings, in this order:

1. `## Purpose`
2. `## Prerequisites`
3. `## Key Facts`
4. `## Examples`
5. `## Common Pitfalls`
6. `## See Also`

Additional sections and level-three subsections are allowed. Use concrete,
runnable examples where possible and specify code-block languages. Label
templates and documentation-derived or unverified procedures explicitly; do not
invent expected output or performance results.

Relative Markdown links and inline-code references ending in `.md` must resolve
to a file inside the repository. Repo-root-relative inline-code paths are
accepted. External URL reachability and live ALCF command behavior are not
verified by the offline test suite. Fenced code blocks are excluded from
required-section and relative-link validation so examples cannot satisfy or
break those checks.

## Accuracy Standard

- `last_verified` records when you last confirmed the content on an actual ALCF
  system. Reviewing documentation alone does not advance this date.
- The builder warns when `last_verified` is more than 180 days old. Use
  `--warn-stale-days N` to change the threshold.
- Generated files do not embed a stale boolean or wall-clock timestamp. Agents
  must compare `last_verified` with the current date and re-verify old guidance.
- If a detail is uncertain, label it explicitly in the skill rather than
  presenting it as verified fact.
- Live scheduler state and current facility documentation override snapshots in
  a skill.

## Fail-Closed Validation

The builder exits nonzero before writing either generated file when it finds:

- missing required fields or sections;
- an invalid category, system, or tag;
- scalar values where `systems` or `tags` require lists;
- duplicate titles;
- broken or escaping relative skill links;
- malformed or future `last_verified` dates.

`--check` performs the same validation and compares `skills.yaml` and `INDEX.md`
with the deterministic generated content without writing files. CI runs both the
unit tests and this check.

## Pre-commit Hook Installation

Use Git's worktree-aware path resolution so installation also works from a
linked worktree:

```bash
hook=$(git rev-parse --git-path hooks/pre-commit)
mkdir -p "$(dirname "$hook")"
cp .github/hooks/pre-commit "$hook"
chmod +x "$hook"
```

The hook runs the unit tests, rebuilds the registry, and stages `skills.yaml`
and `INDEX.md`. A test or validation failure stops the commit.

## PR Checklist

- [ ] Required frontmatter and all six body sections are complete.
- [ ] `python -m unittest discover -s tests -v` passes.
- [ ] `python scripts/build_registry.py` regenerated both output files.
- [ ] `python scripts/build_registry.py --check` passes.
- [ ] Relative skill links resolve and external claims have canonical sources.
- [ ] Examples use placeholders rather than private paths or shared accounts.
- [ ] Live-tested claims identify the system and date; unverified procedures are
      labeled as such.
- [ ] No credentials, tokens, or fabricated expected outputs were added.
- [ ] New stale warnings are explained or resolved by real re-verification.
