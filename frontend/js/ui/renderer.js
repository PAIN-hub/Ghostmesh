/**
 * GhostMesh UI Renderer
 * Dynamically render UI components
 */

class UIRenderer {
    /**
     * Generate random avatar sigil
     */
    static generateAvatarSigil(codename, color) {
        const hash = codename.split('').reduce((h, c) => h + c.charCodeAt(0), 0);
        const symbols = ['◆', '◇', '■', '□', '▲', '▼', '●', '○', '★', '⭐'];
        const symbol = symbols[hash % symbols.length];
        
        return `<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg">
            <rect width="100" height="100" fill="${color}" opacity="0.1"/>
            <circle cx="50" cy="50" r="45" fill="none" stroke="${color}" stroke-width="2"/>
            <text x="50" y="60" font-size="40" text-anchor="middle" fill="${color}" font-weight="bold">${symbol}</text>
        </svg>`;
    }
    
    /**
     * Render message element
     */
    static createMessageElement(message, isOwn = false) {
        const div = document.createElement('div');
        div.className = `message ${isOwn ? 'own' : ''}`;
        div.dataset.messageId = message.id;
        
        const avatar = document.createElement('div');
        avatar.className = 'message-avatar';
        avatar.innerHTML = message.senderAvatar || '◆';
        
        const content = document.createElement('div');
        content.className = 'message-content';
        
        const sender = document.createElement('div');
        sender.className = 'message-sender';
        sender.textContent = message.senderCodename;
        
        const bubble = document.createElement('div');
        bubble.className = 'message-bubble';
        bubble.innerHTML = `<p class="message-text">${this.escapeHtml(message.decrypted || message.text)}</p>`;
        
        const time = document.createElement('div');
        time.className = 'message-time';
        time.textContent = new Date(message.timestamp).toLocaleTimeString();
        
        content.appendChild(sender);
        content.appendChild(bubble);
        content.appendChild(time);
        
        div.appendChild(avatar);
        div.appendChild(content);
        
        return div;
    }
    
    /**
     * Render room card
     */
    static createRoomCard(room) {
        const div = document.createElement('div');
        div.className = 'room-card hover-lift';
        div.dataset.roomId = room.id;
        
        const name = document.createElement('div');
        name.className = 'room-name';
        name.textContent = room.name;
        
        const desc = document.createElement('div');
        desc.className = 'room-description';
        desc.textContent = room.description || 'No description';
        
        const meta = document.createElement('div');
        meta.className = 'room-meta';
        
        const badge = document.createElement('span');
        badge.className = 'room-type-badge';
        badge.textContent = room.room_type.toUpperCase();
        
        const count = document.createElement('span');
        count.textContent = `${room.member_count} members`;
        
        meta.appendChild(badge);
        meta.appendChild(count);
        
        div.appendChild(name);
        div.appendChild(desc);
        div.appendChild(meta);
        
        return div;
    }
    
    /**
     * Render member item
     */
    static createMemberItem(member, isOnline = true) {
        const div = document.createElement('div');
        div.className = 'member-item';
        
        const avatar = document.createElement('div');
        avatar.className = 'member-avatar';
        avatar.innerHTML = member.avatar || '◆';
        
        const name = document.createElement('div');
        name.className = 'member-name';
        name.textContent = member.codename;
        
        const status = document.createElement('div');
        status.className = `member-status ${isOnline ? '' : 'offline'}`;
        
        div.appendChild(avatar);
        div.appendChild(name);
        div.appendChild(status);
        
        return div;
    }
    
    /**
     * Render security event
     */
    static createEventItem(event) {
        const div = document.createElement('div');
        div.className = 'event-item';
        
        const type = document.createElement('div');
        type.className = 'event-type';
        type.textContent = event.event_type;
        
        const desc = document.createElement('div');
        desc.className = 'event-desc';
        desc.textContent = event.description;
        
        const time = document.createElement('div');
        time.className = 'event-time';
        time.textContent = new Date(event.created_at).toLocaleString();
        
        div.appendChild(type);
        div.appendChild(desc);
        div.appendChild(time);
        
        return div;
    }
    
    /**
     * Render session item
     */
    static createSessionItem(session) {
        const div = document.createElement('div');
        div.className = 'session-item';
        
        const info = document.createElement('div');
        info.className = 'session-info';
        
        const device = document.createElement('div');
        device.className = 'session-device';
        device.textContent = session.device_name;
        
        const time = document.createElement('div');
        time.className = 'session-time';
        time.textContent = `Last active: ${new Date(session.last_activity).toLocaleString()}`;
        
        info.appendChild(device);
        info.appendChild(time);
        div.appendChild(info);
        
        return div;
    }
    
    /**
     * Show notification
     */
    static showNotification(message, type = 'info', duration = 3000) {
        const notification = document.createElement('div');
        notification.className = `notification notification-${type} notification-enter`;
        notification.textContent = message;
        
        document.body.appendChild(notification);
        
        setTimeout(() => {
            notification.classList.remove('notification-enter');
            notification.classList.add('notification-exit');
            setTimeout(() => notification.remove(), 300);
        }, duration);
    }
    
    /**
     * Show loading spinner
     */
    static showLoading(message = 'Loading...') {
        const overlay = document.getElementById('loading-overlay');
        if (overlay) {
            overlay.querySelector('.spinner-text').textContent = message;
            overlay.classList.remove('hidden');
        }
    }
    
    /**
     * Hide loading spinner
     */
    static hideLoading() {
        const overlay = document.getElementById('loading-overlay');
        if (overlay) {
            overlay.classList.add('hidden');
        }
    }
    
    /**
     * Switch page
     */
    static switchPage(pageId) {
        // Hide all pages
        document.querySelectorAll('.page').forEach(page => {
            page.classList.remove('active');
        });
        
        // Show target page
        const targetPage = document.getElementById(`page-${pageId}`);
        if (targetPage) {
            targetPage.classList.add('active');
            
            // Update nav active state
            document.querySelectorAll('.nav-btn').forEach(btn => {
                btn.classList.remove('active');
            });
            const activeBtn = document.querySelector(`[data-page="${pageId}"]`);
            if (activeBtn) {
                activeBtn.classList.add('active');
            }
        }
    }
    
    /**
     * Escape HTML for safe display
     */
    static escapeHtml(text) {
        const map = {
            '&': '&amp;',
            '<': '&lt;',
            '>': '&gt;',
            '"': '&quot;',
            "'": '&#039;'
        };
        return text.replace(/[&<>"']/g, m => map[m]);
    }
    
    /**
     * Create particle effect
     */
    static createParticles(count = 30) {
        const container = document.getElementById('particle-container');
        if (!container) return;
        
        for (let i = 0; i < count; i++) {
            const particle = document.createElement('div');
            particle.className = 'particle';
            particle.style.left = Math.random() * 100 + '%';
            particle.style.top = Math.random() * 100 + '%';
            particle.style.animation = `float ${5 + Math.random() * 10}s linear infinite`;
            particle.style.animationDelay = Math.random() * 2 + 's';
            
            container.appendChild(particle);
        }
    }
    
    /**
     * Create glitch effect on element
     */
    static createGlitch(element, duration = 500) {
        element.classList.add('glitch');
        setTimeout(() => {
            element.classList.remove('glitch');
        }, duration);
    }
}

export default UIRenderer;
