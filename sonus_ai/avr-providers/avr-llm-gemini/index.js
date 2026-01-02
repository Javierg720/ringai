const express = require('express');

const app = express();
app.use(express.json());

const PORT = process.env.PORT || 6003;
const VERTEX_API_KEY = process.env.VERTEX_API_KEY;
const PROJECT_ID = process.env.GOOGLE_PROJECT_ID || 'nice-theory-480419-c8';
const LOCATION = process.env.GOOGLE_LOCATION || 'us-central1';
const MODEL = process.env.GEMINI_MODEL || 'gemini-2.0-flash-001';
const TEMPERATURE = parseFloat(process.env.TEMPERATURE || '0.7');
const MAX_TOKENS = parseInt(process.env.MAX_TOKENS || '150');

// Sonus API URL for fetching dynamic agent configs
const SONUS_API_URL = process.env.SONUS_API_URL || 'http://host.docker.internal:8000';

const DEFAULT_SYSTEM_PROMPT = process.env.SYSTEM_PROMPT || 'You are a helpful assistant. Keep responses brief and conversational since this is a phone call.';

// Vertex AI Express endpoint
const VERTEX_URL = `https://${LOCATION}-aiplatform.googleapis.com/v1/projects/${PROJECT_ID}/locations/${LOCATION}/publishers/google/models/${MODEL}:generateContent`;

console.log(`[Gemini Vertex] API Key: ${VERTEX_API_KEY ? 'configured' : 'MISSING!'}`);
console.log(`[Gemini Vertex] Endpoint: ${VERTEX_URL}`);

// Cache for agent configs (TTL 5 minutes)
const configCache = new Map();
const CONFIG_CACHE_TTL = 5 * 60 * 1000;

// Fetch agent config from Sonus API
async function fetchAgentConfig(callId, extension = '9092') {
  const cacheKey = callId || extension;
  const cached = configCache.get(cacheKey);
  if (cached && Date.now() - cached.timestamp < CONFIG_CACHE_TTL) {
    console.log(`[Gemini Vertex] Using cached config for ${cacheKey}`);
    return cached.config;
  }

  // Try /avr/config/{callId} first
  try {
    const response = await fetch(`${SONUS_API_URL}/avr/config/${callId}`);
    if (response.ok) {
      const config = await response.json();
      // Check if config was actually found (not default)
      if (config.found) {
        configCache.set(cacheKey, { config, timestamp: Date.now() });
        console.log(`[Gemini Vertex] Fetched config for call ${callId}: agent=${config.agent_name || 'default'}`);
        return config;
      }
    }
  } catch (error) {
    console.log(`[Gemini Vertex] Failed to fetch call config for ${callId}: ${error.message}`);
  }

  // Fallback: try /api/avr/bot/{extension} for webphone settings
  try {
    const response = await fetch(`${SONUS_API_URL}/api/avr/bot/${extension}`);
    if (response.ok) {
      const config = await response.json();
      // Convert to expected format
      const normalizedConfig = {
        found: true,
        systemPrompt: config.system_prompt || config.systemPrompt,
        voice: config.voice,
        temperature: config.temperature,
        agent_name: `Webphone Bot ${extension}`
      };
      configCache.set(cacheKey, { config: normalizedConfig, timestamp: Date.now() });
      console.log(`[Gemini Vertex] Fetched webphone config for extension ${extension}: voice=${config.voice}`);
      return normalizedConfig;
    }
  } catch (error) {
    console.log(`[Gemini Vertex] Failed to fetch webphone config for ${extension}: ${error.message}`);
  }

  return null;
}

// Clean up old cache entries periodically
setInterval(() => {
  const now = Date.now();
  for (const [key, value] of configCache.entries()) {
    if (now - value.timestamp > CONFIG_CACHE_TTL) {
      configCache.delete(key);
    }
  }
}, 60 * 1000);

// Health check
app.get('/health', (req, res) => {
  res.json({
    status: VERTEX_API_KEY ? 'ok' : 'error',
    provider: 'gemini-vertex-express',
    model: MODEL,
    project: PROJECT_ID,
    location: LOCATION,
    sonusApiUrl: SONUS_API_URL,
    cachedConfigs: configCache.size
  });
});

// AVR /prompt-stream endpoint (compatible with AVR bot)
app.post('/prompt-stream', async (req, res) => {
  try {
    const { messages = [], systemPrompt, sessionId, callId, extension } = req.body;

    // Try to get call ID from various sources
    const effectiveCallId = callId || sessionId || req.headers['x-call-id'];
    
    // Try to extract extension from callId (format: audiosocket-9092-xxx or similar)
    let effectiveExtension = extension || req.headers['x-extension'] || '9092';
    if (effectiveCallId && effectiveCallId.includes('-')) {
      const parts = effectiveCallId.split('-');
      // Look for a 4-digit number that could be an extension
      for (const part of parts) {
        if (/^90\d{2}$/.test(part)) {
          effectiveExtension = part;
          break;
        }
      }
    }

    // Fetch dynamic config - try call ID first, then extension
    let finalSystemPrompt = systemPrompt || DEFAULT_SYSTEM_PROMPT;
    let effectiveTemp = TEMPERATURE;

    // Always try to fetch config, using extension as fallback
    const dynamicConfig = await fetchAgentConfig(effectiveCallId || 'default', effectiveExtension);
    if (dynamicConfig && dynamicConfig.found) {
      finalSystemPrompt = dynamicConfig.systemPrompt || finalSystemPrompt;
      effectiveTemp = dynamicConfig.temperature || effectiveTemp;
      console.log(`[Gemini Vertex] Using dynamic config for ext=${effectiveExtension}, callId=${effectiveCallId}: temp=${effectiveTemp}, prompt_len=${finalSystemPrompt.length}`);
    }

    if (!VERTEX_API_KEY) {
      return res.status(500).json({ error: 'VERTEX_API_KEY not configured' });
    }

    console.log(`[Gemini Vertex] /prompt-stream: ${messages.length} msgs, callId=${effectiveCallId || 'none'}`);

    // Build conversation contents
    const contents = [];
    for (const msg of messages) {
      contents.push({
        role: msg.role === 'user' ? 'user' : 'model',
        parts: [{ text: msg.content }]
      });
    }

    // Build request body
    const requestBody = {
      contents: contents,
      systemInstruction: {
        parts: [{ text: finalSystemPrompt }]
      },
      generationConfig: {
        temperature: effectiveTemp,
        maxOutputTokens: MAX_TOKENS,
      }
    };

    console.log(`[Gemini Vertex] Sending request with ${contents.length} messages`);

    const response = await fetch(`${VERTEX_URL}?key=${VERTEX_API_KEY}`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(requestBody)
    });

    if (!response.ok) {
      const errorText = await response.text();
      console.error(`[Gemini Vertex] API Error ${response.status}: ${errorText}`);
      throw new Error(`Vertex API error: ${response.status} - ${errorText}`);
    }

    const result = await response.json();
    const responseText = result.candidates?.[0]?.content?.parts?.[0]?.text || '';

    console.log(`[Gemini Vertex] Response: ${responseText.substring(0, 100)}...`);

    // Return in AVR expected format
    res.json({ type: 'text', content: responseText });

  } catch (error) {
    console.error('[Gemini Vertex] Error:', error.message);
    
    // Handle rate limits gracefully
    if (error.message.includes('429') || error.message.includes('quota') || error.message.includes('RESOURCE_EXHAUSTED')) {
      return res.status(429).json({ 
        error: 'Rate limit exceeded',
        type: 'text',
        content: "I'm sorry, I'm receiving too many requests right now. Please try again in a moment."
      });
    }
    
    res.status(500).json({ error: error.message });
  }
});

// Streaming endpoint (optional, for future use)
app.post('/prompt-stream-sse', async (req, res) => {
  try {
    const { messages = [], systemPrompt, sessionId, callId } = req.body;

    const effectiveCallId = callId || sessionId || req.headers['x-call-id'];
    let finalSystemPrompt = systemPrompt || DEFAULT_SYSTEM_PROMPT;
    let effectiveTemp = TEMPERATURE;

    if (effectiveCallId) {
      const dynamicConfig = await fetchAgentConfig(effectiveCallId);
      if (dynamicConfig && dynamicConfig.found) {
        finalSystemPrompt = dynamicConfig.systemPrompt || finalSystemPrompt;
        effectiveTemp = dynamicConfig.temperature || effectiveTemp;
      }
    }

    if (!VERTEX_API_KEY) {
      return res.status(500).json({ error: 'VERTEX_API_KEY not configured' });
    }

    res.setHeader('Content-Type', 'text/event-stream');
    res.setHeader('Cache-Control', 'no-cache');
    res.setHeader('Connection', 'keep-alive');

    // Build conversation
    const contents = [];
    for (const msg of messages) {
      contents.push({
        role: msg.role === 'user' ? 'user' : 'model',
        parts: [{ text: msg.content }]
      });
    }

    const requestBody = {
      contents: contents,
      systemInstruction: {
        parts: [{ text: finalSystemPrompt }]
      },
      generationConfig: {
        temperature: effectiveTemp,
        maxOutputTokens: MAX_TOKENS,
      }
    };

    // For streaming, use streamGenerateContent endpoint
    const streamUrl = VERTEX_URL.replace(':generateContent', ':streamGenerateContent');
    
    const response = await fetch(`${streamUrl}?key=${VERTEX_API_KEY}&alt=sse`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(requestBody)
    });

    if (!response.ok) {
      const errorText = await response.text();
      throw new Error(`Vertex API error: ${response.status} - ${errorText}`);
    }

    // Stream the response
    const reader = response.body.getReader();
    const decoder = new TextDecoder();

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      const chunk = decoder.decode(value);
      const lines = chunk.split('\n');

      for (const line of lines) {
        if (line.startsWith('data: ')) {
          try {
            const data = JSON.parse(line.slice(6));
            const text = data.candidates?.[0]?.content?.parts?.[0]?.text;
            if (text) {
              res.write(`data: ${JSON.stringify({ type: 'text', content: text })}\n\n`);
            }
          } catch (e) {
            // Skip malformed JSON
          }
        }
      }
    }

    res.write('data: [DONE]\n\n');
    res.end();

  } catch (error) {
    console.error('[Gemini Vertex] Streaming error:', error.message);
    res.write(`data: ${JSON.stringify({ error: error.message })}\n\n`);
    res.end();
  }
});

app.listen(PORT, '0.0.0.0', () => {
  console.log(`[Gemini Vertex LLM Provider] Running on port ${PORT}`);
  console.log(`[Gemini Vertex] Model: ${MODEL}`);
  console.log(`[Gemini Vertex] Project: ${PROJECT_ID}`);
  console.log(`[Gemini Vertex] Location: ${LOCATION}`);
  console.log(`[Gemini Vertex] Default Temperature: ${TEMPERATURE}`);
  console.log(`[Gemini Vertex] Max Tokens: ${MAX_TOKENS}`);
  console.log(`[Gemini Vertex] Sonus API URL: ${SONUS_API_URL}`);
});
