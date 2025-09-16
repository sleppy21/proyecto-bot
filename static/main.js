// Configuración principal
const CONFIG = {
    TYPING_SPEED: 50,
    MAX_RETRIES: 3,
    ANIMATION_DURATION: 300,
    DEBOUNCE_DELAY: 300,
    ERROR_MESSAGES: {
        NETWORK: "Parece que hay un problema de conexión. Por favor, verifica tu internet y vuelve a intentar.",
        SERVER: "El servidor está teniendo problemas. Por favor, intenta de nuevo en unos momentos.",
        GENERAL: "Ocurrió un error inesperado. Por favor, intenta de nuevo."
    }
};

// Utilidades
const utils = {
    debounce(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    },

    async typeWriter(text, element) {
        const words = text.split(' ');
        let currentText = '';
        
        for (const word of words) {
            currentText += word + ' ';
            element.textContent = currentText.trim();
            await new Promise(resolve => setTimeout(resolve, CONFIG.TYPING_SPEED));
        }
    }
};

// Clase para manejar sugerencias
class SuggestionsManager {
    constructor() {
        this.suggestions = [
            { text: "Ver ofertas del día", icon: "tag" },
            { text: "Política de devoluciones", icon: "exchange-alt" },
            { text: "Métodos de pago", icon: "credit-card" },
            { text: "Guía de tallas", icon: "ruler" },
            { text: "Ubicación de tienda", icon: "map-marker-alt" },
            { text: "Horario de atención", icon: "clock" },
            { text: "Últimas novedades", icon: "sparkles" },
            { text: "Ropa formal", icon: "user-tie" }
        ];
    }

    filterSuggestions(query = "") {
        return this.suggestions.filter(s => 
            s.text.toLowerCase().includes(query.toLowerCase())
        ).slice(0, 3);
    }

    generateHTML(suggestions) {
        return suggestions.map(suggestion => `
            <button type="button" class="suggestion-chip" data-question="${suggestion.text}">
                <i class="fas fa-${suggestion.icon}" aria-hidden="true"></i>
                ${suggestion.text}
            </button>
        `).join('');
    }

    updateContextual(text) {
        const suggestions = [];
        const lowerText = text.toLowerCase();
        
        if (lowerText.includes('precio') || lowerText.includes('s/')) {
            suggestions.push({text: 'Ver más productos similares', icon: 'tags'});
        }
        if (lowerText.includes('talla')) {
            suggestions.push({text: 'Guía de tallas', icon: 'ruler'});
            suggestions.push({text: 'Política de cambios', icon: 'exchange-alt'});
        }
        if (lowerText.includes('color') || lowerText.includes('disponible')) {
            suggestions.push({text: 'Ver otros colores disponibles', icon: 'palette'});
        }
        if (lowerText.includes('devolución') || lowerText.includes('cambio')) {
            suggestions.push({text: 'Ubicación de la tienda', icon: 'map-marker-alt'});
            suggestions.push({text: '¿Cómo hacer una devolución?', icon: 'undo'});
        }
        
        return suggestions;
    }
}

// Clase principal del chat
class ChatAssistant {
    constructor() {
        this.initializeElements();
        this.initializeEventListeners();
        this.initializeTheme();
        this.suggestionsManager = new SuggestionsManager();
        this.setupAccessibility();
        this.retryCount = 0;
    }

    initializeElements() {
        this.chatMessages = document.getElementById('chat-messages');
        this.userInput = document.getElementById('user-input');
        this.sendBtn = document.getElementById('send-btn');
        this.chatForm = document.getElementById('chat-form');
        this.quickSuggestions = document.getElementById('quick-suggestions');
        this.themeToggle = document.getElementById('theme-toggle');
    }

    initializeEventListeners() {
        this.chatForm.addEventListener('submit', (e) => this.handleSubmit(e));
        this.userInput.addEventListener('input', utils.debounce(
            () => this.handleInputChange(), 
            CONFIG.DEBOUNCE_DELAY
        ));
        
        // Escuchar clics en sugerencias
        document.addEventListener('click', (e) => {
            const suggestionChip = e.target.closest('.suggestion-chip');
            if (suggestionChip) {
                const question = suggestionChip.dataset.question;
                if (question) {
                    this.userInput.value = question;
                    this.handleSubmit(new Event('submit'));
                }
            }
        });
    }

    initializeTheme() {
        const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
        const savedTheme = localStorage.getItem('theme');
        
        if (savedTheme === 'dark' || (!savedTheme && prefersDark)) {
            document.documentElement.setAttribute('data-theme', 'dark');
            this.themeToggle.querySelector('i').classList.replace('fa-moon', 'fa-sun');
        }

        this.themeToggle.addEventListener('click', () => this.toggleTheme());
    }

    toggleTheme() {
        const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
        const icon = this.themeToggle.querySelector('i');
        
        if (isDark) {
            document.documentElement.removeAttribute('data-theme');
            localStorage.setItem('theme', 'light');
            icon.classList.replace('fa-sun', 'fa-moon');
        } else {
            document.documentElement.setAttribute('data-theme', 'dark');
            localStorage.setItem('theme', 'dark');
            icon.classList.replace('fa-moon', 'fa-sun');
        }
    }

    async typeWriter(text, element) {
        let i = 0;
        const speed = 20; // velocidad de escritura en ms
        const punctuationPause = 150; // pausa extra para puntuación
        
        while (i < text.length) {
            const char = text.charAt(i);
            element.innerHTML += char;
            
            // Pausa extra en signos de puntuación para efecto más natural
            if (['.', '!', '?', ':'].includes(char)) {
                await new Promise(resolve => setTimeout(resolve, punctuationPause));
            } else {
                await new Promise(resolve => setTimeout(resolve, speed));
            }
            i++;
        }
    }

    async handleSubmit(e) {
        e.preventDefault();
        const question = this.userInput.value.trim();
        if (!question) return;

        this.setInputState(false);
        this.addMessage(question, true);
        this.userInput.value = '';
        this.showTypingIndicator();

        try {
            const response = await this.askQuestion(question);
            this.hideTypingIndicator();
            
            if (response.error) {
                throw new Error(response.error);
            }

            // Pequeña pausa antes de comenzar a escribir
            await new Promise(resolve => setTimeout(resolve, 500));
            
            await this.addMessage(response.answer, false);
            
            // Actualizar sugerencias basadas en la respuesta
            const contextualSuggestions = this.suggestionsManager.updateContextual(response.answer);
            this.quickSuggestions.innerHTML = this.suggestionsManager.generateHTML(contextualSuggestions);
            
        } catch (error) {
            this.hideTypingIndicator();
            await this.addMessage(
                'Lo siento, estoy teniendo problemas para procesar tu pregunta. ¿Podrías intentarlo de nuevo? 😅',
                false, 
                [], 
                true
            );
        } finally {
            this.setInputState(true);
            this.userInput.focus();
        }
    }

    handleInputChange() {
        const query = this.userInput.value.trim();
        const filteredSuggestions = this.suggestionsManager.filterSuggestions(query);
        this.quickSuggestions.innerHTML = this.suggestionsManager.generateHTML(filteredSuggestions);
    }

    async askQuestion(question) {
        const response = await fetch('/ask', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ question })
        });

        if (!response.ok) {
            throw new Error('Error en la respuesta del servidor');
        }

        return await response.json();
    }

    async addMessage(text, isUser, sources = [], isError = false) {
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${isUser ? 'user' : 'bot'}`;
        if (isError) messageDiv.className += ' error';

        const contentDiv = document.createElement('div');
        contentDiv.className = 'message-content';
        messageDiv.appendChild(contentDiv);

        // Agregar el div al chat pero invisible inicialmente
        messageDiv.style.opacity = '0';
        messageDiv.style.transform = 'translateY(20px)';
        this.chatMessages.appendChild(messageDiv);
        
        // Forzar reflow para la animación
        messageDiv.offsetHeight;
        
        // Hacer visible con animación
        messageDiv.style.opacity = '1';
        messageDiv.style.transform = 'translateY(0)';

        // Si es mensaje del usuario, mostrar inmediatamente
        if (isUser) {
            contentDiv.innerHTML = this.formatMessage(text);
        } else {
            // Para mensajes del bot, usar efecto de escritura
            await this.typeWriter(text, contentDiv);
        }

        this.scrollToBottom();
    }

    formatMessage(text) {
        if (!text) return '';
        
        // Escapar HTML
        text = text.replace(/&/g, '&amp;')
                   .replace(/</g, '&lt;')
                   .replace(/>/g, '&gt;');
        
        // Formatear markdown y elementos especiales
        return text
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            .replace(/\*(.*?)\*/g, '<em>$1</em>')
            .replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>')
            .replace(/^\s*[-*]\s+(.+)$/gm, '<li>$1</li>')
            .replace(/S\/(\d+(\.\d{2})?)/g, '<span class="price">S/$1</span>')
            .replace(/\n/g, '<br>')
            .replace(/(^|\s)#([^\s#]+)/g, '$1<span class="hashtag">#$2</span>')
            .replace(/:[a-zA-Z0-9_+-]+:/g, match => match); // Preservar emojis
    }

    showTypingIndicator() {
        const typingDiv = document.createElement('div');
        typingDiv.className = 'message bot typing';
        typingDiv.id = 'typing-indicator';
        typingDiv.innerHTML = `
            <div class="typing-dots">
                <div class="typing-dot"></div>
                <div class="typing-dot"></div>
                <div class="typing-dot"></div>
            </div>
        `;
        
        this.chatMessages.appendChild(typingDiv);
        this.scrollToBottom();
    }

    hideTypingIndicator() {
        const typingIndicator = document.getElementById('typing-indicator');
        if (typingIndicator) {
            typingIndicator.remove();
        }
    }

    setInputState(enabled) {
        this.userInput.disabled = !enabled;
        this.sendBtn.disabled = !enabled;
    }

    scrollToBottom() {
        this.chatMessages.scrollTo({
            top: this.chatMessages.scrollHeight,
            behavior: 'smooth'
        });
    }

    updateSuggestions(filter = "") {
        const filteredSuggestions = this.suggestionsManager.filterSuggestions(filter);
        this.quickSuggestions.innerHTML = this.suggestionsManager.generateHTML(filteredSuggestions);
    }

    setupAccessibility() {
        // Manejar navegación por teclado
        this.chatMessages.addEventListener('keydown', (e) => {
            if (e.key === 'Tab') {
                const focusableElements = this.chatMessages.querySelectorAll(
                    'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
                );
                this.handleTabNavigation(e, Array.from(focusableElements));
            }
        });

        // Anunciar mensajes nuevos para lectores de pantalla
        const observer = new MutationObserver((mutations) => {
            mutations.forEach((mutation) => {
                if (mutation.addedNodes.length) {
                    mutation.addedNodes.forEach((node) => {
                        if (node.classList?.contains('message')) {
                            const text = node.textContent;
                            const role = node.getAttribute('role') || 'message';
                            const announcement = `Nuevo ${role}: ${text}`;
                            this.announceForScreenReader(announcement);
                        }
                    });
                }
            });
        });

        observer.observe(this.chatMessages, { childList: true });
    }

    handleTabNavigation(event, elements) {
        const firstElement = elements[0];
        const lastElement = elements[elements.length - 1];

        if (event.shiftKey && document.activeElement === firstElement) {
            lastElement.focus();
            event.preventDefault();
        } else if (!event.shiftKey && document.activeElement === lastElement) {
            firstElement.focus();
            event.preventDefault();
        }
    }

    announceForScreenReader(text) {
        const announce = document.createElement('div');
        announce.setAttribute('aria-live', 'polite');
        announce.classList.add('sr-only');
        announce.textContent = text;
        document.body.appendChild(announce);
        setTimeout(() => announce.remove(), 1000);
    }
}

// Inicializar cuando el DOM esté listo
document.addEventListener('DOMContentLoaded', () => {
    const chatAssistant = new ChatAssistant();

    // Service Worker para PWA
    if ('serviceWorker' in navigator) {
        navigator.serviceWorker.register('/sw.js').catch(error => {
            console.log('Service Worker registration failed:', error);
        });
    }
});