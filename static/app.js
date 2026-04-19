// DOM elements
const chatContainer = document.getElementById('chat');
const userInput = document.getElementById('input');
const sendButton = document.getElementById('button');
const chatHistoryButton = document.getElementById('chat-history');
const newChatButton = document.getElementById('new-chat');
const historyModal = document.getElementById('history-modal');
const historyClose = document.getElementById('history-close');
const historyList = document.getElementById('history-list');

// Function to ensure chat scrolls to the bottom properly
function scrollToBottom() {
    // Scroll immediately
    chatContainer.scrollTop = chatContainer.scrollHeight;
    
    // Scroll again after a short delay to handle rendering
    setTimeout(() => {
        chatContainer.scrollTop = chatContainer.scrollHeight;
    }, 50);
    
    // Final scroll after images and other resources might have loaded
    setTimeout(() => {
        chatContainer.scrollTop = chatContainer.scrollHeight;
    }, 300);
}

// State variables for controlling behavior
let isProcessing = false;
let currentConversationId = null;
let currentUserId = "default_user";

// Event listeners
document.addEventListener('DOMContentLoaded', function() {
    // Initialize the chat with a welcome message
    // Reset the chat state first to ensure we get a proper welcome message with buttons
    fetch('/reset-chat', {
        method: 'POST'
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
           // Set conversation tracking variables
            if (data.conversation_id) {
                currentConversationId = data.conversation_id;
            }
            
            if (data.user_id) {
                currentUserId = data.user_id;
            }
            
            // Display welcome message directly from the response
            if (data.answer) {
                displayBotMessage(data.answer);
            } else {
                // Fallback to get the welcome message if not in response
                sendMessageToBackend('');
            }
        }
    })
    .catch(error => {
        console.error('Error resetting chat:', error);
        // Try to get welcome message anyway
        sendMessageToBackend('');
    });
    
    // Add event listeners
    sendButton.addEventListener('click', sendMessage);
    userInput.addEventListener('keyup', function(event) {
        if (event.key === 'Enter') {
            sendMessage();
        }
    });
    
    // Chat history modal
    chatHistoryButton.addEventListener('click', showChatHistory);
    historyClose.addEventListener('click', function() {
        historyModal.style.display = 'none';
    });
    
    // New chat button
    newChatButton.addEventListener('click', function() {
        // Reset the chat on the backend
        fetch('/reset-chat', {
            method: 'POST'
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                // Clear chat container
                chatContainer.innerHTML = '';
                
                // Update conversation tracking with the new IDs from the server
                if (data.conversation_id) {
                    currentConversationId = data.conversation_id;
                }
                
                if (data.user_id) {
                    currentUserId = data.user_id;
                }
                // Display welcome message directly from the response
                if (data.answer) {
                    displayBotMessage(data.answer);
                } else {
                    // Fallback to get the welcome message if not in response
                    sendMessageToBackend('');
                }
            }
        })
        .catch(error => console.error('Error resetting chat:', error));
    });
    
    // Close modal on background click
    window.addEventListener('click', function(event) {
        if (event.target === historyModal) {
            historyModal.style.display = 'none';
        }
    });
});

/**
 * Display user message in the chat container
 */
function displayUserMessage(message) {
    const messageWrapper = document.createElement('div');
    messageWrapper.className = 'message-wrapper';
    
    const messageElement = document.createElement('div');
    messageElement.className = 'message user';
    
    const avatarElement = document.createElement('div');
    avatarElement.className = 'avatar';
    
    const textElement = document.createElement('div');
    textElement.className = 'text';
    textElement.innerText = message;
    
    // Add action buttons for user message (copy) - outside of the message
    const actionsElement = document.createElement('div');
    actionsElement.className = 'actions';
    
    // Add copy button
    const copyButton = document.createElement('i');
    copyButton.className = 'fas fa-copy copy-btn';
    copyButton.title = 'Copy to clipboard';
    copyButton.addEventListener('click', function() {
        navigator.clipboard.writeText(message.trim())
            .then(() => {
                copyButton.classList.add('copied');
                showCopyFeedback(copyButton, "Copied to clipboard!");
                
                setTimeout(() => {
                    copyButton.classList.remove('copied');
                }, 2000);
            })
            .catch(err => {
                console.error('Failed to copy: ', err);
                showCopyFeedback(copyButton, "Failed to copy!");
            });
    });
    
    actionsElement.appendChild(copyButton);
    
    // Construct message
    messageElement.appendChild(avatarElement);
    messageElement.appendChild(textElement);
    
    // Add message and actions to the wrapper
    messageWrapper.appendChild(messageElement);
    messageWrapper.appendChild(actionsElement);
    
    chatContainer.appendChild(messageWrapper);
    
    // Scroll to bottom of chat
    scrollToBottom();
}

/**
 * Display bot message in the chat container
 */
function displayBotMessage(message, showActions = true) {
    const messageWrapper = document.createElement('div');
    messageWrapper.className = 'message-wrapper';
    
    const messageElement = document.createElement('div');
    messageElement.className = 'message bot';
    
    const avatarElement = document.createElement('div');
    avatarElement.className = 'avatar';
    
    const textElement = document.createElement('div');
    textElement.className = 'text';
    textElement.innerHTML = message;
    
    // Construct message
    messageElement.appendChild(avatarElement);
    messageElement.appendChild(textElement);
    
    // Add message to the wrapper
    messageWrapper.appendChild(messageElement);
    
    // Add action buttons for message (like, dislike, copy) - outside of the message
    if (showActions) {
        const actionsElement = document.createElement('div');
        actionsElement.className = 'actions';
        
        // Add like button
        const likeButton = document.createElement('i');
        likeButton.className = 'fas fa-thumbs-up like-btn';
        likeButton.title = 'Like this response';
        likeButton.addEventListener('click', function() {
            // Toggle active class
            likeButton.classList.toggle('active');
            // Remove active from dislike if it's active
            dislikeButton.classList.remove('active');
            showCopyFeedback(likeButton, "Thanks for your feedback!");
        });
        
        // Add dislike button
        const dislikeButton = document.createElement('i');
        dislikeButton.className = 'fas fa-thumbs-down dislike-btn';
        dislikeButton.title = 'Dislike this response';
        dislikeButton.addEventListener('click', function() {
            // Toggle active class
            dislikeButton.classList.toggle('active');
            // Remove active from like if it's active
            likeButton.classList.remove('active');
            showCopyFeedback(dislikeButton, "Thanks for your feedback!");
        });
        
        // Add copy button
        const copyButton = document.createElement('i');
        copyButton.className = 'fas fa-copy copy-btn';
        copyButton.title = 'Copy to clipboard';
        copyButton.addEventListener('click', function() {
            // Extract only text content from the message (removing HTML)
            const tempDiv = document.createElement('div');
            tempDiv.innerHTML = message;
            const textToCopy = tempDiv.textContent || tempDiv.innerText || "";
            
            navigator.clipboard.writeText(textToCopy.trim())
                .then(() => {
                    // Show copy feedback
                    copyButton.classList.add('copied');
                    showCopyFeedback(copyButton, "Copied to clipboard!");
                    
                    // Remove the copied class after 2 seconds
                    setTimeout(() => {
                        copyButton.classList.remove('copied');
                    }, 2000);
                })
                .catch(err => {
                    console.error('Failed to copy: ', err);
                    showCopyFeedback(copyButton, "Failed to copy!");
                });
        });
        
        // Add buttons in order
        actionsElement.appendChild(likeButton);
        actionsElement.appendChild(dislikeButton);
        actionsElement.appendChild(copyButton);
        
        // Add actions to the wrapper
        messageWrapper.appendChild(actionsElement);
    }
    
    chatContainer.appendChild(messageWrapper);
    
    // Scroll to bottom of chat
    scrollToBottom();
    
    // Add copy functionality to all code blocks
    addCopyFunctionality();
}

/**
 * Send message to backend API
 */
async function sendMessageToBackend(message) {
    if (isProcessing) return;
    
    isProcessing = true;
    
    try {
        const response = await fetch('/predict', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                message: message,
                conversation_id: currentConversationId,
                user_id: currentUserId
            })
        });
        
        const data = await response.json();
        displayBotMessage(data.answer);
        
        // Store the conversation ID if it was a new conversation
        if (data.conversation_id && !currentConversationId) {
            currentConversationId = data.conversation_id;
        }
        
        // Store the user ID if provided
        if (data.user_id) {
            currentUserId = data.user_id;
        }
        
        // Enable UI after response
        isProcessing = false;
        userInput.disabled = false;
        sendButton.disabled = false;
        
    } catch (error) {
        console.error('Error sending message to backend:', error);
        displayBotMessage('Sorry, I encountered an error processing your request. Please try again later.');
        
        // Enable UI even on error
        isProcessing = false;
        userInput.disabled = false;
        sendButton.disabled = false;
    }
}

/**
 * Send message when the user clicks the send button or presses Enter
 */
async function sendMessage() {
    const message = userInput.value.trim();
    
    if (message === '') return;
    
    // Display user message
    displayUserMessage(message);
    
    // Clear input field
    userInput.value = '';
    
    // Disable UI while processing
    userInput.disabled = true;
    sendButton.disabled = true;
    
    // Send message to backend
    await sendMessageToBackend(message);
}

/**
 * Handle button clicks in the welcome message
 */
// In app.js, modify the handleWelcomeButtonClick function:
function handleWelcomeButtonClick(message) {
    displayUserMessage(message);
    
    // Special case for appointment - don't send to backend if it's the initial appointment request
    if (message.toLowerCase() === "take an appointment") {
        // Display the form directly from frontend
        const appointmentForm = `
        <div id="appointment-form-container" class="appointment-form-container">
            <h3>Book an Appointment</h3>
            <form class="appointment-form" onsubmit="submitAppointmentForm(event)">
                <input type="text" id="appointment-name" placeholder="Your Name" required>
                <input type="tel" id="appointment-phone" placeholder="Phone Number" required>
                <div class="date-validation-wrapper">
                    <input type="date" id="appointment-date" required min="" onchange="validateAppointmentDate(this)">
                    <small class="date-validation-message"></small>
                </div>
                <input type="time" id="appointment-time" required min="09:00" max="17:00">
                <small class="time-note">Our working hours are 9:00 AM - 5:00 PM</small>
                <input type="text" id="appointment-reason" placeholder="Reason for Visit" required>
                <button type="submit">Book Appointment</button>
            </form>
        </div>
        `;
        
        // Add to chat container
        const formContainer = document.createElement('div');
        formContainer.innerHTML = appointmentForm;
        document.getElementById('chat').appendChild(formContainer);
        
        // Set minimum date to tomorrow
        const tomorrow = new Date();
        tomorrow.setDate(tomorrow.getDate() + 1);
        document.getElementById('appointment-date').min = tomorrow.toISOString().split('T')[0];
        
        // Scroll to form
        formContainer.scrollIntoView({ behavior: 'smooth' });
    } else {
        // Normal message handling
        sendMessageToBackend(message);
    }
}

/**
 * Handle checkbox selection submission
 * This function is called from dynamically generated HTML
 */
function handleCheckboxSubmission() {
    // Find the CURRENT checkbox container (the one that's visible or most recently added)
    const currentCheckboxContainer = Array.from(document.querySelectorAll('.checkbox-container'))
        .filter(container => container.offsetParent !== null) // Find visible container
        .pop(); // Get the last one if multiple are visible
    
    if (!currentCheckboxContainer) {
        return; // No visible checkbox container found
    }
    
    // Only get checkboxes from the CURRENT container
    const checkboxes = currentCheckboxContainer.querySelectorAll('input[type="checkbox"]:checked');
    const selectedOptions = Array.from(checkboxes).map(cb => cb.value);
    
    // If nothing selected, send "None of these"
    const messageToSend = selectedOptions.length > 0 
        ? JSON.stringify(selectedOptions) 
        : "None of these";
        
    // Display selected options in user message
    const displayMessage = selectedOptions.length > 0 
        ? selectedOptions.join(", ") 
        : "None of these";
    
    displayUserMessage(displayMessage);
    sendMessageToBackend(messageToSend);
}

/**
 * Handle text input submission
 * This function is called from dynamically generated HTML
 */
function handleTextSubmission() {
    const textInput = document.getElementById('text-response');
    if (!textInput) return;
    
    const response = textInput.value.trim();
    const messageToSend = response || 'No additional symptoms';
    
    displayUserMessage(messageToSend);
    sendMessageToBackend(messageToSend);
}

/**
 * Handle appointment date selection from available slots
 */
function handleAppointmentDateSelection(date, time) {
    const errorDisplay = document.getElementById('appointment-error');
    errorDisplay.innerText = ''; // Clear any previous error

    const selectedDate = new Date(date);
    const today = new Date();
    today.setHours(0, 0, 0, 0); // Midnight today

    if (selectedDate < today) {
        errorDisplay.innerText = 'The selected date is in the past. Please choose a future date.';
        return;
    }

    // Check time if today is selected
    const isToday = selectedDate.getTime() === today.getTime();
    if (isToday) {
        const [hour, minute] = time.split(':').map(Number);
        const selectedTime = new Date();
        selectedTime.setHours(hour, minute, 0, 0);

        const now = new Date();
        if (selectedTime <= now) {
            errorDisplay.innerText = 'The selected time is in the past. Please choose a future time.';
            return;
        }
    }

    // No error - continue as before
    const [hours, minutes] = time.split(':');
    const hour = parseInt(hours);
    const ampm = hour >= 12 ? 'PM' : 'AM';
    const hour12 = hour % 12 || 12;
    const formattedTime = `${hour12}:${minutes} ${ampm}`;

    let formattedDate;
    try {
        const dateObj = new Date(date);
        if (!isNaN(dateObj.getTime())) {
            formattedDate = dateObj.toLocaleDateString('en-US', {
                weekday: 'long',
                year: 'numeric',
                month: 'long',
                day: 'numeric'
            });
        } else {
            formattedDate = date;
        }
    } catch (e) {
        formattedDate = date;
    }

    const displayMessage = `I'd like an appointment on ${formattedDate} at ${formattedTime}`;
    displayUserMessage(displayMessage);

    const name = document.getElementById('appointment-name').value;
    const phone = document.getElementById('appointment-phone').value;
    const reason = document.getElementById('appointment-reason').value;

    const appointmentData = {
        name: name,
        phone: phone,
        date: date,
        time: time,
        reason: reason
    };

    const alternativeSlots = document.querySelector('.alternative-slots');
    if (alternativeSlots) {
        alternativeSlots.remove();
    }

    const form = document.querySelector('.appointment-form-container');
    if (form) {
        form.style.display = 'none';
    }

    const loadingMessage = document.createElement('div');
    loadingMessage.className = 'loading-message';
    loadingMessage.innerHTML = 'Booking your appointment... <div class="spinner"></div>';
    document.querySelector('#chat').appendChild(loadingMessage);

    fetch('/save-appointment', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(appointmentData)
    })
    .then(response => response.json())
    .then(data => {
        loadingMessage.remove();

        if (data.success) {
            displayBotMessage(data.message);
            const appointmentFormContainer = document.querySelector('.appointment-form-container');
            if (appointmentFormContainer) {
                appointmentFormContainer.remove();
            }
        } else {
            displayBotMessage(`Failed to book appointment: ${data.message}`);
            if (form) {
                form.style.display = 'block';
            }
        }
    })
    .catch(error => {
        console.error('Error saving appointment:', error);
        loadingMessage.remove();
        displayBotMessage('Sorry, there was an error saving your appointment. Please try again.');
        if (form) {
            form.style.display = 'block';
        }
    });
}

/**
 * Function to handle appointment form submission with date select dropdown
 */
function submitAppointmentFormWithDateSelect(event) {
    event.preventDefault();
    
    const dateSelect = document.getElementById('appointment-date-select');
    if (!dateSelect) {
        console.error('Date select dropdown not found');
        return;
    }
    
    const selectedValue = dateSelect.value;
    
    if (!selectedValue) {
        alert('Please select an appointment date and time');
        return;
    }
    
    const parts = selectedValue.split('|');
    if (parts.length !== 2) {
        console.error('Invalid date value format:', selectedValue);
        return;
    }
    
    const date = parts[0];
    const time = parts[1];
    
    // Create hidden fields for the actual date and time
    const dateField = document.createElement('input');
    dateField.type = 'hidden';
    dateField.id = 'appointment-date';
    dateField.value = date;
    
    const timeField = document.createElement('input');
    timeField.type = 'hidden';
    timeField.id = 'appointment-time';
    timeField.value = time;
    
    // Add these fields to the form
    const form = event.target;
    form.appendChild(dateField);
    form.appendChild(timeField);
    
    // Use the regular submit function
    submitAppointmentForm(event);
}

/**
 * Validate appointment date to ensure it's not a weekend
 */
function validateAppointmentDate(input) {
    const selectedDate = new Date(input.value);
    const dayOfWeek = selectedDate.getDay();
    const message = input.parentNode.querySelector('.date-validation-message');
    
    if (!message) {
        console.error('Date validation message element not found');
        return;
    }
    
    if (dayOfWeek === 0 || dayOfWeek === 6) {
        message.textContent = "Weekends are not available. Please select a weekday.";
        message.style.color = "red";
        input.setCustomValidity("Weekends are not available");
    } else {
        message.textContent = "Date is valid";
        message.style.color = "green";
        input.setCustomValidity("");
    }
}

/**
 * Handle form submission for appointments
 */
function submitAppointmentForm(event) {
    event.preventDefault();
    
    console.log('Submitting appointment form...');
    
    // Collect form data
    const formData = {
        name: document.getElementById('appointment-name').value,
        phone: document.getElementById('appointment-phone').value,
        date: document.getElementById('appointment-date').value,
        time: document.getElementById('appointment-time').value,
        reason: document.getElementById('appointment-reason').value,
        user_id: currentUserId  // Add current user ID to the request
    };
    
    console.log('Form data:', formData);
    
    // Validate form data
    for (const key in formData) {
        if (!formData[key]) {
            alert(`Please fill in the ${key.replace('-', ' ')} field.`);
            return;
        }
    }
    
    // Hide the form and show a loading message
    const form = event.target;
    form.style.display = 'none';
    
    const loadingMessage = document.createElement('div');
    loadingMessage.className = 'loading-message';
    loadingMessage.innerHTML = 'Booking your appointment... <div class="spinner"></div>';
    form.parentNode.appendChild(loadingMessage);
    
    // Send the data to the server
    fetch('/save-appointment', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(formData)
    })
    .then(response => response.json())
    .then(data => {
        // Remove the loading message
        loadingMessage.remove();
        
        if (data.success) {
            // Display confirmation in the chat
            displayBotMessage(data.message);
            
            // Clear the chat container of the form completely
            const appointmentFormContainer = document.querySelector('.appointment-form-container');
            if (appointmentFormContainer) {
                appointmentFormContainer.remove();
            }
        } else {
            // Display error and show the form again
            displayBotMessage(`Failed to book appointment: ${data.message}`);





            // Check if alternative slots were provided
            if (data.alternative_slots) {
                displayBotMessage(`${data.message}\n${data.alternative_slots}`);
            } else {
                displayBotMessage(`Error saving appointment: ${data.message}`);
            }
            
            // Keep the form visible so the user can try again

            form.style.display = 'block';
        }
    })
    .catch(error => {
        console.error('Error saving appointment:', error);
        
        // Remove the loading message
        loadingMessage.remove();
        
        // Show error and the form again
        displayBotMessage('Sorry, there was an error saving your appointment. Please try again.');
        form.style.display = 'block';
    });
}

/**
 * Show chat history in a modal
 */
function showChatHistory() {
    // Fetch chat history from the server
    fetch('/get-chat-history')
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                // Clear the history list
                historyList.innerHTML = '';
                
                if (data.history && data.history.length > 0) {
                    // Add each conversation to the list
                    data.history.forEach(conversation => {
                        const historyItem = document.createElement('div');
                        historyItem.className = 'history-item';
                        historyItem.dataset.id = conversation.id;
                        
                        // Format the date for better display
                        const date = new Date(conversation.timestamp);
                        const formattedDate = `${date.getFullYear()}-${(date.getMonth() + 1).toString().padStart(2, '0')}-${date.getDate().toString().padStart(2, '0')} ${date.getHours().toString().padStart(2, '0')}:${date.getMinutes().toString().padStart(2, '0')}`;
                        
                        const preview = conversation.preview || "Medical Chat";
                        
                        historyItem.innerHTML = `
                            <div class="item-title">${formattedDate}</div>
                            <div class="item-preview">${preview}</div>
                        `;
                        
                        // Add click event to load this conversation
                        historyItem.addEventListener('click', function() {
                            loadConversation(conversation.id);
                        });
                        
                        historyList.appendChild(historyItem);
                    });
                } else {
                    // No history
                    historyList.innerHTML = '<div class="history-empty">No chat history available.</div>';
                }
                
                // Show the modal
                historyModal.style.display = 'flex';
            } else {
                console.error('Failed to fetch chat history');
            }
        })
        .catch(error => {
            console.error('Error fetching chat history:', error);
        });
}

/**
 * Load a specific conversation
 */
function loadConversation(conversationId) {
    fetch(`/get-conversation/${conversationId}`)
        .then(response => response.json())
        .then(data => {
            if (data.success && data.conversation) {
                // Clear the chat
                chatContainer.innerHTML = '';
                
                // Update the current conversation tracking
                currentConversationId = data.conversation.id;
                currentUserId = data.conversation.user_id;
                
                // Load messages from the conversation
                data.conversation.messages.forEach(message => {
                                       // Always display bot messages
                    // Only display user message if it's not empty
                    if (message.user_message.trim() !== "") {
                        displayUserMessage(message.user_message);
                    }
                    
                    // Display bot message with all action buttons
                    // Even if the user message was empty (welcome message)
                    if (message.bot_message.trim() !== "") {
                                           displayBotMessage(message.bot_message, true);
                    }
                });
                
                // Ensure everything is scrolled properly after loading
                setTimeout(() => {
                    scrollToBottom();
                }, 500);
                
                // Close the modal
                historyModal.style.display = 'none';
            }
        })
        .catch(error => {
            console.error('Error loading conversation:', error);
        });
}

/**
 * Show copy feedback near the element
 */
function showCopyFeedback(element, message) {
    // Create feedback element
    const feedback = document.createElement('div');
    feedback.className = 'copy-feedback';
    feedback.textContent = message;
    
    // Position it near the element
    const rect = element.getBoundingClientRect();
    feedback.style.top = `${rect.top - 30}px`;
    feedback.style.left = `${rect.left}px`;
    
    // Add to document
    document.body.appendChild(feedback);
    
    // Animate in
    setTimeout(() => {
        feedback.classList.add('visible');
    }, 10);
    
    // Remove after a delay
    setTimeout(() => {
        feedback.classList.remove('visible');
        setTimeout(() => {
            feedback.remove();
        }, 300);
    }, 2000);
}

/**
 * Add copy functionality to code blocks
 */
function addCopyFunctionality() {
    // Find all code blocks
    const codeBlocks = document.querySelectorAll('pre, code');
    
    codeBlocks.forEach(block => {
        // Skip if already has copy button
        if (block.querySelector('.copy-code-btn')) return;
        
        // Create copy button
        const copyBtn = document.createElement('button');
        copyBtn.className = 'copy-code-btn';
        copyBtn.innerHTML = '<i class="fas fa-copy"></i>';
        copyBtn.title = 'Copy code';
        
        // Position the button in the top right of the code block
        block.style.position = 'relative';
        
        // Add click event
        copyBtn.addEventListener('click', function() {
            // Get text content
            const text = block.textContent;
            
            // Copy to clipboard
            navigator.clipboard.writeText(text)
                .then(() => {
                    showCopyFeedback(copyBtn, 'Copied!');
                })
                .catch(err => {
                    console.error('Failed to copy code', err);
                    showCopyFeedback(copyBtn, 'Failed to copy!');
                });
        });
        
        // Add to code block
        block.appendChild(copyBtn);
    });
}

function validateAppointmentDate(input) {
    const selectedDate = new Date(input.value);
    const today = new Date();
    today.setHours(0, 0, 0, 0); // Normalize
    const dayOfWeek = selectedDate.getDay();
    const message = input.parentNode.querySelector('.date-validation-message');

    if (selectedDate <= today) {
        message.textContent = "Please select a future date.";
        message.style.color = "red";
        input.setCustomValidity("Date must be in the future");
    } else if (dayOfWeek === 0 || dayOfWeek === 6) {
        message.textContent = "Weekends are not available. Please select a weekday.";
        message.style.color = "red";
        input.setCustomValidity("Weekends are not available");
    } else {
        message.textContent = "Date is valid";
        message.style.color = "green";
        input.setCustomValidity("");
    }
}


/**
 * Immediately book an alternative slot
 */
function bookAlternativeSlot(date, time) {
    // Get existing form data or use empty values
    const name = document.getElementById('appointment-name')?.value || '';
    const phone = document.getElementById('appointment-phone')?.value || '';
    const reason = document.getElementById('appointment-reason')?.value || 'General Consultation';
    
    // Show loading indicator
    const loadingMsg = document.createElement('div');
    loadingMsg.className = 'loading-message';
    loadingMsg.innerHTML = 'Booking your appointment... <div class="spinner"></div>';
    document.querySelector('#chat').appendChild(loadingMsg);
    
    // Remove any existing alternative slots display
    const altSlots = document.querySelector('.alternative-slots');
    if (altSlots) altSlots.remove();
    
    // Prepare appointment data
    const appointmentData = {
        name: name,
        phone: phone,
        date: date,
        time: time,
        reason: reason,
        user_id: currentUserId  // Add current user ID
    };
    
    // Send to server
    fetch('/save-appointment', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(appointmentData)
    })
    .then(response => response.json())
    .then(data => {
        loadingMsg.remove();
        
        if (data.success) {
            // Show confirmation message
            displayBotMessage(data.message);
            
            // Remove any appointment forms
            const formContainer = document.querySelector('.appointment-form-container');
            if (formContainer) formContainer.remove();
        } else {
            // Show error message
            displayBotMessage(`Failed to book appointment: ${data.message}`);
        }
    })
    .catch(error => {
        console.error('Error:', error);
        loadingMsg.remove();
        displayBotMessage('Error booking appointment. Please try again.');
    });
}

/**
 * Show the appointment form for custom time selection
 */
function showAppointmentForm() {
    // Remove alternative slots display
    const altSlots = document.querySelector('.alternative-slots');
    if (altSlots) altSlots.remove();
    
    // Show the form again
    const formContainer = document.querySelector('.appointment-form-container');
    if (formContainer) {
        formContainer.style.display = 'block';
        formContainer.scrollIntoView({ behavior: 'smooth' });
    } else {
        // If form doesn't exist, create it
        handleWelcomeButtonClick('Select your own date & time');
    }
}