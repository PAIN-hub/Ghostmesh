/**
 * GhostMesh API Manager
 * REST API client for authentication, rooms, and data
 */

class APIManager {
    constructor() {
        this.baseURL = 'http://localhost:8000/api/v1';
        this.sessionToken = null;
        this.deviceFingerprint = null;
    }
    
    /**
     * Set authentication context
     */
    setAuth(sessionToken, deviceFingerprint) {
        this.sessionToken = sessionToken;
        this.deviceFingerprint = deviceFingerprint;
    }
    
    /**
     * Build headers with authentication
     */
    getHeaders(includeAuth = true) {
        const headers = {
            'Content-Type': 'application/json',
        };
        
        if (includeAuth && this.sessionToken && this.deviceFingerprint) {
            headers['Authorization'] = `Bearer ${this.sessionToken}`;
            headers['X-Device-Fingerprint'] = this.deviceFingerprint;
        }
        
        return headers;
    }
    
    /**
     * Make HTTP request
     */
    async request(method, endpoint, data = null, includeAuth = true) {
        try {
            const url = `${this.baseURL}${endpoint}`;
            const options = {
                method: method,
                headers: this.getHeaders(includeAuth),
                mode: 'cors',
                credentials: 'include'
            };
            
            if (data) {
                options.body = JSON.stringify(data);
            }
            
            console.log(`[v0] ${method} ${endpoint}`);
            const response = await fetch(url, options);
            
            if (!response.ok) {
                const error = await response.json().catch(() => ({ detail: response.statusText }));
                throw new Error(error.detail || `HTTP ${response.status}`);
            }
            
            return await response.json();
        } catch (error) {
            console.error(`[v0] API error: ${method} ${endpoint}:`, error.message);
            throw error;
        }
    }
    
    /**
     * Guest login - create ephemeral identity
     */
    async guestLogin(codename, publicKeyX25519, avatarSigil, avatarColor, deviceFingerprint) {
        const data = {
            codename: codename,
            public_key_x25519: publicKeyX25519,
            avatar_sigil: avatarSigil,
            avatar_color: avatarColor,
            device_fingerprint: deviceFingerprint,
            device_name: this.getDeviceName(),
            device_type: this.getDeviceType()
        };
        
        return this.request('POST', '/auth/guest-login/', data, false);
    }
    
    /**
     * Password login - recover persistent identity
     */
    async passwordLogin(codename, password, deviceFingerprint) {
        const data = {
            codename: codename,
            password: password,
            device_fingerprint: deviceFingerprint,
            device_name: this.getDeviceName(),
            device_type: this.getDeviceType()
        };
        
        return this.request('POST', '/auth/login/', data, false);
    }
    
    /**
     * Logout - terminate session
     */
    async logout() {
        return this.request('POST', '/auth/logout/', {});
    }
    
    /**
     * Refresh session
     */
    async refreshSession() {
        return this.request('POST', '/auth/refresh/', {});
    }
    
    /**
     * Get current user identity
     */
    async getMe() {
        return this.request('GET', '/identities/me/');
    }
    
    /**
     * List online users
     */
    async getOnlineUsers() {
        return this.request('GET', '/identities/online/');
    }
    
    /**
     * Get user by ID
     */
    async getUser(userId) {
        return this.request('GET', `/identities/${userId}/`);
    }
    
    /**
     * List chat rooms
     */
    async listRooms() {
        return this.request('GET', '/rooms/');
    }
    
    /**
     * Get room by ID
     */
    async getRoom(roomId) {
        return this.request('GET', `/rooms/${roomId}/`);
    }
    
    /**
     * Create new room
     */
    async createRoom(name, description, roomType = 'public') {
        const data = {
            name: name,
            slug: name.toLowerCase().replace(/\s+/g, '-'),
            description: description,
            room_type: roomType
        };
        
        return this.request('POST', '/rooms/', data);
    }
    
    /**
     * Join room
     */
    async joinRoom(roomId) {
        return this.request('POST', `/rooms/${roomId}/join/`);
    }
    
    /**
     * Leave room
     */
    async leaveRoom(roomId) {
        return this.request('POST', `/rooms/${roomId}/leave/`);
    }
    
    /**
     * Get messages from room
     */
    async getRoomMessages(roomId, limit = 50) {
        return this.request('GET', `/messages/?room=${roomId}&limit=${limit}`);
    }
    
    /**
     * Mark message as read
     */
    async markMessageRead(messageId) {
        return this.request('POST', `/messages/${messageId}/mark_read/`);
    }
    
    /**
     * Get device sessions
     */
    async getDeviceSessions() {
        return this.request('GET', '/device-sessions/');
    }
    
    /**
     * Revoke device session
     */
    async revokeSession(sessionId) {
        return this.request('POST', `/device-sessions/${sessionId}/revoke/`);
    }
    
    /**
     * Get security events
     */
    async getSecurityEvents(limit = 20) {
        return this.request('GET', `/security-events/?limit=${limit}`);
    }
    
    /**
     * Get device name
     */
    getDeviceName() {
        const ua = navigator.userAgent;
        if (ua.includes('Windows')) return 'Windows Browser';
        if (ua.includes('Mac')) return 'Mac Browser';
        if (ua.includes('Linux')) return 'Linux Browser';
        if (ua.includes('Android')) return 'Android Browser';
        if (ua.includes('iPhone') || ua.includes('iPad')) return 'iOS Browser';
        return 'Unknown Device';
    }
    
    /**
     * Get device type
     */
    getDeviceType() {
        const ua = navigator.userAgent;
        if (/android/i.test(ua)) return 'mobile';
        if (/iphone|ipad|ipod/i.test(ua)) return 'mobile';
        return 'browser';
    }
}

export default new APIManager();
