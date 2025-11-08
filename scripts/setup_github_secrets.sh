#!/bin/bash
# GitHub Secrets Setup Script for Streamlit in Snowflake
# Uses GitHub CLI to configure repository secrets

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}🔐 GitHub Actions Setup for Streamlit in Snowflake${NC}"
echo "========================================================"

# Check if GitHub CLI is installed
if ! command -v gh &> /dev/null; then
    echo -e "${RED}❌ GitHub CLI (gh) is not installed.${NC}"
    echo "Install from: https://cli.github.com/"
    exit 1
fi

# Check if authenticated
if ! gh auth status &> /dev/null; then
    echo -e "${RED}❌ Not authenticated with GitHub CLI.${NC}"
    echo "Run: gh auth login"
    exit 1
fi

echo -e "${GREEN}✅ GitHub CLI authenticated${NC}"

# Get repository info
REPO=$(gh repo view --json nameWithOwner -q .nameWithOwner)
echo -e "${BLUE}📍 Repository: ${REPO}${NC}"

# Prompt for Snowflake credentials
echo -e "\n${YELLOW}📝 Snowflake Connection Details:${NC}"

read -p "Snowflake Account (e.g., abc12345): " SNOWFLAKE_ACCOUNT
if [ -z "$SNOWFLAKE_ACCOUNT" ]; then
    echo -e "${RED}❌ Account is required${NC}"
    exit 1
fi

read -p "Snowflake User: " SNOWFLAKE_USER
if [ -z "$SNOWFLAKE_USER" ]; then
    echo -e "${RED}❌ User is required${NC}"
    exit 1
fi

read -s -p "Snowflake Password: " SNOWFLAKE_PASSWORD
echo
if [ -z "$SNOWFLAKE_PASSWORD" ]; then
    echo -e "${RED}❌ Password is required${NC}"
    exit 1
fi

read -p "Snowflake Role (default: ACCOUNTADMIN): " SNOWFLAKE_ROLE
SNOWFLAKE_ROLE=${SNOWFLAKE_ROLE:-ACCOUNTADMIN}

echo -e "\n${BLUE}🔧 Setting up GitHub repository secrets...${NC}"

# Set secrets
echo "$SNOWFLAKE_PASSWORD" | gh secret set SNOWFLAKE_PASSWORD
gh secret set SNOWFLAKE_ACCOUNT --body "$SNOWFLAKE_ACCOUNT"
gh secret set SNOWFLAKE_USER --body "$SNOWFLAKE_USER"
gh secret set SNOWFLAKE_ROLE --body "$SNOWFLAKE_ROLE"

echo -e "${GREEN}✅ Secrets configured:${NC}"
echo "   - SNOWFLAKE_ACCOUNT"
echo "   - SNOWFLAKE_USER"
echo "   - SNOWFLAKE_PASSWORD"
echo "   - SNOWFLAKE_ROLE"

echo -e "\n${GREEN}🎉 GitHub Actions setup complete!${NC}"
echo -e "${BLUE}📋 Summary:${NC}"
echo "   Repository: $REPO"
echo "   Account: $SNOWFLAKE_ACCOUNT"
echo "   User: $SNOWFLAKE_USER"
echo "   Role: $SNOWFLAKE_ROLE"

echo -e "\n${YELLOW}🚀 Next Steps:${NC}"
echo "1. Push your code: git push origin main"
echo "2. GitHub Actions will automatically deploy"
echo "3. Monitor deployment: https://github.com/${REPO}/actions"

echo -e "\n${BLUE}💡 Tip: To update secrets later, run this script again${NC}"

