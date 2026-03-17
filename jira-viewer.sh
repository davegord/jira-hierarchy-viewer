#!/bin/bash

# JIRA Tree Viewer Launcher
# This script opens the JIRA viewer and provides your credentials

set -e

# Source the zshrc to get JIRA credentials
if [ -f ~/.zshrc ]; then
    source ~/.zshrc
fi

# Check if credentials are available
if [ -z "$JIRA_URL" ] || [ -z "$JIRA_PERSONAL_TOKEN" ]; then
    echo "❌ Error: JIRA credentials not found in environment"
    echo ""
    echo "Please ensure ~/.zshrc contains:"
    echo "  export JIRA_URL='https://issues.redhat.com'"
    echo "  export JIRA_PERSONAL_TOKEN='your-token'"
    echo ""
    echo "Then run: source ~/.zshrc"
    exit 1
fi

echo "🌲 JIRA Hierarchy Viewer"
echo "========================"
echo ""
echo "Opening viewer in your browser..."
echo ""
echo "📋 Your credentials (paste into the form):"
echo ""
echo "JIRA URL: $JIRA_URL"
echo "Token: ${JIRA_PERSONAL_TOKEN:0:20}..." # Show only first 20 chars for security
echo ""
echo "The full token has been copied to your clipboard (if pbcopy is available)"
echo ""

# Copy token to clipboard if pbcopy is available
if command -v pbcopy &> /dev/null; then
    echo "$JIRA_PERSONAL_TOKEN" | pbcopy
    echo "✅ Token copied to clipboard!"
else
    echo "⚠️  pbcopy not available - please copy token manually"
fi

echo ""
echo "Opening browser..."

# Open the HTML file in the default browser
open "/Users/davegord/jira-tree-viewer.html"

echo ""
echo "✅ Viewer opened! Paste the credentials in the form and click 'Load Issues'"
