#!/usr/bin/env node

// Test Grok API connection
const https = require('https');

// SECURITY: loaded from environment (see sonus_ai/.env.template)
const API_KEY = process.env.XAI_API_KEY;
if (!API_KEY) {
    console.error('Missing required environment variable: XAI_API_KEY');
    process.exit(1);
}

const data = JSON.stringify({
    model: 'grok-3',
    messages: [
        { role: 'system', content: 'You are a helpful assistant. Be concise.' },
        { role: 'user', content: 'Say hello in 5 words or less.' }
    ],
    stream: false,
    temperature: 0.7,
    max_tokens: 50
});

const options = {
    hostname: 'api.x.ai',
    port: 443,
    path: '/v1/chat/completions',
    method: 'POST',
    headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${API_KEY}`,
        'Content-Length': data.length
    }
};

const req = https.request(options, (res) => {
    console.log(`Status: ${res.statusCode}`);
    
    let responseData = '';
    res.on('data', (chunk) => {
        responseData += chunk;
    });
    
    res.on('end', () => {
        try {
            const json = JSON.parse(responseData);
            if (json.choices && json.choices[0]) {
                console.log('Response:', json.choices[0].message.content);
            } else {
                console.log('Full response:', responseData);
            }
        } catch (e) {
            console.error('Parse error:', e);
            console.log('Raw response:', responseData);
        }
    });
});

req.on('error', (e) => {
    console.error('Request error:', e);
});

req.write(data);
req.end();

console.log('Testing Grok API...');