const express = require('express');
const { OpenAI } = require('openai');
const app = express();
app.use(express.json());

const PORT = process.env.PORT || 6002;
const GROQ_API_KEY = process.env.GROQ_API_KEY;
const MODEL = process.env.GROQ_MODEL || 'llama-3.3-70b-versatile';
const TEMPERATURE = parseFloat(process.env.TEMPERATURE || '0.6');
const MAX_TOKENS = parseInt(process.env.MAX_TOKENS || '150');

// Sonus API URL for fetching dynamic agent configs
const SONUS_API_URL = process.env.SONUS_API_URL || 'http://host.docker.internal:8000';

const DEFAULT_SYSTEM_PROMPT = process.env.SYSTEM_PROMPT ||
  'You are a helpful AI assistant on a phone call. Be concise, natural, and friendly.';

const openai = new OpenAI({
  apiKey: GROQ_API_KEY,
  baseURL: 'https://api.groq.com/openai/v1',
});

// Cache for agent configs (TTL 5 minutes)
const configCache = new Map();
const CONFIG_CACHE_TTL = 5 * 60 * 1000;

// Fetch agent config from Sonus API
async function fetchAgentConfig(callId) {
  // Check cache first
  const cached = configCache.get(callId);
  if (cached && Date.now() - cached.timestamp < CONFIG_CACHE_TTL) {
    console.log(`[Groq] Using cached config for call ${callId}`);
    return cached.config;
  }

  try {
    const response = await fetch(`${SONUS_API_URL}/avr/config/${callId}`);
    if (response.ok) {
      const config = await response.json();
      // Cache the config
      configCache.set(callId, { config, timestamp: Date.now() });
      console.log(`[Groq] Fetched config for call ${callId}: agent=${config.agent_name || 'default'}`);
      return config;
    }
  } catch (error) {
    console.log(`[Groq] Failed to fetch config for ${callId}: ${error.message}`);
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
    status: 'ok',
    provider: 'groq',
    model: MODEL,
    sonusApiUrl: SONUS_API_URL,
    cachedConfigs: configCache.size
  });
});

// AVR /prompt-stream endpoint
app.post('/prompt-stream', async (req, res) => {
  try {
    const { messages = [], systemPrompt, sessionId, callId } = req.body;

    // Try to get call ID from various sources
    const effectiveCallId = callId || sessionId || req.headers['x-call-id'];

    // Fetch dynamic config if we have a call ID
    let dynamicConfig = null;
    let finalSystemPrompt = systemPrompt || DEFAULT_SYSTEM_PROMPT;
    let effectiveTemp = TEMPERATURE;

    if (effectiveCallId) {
      dynamicConfig = await fetchAgentConfig(effectiveCallId);
      if (dynamicConfig && dynamicConfig.found) {
        finalSystemPrompt = dynamicConfig.systemPrompt || finalSystemPrompt;
        effectiveTemp = dynamicConfig.temperature || effectiveTemp;
        console.log(`[Groq] Using dynamic config for ${effectiveCallId}: temp=${effectiveTemp}`);
      }
    }

    const formattedMessages = [
      { role: 'system', content: finalSystemPrompt },
      ...messages
    ];

    console.log(`[Groq] /prompt-stream: ${messages.length} msgs, callId=${effectiveCallId || 'none'}`);

    const completion = await openai.chat.completions.create({
      model: MODEL,
      messages: formattedMessages,
      temperature: effectiveTemp,
      max_tokens: MAX_TOKENS,
      stream: false
    });

    const responseText = completion.choices[0]?.message?.content || '';
    console.log(`[Groq] Response: ${responseText.substring(0, 80)}...`);

    res.json({ type: 'text', content: responseText });
  } catch (error) {
    console.error('[Groq] Error:', error.message);
    res.status(500).json({ error: error.message });
  }
});

// Streaming endpoint for future use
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

    res.setHeader('Content-Type', 'text/event-stream');
    res.setHeader('Cache-Control', 'no-cache');
    res.setHeader('Connection', 'keep-alive');

    const formattedMessages = [
      { role: 'system', content: finalSystemPrompt },
      ...messages
    ];

    const stream = await openai.chat.completions.create({
      model: MODEL,
      messages: formattedMessages,
      temperature: effectiveTemp,
      max_tokens: MAX_TOKENS,
      stream: true
    });

    for await (const chunk of stream) {
      const content = chunk.choices[0]?.delta?.content;
      if (content) {
        res.write(`data: ${JSON.stringify({ type: 'text', content })}\n\n`);
      }
    }

    res.write('data: [DONE]\n\n');
    res.end();
  } catch (error) {
    console.error('[Groq] Streaming error:', error.message);
    res.write(`data: ${JSON.stringify({ error: error.message })}\n\n`);
    res.end();
  }
});

app.listen(PORT, '0.0.0.0', () => {
  console.log(`[Groq LLM Provider] Running on port ${PORT}`);
  console.log(`[Groq] Model: ${MODEL}`);
  console.log(`[Groq] Default Temperature: ${TEMPERATURE}`);
  console.log(`[Groq] Sonus API URL: ${SONUS_API_URL}`);
});
