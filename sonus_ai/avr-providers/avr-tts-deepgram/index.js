const express = require('express');
const https = require('https');

const app = express();
app.use(express.json());

const PORT = process.env.PORT || 6012;
const DEEPGRAM_API_KEY = process.env.DEEPGRAM_API_KEY;
const VOICE = process.env.VOICE || 'aura-asteria-en'; // Deepgram Aura voice

// Available Deepgram Aura voices:
// aura-asteria-en (female, warm)
// aura-luna-en (female, soft)
// aura-stella-en (female, professional)
// aura-athena-en (female, British)
// aura-hera-en (female, American)
// aura-orion-en (male, deep)
// aura-arcas-en (male, American)
// aura-perseus-en (male, British)
// aura-angus-en (male, Irish)
// aura-orpheus-en (male, natural)
// aura-helios-en (male, British)
// aura-zeus-en (male, authoritative)

// Health check
app.get('/health', (req, res) => {
  res.json({
    status: 'ok',
    provider: 'deepgram-tts',
    voice: VOICE,
    hasApiKey: !!DEEPGRAM_API_KEY
  });
});

// Main TTS endpoint - Returns raw LINEAR16 PCM at 8kHz for AudioSocket compatibility
app.post('/text-to-speech-stream', async (req, res) => {
  try {
    const { text } = req.body;

    if (!text) {
      return res.status(400).json({ error: 'Text is required' });
    }

    if (!DEEPGRAM_API_KEY) {
      return res.status(500).json({ error: 'DEEPGRAM_API_KEY not configured' });
    }

    console.log(`[Deepgram TTS] Generating audio for: "${text.substring(0, 50)}..."`);

    // Deepgram TTS API endpoint - use mulaw for better telephony compatibility
    const encoding = process.env.ENCODING || 'mulaw';
    const sampleRate = process.env.SAMPLE_RATE || '8000';
    
    const options = {
      hostname: 'api.deepgram.com',
      path: `/v1/speak?model=${VOICE}&encoding=${encoding}&sample_rate=${sampleRate}&container=none`,
      method: 'POST',
      headers: {
        'Authorization': `Token ${DEEPGRAM_API_KEY}`,
        'Content-Type': 'application/json',
      }
    };

    const dgReq = https.request(options, (dgRes) => {
      if (dgRes.statusCode !== 200) {
        let errorBody = '';
        dgRes.on('data', chunk => errorBody += chunk);
        dgRes.on('end', () => {
          console.error(`[Deepgram TTS] API error ${dgRes.statusCode}:`, errorBody);
          res.status(dgRes.statusCode).json({ 
            error: 'Deepgram TTS failed', 
            status: dgRes.statusCode,
            details: errorBody 
          });
        });
        return;
      }

      console.log('[Deepgram TTS] Streaming audio response');
      
      // Stream the audio with volume boost
      res.setHeader('Content-Type', 'application/octet-stream');
      
      const volumeBoost = parseFloat(process.env.VOLUME_BOOST) || 1.5; // 1.5x louder by default
      
      if (encoding === 'linear16' && volumeBoost !== 1.0) {
        // Amplify linear16 audio
        let leftover = Buffer.alloc(0);
        
        dgRes.on('data', (chunk) => {
          // Combine with any leftover byte from previous chunk
          const data = Buffer.concat([leftover, chunk]);
          const evenLength = data.length - (data.length % 2);
          const amplified = Buffer.alloc(evenLength);
          
          for (let i = 0; i < evenLength; i += 2) {
            let sample = data.readInt16LE(i);
            sample = Math.round(sample * volumeBoost);
            // Clamp to prevent clipping
            sample = Math.max(-32768, Math.min(32767, sample));
            amplified.writeInt16LE(sample, i);
          }
          
          // Save any odd byte for next chunk
          leftover = data.length % 2 ? data.slice(evenLength) : Buffer.alloc(0);
          res.write(amplified);
        });
        dgRes.on('end', () => res.end());
      } else {
        dgRes.pipe(res);
      }

      dgRes.on('end', () => {
        console.log('[Deepgram TTS] Stream complete');
      });

      dgRes.on('error', (err) => {
        console.error('[Deepgram TTS] Stream error:', err);
      });
    });

    dgReq.on('error', (error) => {
      console.error('[Deepgram TTS] Request error:', error.message);
      res.status(500).json({
        error: error.message,
        provider: 'deepgram-tts'
      });
    });

    // Send the text to Deepgram
    dgReq.write(JSON.stringify({ text }));
    dgReq.end();

  } catch (error) {
    console.error('[Deepgram TTS] Error:', error.message);
    res.status(500).json({
      error: error.message,
      provider: 'deepgram-tts'
    });
  }
});

// List available voices
app.get('/voices', (req, res) => {
  res.json({
    voices: [
      { id: 'aura-asteria-en', name: 'Asteria', gender: 'female', accent: 'American', style: 'warm' },
      { id: 'aura-luna-en', name: 'Luna', gender: 'female', accent: 'American', style: 'soft' },
      { id: 'aura-stella-en', name: 'Stella', gender: 'female', accent: 'American', style: 'professional' },
      { id: 'aura-athena-en', name: 'Athena', gender: 'female', accent: 'British', style: 'professional' },
      { id: 'aura-hera-en', name: 'Hera', gender: 'female', accent: 'American', style: 'natural' },
      { id: 'aura-orion-en', name: 'Orion', gender: 'male', accent: 'American', style: 'deep' },
      { id: 'aura-arcas-en', name: 'Arcas', gender: 'male', accent: 'American', style: 'natural' },
      { id: 'aura-perseus-en', name: 'Perseus', gender: 'male', accent: 'British', style: 'natural' },
      { id: 'aura-angus-en', name: 'Angus', gender: 'male', accent: 'Irish', style: 'natural' },
      { id: 'aura-orpheus-en', name: 'Orpheus', gender: 'male', accent: 'American', style: 'natural' },
      { id: 'aura-helios-en', name: 'Helios', gender: 'male', accent: 'British', style: 'natural' },
      { id: 'aura-zeus-en', name: 'Zeus', gender: 'male', accent: 'American', style: 'authoritative' }
    ]
  });
});

app.listen(PORT, '0.0.0.0', () => {
  console.log(`[Deepgram TTS Provider] Running on port ${PORT}`);
  console.log(`[Deepgram TTS] Voice: ${VOICE}`);
  console.log(`[Deepgram TTS] API Key: ${DEEPGRAM_API_KEY ? 'configured' : 'MISSING!'}`);
});
