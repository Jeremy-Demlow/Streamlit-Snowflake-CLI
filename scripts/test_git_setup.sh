#!/bin/bash
# Test Git Repository Integration with Snowflake
# Verifies Git repo setup and branch references work

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}🧪 Testing Git Repository Integration${NC}"
echo "======================================"

# Check if in Git repository
if ! git rev-parse --git-dir > /dev/null 2>&1; then
    echo -e "${RED}❌ Not in a Git repository${NC}"
    exit 1
fi

# Get current branch and commit
CURRENT_BRANCH=$(git branch --show-current)
CURRENT_COMMIT=$(git rev-parse HEAD)
CURRENT_COMMIT_SHORT=$(git rev-parse --short HEAD)

echo -e "${BLUE}📍 Current branch: ${CURRENT_BRANCH}${NC}"
echo -e "${BLUE}📍 Current commit: ${CURRENT_COMMIT_SHORT}${NC}"

# Check for Streamlit apps
if [ -d "netflix_dashboard" ]; then
    echo -e "${GREEN}✅ Found netflix_dashboard app${NC}"
    ls -la netflix_dashboard/*.py | head -5
else
    echo -e "${YELLOW}⚠️  No netflix_dashboard directory found${NC}"
fi

# Check remote
REMOTE_URL=$(git config --get remote.origin.url || echo "No remote configured")
echo -e "${BLUE}🌐 Remote URL: ${REMOTE_URL}${NC}"

# Test Snowflake connection if available
if command -v snow &> /dev/null; then
    echo -e "\n${BLUE}🔍 Testing Snowflake connection...${NC}"
    
    if snow connection test --connection streamlit &> /dev/null; then
        echo -e "${GREEN}✅ Snowflake connection active${NC}"
        
        # Check if Git repository exists in Snowflake
        echo -e "\n${BLUE}🔍 Checking for Git repository in Snowflake...${NC}"
        
        GIT_REPO_NAME="STREAMLIT_APPS_REPO"
        
        if snow sql -q "SHOW GIT REPOSITORIES LIKE '${GIT_REPO_NAME}';" --connection streamlit 2>/dev/null | grep -q "${GIT_REPO_NAME}"; then
            echo -e "${GREEN}✅ ${GIT_REPO_NAME} exists in Snowflake${NC}"
            
            # Test listing branches
            echo -e "\n${BLUE}📋 Available branches:${NC}"
            snow git list-branches ${GIT_REPO_NAME} --connection streamlit 2>/dev/null || echo "   (Unable to list branches)"
            
            # Test file listing
            echo -e "\n${BLUE}📁 Testing file references:${NC}"
            echo "   Branch path: @${GIT_REPO_NAME}/branches/${CURRENT_BRANCH}/"
            echo "   Commit path: @${GIT_REPO_NAME}/commits/${CURRENT_COMMIT_SHORT}/"
            
        else
            echo -e "${YELLOW}⚠️  ${GIT_REPO_NAME} not found in Snowflake${NC}"
            echo -e "${BLUE}💡 To create it, run:${NC}"
            echo "   snow git setup ${GIT_REPO_NAME} --url ${REMOTE_URL}"
        fi
    else
        echo -e "${YELLOW}⚠️  Not connected to Snowflake${NC}"
        echo "Run: snow connection test --connection streamlit"
    fi
else
    echo -e "${YELLOW}⚠️  Snowflake CLI not installed${NC}"
fi

# Check GitHub Actions workflow
if [ -f ".github/workflows/deploy.yml" ]; then
    echo -e "\n${GREEN}✅ GitHub Actions workflow exists${NC}"
    echo -e "${BLUE}   Workflow: .github/workflows/deploy.yml${NC}"
else
    echo -e "${RED}❌ GitHub Actions workflow not found${NC}"
fi

# Summary
echo -e "\n${GREEN}📊 Summary:${NC}"
echo -e "   Repository: ${GREEN}✅${NC}"
echo -e "   Branch: ${CURRENT_BRANCH}"
echo -e "   Commit: ${CURRENT_COMMIT_SHORT}"
echo -e "   Remote: ${REMOTE_URL}"

if command -v snow &> /dev/null && snow connection test --connection streamlit &> /dev/null; then
    echo -e "   Snowflake: ${GREEN}✅${NC}"
else
    echo -e "   Snowflake: ${YELLOW}⚠️${NC}"
fi

echo -e "\n${BLUE}✅ Git repository test completed${NC}"

