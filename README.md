# JIRA Hierarchy Viewer

An interactive web-based tool to visualize JIRA issue hierarchies with expandable tree views.

## Features

- 🌲 **Expandable Tree View** - Click to expand/collapse issues and see all nested children
- 🔍 **Custom JQL Queries** - Use any JQL query to filter your issues
- 📊 **Detailed Information** - View status, assignee, reporter, dates, and more
- 🎨 **Color-Coded** - Issue types and statuses are color-coded for easy scanning
- 🔗 **Direct Links** - Click issue keys to open them in JIRA
- 📈 **Statistics** - See total issues, top-level items, and items with children

## Quick Start

### Option 1: Python Server (Recommended)

The easiest way - automatically uses your environment variables:

```bash
./jira-viewer-server.py
```

This will:
- Load your JIRA credentials from environment variables
- Start a local server on http://localhost:8888
- Automatically open your browser
- All you need to do is enter your JQL query and click "Load Issues"

### Option 2: Standalone HTML

Open the HTML file directly in your browser:

```bash
./jira-viewer.sh
```

This will:
- Open the HTML file in your default browser
- Copy your JIRA token to clipboard
- You'll need to paste your credentials into the form manually

### Option 3: Manual

Simply open `jira-tree-viewer.html` in any browser and enter your credentials manually.

## Usage

1. **Enter JQL Query**: Use any valid JIRA JQL query. Examples:
   ```
   labels = "dg-feature" AND status != Closed ORDER BY created DESC
   project = CNTRLPLANE AND assignee = currentUser()
   parent = EPIC-123
   ```

2. **Click "Load Issues"**: Fetches the top-level issues matching your query

3. **Expand Items**: Click on any issue to:
   - View detailed information (assignee, dates, etc.)
   - Load and display child issues
   - Continue expanding nested children

## What Information is Displayed

For each issue, you can see:
- **Issue Key** (clickable link to JIRA)
- **Issue Type** (Epic, Story, Task, Bug, etc.)
- **Summary** (title/description)
- **Status** (color-coded)
- **Assignee** and **Reporter**
- **Created** and **Updated** dates
- **Due Date**

## How It Works

1. The viewer queries JIRA using the REST API (`/rest/api/2/search`)
2. Top-level issues are displayed based on your JQL query
3. When you expand an issue, it:
   - Fetches subtasks from the issue's `subtasks` field
   - Queries for child issues using `parent = ISSUE-KEY`
   - Recursively allows expanding children at any level

## Requirements

- Python 3 (for the server option)
- Modern web browser (Chrome, Firefox, Safari, Edge)
- JIRA Personal Access Token

## Environment Variables

The Python server looks for these environment variables:

```bash
export JIRA_URL='https://issues.redhat.com'
export JIRA_PERSONAL_TOKEN='your-token-here'
```

These should already be set in your `~/.zshrc` file.

## Files

- `jira-tree-viewer.html` - Standalone HTML viewer
- `jira-viewer-server.py` - Python server with auto-credentials
- `jira-viewer.sh` - Shell script launcher helper

## Troubleshooting

### "JIRA API error: 401"
- Your token is invalid or expired
- Make sure `JIRA_PERSONAL_TOKEN` is set correctly

### "JIRA API error: 400"
- Your JQL query has syntax errors
- Test your JQL in JIRA's issue search first

### No children showing up
- The issue may not have any subtasks or linked children
- Check in JIRA to verify the relationship exists

### Port 8888 already in use
- Edit `jira-viewer-server.py` and change `PORT = 8888` to another port

## Example Queries

**Your RITS work (from CLAUDE.md):**
```jql
(project = CNTRLPLANE OR project = ocpbugs AND component in ("Image Registry", authentication, Authorization, auth, apiserver-auth, oauth-apiserver, oauth-proxy, service-ca, oc, kube-controller-manager, kube-scheduler, "openshift-controller-manager / controller-manager", run-once-duration-override, cli-manager, secondary-scheduler-operator, descheduler, HyperShift, "HyperShift / ROSA", "HyperShift / ARO", openshift-apiserver, kube-apiserver, ImageStreams, imagestreams, "HyperShift / Agent", etcd, Etcd) AND type in (bug, Vulnerability)) OR (project = rhocpprio AND component in (apiserver-auth, etcd, kube-apiserver, kube-storage-version-migrator, openshift-apiserver, config-operator, Auth, oauth-apiserver, oauth-server, Authentication, "Authn / authZ", authentication, Authorization, auth, apiserver-auth, oauth-apiserver, oauth-proxy, service-ca, oc, kube-controller-manager, HyperShift, "HyperShift / ROSA", "HyperShift / ARO", "HyperShift / Agent", "Image Registry")) AND labels = rits-work AND updated >= -7d ORDER BY updated DESC, Rank ASC
```

**Your test query:**
```jql
labels = "dg-feature" AND status != Closed ORDER BY created DESC
```

**All epics in a project:**
```jql
project = MYPROJECT AND type = Epic ORDER BY created DESC
```

**My open work:**
```jql
assignee = currentUser() AND status != Closed ORDER BY updated DESC
```
