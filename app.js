// Update the registerUser function
async function registerUser() {
    let name = document.getElementById("usernameInput").value.trim();
    
    if (!name) {
        alert("Please enter your name to begin!");
        return;
    }

    try {
        updateProgressBar(50);
        const res = await fetch(`${BASE_URL}/register`, {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({ name })
        });

        const data = await res.json();
        user = data.user;
        
        updateProgressBar(100);
        showNotification(`Welcome, ${user.name}! Ready to explore?`);
        updateUserInfo();
        generateCuriositySuggestions();
        renderMap();
        
    } catch (error) {
        alert("Cannot connect to server. Make sure backend is running!");
        console.error("Registration error:", error);
    }
}

// Update the submitExplanation function
async function submitExplanation(xp, textareaId) {
    const explanation = document.getElementById(textareaId).value.trim();
    
    if (!explanation) {
        alert("Please write an explanation before submitting!");
        return;
    }

    try {
        const res = await fetch(`${BASE_URL}/update_xp`, {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({ 
                name: user.name, 
                xp: xp 
            })
        });

        const data = await res.json();
        user = data.user;

        alert(`🎉 Excellent thinking! You earned ${xp} XP.\n\nYour explanation: "${explanation}"`);
        renderGarden();
        
    } catch (error) {
        alert("Error submitting explanation. Please try again.");
        console.error("XP update error:", error);
    }
}

// Replace the simulateOpenAIResponse function with real API call
async function getAIResponse(message) {
    try {
        const response = await fetch(`${BASE_URL}/chat`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                message: message,
                user_context: {
                    level: user.level,
                    currentFeatures: featureLevels,
                    interests: user.interests
                }
            })
        });
        
        const data = await response.json();
        return data.reply;
    } catch (error) {
        console.error("AI API error:", error);
        return "I'm having trouble connecting right now. Please try again later!";
    }
}

// Update the sendMessage function
async function sendMessage() {
    const input = document.getElementById('chatInput');
    const message = input.value.trim();
    
    if (!message) return;
    
    addMessageToChat('user', message);
    input.value = '';
    
    const chatMessages = document.getElementById('chatMessages');
    const typingIndicator = document.createElement('div');
    typingIndicator.className = 'message ai';
    typingIndicator.innerHTML = `
        <div class="message-avatar">AI</div>
        <div class="message-content">
            <i class="fas fa-ellipsis-h"></i> Thinking...
        </div>
    `;
    chatMessages.appendChild(typingIndicator);
    chatMessages.scrollTop = chatMessages.scrollHeight;
    
    try {
        const response = await getAIResponse(message);
        
        chatMessages.removeChild(typingIndicator);
        addMessageToChat('ai', response);
        
    } catch (error) {
        chatMessages.removeChild(typingIndicator);
        addMessageToChat('ai', "I'm having trouble connecting right now. Please try again in a moment!");
        console.error("Chat error:", error);
    }
}