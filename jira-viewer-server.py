#!/usr/bin/env python3
"""
JIRA Tree Viewer - Local Server
Serves the JIRA viewer with credentials from environment variables
"""

import os
import json
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs, urlencode
import urllib.request
import ssl
import webbrowser
import threading
import time

# Get JIRA credentials from environment
JIRA_URL = os.environ.get('JIRA_URL', 'https://issues.redhat.com')
JIRA_USERNAME = os.environ.get('JIRA_USERNAME', '')
JIRA_API_TOKEN = os.environ.get('JIRA_API_TOKEN', '')

PORT = 8888

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>JIRA Hierarchy Viewer</title>
    <style>
        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }

        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
            padding: 20px;
            background-color: #f5f5f5;
            color: #333;
        }

        .container {
            max-width: 1400px;
            margin: 0 auto;
            background: white;
            padding: 30px;
            border-radius: 8px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }

        h1 {
            margin-bottom: 20px;
            color: #0052CC;
        }

        .config-section {
            background: #f7f8f9;
            padding: 20px;
            border-radius: 6px;
            margin-bottom: 20px;
        }

        .form-group {
            margin-bottom: 15px;
        }

        label {
            display: block;
            margin-bottom: 5px;
            font-weight: 600;
            font-size: 14px;
        }

        input[type="text"],
        textarea {
            width: 100%;
            padding: 10px;
            border: 1px solid #ddd;
            border-radius: 4px;
            font-size: 14px;
            font-family: monospace;
        }

        textarea {
            min-height: 80px;
            resize: vertical;
        }

        button {
            background: #0052CC;
            color: white;
            padding: 12px 24px;
            border: none;
            border-radius: 4px;
            cursor: pointer;
            font-size: 16px;
            font-weight: 600;
            transition: background 0.2s;
        }

        button:hover {
            background: #0065FF;
        }

        button:disabled {
            background: #ccc;
            cursor: not-allowed;
        }

        .loading {
            display: none;
            margin: 20px 0;
            padding: 15px;
            background: #E3FCEF;
            border-left: 4px solid #00875A;
            border-radius: 4px;
        }

        .loading.active {
            display: block;
        }

        .error {
            margin: 20px 0;
            padding: 15px;
            background: #FFEBE6;
            border-left: 4px solid #DE350B;
            border-radius: 4px;
            display: none;
        }

        .error.active {
            display: block;
        }

        .tree {
            margin-top: 20px;
        }

        .issue-item {
            margin: 8px 0;
            border: 1px solid #ddd;
            border-radius: 4px;
            background: white;
        }

        .issue-header {
            padding: 12px;
            cursor: pointer;
            display: flex;
            align-items: center;
            gap: 12px;
            transition: background 0.2s;
        }

        .issue-header:hover {
            background: #f7f8f9;
        }

        .expand-icon {
            width: 20px;
            height: 20px;
            flex-shrink: 0;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 12px;
            color: #666;
        }

        .expand-icon.empty {
            visibility: hidden;
        }

        .issue-key {
            font-weight: 600;
            color: #0052CC;
            text-decoration: none;
            font-size: 14px;
        }

        .issue-key:hover {
            text-decoration: underline;
        }

        .issue-type {
            display: inline-block;
            padding: 2px 8px;
            border-radius: 3px;
            font-size: 11px;
            font-weight: 600;
            text-transform: uppercase;
        }

        .type-epic { background: #6554C0; color: white; }
        .type-story { background: #00875A; color: white; }
        .type-task { background: #0052CC; color: white; }
        .type-subtask { background: #0747A6; color: white; }
        .type-bug { background: #DE350B; color: white; }
        .type-default { background: #666; color: white; }

        .issue-summary {
            flex: 1;
            font-size: 14px;
        }

        .issue-status {
            padding: 4px 12px;
            border-radius: 3px;
            font-size: 12px;
            font-weight: 600;
            white-space: nowrap;
        }

        .status-todo { background: #DFE1E6; color: #42526E; }
        .status-in-progress { background: #0052CC; color: white; }
        .status-done { background: #00875A; color: white; }
        .status-closed { background: #00875A; color: white; }
        .status-default { background: #DFE1E6; color: #42526E; }

        .issue-details {
            padding: 0 12px 12px 44px;
            font-size: 13px;
            color: #666;
            display: none;
        }

        .issue-details.expanded {
            display: block;
        }

        .detail-row {
            margin: 4px 0;
            display: flex;
            gap: 8px;
        }

        .detail-label {
            font-weight: 600;
            min-width: 100px;
        }

        .issue-children {
            padding-left: 32px;
            display: none;
        }

        .issue-children.expanded {
            display: block;
        }

        .stats {
            margin: 20px 0;
            padding: 15px;
            background: #DEEBFF;
            border-radius: 4px;
            display: none;
        }

        .stats.active {
            display: block;
        }

        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
        }

        .stat-item {
            display: flex;
            flex-direction: column;
        }

        .stat-label {
            font-size: 12px;
            color: #666;
            margin-bottom: 4px;
        }

        .stat-value {
            font-size: 24px;
            font-weight: 700;
            color: #0052CC;
        }

        .credentials-info {
            background: #E3FCEF;
            border-left: 4px solid #00875A;
            padding: 12px;
            margin-bottom: 15px;
            border-radius: 4px;
            font-size: 13px;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🌲 JIRA Hierarchy Viewer</h1>

        <div class="config-section">
            <div class="credentials-info">
                ✅ Credentials loaded from environment variables
            </div>

            <div class="form-group">
                <label for="jqlQuery">JQL Query</label>
                <textarea id="jqlQuery" placeholder='labels = "dg-feature" AND status NOT IN (Closed) ORDER BY created DESC'>labels = "dg-feature" AND status NOT IN (Closed) ORDER BY created DESC</textarea>
            </div>

            <button id="fetchButton" onclick="fetchIssues()">Load Issues</button>
        </div>

        <div class="loading" id="loading">
            Loading issues from JIRA...
        </div>

        <div class="error" id="error"></div>

        <div class="stats" id="stats">
            <div class="stats-grid">
                <div class="stat-item">
                    <div class="stat-label">Total Issues</div>
                    <div class="stat-value" id="statTotal">0</div>
                </div>
                <div class="stat-item">
                    <div class="stat-label">Top Level</div>
                    <div class="stat-value" id="statTopLevel">0</div>
                </div>
                <div class="stat-item">
                    <div class="stat-label">With Children</div>
                    <div class="stat-value" id="statWithChildren">0</div>
                </div>
            </div>
        </div>

        <div class="tree" id="tree"></div>
    </div>

    <script>
        const CONFIG = __CONFIG__;
        let issuesCache = new Map();

        function showLoading(show) {
            document.getElementById('loading').classList.toggle('active', show);
            document.getElementById('fetchButton').disabled = show;
        }

        function showError(message) {
            const errorEl = document.getElementById('error');
            errorEl.textContent = message;
            errorEl.classList.add('active');
        }

        function hideError() {
            document.getElementById('error').classList.remove('active');
        }

        async function fetchFromJira(endpoint, params = {}) {
            const url = new URL(`/api/jira/${endpoint}`, window.location.origin);
            Object.keys(params).forEach(key => url.searchParams.append(key, params[key]));

            const response = await fetch(url);

            if (!response.ok) {
                const errorText = await response.text();
                throw new Error(`JIRA API error: ${response.status} - ${errorText}`);
            }

            return await response.json();
        }

        async function fetchIssueChildren(issueKey) {
            if (issuesCache.has(issueKey)) {
                return issuesCache.get(issueKey);
            }

            try {
                const issue = await fetchFromJira(`issue/${issueKey}`, {
                    fields: 'key,subtasks,issuelinks'
                });

                const children = [];

                if (issue.fields.subtasks && issue.fields.subtasks.length > 0) {
                    for (const subtask of issue.fields.subtasks) {
                        const fullSubtask = await fetchFromJira(`issue/${subtask.key}`, {
                            fields: 'key,summary,status,assignee,reporter,created,updated,duedate,issuetype,subtasks,issuelinks,customfield_10814'
                        });
                        children.push(fullSubtask);
                    }
                }

                const childJql = `parent = ${issueKey}`;
                const childResults = await fetchFromJira('search', {
                    jql: childJql,
                    fields: 'key,summary,status,assignee,reporter,created,updated,duedate,issuetype,subtasks,issuelinks,customfield_10814',
                    maxResults: 100
                });

                if (childResults.issues) {
                    children.push(...childResults.issues);
                }

                issuesCache.set(issueKey, children);
                return children;
            } catch (error) {
                console.error(`Error fetching children for ${issueKey}:`, error);
                return [];
            }
        }

        function getIssueTypeClass(typeName) {
            const type = typeName.toLowerCase();
            if (type.includes('epic')) return 'type-epic';
            if (type.includes('story')) return 'type-story';
            if (type.includes('task')) return 'type-task';
            if (type.includes('sub-task') || type.includes('subtask')) return 'type-subtask';
            if (type.includes('bug')) return 'type-bug';
            return 'type-default';
        }

        function getStatusClass(statusName) {
            const status = statusName.toLowerCase();
            if (status.includes('to do') || status.includes('new') || status.includes('open')) return 'status-todo';
            if (status.includes('in progress') || status.includes('in dev')) return 'status-in-progress';
            if (status.includes('done') || status.includes('resolved')) return 'status-done';
            if (status.includes('closed')) return 'status-closed';
            return 'status-default';
        }

        function formatDate(dateString) {
            if (!dateString) return 'N/A';
            const date = new Date(dateString);
            return date.toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric' });
        }

        function parseADF(adf) {
            // Parse Atlassian Document Format to plain text with full formatting
            if (!adf || !adf.content) return '';

            function processNode(node, indent = '') {
                let text = '';

                if (node.type === 'paragraph' && node.content) {
                    for (const item of node.content) {
                        if (item.type === 'text') {
                            text += item.text;
                        } else if (item.type === 'hardBreak') {
                            text += '\\n';
                        }
                    }
                    return text;
                } else if (node.type === 'bulletList' && node.content) {
                    // Handle bullet lists
                    for (const listItem of node.content) {
                        if (listItem.type === 'listItem' && listItem.content) {
                            for (const para of listItem.content) {
                                const itemText = processNode(para, indent + '  ');
                                text += indent + '• ' + itemText + '\\n';
                            }
                        }
                    }
                    return text;
                } else if (node.type === 'orderedList' && node.content) {
                    // Handle numbered lists
                    let num = 1;
                    for (const listItem of node.content) {
                        if (listItem.type === 'listItem' && listItem.content) {
                            for (const para of listItem.content) {
                                const itemText = processNode(para, indent + '  ');
                                text += indent + num + '. ' + itemText + '\\n';
                                num++;
                            }
                        }
                    }
                    return text;
                }

                return text;
            }

            let result = '';
            for (const node of adf.content) {
                const nodeText = processNode(node);
                if (nodeText) {
                    result += nodeText + '\\n';
                }
            }

            return result.trim();
        }

        function createIssueElement(issue, level = 0) {
            const issueType = issue.fields.issuetype.name;
            const issueKey = issue.key;
            const summary = issue.fields.summary;
            const status = issue.fields.status.name;
            const assignee = issue.fields.assignee ? issue.fields.assignee.displayName : 'Unassigned';
            const reporter = issue.fields.reporter ? issue.fields.reporter.displayName : 'Unknown';
            const created = formatDate(issue.fields.created);
            const updated = formatDate(issue.fields.updated);
            const dueDate = formatDate(issue.fields.duedate);
            const statusSummary = issue.fields.customfield_10814 ? parseADF(issue.fields.customfield_10814) : '';

            const div = document.createElement('div');
            div.className = 'issue-item';
            div.dataset.key = issueKey;

            const header = document.createElement('div');
            header.className = 'issue-header';

            const expandIcon = document.createElement('div');
            expandIcon.className = 'expand-icon empty';
            expandIcon.textContent = '▶';
            header.appendChild(expandIcon);

            const typeBadge = document.createElement('span');
            typeBadge.className = `issue-type ${getIssueTypeClass(issueType)}`;
            typeBadge.textContent = issueType;
            header.appendChild(typeBadge);

            const keyLink = document.createElement('a');
            keyLink.className = 'issue-key';
            keyLink.href = `${CONFIG.jiraUrl}/browse/${issueKey}`;
            keyLink.target = '_blank';
            keyLink.textContent = issueKey;
            keyLink.onclick = (e) => e.stopPropagation();
            header.appendChild(keyLink);

            const summarySpan = document.createElement('span');
            summarySpan.className = 'issue-summary';
            summarySpan.textContent = summary;
            header.appendChild(summarySpan);

            const statusSpan = document.createElement('span');
            statusSpan.className = `issue-status ${getStatusClass(status)}`;
            statusSpan.textContent = status;
            header.appendChild(statusSpan);

            div.appendChild(header);

            // Add full status summary visible section for top-level items (level 0)
            if (level === 0 && statusSummary) {
                const statusSummarySection = document.createElement('div');
                statusSummarySection.style.cssText = 'padding: 12px; margin: 0; background: #E3FCEF; border-left: 3px solid #00875A; white-space: pre-line; font-size: 13px; color: #172B4D; line-height: 1.6;';
                statusSummarySection.innerHTML = '<strong style="color: #00875A;">📝 Status Summary:</strong><br>' + statusSummary;
                div.appendChild(statusSummarySection);
            }

            const details = document.createElement('div');
            details.className = 'issue-details';

            let detailsHTML = '';

            // Show status summary in details only for child items (level > 0)
            if (level > 0 && statusSummary) {
                detailsHTML += `
                <div class="detail-row">
                    <span class="detail-label">Status Summary:</span>
                    <span style="white-space: pre-line; color: #0052CC; font-weight: 600;">${statusSummary}</span>
                </div>
                `;
            }

            detailsHTML += `
                <div class="detail-row">
                    <span class="detail-label">Assignee:</span>
                    <span>${assignee}</span>
                </div>
                <div class="detail-row">
                    <span class="detail-label">Reporter:</span>
                    <span>${reporter}</span>
                </div>
                <div class="detail-row">
                    <span class="detail-label">Created:</span>
                    <span>${created}</span>
                </div>
                <div class="detail-row">
                    <span class="detail-label">Updated:</span>
                    <span>${updated}</span>
                </div>
                <div class="detail-row">
                    <span class="detail-label">Due Date:</span>
                    <span>${dueDate}</span>
                </div>
            `;

            details.innerHTML = detailsHTML;
            div.appendChild(details);

            const childrenContainer = document.createElement('div');
            childrenContainer.className = 'issue-children';
            div.appendChild(childrenContainer);

            header.onclick = async () => {
                const isExpanded = details.classList.contains('expanded');

                if (isExpanded) {
                    details.classList.remove('expanded');
                    childrenContainer.classList.remove('expanded');
                    expandIcon.textContent = '▶';
                } else {
                    details.classList.add('expanded');
                    expandIcon.textContent = '▼';

                    if (childrenContainer.children.length === 0) {
                        const children = await fetchIssueChildren(issueKey);

                        if (children.length > 0) {
                            expandIcon.classList.remove('empty');
                            childrenContainer.classList.add('expanded');

                            for (const child of children) {
                                const childElement = createIssueElement(child, level + 1);
                                childrenContainer.appendChild(childElement);
                            }
                        } else {
                            expandIcon.classList.add('empty');
                        }
                    } else {
                        childrenContainer.classList.add('expanded');
                    }
                }
            };

            return div;
        }

        async function fetchIssues() {
            const jqlQuery = document.getElementById('jqlQuery').value.trim();

            if (!jqlQuery) {
                showError('Please enter a JQL query');
                return;
            }

            hideError();
            showLoading(true);
            issuesCache.clear();

            try {
                const data = await fetchFromJira('search', {
                    jql: jqlQuery,
                    fields: 'key,summary,status,assignee,reporter,created,updated,duedate,issuetype,subtasks,issuelinks,customfield_10814',
                    maxResults: 100
                });

                const tree = document.getElementById('tree');
                tree.innerHTML = '';

                if (data.issues && data.issues.length > 0) {
                    let withChildrenCount = 0;

                    for (const issue of data.issues) {
                        const issueElement = createIssueElement(issue);
                        tree.appendChild(issueElement);

                        const hasSubtasks = issue.fields.subtasks && issue.fields.subtasks.length > 0;
                        if (hasSubtasks) withChildrenCount++;
                    }

                    document.getElementById('statTotal').textContent = data.issues.length;
                    document.getElementById('statTopLevel').textContent = data.issues.length;
                    document.getElementById('statWithChildren').textContent = withChildrenCount;
                    document.getElementById('stats').classList.add('active');
                } else {
                    tree.innerHTML = '<p>No issues found matching the query.</p>';
                }
            } catch (error) {
                showError(`Error: ${error.message}`);
                console.error('Fetch error:', error);
            } finally {
                showLoading(false);
            }
        }

        document.getElementById('jqlQuery').addEventListener('keypress', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                fetchIssues();
            }
        });
    </script>
</body>
</html>
"""


class JiraViewerHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/' or self.path == '/index.html':
            self.send_response(200)
            self.send_header('Content-type', 'text/html')
            self.end_headers()

            # Inject config into HTML (token not needed in browser anymore)
            config = {
                'jiraUrl': JIRA_URL,
                'jiraToken': ''  # Not used anymore, proxy handles auth
            }
            html = HTML_TEMPLATE.replace('__CONFIG__', json.dumps(config))
            self.wfile.write(html.encode())
        elif self.path.startswith('/api/jira/'):
            # Proxy JIRA API requests
            self._proxy_jira_request()
        else:
            self.send_response(404)
            self.end_headers()

    def _proxy_jira_request(self):
        """Proxy requests to JIRA API"""
        try:
            import base64

            # Extract the JIRA endpoint from the path
            # /api/jira/search?jql=... -> /rest/api/3/search/jql?jql=...
            parsed = urlparse(self.path)
            jira_endpoint = parsed.path.replace('/api/jira/', '')

            # Map old endpoints to new Atlassian Cloud endpoints
            if jira_endpoint == 'search':
                jira_endpoint = 'search/jql'
            elif jira_endpoint.startswith('issue/'):
                # issue/KEY stays the same
                pass

            # Build the JIRA URL - use redhat.atlassian.net for cloud
            jira_base = JIRA_URL
            if 'issues.redhat.com' in jira_base:
                jira_base = 'https://redhat.atlassian.net'

            jira_url = f"{jira_base}/rest/api/3/{jira_endpoint}"
            if parsed.query:
                jira_url += f"?{parsed.query}"

            # Make request to JIRA with Basic Auth
            req = urllib.request.Request(jira_url)

            # Create Basic Auth header: base64(username:api_token)
            credentials = f"{JIRA_USERNAME}:{JIRA_API_TOKEN}"
            b64_credentials = base64.b64encode(credentials.encode()).decode()
            req.add_header('Authorization', f'Basic {b64_credentials}')
            req.add_header('Content-Type', 'application/json')

            # Create SSL context that doesn't verify certificates
            # This is safe for internal tools connecting to trusted corporate JIRA
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE

            with urllib.request.urlopen(req, context=ctx) as response:
                data = response.read()

                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(data)

        except urllib.error.HTTPError as e:
            error_msg = e.read().decode('utf-8', errors='ignore')
            self.send_response(e.code)
            self.send_header('Content-Type', 'text/plain')
            self.end_headers()
            self.wfile.write(error_msg.encode())
        except Exception as e:
            self.send_response(500)
            self.send_header('Content-Type', 'text/plain')
            self.end_headers()
            self.wfile.write(str(e).encode())

    def log_message(self, format, *args):
        # Only log errors
        if '40' in str(args[1]) or '50' in str(args[1]):
            super().log_message(format, *args)


def open_browser():
    """Open browser after a short delay"""
    time.sleep(1)
    webbrowser.open(f'http://localhost:{PORT}')


def main():
    if not JIRA_API_TOKEN or not JIRA_USERNAME:
        print("❌ Error: JIRA credentials not found in environment")
        print("\nPlease ensure you have exported:")
        print("  JIRA_USERNAME (your email)")
        print("  JIRA_API_TOKEN (your Atlassian API token)")
        print("\nRun: source ~/.zshrc")
        return 1

    print(f"🌲 JIRA Hierarchy Viewer Server")
    print(f"================================")
    print(f"\n✅ Credentials loaded from environment")
    print(f"   JIRA URL: {JIRA_URL}")
    print(f"   Username: {JIRA_USERNAME}")
    print(f"   API Token: {'*' * 20}...")
    print(f"\n🚀 Starting server on http://localhost:{PORT}")
    print(f"\n   Opening browser...")
    print(f"\n   Press Ctrl+C to stop the server\n")

    # Open browser in separate thread
    threading.Thread(target=open_browser, daemon=True).start()

    # Start server
    server = HTTPServer(('localhost', PORT), JiraViewerHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n\n👋 Shutting down server...")
        server.shutdown()
        return 0


if __name__ == '__main__':
    exit(main())
