# ALCF Agent Skills

A structured, machine-readable library of contextual knowledge documents for AI
agents operating on Argonne Leadership Computing Facility (ALCF) systems. The
current collection covers Aurora, Polaris, Crux, and cross-system services.
Agents can discover and load only the skills relevant to their current task
instead of pulling the entire library into context.

---

## What Is a Skill?

A skill is a Markdown file with YAML frontmatter containing structured metadata
(title, category, systems, tags, description, and last verification date) and a
standardized body (Purpose, Prerequisites, Key Facts, Examples, Common Pitfalls,
See Also). Skills cover job execution, containers, data transfer, system
architecture, authentication, and AI tooling on ALCF systems.

## Requirements

- Git to clone the repository.
- Python 3.10 or newer for the registry tools. The registry builder and tests use
  only the Python standard library.

## For Agents

Clone or download a specific revision, record its commit SHA for reproducibility,
and load skills from that local checkout:

```bash
git clone https://github.com/argonne-lcf/alcf-agent-skillset.git
cd alcf-agent-skillset
git rev-parse HEAD
python scripts/build_registry.py --check
```

Then:

1. Load `skills.yaml` from the repository root.
2. Filter skills by `systems` (for example, `aurora`, `polaris`, or `crux`)
   and/or `tags` to find skills relevant to the current task.
3. Fetch the full content of matching skill files using each entry's `path`.
4. Treat the guidance as operational context, not proof of current system state.
   Check `last_verified`, canonical ALCF documentation, and live scheduler state
   before submitting work or changing files.

The registry includes agent-oriented descriptions so you can decide whether to
load a skill before reading the full file.

## For Humans

Browse `INDEX.md` on GitHub for a categorized index of all available skills.
Each skill title links directly to its source file.

## How to Contribute

1. Copy `SKILL_TEMPLATE.md` to the appropriate category directory.
2. Fill in all frontmatter fields and required body sections. See
   `CONTRIBUTING.md` for the enforced contract.
3. Replace example accounts and paths with placeholders; never assume access to
   another user's files or a shared internal allocation.
4. Run the tests and rebuild the generated files:

   ```bash
   python -m unittest discover -s tests -v
   python scripts/build_registry.py
   python scripts/build_registry.py --check
   ```

5. Verify your skill appears correctly in `skills.yaml` and `INDEX.md`, then open
   a pull request.

## Pre-commit Hook

Install the hook using Git's worktree-aware path resolution:

```bash
hook=$(git rev-parse --git-path hooks/pre-commit)
mkdir -p "$(dirname "$hook")"
cp .github/hooks/pre-commit "$hook"
chmod +x "$hook"
```

The hook runs the unit tests, rebuilds the registry, and stages `skills.yaml`
and `INDEX.md`. Validation failures stop the commit.

## Validation and Staleness

`python scripts/build_registry.py --check` validates every skill and compares the
generated files without writing them. Invalid metadata, duplicate titles,
missing required sections, broken relative skill links, and malformed or future
verification dates fail closed before any partial registry is written.

Generated files are deterministic: they contain no wall-clock build timestamp or
embedded stale boolean. This prevents date-only CI failures and avoids presenting
a stale flag as current when the registry itself is old.

Each skill's `last_verified` field records when its content was last confirmed on
an actual ALCF system. A documentation review alone does not advance that date.
The builder warns when the date is more than 180 days old; agents should compare
`last_verified` with the current date and re-verify old guidance before relying
on it. Use `--warn-stale-days N` to change the warning threshold.

## Repository Layout

```
alcf-agent-skillset/
  README.md               -- this file
  CONTRIBUTING.md         -- enforced contribution and validation contract
  SKILL_TEMPLATE.md       -- copy-and-fill template for new skills
  INDEX.md                -- generated human-readable index (do not edit)
  skills.yaml             -- generated machine-readable registry (do not edit)
  DESIGN_PLAN.md          -- historical initial design (not the current contract)
  scripts/
    build_registry.py     -- validator and deterministic registry builder
  tests/                  -- standard-library unit and repository contract tests
  agents/                 -- agent behavioral rules and conventions
  ai-tools/               -- AI tooling and inference skills
  containers/             -- container build and run skills
  globus/                 -- Globus Compute and data-transfer skills
  iri/                    -- Integrated Research Infrastructure skills
  jobs/                   -- Basic PBS query and submission skills
  remote-bash/            -- Globus Compute bash wrapper and its skill
  software/               -- modules, frameworks, and authentication skills
  systems/                -- Aurora, Polaris, and Crux system guidance
  .github/
    workflows/            -- CI for tests, validation, and registry freshness
    hooks/                -- worktree-aware local pre-commit hook source
```

A skill's `category` metadata controls index grouping; it does not have to match
its physical parent directory.
