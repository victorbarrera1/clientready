# Contributing to clientready

Thanks for helping. clientready is meant for people who are new to selling automation work, so changes should keep it simple to install and easy to read.

## Set up

```bash
git clone https://github.com/victorbarrera1/clientready
cd clientready
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e .
python -m unittest discover -s tests -t .
```

There are no runtime dependencies, and we'd like to keep it that way. Tests use only the standard library and never call the internet: use a local `http.server` or the `command` runner, like the existing tests.

## Branches

- `main` holds released versions only.
- `develop` is where work lands.
- Create `feature/<short-name>` from `develop` and open the pull request against `develop`.
- Releases go through `release/x.y.z` into `main` with a tag, then back into `develop`.

## Commits

One topic per commit, written as `type(scope): description` (`feat`, `fix`, `docs`, `test`, `chore`, `refactor`). If the message needs "and" to describe two things, make two commits. The maintainer writes commit messages in Spanish; English is welcome too.

## What makes a good pull request

- A test that fails without your change.
- Client-facing text added to `clientready/i18n.py` in both English and Spanish.
- Nothing that sends workflow settings, pinned data or credentials anywhere. The AI summary only gets step names and the outcome; keep it that way.
- A line in `CHANGELOG.md` under "Unreleased".

## Reporting a security problem

If you find a way clientready could leak a secret from a workflow export, please open a private security advisory on GitHub instead of a public issue.
