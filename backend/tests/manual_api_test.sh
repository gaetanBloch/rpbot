#!/usr/bin/env bash
# Manual API smoke tests for the OpenAI-compatible endpoints.
# Requires: server running on localhost:8888, LLM server on localhost:1234
#
# Usage:
#   ./backend/tests/manual_api_test.sh
#   RPBOT_URL=http://localhost:9000 ./backend/tests/manual_api_test.sh

set -euo pipefail

BASE="${RPBOT_URL:-http://127.0.0.1:8888}"
PASS=0
FAIL=0
TOTAL=0

# ── Helpers ──────────────────────────────────────────────────────────────────

green() { printf '\033[32m%s\033[0m' "$1"; }
red()   { printf '\033[31m%s\033[0m' "$1"; }
bold()  { printf '\033[1m%s\033[0m' "$1"; }

assert() {
    local name="$1" condition="$2"
    TOTAL=$((TOTAL + 1))
    if eval "$condition" >/dev/null 2>&1; then
        PASS=$((PASS + 1))
        printf '  %-50s %s\n' "$name" "$(green PASS)"
    else
        FAIL=$((FAIL + 1))
        printf '  %-50s %s\n' "$name" "$(red FAIL)"
    fi
}

section() {
    echo ""
    bold "[$1] $2"
    echo ""
}

# ── 1. Health ────────────────────────────────────────────────────────────────

section 1 "Health check"
HEALTH=$(curl -sf "$BASE/health")
assert "GET /health returns 200"         'true'
assert "Response contains status=ok"     'echo "$HEALTH" | grep -q "\"ok\""'

# ── 2. Model list ───────────────────────────────────────────────────────────

section 2 "GET /v1/models — live model list"
MODELS=$(curl -sf "$BASE/v1/models")
assert "GET /v1/models returns 200"      'true'
assert "object is \"list\""              'echo "$MODELS" | python3 -c "import sys,json; assert json.load(sys.stdin)[\"object\"]==\"list\""'
assert "data is a non-empty array"       'echo "$MODELS" | python3 -c "import sys,json; assert len(json.load(sys.stdin)[\"data\"])>0"'
assert "Each entry has object=\"model\"" 'echo "$MODELS" | python3 -c "
import sys,json
for m in json.load(sys.stdin)[\"data\"]:
    assert m[\"object\"]==\"model\", m
    assert \"id\" in m
"'
assert "Extended metadata present"     'echo "$MODELS" | python3 -c "
import sys,json
m = json.load(sys.stdin)[\"data\"][0]
has_meta = any(k in m for k in [\"architecture\",\"quantization\",\"max_context_length\",\"type\"])
assert has_meta, f\"No extended metadata in model: {list(m.keys())}\"
"'

# ── 3. Non-streaming completion ─────────────────────────────────────────────

section 3 "POST /v1/chat/completions — non-streaming"
COMPLETION=$(curl -sf "$BASE/v1/chat/completions" \
    -H "Content-Type: application/json" \
    -d '{"messages":[{"role":"user","content":"Say hello in exactly 5 words."}],"temperature":0.3}')
assert "POST returns 200"               'true'
assert "id starts with chatcmpl-"       'echo "$COMPLETION" | python3 -c "import sys,json; assert json.load(sys.stdin)[\"id\"].startswith(\"chatcmpl-\")"'
assert "object is chat.completion"       'echo "$COMPLETION" | python3 -c "import sys,json; assert json.load(sys.stdin)[\"object\"]==\"chat.completion\""'
assert "created is a positive int"       'echo "$COMPLETION" | python3 -c "import sys,json; assert json.load(sys.stdin)[\"created\"]>0"'
assert "choices[0].message.role=assistant" 'echo "$COMPLETION" | python3 -c "import sys,json; assert json.load(sys.stdin)[\"choices\"][0][\"message\"][\"role\"]==\"assistant\""'
assert "choices[0].finish_reason exists" 'echo "$COMPLETION" | python3 -c "import sys,json; assert json.load(sys.stdin)[\"choices\"][0][\"finish_reason\"] is not None"'
assert "model field present"             'echo "$COMPLETION" | python3 -c "import sys,json; assert len(json.load(sys.stdin)[\"model\"])>0"'

# ── 4. Streaming completion ─────────────────────────────────────────────────

section 4 "POST /v1/chat/completions — streaming"
STREAM=$(curl -sN "$BASE/v1/chat/completions" \
    -H "Content-Type: application/json" \
    -d '{"messages":[{"role":"user","content":"Count from 1 to 3."}],"stream":true}')
assert "Response contains SSE data lines"       'echo "$STREAM" | grep -q "^data: "'
assert "Chunks have object=chat.completion.chunk" 'echo "$STREAM" | grep -q "chat.completion.chunk"'
assert "First data chunk has delta.role"         'echo "$STREAM" | grep "^data: {" | head -1 | python3 -c "
import sys,json
chunk=json.loads(sys.stdin.read().removeprefix(\"data: \"))
assert chunk[\"choices\"][0][\"delta\"].get(\"role\")==\"assistant\"
"'
assert "Stream ends with data: [DONE]"          'echo "$STREAM" | grep -q "\[DONE\]"'
assert "All chunks share the same id"            'echo "$STREAM" | grep "^data: {" | python3 -c "
import sys,json
ids=set()
for line in sys.stdin:
    chunk=json.loads(line.removeprefix(\"data: \"))
    ids.add(chunk[\"id\"])
assert len(ids)==1, f\"found {len(ids)} distinct IDs: {ids}\"
"'
assert "At least one chunk has finish_reason"    'echo "$STREAM" | grep "^data: {" | python3 -c "
import sys,json
found=False
for line in sys.stdin:
    chunk=json.loads(line.removeprefix(\"data: \"))
    if chunk[\"choices\"][0].get(\"finish_reason\"):
        found=True
assert found
"'

# ── 5. Old paths are gone ───────────────────────────────────────────────────

section 5 "Old endpoints return 404"
OLD_MODELS=$(curl -so /dev/null -w "%{http_code}" "$BASE/chat/models")
OLD_CHAT=$(curl -so /dev/null -w "%{http_code}" -X POST "$BASE/chat" \
    -H "Content-Type: application/json" \
    -d '{"messages":[{"role":"user","content":"hi"}]}')
OLD_STREAM=$(curl -so /dev/null -w "%{http_code}" -X POST "$BASE/chat/stream" \
    -H "Content-Type: application/json" \
    -d '{"messages":[{"role":"user","content":"hi"}]}')
assert "GET /chat/models → 404"         '[ "$OLD_MODELS" = "404" ]'
assert "POST /chat → 404"               '[ "$OLD_CHAT" = "404" ]'
assert "POST /chat/stream → 404"        '[ "$OLD_STREAM" = "404" ]'

# ── 6. Validation ───────────────────────────────────────────────────────────

section 6 "Request validation (422)"
V_EMPTY=$(curl -so /dev/null -w "%{http_code}" -X POST "$BASE/v1/chat/completions" \
    -H "Content-Type: application/json" -d '{"messages":[]}')
V_ROLE=$(curl -so /dev/null -w "%{http_code}" -X POST "$BASE/v1/chat/completions" \
    -H "Content-Type: application/json" -d '{"messages":[{"role":"invalid","content":"hi"}]}')
V_CONTENT=$(curl -so /dev/null -w "%{http_code}" -X POST "$BASE/v1/chat/completions" \
    -H "Content-Type: application/json" -d '{"messages":[{"role":"user"}]}')
assert "Empty messages → 422"           '[ "$V_EMPTY" = "422" ]'
assert "Invalid role → 422"             '[ "$V_ROLE" = "422" ]'
assert "Missing content → 422"          '[ "$V_CONTENT" = "422" ]'

# ── 7. Character card + prompt pipeline ─────────────────────────────────────

section 7 "Character card prompt pipeline"
CARD_RESP=$(curl -sf "$BASE/v1/chat/completions" \
    -H "Content-Type: application/json" \
    -d '{
        "messages":[{"role":"user","content":"Who are you? State your name."}],
        "temperature":0.3,
        "user_name":"Traveler",
        "character_card":{
            "spec":"chara_card_v2","spec_version":"2.0",
            "data":{
                "name":"Elara",
                "description":"{{char}} is an elven mage from the Silver Tower.",
                "personality":"Wise, patient, and slightly mischievous.",
                "scenario":"{{user}} has entered the Silver Tower seeking knowledge.",
                "system_prompt":"You are roleplaying as {{char}}. Always refer to yourself as Elara."
            }
        }
    }')
assert "Returns valid OpenAI response"          'echo "$CARD_RESP" | python3 -c "import sys,json; d=json.load(sys.stdin); assert d[\"object\"]==\"chat.completion\""'
assert "character_card not in response"          'echo "$CARD_RESP" | python3 -c "import sys,json; assert \"character_card\" not in json.load(sys.stdin)"'
assert "user_name not in response"               'echo "$CARD_RESP" | python3 -c "import sys,json; assert \"user_name\" not in json.load(sys.stdin)"'
CONTENT=$(echo "$CARD_RESP" | python3 -c "import sys,json; print(json.load(sys.stdin)['choices'][0]['message']['content'])")
assert "Response mentions Elara (pipeline worked)" 'echo "$CONTENT" | grep -iq "elara"'

# ── Report ───────────────────────────────────────────────────────────────────

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
if [ "$FAIL" -eq 0 ]; then
    printf '  %s  %s/%s assertions passed\n' "$(green "ALL PASS")" "$PASS" "$TOTAL"
else
    printf '  %s  %s passed, %s failed (out of %s)\n' "$(red "FAILURES")" "$PASS" "$FAIL" "$TOTAL"
fi
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

exit "$FAIL"
