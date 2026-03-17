#!/usr/bin/env python3
"""
JIRA Tree Viewer - CLI Version
Uses bash commands to query JIRA (works around authentication issues)
"""

import os
import sys
import json
import subprocess
from typing import List, Dict, Any

# ANSI color codes
RESET = '\033[0m'
BOLD = '\033[1m'
DIM = '\033[2m'
RED = '\033[91m'
GREEN = '\033[92m'
YELLOW = '\033[93m'
BLUE = '\033[94m'
PURPLE = '\033[95m'
CYAN = '\033[96m'


def run_jql(jql: str, max_results: int = 100) -> Dict[str, Any]:
    """Run JQL query using curl command"""
    import urllib.parse

    jira_url = os.environ.get('JIRA_URL', 'https://issues.redhat.com')
    jira_token = os.environ.get('JIRA_PERSONAL_TOKEN', '')

    if not jira_token:
        print(f"{RED}Error: JIRA_PERSONAL_TOKEN not found in environment{RESET}")
        sys.exit(1)

    # URL encode the JQL
    jql_encoded = urllib.parse.quote(jql)

    # Try different JIRA URLs
    urls_to_try = [
        f"https://redhat.atlassian.net/rest/api/2/search?jql={jql_encoded}&maxResults={max_results}",
        f"{jira_url}/rest/api/2/search?jql={jql_encoded}&maxResults={max_results}",
    ]

    for url in urls_to_try:
        cmd = [
            'curl', '-sk',
            '-H', f'Authorization: Bearer {jira_token}',
            '-H', 'Content-Type: application/json',
            url
        ]

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            if result.returncode == 0 and result.stdout:
                data = json.loads(result.stdout)
                if 'error' not in data or 'issues' in data:
                    return data
        except Exception as e:
            continue

    print(f"{RED}Error: Could not connect to JIRA. Please check your credentials.{RESET}")
    print(f"{DIM}JIRA_URL: {jira_url}{RESET}")
    print(f"{DIM}Token length: {len(jira_token)}{RESET}")
    sys.exit(1)


def get_issue_children(issue_key: str) -> List[Dict[str, Any]]:
    """Get all children of an issue (subtasks + child issues)"""
    jql = f'parent = {issue_key}'
    result = run_jql(jql, max_results=100)
    return result.get('issues', [])


def get_issue_type_icon(issue_type: str) -> str:
    """Get emoji icon for issue type"""
    type_lower = issue_type.lower()
    if 'epic' in type_lower:
        return '📋'
    elif 'story' in type_lower:
        return '📖'
    elif 'task' in type_lower:
        return '✅'
    elif 'bug' in type_lower:
        return '🐛'
    elif 'subtask' in type_lower or 'sub-task' in type_lower:
        return '📝'
    return '📄'


def get_status_color(status: str) -> str:
    """Get color for status"""
    status_lower = status.lower()
    if 'closed' in status_lower or 'done' in status_lower or 'resolved' in status_lower:
        return GREEN
    elif 'in progress' in status_lower or 'in dev' in status_lower:
        return BLUE
    elif 'todo' in status_lower or 'open' in status_lower or 'new' in status_lower:
        return YELLOW
    return RESET


def format_issue(issue: Dict[str, Any], indent: int = 0) -> str:
    """Format an issue for display"""
    fields = issue.get('fields', {})
    key = issue.get('key', 'UNKNOWN')
    summary = fields.get('summary', 'No summary')
    status = fields.get('status', {}).get('name', 'Unknown')
    issue_type = fields.get('issuetype', {}).get('name', 'Unknown')
    assignee = fields.get('assignee', {}).get('displayName', 'Unassigned')

    icon = get_issue_type_icon(issue_type)
    status_color = get_status_color(status)

    indent_str = '  ' * indent
    prefix = '└─ ' if indent > 0 else ''

    output = f"{indent_str}{prefix}{icon} {BOLD}{key}{RESET} - {summary}\n"
    output += f"{indent_str}   {DIM}Type: {issue_type} | Status: {status_color}{status}{RESET}{DIM} | Assignee: {assignee}{RESET}\n"

    return output


def print_tree(issue: Dict[str, Any], indent: int = 0, visited: set = None):
    """Print issue tree recursively"""
    if visited is None:
        visited = set()

    key = issue.get('key')
    if key in visited:
        return
    visited.add(key)

    print(format_issue(issue, indent))

    # Get children
    children = get_issue_children(key)

    if children:
        print(f"{'  ' * indent}{DIM}   ↓ {len(children)} child issue(s){RESET}")
        for child in children:
            print_tree(child, indent + 1, visited)


def main():
    if len(sys.argv) < 2:
        print(f"{BOLD}JIRA Tree Viewer - CLI{RESET}")
        print()
        print("Usage:")
        print(f"  {sys.argv[0]} '<JQL_QUERY>'")
        print()
        print("Examples:")
        print(f'  {sys.argv[0]} \'labels = "dg-feature" AND status != Closed\'')
        print(f'  {sys.argv[0]} \'project = CNTRLPLANE AND assignee = currentUser()\'')
        print(f'  {sys.argv[0]} \'key = EPIC-123\'')
        print()
        return 1

    jql = sys.argv[1]

    print(f"{BOLD}🔍 Searching JIRA...{RESET}")
    print(f"{DIM}JQL: {jql}{RESET}\n")

    result = run_jql(jql)

    total = result.get('total', 0)
    issues = result.get('issues', [])

    if total == 0:
        print(f"{YELLOW}No issues found{RESET}")
        return 0

    print(f"{GREEN}✓ Found {total} issue(s){RESET}")
    print(f"{DIM}{'=' * 80}{RESET}\n")

    for issue in issues:
        print_tree(issue)
        print()

    return 0


if __name__ == '__main__':
    exit(main())
