// Configuration
const CONFIG = {
    API_ENDPOINT: '/api/chat',
    MAX_RETRIES: 3,
    RETRY_DELAY: 1000,
};

// State Management
const state = {
    isProcessing: false,
    messageHistory: [],
    serverStartTime: null, // Track server start time
};

// DOM Elements
const elements = {
    chatMessages: document.getElementById('chatMessages'),
    messageInput: document.getElementById('messageInput'),
    sendButton: document.getElementById('sendButton'),
    charCount: document.getElementById('charCount'),
    statusDot: document.getElementById('statusDot'),
    statusText: document.getElementById('statusText'),
};

// Initialize
async function init() {
    setupEventListeners();
    adjustTextareaHeight();
    
    // Check for server restart and clear if needed
    const wasRestarted = await checkServerRestart();
    
    // Only load history if server wasn't restarted
    if (!wasRestarted) {
        loadChatHistory();
    }
}

// Check if server restarted and clear history if needed
async function checkServerRestart() {
    try {
        const response = await fetch('/api/status');
        if (!response.ok) {
            return false;
        }
        
        const data = await response.json();
        const serverSessionId = data.session_id;
        
        // Get stored session ID
        const storedSessionId = localStorage.getItem('serverSessionId');
        
        // If session ID changed, server was restarted
        if (storedSessionId && storedSessionId !== serverSessionId) {
            console.log('🔄 Server restart detected! Clearing chat history...');
            
            // Clear history from localStorage
            state.messageHistory = [];
            localStorage.removeItem('chatHistory');
            
            // Clear UI messages (except welcome message)
            const messages = elements.chatMessages.querySelectorAll('.message, .error-message');
            messages.forEach(msg => msg.remove());
            
            // Show a notification to user
            const notification = document.createElement('div');
            notification.className = 'error-message';
            notification.style.background = '#dbeafe';
            notification.style.borderColor = '#93c5fd';
            notification.style.color = '#1e40af';
            notification.innerHTML = `
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M1 4v6h6M23 20v-6h-6"/>
                    <path d="M20.49 9A9 9 0 0 0 5.64 5.64L1 10m22 4l-4.64 4.36A9 9 0 0 1 3.51 15"/>
                </svg>
                <span>Server restarted - chat history cleared for fresh start!</span>
            `;
            elements.chatMessages.appendChild(notification);
            
            // Remove notification after 5 seconds
            setTimeout(() => notification.remove(), 5000);
            
            // Store current session ID
            localStorage.setItem('serverSessionId', serverSessionId);
            
            return true; // Indicate that restart was detected
        }
        
        // Store current session ID
        localStorage.setItem('serverSessionId', serverSessionId);
        
        return false; // No restart detected
        
    } catch (error) {
        console.error('Failed to check server status:', error);
        return false;
    }
}

// Event Listeners
function setupEventListeners() {
    // Send button click
    elements.sendButton.addEventListener('click', handleSendMessage);

    // Enter key to send (Shift+Enter for new line)
    elements.messageInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            handleSendMessage();
        }
    });

    // Auto-resize textarea
    elements.messageInput.addEventListener('input', () => {
        adjustTextareaHeight();
        updateCharCount();
    });

    // Suggestion buttons
    document.querySelectorAll('.suggestion-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const query = btn.getAttribute('data-query');
            elements.messageInput.value = query;
            adjustTextareaHeight();
            updateCharCount();
            handleSendMessage();
        });
    });
}

// Adjust textarea height dynamically
function adjustTextareaHeight() {
    const textarea = elements.messageInput;
    textarea.style.height = 'auto';
    textarea.style.height = Math.min(textarea.scrollHeight, 120) + 'px';
}

// Update character count
function updateCharCount() {
    const count = elements.messageInput.value.length;
    elements.charCount.textContent = count;
    
    if (count > 1800) {
        elements.charCount.style.color = 'var(--error-color)';
    } else {
        elements.charCount.style.color = 'var(--text-secondary)';
    }
}

// Handle send message
async function handleSendMessage() {
    const message = elements.messageInput.value.trim();
    
    if (!message || state.isProcessing) return;
    
    // Check for server restart before sending message
    await checkServerRestart();
    
    // Clear input
    elements.messageInput.value = '';
    adjustTextareaHeight();
    updateCharCount();
    
    // Remove welcome message if it exists
    const welcomeMessage = document.querySelector('.welcome-message');
    if (welcomeMessage) {
        welcomeMessage.remove();
    }
    
    // Add user message to UI
    addMessage(message, 'user');
    
    // Set processing state
    state.isProcessing = true;
    elements.sendButton.disabled = true;
    updateStatus('connecting', 'Processing...');
    
    // Show typing indicator
    const typingId = showTypingIndicator();
    
    try {
        // Send to LLM API (you'll implement this later)
        const response = await sendToLLM(message);
        
        // Remove typing indicator
        removeTypingIndicator(typingId);
        
        // Add assistant response
        addMessage(response, 'assistant');
        
        updateStatus('success', 'Ready');
    } catch (error) {
        console.error('Error sending message:', error);
        
        // Remove typing indicator
        removeTypingIndicator(typingId);
        
        // Show error message
        showErrorMessage(error.message || 'Failed to get response. Please try again.');
        
        updateStatus('error', 'Error');
        
        // Reset status after 3 seconds
        setTimeout(() => {
            updateStatus('success', 'Ready');
        }, 3000);
    } finally {
        state.isProcessing = false;
        elements.sendButton.disabled = false;
    }
}

// Add message to chat
function addMessage(text, role) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${role}`;
    
    const avatar = document.createElement('div');
    avatar.className = 'message-avatar';
    avatar.innerHTML = role === 'user' 
        ? '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path><circle cx="12" cy="7" r="4"></circle></svg>'
        : '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 2v20M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"></path></svg>';
    
    const content = document.createElement('div');
    content.className = 'message-content';
    
    const bubble = document.createElement('div');
    bubble.className = 'message-bubble';
    bubble.textContent = text;
    
    const time = document.createElement('div');
    time.className = 'message-time';
    time.textContent = formatTime(new Date());
    
    content.appendChild(bubble);
    content.appendChild(time);
    messageDiv.appendChild(avatar);
    messageDiv.appendChild(content);
    
    elements.chatMessages.appendChild(messageDiv);
    
    // Save to history
    state.messageHistory.push({ role, text, timestamp: Date.now() });
    saveChatHistory();
    
    // Scroll to bottom
    scrollToBottom();
}

// Show typing indicator
function showTypingIndicator() {
    const typingId = 'typing-' + Date.now();
    const messageDiv = document.createElement('div');
    messageDiv.id = typingId;
    messageDiv.className = 'message assistant';
    
    const avatar = document.createElement('div');
    avatar.className = 'message-avatar';
    avatar.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 2v20M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"></path></svg>';
    
    const content = document.createElement('div');
    content.className = 'message-content';
    
    const bubble = document.createElement('div');
    bubble.className = 'message-bubble';
    
    const typingIndicator = document.createElement('div');
    typingIndicator.className = 'typing-indicator';
    typingIndicator.innerHTML = '<div class="typing-dot"></div><div class="typing-dot"></div><div class="typing-dot"></div>';
    
    bubble.appendChild(typingIndicator);
    content.appendChild(bubble);
    messageDiv.appendChild(avatar);
    messageDiv.appendChild(content);
    
    elements.chatMessages.appendChild(messageDiv);
    scrollToBottom();
    
    return typingId;
}

// Remove typing indicator
function removeTypingIndicator(typingId) {
    const element = document.getElementById(typingId);
    if (element) {
        element.remove();
    }
}

// Show error message
function showErrorMessage(message) {
    const errorDiv = document.createElement('div');
    errorDiv.className = 'error-message';
    errorDiv.innerHTML = `
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <circle cx="12" cy="12" r="10"></circle>
            <line x1="12" y1="8" x2="12" y2="12"></line>
            <line x1="12" y1="16" x2="12.01" y2="16"></line>
        </svg>
        <span>${message}</span>
    `;
    
    elements.chatMessages.appendChild(errorDiv);
    scrollToBottom();
    
    // Auto remove after 5 seconds
    setTimeout(() => {
        errorDiv.remove();
    }, 5000);
}

// Send to LLM API
async function sendToLLM(message) {
    try {
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                message: message,
                history: state.messageHistory
            })
        });
        
        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.error || `API error: ${response.status}`);
        }
        
        const data = await response.json();
        return data.response;
        
    } catch (error) {
        console.error('Error calling API:', error);
        throw error;
    }
}

// Get API key (placeholder)
async function getApiKey() {
    // API key is stored on backend in .env
    // Check if it's configured
    try {
        const response = await fetch('/api/status');
        const data = await response.json();
        return data.llm_configured ? 'configured' : null;
    } catch (error) {
        console.error('Error checking API status:', error);
        return null;
    }
}

// Update connection status
function updateStatus(status, text) {
    elements.statusDot.className = 'status-dot';
    if (status !== 'success') {
        elements.statusDot.classList.add(status);
    }
    elements.statusText.textContent = text;
}

// Format time
function formatTime(date) {
    return date.toLocaleTimeString('en-US', {
        hour: 'numeric',
        minute: '2-digit',
        hour12: true
    });
}

// Scroll to bottom
function scrollToBottom() {
    elements.chatMessages.scrollTo({
        top: elements.chatMessages.scrollHeight,
        behavior: 'smooth'
    });
}

// Save chat history to localStorage
function saveChatHistory() {
    try {
        localStorage.setItem('chatHistory', JSON.stringify(state.messageHistory));
    } catch (error) {
        console.error('Failed to save chat history:', error);
    }
}

// Load chat history from localStorage
function loadChatHistory() {
    try {
        const saved = localStorage.getItem('chatHistory');
        if (saved) {
            state.messageHistory = JSON.parse(saved);
            
            // Only load recent messages (last 50)
            const recentMessages = state.messageHistory.slice(-50);
            
            if (recentMessages.length > 0) {
                // Remove welcome message
                const welcomeMessage = document.querySelector('.welcome-message');
                if (welcomeMessage) {
                    welcomeMessage.remove();
                }
                
                // Restore messages
                recentMessages.forEach(msg => {
                    addMessageFromHistory(msg.text, msg.role);
                });
            }
        }
    } catch (error) {
        console.error('Failed to load chat history:', error);
    }
}

// Add message from history (without saving again)
function addMessageFromHistory(text, role) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${role}`;
    
    const avatar = document.createElement('div');
    avatar.className = 'message-avatar';
    avatar.innerHTML = role === 'user' 
        ? '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path><circle cx="12" cy="7" r="4"></circle></svg>'
        : '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 2v20M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"></path></svg>';
    
    const content = document.createElement('div');
    content.className = 'message-content';
    
    const bubble = document.createElement('div');
    bubble.className = 'message-bubble';
    bubble.textContent = text;
    
    content.appendChild(bubble);
    messageDiv.appendChild(avatar);
    messageDiv.appendChild(content);
    
    elements.chatMessages.appendChild(messageDiv);
}

// Clear chat history
function clearChatHistory() {
    state.messageHistory = [];
    localStorage.removeItem('chatHistory');
    elements.chatMessages.innerHTML = '';
    // Restore welcome message if needed
    location.reload();
}

// Initialize app when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
} else {
    init();
}

// Export functions for potential use
window.chatApp = {
    clearHistory: clearChatHistory,
    state: state,
};

