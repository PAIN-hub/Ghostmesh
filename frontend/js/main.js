/**
 * GhostMesh Main Application Entry Point
 * Orchestrates all modules and handles app lifecycle
 */

import cryptoManager from './crypto/cryptoManager.js';
import storageManager from './storage/storageManager.js';
import apiManager from './api/apiManager.js';
import wsManager from './websocket/wsManager.js';
import UIRenderer from './ui/renderer.js';

class GhostMeshApp {
    constructor() {
        this.currentUser = null;
        this.currentRoom = null;
        this.currentSession = null;
        this.userKeys = null;
        this.sharedSecrets = new Map();
    }
    
    /**
     * Initialize application
     */
    async init() {
        try {
            // Show loading
            UIRenderer.showLoading('Initializing Encryption...');
            
            // Initialize storage
            await storageManager.init();
            console.log('[v0] Storage initialized');
            
            // Create particle effects
            UIRenderer.createParticles(30);
            
            // Setup event listeners
            this.setupEventListeners();
            
            // Check for existing session
            const session = await storageManager.getSession();
            if (session && session.sessionToken) {
                console.log('[v0] Found existing session');
                await this.resumeSession(session);
            } else {
                // Show login page
                this.showLoginPage();
            }
            
            UIRenderer.hideLoading();
            document.getElementById('main').classList.remove('hidden');
            
        } catch (error) {
            console.error('[v0] Init failed:', error);
            UIRenderer.showNotification('Initialization failed: ' + error.message, 'error');
        }
    }
    
    /**
     * Setup event listeners
     */
    setupEventListeners() {
        // Navigation
        document.querySelectorAll('.nav-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const page = btn.dataset.page;
                if (page) UIRenderer.switchPage(page);
            });
        });
        
        // Logout button
        document.getElementById('nav-logout')?.addEventListener('click', () => {
            this.logout();
        });
        
        // Login form
        this.setupLoginForm();
        
        // Chat functionality
        this.setupChatListeners();
    }
    
    /**
     * Setup login form
     */
    setupLoginForm() {
        const guestForm = document.getElementById('guest-login-form');
        const passwordForm = document.getElementById('password-login-form');
        const tabButtons = document.querySelectorAll('.tab-btn');
        
        // Tab switching
        tabButtons.forEach(btn => {
            btn.addEventListener('click', () => {
                tabButtons.forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                
                const tab = btn.dataset.tab;
                guestForm.classList.toggle('active', tab === 'guest');
                passwordForm.classList.toggle('active', tab === 'login');
            });
        });
        
        // Codename input updates avatar
        const codenameInput = document.getElementById('guest-codename');
        const colorInput = document.getElementById('avatar-color');
        const sigil = document.getElementById('avatar-sigil');
        
        const updateSigil = () => {
            const codename = codenameInput.value || 'user';
            const color = colorInput.value;
            sigil.innerHTML = UIRenderer.generateAvatarSigil(codename, color);
        };
        
        codenameInput?.addEventListener('input', updateSigil);
        colorInput?.addEventListener('change', updateSigil);
        
        // Guest login
        guestForm?.addEventListener('submit', async (e) => {
            e.preventDefault();
            const codename = document.getElementById('guest-codename').value;
            const color = document.getElementById('avatar-color').value;
            
            await this.guestLogin(codename, color);
        });
        
        // Password login
        passwordForm?.addEventListener('submit', async (e) => {
            e.preventDefault();
            const codename = document.getElementById('login-codename').value;
            const password = document.getElementById('login-password').value;
            
            await this.passwordLogin(codename, password);
        });
    }
    
    /**
     * Setup chat listeners
     */
    setupChatListeners() {
        const messageForm = document.getElementById('message-form');
        const messageInput = document.getElementById('message-input');
        const fileBtn = document.getElementById('file-btn');
        const fileInput = document.getElementById('file-input');
        
        messageForm?.addEventListener('submit', async (e) => {
            e.preventDefault();
            const text = messageInput.value;
            if (text.trim()) {
                await this.sendMessage(text);
                messageInput.value = '';
            }
        });
        
        messageInput?.addEventListener('input', (e) => {
            if (wsManager.isConnected) {
                wsManager.sendTypingIndicator(e.target.value.length > 0);
            }
        });
        
        fileBtn?.addEventListener('click', () => fileInput?.click());
        fileInput?.addEventListener('change', (e) => {
            const file = e.target.files[0];
            if (file) {
                this.sendFile(file);
                fileInput.value = '';
            }
        });
    }
    
    /**
     * Guest login
     */
    async guestLogin(codename, avatarColor) {
        try {
            UIRenderer.showLoading('Creating Identity...');
            
            // Generate X25519 keypair
            const keypair = await cryptoManager.generateX25519Keypair();
            const publicKeyBase64 = await cryptoManager.exportPublicKey(keypair.publicKey);
            const privateKeyBase64 = await cryptoManager.exportPrivateKey(keypair.privateKey);
            
            // Generate avatar sigil
            const avatarSigil = UIRenderer.generateAvatarSigil(codename, avatarColor);
            
            // Generate device fingerprint
            const deviceFingerprint = await cryptoManager.generateDeviceFingerprint();
            
            // Login via API
            const response = await apiManager.guestLogin(
                codename,
                publicKeyBase64,
                avatarSigil,
                avatarColor,
                deviceFingerprint
            );
            
            // Store session
            const session = {
                id: response.identity.id,
                codename: response.identity.codename,
                sessionToken: response.session_token,
                deviceFingerprint: deviceFingerprint,
                privateKey: privateKeyBase64,
                publicKey: publicKeyBase64,
                expiresAt: response.expires_at,
                createdAt: new Date().toISOString()
            };
            
            await storageManager.storeSession(session);
            await storageManager.storeIdentity(response.identity);
            
            this.currentUser = response.identity;
            this.currentSession = session;
            this.userKeys = keypair;
            
            apiManager.setAuth(session.sessionToken, deviceFingerprint);
            
            UIRenderer.showNotification(`Welcome, ${codename}!`, 'success');
            UIRenderer.hideLoading();
            
            // Go to rooms page
            this.loadRoomsPage();
            
        } catch (error) {
            UIRenderer.hideLoading();
            UIRenderer.showNotification('Login failed: ' + error.message, 'error');
            console.error('[v0] Guest login error:', error);
        }
    }
    
    /**
     * Password login
     */
    async passwordLogin(codename, password) {
        try {
            UIRenderer.showLoading('Logging in...');
            
            const deviceFingerprint = await cryptoManager.generateDeviceFingerprint();
            
            const response = await apiManager.passwordLogin(codename, password, deviceFingerprint);
            
            const session = {
                id: response.identity.id,
                codename: response.identity.codename,
                sessionToken: response.session_token,
                deviceFingerprint: deviceFingerprint,
                expiresAt: response.expires_at
            };
            
            await storageManager.storeSession(session);
            this.currentUser = response.identity;
            this.currentSession = session;
            
            apiManager.setAuth(session.sessionToken, deviceFingerprint);
            
            UIRenderer.showNotification(`Welcome back, ${codename}!`, 'success');
            UIRenderer.hideLoading();
            
            this.loadRoomsPage();
            
        } catch (error) {
            UIRenderer.hideLoading();
            UIRenderer.showNotification('Login failed: ' + error.message, 'error');
        }
    }
    
    /**
     * Resume existing session
     */
    async resumeSession(session) {
        try {
            this.currentSession = session;
            this.currentUser = await storageManager.getIdentity();
            
            apiManager.setAuth(session.sessionToken, session.deviceFingerprint);
            
            this.loadRoomsPage();
        } catch (error) {
            console.error('[v0] Session resume failed:', error);
            await this.logout();
        }
    }
    
    /**
     * Show login page
     */
    showLoginPage() {
        document.getElementById('main').classList.remove('hidden');
        UIRenderer.switchPage('login');
    }
    
    /**
     * Load rooms page
     */
    async loadRoomsPage() {
        try {
            UIRenderer.switchPage('rooms');
            UIRenderer.showLoading('Loading rooms...');
            
            const rooms = await apiManager.listRooms();
            const grid = document.getElementById('rooms-grid');
            grid.innerHTML = '';
            
            rooms.results.forEach(room => {
                const card = UIRenderer.createRoomCard(room);
                card.addEventListener('click', () => this.enterRoom(room.id));
                grid.appendChild(card);
            });
            
            UIRenderer.hideLoading();
        } catch (error) {
            UIRenderer.hideLoading();
            UIRenderer.showNotification('Failed to load rooms: ' + error.message, 'error');
        }
    }
    
    /**
     * Enter room
     */
    async enterRoom(roomId) {
        try {
            UIRenderer.showLoading('Entering room...');
            
            const room = await apiManager.getRoom(roomId);
            await apiManager.joinRoom(roomId);
            
            this.currentRoom = room;
            
            // Connect WebSocket
            const wsProtocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
            const wsUrl = `${wsProtocol}//${window.location.host}/ws/chat/${roomId}/`;
            
            await wsManager.connect(
                wsUrl,
                roomId,
                this.currentSession.sessionToken,
                this.currentSession.deviceFingerprint
            );
            
            this.setupWebSocketHandlers();
            
            // Load messages
            const messages = await apiManager.getRoomMessages(roomId);
            const messagesDiv = document.getElementById('messages');
            messagesDiv.innerHTML = '';
            
            messages.results.forEach(msg => {
                const el = UIRenderer.createMessageElement({
                    id: msg.id,
                    senderCodename: msg.sender_codename,
                    text: '(encrypted)',
                    timestamp: msg.created_at,
                    isOwn: msg.sender_codename === this.currentUser.codename
                });
                messagesDiv.appendChild(el);
            });
            
            document.getElementById('current-room-name').textContent = room.name;
            
            UIRenderer.switchPage('chat');
            UIRenderer.hideLoading();
            
        } catch (error) {
            UIRenderer.hideLoading();
            UIRenderer.showNotification('Failed to enter room: ' + error.message, 'error');
        }
    }
    
    /**
     * Setup WebSocket handlers
     */
    setupWebSocketHandlers() {
        wsManager.onMessageType('encrypted_message', (msg) => {
            const messagesDiv = document.getElementById('messages');
            const el = UIRenderer.createMessageElement({
                id: msg.message_id,
                senderCodename: msg.sender_codename,
                text: '(encrypted)',
                timestamp: msg.timestamp
            });
            messagesDiv.appendChild(el);
            messagesDiv.scrollTop = messagesDiv.scrollHeight;
        });
        
        wsManager.onMessageType('typing_indicator', (msg) => {
            const indicator = document.getElementById('typing-indicator');
            if (msg.is_typing && msg.user_codename !== this.currentUser.codename) {
                indicator.querySelector('.typer').textContent = msg.user_codename + ' is typing';
                indicator.classList.add('active');
            } else {
                indicator.classList.remove('active');
            }
        });
    }
    
    /**
     * Send message
     */
    async sendMessage(text) {
        try {
            // For now, send plaintext (in production, would encrypt)
            const encrypted = {
                ciphertext: btoa(text),
                nonce: btoa('0'.repeat(12)),
                tag: btoa('0'.repeat(16))
            };
            
            wsManager.sendEncryptedMessage(encrypted.ciphertext, encrypted.nonce, encrypted.tag);
        } catch (error) {
            UIRenderer.showNotification('Failed to send message: ' + error.message, 'error');
        }
    }
    
    /**
     * Send file
     */
    async sendFile(file) {
        try {
            // Chunked file transfer
            const chunkSize = 64 * 1024; // 64KB chunks
            const transferId = this.currentSession.sessionToken.substring(0, 16);
            
            for (let i = 0; i < file.size; i += chunkSize) {
                const chunk = file.slice(i, i + chunkSize);
                const data = await chunk.text();
                wsManager.sendFileChunk(transferId, data, Math.floor(i / chunkSize));
            }
            
            UIRenderer.showNotification('File sent!', 'success');
        } catch (error) {
            UIRenderer.showNotification('File transfer failed: ' + error.message, 'error');
        }
    }
    
    /**
     * Logout
     */
    async logout() {
        try {
            await apiManager.logout();
            wsManager.disconnect();
            await storageManager.clearSession();
            
            this.currentUser = null;
            this.currentSession = null;
            
            UIRenderer.showLoginPage();
            UIRenderer.showNotification('Logged out', 'info');
        } catch (error) {
            console.error('[v0] Logout error:', error);
        }
    }
}

// Initialize app
const app = new GhostMeshApp();
document.addEventListener('DOMContentLoaded', () => app.init());

// Prevent accidental navigation
window.addEventListener('beforeunload', (e) => {
    if (app.currentSession) {
        e.preventDefault();
        e.returnValue = '';
    }
});
