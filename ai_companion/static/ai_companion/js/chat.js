"use strict";

// ======================================================
// ALI CHAT — COMPLETE CHAT.JS
// ======================================================

document.addEventListener("DOMContentLoaded", () => {
    const chatPage = document.querySelector(".ali-chat-page");

    if (!chatPage) {
        console.error("ALI chat page was not found.");
        return;
    }

    // Django URLs from chat.html
    const urls = {
        send: chatPage.dataset.sendUrl,
        uploadPdf: chatPage.dataset.uploadPdfUrl,
        uploadImage: chatPage.dataset.uploadImageUrl,
    };

    // Elements
    const messagesBox = document.getElementById("aliMessages");
    const messageInput = document.getElementById("aliMessageInput");
    const sendButton = document.getElementById("aliSendButton");

    const attachmentButton =
        document.getElementById("aliAttachmentButton");

    const fileInput =
        document.getElementById("aliFileInput");

    const attachmentStatus =
        document.getElementById("aliAttachmentStatus");

    const attachmentName =
        document.getElementById("aliAttachmentName");

    const removeAttachmentButton =
        document.getElementById("aliRemoveAttachment");

    const newChatButton =
        document.getElementById("aliNewChatButton");

    const themeButton =
        document.getElementById("aliThemeToggle");

    const settingsButton =
        document.getElementById("aliChatSettingsButton");

    const clearContextButton =
        document.getElementById("clearAliContext");

   
     let currentPdfText = "";
     let pendingAttachment = null;
     let currentConversationId = null;
     let currentLearningSubjectId = null;
    // ==================================================
    // CSRF TOKEN
    // ==================================================

    function getCSRFToken() {
        const cookie = document.cookie
            .split(";")
            .map(item => item.trim())
            .find(item => item.startsWith("csrftoken="));

        if (cookie) {
            return decodeURIComponent(
                cookie.substring("csrftoken=".length)
            );
        }

        const tokenInput = document.querySelector(
            "#aliCsrfForm input[name='csrfmiddlewaretoken']"
        );

        return tokenInput ? tokenInput.value : "";
    }

    // ==================================================
    // SAFE MARKDOWN
    // ==================================================

    function renderMarkdown(text) {
        if (window.marked) {
            return window.marked.parse(text);
        }

        const element = document.createElement("div");
        element.textContent = text;
        return element.innerHTML.replace(/\n/g, "<br>");
    }

    // ==================================================
    // SCROLL
    // ==================================================

    function scrollToBottom() {
        messagesBox.scrollTop = messagesBox.scrollHeight;
    }

    // ==================================================
    // ADD MESSAGE
    // ==================================================

    function addMessage(role, text) {
        const isUser = role === "user";

        const article = document.createElement("article");

        article.className = isUser
            ? "ali-message ali-message-user"
            : "ali-message ali-message-assistant";

        const avatar = document.createElement("div");
        avatar.className = "ali-message-avatar";
        avatar.textContent = isUser ? "F" : "AI";

        const wrapper = document.createElement("div");
        wrapper.className = "ali-message-wrapper";

        const meta = document.createElement("div");
        meta.className = "ali-message-meta";

        const sender = document.createElement("strong");
        sender.textContent = isUser ? "You" : "ALI";

        const time = document.createElement("span");
        time.textContent = "Just now";

        meta.append(sender, time);

        const bubble = document.createElement("div");
        bubble.className = "ali-message-bubble";

        if (isUser) {
            bubble.textContent = text;
        } else {
            bubble.innerHTML = renderMarkdown(text);
        }

        wrapper.append(meta, bubble);
        article.append(avatar, wrapper);
        messagesBox.appendChild(article);

        highlightCode();
        addCopyButtons();
        scrollToBottom();

        return bubble;
    }

    // ==================================================
    // CODE HIGHLIGHTING
    // ==================================================

    function highlightCode() {
        if (!window.hljs) return;

        document.querySelectorAll("pre code").forEach(block => {
            if (!block.dataset.highlighted) {
                window.hljs.highlightElement(block);
            }
        });
    }

    // ==================================================
    // COPY CODE BUTTONS
    // ==================================================

    function addCopyButtons() {
        document.querySelectorAll("pre").forEach(pre => {
            if (pre.querySelector(".ali-copy-code")) return;

            const code = pre.querySelector("code");

            if (!code) return;

            const button = document.createElement("button");
            button.type = "button";
            button.className = "ali-copy-code";
            button.textContent = "Copy";

            button.addEventListener("click", async () => {
                try {
                    await navigator.clipboard.writeText(
                        code.innerText
                    );

                    button.textContent = "Copied";

                    setTimeout(() => {
                        button.textContent = "Copy";
                    }, 1500);
                } catch (error) {
                    console.error("Copy error:", error);
                }
            });

            pre.appendChild(button);
        });
    }

    // ==================================================
    // SEND MESSAGE
    // ==================================================

    async function sendMessage(customText = null) {
        let text = (
            customText !== null
                ? customText
                : messageInput.value
        ).trim();

        if ((!text && !pendingAttachment) || sendButton.disabled) {
            return;
        }

        const selectedFile = pendingAttachment;

        if (!text && selectedFile) {
            text = isPdfFile(selectedFile)
                ? "Is PDF ko read karke iska summary aur important points batao."
                : "Is image ko analyze karke detail mein samjhao.";
        }

        messageInput.value = "";
        resizeTextarea();

        addUserMessageWithAttachment(text, selectedFile);

        const assistantBubble =
            addMessage("assistant", "Thinking...");

        sendButton.disabled = true;

        try {
            let attachmentData = null;

            if (selectedFile) {
                assistantBubble.textContent =
                    "Attachment process ho rahi hai...";

                attachmentData = await uploadAttachment(
                    selectedFile,
                    text
                );
            }

            const requestData = {
                message: text,
                messages: [
                    {
                        role: "user",
                        content: text,
                    },
                ],
            };

            if (currentConversationId) {
                requestData.conversation_id =
                    currentConversationId;
            }

            if (currentLearningSubjectId) {
                requestData.learning_subject_id =
                    currentLearningSubjectId;
            }

            if (attachmentData?.type === "pdf") {
                currentPdfText = attachmentData.text || "";
                requestData.pdf_text = currentPdfText;
                requestData.attachment = {
                    type: "pdf",
                    filename: attachmentData.filename,
                };
            }

            if (attachmentData?.type === "image") {
                requestData.image_analysis =
                    attachmentData.analysis || "";

                requestData.attachment = {
                    type: "image",
                    filename: attachmentData.filename,
                    analysis: attachmentData.analysis || "",
                };

                if (attachmentData.analysis) {
                    requestData.messages = [
                        {
                            role: "system",
                            content:
                                "The user attached an image named " +
                                attachmentData.filename +
                                ". Image analysis:\n" +
                                attachmentData.analysis,
                        },
                        {
                            role: "user",
                            content: text,
                        },
                    ];
                }
            }

            if (!selectedFile && currentPdfText) {
                requestData.pdf_text = currentPdfText;
            }

            assistantBubble.textContent = "Thinking...";

            const response = await fetch(urls.send, {
                method: "POST",

                headers: {
                    "Content-Type": "application/json",
                    "X-CSRFToken": getCSRFToken(),
                    "X-Requested-With": "XMLHttpRequest",
                },

                body: JSON.stringify(requestData),
            });

            if (!response.ok) {
                throw new Error(
                    `Server error ${response.status}`
                );
            }

            const contentType =
                response.headers.get("content-type") || "";

            if (contentType.includes("application/json")) {
                const data = await response.json();

                if (data.error) {
                    throw new Error(data.error);
                }

                if (data.conversation_id) {
                    currentConversationId =
                        String(data.conversation_id);
                }

                const answer =
                    data.response ||
                    data.message ||
                    data.reply ||
                    data.answer ||
                    "No response received.";

                assistantBubble.innerHTML =
                    renderMarkdown(answer);
            } else {
                await readStreamingResponse(
                    response,
                    assistantBubble
                );
            }

            highlightCode();
            addCopyButtons();

            pendingAttachment = null;
            fileInput.value = "";
            hideAttachment();
        } catch (error) {
            console.error("Send message error:", error);

            assistantBubble.textContent =
                "Message send nahi ho saka: " +
                error.message;

            if (selectedFile) {
                pendingAttachment = selectedFile;
                showAttachmentPreview(selectedFile);
            }
        } finally {
            sendButton.disabled = false;
            messageInput.focus();
            scrollToBottom();
        }
    }

    // ==================================================
    // STREAMING RESPONSE
    // ==================================================

    async function readStreamingResponse(
        response,
        assistantBubble
    ) {
        if (!response.body) {
            const text = await response.text();
            assistantBubble.innerHTML =
                renderMarkdown(text);
            return;
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder();

        let completeText = "";

        assistantBubble.innerHTML = "";

        while (true) {
            const { value, done } = await reader.read();

            if (done) break;

            completeText += decoder.decode(value, {
                stream: true,
            });

            assistantBubble.innerHTML =
                renderMarkdown(completeText);

            scrollToBottom();
        }
    }

    // ==================================================
    // TEXTAREA SIZE
    // ==================================================

    function resizeTextarea() {
        messageInput.style.height = "auto";

        messageInput.style.height =
            Math.min(messageInput.scrollHeight, 160) + "px";
    }

    // ==================================================
    // ATTACHMENT PICKER
    // ==================================================

    attachmentButton?.addEventListener("click", () => {
        /*
         * Direct native file picker.
         * Enter 1 or 2 wala prompt istemal nahi ho raha.
         */
        fileInput.click();
    });

    fileInput?.addEventListener("change", () => {
    const file = fileInput.files[0];

    if (!file) return;

    const isPdf =
        file.type === "application/pdf" ||
        file.name.toLowerCase().endsWith(".pdf");

    const isImage =
        file.type.startsWith("image/");

    if (!isPdf && !isImage) {
        alert("Sirf PDF ya image select karein.");
        fileInput.value = "";
        return;
    }

    // File sirf ready hogi, abhi upload/send nahi hogi
    pendingAttachment = file;

    showAttachmentPreview(file);
});
    // ==================================================
    // SILENT ATTACHMENT UPLOAD — ONLY AFTER SEND
    // ==================================================

    async function uploadAttachment(file, prompt) {
        const pdf = isPdfFile(file);
        const uploadUrl =
            pdf ? urls.uploadPdf : urls.uploadImage;

        if (!uploadUrl) {
            throw new Error(
                "Attachment upload URL missing hai."
            );
        }

        const formData = new FormData();

        if (pdf) {
            formData.append("file", file);
        } else {
            formData.append("image", file);
        }

        formData.append("prompt", prompt);

        const response = await fetch(uploadUrl, {
            method: "POST",

            headers: {
                "X-CSRFToken": getCSRFToken(),
                "X-Requested-With": "XMLHttpRequest",
            },

            body: formData,
        });

        const data = await readResponseData(response);

        if (
            !response.ok ||
            data.success === false ||
            data.error
        ) {
            throw new Error(
                data.error || "Attachment upload failed."
            );
        }

        if (pdf) {
            return {
                type: "pdf",
                filename: data.filename || file.name,
                text:
                    data.text ||
                    data.pdf_text ||
                    data.extracted_text ||
                    data.content ||
                    "",
            };
        }

        return {
            type: "image",
            filename: data.filename || file.name,
            analysis:
                data.analysis ||
                data.description ||
                data.response ||
                data.message ||
                "",
        };
    }

    // ==================================================
    // READ JSON OR TEXT
    // ==================================================

    async function readResponseData(response) {
        const contentType =
            response.headers.get("content-type") || "";

        if (contentType.includes("application/json")) {
            return await response.json();
        }

        return {
            success: response.ok,
            response: await response.text(),
        };
    }

    // ==================================================
    // ATTACHMENT STATUS
    // ==================================================

    function isPdfFile(file) {
        return (
            file.type === "application/pdf" ||
            file.name.toLowerCase().endsWith(".pdf")
        );
    }

    function formatFileSize(bytes) {
        if (bytes < 1024) {
            return `${bytes} bytes`;
        }

        if (bytes < 1024 * 1024) {
            return `${(bytes / 1024).toFixed(1)} KB`;
        }

        return `${(
            bytes /
            (1024 * 1024)
        ).toFixed(1)} MB`;
    }

    function showAttachmentPreview(file) {
        if (!attachmentName || !attachmentStatus) {
            return;
        }

        attachmentName.innerHTML = "";
        attachmentStatus.hidden = false;

        const preview = document.createElement("div");
        preview.className = "ali-pending-file";

        if (file.type.startsWith("image/")) {
            const image = document.createElement("img");
            image.src = URL.createObjectURL(file);
            image.alt = file.name;
            image.className = "ali-pending-file-image";
            preview.appendChild(image);
        } else {
            const icon = document.createElement("span");
            icon.className = "ali-pending-file-icon";
            icon.textContent = "PDF";
            preview.appendChild(icon);
        }

        const details = document.createElement("div");
        details.className = "ali-pending-file-details";

        const name = document.createElement("strong");
        name.textContent = file.name;

        const size = document.createElement("small");
        size.textContent = formatFileSize(file.size);

        details.append(name, size);
        preview.appendChild(details);
        attachmentName.appendChild(preview);
    }

    function hideAttachment() {
        if (attachmentName) {
            attachmentName.textContent = "";
        }

        if (attachmentStatus) {
            attachmentStatus.hidden = true;
        }
    }

    removeAttachmentButton?.addEventListener(
        "click",
        () => {
            pendingAttachment = null;
            fileInput.value = "";
            hideAttachment();
        }
    );

    function addUserMessageWithAttachment(text, file) {
        const bubble = addMessage("user", "");

        if (file) {
            const fileBox =
                document.createElement("div");

            fileBox.className = "ali-sent-attachment";

            if (file.type.startsWith("image/")) {
                const image =
                    document.createElement("img");

                image.src = URL.createObjectURL(file);
                image.alt = file.name;
                image.className = "ali-sent-image";
                fileBox.appendChild(image);
            } else {
                const pdfIcon =
                    document.createElement("span");

                pdfIcon.className = "ali-sent-pdf-icon";
                pdfIcon.textContent = "PDF";
                fileBox.appendChild(pdfIcon);
            }

            const fileName =
                document.createElement("span");

            fileName.textContent = file.name;
            fileBox.appendChild(fileName);
            bubble.appendChild(fileBox);
        }

        if (text) {
            const paragraph =
                document.createElement("p");

            paragraph.textContent = text;
            bubble.appendChild(paragraph);
        }

        scrollToBottom();
    }

    // ==================================================
    // NEW CHAT
    // ==================================================

    newChatButton?.addEventListener("click", () => {
        currentPdfText = "";
        pendingAttachment = null;
        fileInput.value = "";
        hideAttachment();

        messagesBox
            .querySelectorAll(
                ".ali-message:not(#aliWelcomeMessage)"
            )
            .forEach(message => message.remove());

        const welcomeMessage =
            document.getElementById("aliWelcomeMessage");

        if (welcomeMessage) {
            welcomeMessage.hidden = false;
        }

        messageInput.value = "";
        resizeTextarea();
        messageInput.focus();
    });

    // ==================================================
    // CLEAR CONTEXT
    // ==================================================

    clearContextButton?.addEventListener("click", () => {
        currentPdfText = "";
        pendingAttachment = null;
        fileInput.value = "";
        hideAttachment();

        addMessage(
            "assistant",
            "Conversation context clear kar diya gaya hai."
        );
    });

    // ==================================================
    // DARK / LIGHT THEME
    // ==================================================

    /*
     * Theme CSS is injected here so the toggle keeps working even when
     * chat.css does not yet contain dark-mode rules.
     */
    function installThemeStyles() {
        if (document.getElementById("aliThemeStyles")) {
            return;
        }

        const style = document.createElement("style");
        style.id = "aliThemeStyles";
        style.textContent = `
            body,
            .ali-chat-page,
            .ali-chat-container,
            .ali-history-sidebar,
            .ali-chat-header,
            .ali-messages,
            .ali-composer-section,
            .ali-message-bubble,
            .ali-history-search,
            .ali-mode-button,
            .ali-composer,
            .ali-header-button,
            .ali-suggestion,
            .ali-conversation-menu,
            .ali-share-modal {
                transition:
                    background-color .22s ease,
                    color .22s ease,
                    border-color .22s ease,
                    box-shadow .22s ease;
            }

            body.ali-dark-theme .ali-chat-page,
            body.ali-dark-theme .ali-chat-container {
                background: #081120 !important;
                color: #e5e7eb !important;
            }

            body.ali-dark-theme .ali-history-sidebar {
                background: #0d1728 !important;
                border-color: #243249 !important;
            }

            body.ali-dark-theme .ali-chat-header,
            body.ali-dark-theme .ali-composer-section {
                background: #0b1424 !important;
                border-color: #243249 !important;
            }

            body.ali-dark-theme .ali-messages {
                background: #081120 !important;
            }

            body.ali-dark-theme .ali-message-bubble {
                background: #111d30 !important;
                border-color: #2a3952 !important;
                color: #e5e7eb !important;
                box-shadow: 0 12px 30px rgba(0, 0, 0, .25) !important;
            }

            body.ali-dark-theme .ali-message-user .ali-message-bubble {
                background: #4f46e5 !important;
                border-color: #6366f1 !important;
                color: #ffffff !important;
            }

            body.ali-dark-theme .ali-history-search,
            body.ali-dark-theme .ali-mode-button,
            body.ali-dark-theme .ali-composer {
                background: #101c2f !important;
                border-color: #33435e !important;
                color: #f3f4f6 !important;
            }

            body.ali-dark-theme .ali-history-search input,
            body.ali-dark-theme .ali-composer input,
            body.ali-dark-theme .ali-composer textarea {
                background: transparent !important;
                color: #f3f4f6 !important;
            }

            body.ali-dark-theme input::placeholder,
            body.ali-dark-theme textarea::placeholder {
                color: #8491a7 !important;
            }

            body.ali-dark-theme .ali-header-button,
            body.ali-dark-theme .ali-composer-action {
                background: #111d30 !important;
                border-color: #33435e !important;
                color: #aebcff !important;
            }

            body.ali-dark-theme .ali-header-button:hover,
            body.ali-dark-theme .ali-composer-action:hover {
                background: #1a2941 !important;
            }

            body.ali-dark-theme .ali-suggestion {
                background: #121c36 !important;
                border-color: #40478f !important;
                color: #aeb4ff !important;
            }

            body.ali-dark-theme .ali-history-row:hover,
            body.ali-dark-theme .ali-history-row.is-active,
            body.ali-dark-theme .ali-history-item:hover {
                background: #16233a !important;
            }

            body.ali-dark-theme .ali-history-item,
            body.ali-dark-theme .ali-chat-heading h2,
            body.ali-dark-theme .ali-message-bubble p,
            body.ali-dark-theme .ali-learning-mode,
            body.ali-dark-theme .ali-share-modal h3 {
                color: #e5e7eb !important;
            }

            body.ali-dark-theme .ali-chat-heading p,
            body.ali-dark-theme .ali-message-meta,
            body.ali-dark-theme .ali-history-label,
            body.ali-dark-theme .ali-context-information,
            body.ali-dark-theme .ali-chat-disclaimer,
            body.ali-dark-theme .ali-date-separator {
                color: #94a3b8 !important;
            }

            body.ali-dark-theme .ali-date-separator::before,
            body.ali-dark-theme .ali-date-separator::after {
                background: #2b3a52 !important;
            }

            body.ali-dark-theme .ali-conversation-menu,
            body.ali-dark-theme .ali-share-modal {
                background: #101b2d !important;
                border-color: #33435e !important;
                color: #e5e7eb !important;
                box-shadow: 0 18px 45px rgba(0, 0, 0, .42) !important;
            }

            body.ali-dark-theme .ali-conversation-menu button:hover {
                background: #1a2941 !important;
            }

            body.ali-dark-theme .ali-share-link-box {
                background: #0b1424 !important;
                border-color: #33435e !important;
                color: #e5e7eb !important;
            }

            .ali-settings-panel {
                position: fixed;
                width: min(320px, calc(100vw - 24px));
                padding: 18px;
                border: 1px solid #dbe3f0;
                border-radius: 16px;
                background: #ffffff;
                color: #172033;
                box-shadow: 0 20px 55px rgba(15, 23, 42, .20);
                z-index: 100000;
            }

            .ali-settings-panel[hidden] {
                display: none !important;
            }

            .ali-settings-header,
            .ali-settings-row {
                display: flex;
                align-items: center;
                justify-content: space-between;
                gap: 16px;
            }

            .ali-settings-header {
                margin-bottom: 14px;
            }

            .ali-settings-header strong {
                font-size: 16px;
            }

            .ali-settings-close {
                width: 32px;
                height: 32px;
                border: 0;
                border-radius: 9px;
                background: #f1f5f9;
                color: #334155;
                cursor: pointer;
            }

            .ali-settings-row {
                padding: 12px 0;
                border-top: 1px solid #e7edf6;
                font-size: 14px;
            }

            .ali-settings-select {
                min-width: 118px;
                padding: 8px 10px;
                border: 1px solid #d7e0ec;
                border-radius: 9px;
                background: #ffffff;
                color: #172033;
                outline: none;
            }

            .ali-settings-switch {
                position: relative;
                width: 44px;
                height: 24px;
                flex: 0 0 44px;
            }

            .ali-settings-switch input {
                position: absolute;
                opacity: 0;
                pointer-events: none;
            }

            .ali-settings-slider {
                position: absolute;
                inset: 0;
                border-radius: 999px;
                background: #cbd5e1;
                cursor: pointer;
                transition: .2s ease;
            }

            .ali-settings-slider::after {
                content: "";
                position: absolute;
                top: 3px;
                left: 3px;
                width: 18px;
                height: 18px;
                border-radius: 50%;
                background: #ffffff;
                box-shadow: 0 2px 6px rgba(0, 0, 0, .18);
                transition: .2s ease;
            }

            .ali-settings-switch input:checked +
            .ali-settings-slider {
                background: #6255e8;
            }

            .ali-settings-switch input:checked +
            .ali-settings-slider::after {
                transform: translateX(20px);
            }

            body.ali-font-small .ali-messages {
                font-size: 13px !important;
            }

            body.ali-font-normal .ali-messages {
                font-size: 15px !important;
            }

            body.ali-font-large .ali-messages {
                font-size: 17px !important;
            }

            body.ali-compact-chat .ali-message {
                margin-bottom: 10px !important;
            }

            body.ali-compact-chat .ali-message-bubble {
                padding: 12px 14px !important;
            }

            body.ali-dark-theme .ali-settings-panel {
                background: #101b2d;
                border-color: #33435e;
                color: #e5e7eb;
                box-shadow: 0 20px 55px rgba(0, 0, 0, .48);
            }

            body.ali-dark-theme .ali-settings-row {
                border-color: #2b3a52;
            }

            body.ali-dark-theme .ali-settings-close,
            body.ali-dark-theme .ali-settings-select {
                background: #17253b;
                border-color: #3b4d69;
                color: #e5e7eb;
            }
        `;

        document.head.appendChild(style);
    }

    function applyTheme(isDark, savePreference = true) {
        document.body.classList.toggle(
            "ali-dark-theme",
            isDark
        );

        document.documentElement.dataset.aliTheme =
            isDark ? "dark" : "light";

        if (themeButton) {
            themeButton.innerHTML = isDark
                ? '<i class="bi bi-sun"></i>'
                : '<i class="bi bi-moon-stars"></i>';

            themeButton.setAttribute(
                "aria-label",
                isDark
                    ? "Switch to light theme"
                    : "Switch to dark theme"
            );

            themeButton.title = isDark
                ? "Light Theme"
                : "Dark Theme";

            themeButton.setAttribute(
                "aria-pressed",
                isDark ? "true" : "false"
            );
        }

        if (savePreference) {
            localStorage.setItem(
                "ali-dark-theme",
                isDark ? "true" : "false"
            );
        }
    }

    installThemeStyles();

    const savedTheme =
        localStorage.getItem("ali-dark-theme");

    const prefersDark =
        window.matchMedia &&
        window.matchMedia(
            "(prefers-color-scheme: dark)"
        ).matches;

    applyTheme(
        savedTheme === null
            ? prefersDark
            : savedTheme === "true",
        false
    );

    themeButton?.addEventListener("click", () => {
        const willBeDark =
            !document.body.classList.contains(
                "ali-dark-theme"
            );

        applyTheme(willBeDark);
    });

    // ==================================================
    // CHAT SETTINGS PANEL
    // ==================================================

    let enterToSend =
        localStorage.getItem("ali-enter-to-send") !==
        "false";

    function applyFontSize(size) {
        const allowed = ["small", "normal", "large"];
        const safeSize = allowed.includes(size)
            ? size
            : "normal";

        document.body.classList.remove(
            "ali-font-small",
            "ali-font-normal",
            "ali-font-large"
        );
        document.body.classList.add(
            `ali-font-${safeSize}`
        );
        localStorage.setItem(
            "ali-chat-font-size",
            safeSize
        );
    }

    function applyCompactMode(enabled) {
        document.body.classList.toggle(
            "ali-compact-chat",
            enabled
        );
        localStorage.setItem(
            "ali-compact-chat",
            enabled ? "true" : "false"
        );
    }

    function createSettingsPanel() {
        if (!settingsButton) {
            return null;
        }

        const panel = document.createElement("section");
        panel.id = "aliChatSettingsPanel";
        panel.className = "ali-settings-panel";
        panel.hidden = true;
        panel.setAttribute("aria-label", "Chat settings");
        panel.innerHTML = `
            <div class="ali-settings-header">
                <strong>Chat Settings</strong>
                <button type="button"
                    class="ali-settings-close"
                    aria-label="Close settings">
                    <i class="bi bi-x-lg"></i>
                </button>
            </div>

            <label class="ali-settings-row">
                <span>Message text size</span>
                <select class="ali-settings-select"
                    id="aliFontSizeSetting">
                    <option value="small">Small</option>
                    <option value="normal">Normal</option>
                    <option value="large">Large</option>
                </select>
            </label>

            <label class="ali-settings-row">
                <span>Enter to send</span>
                <span class="ali-settings-switch">
                    <input type="checkbox"
                        id="aliEnterToSendSetting">
                    <span class="ali-settings-slider"></span>
                </span>
            </label>

            <label class="ali-settings-row">
                <span>Compact messages</span>
                <span class="ali-settings-switch">
                    <input type="checkbox"
                        id="aliCompactSetting">
                    <span class="ali-settings-slider"></span>
                </span>
            </label>
        `;

        document.body.appendChild(panel);

        const fontSelect =
            panel.querySelector("#aliFontSizeSetting");
        const enterCheckbox =
            panel.querySelector("#aliEnterToSendSetting");
        const compactCheckbox =
            panel.querySelector("#aliCompactSetting");
        const closeButton =
            panel.querySelector(".ali-settings-close");

        const savedFont =
            localStorage.getItem("ali-chat-font-size") ||
            "normal";
        const compactEnabled =
            localStorage.getItem("ali-compact-chat") ===
            "true";

        fontSelect.value = savedFont;
        enterCheckbox.checked = enterToSend;
        compactCheckbox.checked = compactEnabled;

        applyFontSize(savedFont);
        applyCompactMode(compactEnabled);

        fontSelect.addEventListener("change", () => {
            applyFontSize(fontSelect.value);
        });

        enterCheckbox.addEventListener("change", () => {
            enterToSend = enterCheckbox.checked;
            localStorage.setItem(
                "ali-enter-to-send",
                enterToSend ? "true" : "false"
            );
        });

        compactCheckbox.addEventListener("change", () => {
            applyCompactMode(compactCheckbox.checked);
        });

        closeButton.addEventListener("click", () => {
            panel.hidden = true;
            settingsButton.setAttribute(
                "aria-expanded",
                "false"
            );
        });

        return panel;
    }

    const settingsPanel = createSettingsPanel();

    function positionSettingsPanel() {
        if (!settingsPanel || !settingsButton) {
            return;
        }

        const buttonRect =
            settingsButton.getBoundingClientRect();
        const panelWidth =
            Math.min(320, window.innerWidth - 24);

        settingsPanel.style.left =
            `${Math.max(
                12,
                Math.min(
                    buttonRect.right - panelWidth,
                    window.innerWidth - panelWidth - 12
                )
            )}px`;

        settingsPanel.style.top =
            `${Math.min(
                buttonRect.bottom + 10,
                window.innerHeight - 270
            )}px`;
    }

    settingsButton?.setAttribute(
        "aria-controls",
        "aliChatSettingsPanel"
    );
    settingsButton?.setAttribute(
        "aria-expanded",
        "false"
    );

    settingsButton?.addEventListener("click", event => {
        event.stopPropagation();

        if (!settingsPanel) {
            return;
        }

        const willOpen = settingsPanel.hidden;
        settingsPanel.hidden = !willOpen;
        settingsButton.setAttribute(
            "aria-expanded",
            willOpen ? "true" : "false"
        );

        if (willOpen) {
            positionSettingsPanel();
        }
    });

    settingsPanel?.addEventListener("click", event => {
        event.stopPropagation();
    });

    document.addEventListener("click", () => {
        if (settingsPanel && !settingsPanel.hidden) {
            settingsPanel.hidden = true;
            settingsButton?.setAttribute(
                "aria-expanded",
                "false"
            );
        }
    });

    window.addEventListener(
        "resize",
        positionSettingsPanel
    );

    // ==================================================
    // SEND EVENTS
    // ==================================================

    sendButton?.addEventListener("click", () => {
        sendMessage();
    });

    messageInput?.addEventListener("input", resizeTextarea);

    messageInput?.addEventListener("keydown", event => {
        if (
            event.key === "Enter" &&
            !event.shiftKey &&
            enterToSend
        ) {
            event.preventDefault();
            sendMessage();
        }
    });

    // ==================================================
    // SUGGESTED PROMPTS
    // ==================================================

    document
        .querySelectorAll(".ali-suggestion")
        .forEach(button => {
            button.addEventListener("click", () => {
                const prompt =
                    button.dataset.prompt ||
                    button.textContent.trim();

                sendMessage(prompt);
            });
        });

    // ==================================================
    // CONVERSATION MENU: RENAME, PIN, SHARE,
    // ARCHIVE / UNARCHIVE AND DELETE
    // ==================================================

    const conversationMenu =
        document.getElementById("aliConversationMenu");

    const pinMenuButton =
        document.getElementById("aliPinMenuButton");

    const archiveMenuButton =
        document.getElementById("aliArchiveMenuButton");

    const shareModal =
        document.getElementById("aliShareModal");

    const shareLinkInput =
        document.getElementById("aliShareLinkInput");

    const closeShareModalButton =
        document.getElementById("aliCloseShareModal");

    const shareDoneButton =
        document.getElementById("aliShareDoneButton");

    const copyShareLinkButton =
        document.getElementById("aliCopyShareLinkButton");

    const disableShareButton =
        document.getElementById("aliDisableShareButton");

    const archivedToggle =
        document.getElementById("aliArchivedToggle");

    const archivedList =
        document.getElementById("aliArchivedList");

    const archivedChevron =
        document.getElementById("aliArchivedChevron");

    const historySearch =
        document.getElementById("aliHistorySearch");

    let selectedConversationRow = null;
    let sharedConversationId = null;

    const conversationUrls = {
        detail: chatPage.dataset.conversationUrl,
        rename: chatPage.dataset.renameUrl,
        pin: chatPage.dataset.pinUrl,
        archive: chatPage.dataset.archiveUrl,
        unarchive: chatPage.dataset.unarchiveUrl,
        share: chatPage.dataset.shareUrl,
        disableShare: chatPage.dataset.disableShareUrl,
        delete: chatPage.dataset.deleteUrl,
    };

    function conversationUrl(template, conversationId) {
        if (!template) {
            return "";
        }

        return template.replace(
            /\/0(?=\/|$)/,
            `/${conversationId}`
        );
    }

    function setSelectedConversationRow(
        conversationId
    ) {
        document
            .querySelectorAll(".ali-history-row")
            .forEach(row => {
                row.classList.toggle(
                    "is-active",
                    String(
                        row.dataset.conversationId
                    ) === String(conversationId)
                );
            });
    }

    async function loadConversation(
        conversationId,
        updateBrowserUrl = true
    ) {
        const detailUrl = conversationUrl(
            conversationUrls.detail,
            conversationId
        );

        if (!detailUrl) {
            throw new Error(
                "Conversation detail URL missing hai."
            );
        }

        messagesBox.setAttribute(
            "aria-busy",
            "true"
        );

        try {
            const response = await fetch(detailUrl, {
                method: "GET",
                headers: {
                    "X-Requested-With": "XMLHttpRequest",
                },
            });

            const data =
                await readResponseData(response);

            if (!response.ok || !data.success) {
                throw new Error(
                    data.error ||
                    "Conversation load nahi ho saki."
                );
            }

            const conversation = data.conversation;

            currentConversationId =
                String(conversation.id);

            messagesBox.innerHTML = `
                <div class="ali-date-separator">
                    <span>Conversation</span>
                </div>
            `;

            if (
                Array.isArray(conversation.messages) &&
                conversation.messages.length
            ) {
                conversation.messages.forEach(message => {
                    addMessage(
                        message.role,
                        message.content
                    );
                });
            } else {
                addMessage(
                    "assistant",
                    "Is conversation mein abhi koi message nahi hai."
                );
            }

            setSelectedConversationRow(
                conversation.id
            );

            if (updateBrowserUrl) {
                const pageUrl = new URL(
                    window.location.href
                );
                pageUrl.searchParams.set(
                    "conversation",
                    conversation.id
                );

                window.history.replaceState(
                    {},
                    "",
                    pageUrl
                );
            }

            messageInput?.focus();
            scrollToBottom();
        } finally {
            messagesBox.removeAttribute(
                "aria-busy"
            );
        }
    }

    document.addEventListener(
        "click",
        async event => {
            const openButton =
                event.target.closest(
                    '[data-action="open-conversation"]'
                );

            if (!openButton) {
                return;
            }

            const row = openButton.closest(
                ".ali-history-row"
            );

            const conversationId =
                row?.dataset.conversationId;

            if (!conversationId) {
                return;
            }

            event.preventDefault();
            openButton.disabled = true;

            try {
                await loadConversation(
                    conversationId
                );
            } catch (error) {
                console.error(
                    "Conversation load error:",
                    error
                );
                alert(error.message);
            } finally {
                openButton.disabled = false;
            }
        }
    );

    async function postConversationAction(
        template,
        conversationId,
        payload = {}
    ) {
        const url =
            conversationUrl(
                template,
                conversationId
            );

        if (!url) {
            throw new Error(
                "Conversation action URL missing hai."
            );
        }

        const response = await fetch(url, {
            method: "POST",

            headers: {
                "Content-Type": "application/json",
                "X-CSRFToken": getCSRFToken(),
                "X-Requested-With": "XMLHttpRequest",
            },

            body: JSON.stringify(payload),
        });

        const data = await readResponseData(response);

        if (
            !response.ok ||
            data.success === false ||
            data.error
        ) {
            throw new Error(
                data.error ||
                "Conversation action failed."
            );
        }

        return data;
    }

    function closeConversationMenu() {
        if (conversationMenu) {
            conversationMenu.hidden = true;
        }
    }

    function updateConversationMenu(row) {
        const isPinned =
            row.dataset.pinned === "true";

        const isArchived =
            row.dataset.archived === "true";

        const pinText =
            pinMenuButton?.querySelector(
                '[data-role="pin-menu-text"]'
            );

        const archiveText =
            archiveMenuButton?.querySelector(
                '[data-role="archive-menu-text"]'
            );

        if (pinText) {
            pinText.textContent =
                isPinned ? "Unpin" : "Pin";
        }

        if (archiveText) {
            archiveText.textContent =
                isArchived
                    ? "Unarchive"
                    : "Archive";
        }

        if (pinMenuButton) {
            pinMenuButton.hidden = isArchived;
        }
    }

    function openConversationMenu(button, row) {
        if (!conversationMenu) {
            return;
        }

        selectedConversationRow = row;
        updateConversationMenu(row);

        conversationMenu.hidden = false;
        conversationMenu.style.position = "fixed";
        conversationMenu.style.zIndex = "9999";

        const buttonRect =
            button.getBoundingClientRect();

        const menuRect =
            conversationMenu.getBoundingClientRect();

        let left =
            buttonRect.right -
            menuRect.width;

        let top =
            buttonRect.bottom + 6;

        left = Math.max(
            8,
            Math.min(
                left,
                window.innerWidth -
                menuRect.width -
                8
            )
        );

        if (
            top + menuRect.height >
            window.innerHeight - 8
        ) {
            top =
                buttonRect.top -
                menuRect.height -
                6;
        }

        conversationMenu.style.left =
            `${left}px`;

        conversationMenu.style.top =
            `${Math.max(8, top)}px`;
    }

    document.addEventListener("click", event => {
        const menuButton =
            event.target.closest(
                '[data-action="open-menu"]'
            );

        if (menuButton) {
            event.preventDefault();
            event.stopPropagation();

            const row =
                menuButton.closest(
                    ".ali-history-row"
                );

            if (row) {
                openConversationMenu(
                    menuButton,
                    row
                );
            }

            return;
        }

        if (
            conversationMenu &&
            !conversationMenu.hidden &&
            !conversationMenu.contains(
                event.target
            )
        ) {
            closeConversationMenu();
        }
    });

    conversationMenu?.addEventListener(
        "click",
        async event => {
            const actionButton =
                event.target.closest(
                    "[data-menu-action]"
                );

            if (
                !actionButton ||
                !selectedConversationRow
            ) {
                return;
            }

            event.preventDefault();

            const action =
                actionButton.dataset.menuAction;

            const conversationId =
                selectedConversationRow
                    .dataset.conversationId;

            if (!conversationId) {
                return;
            }

            actionButton.disabled = true;

            try {
                if (action === "rename") {
                    const oldTitle =
                        selectedConversationRow
                            .dataset.title || "";

                    const newTitle =
                        window.prompt(
                            "Conversation ka naya naam:",
                            oldTitle
                        )?.trim();

                    if (
                        !newTitle ||
                        newTitle === oldTitle
                    ) {
                        return;
                    }

                    await postConversationAction(
                        conversationUrls.rename,
                        conversationId,
                        {
                            title: newTitle,
                            name: newTitle,
                        }
                    );

                    selectedConversationRow
                        .dataset.title = newTitle;

                    const titleElement =
                        selectedConversationRow
                            .querySelector(
                                '[data-role="conversation-title"]'
                            );

                    if (titleElement) {
                        titleElement.textContent =
                            newTitle;
                    }
                }

                if (action === "pin") {
                    await postConversationAction(
                        conversationUrls.pin,
                        conversationId
                    );

                    window.location.reload();
                    return;
                }

                if (action === "archive") {
                    const archived =
                        selectedConversationRow
                            .dataset.archived === "true";

                    await postConversationAction(
                        archived
                            ? conversationUrls.unarchive
                            : conversationUrls.archive,
                        conversationId
                    );

                    window.location.reload();
                    return;
                }

                if (action === "share") {
                    const data =
                        await postConversationAction(
                            conversationUrls.share,
                            conversationId
                        );

                    const shareUrl =
                        data.share_url ||
                        data.url ||
                        data.link ||
                        "";

                    sharedConversationId =
                        conversationId;

                    selectedConversationRow
                        .dataset.shared = "true";

                    if (shareLinkInput) {
                        shareLinkInput.value =
                            shareUrl;
                    }

                    if (disableShareButton) {
                        disableShareButton.hidden =
                            false;
                    }

                    if (shareModal) {
                        shareModal.hidden = false;
                    }
                }

                if (action === "delete") {
                    const confirmed =
                        window.confirm(
                            "Kya aap is conversation ko permanently delete karna chahte hain?"
                        );

                    if (!confirmed) {
                        return;
                    }

                    await postConversationAction(
                        conversationUrls.delete,
                        conversationId
                    );

                    selectedConversationRow.remove();
                    selectedConversationRow = null;
                }

                closeConversationMenu();
            } catch (error) {
                console.error(
                    "Conversation menu error:",
                    error
                );

                alert(error.message);
            } finally {
                actionButton.disabled = false;
            }
        }
    );

    function closeShareModal() {
        if (shareModal) {
            shareModal.hidden = true;
        }
    }

    closeShareModalButton?.addEventListener(
        "click",
        closeShareModal
    );

    shareDoneButton?.addEventListener(
        "click",
        closeShareModal
    );

    shareModal?.addEventListener(
        "click",
        event => {
            if (event.target === shareModal) {
                closeShareModal();
            }
        }
    );

    copyShareLinkButton?.addEventListener(
        "click",
        async () => {
            const shareUrl =
                shareLinkInput?.value || "";

            if (!shareUrl) {
                return;
            }

            await navigator.clipboard.writeText(
                shareUrl
            );

            const oldHtml =
                copyShareLinkButton.innerHTML;

            copyShareLinkButton.innerHTML =
                '<i class="bi bi-check-lg"></i> Copied';

            setTimeout(() => {
                copyShareLinkButton.innerHTML =
                    oldHtml;
            }, 1500);
        }
    );

    disableShareButton?.addEventListener(
        "click",
        async () => {
            if (!sharedConversationId) {
                return;
            }

            disableShareButton.disabled = true;

            try {
                await postConversationAction(
                    conversationUrls.disableShare,
                    sharedConversationId
                );

                if (shareLinkInput) {
                    shareLinkInput.value = "";
                }

                if (selectedConversationRow) {
                    selectedConversationRow
                        .dataset.shared = "false";
                }

                closeShareModal();
            } catch (error) {
                alert(error.message);
            } finally {
                disableShareButton.disabled = false;
            }
        }
    );

    archivedToggle?.addEventListener(
        "click",
        () => {
            if (!archivedList) {
                return;
            }

            archivedList.hidden =
                !archivedList.hidden;

            archivedChevron?.classList.toggle(
                "bi-chevron-down",
                archivedList.hidden
            );

            archivedChevron?.classList.toggle(
                "bi-chevron-up",
                !archivedList.hidden
            );
        }
    );

    historySearch?.addEventListener(
        "input",
        () => {
            const query =
                historySearch.value
                    .trim()
                    .toLowerCase();

            document
                .querySelectorAll(
                    ".ali-history-row"
                )
                .forEach(row => {
                    const title =
                        (
                            row.dataset.title ||
                            ""
                        ).toLowerCase();

                    row.hidden =
                        Boolean(query) &&
                        !title.includes(query);
                });
        }
    );

    window.addEventListener(
        "resize",
        closeConversationMenu
    );

    document.addEventListener(
        "keydown",
        event => {
            if (event.key === "Escape") {
                closeConversationMenu();
                closeShareModal();
            }
        }
    );

    // Initial setup
    const dashboardPrompt =
        sessionStorage.getItem("ali-dashboard-prompt");

    const dashboardLearningSubjectId =
        sessionStorage.getItem(
            "ali-learning-subject-id"
        );

    const requestedConversationId =
        new URLSearchParams(
            window.location.search
        ).get("conversation");

    if (
        requestedConversationId &&
        /^\d+$/.test(requestedConversationId)
    ) {
        loadConversation(
            requestedConversationId,
            false
        ).catch(error => {
            console.error(
                "Initial conversation load error:",
                error
            );
            alert(error.message);
        });
    } else if (
        dashboardPrompt !== null &&
        messageInput
    ) {
        messageInput.value = dashboardPrompt;
        currentLearningSubjectId =
            dashboardLearningSubjectId;

        sessionStorage.removeItem(
            "ali-dashboard-prompt"
        );
        sessionStorage.removeItem(
            "ali-learning-subject-id"
        );
    }

    resizeTextarea();
    highlightCode();
    addCopyButtons();
});