// Función para formatear el texto con Markdown simple
function formatMessage(text) {
    if (!text) return '';
    
    // Escapar caracteres HTML
    text = text.replace(/&/g, '&amp;')
               .replace(/</g, '&lt;')
               .replace(/>/g, '&gt;');
    
    // Formatear markdown básico
    text = text
        // Bold
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        // Italic
        .replace(/\*(.*?)\*/g, '<em>$1</em>')
        // Links
        .replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank">$1</a>')
        // Lists
        .replace(/^\s*[-*]\s+(.+)$/gm, '<li>$1</li>')
        // Precios
        .replace(/S\/(\d+(\.\d{2})?)/g, '<span class="price">S/$1</span>')
        // Emojis (mantener como están)
        .replace(/:[a-zA-Z0-9_+-]+:/g, match => match);
    
    // Envolver listas en <ul>
    if (text.includes('<li>')) {
        text = '<ul>' + text + '</ul>';
    }
    
    // Convertir saltos de línea en <br>
    text = text.replace(/\n/g, '<br>');
    
    return text;
}

// Función para manejar el tema oscuro
function initTheme() {
    const themeToggle = document.getElementById('theme-toggle');
    const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
    const savedTheme = localStorage.getItem('theme');
    
    // Aplicar tema inicial
    if (savedTheme === 'dark' || (!savedTheme && prefersDark)) {
        document.documentElement.setAttribute('data-theme', 'dark');
        themeToggle.querySelector('i').classList.replace('fa-moon', 'fa-sun');
    }
    
    // Manejar cambios de tema
    themeToggle.addEventListener('click', () => {
        const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
        const icon = themeToggle.querySelector('i');
        
        if (isDark) {
            document.documentElement.removeAttribute('data-theme');
            localStorage.setItem('theme', 'light');
            icon.classList.replace('fa-sun', 'fa-moon');
        } else {
            document.documentElement.setAttribute('data-theme', 'dark');
            localStorage.setItem('theme', 'dark');
            icon.classList.replace('fa-moon', 'fa-sun');
        }
    });
}

document.addEventListener('DOMContentLoaded', function() {
    const chatMessages = document.getElementById('chat-messages');
    const userInput = document.getElementById('user-input');
    const sendBtn = document.getElementById('send-btn');
    const suggestionsTrack = document.getElementById('suggestions-track');
    const carouselPrev = document.querySelector('.carousel-prev');
    const carouselNext = document.querySelector('.carousel-next');
    
    let currentScrollPosition = 0;
    
    // Sugerencias comunes que se mostrarán dinámicamente
    const commonSuggestions = [
        { text: "Ver ofertas del día", icon: "tag" },
        { text: "Política de devoluciones", icon: "exchange-alt" },
        { text: "Métodos de pago", icon: "credit-card" },
        { text: "Guía de tallas", icon: "ruler" },
        { text: "Ubicación de tienda", icon: "map-marker-alt" },
        { text: "Horario de atención", icon: "clock" },
        { text: "Últimas novedades", icon: "sparkles" },
        { text: "Ropa formal", icon: "user-tie" }
    ];

    // Función para inicializar el tema
    function initTheme() {
        const themeToggle = document.getElementById('theme-toggle');
        const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
        const savedTheme = localStorage.getItem('theme');
        
        if (savedTheme === 'dark' || (!savedTheme && prefersDark)) {
            document.documentElement.setAttribute('data-theme', 'dark');
            themeToggle.querySelector('i').classList.replace('fa-moon', 'fa-sun');
        }
        
        themeToggle.addEventListener('click', function() {
            const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
            const icon = themeToggle.querySelector('i');
            
            if (isDark) {
                document.documentElement.removeAttribute('data-theme');
                localStorage.setItem('theme', 'light');
                icon.classList.replace('fa-sun', 'fa-moon');
            } else {
                document.documentElement.setAttribute('data-theme', 'dark');
                localStorage.setItem('theme', 'dark');
                icon.classList.replace('fa-moon', 'fa-sun');
            }
        });
    }

    // Función para mostrar sugerencias
    function updateQuickSuggestions(filter = "") {
        quickSuggestions.innerHTML = '';
        const suggestionsToShow = filter 
            ? commonSuggestions.filter(s => s.text.toLowerCase().includes(filter.toLowerCase())).slice(0, 3)
            : commonSuggestions;

        suggestionsToShow.forEach(function(suggestion) {
            const chip = document.createElement('div');
            chip.className = 'suggestion-chip';
            chip.innerHTML = `<i class="fas fa-${suggestion.icon}"></i> ${suggestion.text}`;
            chip.onclick = function() {
                userInput.value = suggestion.text;
                handleSend();
            };
            quickSuggestions.appendChild(chip);
        });
    }

    // Función para mostrar indicador de escritura
    function showTypingIndicator() {
        const typingDiv = document.createElement('div');
        typingDiv.className = 'message bot typing';
        typingDiv.id = 'typing-indicator';
        
        // Agregar los puntos de animación
        for (let i = 0; i < 3; i++) {
            const dot = document.createElement('div');
            dot.className = 'typing-dot';
            typingDiv.appendChild(dot);
        }
        
        chatMessages.appendChild(typingDiv);
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    // Función para ocultar indicador de escritura
    function hideTypingIndicator() {
        const typingIndicator = document.getElementById('typing-indicator');
        if (typingIndicator) {
            typingIndicator.remove();
        }
    }

    // Función para agregar mensaje al chat
    function addMessage(text, isUser, sources = [], isError = false) {
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${isUser ? 'user' : 'bot'}`;

        if (isError) {
            messageDiv.className += ' error';
        }

        const textDiv = document.createElement('div');
        textDiv.className = 'message-content';
        textDiv.innerHTML = formatMessage(text);
        messageDiv.appendChild(textDiv);

        if (sources && sources.length > 0) {
            const sourcesDiv = document.createElement('div');
            sourcesDiv.className = 'sources';
            sourcesDiv.innerHTML = '<i class="fas fa-info-circle"></i> Fuentes: ' + 
                sources.map(source => `<span class="source-tag">${source}</span>`).join(' ');
            messageDiv.appendChild(sourcesDiv);
        }

        messageDiv.style.opacity = '0';
        messageDiv.style.transform = 'translateY(20px)';
        
        chatMessages.appendChild(messageDiv);

        requestAnimationFrame(function() {
            messageDiv.style.opacity = '1';
            messageDiv.style.transform = 'translateY(0)';
        });

        chatMessages.scrollTo({
            top: chatMessages.scrollHeight,
            behavior: 'smooth'
        });

        if (!isUser && !isError) {
            updateQuickSuggestions();
        }
    }

    // Función para enviar pregunta al servidor
    async function askQuestion(question) {
        try {
            const response = await fetch('/ask', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ question }),
            });

            if (!response.ok) {
                throw new Error('Error en la respuesta del servidor');
            }

            return await response.json();
        } catch (error) {
            console.error('Error:', error);
            return {
                answer: 'Lo siento, hubo un error al procesar tu pregunta. Por favor, intenta nuevamente.',
                sources: []
            };
        }
    }

    // Función para manejar el envío de mensajes
    async function handleSend() {
        const question = userInput.value.trim();
        if (!question) return;

        userInput.disabled = true;
        sendBtn.disabled = true;

        addMessage(question, true);
        userInput.value = '';
        showTypingIndicator();

        try {
            const { answer, sources } = await askQuestion(question);
            hideTypingIndicator();
            await new Promise(resolve => setTimeout(resolve, 500));
            addMessage(answer, false, sources);
        } catch (error) {
            hideTypingIndicator();
            addMessage('Lo siento, hubo un error al procesar tu pregunta. ¿Podrías intentarlo de nuevo? 😅', false, [], true);
        } finally {
            userInput.disabled = false;
            sendBtn.disabled = false;
            userInput.focus();
        }
    }

    // Event listeners
    sendBtn.addEventListener('click', handleSend);
    userInput.addEventListener('keypress', function(e) {
        if (e.key === 'Enter') {
            handleSend();
        }
    });

    // Inicialización
    initTheme();
    initCarousel();
    userInput.focus();
});

    // Sugerencias comunes que se mostrarán dinámicamente
    const commonSuggestions = [
        { text: "Ver ofertas del día", icon: "tag" },
        { text: "Política de devoluciones", icon: "exchange-alt" },
        { text: "Métodos de pago", icon: "credit-card" },
        { text: "Guía de tallas", icon: "ruler" },
        { text: "Ubicación de tienda", icon: "map-marker-alt" },
        { text: "Horario de atención", icon: "clock" },
        { text: "Últimas novedades", icon: "sparkles" },
        { text: "Ropa formal", icon: "user-tie" }
    ];

    // Función para mostrar sugerencias dinámicas
    function updateQuickSuggestions(filter = "") {
        quickSuggestions.innerHTML = '';
        const filteredSuggestions = commonSuggestions.filter(s => 
            s.text.toLowerCase().includes(filter.toLowerCase())
        );

        const suggestionsToShow = filter ? filteredSuggestions.slice(0, 3) : commonSuggestions;
        suggestionsToShow.forEach(suggestion => {
            const chip = document.createElement('div');
            chip.className = 'suggestion-chip';
            chip.innerHTML = `<i class="fas fa-${suggestion.icon}"></i> ${suggestion.text}`;
            chip.onclick = () => {
                userInput.value = suggestion.text;
                handleSend();
            };
            quickSuggestions.appendChild(chip);
        });
        }
    

        // Manejo del carrusel de sugerencias
    function initCarousel() {
        const scrollAmount = 200;
        const maxScroll = suggestionsTrack.scrollWidth - suggestionsTrack.clientWidth;

        function updateButtons() {
            carouselPrev.disabled = currentScrollPosition <= 0;
            carouselNext.disabled = currentScrollPosition >= maxScroll;
        }

        carouselPrev.addEventListener('click', () => {
            currentScrollPosition = Math.max(0, currentScrollPosition - scrollAmount);
            suggestionsTrack.style.transform = `translateX(-${currentScrollPosition}px)`;
            updateButtons();
        });

        carouselNext.addEventListener('click', () => {
            currentScrollPosition = Math.min(maxScroll, currentScrollPosition + scrollAmount);
            suggestionsTrack.style.transform = `translateX(-${currentScrollPosition}px)`;
            updateButtons();
        });

        // Inicializar estado de botones
        updateButtons();

        // Manejar clics en las sugerencias
        suggestionsTrack.querySelectorAll('.suggestion-chip').forEach(chip => {
            chip.addEventListener('click', () => {
                const question = chip.dataset.question;
                userInput.value = question;
                handleSend();
            });
        });
    }

    // Función para mostrar el indicador de escritura
    function showTypingIndicator() {
        const typingDiv = document.createElement('div');
        typingDiv.className = 'message bot typing';
        typingDiv.id = 'typing-indicator';
        
        // Agregar los puntos de animación
        for (let i = 0; i < 3; i++) {
            const dot = document.createElement('div');
            dot.className = 'typing-dot';
            typingDiv.appendChild(dot);
        }
        
        chatMessages.appendChild(typingDiv);
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    // Función para ocultar el indicador de escritura
    function hideTypingIndicator() {
        const typingIndicator = document.getElementById('typing-indicator');
        if (typingIndicator) {
            typingIndicator.remove();
        }
    }

    // Función para agregar un mensaje al chat con formato mejorado
    function addMessage(text, isUser, sources = [], isError = false) {
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${isUser ? 'user' : 'bot'}`;

        if (isError) {
            messageDiv.className += ' error';
        }

        // Formatear el texto con Markdown simple y emojis
        const formattedText = formatMessage(text);
        
        const textDiv = document.createElement('div');
        textDiv.className = 'message-content';
        textDiv.innerHTML = formattedText;
        messageDiv.appendChild(textDiv);

        if (sources && sources.length > 0) {
            const sourcesDiv = document.createElement('div');
            sourcesDiv.className = 'sources';
            sourcesDiv.innerHTML = '<i class="fas fa-info-circle"></i> Fuentes: ' + 
                sources.map(source => `<span class="source-tag">${source}</span>`).join(' ');
            messageDiv.appendChild(sourcesDiv);
        }

        // Ocultar inicialmente el mensaje
        messageDiv.style.opacity = '0';
        messageDiv.style.transform = 'translateY(20px)';
        
        chatMessages.appendChild(messageDiv);

        // Animar la entrada del mensaje
        requestAnimationFrame(() => {
            messageDiv.style.opacity = '1';
            messageDiv.style.transform = 'translateY(0)';
        });

        // Scroll suave al fondo
        chatMessages.scrollTo({
            top: chatMessages.scrollHeight,
            behavior: 'smooth'
        });

        // Si es mensaje del bot, agregar sugerencias contextuales
        if (!isUser && !isError) {
            addContextualSuggestions(text);
        }
    }

    // Función para enviar pregunta al servidor
    async function askQuestion(question) {
        try {
            const response = await fetch('/ask', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ question }),
            });

            if (!response.ok) {
                throw new Error('Error en la respuesta del servidor');
            }

            const data = await response.json();
            return data;

        } catch (error) {
            console.error('Error:', error);
            return {
                answer: 'Lo siento, hubo un error al procesar tu pregunta. Por favor, intenta nuevamente.',
                sources: []
            };
        }
    }

    // Función para manejar el envío de mensajes
    async function handleSend() {
        const question = userInput.value.trim();
        if (!question) return;

        // Deshabilitar el input y botón mientras se procesa
        userInput.disabled = true;
        sendBtn.disabled = true;

        // Agregar mensaje del usuario con animación
        addMessage(question, true);
        
        // Limpiar input
        userInput.value = '';

        // Mostrar indicador de escritura
        showTypingIndicator();

        try {
            // Obtener respuesta
            const { answer, sources } = await askQuestion(question);
            
            // Ocultar indicador de escritura
            hideTypingIndicator();
            
            // Pequeña pausa para hacer la interacción más natural
            await new Promise(resolve => setTimeout(resolve, 500));
            
            // Mostrar respuesta con animación
            addMessage(answer, false, sources);

        } catch (error) {
            hideTypingIndicator();
            addMessage('Lo siento, hubo un error al procesar tu pregunta. ¿Podrías intentarlo de nuevo? 😅', false, [], true);
        } finally {
            // Rehabilitar input y botón
            userInput.disabled = false;
            sendBtn.disabled = false;
            userInput.focus();
        }
    }

    // Event listeners
    sendBtn.addEventListener('click', handleSend);
    userInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            handleSend();
        }
    });

    // Función para agregar sugerencias contextuales basadas en la respuesta del bot
    function addContextualSuggestions(text) {
        const suggestions = [];
        
        // Analizar el texto para generar sugerencias relevantes
        if (text.toLowerCase().includes('precio') || text.toLowerCase().includes('s/')) {
            suggestions.push('Ver más productos similares');
        }
        if (text.toLowerCase().includes('talla')) {
            suggestions.push('Guía de tallas');
            suggestions.push('Política de cambios');
        }
        if (text.toLowerCase().includes('color') || text.toLowerCase().includes('disponible')) {
            suggestions.push('Ver otros colores disponibles');
        }
        if (text.toLowerCase().includes('devolución') || text.toLowerCase().includes('cambio')) {
            suggestions.push('¿Cómo hacer una devolución?');
            suggestions.push('Ubicación de la tienda');
        }
        
        // Agregar las sugerencias al DOM
        if (suggestions.length > 0) {
            const suggestionsDiv = document.createElement('div');
            suggestionsDiv.className = 'suggestions';
            
            suggestions.forEach(suggestion => {
                const chip = document.createElement('div');
                chip.className = 'suggestion-chip';
                chip.textContent = suggestion;
                chip.onclick = () => {
                    userInput.value = suggestion;
                    handleSend();
                };
                suggestionsDiv.appendChild(chip);
            });
            
            chatMessages.lastElementChild.appendChild(suggestionsDiv);
        }
    }

    // Enfocar el input al cargar
    userInput.focus();
;