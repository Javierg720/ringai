"""
WebRTC Softphone Component for NeuralSync
Generates jsSIP-based WebRTC softphone HTML/JS for embedding in Streamlit
"""

from typing import Optional


def get_webphone_bar_css() -> str:
    """
    Returns CSS for the persistent bottom bar with iOS 18.2 styling.

    Returns:
        str: CSS string for the webphone bar
    """
    return """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap');

        .webphone-bar {
            position: fixed;
            bottom: 0;
            left: 0;
            right: 0;
            height: 84px;
            background: rgba(28, 28, 30, 0.85);
            backdrop-filter: blur(20px) saturate(180%);
            -webkit-backdrop-filter: blur(20px) saturate(180%);
            border-top: 0.5px solid rgba(255, 255, 255, 0.1);
            z-index: 9999;
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 0 24px;
            font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Inter', sans-serif;
            box-shadow: 0 -2px 20px rgba(0, 0, 0, 0.3);
        }

        .webphone-status {
            display: flex;
            align-items: center;
            gap: 12px;
        }

        .status-dot {
            width: 10px;
            height: 10px;
            border-radius: 50%;
            transition: all 0.3s ease;
        }

        .status-dot.disconnected {
            background: #8E8E93;
            box-shadow: 0 0 8px rgba(142, 142, 147, 0.5);
        }

        .status-dot.connecting {
            background: #FF9500;
            box-shadow: 0 0 8px rgba(255, 149, 0, 0.5);
            animation: pulse 1.5s ease-in-out infinite;
        }

        .status-dot.registered {
            background: #34C759;
            box-shadow: 0 0 8px rgba(52, 199, 89, 0.5);
        }

        .status-dot.in-call {
            background: #0A84FF;
            box-shadow: 0 0 8px rgba(10, 132, 255, 0.5);
            animation: pulse 1.5s ease-in-out infinite;
        }

        .status-dot.error {
            background: #FF3B30;
            box-shadow: 0 0 8px rgba(255, 59, 48, 0.5);
        }

        .status-text {
            color: rgba(255, 255, 255, 0.9);
            font-size: 15px;
            font-weight: 500;
            letter-spacing: -0.24px;
        }

        .status-subtext {
            color: rgba(255, 255, 255, 0.6);
            font-size: 13px;
            font-weight: 400;
            margin-left: 8px;
        }

        .webphone-controls {
            display: flex;
            align-items: center;
            gap: 12px;
        }

        .webphone-button {
            width: 52px;
            height: 52px;
            border-radius: 50%;
            border: none;
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
            transition: all 0.2s ease;
            font-size: 20px;
            font-weight: 600;
        }

        .webphone-button:active {
            transform: scale(0.95);
        }

        .hangup-button {
            background: linear-gradient(135deg, #FF3B30 0%, #D70015 100%);
            color: white;
            box-shadow: 0 4px 16px rgba(255, 59, 48, 0.4);
        }

        .hangup-button:hover {
            box-shadow: 0 6px 20px rgba(255, 59, 48, 0.5);
        }

        .hangup-button:disabled {
            background: rgba(142, 142, 147, 0.3);
            color: rgba(255, 255, 255, 0.3);
            cursor: not-allowed;
            box-shadow: none;
        }

        .action-button {
            background: rgba(255, 255, 255, 0.1);
            color: rgba(255, 255, 255, 0.9);
            font-size: 13px;
            font-weight: 500;
            padding: 0 16px;
            height: 36px;
            border-radius: 18px;
            width: auto;
        }

        .action-button:hover {
            background: rgba(255, 255, 255, 0.15);
        }

        .action-button:disabled {
            background: rgba(255, 255, 255, 0.05);
            color: rgba(255, 255, 255, 0.3);
            cursor: not-allowed;
        }

        @keyframes pulse {
            0%, 100% {
                opacity: 1;
            }
            50% {
                opacity: 0.5;
            }
        }

        .call-info {
            display: flex;
            flex-direction: column;
            gap: 2px;
        }

        .caller-id {
            color: rgba(255, 255, 255, 0.9);
            font-size: 15px;
            font-weight: 600;
        }

        .call-duration {
            color: rgba(255, 255, 255, 0.6);
            font-size: 13px;
            font-weight: 400;
        }
    </style>
    """


def get_webphone_html(
    ws_url: str,
    extension: str,
    password: str,
    display_name: Optional[str] = None,
    enable_listen: bool = True,
    enable_whisper: bool = True,
    enable_takeover: bool = True
) -> str:
    """
    Generates complete HTML with embedded jsSIP for WebRTC softphone.

    Args:
        ws_url: WebSocket URL for Asterisk PJSIP (e.g., 'wss://host:8089/ws')
        extension: SIP extension number
        password: SIP password
        display_name: Optional display name for the extension
        enable_listen: Enable listen action button
        enable_whisper: Enable whisper action button
        enable_takeover: Enable takeover action button

    Returns:
        str: Complete HTML string ready for st.components.v1.html()
    """
    display_name = display_name or f"Extension {extension}"

    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <script src="https://cdn.jsdelivr.net/npm/jssip@3.10.1/dist/jssip.min.js"></script>
        {get_webphone_bar_css()}
    </head>
    <body>
        <div class="webphone-bar">
            <div class="webphone-status">
                <div class="status-dot disconnected" id="statusDot"></div>
                <div class="call-info" id="callInfo">
                    <span class="status-text" id="statusText">Connecting...</span>
                    <span class="call-duration" id="callDuration" style="display: none;"></span>
                </div>
            </div>

            <div class="webphone-controls">
                {'<button class="webphone-button action-button" id="listenBtn" disabled>Listen</button>' if enable_listen else ''}
                {'<button class="webphone-button action-button" id="whisperBtn" disabled>Whisper</button>' if enable_whisper else ''}
                {'<button class="webphone-button action-button" id="takeoverBtn" disabled>Takeover</button>' if enable_takeover else ''}
                <button class="webphone-button hangup-button" id="hangupBtn" disabled>
                    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                        <path d="M19.44 13C19.22 13 18.99 12.93 18.77 12.88C18.3245 12.7818 17.8866 12.6515 17.46 12.49C16.9961 12.3212 16.4861 12.33 16.0283 12.5146C15.5704 12.6992 15.1971 13.0466 14.98 13.49L14.76 13.94C13.786 13.3982 12.8616 12.7661 12 12.05C11.2839 11.1916 10.6518 10.2672 10.11 9.29L10.52 9.07C10.9634 8.85292 11.3108 8.47961 11.4954 8.02175C11.68 7.56388 11.6888 7.05391 11.52 6.59C11.3585 6.16344 11.2282 5.72549 11.13 5.28C11.08 5.06 11.04 4.83 11.01 4.6C10.8885 3.93567 10.5196 3.3378 9.97642 2.92276C9.43328 2.50772 8.75481 2.29929 8.07 2.34H5.03C4.63108 2.33667 4.23639 2.42225 3.87363 2.59073C3.51086 2.75921 3.18876 3.00672 2.93083 3.31481C2.6729 3.62291 2.48546 3.98406 2.38215 4.37274C2.27883 4.76142 2.26219 5.16816 2.33 5.57C3.01588 9.68534 4.94571 13.4886 7.85 16.49C10.8513 19.3943 14.6546 21.3241 18.77 22.01C19.1738 22.0783 19.5867 22.0576 19.9812 21.9495C20.3757 21.8413 20.7421 21.6484 21.0547 21.3841C21.3674 21.1198 21.6187 20.7908 21.7912 20.4202C21.9638 20.0496 22.0533 19.6461 22.0533 19.2375V16.2375C22.0369 15.5852 21.8068 14.9579 21.4002 14.4481C20.9937 13.9384 20.4334 13.5741 19.8 13.41C19.6773 13.3816 19.5574 13.3467 19.44 13.31V13Z" fill="currentColor"/>
                    </svg>
                </button>
            </div>
        </div>

        <script>
            // jsSIP Configuration
            const socket = new JsSIP.WebSocketInterface('{ws_url}');
            const configuration = {{
                sockets: [socket],
                uri: 'sip:{extension}@' + new URL('{ws_url}').hostname,
                password: '{password}',
                display_name: '{display_name}',
                session_timers: false,
                register: true,
                register_expires: 600
            }};

            // Initialize UA
            const ua = new JsSIP.UA(configuration);

            // State management
            let currentSession = null;
            let callStartTime = null;
            let durationInterval = null;

            // DOM elements
            const statusDot = document.getElementById('statusDot');
            const statusText = document.getElementById('statusText');
            const callDuration = document.getElementById('callDuration');
            const hangupBtn = document.getElementById('hangupBtn');
            const listenBtn = document.getElementById('listenBtn');
            const whisperBtn = document.getElementById('whisperBtn');
            const takeoverBtn = document.getElementById('takeoverBtn');

            // Update status UI
            function updateStatus(status, text, subtext = '') {{
                statusDot.className = 'status-dot ' + status;
                statusText.textContent = text;
                if (subtext) {{
                    statusText.innerHTML = text + '<span class="status-subtext">' + subtext + '</span>';
                }}
            }}

            // Format call duration
            function formatDuration(seconds) {{
                const mins = Math.floor(seconds / 60);
                const secs = seconds % 60;
                return mins + ':' + (secs < 10 ? '0' : '') + secs;
            }}

            // Start call duration timer
            function startDurationTimer() {{
                callStartTime = Date.now();
                callDuration.style.display = 'block';
                durationInterval = setInterval(() => {{
                    const elapsed = Math.floor((Date.now() - callStartTime) / 1000);
                    callDuration.textContent = formatDuration(elapsed);
                }}, 1000);
            }}

            // Stop call duration timer
            function stopDurationTimer() {{
                if (durationInterval) {{
                    clearInterval(durationInterval);
                    durationInterval = null;
                }}
                callDuration.style.display = 'none';
                callStartTime = null;
            }}

            // UA Events
            ua.on('connecting', () => {{
                console.log('SIP: Connecting...');
                updateStatus('connecting', 'Connecting...');
            }});

            ua.on('connected', () => {{
                console.log('SIP: Connected');
                updateStatus('connecting', 'Registering...');
            }});

            ua.on('disconnected', () => {{
                console.log('SIP: Disconnected');
                updateStatus('disconnected', 'Disconnected');
                hangupBtn.disabled = true;
                if (listenBtn) listenBtn.disabled = true;
                if (whisperBtn) whisperBtn.disabled = true;
                if (takeoverBtn) takeoverBtn.disabled = true;
            }});

            ua.on('registered', () => {{
                console.log('SIP: Registered as {extension}');
                updateStatus('registered', 'Ready', '{extension}');
            }});

            ua.on('unregistered', () => {{
                console.log('SIP: Unregistered');
                updateStatus('disconnected', 'Unregistered');
            }});

            ua.on('registrationFailed', (e) => {{
                console.error('SIP: Registration failed', e);
                updateStatus('error', 'Registration Failed', e.cause || 'Unknown error');
            }});

            ua.on('newRTCSession', (data) => {{
                const session = data.session;
                currentSession = session;

                if (session.direction === 'incoming') {{
                    console.log('Incoming call from:', session.remote_identity.uri.user);
                    updateStatus('in-call', 'Incoming Call', session.remote_identity.uri.user);

                    // Auto-answer incoming calls
                    const options = {{
                        mediaConstraints: {{
                            audio: true,
                            video: false
                        }}
                    }};
                    session.answer(options);
                }} else {{
                    console.log('Outgoing call to:', session.remote_identity.uri.user);
                    updateStatus('in-call', 'Calling...', session.remote_identity.uri.user);
                }}

                // Session events
                session.on('progress', () => {{
                    console.log('Call in progress');
                }});

                session.on('accepted', () => {{
                    console.log('Call accepted');
                    updateStatus('in-call', 'Connected', session.remote_identity.uri.user);
                    hangupBtn.disabled = false;
                    if (listenBtn) listenBtn.disabled = false;
                    if (whisperBtn) whisperBtn.disabled = false;
                    if (takeoverBtn) takeoverBtn.disabled = false;
                    startDurationTimer();
                }});

                session.on('confirmed', () => {{
                    console.log('Call confirmed');
                }});

                session.on('ended', () => {{
                    console.log('Call ended');
                    updateStatus('registered', 'Ready', '{extension}');
                    hangupBtn.disabled = true;
                    if (listenBtn) listenBtn.disabled = true;
                    if (whisperBtn) whisperBtn.disabled = true;
                    if (takeoverBtn) takeoverBtn.disabled = true;
                    stopDurationTimer();
                    currentSession = null;
                }});

                session.on('failed', (e) => {{
                    console.error('Call failed:', e);
                    updateStatus('error', 'Call Failed', e.cause || 'Unknown error');
                    hangupBtn.disabled = true;
                    if (listenBtn) listenBtn.disabled = true;
                    if (whisperBtn) whisperBtn.disabled = true;
                    if (takeoverBtn) takeoverBtn.disabled = true;
                    stopDurationTimer();
                    currentSession = null;

                    // Reset to ready after 3 seconds
                    setTimeout(() => {{
                        if (!currentSession) {{
                            updateStatus('registered', 'Ready', '{extension}');
                        }}
                    }}, 3000);
                }});

                session.on('peerconnection', (e) => {{
                    console.log('Peer connection established');
                    const pc = e.peerconnection;

                    // Handle remote audio stream
                    pc.ontrack = (event) => {{
                        console.log('Remote track received:', event.track.kind);
                        if (event.track.kind === 'audio') {{
                            const remoteAudio = new Audio();
                            remoteAudio.srcObject = event.streams[0];
                            remoteAudio.play().catch(err => console.error('Audio play error:', err));
                        }}
                    }};
                }});
            }});

            // Hangup button handler
            hangupBtn.addEventListener('click', () => {{
                if (currentSession) {{
                    console.log('Hanging up call');
                    currentSession.terminate();
                }}
            }});

            // Action button handlers (placeholders for Listen/Whisper/Takeover)
            if (listenBtn) {{
                listenBtn.addEventListener('click', () => {{
                    console.log('Listen action triggered');
                    // TODO: Implement listen action (ChanSpy)
                    // This would typically send a command to Asterisk to initiate ChanSpy
                    window.parent.postMessage({{
                        type: 'webphone_action',
                        action: 'listen',
                        session: currentSession ? currentSession.remote_identity.uri.user : null
                    }}, '*');
                }});
            }}

            if (whisperBtn) {{
                whisperBtn.addEventListener('click', () => {{
                    console.log('Whisper action triggered');
                    // TODO: Implement whisper action (ChanSpy with whisper option)
                    window.parent.postMessage({{
                        type: 'webphone_action',
                        action: 'whisper',
                        session: currentSession ? currentSession.remote_identity.uri.user : null
                    }}, '*');
                }});
            }}

            if (takeoverBtn) {{
                takeoverBtn.addEventListener('click', () => {{
                    console.log('Takeover action triggered');
                    // TODO: Implement takeover action (Bridge/Redirect)
                    window.parent.postMessage({{
                        type: 'webphone_action',
                        action: 'takeover',
                        session: currentSession ? currentSession.remote_identity.uri.user : null
                    }}, '*');
                }});
            }}

            // Start UA
            console.log('Starting jsSIP UA...');
            ua.start();

            // Debug logging
            JsSIP.debug.enable('JsSIP:*');

            // Expose to window for debugging
            window.synergyWebphone = {{
                ua: ua,
                currentSession: () => currentSession,
                makeCall: (target) => {{
                    if (!currentSession) {{
                        const options = {{
                            mediaConstraints: {{
                                audio: true,
                                video: false
                            }}
                        }};
                        ua.call('sip:' + target + '@' + new URL('{ws_url}').hostname, options);
                    }} else {{
                        console.warn('Already in a call');
                    }}
                }}
            }};
        </script>
    </body>
    </html>
    """

    return html


def make_call(extension: str, target: str) -> str:
    """
    Generates JavaScript code to initiate an outbound call.

    Args:
        extension: The extension making the call
        target: The target number/extension to call

    Returns:
        str: JavaScript code to execute via st.components.v1.html()
    """
    return f"""
    <script>
        if (window.synergyWebphone) {{
            window.synergyWebphone.makeCall('{target}');
        }} else {{
            console.error('Webphone not initialized');
        }}
    </script>
    """


def get_webphone_status_check() -> str:
    """
    Generates JavaScript code to check webphone registration status.

    Returns:
        str: JavaScript code that posts status to parent window
    """
    return """
    <script>
        if (window.synergyWebphone && window.synergyWebphone.ua) {
            const ua = window.synergyWebphone.ua;
            const status = {
                isRegistered: ua.isRegistered(),
                isConnected: ua.isConnected(),
                inCall: window.synergyWebphone.currentSession() !== null
            };
            window.parent.postMessage({
                type: 'webphone_status',
                status: status
            }, '*');
        }
    </script>
    """
