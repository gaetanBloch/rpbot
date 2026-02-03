#!/usr/bin/env bash
# =============================================================================
# RPBot End-to-End Integration Test
# =============================================================================
# Exercises all major features against a running RPBot instance using curl+jq.
# Requires: curl, jq, a running RPBot server.
# Chat steps require a running LLM backend (LM Studio, ollama, etc.).
#
# Usage:
#   ./tests/integration/test_e2e.sh                           # default localhost:8888
#   RPBOT_URL=http://localhost:9999 ./tests/integration/test_e2e.sh
# =============================================================================

set -euo pipefail

RPBOT_URL="${RPBOT_URL:-http://localhost:8888}"
ASSETS_DIR="$(cd "$(dirname "$0")/assets" && pwd)"
PASS=0
FAIL=0
SKIP=0
LLM_AVAILABLE=true

# --- Colors ----------------------------------------------------------------
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
CYAN='\033[0;36m'
BOLD='\033[1m'
RESET='\033[0m'

# --- Helpers ---------------------------------------------------------------
pass() { ((PASS++)); echo -e "  ${GREEN}PASS${RESET} $1"; }
fail() { ((FAIL++)); echo -e "  ${RED}FAIL${RESET} $1: $2"; }
skip() { ((SKIP++)); echo -e "  ${YELLOW}SKIP${RESET} $1"; }
section() { echo -e "\n${CYAN}${BOLD}── $1 ──${RESET}"; }

assert_status() {
    local label="$1" expected="$2" actual="$3"
    if [ "$actual" = "$expected" ]; then
        pass "$label (HTTP $actual)"
    else
        fail "$label" "expected HTTP $expected, got $actual"
        return 1
    fi
}

assert_json() {
    local label="$1" jq_expr="$2" expected="$3" body="$4"
    local actual
    actual=$(echo "$body" | jq -r "$jq_expr" 2>/dev/null || echo "JQ_ERROR")
    if [ "$actual" = "$expected" ]; then
        pass "$label"
    else
        fail "$label" "expected '$expected', got '$actual'"
        return 1
    fi
}

assert_json_gte() {
    local label="$1" jq_expr="$2" min="$3" body="$4"
    local actual
    actual=$(echo "$body" | jq -r "$jq_expr" 2>/dev/null || echo "0")
    if [ "$actual" -ge "$min" ] 2>/dev/null; then
        pass "$label (got $actual >= $min)"
    else
        fail "$label" "expected >= $min, got '$actual'"
        return 1
    fi
}

# Capture both HTTP status and response body
do_request() {
    local method="$1" url="$2"
    shift 2
    local response
    response=$(curl -s -w "\n%{http_code}" "$@" -X "$method" "${RPBOT_URL}${url}")
    HTTP_BODY=$(echo "$response" | sed '$d')
    HTTP_STATUS=$(echo "$response" | tail -1)
}

do_upload() {
    local url="$1" filepath="$2"
    local response
    response=$(curl -s -w "\n%{http_code}" -X POST "${RPBOT_URL}${url}" \
        -F "file=@${filepath}")
    HTTP_BODY=$(echo "$response" | sed '$d')
    HTTP_STATUS=$(echo "$response" | tail -1)
}

# --- Cleanup trap ----------------------------------------------------------
UPLOADED_CHARACTERS=()
UPLOADED_LORE=()
SESSION_IDS=()

cleanup() {
    section "Cleanup"
    for sid in "${SESSION_IDS[@]:-}"; do
        [ -z "$sid" ] && continue
        curl -s -X DELETE "${RPBOT_URL}/v1/sessions/${sid}" > /dev/null 2>&1 || true
        echo -e "  Deleted session ${sid:0:8}..."
    done
    for lid in "${UPLOADED_LORE[@]:-}"; do
        [ -z "$lid" ] && continue
        curl -s -X DELETE "${RPBOT_URL}/lore/${lid}" > /dev/null 2>&1 || true
        echo -e "  Deleted lorebook ${lid}"
    done
    echo -e "  ${YELLOW}Note:${RESET} Character cleanup not implemented (no DELETE endpoint)."
    echo ""
}
trap cleanup EXIT

# --- Check prerequisites ---------------------------------------------------
section "Prerequisites"
command -v curl >/dev/null 2>&1 && pass "curl found" || { fail "curl" "not found"; exit 1; }
command -v jq >/dev/null 2>&1 && pass "jq found" || { fail "jq" "not found"; exit 1; }
[ -d "$ASSETS_DIR" ] && pass "Assets directory found" || { fail "Assets" "directory not found at $ASSETS_DIR"; exit 1; }

# =============================================================================
# 1. Health Check
# =============================================================================
section "1. Health Check"
do_request GET /health
assert_status "GET /health" 200 "$HTTP_STATUS"
assert_json "Health status ok" ".status" "ok" "$HTTP_BODY"

# =============================================================================
# 2. Upload Characters
# =============================================================================
section "2. Upload Characters"
for char_file in ruffy.json zorro.json nami.json; do
    char_name="${char_file%.json}"
    do_upload /characters/upload "${ASSETS_DIR}/${char_file}"
    if assert_status "Upload ${char_name}" 201 "$HTTP_STATUS"; then
        UPLOADED_CHARACTERS+=("$char_name")
        char_uuid=$(echo "$HTTP_BODY" | jq -r '.uuid')
        declare "UUID_${char_name}=${char_uuid}"
        pass "  UUID for ${char_name}: ${char_uuid:0:8}..."
    fi
done

# =============================================================================
# 3. List Characters
# =============================================================================
section "3. List Characters"
do_request GET /characters
assert_status "GET /characters" 200 "$HTTP_STATUS"
assert_json_gte "At least 3 characters" ". | length" 3 "$HTTP_BODY"

# Verify our characters are in the list
for char_name in ruffy zorro nami; do
    found=$(echo "$HTTP_BODY" | jq -r ".[] | select(.id == \"${char_name}\") | .id")
    if [ "$found" = "$char_name" ]; then
        pass "Character '${char_name}' in list"
    else
        fail "Character '${char_name}' in list" "not found"
    fi
done

# =============================================================================
# 4. Get Character Detail
# =============================================================================
section "4. Get Character Detail"
do_request GET /characters/ruffy
assert_status "GET /characters/ruffy" 200 "$HTTP_STATUS"
assert_json "Character ID" ".id" "ruffy" "$HTTP_BODY"
assert_json "Spec is V2" ".spec" "chara_card_v2" "$HTTP_BODY"
assert_json "Character name" ".data.name" "Monkey D. Ruffy" "$HTTP_BODY"
assert_json "Has world reference" ".data.extensions.world" "grand-line" "$HTTP_BODY"

# =============================================================================
# 5. Upload Lorebooks
# =============================================================================
section "5. Upload Lorebooks"
for lore_file in grand-line.json devil-fruits.json factions.json; do
    lore_name="${lore_file%.json}"
    do_upload /lore/upload "${ASSETS_DIR}/${lore_file}"
    if assert_status "Upload ${lore_name}" 201 "$HTTP_STATUS"; then
        UPLOADED_LORE+=("$lore_name")
        entry_count=$(echo "$HTTP_BODY" | jq -r '.entry_count')
        pass "  ${lore_name}: ${entry_count} entries"
    fi
done

# =============================================================================
# 6. List Lorebooks
# =============================================================================
section "6. List Lorebooks"
do_request GET /lore
assert_status "GET /lore" 200 "$HTTP_STATUS"
assert_json_gte "At least 3 lorebooks" ". | length" 3 "$HTTP_BODY"

for lore_name in grand-line devil-fruits factions; do
    found=$(echo "$HTTP_BODY" | jq -r ".[] | select(.id == \"${lore_name}\") | .id")
    if [ "$found" = "$lore_name" ]; then
        pass "Lorebook '${lore_name}' in list"
    else
        fail "Lorebook '${lore_name}' in list" "not found"
    fi
done

# =============================================================================
# 7. Get Lorebook Detail
# =============================================================================
section "7. Get Lorebook Detail"
do_request GET /lore/grand-line
assert_status "GET /lore/grand-line" 200 "$HTTP_STATUS"
assert_json "Lorebook ID" ".id" "grand-line" "$HTTP_BODY"

entry_count=$(echo "$HTTP_BODY" | jq '.entries | length')
if [ "$entry_count" -ge 6 ] 2>/dev/null; then
    pass "Grand Line has $entry_count entries (>= 6)"
else
    fail "Grand Line entry count" "expected >= 6, got $entry_count"
fi

# =============================================================================
# 8-10. Chat with Characters (requires LLM)
# =============================================================================
section "8. Chat with Ruffy (LLM required)"

# Test if LLM is available by checking /v1/models
do_request GET /v1/models
if [ "$HTTP_STATUS" != "200" ]; then
    LLM_AVAILABLE=false
    skip "Models endpoint returned $HTTP_STATUS — skipping chat tests"
else
    model_count=$(echo "$HTTP_BODY" | jq '.data | length' 2>/dev/null || echo "0")
    if [ "$model_count" -eq 0 ]; then
        LLM_AVAILABLE=false
        skip "No models available — skipping chat tests"
    else
        FIRST_MODEL=$(echo "$HTTP_BODY" | jq -r '.data[0].id')
        pass "LLM available: ${FIRST_MODEL}"
    fi
fi

RUFFY_SESSION_ID=""

if [ "$LLM_AVAILABLE" = true ]; then
    # First message to Ruffy — creates a session
    do_request POST "/v1/characters/${UUID_ruffy}/chat/completions" \
        -H "Content-Type: application/json" \
        -d "{
            \"messages\": [{\"role\": \"user\", \"content\": \"Hey! I heard you want to be King of the Buccaneers. What's that about?\"}],
            \"model\": \"${FIRST_MODEL}\",
            \"max_tokens\": 200,
            \"temperature\": 0.8,
            \"user_name\": \"TestUser\"
        }"

    if [ "$HTTP_STATUS" = "200" ]; then
        pass "Chat with Ruffy — first message"
        RUFFY_SESSION_ID=$(echo "$HTTP_BODY" | jq -r '.rpbot.session_id // empty')
        if [ -n "$RUFFY_SESSION_ID" ]; then
            pass "Session ID returned: ${RUFFY_SESSION_ID:0:8}..."
            SESSION_IDS+=("$RUFFY_SESSION_ID")
        else
            fail "Session ID" "not found in response"
        fi

        assistant_msg=$(echo "$HTTP_BODY" | jq -r '.choices[0].message.content // empty')
        if [ -n "$assistant_msg" ]; then
            pass "Got assistant response (${#assistant_msg} chars)"
        else
            fail "Assistant response" "empty"
        fi
    else
        fail "Chat with Ruffy" "HTTP $HTTP_STATUS"
        echo "$HTTP_BODY" | jq . 2>/dev/null || echo "$HTTP_BODY"
    fi

    # --- 9. Continue conversation ---
    section "9. Continue Conversation with Ruffy"
    if [ -n "$RUFFY_SESSION_ID" ]; then
        do_request POST "/v1/characters/${UUID_ruffy}/chat/completions" \
            -H "Content-Type: application/json" \
            -d "{
                \"messages\": [{\"role\": \"user\", \"content\": \"Tell me about your crew! Who's your swordsman?\"}],
                \"model\": \"${FIRST_MODEL}\",
                \"max_tokens\": 200,
                \"temperature\": 0.8,
                \"user_name\": \"TestUser\",
                \"session_id\": \"${RUFFY_SESSION_ID}\"
            }"

        if [ "$HTTP_STATUS" = "200" ]; then
            pass "Continued conversation"
            returned_sid=$(echo "$HTTP_BODY" | jq -r '.rpbot.session_id // empty')
            if [ "$returned_sid" = "$RUFFY_SESSION_ID" ]; then
                pass "Same session ID returned"
            else
                fail "Session continuity" "expected $RUFFY_SESSION_ID, got $returned_sid"
            fi
        else
            fail "Continue conversation" "HTTP $HTTP_STATUS"
        fi
    else
        skip "Continue conversation (no session from step 8)"
    fi

    # --- 10. Chat with lore_ids ---
    section "10. Chat with Lore IDs"
    do_request POST "/v1/characters/${UUID_ruffy}/chat/completions" \
        -H "Content-Type: application/json" \
        -d "{
            \"messages\": [{\"role\": \"user\", \"content\": \"What do you know about Devil Fruits? Especially that Rubber-Rubber thing you ate?\"}],
            \"model\": \"${FIRST_MODEL}\",
            \"max_tokens\": 200,
            \"temperature\": 0.8,
            \"user_name\": \"TestUser\",
            \"session_id\": \"${RUFFY_SESSION_ID}\",
            \"lore_ids\": [\"devil-fruits\"]
        }"

    if [ "$HTTP_STATUS" = "200" ]; then
        pass "Chat with lore_ids injection"
    else
        fail "Chat with lore_ids" "HTTP $HTTP_STATUS"
    fi
else
    skip "Chat with Ruffy (no LLM)"
    section "9. Continue Conversation with Ruffy"
    skip "Continue conversation (no LLM)"
    section "10. Chat with Lore IDs"
    skip "Chat with lore_ids (no LLM)"
fi

# =============================================================================
# 11. List Sessions
# =============================================================================
section "11. List Sessions"
do_request GET /v1/sessions
assert_status "GET /v1/sessions" 200 "$HTTP_STATUS"

if [ "$LLM_AVAILABLE" = true ] && [ -n "$RUFFY_SESSION_ID" ]; then
    found=$(echo "$HTTP_BODY" | jq -r ".[] | select(.id == \"${RUFFY_SESSION_ID}\") | .id")
    if [ "$found" = "$RUFFY_SESSION_ID" ]; then
        pass "Ruffy's session in list"
    else
        fail "Ruffy's session in list" "not found"
    fi
else
    skip "Session list verification (no chat was performed)"
fi

# =============================================================================
# 12. Get Session Detail
# =============================================================================
section "12. Get Session Detail"
if [ "$LLM_AVAILABLE" = true ] && [ -n "$RUFFY_SESSION_ID" ]; then
    do_request GET "/v1/sessions/${RUFFY_SESSION_ID}"
    assert_status "GET session detail" 200 "$HTTP_STATUS"
    assert_json "Session character ID" ".character_id" "ruffy" "$HTTP_BODY"

    msg_count=$(echo "$HTTP_BODY" | jq '.messages | length' 2>/dev/null || echo "0")
    if [ "$msg_count" -ge 4 ] 2>/dev/null; then
        pass "Session has $msg_count messages (>= 4 expected from 2 exchanges)"
    else
        # At least some messages
        if [ "$msg_count" -ge 2 ] 2>/dev/null; then
            pass "Session has $msg_count messages"
        else
            fail "Session messages" "expected >= 2, got $msg_count"
        fi
    fi
else
    skip "Get session detail (no chat was performed)"
fi

# =============================================================================
# 13. Reset Session (DELETE)
# =============================================================================
section "13. Reset Session"
if [ "$LLM_AVAILABLE" = true ] && [ -n "$RUFFY_SESSION_ID" ]; then
    do_request DELETE "/v1/sessions/${RUFFY_SESSION_ID}"
    assert_status "DELETE session" 200 "$HTTP_STATUS"
    assert_json "Delete status" ".status" "deleted" "$HTTP_BODY"
    # Remove from cleanup list since we already deleted it
    SESSION_IDS=("${SESSION_IDS[@]/$RUFFY_SESSION_ID/}")
else
    skip "Reset session (no chat was performed)"
fi

# =============================================================================
# 14. Verify Session Gone
# =============================================================================
section "14. Verify Session Deleted"
if [ "$LLM_AVAILABLE" = true ] && [ -n "$RUFFY_SESSION_ID" ]; then
    do_request GET "/v1/sessions/${RUFFY_SESSION_ID}"
    assert_status "Session returns 404" 404 "$HTTP_STATUS"
else
    skip "Verify session deleted (no chat was performed)"
fi

# =============================================================================
# 15-16. Chat with Zorro and Nami
# =============================================================================
section "15. Chat with Zorro"
if [ "$LLM_AVAILABLE" = true ]; then
    do_request POST "/v1/characters/${UUID_zorro}/chat/completions" \
        -H "Content-Type: application/json" \
        -d "{
            \"messages\": [{\"role\": \"user\", \"content\": \"Excuse me, can you tell me which way the harbor is?\"}],
            \"model\": \"${FIRST_MODEL}\",
            \"max_tokens\": 200,
            \"temperature\": 0.8,
            \"user_name\": \"TestUser\"
        }"

    if [ "$HTTP_STATUS" = "200" ]; then
        pass "Chat with Zorro"
        ZORRO_SESSION_ID=$(echo "$HTTP_BODY" | jq -r '.rpbot.session_id // empty')
        if [ -n "$ZORRO_SESSION_ID" ]; then
            pass "Zorro session: ${ZORRO_SESSION_ID:0:8}..."
            SESSION_IDS+=("$ZORRO_SESSION_ID")
        fi
    else
        fail "Chat with Zorro" "HTTP $HTTP_STATUS"
    fi
else
    skip "Chat with Zorro (no LLM)"
fi

section "16. Chat with Nami"
if [ "$LLM_AVAILABLE" = true ]; then
    do_request POST "/v1/characters/${UUID_nami}/chat/completions" \
        -H "Content-Type: application/json" \
        -d "{
            \"messages\": [{\"role\": \"user\", \"content\": \"I heard you're good with money. I need a loan.\"}],
            \"model\": \"${FIRST_MODEL}\",
            \"max_tokens\": 200,
            \"temperature\": 0.8,
            \"user_name\": \"TestUser\"
        }"

    if [ "$HTTP_STATUS" = "200" ]; then
        pass "Chat with Nami"
        NAMI_SESSION_ID=$(echo "$HTTP_BODY" | jq -r '.rpbot.session_id // empty')
        if [ -n "$NAMI_SESSION_ID" ]; then
            pass "Nami session: ${NAMI_SESSION_ID:0:8}..."
            SESSION_IDS+=("$NAMI_SESSION_ID")
        fi
    else
        fail "Chat with Nami" "HTTP $HTTP_STATUS"
    fi
else
    skip "Chat with Nami (no LLM)"
fi

# =============================================================================
# 17. Verify Active Sessions
# =============================================================================
section "17. Verify Active Sessions"
if [ "$LLM_AVAILABLE" = true ]; then
    do_request GET /v1/sessions
    assert_status "GET /v1/sessions" 200 "$HTTP_STATUS"

    session_count=$(echo "$HTTP_BODY" | jq '. | length' 2>/dev/null || echo "0")
    # Ruffy's was deleted, so we expect at least Zorro + Nami = 2
    if [ "$session_count" -ge 2 ] 2>/dev/null; then
        pass "At least 2 active sessions (got $session_count)"
    else
        fail "Active session count" "expected >= 2, got $session_count"
    fi
else
    skip "Verify active sessions (no LLM)"
fi

# =============================================================================
# 18. Lorebook Cleanup & Verification
# =============================================================================
section "18. Lorebook Cleanup"
for lore_name in grand-line devil-fruits factions; do
    do_request DELETE "/lore/${lore_name}"
    if [ "$HTTP_STATUS" = "200" ]; then
        pass "DELETE /lore/${lore_name}"
        # Remove from cleanup list
        UPLOADED_LORE=("${UPLOADED_LORE[@]/$lore_name/}")
    else
        fail "DELETE /lore/${lore_name}" "HTTP $HTTP_STATUS"
    fi
done

# Verify they're gone
for lore_name in grand-line devil-fruits factions; do
    do_request GET "/lore/${lore_name}"
    assert_status "GET /lore/${lore_name} → 404" 404 "$HTTP_STATUS"
done

# =============================================================================
# Summary
# =============================================================================
echo ""
echo -e "${BOLD}═══════════════════════════════════════════${RESET}"
echo -e "${BOLD}  Results: ${GREEN}${PASS} passed${RESET}, ${RED}${FAIL} failed${RESET}, ${YELLOW}${SKIP} skipped${RESET}"
echo -e "${BOLD}═══════════════════════════════════════════${RESET}"

if [ "$FAIL" -gt 0 ]; then
    exit 1
fi
