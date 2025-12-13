const express = require('express');
const { OpenAI } = require('openai');
const app = express();
app.use(express.json());

const GROQ_API_KEY = process.env.GROQ_API_KEY;
const MODEL = process.env.GROQ_MODEL || 'llama-3.3-70b-versatile';
const TEMPERATURE = parseFloat(process.env.TEMPERATURE || '0.6');

const DEFAULT_SYSTEM_PROMPT = process.env.SYSTEM_PROMPT || 'You are a helpful assistant.';

const openai = new OpenAI({
  apiKey: GROQ_API_KEY,
  baseURL: 'https://api.groq.com/openai/v1',
});

// Health check
app.get('/health', (req, res) => {
  res.json({ status: 'ok', provider: 'groq', model: MODEL });
});

// AVR /prompt-stream endpoint
app.post('/prompt-stream', async (req, res) => {
  try {
    const { messages = [], systemPrompt } = req.body;
    const finalSystemPrompt = systemPrompt || DEFAULT_SYSTEM_PROMPT;
    const formattedMessages = [
      { role: 'system', content: finalSystemPrompt },
      ...messages
    ];

    console.log(`[Groq] /prompt-stream with ${messages.length} messages`);

    const completion = await openai.chat.completions.create({
      model: MODEL,
      messages: formattedMessages,
      temperature: TEMPERATURE,
      stream: false
    });

    const responseText = completion.choices[0]?.message?.content || '';
    console.log(`[Groq] Response: ${responseText.substring(0, 50)}...`);

    res.json({ type: 'text', content: responseText });
  } catch (error) {
    console.error('[Groq] Error:', error.message);
    res.status(500).json({ error: error.message });
  }
});

app.listen(6002, () => {
  console.log('[Groq LLM Provider] Running on port 6002');
});
