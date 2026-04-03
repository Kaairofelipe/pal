#!/bin/bash

############################################################################
#
#    Redeploy Pal on Railway
#
#    Usage: ./scripts/railway_redeploy.sh
#
#    Use this for code updates after initial provisioning (railway_up.sh).
#    Does NOT re-provision the database or change environment variables.
#    For env var updates, use railway_env.sh first.
#
############################################################################

set -e

BOLD='\033[1m'
DIM='\033[2m'
NC='\033[0m'

if ! command -v railway &> /dev/null; then
    echo "Railway CLI not found. Install: https://docs.railway.app/guides/cli"
    exit 1
fi

echo -e "${BOLD}Redeploying Pal...${NC}"
echo ""
railway up --service pal -d

echo ""
echo -e "${BOLD}Done.${NC}"
echo -e "${DIM}Logs: railway logs --service pal${NC}"
echo ""
