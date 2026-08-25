"use strict";

document.addEventListener("DOMContentLoaded", function () {

    /* =====================================================
       Student Subject Progress Bars
    ====================================================== */

    document
        .querySelectorAll("[data-subject-progress]")
        .forEach(function (progressBar) {
            const rawValue = Number(
                progressBar.dataset.subjectProgress
            );

            const safeValue = Math.min(
                100,
                Math.max(
                    0,
                    Number.isFinite(rawValue)
                        ? rawValue
                        : 0
                )
            );

            progressBar.style.width =
                safeValue + "%";
        });


    /* =====================================================
       Weak Concept Progress Bars
    ====================================================== */

    const weakProgressBars =
        document.querySelectorAll(
            ".weak-progress-fill[data-progress]"
        );

    weakProgressBars.forEach(function (progressBar) {
        const progressValue = Number(
            progressBar.dataset.progress
        );

        const safeProgress = Math.min(
            100,
            Math.max(
                0,
                Number.isFinite(progressValue)
                    ? progressValue
                    : 0
            )
        );

        progressBar.style.width = "0%";

        window.requestAnimationFrame(function () {
            window.setTimeout(function () {
                progressBar.style.width =
                    safeProgress + "%";
            }, 150);
        });
    });


    /* =====================================================
       ALI Prompt Links
    ====================================================== */

    const aiLinks = document.querySelectorAll(
        "[data-ai-prompt]"
    );

    aiLinks.forEach(function (link) {
        link.addEventListener("click", function () {
            const prompt =
                link.getAttribute(
                    "data-ai-prompt"
                ) || "";

            sessionStorage.setItem(
                "ali-dashboard-prompt",
                prompt
            );

            const learningSubjectId =
                link.getAttribute(
                    "data-learning-subject-id"
                );

            if (learningSubjectId) {
                sessionStorage.setItem(
                    "ali-learning-subject-id",
                    learningSubjectId
                );
            } else {
                sessionStorage.removeItem(
                    "ali-learning-subject-id"
                );
            }
        });
    });


    /* =====================================================
       Student Subject Modal Elements
    ====================================================== */

    const panel =
        document.getElementById(
            "studentSubjectsPanel"
        );

    const modalBackdrop =
        document.getElementById(
            "studentSubjectModalBackdrop"
        );

    const openButton =
        document.getElementById(
            "openStudentSubjectModal"
        );

    const closeButton =
        document.getElementById(
            "closeStudentSubjectModal"
        );

    const cancelButton =
        document.getElementById(
            "cancelStudentSubjectModal"
        );

    const form =
        document.getElementById(
            "studentSubjectForm"
        );

    const saveButton =
        document.getElementById(
            "saveStudentSubject"
        );

    const errorBox =
        document.getElementById(
            "studentSubjectFormError"
        );


    /* =====================================================
       CSRF Token
    ====================================================== */

    function getCsrfToken() {
        const input = document.querySelector(
            "#studentSubjectCsrfForm " +
            "input[name='csrfmiddlewaretoken']"
        );

        return input ? input.value : "";
    }


    /* =====================================================
       Open Student Subject Modal
    ====================================================== */

    function openModal() {
        if (!modalBackdrop) {
            return;
        }

        modalBackdrop.hidden = false;

        document.body.classList.add(
            "student-subject-modal-open"
        );

        const subjectInput =
            form?.querySelector(
                "[name='subject_name']"
            );

        window.setTimeout(function () {
            subjectInput?.focus();
        }, 50);
    }


    /* =====================================================
       Close Student Subject Modal
    ====================================================== */

    function closeModal() {
        if (!modalBackdrop) {
            return;
        }

        modalBackdrop.hidden = true;

        document.body.classList.remove(
            "student-subject-modal-open"
        );

        if (errorBox) {
            errorBox.hidden = true;
            errorBox.textContent = "";
        }
    }


    /* =====================================================
       Student Subject Modal Events
    ====================================================== */

    openButton?.addEventListener(
        "click",
        openModal
    );

    closeButton?.addEventListener(
        "click",
        closeModal
    );

    cancelButton?.addEventListener(
        "click",
        closeModal
    );

    modalBackdrop?.addEventListener(
        "click",
        function (event) {
            if (event.target === modalBackdrop) {
                closeModal();
            }
        }
    );

    document.addEventListener(
        "keydown",
        function (event) {
            if (
                event.key === "Escape" &&
                modalBackdrop &&
                !modalBackdrop.hidden
            ) {
                closeModal();
            }
        }
    );


    /* =====================================================
       Add Student Learning Subject
    ====================================================== */

    form?.addEventListener(
        "submit",
        async function (event) {
            event.preventDefault();

            if (!panel || !saveButton) {
                return;
            }

            const formData = new FormData(form);

            const payload = {
                subject_name:
                    formData.get("subject_name"),

                current_level:
                    formData.get("current_level"),

                learning_goal:
                    formData.get("learning_goal"),

                weekly_study_minutes:
                    formData.get(
                        "weekly_study_minutes"
                    ),

                target_date:
                    formData.get("target_date"),

                priority:
                    formData.get("priority"),
            };

            saveButton.disabled = true;

            saveButton.innerHTML =
                '<span class="student-subject-spinner">' +
                "</span>" +
                " Saving...";

            if (errorBox) {
                errorBox.hidden = true;
                errorBox.textContent = "";
            }

            try {
                const response = await fetch(
                    panel.dataset.addSubjectUrl,
                    {
                        method: "POST",

                        headers: {
                            "Content-Type":
                                "application/json",

                            "X-CSRFToken":
                                getCsrfToken(),

                            "X-Requested-With":
                                "XMLHttpRequest",
                        },

                        body: JSON.stringify(
                            payload
                        ),
                    }
                );

                const data =
                    await response.json();

                if (
                    !response.ok ||
                    !data.success
                ) {
                    throw new Error(
                        data.error ||
                        "Subject save nahi ho saka."
                    );
                }

                form.reset();
                closeModal();

                window.location.reload();

            } catch (error) {
                if (errorBox) {
                    errorBox.textContent =
                        error.message;

                    errorBox.hidden = false;
                }

            } finally {
                saveButton.disabled = false;

                saveButton.innerHTML =
                    '<i class="bi bi-stars"></i>' +
                    " Add to My Learning";
            }
        }
    );
/* =========================================================
   Dashboard Search
========================================================= */

document.addEventListener("DOMContentLoaded", function () {
    const searchInputs = document.querySelectorAll(
        ".navbar-search input[type='search'], " +
        "#mobileSearchInput"
    );

    if (!searchInputs.length) {
        return;
    }

    /*
     * Sidebar aur dashboard ke asli links collect honge.
     * href="#" aur empty links search results mein nahi aayenge.
     */
    function getSearchItems() {
        const links = document.querySelectorAll(
            ".sidebar-navigation a, " +
            ".quick-actions-card a, " +
            "[data-search-title]"
        );

        const items = [];
        const savedUrls = new Set();

        links.forEach(function (link) {
            const href =
                link.getAttribute("href") || "";

            const customTitle =
                link.getAttribute(
                    "data-search-title"
                );

            const title = (
                customTitle ||
                link.textContent ||
                ""
            )
                .replace(/\s+/g, " ")
                .trim();

            if (
                !title ||
                !href ||
                href === "#" ||
                href.startsWith("#") ||
                href.startsWith("javascript:")
            ) {
                return;
            }

            const uniqueKey =
                title.toLowerCase() + "|" + href;

            if (savedUrls.has(uniqueKey)) {
                return;
            }

            savedUrls.add(uniqueKey);

            items.push({
                title: title,
                href: href,
            });
        });

        return items;
    }

    const searchItems = getSearchItems();

    function createResultsBox(input) {
        const wrapper = input.closest(
            ".navbar-search, .mobile-search-inner"
        );

        if (!wrapper) {
            return null;
        }

        wrapper.style.position = "relative";

        let resultsBox =
            wrapper.querySelector(
                ".dashboard-search-results"
            );

        if (!resultsBox) {
            resultsBox =
                document.createElement("div");

            resultsBox.className =
                "dashboard-search-results";

            Object.assign(
                resultsBox.style,
                {
                    position: "absolute",
                    top: "calc(100% + 10px)",
                    left: "0",
                    right: "0",
                    zIndex: "5000",
                    display: "none",
                    maxHeight: "340px",
                    overflowY: "auto",
                    padding: "8px",
                    border:
                        "1px solid rgba(124, 92, 255, 0.45)",
                    borderRadius: "14px",
                    background:
                        "rgba(8, 18, 39, 0.98)",
                    boxShadow:
                        "0 18px 45px rgba(0, 0, 0, 0.45)",
                    backdropFilter: "blur(18px)",
                }
            );

            wrapper.appendChild(resultsBox);
        }

        return resultsBox;
    }

    function closeAllSearchResults() {
        document
            .querySelectorAll(
                ".dashboard-search-results"
            )
            .forEach(function (box) {
                box.style.display = "none";
            });
    }

    function showEmptyResult(resultsBox, query) {
        resultsBox.innerHTML = "";

        const emptyItem =
            document.createElement("div");

        emptyItem.textContent =
            'No result found for "' +
            query +
            '"';

        Object.assign(
            emptyItem.style,
            {
                padding: "14px",
                color: "#94a3b8",
                fontSize: "14px",
                textAlign: "center",
            }
        );

        resultsBox.appendChild(emptyItem);
        resultsBox.style.display = "block";
    }

    function displayResults(input) {
        const query = input.value
            .toLowerCase()
            .trim();

        const resultsBox =
            createResultsBox(input);

        if (!resultsBox) {
            return;
        }

        resultsBox.innerHTML = "";

        if (!query) {
            resultsBox.style.display = "none";
            return;
        }

        const matchingItems =
            searchItems.filter(function (item) {
                return item.title
                    .toLowerCase()
                    .includes(query);
            });

        if (!matchingItems.length) {
            showEmptyResult(
                resultsBox,
                input.value.trim()
            );
            return;
        }

        matchingItems
            .slice(0, 10)
            .forEach(function (item, index) {
                const resultLink =
                    document.createElement("a");

                resultLink.href = item.href;
                resultLink.className =
                    "dashboard-search-result-item";

                resultLink.innerHTML =
                    '<span style="' +
                    "display:grid;" +
                    "width:38px;" +
                    "height:38px;" +
                    "place-items:center;" +
                    "border-radius:10px;" +
                    "background:rgba(124,58,237,.18);" +
                    "color:#a78bfa;" +
                    '">' +
                    '<i class="bi bi-search"></i>' +
                    "</span>" +
                    '<span style="' +
                    "display:flex;" +
                    "flex-direction:column;" +
                    "gap:3px;" +
                    '">' +
                    "<strong>" +
                    item.title +
                    "</strong>" +
                    "<small>Open page</small>" +
                    "</span>";

                Object.assign(
                    resultLink.style,
                    {
                        display: "flex",
                        alignItems: "center",
                        gap: "11px",
                        padding: "10px",
                        borderRadius: "10px",
                        color: "#ffffff",
                        textDecoration: "none",
                        fontSize: "14px",
                        transition:
                            "background .2s ease",
                    }
                );

                const small =
                    resultLink.querySelector(
                        "small"
                    );

                if (small) {
                    small.style.color =
                        "#8294b3";
                }

                resultLink.addEventListener(
                    "mouseenter",
                    function () {
                        resultLink.style.background =
                            "rgba(124, 58, 237, 0.18)";
                    }
                );

                resultLink.addEventListener(
                    "mouseleave",
                    function () {
                        resultLink.style.background =
                            "transparent";
                    }
                );

                if (index === 0) {
                    resultLink.dataset.firstResult =
                        "true";
                }

                resultsBox.appendChild(
                    resultLink
                );
            });

        resultsBox.style.display = "block";
    }

    searchInputs.forEach(function (input) {
        input.addEventListener(
            "input",
            function () {
                displayResults(input);
            }
        );

        input.addEventListener(
            "focus",
            function () {
                if (input.value.trim()) {
                    displayResults(input);
                }
            }
        );

        input.addEventListener(
            "keydown",
            function (event) {
                if (event.key === "Escape") {
                    input.value = "";
                    closeAllSearchResults();
                    return;
                }

                if (event.key !== "Enter") {
                    return;
                }

                event.preventDefault();

                const resultsBox =
                    createResultsBox(input);

                const firstResult =
                    resultsBox?.querySelector(
                        "[data-first-result='true']"
                    );

                if (firstResult) {
                    window.location.href =
                        firstResult.href;
                }
            }
        );

        /*
         * Browser search input ka cross button
         * press hone par results close honge.
         */
        input.addEventListener(
            "search",
            function () {
                if (!input.value.trim()) {
                    closeAllSearchResults();
                }
            }
        );
    });

    document.addEventListener(
        "click",
        function (event) {
            if (
                !event.target.closest(
                    ".navbar-search"
                ) &&
                !event.target.closest(
                    ".mobile-search-inner"
                )
            ) {
                closeAllSearchResults();
            }
        }
    );
});
});