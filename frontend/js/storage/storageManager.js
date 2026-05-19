/**
 * GhostMesh Storage Manager
 * IndexedDB for encrypted local message caching and session storage
 */

class StorageManager {
    constructor() {
        this.dbName = 'GhostMeshDB';
        this.dbVersion = 1;
        this.db = null;
    }
    
    /**
     * Initialize IndexedDB
     */
    async init() {
        return new Promise((resolve, reject) => {
            const request = indexedDB.open(this.dbName, this.dbVersion);
            
            request.onerror = () => {
                console.error('[v0] IndexedDB open failed:', request.error);
                reject(request.error);
            };
            
            request.onsuccess = () => {
                this.db = request.result;
                console.log('[v0] IndexedDB initialized');
                resolve(this.db);
            };
            
            request.onupgradeneeded = (event) => {
                const db = event.target.result;
                
                // Messages object store
                if (!db.objectStoreNames.contains('messages')) {
                    const messageStore = db.createObjectStore('messages', { keyPath: 'id' });
                    messageStore.createIndex('roomId', 'roomId', { unique: false });
                    messageStore.createIndex('timestamp', 'timestamp', { unique: false });
                    messageStore.createIndex('senderId', 'senderId', { unique: false });
                }
                
                // Sessions object store
                if (!db.objectStoreNames.contains('sessions')) {
                    const sessionStore = db.createObjectStore('sessions', { keyPath: 'id' });
                    sessionStore.createIndex('identity', 'identity', { unique: true });
                }
                
                // Identities object store
                if (!db.objectStoreNames.contains('identities')) {
                    const identityStore = db.createObjectStore('identities', { keyPath: 'id' });
                    identityStore.createIndex('codename', 'codename', { unique: true });
                }
                
                // Room keys object store
                if (!db.objectStoreNames.contains('roomKeys')) {
                    db.createObjectStore('roomKeys', { keyPath: 'roomId' });
                }
                
                // User keys object store
                if (!db.objectStoreNames.contains('userKeys')) {
                    db.createObjectStore('userKeys', { keyPath: 'userId' });
                }
                
                // Settings object store
                if (!db.objectStoreNames.contains('settings')) {
                    db.createObjectStore('settings', { keyPath: 'key' });
                }
            };
        });
    }
    
    /**
     * Store encrypted message locally
     */
    async storeMessage(message) {
        const tx = this.db.transaction(['messages'], 'readwrite');
        const store = tx.objectStore('messages');
        
        return new Promise((resolve, reject) => {
            const request = store.add({
                id: message.id,
                roomId: message.roomId,
                senderId: message.senderId,
                senderCodename: message.senderCodename,
                ciphertext: message.ciphertext,
                nonce: message.nonce,
                tag: message.tag,
                timestamp: message.timestamp,
                type: message.type
            });
            
            request.onsuccess = () => resolve(request.result);
            request.onerror = () => reject(request.error);
        });
    }
    
    /**
     * Get messages from room (range query)
     */
    async getMessagesFromRoom(roomId, limit = 50) {
        const tx = this.db.transaction(['messages'], 'readonly');
        const store = tx.objectStore('messages');
        const index = store.index('roomId');
        
        return new Promise((resolve, reject) => {
            const request = index.getAll(roomId);
            
            request.onsuccess = () => {
                const messages = request.result
                    .sort((a, b) => a.timestamp - b.timestamp)
                    .slice(-limit);
                resolve(messages);
            };
            
            request.onerror = () => reject(request.error);
        });
    }
    
    /**
     * Store current session
     */
    async storeSession(session) {
        const tx = this.db.transaction(['sessions'], 'readwrite');
        const store = tx.objectStore('sessions');
        
        return new Promise((resolve, reject) => {
            const request = store.put(session);
            request.onsuccess = () => resolve(request.result);
            request.onerror = () => reject(request.error);
        });
    }
    
    /**
     * Get stored session
     */
    async getSession() {
        const tx = this.db.transaction(['sessions'], 'readonly');
        const store = tx.objectStore('sessions');
        
        return new Promise((resolve, reject) => {
            // Get first session (typically only one)
            const request = store.getAll();
            request.onsuccess = () => {
                resolve(request.result[0] || null);
            };
            request.onerror = () => reject(request.error);
        });
    }
    
    /**
     * Clear session (logout)
     */
    async clearSession() {
        const tx = this.db.transaction(['sessions'], 'readwrite');
        const store = tx.objectStore('sessions');
        
        return new Promise((resolve, reject) => {
            const request = store.clear();
            request.onsuccess = () => resolve();
            request.onerror = () => reject(request.error);
        });
    }
    
    /**
     * Store user identity
     */
    async storeIdentity(identity) {
        const tx = this.db.transaction(['identities'], 'readwrite');
        const store = tx.objectStore('identities');
        
        return new Promise((resolve, reject) => {
            const request = store.put(identity);
            request.onsuccess = () => resolve(request.result);
            request.onerror = () => reject(request.error);
        });
    }
    
    /**
     * Get stored identity
     */
    async getIdentity() {
        const tx = this.db.transaction(['identities'], 'readonly');
        const store = tx.objectStore('identities');
        
        return new Promise((resolve, reject) => {
            const request = store.getAll();
            request.onsuccess = () => {
                resolve(request.result[0] || null);
            };
            request.onerror = () => reject(request.error);
        });
    }
    
    /**
     * Store room encryption key
     */
    async storeRoomKey(roomId, key) {
        const tx = this.db.transaction(['roomKeys'], 'readwrite');
        const store = tx.objectStore('roomKeys');
        
        return new Promise((resolve, reject) => {
            const request = store.put({
                roomId: roomId,
                key: key,
                timestamp: Date.now()
            });
            request.onsuccess = () => resolve(request.result);
            request.onerror = () => reject(request.error);
        });
    }
    
    /**
     * Get room encryption key
     */
    async getRoomKey(roomId) {
        const tx = this.db.transaction(['roomKeys'], 'readonly');
        const store = tx.objectStore('roomKeys');
        
        return new Promise((resolve, reject) => {
            const request = store.get(roomId);
            request.onsuccess = () => {
                resolve(request.result ? request.result.key : null);
            };
            request.onerror = () => reject(request.error);
        });
    }
    
    /**
     * Store user public key for encryption
     */
    async storeUserKey(userId, publicKeyBase64) {
        const tx = this.db.transaction(['userKeys'], 'readwrite');
        const store = tx.objectStore('userKeys');
        
        return new Promise((resolve, reject) => {
            const request = store.put({
                userId: userId,
                publicKey: publicKeyBase64,
                timestamp: Date.now()
            });
            request.onsuccess = () => resolve(request.result);
            request.onerror = () => reject(request.error);
        });
    }
    
    /**
     * Get user public key
     */
    async getUserKey(userId) {
        const tx = this.db.transaction(['userKeys'], 'readonly');
        const store = tx.objectStore('userKeys');
        
        return new Promise((resolve, reject) => {
            const request = store.get(userId);
            request.onsuccess = () => {
                resolve(request.result ? request.result.publicKey : null);
            };
            request.onerror = () => reject(request.error);
        });
    }
    
    /**
     * Store setting
     */
    async setSetting(key, value) {
        const tx = this.db.transaction(['settings'], 'readwrite');
        const store = tx.objectStore('settings');
        
        return new Promise((resolve, reject) => {
            const request = store.put({
                key: key,
                value: value
            });
            request.onsuccess = () => resolve();
            request.onerror = () => reject(request.error);
        });
    }
    
    /**
     * Get setting
     */
    async getSetting(key) {
        const tx = this.db.transaction(['settings'], 'readonly');
        const store = tx.objectStore('settings');
        
        return new Promise((resolve, reject) => {
            const request = store.get(key);
            request.onsuccess = () => {
                resolve(request.result ? request.result.value : null);
            };
            request.onerror = () => reject(request.error);
        });
    }
    
    /**
     * Clear all data (nuclear option)
     */
    async clearAll() {
        const tx = this.db.transaction(
            ['messages', 'sessions', 'identities', 'roomKeys', 'userKeys', 'settings'],
            'readwrite'
        );
        
        const stores = [
            tx.objectStore('messages'),
            tx.objectStore('sessions'),
            tx.objectStore('identities'),
            tx.objectStore('roomKeys'),
            tx.objectStore('userKeys'),
            tx.objectStore('settings')
        ];
        
        return Promise.all(
            stores.map(store => new Promise((resolve, reject) => {
                const request = store.clear();
                request.onsuccess = () => resolve();
                request.onerror = () => reject(request.error);
            }))
        );
    }
    
    /**
     * Export encrypted backup
     */
    async exportBackup() {
        const messages = await this.getMessagesFromRoom(null, 10000);
        const session = await getSession();
        const identity = await this.getIdentity();
        
        return {
            version: 1,
            exported: new Date().toISOString(),
            messages: messages,
            identity: identity,
            session: session
        };
    }
}

export default new StorageManager();
