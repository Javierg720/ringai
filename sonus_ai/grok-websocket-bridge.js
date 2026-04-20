/**
 * WebSocket-to-WebRTC Bridge for Grok Voice Integration
 * 
 * This server bridges between:
 * - WebSocket connections from the Sonus AI website (expecting base64 MP3 audio)
 * - WebRTC connections to the Grok voice backend (using PCM audio)
 */

const WebSocket = require('ws');
const express = require('express');
const http = require('http');
const { RTCPeerConnection, RTCSessionDescription, RTCIceCandidate } = require('wrtc');
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');

// Configuration
const BRIDGE_PORT = process.env.BRIDGE_PORT || 8765;
const GROK_BACKEND_URL = process.env.GROK_BACKEND_URL || 'wss://3.151.198.109:8000/rtc';
// SECURITY: loaded from environment (see sonus_ai/.env.template)
const GROK_API_KEY = process.env.XAI_API_KEY;
if (!GROK_API_KEY) {
    console.error('Missing required environment variable: XAI_API_KEY');
    process.exit(1);
}

// Create Express app and HTTP server
const app = express();
const server = http.createServer(app);

// WebSocket server for website connections
const wss = new WebSocket.Server({ server });

// Active connections map
const connections = new Map();

/**
 * Convert MP3 base64 to PCM for WebRTC
 */
function mp3ToPcm(base64Audio) {
    return new Promise((resolve, reject) => {
        // Decode base64 to buffer
        const audioBuffer = Buffer.from(base64Audio, 'base64');
        
        // Use FFmpeg to convert MP3 to PCM
        const ffmpeg = spawn('ffmpeg', [
            '-i', 'pipe:0',
            '-f', 's16le',
            '-ar', '16000',
            '-ac', '1',
            '-acodec', 'pcm_s16le',
            'pipe:1'
        ]);
        
        let pcmData = [];
        
        ffmpeg.stdout.on('data', (chunk) => {
            pcmData.push(chunk);
        });
        
        ffmpeg.on('close', (code) => {
            if (code === 0) {
                resolve(Buffer.concat(pcmData));
            } else {
                reject(new Error(`FFmpeg exited with code ${code}`));
            }
        });
        
        ffmpeg.on('error', reject);
        ffmpeg.stdin.write(audioBuffer);
        ffmpeg.stdin.end();
    });
}

/**
 * Convert PCM to MP3 base64 for website
 */
function pcmToMp3Base64(pcmBuffer) {
    return new Promise((resolve, reject) => {
        const ffmpeg = spawn('ffmpeg', [
            '-f', 's16le',
            '-ar', '16000',
            '-ac', '1',
            '-i', 'pipe:0',
            '-f', 'mp3',
            '-ab', '128k',
            'pipe:1'
        ]);
        
        let mp3Data = [];
        
        ffmpeg.stdout.on('data', (chunk) => {
            mp3Data.push(chunk);
        });
        
        ffmpeg.on('close', (code) => {
            if (code === 0) {
                const mp3Buffer = Buffer.concat(mp3Data);
                resolve(mp3Buffer.toString('base64'));
            } else {
                reject(new Error(`FFmpeg exited with code ${code}`));
            }
        });
        
        ffmpeg.on('error', reject);
        ffmpeg.stdin.write(pcmBuffer);
        ffmpeg.stdin.end();
    });
}

/**
 * Create WebRTC connection to Grok backend
 */
async function createGrokConnection(connectionId) {
    const connection = connections.get(connectionId);
    if (!connection) return;
    
    try {
        // Create peer connection
        const pc = new RTCPeerConnection({
            iceServers: [{ urls: 'stun:stun.l.google.com:19302' }]
        });
        
        connection.peerConnection = pc;
        
        // Create data channel for messages
        const dataChannel = pc.createDataChannel('messages');
        connection.dataChannel = dataChannel;
        
        dataChannel.onopen = () => {
            console.log(`[${connectionId}] Data channel opened`);
        };
        
        dataChannel.onmessage = (event) => {
            // Forward messages to WebSocket client
            if (connection.websocket.readyState === WebSocket.OPEN) {
                connection.websocket.send(JSON.stringify({
                    type: 'message',
                    data: event.data
                }));
            }
        };
        
        // Handle incoming audio track
        pc.ontrack = (event) => {
            console.log(`[${connectionId}] Received audio track from Grok`);
            const track = event.track;
            
            // Create audio processor to capture PCM data
            const audioContext = new (require('web-audio-api').AudioContext)();
            const source = audioContext.createMediaStreamSource(event.streams[0]);
            const processor = audioContext.createScriptProcessor(4096, 1, 1);
            
            processor.onaudioprocess = async (e) => {
                const inputData = e.inputBuffer.getChannelData(0);
                const pcmBuffer = Buffer.from(inputData.buffer);
                
                try {
                    // Convert PCM to MP3 base64
                    const mp3Base64 = await pcmToMp3Base64(pcmBuffer);
                    
                    // Send to WebSocket client
                    if (connection.websocket.readyState === WebSocket.OPEN) {
                        connection.websocket.send(JSON.stringify({
                            type: 'audio',
                            data: mp3Base64
                        }));
                    }
                } catch (error) {
                    console.error(`[${connectionId}] Audio conversion error:`, error);
                }
            };
            
            source.connect(processor);
            processor.connect(audioContext.destination);
        };
        
        // Connect to Grok backend via WebSocket for signaling
        const grokWs = new WebSocket(GROK_BACKEND_URL, {
            headers: {
                'Authorization': `Bearer ${GROK_API_KEY}`
            },
            rejectUnauthorized: false // For self-signed certificates
        });
        
        connection.grokWebSocket = grokWs;
        
        grokWs.on('open', async () => {
            console.log(`[${connectionId}] Connected to Grok backend`);
            
            // Create offer
            const offer = await pc.createOffer();
            await pc.setLocalDescription(offer);
            
            // Send offer to Grok
            grokWs.send(JSON.stringify({
                type: 'offer',
                sdp: offer.sdp
            }));
        });
        
        grokWs.on('message', async (data) => {
            const message = JSON.parse(data.toString());
            
            if (message.type === 'answer') {
                // Set remote description
                await pc.setRemoteDescription(new RTCSessionDescription({
                    type: 'answer',
                    sdp: message.sdp
                }));
            } else if (message.type === 'ice-candidate') {
                // Add ICE candidate
                await pc.addIceCandidate(new RTCIceCandidate(message.candidate));
            }
        });
        
        grokWs.on('error', (error) => {
            console.error(`[${connectionId}] Grok WebSocket error:`, error);
        });
        
        grokWs.on('close', () => {
            console.log(`[${connectionId}] Grok WebSocket closed`);
            cleanupConnection(connectionId);
        });
        
    } catch (error) {
        console.error(`[${connectionId}] Failed to create Grok connection:`, error);
        cleanupConnection(connectionId);
    }
}

/**
 * Cleanup connection resources
 */
function cleanupConnection(connectionId) {
    const connection = connections.get(connectionId);
    if (!connection) return;
    
    // Close WebRTC connection
    if (connection.peerConnection) {
        connection.peerConnection.close();
    }
    
    // Close Grok WebSocket
    if (connection.grokWebSocket) {
        connection.grokWebSocket.close();
    }
    
    // Close client WebSocket
    if (connection.websocket && connection.websocket.readyState === WebSocket.OPEN) {
        connection.websocket.close();
    }
    
    // Remove from connections map
    connections.delete(connectionId);
    console.log(`[${connectionId}] Connection cleaned up`);
}

// Handle WebSocket connections from website
wss.on('connection', (ws) => {
    const connectionId = Date.now().toString();
    console.log(`[${connectionId}] New WebSocket connection from website`);
    
    // Store connection info
    connections.set(connectionId, {
        websocket: ws,
        peerConnection: null,
        dataChannel: null,
        grokWebSocket: null,
        audioTrack: null
    });
    
    // Create WebRTC connection to Grok
    createGrokConnection(connectionId);
    
    // Handle messages from website
    ws.on('message', async (message) => {
        try {
            const data = JSON.parse(message.toString());
            const connection = connections.get(connectionId);
            
            if (!connection) {
                console.error(`[${connectionId}] Connection not found`);
                return;
            }
            
            switch (data.type) {
                case 'audio':
                    // Convert MP3 base64 to PCM and send via WebRTC
                    if (connection.dataChannel && connection.dataChannel.readyState === 'open') {
                        try {
                            const pcmBuffer = await mp3ToPcm(data.data);
                            // Send PCM data through data channel
                            connection.dataChannel.send(pcmBuffer);
                        } catch (error) {
                            console.error(`[${connectionId}] Audio conversion error:`, error);
                        }
                    }
                    break;
                    
                case 'message':
                    // Forward text messages
                    if (connection.dataChannel && connection.dataChannel.readyState === 'open') {
                        connection.dataChannel.send(JSON.stringify({
                            type: 'message',
                            content: data.content
                        }));
                    }
                    break;
                    
                case 'stop':
                    // Stop the session
                    cleanupConnection(connectionId);
                    break;
                    
                default:
                    console.log(`[${connectionId}] Unknown message type: ${data.type}`);
            }
        } catch (error) {
            console.error(`[${connectionId}] Error handling message:`, error);
        }
    });
    
    // Handle WebSocket close
    ws.on('close', () => {
        console.log(`[${connectionId}] WebSocket closed by client`);
        cleanupConnection(connectionId);
    });
    
    // Handle WebSocket error
    ws.on('error', (error) => {
        console.error(`[${connectionId}] WebSocket error:`, error);
        cleanupConnection(connectionId);
    });
});

// Health check endpoint
app.get('/health', (req, res) => {
    res.json({
        status: 'ok',
        connections: connections.size,
        timestamp: new Date().toISOString()
    });
});

// Start server
server.listen(BRIDGE_PORT, () => {
    console.log(`WebSocket-to-WebRTC Bridge Server running on port ${BRIDGE_PORT}`);
    console.log(`Grok Backend URL: ${GROK_BACKEND_URL}`);
    console.log(`Active connections: ${connections.size}`);
});

// Graceful shutdown
process.on('SIGINT', () => {
    console.log('\nShutting down bridge server...');
    
    // Close all connections
    for (const [connectionId] of connections) {
        cleanupConnection(connectionId);
    }
    
    // Close server
    server.close(() => {
        console.log('Bridge server shut down');
        process.exit(0);
    });
});