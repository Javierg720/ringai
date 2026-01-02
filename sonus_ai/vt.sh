#!/bin/bash
# Voice to Text - Simple wrapper
# Usage: ./vt.sh

echo "🎤 Recording for 8 seconds..."
echo "Speak now!"

# Record to temp file
TEMP_FILE=$(mktemp --suffix=.wav)
arecord -f cd -t wav -d 8 -c 1 "$TEMP_FILE" 2>/dev/null

echo "✓ Recording complete!"
echo ""

# Check if GROQ_API_KEY is set
if [ -z "$GROQ_API_KEY" ]; then
    echo "⚠️  GROQ_API_KEY not set. Audio saved at: $TEMP_FILE"
    echo "   Get key at: https://console.groq.com/keys"
    echo "   Then: export GROQ_API_KEY='your-key'"
else
    echo "📝 Transcribing..."
    # Use Groq API
    RESPONSE=$(curl -s -X POST \
        https://api.groq.com/openai/v1/audio/transcriptions \
        -H "Authorization: Bearer $GROQ_API_KEY" \
        -F "file=@$TEMP_FILE" \
        -F "model=whisper-large-v3" \
        -F "response_format=text")

    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "$RESPONSE"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo ""

    # Clean up
    rm -f "$TEMP_FILE"
fi
