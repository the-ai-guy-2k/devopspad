# env-validator

This tool checks your local laptop environment for common DevOps tools before you start a project.

## What it does

- Validates whether Python, Git, Docker, and the VS Code CLI are installed
- Runs the commands `python --version`, `git --version`, `docker --version`, and `code --version`
- Prints a clean terminal report with pass/fail status and version output
- Saves a Markdown report to `reports/environment_report.md`

## Why it exists

This script helps you confirm that your development environment is ready for DevOps work before you begin.

## How to run it

1. Open a terminal in the `env-validator` folder
2. Run:

```powershell
python env_validator.py
```

### Install-missing mode

You can run the validator and ask it to attempt installing missing tools (Git and Docker Desktop) using `winget`:

```powershell
python env_validator.py --install-missing
```

When using `--install-missing` the script will:

- Show which missing tools can be auto-installed (Git, Docker)
- Print the `winget` commands it will run
- Ask for confirmation: you must type `yes` to proceed
- Attempt the installs and log details to `reports/install_log.md`
- Re-run the validator and update `reports/environment_report.md`

Warnings:

- Install mode uses the Windows `winget` package manager. If `winget` is not available, installs will fail.
- Some installs may require administrator approval or manual steps; the script will not bypass system prompts.
- Docker Desktop may require a system restart or manual startup after installation.

## Tools checked

- Python
- Git
- Docker
- VS Code CLI

## Report location

The generated report is saved to:

- `reports/environment_report.md`
