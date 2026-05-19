/**
 * GhostMesh WebSocket Manager
 * Handles real-time encrypted messaging with auto-reconnect
 */

class WebSocketManager extends EventTarget {
    constructor() {
        super();
        this.ws = null;
        this.url = null;
        this.token = null;
        this.deviceFingerprint = null;
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 5;
        this.reconnectDelay = 3000;
        this.messageQueue = [];
        this.isConnected = false;
        this.roomId = null;
        this.pingInterval = null;
        this.messageHandlers = new Map();
    }
    
    /**
     * Connect to WebSocket
     */
    async connect(wsUrl, roomId, token, deviceFingerprint) {
        return new Promise((resolve, reject) => {
            this.url = wsUrl;
            this.roomId = roomId;
            this.token = token;
            this.deviceFingerprint = deviceFingerprint;
            
            try {
                // Build WebSocket URL with query parameters
                const url = new URL(wsUrl, window.location.origin);
                url.searchParams.set('token', token);
                url.searchParams.set('device_fingerprint', deviceFingerprint);
                
                this.ws = new WebSocket(url.toString());
                
                this.ws.onopen = () => {
                    console.log('[v0] WebSocket connected');
                    this.isConnected = true;
                    this.reconnectAttempts = 0;
                    this.processPendingQueue();
                    this.startHeartbeat();
                    this.dispatchEvent(new CustomEvent('connected'));
                    resolve();
                };
                
                this.ws.onmessage = (event) => {
                    this.handleMessage(event.data);
                };
                
                this.ws.onerror = (error) => {
                    console.error('[v0] WebSocket error:', error);
                    this.dispatchEvent(new CustomEvent('error', { detail: error }));
                    reject(error);
                };
                
                this.ws.onclose = () => {
                    console.log('[v0] WebSocket disconnected');
                    this.isConnected = false;
                    this.stopHeartbeat();
                    this.dispatchEvent(new CustomEvent('disconnected'));
                    this.attemptReconnect();
                };
                
            } catch (error) {
                console.error('[v0] WebSocket connection failed:', error);
                reject(error);
            }
        });
    }
    
    /**
     * Handle incoming message
     */
    handleMessage(data) {
        try {
            const message = JSON.parse(data);
            console.log('[v0] WebSocket message:', message.type);
            
            // Dispatch custom event
            this.dispatchEvent(new CustomEvent('message', { detail: message }));
            
            // Call type-specific handler
            if (this.messageHandlers.has(message.type)) {
                const handler = this.messageHandlers.get(message.type);
                handler(message);
            }
            
        } catch (error) {
            console.error('[v0] Message parse error:', error);
        }
    }
    
    /**
     * Send encrypted message
     */
    sendEncryptedMessage(ciphertext, nonce, tag, messageType = 'text') {
        const message = {
            type: 'encrypted_message',
            ciphertext: ciphertext,
            nonce: nonce,
            tag: tag,
            message_type: messageType
        };
        
        this.sendMessage(message);
    }
    
    /**
     * Send typing indicator
     */
    sendTypingIndicator(isTyping) {
        const message = {
            type: 'typing',
            is_typing: isTyping
        };
        
        this.sendMessage(message);
    }
    
    /**
     * Send file transfer
     */
    sendFileChunk(transferId, chunkData, chunkIndex) {
        const message = {
            type: 'file_transfer',
            action: 'chunk',
            transfer_id: transferId,
            chunk_data: chunkData,
            chunk_index: chunkIndex
        };
        
        this.sendMessage(message);
    }
    
    /**
     * Send ping keepalive
     */
    sendPing() {
        const message = { type: 'ping' };
        this.sendMessage(message);
    }
    
    /**
     * Send message to server
     */
    sendMessage(message) {
        const jsonData = JSON.stringify(message);
        
        if (this.isConnected && this.ws && this.ws.readyState === WebSocket.OPEN) {
            this.ws.send(jsonData);
        } else {
            // Queue for later delivery
            this.messageQueue.push(jsonData);
            console.warn('[v0] Message queued - connection not ready');
        }
    }
    
    /**
     * Process pending message queue
     */
    processPendingQueue() {
        while (this.messageQueue.length > 0 && this.isConnected) {
            const message = this.messageQueue.shift();
            if (this.ws && this.ws.readyState === WebSocket.OPEN) {
                this.ws.send(message);
                console.log('[v0] Sent queued message');
            }
        }
    }
    
    /**
     * Register handler for message type
     */
    onMessageType(type, handler) {
        this.messageHandlers.set(type, handler);
    }
    
    /**
     * Start heartbeat (ping every 30 seconds)
     */
    startHeartbeat() {
        this.pingInterval = setInterval(() => {
            if (this.isConnected) {
                this.sendPing();
            }
        }, 30000);
    }
    
    /**
     * Stop heartbeat
     */
    stopHeartbeat() {
        if (this.pingInterval) {
            clearInterval(this.pingInterval);
            this.pingInterval = null;
        }
    }
    
    /**
     * Attempt to reconnect
     */
    attemptReconnect() {
        if (this.reconnectAttempts < this.maxReconnectAttempts) {
            this.reconnectAttempts++;
            const delay = this.reconnectDelay * this.reconnectAttempts;
            console.log(`[v0] Reconnecting in ${delay}ms (attempt ${this.reconnectAttempts})`);
            
            setTimeout(() => {
                this.connect(this.url, this.roomId, this.token, this.deviceFingerprint)
                    .catch(error => {
                        console.error('[v0] Reconnection failed:', error);
                    });
            }, delay);
        } else {
            console.error('[v0] Max reconnection attempts reached');
            this.dispatchEvent(new CustomEvent('connection-failed'));
        }
    }
    
    /**
     * Disconnect WebSocket
     */
    disconnect() {
        this.stopHeartbeat();
        if (this.ws) {
            this.ws.close(1000, 'Normal closure');
            this.ws = null;
        }
        this.isConnected = false;
    }
    
    /**
     * Check connection status
     */
    getStatus() {
        return {
            connected: this.isConnected,
            readyState: this.ws ? this.ws.readyState : -1,
            queuedMessages: this.messageQueue.length,
            reconnectAttempts: this.reconnectAttempts
        };
    }
}

export default new WebSocketManager();
