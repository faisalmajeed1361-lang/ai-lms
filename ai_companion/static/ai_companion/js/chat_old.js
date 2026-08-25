console.log("========== CHAT JS LOADED ==========");
// ============================================================
// ALI AI Learning Companion Chat
//
// Purpose:
// Sends student messages to Django, receives real AI responses,
// stores the active conversation ID, displays loading state,
// updates conversation history without page refresh,
// supports suggested prompts and mobile history.
// ============================================================

document.addEventListener("DOMContentLoaded", function () {

    // ========================================================
    // Main DOM Elements
    // ========================================================

    const chatPage =
        document.querySelector(".ali-chat-page");

    const sendButton =
        document.getElementById("aliSendButton");

    const messageInput =
        document.getElementById("aliMessageInput");

    const chatBox =
        document.getElementById("aliMessages");

    const suggestionButtons =
        document.querySelectorAll(".ali-suggestion");

    const historyToggle =
        document.getElementById("aliHistoryToggle");

    const historySidebar =
        document.getElementById("aliHistorySidebar");

    const historyContainer =
        document.querySelector(".ali-history-section");

    const newChatButton =
        document.getElementById("aliNewChatButton");


    // ========================================================
    // Required Elements Validation
    // ========================================================

    if (
        !chatPage ||
        !sendButton ||
        !messageInput ||
        !chatBox
    ) {
        console.error(
            "ALI chat elements could not be found."
        );

        return;
    }


    // ========================================================
    // Django URLs
    // ========================================================

    const sendUrl =
        chatPage.dataset.sendUrl;


    // ========================================================
    // Active Conversation
    // ========================================================

    let activeConversationId = null;


    // ========================================================
    // CSRF Token
    // ========================================================

    function getCSRFToken() {

        const csrfInput =
            document.querySelector(
                "#aliCsrfForm input[name='csrfmiddlewaretoken']"
            );

        if (!csrfInput) {
            return "";
        }

        return csrfInput.value;
    }


    // ========================================================
    // Safe Message Formatting
    // ========================================================

    function formatMessage(message) {

        const temporaryElement =
            document.createElement("div");

        temporaryElement.textContent =
            String(message || "");

        return temporaryElement.innerHTML
            .replace(/\n/g, "<br>");
    }


    // ========================================================
    // Scroll Chat To Bottom
    // ========================================================

    function scrollToBottom() {

        chatBox.scrollTop =
            chatBox.scrollHeight;
    }


    // ========================================================
    // Auto Resize Textarea
    // ========================================================

    function resizeTextarea() {

        messageInput.style.height =
            "auto";

        messageInput.style.height =
            Math.min(
                messageInput.scrollHeight,
                160
            ) + "px";
    }

    messageInput.addEventListener(
        "input",
        resizeTextarea
    );


    // ========================================================
    // Remove Active Sidebar State
    // ========================================================

    function removeActiveHistoryItems() {

        const historyItems =
            document.querySelectorAll(
                ".ali-history-item"
            );

        historyItems.forEach(
            function (item) {

                item.classList.remove(
                    "active"
                );
            }
        );
    }


    // ========================================================
    // Set Active Conversation In Sidebar
    // ========================================================

    function setActiveConversation(
        conversationId
    ) {

        removeActiveHistoryItems();

        const activeItem =
            document.querySelector(
                `.ali-history-item[data-conversation-id="${conversationId}"]`
            );

        if (activeItem) {

            activeItem.classList.add(
                "active"
            );
        }
    }


    // ========================================================
    // Add New Conversation To Sidebar
    // ========================================================

    function addConversationToSidebar(
        id,
        title
    ) {

        if (!historyContainer) {
            return;
        }

        const conversationId =
            String(id);

        const existingConversation =
            historyContainer.querySelector(
                `.ali-history-item[data-conversation-id="${conversationId}"]`
            );

        if (existingConversation) {

            setActiveConversation(
                conversationId
            );

            return;
        }

        const emptyHistoryMessage =
            historyContainer.querySelector(
                ".ali-empty-history"
            );

        if (emptyHistoryMessage) {
            emptyHistoryMessage.remove();
        }

        const button =
            document.createElement("button");

        button.type =
            "button";

        button.className =
            "ali-history-item active";

        button.dataset.conversationId =
            conversationId;


        const chatIcon =
            document.createElement("i");

        chatIcon.className =
            "bi bi-chat-left-text";


        const titleElement =
            document.createElement("span");

        titleElement.textContent =
            title || "New Conversation";


        const menuIcon =
            document.createElement("i");

        menuIcon.className =
            "bi bi-three-dots";


        button.appendChild(
            chatIcon
        );

        button.appendChild(
            titleElement
        );

        button.appendChild(
            menuIcon
        );


        removeActiveHistoryItems();

        const historyLabel =
            historyContainer.querySelector(
                ".ali-history-label"
            );

        if (
            historyLabel &&
            historyLabel.nextSibling
        ) {

            historyContainer.insertBefore(
                button,
                historyLabel.nextSibling
            );

        } else {

            historyContainer.appendChild(
                button
            );
        }


        button.addEventListener(
            "click",
            function () {

                activeConversationId =
                    conversationId;

                setActiveConversation(
                    conversationId
                );
            }
        );
    }


    // ========================================================
    // Connect Existing Conversation Buttons
    // ========================================================

    function initialiseHistoryItems() {

        const historyItems =
            document.querySelectorAll(
                ".ali-history-item[data-conversation-id]"
            );

        historyItems.forEach(
            function (item) {

                item.addEventListener(
                    "click",
                    function () {

                        activeConversationId =
                            item.dataset.conversationId;

                        setActiveConversation(
                            activeConversationId
                        );
                    }
                );
            }
        );
    }

    initialiseHistoryItems();


    // ========================================================
    // Student Message
    // ========================================================

    function addUserMessage(message) {

        const article =
            document.createElement("article");

        article.className =
            "ali-message ali-message-user";

        article.innerHTML = `
            <div class="ali-message-wrapper">

                <div class="ali-message-meta">
                    <strong>You</strong>
                    <span>Just now</span>
                </div>

                <div class="ali-message-bubble">
                    <p>${formatMessage(message)}</p>
                </div>

            </div>
        `;

        chatBox.appendChild(
            article
        );

        scrollToBottom();
    }


    // ========================================================
    // ALI Response Message
    // ========================================================

    function addAliMessage(message) {

        const article =
            document.createElement("article");

        article.className =
            "ali-message ali-message-assistant";

        article.innerHTML = `
            <div class="ali-message-avatar">
                <i class="bi bi-robot"></i>
            </div>

            <div class="ali-message-wrapper">

                <div class="ali-message-meta">
                    <strong>ALI</strong>
                    <span>Just now</span>
                </div>

                <div class="ali-message-bubble">
                    <p>${formatMessage(message)}</p>
                </div>

                <div class="ali-message-actions">

                    <button
                        type="button"
                        class="ali-copy-response"
                        aria-label="Copy response"
                    >
                        <i class="bi bi-copy"></i>
                    </button>

                    <button
                        type="button"
                        aria-label="Like response"
                    >
                        <i class="bi bi-hand-thumbs-up"></i>
                    </button>

                    <button
                        type="button"
                        aria-label="Dislike response"
                    >
                        <i class="bi bi-hand-thumbs-down"></i>
                    </button>

                </div>

            </div>
        `;

        chatBox.appendChild(
            article
        );

        const copyButton =
            article.querySelector(
                ".ali-copy-response"
            );

        if (copyButton) {

            copyButton.addEventListener(
                "click",
                async function () {

                    try {

                        await navigator.clipboard.writeText(
                            message
                        );

                        copyButton.innerHTML =
                            '<i class="bi bi-check-lg"></i>';

                        setTimeout(
                            function () {

                                copyButton.innerHTML =
                                    '<i class="bi bi-copy"></i>';

                            },
                            1500
                        );

                    } catch (error) {

                        console.error(
                            "Response could not be copied.",
                            error
                        );
                    }
                }
            );
        }

        scrollToBottom();
    }


    // ========================================================
    // Thinking Indicator
    // ========================================================

    function addThinkingMessage() {

        removeThinkingMessage();

        const article =
            document.createElement("article");

        article.className =
            "ali-message ali-message-assistant";

        article.id =
            "aliThinkingMessage";

        article.innerHTML = `
            <div class="ali-message-avatar">
                <i class="bi bi-robot"></i>
            </div>

            <div class="ali-message-wrapper">

                <div class="ali-message-meta">
                    <strong>ALI</strong>
                    <span>Thinking...</span>
                </div>

                <div class="ali-message-bubble">

                    <div class="ali-thinking-dots">
                        <span></span>
                        <span></span>
                        <span></span>
                    </div>

                </div>

            </div>
        `;

        chatBox.appendChild(
            article
        );

        scrollToBottom();
    }


    function removeThinkingMessage() {

        const thinkingMessage =
            document.getElementById(
                "aliThinkingMessage"
            );

        if (thinkingMessage) {
            thinkingMessage.remove();
        }
    }


    // ========================================================
    // Error Message
    // ========================================================

    function addErrorMessage(message) {

        const errorElement =
            document.createElement("div");

        errorElement.className =
            "ali-chat-error";

        errorElement.textContent =
            message;

        chatBox.appendChild(
            errorElement
        );

        scrollToBottom();
    }


    // ========================================================
    // Send Message
    // ========================================================

    async function sendMessage() {

        const message =
            messageInput.value.trim();

        if (!message) {

            messageInput.focus();

            return;
        }

        if (!sendUrl) {

            addErrorMessage(
                "ALI send URL is missing."
            );

            return;
        }

        const csrfToken =
            getCSRFToken();

        if (!csrfToken) {

            addErrorMessage(
                "CSRF token is missing. Please refresh the page."
            );

            return;
        }


        const isNewConversation =
            activeConversationId === null;


        addUserMessage(
            message
        );

        messageInput.value =
            "";

        resizeTextarea();

        sendButton.disabled =
            true;

        messageInput.disabled =
            true;

        addThinkingMessage();


        try {

            const response =
                await fetch(
                    sendUrl,
                    {
                        method: "POST",

                        headers: {
                            "Content-Type":
                                "application/json",

                            "X-CSRFToken":
                                csrfToken
                        },

                        mode:
                            "same-origin",

                        body: JSON.stringify({
                            message: message,

                            conversation_id:
                                activeConversationId
                        })
                    }
                );


            let data;

            try {

                data =
                    await response.json();

            } catch (jsonError) {

                throw new Error(
                    "Server returned an invalid response."
                );
            }


            removeThinkingMessage();


            if (
                !response.ok ||
                !data.success
            ) {

                throw new Error(
                    data.error ||
                    "ALI could not generate a response."
                );
            }


            // Save conversation ID returned by Django
            activeConversationId =
                String(
                    data.conversation_id
                );


            // Add new conversation to sidebar instantly
            if (isNewConversation) {

                addConversationToSidebar(
                    data.conversation_id,
                    data.conversation_title
                );

            } else {

                setActiveConversation(
                    data.conversation_id
                );
            }


            addAliMessage(
                data.response
            );


        } catch (error) {

            removeThinkingMessage();

            console.error(
                "ALI chat error:",
                error
            );

            addErrorMessage(
                error.message ||
                "Connection error. Please try again."
            );


        } finally {

            sendButton.disabled =
                false;

            messageInput.disabled =
                false;

            messageInput.focus();
        }
    }


    // ========================================================
    // Send Button
    // ========================================================

    sendButton.addEventListener(
        "click",
        sendMessage
    );


    // ========================================================
    // Enter To Send
    // Shift + Enter For New Line
    // ========================================================

    messageInput.addEventListener(
        "keydown",
        function (event) {

            if (
                event.key === "Enter" &&
                !event.shiftKey
            ) {

                event.preventDefault();

                sendMessage();
            }
        }
    );


    // ========================================================
    // Suggested Prompts
    // ========================================================

    suggestionButtons.forEach(
        function (button) {

            button.addEventListener(
                "click",
                function () {

                    messageInput.value =
                        button.dataset.prompt || "";

                    resizeTextarea();

                    messageInput.focus();
                }
            );
        }
    );


    // ========================================================
    // New Conversation Button
    // ========================================================

    if (newChatButton) {

        newChatButton.addEventListener(
            "click",
            function () {

                activeConversationId =
                    null;

                removeActiveHistoryItems();

                messageInput.value =
                    "";

                resizeTextarea();

                messageInput.focus();
            }
        );
    }


    // ========================================================
    // Mobile History Sidebar
    // ========================================================

    if (
        historyToggle &&
        historySidebar
    ) {

        historyToggle.addEventListener(
            "click",
            function () {

                historySidebar.classList.toggle(
                    "show"
                );
            }
        );
    }

});