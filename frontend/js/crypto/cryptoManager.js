/**
 * GhostMesh Crypto Manager
 * End-to-end encryption using Web Crypto API
 * X25519 key exchange + AES-GCM message encryption
 */

class CryptoManager {
    constructor() {
        this.algorithm = {
            name: 'AES-GCM',
            length: 256
        };
        
        this.keyExchange = {
            name: 'ECDH',
            namedCurve: 'P-256'
        };
    }
    
    /**
     * Generate X25519 key pair for user identity
     */
    async generateX25519Keypair() {
        try {
            const key = await crypto.subtle.generateKey(
                {
                    name: 'X-25519'
                },
                true,
                ['deriveKey', 'deriveBits']
            );
            
            return {
                publicKey: key.publicKey,
                privateKey: key.privateKey
            };
        } catch (error) {
            console.error('[v0] X25519 key generation failed:', error);
            throw new Error('Failed to generate encryption keys');
        }
    }
    
    /**
     * Export X25519 public key to base64 for server
     */
    async exportPublicKey(publicKey) {
        try {
            const exported = await crypto.subtle.exportKey('raw', publicKey);
            return this.arrayBufferToBase64(exported);
        } catch (error) {
            console.error('[v0] Public key export failed:', error);
            throw new Error('Failed to export public key');
        }
    }
    
    /**
     * Export X25519 private key to base64 for local storage
     */
    async exportPrivateKey(privateKey) {
        try {
            const exported = await crypto.subtle.exportKey('pkcs8', privateKey);
            return this.arrayBufferToBase64(exported);
        } catch (error) {
            console.error('[v0] Private key export failed:', error);
            throw new Error('Failed to export private key');
        }
    }
    
    /**
     * Import X25519 public key from base64
     */
    async importPublicKey(publicKeyBase64) {
        try {
            const publicKeyBuffer = this.base64ToArrayBuffer(publicKeyBase64);
            return await crypto.subtle.importKey(
                'raw',
                publicKeyBuffer,
                'X-25519',
                true,
                []
            );
        } catch (error) {
            console.error('[v0] Public key import failed:', error);
            throw new Error('Failed to import public key');
        }
    }
    
    /**
     * Import X25519 private key from base64
     */
    async importPrivateKey(privateKeyBase64) {
        try {
            const privateKeyBuffer = this.base64ToArrayBuffer(privateKeyBase64);
            return await crypto.subtle.importKey(
                'pkcs8',
                privateKeyBuffer,
                'X-25519',
                true,
                ['deriveKey', 'deriveBits']
            );
        } catch (error) {
            console.error('[v0] Private key import failed:', error);
            throw new Error('Failed to import private key');
        }
    }
    
    /**
     * Derive shared secret from other user's public key
     */
    async deriveSharedSecret(privateKey, publicKey) {
        try {
            const sharedSecret = await crypto.subtle.deriveBits(
                {
                    name: 'X-25519',
                    public: publicKey
                },
                privateKey,
                256
            );
            
            return await crypto.subtle.importKey(
                'raw',
                sharedSecret,
                'AES-GCM',
                false,
                ['encrypt', 'decrypt']
            );
        } catch (error) {
            console.error('[v0] Shared secret derivation failed:', error);
            throw new Error('Failed to derive encryption key');
        }
    }
    
    /**
     * Encrypt message with AES-GCM
     * Returns { ciphertext, nonce, tag } all base64 encoded
     */
    async encryptMessage(message, sharedSecret) {
        try {
            const messageBuffer = new TextEncoder().encode(message);
            
            // Generate random 96-bit nonce for GCM
            const nonce = crypto.getRandomValues(new Uint8Array(12));
            
            // Encrypt
            const encrypted = await crypto.subtle.encrypt(
                {
                    name: 'AES-GCM',
                    iv: nonce
                },
                sharedSecret,
                messageBuffer
            );
            
            // Separate ciphertext and tag
            // GCM authentication tag is last 16 bytes
            const ciphertext = encrypted.slice(0, encrypted.byteLength - 16);
            const tag = encrypted.slice(encrypted.byteLength - 16);
            
            return {
                ciphertext: this.arrayBufferToBase64(ciphertext),
                nonce: this.arrayBufferToBase64(nonce),
                tag: this.arrayBufferToBase64(tag)
            };
        } catch (error) {
            console.error('[v0] Message encryption failed:', error);
            throw new Error('Failed to encrypt message');
        }
    }
    
    /**
     * Decrypt message with AES-GCM
     */
    async decryptMessage(ciphertext, nonce, tag, sharedSecret) {
        try {
            const ciphertextBuffer = this.base64ToArrayBuffer(ciphertext);
            const nonceBuffer = this.base64ToArrayBuffer(nonce);
            const tagBuffer = this.base64ToArrayBuffer(tag);
            
            // Combine ciphertext + tag for crypto.subtle.decrypt
            const combined = new Uint8Array(ciphertextBuffer.byteLength + tagBuffer.byteLength);
            combined.set(new Uint8Array(ciphertextBuffer));
            combined.set(new Uint8Array(tagBuffer), ciphertextBuffer.byteLength);
            
            const decrypted = await crypto.subtle.decrypt(
                {
                    name: 'AES-GCM',
                    iv: nonceBuffer
                },
                sharedSecret,
                combined
            );
            
            return new TextDecoder().decode(decrypted);
        } catch (error) {
            console.error('[v0] Message decryption failed:', error);
            throw new Error('Failed to decrypt message - possible tampering detected');
        }
    }
    
    /**
     * Generate fingerprint of public key
     */
    async generateKeyFingerprint(publicKeyBase64) {
        try {
            const publicKeyBuffer = this.base64ToArrayBuffer(publicKeyBase64);
            const digest = await crypto.subtle.digest('SHA-256', publicKeyBuffer);
            return this.arrayBufferToHex(digest);
        } catch (error) {
            console.error('[v0] Fingerprint generation failed:', error);
            throw new Error('Failed to generate key fingerprint');
        }
    }
    
    /**
     * Hash password for secure storage
     */
    async hashPassword(password) {
        try {
            const encoder = new TextEncoder();
            const data = encoder.encode(password);
            const digest = await crypto.subtle.digest('SHA-256', data);
            return this.arrayBufferToHex(digest);
        } catch (error) {
            console.error('[v0] Password hash failed:', error);
            throw new Error('Failed to hash password');
        }
    }
    
    /**
     * Generate device fingerprint from browser characteristics
     */
    generateDeviceFingerprint() {
        try {
            const canvas = document.createElement('canvas');
            const ctx = canvas.getContext('2d');
            
            ctx.textBaseline = 'top';
            ctx.font = '14px "Arial"';
            ctx.textBaseline = 'alphabetic';
            ctx.fillStyle = '#f60';
            ctx.fillRect(125, 1, 62, 20);
            ctx.fillStyle = '#069';
            ctx.fillText('GhostMesh', 2, 15);
            
            const fingerprint = canvas.toDataURL();
            
            const data = {
                userAgent: navigator.userAgent,
                language: navigator.language,
                timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
                platform: navigator.platform,
                hardwareConcurrency: navigator.hardwareConcurrency,
                deviceMemory: navigator.deviceMemory,
                canvas: fingerprint
            };
            
            return this.hashObject(data);
        } catch (error) {
            console.error('[v0] Device fingerprint generation failed:', error);
            // Fallback to simple hash
            return this.hashObject({
                userAgent: navigator.userAgent,
                timezone: Intl.DateTimeFormat().resolvedOptions().timeZone
            });
        }
    }
    
    /**
     * Hash object to hex string
     */
    async hashObject(obj) {
        const jsonString = JSON.stringify(obj);
        const encoder = new TextEncoder();
        const data = encoder.encode(jsonString);
        const digest = await crypto.subtle.digest('SHA-256', data);
        return this.arrayBufferToHex(digest);
    }
    
    /**
     * Generate random session token
     */
    generateSessionToken() {
        const array = crypto.getRandomValues(new Uint8Array(32));
        return this.arrayBufferToBase64(array);
    }
    
    /**
     * Utility: Convert ArrayBuffer to Base64
     */
    arrayBufferToBase64(buffer) {
        const bytes = new Uint8Array(buffer);
        let binary = '';
        for (let i = 0; i < bytes.byteLength; i++) {
            binary += String.fromCharCode(bytes[i]);
        }
        return btoa(binary);
    }
    
    /**
     * Utility: Convert Base64 to ArrayBuffer
     */
    base64ToArrayBuffer(base64) {
        const binary = atob(base64);
        const bytes = new Uint8Array(binary.length);
        for (let i = 0; i < binary.length; i++) {
            bytes[i] = binary.charCodeAt(i);
        }
        return bytes.buffer;
    }
    
    /**
     * Utility: Convert ArrayBuffer to Hex
     */
    arrayBufferToHex(buffer) {
        const bytes = new Uint8Array(buffer);
        return Array.from(bytes)
            .map(b => b.toString(16).padStart(2, '0'))
            .join('');
    }
    
    /**
     * Validate encryption parameters
     */
    validateEncryptionParams(ciphertext, nonce, tag) {
        try {
            this.base64ToArrayBuffer(ciphertext);
            const nonceBuffer = this.base64ToArrayBuffer(nonce);
            const tagBuffer = this.base64ToArrayBuffer(tag);
            
            if (nonceBuffer.byteLength !== 12) {
                throw new Error('Nonce must be 12 bytes');
            }
            
            if (tagBuffer.byteLength !== 16) {
                throw new Error('Tag must be 16 bytes');
            }
            
            return true;
        } catch (error) {
            console.error('[v0] Encryption params validation failed:', error);
            return false;
        }
    }
}

export default new CryptoManager();
