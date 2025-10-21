#!/bin/bash
# Test script for W9 Analyzer API

set -e

BASE_URL="${BASE_URL:-http://localhost:8000}"

echo "Testing W9 Analyzer API at $BASE_URL"
echo "======================================="
echo ""

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
NC='\033[0m' # No Color

test_endpoint() {
    local method=$1
    local endpoint=$2
    local description=$3
    local data=$4
    
    echo -n "Testing: $description ... "
    
    if [ "$method" = "GET" ]; then
        response=$(curl -s -w "\n%{http_code}" "$BASE_URL$endpoint")
    elif [ "$method" = "POST" ]; then
        response=$(curl -s -w "\n%{http_code}" -X POST "$BASE_URL$endpoint" $data)
    fi
    
    http_code=$(echo "$response" | tail -n1)
    body=$(echo "$response" | sed '$d')
    
    if [ "$http_code" = "200" ] || [ "$http_code" = "201" ]; then
        echo -e "${GREEN}✓ PASS${NC} (HTTP $http_code)"
        return 0
    else
        echo -e "${RED}✗ FAIL${NC} (HTTP $http_code)"
        echo "Response: $body"
        return 1
    fi
}

# Test health check
test_endpoint "GET" "/health" "Health check"

# Test business types
test_endpoint "GET" "/w9/business-types" "Get business types"

# Test analytics endpoints
test_endpoint "GET" "/analytics/summary" "Get summary statistics"
test_endpoint "GET" "/analytics/business-types" "Count by business type"
test_endpoint "GET" "/analytics/states" "Count by state"
test_endpoint "GET" "/analytics/business-types?state=IN" "Count by business type (filtered by state)"
test_endpoint "GET" "/analytics/states?business_type=LLC - Single Member" "Count by state (filtered by business type)"

# Test query endpoints
test_endpoint "GET" "/w9/forms" "Get all forms"
test_endpoint "GET" "/w9/forms?skip=0&limit=10" "Get forms with pagination"
test_endpoint "GET" "/w9/forms?state=IN" "Get forms filtered by state"
test_endpoint "GET" "/w9/forms?business_type=LLC - Single Member" "Get forms filtered by business type"

# Test natural language query
test_endpoint "POST" "/analytics/query?question=How many LLCs are in Indiana?" "Natural language query"

echo ""
echo "======================================="
echo "API Testing Complete"
echo ""

