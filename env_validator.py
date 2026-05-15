import os
import subprocess
import argparse
from datetime import datetime

REPORT_PATH = os.path.join('reports', 'environment_report.md')
INSTALL_LOG_PATH = os.path.join('reports', 'install_log.md')


def run_command(command):
    """Run a command and return its exit status and output."""
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            shell=False,
            timeout=300,
        )
        output = result.stdout.strip() or result.stderr.strip()
        return result.returncode == 0, output
    except FileNotFoundError:
        return False, ''
    except subprocess.SubprocessError as exc:
        return False, str(exc)


def check_tool(name, command):
    """Check whether a tool is installed and gather its version output."""
    success, output = run_command(command)
    if success and output:
        status = 'PASS'
        message = f'Found {name}.'
    elif success:
        status = 'PASS'
        message = f'{name} is installed but returned no version output.'
    else:
        status = 'FAIL'
        message = f'{name} is not installed or not available in PATH.'

    if not output:
        output = 'No version output detected.'

    recommended_action = ''
    if status == 'FAIL':
        if name == 'Python':
            recommended_action = 'Install Python from https://www.python.org/downloads/ and ensure it is on PATH.'
        elif name == 'Git':
            recommended_action = 'Install Git from https://git-scm.com/downloads and restart your terminal.'
        elif name == 'Docker':
            recommended_action = 'Install Docker Desktop from https://www.docker.com/get-started or use Docker Engine if available.'
        elif name == 'VS Code CLI':
            recommended_action = 'Install Visual Studio Code and enable the code command from the Command Palette.'
        else:
            recommended_action = 'Install the missing tool and make sure it is available from the command line.'

    return {
        'tool': name,
        'status': status,
        'output': output,
        'message': message,
        'recommended_action': recommended_action,
    }


def generate_markdown_report(results):
    """Create Markdown report content from validation results."""
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    lines = [
        '# DevOps Environment Validation Report',
        '',
        f'*Generated:* {timestamp}',
        '',
        '| Tool | Result | Version Output | Recommended Action |',
        '| --- | --- | --- | --- |',
    ]

    for result in results:
        escaped_output = result['output'].replace('|', '\\|').replace('\n', ' ')
        escaped_action = result['recommended_action'].replace('|', '\\|').replace('\n', ' ')
        lines.append(
            f"| {result['tool']} | {result['status']} | {escaped_output} | {escaped_action} |"
        )

    return '\n'.join(lines)


def print_terminal_report(results):
    """Print a clean report to the terminal."""
    print('\nDevOps Environment Validation Report')
    print('-----------------------------------')
    for result in results:
        print(f"{result['tool']}: {result['status']}")
        print(f"  Version: {result['output']}")
        print(f"  Message: {result['message']}")
        if result['status'] == 'FAIL':
            print(f"  Recommended action: {result['recommended_action']}")
        print('')


def get_install_plan(results):
    """Return a list of install commands for missing tools.

    The function inspects validator results and returns a list of
    dicts with `tool` and `command` (as a list) for tools we can
    automatically install (currently Git and Docker Desktop).
    """
    plan = []
    for r in results:
        if r['status'] != 'FAIL':
            continue
        if r['tool'] == 'Git':
            plan.append({
                'tool': 'Git',
                'command': ['winget', 'install', '--id', 'Git.Git', '-e'],
            })
        elif r['tool'] == 'Docker':
            plan.append({
                'tool': 'Docker',
                'command': ['winget', 'install', '--id', 'Docker.DockerDesktop', '-e'],
            })
    return plan


def install_missing_tools(install_plan):
    """Run approved install commands and record results to `install_log.md`.

    Returns a list with per-tool results including success and output.
    """
    os.makedirs(os.path.dirname(INSTALL_LOG_PATH), exist_ok=True)
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    entries = []
    for item in install_plan:
        tool = item['tool']
        cmd = item['command']
        try:
            success, output = run_command(cmd)
        except Exception as exc:
            success = False
            output = str(exc)
        entries.append({'tool': tool, 'command': ' '.join(cmd), 'success': success, 'output': output})

    # Append a markdown log entry
    with open(INSTALL_LOG_PATH, 'a', encoding='utf-8') as logf:
        logf.write(f"## Install attempt: {timestamp}\n\n")
        if not entries:
            logf.write('No installable tools attempted.\n\n')
        else:
            logf.write('Tools attempted:\n\n')
            for e in entries:
                status = 'SUCCESS' if e['success'] else 'FAILURE'
                logf.write(f"- **{e['tool']}**: {status}\n")
                logf.write(f"  - Command: {e['command']}\n")
                logf.write('  - Output:\n\n')
                logf.write('```\n')
                logf.write(e['output'] + '\n')
                logf.write('```\n\n')
        logf.write('\n')

    return entries


def run_validation(tools):
    """Run checks for the provided tools, print and save report, and return results."""
    results = [check_tool(tool['name'], tool['command']) for tool in tools]
    print_terminal_report(results)
    report_text = generate_markdown_report(results)
    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    with open(REPORT_PATH, 'w', encoding='utf-8') as report_file:
        report_file.write(report_text)
    print(f'Report saved to {REPORT_PATH}')
    return results


def main():
    parser = argparse.ArgumentParser(description='Validate local DevOps workstation tools')
    parser.add_argument('--install-missing', action='store_true', help='Attempt to install missing recommended tools using winget (requires user confirmation)')
    args = parser.parse_args()

    tools = [
        {'name': 'Python', 'command': ['python', '--version']},
        {'name': 'Git', 'command': ['git', '--version']},
        {'name': 'Docker', 'command': ['docker', '--version']},
        {'name': 'VS Code CLI', 'command': ['code', '--version']},
    ]

    # Initial validation
    print('Running initial environment scan...')
    results = run_validation(tools)

    install_attempted = False
    if args.install_missing:
        plan = get_install_plan(results)
        if not plan:
            print('No missing tools detected that can be auto-installed (Git, Docker).')
        else:
            print('\nThe following tools are missing and can be installed:\n')
            for p in plan:
                print(f"- {p['tool']}")

            print('\nInstall commands:\n')
            for p in plan:
                print(f"- {' '.join(p['command'])}")

            confirm = input('\nProceed with installation? Type yes to continue: ').strip()
            if confirm.lower() == 'yes':
                print('\nStarting installation attempts...')
                install_results = install_missing_tools(plan)
                install_attempted = True
                # Show brief install results
                for ir in install_results:
                    status = 'SUCCESS' if ir['success'] else 'FAILURE'
                    print(f"{ir['tool']}: {status}")
            else:
                print('Installation cancelled by user. No changes made.')

    # Re-run validation after any install attempts or if install was skipped
    if install_attempted:
        print('\nRe-checking environment after installation attempts...')
        final_results = run_validation(tools)
    else:
        final_results = results

    # Final summary
    all_pass = all(r['status'] == 'PASS' for r in final_results)
    missing = [r['tool'] for r in final_results if r['status'] != 'PASS']

    print('\nScan completed.')
    if missing:
        print(f"Missing tools detected: {', '.join(missing)}")
    else:
        print('No missing tools detected.')

    if args.install_missing:
        print('Install mode: attempted' if install_attempted else 'Install mode: skipped or cancelled')

    print(f'Final report: {REPORT_PATH}')
    print('Final readiness status: READY' if all_pass else 'Final readiness status: NOT READY')


if __name__ == '__main__':
    main()
