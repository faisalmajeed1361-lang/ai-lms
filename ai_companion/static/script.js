// ======================================================
// GLOBAL VARIABLES
// ======================================================

let messages = [];

let controller = null;

let currentPDFText = "";

let typingAudioContext = null;


// ======================================================
// TYPING SOUND
// ======================================================

function playTypingSound() {

    try {

        if (!typingAudioContext) {

            typingAudioContext =
                new (
                    window.AudioContext ||
                    window.webkitAudioContext
                )();

        }


        const oscillator =
            typingAudioContext
                .createOscillator();


        const gain =
            typingAudioContext
                .createGain();


        oscillator.frequency.value =
            500;


        gain.gain.value =
            0.03;


        oscillator.connect(
            gain
        );


        gain.connect(
            typingAudioContext.destination
        );


        oscillator.start();


        oscillator.stop(
            typingAudioContext
                .currentTime
                + 0.03
        );


    }
    catch (error) {

        console.log(
            "Typing sound error:",
            error
        );

    }

}


// ======================================================
// SEND MESSAGE
// ======================================================

async function sendMessage() {

    const input =
        document.getElementById(
            "messageInput"
        );


    const text =
        input.value.trim();


    if (!text) {

        return;

    }


    input.value = "";


    addMessage(
        "user",
        text
    );


    messages.push({

        role:
            "user",

        content:
            text

    });


    const assistantDiv =
        addMessage(
            "assistant",
            "Thinking..."
        );


    assistantDiv.innerHTML =
        "";


    document.getElementById(
        "sendBtn"
    ).disabled =
        true;


    document.getElementById(
        "stopBtn"
    ).disabled =
        false;


    controller =
        new AbortController();


    try {


        const response =
            await fetch(
                "/chat",
                {

                    method:
                        "POST",

                    headers: {

                        "Content-Type":
                            "application/json"

                    },

                    body:
                        JSON.stringify({

                            messages:
                                messages

                        }),

                    signal:
                        controller.signal

                }
            );


        const reader =
            response.body
                .getReader();


        const decoder =
            new TextDecoder();


        let fullResponse =
            "";


        while (true) {


            const {

                value,

                done

            } =
                await reader.read();


            if (done) {

                break;

            }


            const chunk =
                decoder.decode(
                    value
                );


            fullResponse +=
                chunk;


            assistantDiv.innerHTML =
                marked.parse(
                    fullResponse
                );


            playTypingSound();


            highlightCode();


            addCopyButtons();


            scrollToBottom();


        }


        messages.push({

            role:
                "assistant",

            content:
                fullResponse

        });


        addRegenerateButton(
            assistantDiv
        );


    }
    catch (error) {


        if (
            error.name ===
            "AbortError"
        ) {


            assistantDiv.innerHTML +=
                "<p><b>⏹ Generation stopped.</b></p>";


        }
        else {


            assistantDiv.innerHTML =
                "❌ Error: " +
                error.message;


        }


    }


    document.getElementById(
        "sendBtn"
    ).disabled =
        false;


    document.getElementById(
        "stopBtn"
    ).disabled =
        true;


    controller =
        null;

}


// ======================================================
// ADD MESSAGE
// ======================================================

function addMessage(
    role,
    text
) {


    const chatBox =
        document.getElementById(
            "chatBox"
        );


    const div =
        document.createElement(
            "div"
        );


    div.className =
        "message " +
        role;


    if (
        role ===
        "assistant"
    ) {


        div.innerHTML =
            marked.parse(
                text
            );


    }
    else {


        div.textContent =
            text;


    }


    chatBox.appendChild(
        div
    );


    scrollToBottom();


    return div;

}


// ======================================================
// CODE HIGHLIGHT
// ======================================================

function highlightCode() {


    document
        .querySelectorAll(
            "pre code"
        )
        .forEach(
            block => {

                hljs.highlightElement(
                    block
                );

            }
        );

}


// ======================================================
// COPY CODE BUTTON
// ======================================================

function addCopyButtons() {


    document
        .querySelectorAll(
            "pre"
        )
        .forEach(
            pre => {


                if (
                    pre.querySelector(
                        ".copy-btn"
                    )
                ) {

                    return;

                }


                const button =
                    document.createElement(
                        "button"
                    );


                button.className =
                    "copy-btn";


                button.textContent =
                    "Copy";


                button.onclick =
                    async () => {


                        const code =
                            pre
                                .querySelector(
                                    "code"
                                )
                                .innerText;


                        await navigator
                            .clipboard
                            .writeText(
                                code
                            );


                        button.textContent =
                            "Copied!";


                        setTimeout(
                            () => {

                                button.textContent =
                                    "Copy";

                            },
                            1500
                        );


                    };


                pre.appendChild(
                    button
                );


            }
        );

}


// ======================================================
// STOP GENERATING
// ======================================================

function stopGenerating() {


    if (controller) {


        controller.abort();


        controller =
            null;


    }

}


// ======================================================
// NEW CHAT
// ======================================================

function newChat() {


    messages =
        [];


    currentPDFText =
        "";


    document.getElementById(
        "chatBox"
    ).innerHTML = `

        <div class="welcome">

            <h2>
                Welcome to AI Companion 👋
            </h2>

            <p>
                Start a new conversation.
            </p>

        </div>

    `;

}


// ======================================================
// DARK LIGHT THEME
// ======================================================

function toggleTheme() {


    document.body
        .classList
        .toggle(
            "dark"
        );


}


// ======================================================
// ENTER KEY
// ======================================================

function handleKey(
    event
) {


    if (

        event.key ===
        "Enter"

        &&

        !event.shiftKey

    ) {


        event.preventDefault();


        sendMessage();


    }

}


// ======================================================
// PDF UPLOAD
// ======================================================

async function uploadPDF(
    input
) {


    const file =
        input.files[0];


    if (!file) {

        return;

    }


    const formData =
        new FormData();


    formData.append(
        "file",
        file
    );


    addMessage(
        "user",
        "📄 Uploading PDF: " +
        file.name
    );


    try {


        const response =
            await fetch(
                "/upload-pdf",
                {

                    method:
                        "POST",

                    body:
                        formData

                }
            );


        const data =
            await response.json();


        if (
            data.error
        ) {


            addMessage(
                "assistant",
                "❌ " +
                data.error
            );


            return;

        }


        currentPDFText =
            data.text;


        messages.push({

            role:
                "system",

            content:
                "The user uploaded a PDF named " +
                data.filename +
                ". Here is the extracted PDF text:\n\n" +
                currentPDFText

        });


        addMessage(

            "assistant",

            "📄 **PDF uploaded successfully!**\n\n" +
            "You can now ask questions about **" +
            data.filename +
            "**."

        );


    }
    catch (error) {


        addMessage(

            "assistant",

            "❌ PDF upload failed."

        );


    }


    input.value =
        "";

}


// ======================================================
// IMAGE UPLOAD
// ======================================================

async function uploadImage(
    input
) {


    const file =
        input.files[0];


    if (!file) {

        return;

    }


    const formData =
        new FormData();


    formData.append(
        "image",
        file
    );


    addMessage(

        "user",

        "🖼️ Analyzing image: " +
        file.name

    );


    try {


        const response =
            await fetch(

                "/analyze-image",

                {

                    method:
                        "POST",

                    body:
                        formData

                }

            );


        const data =
            await response.json();


        if (
            data.error
        ) {


            addMessage(

                "assistant",

                "❌ " +
                data.error

            );


            return;

        }


        addMessage(

            "assistant",

            data.response

        );


        messages.push({

            role:
                "assistant",

            content:
                data.response

        });


    }
    catch (error) {


        addMessage(

            "assistant",

            "❌ Image analysis failed."

        );


    }


    input.value =
        "";

}


// ======================================================
// VOICE INPUT
// ======================================================

// ======================================================
// 🎤 VOICE INPUT
// ======================================================

let recognition = null;
let isListening = false;


function startVoice() {

    const SpeechRecognition =
        window.SpeechRecognition ||
        window.webkitSpeechRecognition;


    if (!SpeechRecognition) {

        alert(
            "Voice input is not supported. Please use Google Chrome."
        );

        return;

    }


    // Agar already listening hai to stop karo

    if (isListening && recognition) {

        recognition.stop();

        return;

    }


    recognition =
        new SpeechRecognition();


    recognition.lang =
        "en-US";


    recognition.continuous =
        false;


    recognition.interimResults =
        true;


    const voiceBtn =
        document.getElementById(
            "voiceBtn"
        );


    const input =
        document.getElementById(
            "messageInput"
        );


    // START

    recognition.onstart =
        function() {

            isListening =
                true;


            voiceBtn.textContent =
                "🔴";


            voiceBtn.title =
                "Listening... Click to stop";

        };


    // RESULT

    recognition.onresult =
        function(event) {

            let transcript =
                "";


            for (
                let i =
                    event.resultIndex;

                i <
                    event.results.length;

                i++
            ) {

                transcript +=
                    event.results[i][0]
                        .transcript;

            }


            input.value =
                transcript;


            input.style.height =
                "auto";


            input.style.height =
                input.scrollHeight +
                "px";

        };


    // ERROR

    recognition.onerror =
        function(event) {

            console.log(
                "Voice Error:",
                event.error
            );


            if (
                event.error ===
                "not-allowed"
            ) {

                alert(
                    "Microphone permission denied. Please allow microphone access."
                );

            }

        };


    // END

    recognition.onend =
        function() {

            isListening =
                false;


            voiceBtn.textContent =
                "🎤";


            voiceBtn.title =
                "Voice Input";

        };


    recognition.start();

}


// ======================================================
// EXPORT PDF
// ======================================================

async function exportPDF() {


    if (
        messages.length ===
        0
    ) {


        alert(
            "No chat available."
        );


        return;

    }


    const response =
        await fetch(

            "/export-pdf",

            {

                method:
                    "POST",

                headers: {

                    "Content-Type":
                        "application/json"

                },

                body:
                    JSON.stringify({

                        messages:
                            messages

                    })

            }

        );


    const blob =
        await response.blob();


    downloadBlob(

        blob,

        "AI_Companion_Chat.pdf"

    );

}


// ======================================================
// EXPORT DOCX
// ======================================================

async function exportDOCX() {


    if (
        messages.length ===
        0
    ) {


        alert(
            "No chat available."
        );


        return;

    }


    const response =
        await fetch(

            "/export-docx",

            {

                method:
                    "POST",

                headers: {

                    "Content-Type":
                        "application/json"

                },

                body:
                    JSON.stringify({

                        messages:
                            messages

                    })

            }

        );


    const blob =
        await response.blob();


    downloadBlob(

        blob,

        "AI_Companion_Chat.docx"

    );

}


// ======================================================
// DOWNLOAD FILE
// ======================================================

function downloadBlob(
    blob,
    filename
) {


    const url =
        window.URL.createObjectURL(
            blob
        );


    const link =
        document.createElement(
            "a"
        );


    link.href =
        url;


    link.download =
        filename;


    link.click();


    window.URL.revokeObjectURL(
        url
    );

}


// ======================================================
// SCROLL
// ======================================================

function scrollToBottom() {


    const chatBox =
        document.getElementById(
            "chatBox"
        );


    chatBox.scrollTop =
        chatBox.scrollHeight;

}


// ======================================================
// REGENERATE
// ======================================================

function addRegenerateButton(
    assistantDiv
) {


    const button =
        document.createElement(
            "button"
        );


    button.textContent =
        "🔄 Regenerate";


    button.onclick =
        function() {


            if (
                messages.length <
                2
            ) {

                return;

            }


            messages.pop();


            sendMessageFromHistory();


        };


    assistantDiv.appendChild(
        button
    );

}


// ======================================================
// REGENERATE REQUEST
// ======================================================

async function sendMessageFromHistory() {


    const assistantDiv =
        addMessage(
            "assistant",
            ""
        );


    controller =
        new AbortController();


    try {


        const response =
            await fetch(

                "/chat",

                {

                    method:
                        "POST",

                    headers: {

                        "Content-Type":
                            "application/json"

                    },

                    body:
                        JSON.stringify({

                            messages:
                                messages

                        }),

                    signal:
                        controller.signal

                }

            );


        const reader =
            response.body
                .getReader();


        const decoder =
            new TextDecoder();


        let result =
            "";


        while (true) {


            const {

                value,

                done

            } =
                await reader.read();


            if (done) {

                break;

            }


            result +=
                decoder.decode(
                    value
                );


            assistantDiv.innerHTML =
                marked.parse(
                    result
                );


            highlightCode();


            addCopyButtons();


        }


        messages.push({

            role:
                "assistant",

            content:
                result

        });


    }
    catch (error) {


        console.log(
            error
        );


    }


    controller =
        null;

}
// ======================================================
// 📄 PDF UPLOAD
// ======================================================

let currentPDFText = "";


async function uploadPDF(input) {

    const file =
        input.files[0];


    if (!file) {

        return;

    }


    if (
        file.type !==
        "application/pdf"
    ) {

        alert(
            "Please select a PDF file."
        );

        return;

    }


    const formData =
        new FormData();


    formData.append(
        "file",
        file
    );


    addMessage(
        "user",
        "📄 Uploading PDF: " +
        file.name
    );


    try {

        const response =
            await fetch(
                "/ali/upload-pdf/",
                {
                    method: "POST",

                    body: formData,

                    headers: {
                        "X-CSRFToken":
                            getCSRFToken()
                    }
                }
            );


        const data =
            await response.json();


        if (
            !data.success
        ) {

            addMessage(
                "assistant",
                "❌ " +
                (
                    data.error ||
                    "PDF upload failed."
                )
            );

            return;

        }


        // PDF text save

        currentPDFText =
            data.text;


        addMessage(
            "assistant",

            "📄 **PDF uploaded successfully!**\n\n" +

            "File: **" +
            data.filename +
            "**\n\n" +

            "Ab aap is PDF ke baare mein mujhse question pooch sakte hain."
        );


        console.log(
            "PDF Text:",
            currentPDFText
        );


    }
    catch (error) {

        console.error(
            "PDF Error:",
            error
        );


        addMessage(
            "assistant",

            "❌ PDF upload failed. " +
            "Please check Django server."
        );

    }


    input.value =
        "";

}
// ======================================================
// DJANGO CSRF TOKEN
// ======================================================

function getCSRFToken() {

    let cookieValue =
        null;


    if (
        document.cookie &&
        document.cookie !== ""
    ) {

        const cookies =
            document.cookie.split(";");


        for (
            let cookie of cookies
        ) {

            cookie =
                cookie.trim();


            if (
                cookie.startsWith(
                    "csrftoken="
                )
            ) {

                cookieValue =
                    decodeURIComponent(
                        cookie.substring(
                            "csrftoken=".length
                        )
                    );

                break;

            }

        }

    }


    return cookieValue;

}