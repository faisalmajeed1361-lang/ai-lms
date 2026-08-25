"use strict";

// ============================================================
// AI LMS Main Dashboard JavaScript
// ============================================================

document.addEventListener("DOMContentLoaded", function () {

    // ========================================================
    // Utility Functions
    // ========================================================

    function getSafePercentage(value) {
        const numberValue = Number(value);

        if (!Number.isFinite(numberValue)) {
            return 0;
        }

        return Math.min(
            100,
            Math.max(0, numberValue)
        );
    }

    function animateProgressBars(
        selector,
        dataAttribute,
        delay
    ) {
        const progressBars =
            document.querySelectorAll(selector);

        progressBars.forEach(function (progressBar) {
            const rawValue = progressBar.getAttribute(
                dataAttribute
            );

            const safeValue =
                getSafePercentage(rawValue);

            progressBar.style.width = "0%";

            window.requestAnimationFrame(function () {
                window.setTimeout(function () {
                    progressBar.style.width =
                        safeValue + "%";
                }, delay || 200);
            });
        });
    }

    // ========================================================
    // Study Plan
    // ========================================================

    const viewFullStudyPlanButton =
        document.getElementById(
            "viewFullStudyPlan"
        );

    if (viewFullStudyPlanButton) {
        viewFullStudyPlanButton.addEventListener(
            "click",
            function () {
                const targetUrl =
                    viewFullStudyPlanButton.getAttribute(
                        "data-url"
                    );

                if (targetUrl) {
                    window.location.href = targetUrl;
                    return;
                }

                alert(
                    "Complete AI Study Planner " +
                    "will be connected here."
                );
            }
        );
    }

    // ========================================================
    // Detailed ALI Insight
    // ========================================================

    const detailedInsightButton =
        document.getElementById(
            "viewDetailedInsight"
        );

    if (detailedInsightButton) {
        detailedInsightButton.addEventListener(
            "click",
            function () {
                const targetUrl =
                    detailedInsightButton.getAttribute(
                        "data-url"
                    );

                if (targetUrl) {
                    window.location.href = targetUrl;
                    return;
                }

                alert(
                    "Detailed ALI learning analysis " +
                    "will open here."
                );
            }
        );
    }

    // ========================================================
    // AI Learning Companion
    // ========================================================

    const companionStudyButton =
        document.getElementById(
            "startCompanionStudy"
        );

    const customizeCompanionButton =
        document.getElementById(
            "customizeCompanion"
        );

    const companionActionCards =
        document.querySelectorAll(
            ".companion-action-card"
        );

    if (companionStudyButton) {
        companionStudyButton.addEventListener(
            "click",
            function () {
                const targetUrl =
                    companionStudyButton.getAttribute(
                        "data-url"
                    );

                if (targetUrl) {
                    window.location.href = targetUrl;
                    return;
                }

                alert(
                    "ALI is preparing your personalized " +
                    "learning session."
                );
            }
        );
    }

    if (customizeCompanionButton) {
        customizeCompanionButton.addEventListener(
            "click",
            function () {
                alert(
                    "Here you will customize ALI's " +
                    "personality, teaching style and " +
                    "explanation method."
                );
            }
        );
    }

    companionActionCards.forEach(
        function (actionCard) {
            actionCard.addEventListener(
                "click",
                function () {
                    const selectedAction =
                        actionCard.getAttribute(
                            "data-action"
                        );

                    const targetUrl =
                        actionCard.getAttribute(
                            "data-url"
                        );

                    if (targetUrl) {
                        window.location.href = targetUrl;
                        return;
                    }

                    if (!selectedAction) {
                        return;
                    }

                    alert(
                        selectedAction +
                        " mode will open inside " +
                        "the AI Companion."
                    );
                }
            );
        }
    );

    // ========================================================
    // Weak Concepts Progress
    // ========================================================

    animateProgressBars(
        ".weak-progress-fill[data-progress]",
        "data-progress",
        250
    );

    const weakPracticeButtons =
        document.querySelectorAll(
            ".weak-practice-button"
        );

    weakPracticeButtons.forEach(function (button) {
        button.addEventListener(
            "click",
            function () {
                const selectedTopic =
                    button.getAttribute(
                        "data-topic"
                    );

                const targetUrl =
                    button.getAttribute(
                        "data-url"
                    );

                if (targetUrl) {
                    window.location.href = targetUrl;
                    return;
                }

                if (!selectedTopic) {
                    return;
                }

                alert(
                    "ALI is preparing a personalized " +
                    "practice session for:\n\n" +
                    selectedTopic
                );
            }
        );
    });

    const improveWeakConceptsButton =
        document.getElementById(
            "improveWeakConcepts"
        );

    if (improveWeakConceptsButton) {
        improveWeakConceptsButton.addEventListener(
            "click",
            function () {
                const targetUrl =
                    improveWeakConceptsButton.getAttribute(
                        "data-url"
                    );

                if (targetUrl) {
                    window.location.href = targetUrl;
                    return;
                }

                alert(
                    "ALI is creating your complete " +
                    "weak-concept improvement plan."
                );
            }
        );
    }

    // ========================================================
    // Misconception Alerts
    // ========================================================

    const misconceptionFixButtons =
        document.querySelectorAll(
            ".misconception-fix-button"
        );

    misconceptionFixButtons.forEach(
        function (button) {
            button.addEventListener(
                "click",
                function () {
                    const selectedConcept =
                        button.getAttribute(
                            "data-concept"
                        );

                    const targetUrl =
                        button.getAttribute(
                            "data-url"
                        );

                    if (targetUrl) {
                        window.location.href = targetUrl;
                        return;
                    }

                    if (!selectedConcept) {
                        return;
                    }

                    alert(
                        "ALI is preparing a misconception " +
                        "correction session for:\n\n" +
                        selectedConcept
                    );
                }
            );
        }
    );

    const reviewAllMisconceptionsButton =
        document.getElementById(
            "reviewAllMisconceptions"
        );

    if (reviewAllMisconceptionsButton) {
        reviewAllMisconceptionsButton.addEventListener(
            "click",
            function () {
                const targetUrl =
                    reviewAllMisconceptionsButton
                        .getAttribute("data-url");

                if (targetUrl) {
                    window.location.href = targetUrl;
                    return;
                }

                alert(
                    "Your complete misconception " +
                    "report will open here."
                );
            }
        );
    }

    // ========================================================
    // Forgetting Forecast
    // ========================================================

    animateProgressBars(
        ".memory-progress-fill[data-memory]",
        "data-memory",
        250
    );

    const forgettingReviewButtons =
        document.querySelectorAll(
            ".forgetting-review-button"
        );

    forgettingReviewButtons.forEach(
        function (button) {
            button.addEventListener(
                "click",
                function () {
                    const selectedTopic =
                        button.getAttribute(
                            "data-topic"
                        );

                    const targetUrl =
                        button.getAttribute(
                            "data-url"
                        );

                    if (targetUrl) {
                        window.location.href = targetUrl;
                        return;
                    }

                    if (!selectedTopic) {
                        return;
                    }

                    alert(
                        "ALI is preparing a smart " +
                        "revision session for:\n\n" +
                        selectedTopic
                    );
                }
            );
        }
    );

    const reviewForgettingForecastButton =
        document.getElementById(
            "reviewForgettingForecast"
        );

    if (reviewForgettingForecastButton) {
        reviewForgettingForecastButton
            .addEventListener(
                "click",
                function () {
                    const targetUrl =
                        reviewForgettingForecastButton
                            .getAttribute("data-url");

                    if (targetUrl) {
                        window.location.href = targetUrl;
                        return;
                    }

                    alert(
                        "ALI is creating your complete " +
                        "memory revision plan."
                    );
                }
            );
    }

    // ========================================================
    // Continue Learning Progress
    // ========================================================

    animateProgressBars(
        ".continue-progress-fill" +
        "[data-course-progress]",
        "data-course-progress",
        250
    );

    /*
     * IMPORTANT:
     *
     * Only buttons having both data-course and data-topic
     * receive the temporary popup.
     *
     * Normal course links such as:
     *
     * <a class="continue-course-button" href="/courses/10/">
     *
     * will open normally and will NOT display:
     * Course: null
     * Topic: null
     */

    const continueCourseButtons =
        document.querySelectorAll(
            ".continue-course-button" +
            "[data-course][data-topic]"
        );

    continueCourseButtons.forEach(
        function (button) {
            button.addEventListener(
                "click",
                function (event) {
                    const selectedCourse =
                        button.getAttribute(
                            "data-course"
                        );

                    const selectedTopic =
                        button.getAttribute(
                            "data-topic"
                        );

                    if (
                        !selectedCourse ||
                        !selectedTopic
                    ) {
                        return;
                    }

                    const targetUrl =
                        button.getAttribute(
                            "href"
                        );

                    /*
                     * If a valid real page URL exists,
                     * allow the browser to open it normally.
                     */
                    if (
                        targetUrl &&
                        targetUrl !== "#" &&
                        !targetUrl.startsWith(
                            "javascript:"
                        )
                    ) {
                        return;
                    }

                    event.preventDefault();

                    alert(
                        "Continue Learning\n\n" +
                        "Course: " +
                        selectedCourse +
                        "\n" +
                        "Topic: " +
                        selectedTopic
                    );
                }
            );
        }
    );

    // ========================================================
    // Student Subject Progress
    // ========================================================

    animateProgressBars(
        "[data-subject-progress]",
        "data-subject-progress",
        200
    );

    // ========================================================
    // AI Prompt Links
    // ========================================================

    const aiPromptLinks =
        document.querySelectorAll(
            "[data-ai-prompt]"
        );

    aiPromptLinks.forEach(function (link) {
        link.addEventListener(
            "click",
            function () {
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
            }
        );
    });

    // ========================================================
    // Mobile Search Panel
    // ========================================================

    const mobileSearchButton =
        document.getElementById(
            "mobileSearchButton"
        );

    const mobileSearchPanel =
        document.getElementById(
            "mobileSearchPanel"
        );

    const mobileSearchInput =
        document.getElementById(
            "mobileSearchInput"
        );

    const closeMobileSearchButton =
        document.getElementById(
            "closeMobileSearch"
        );

    function openMobileSearch() {
        if (!mobileSearchPanel) {
            return;
        }

        mobileSearchPanel.classList.add("show");

        window.setTimeout(function () {
            if (mobileSearchInput) {
                mobileSearchInput.focus();
            }
        }, 100);
    }

    function closeMobileSearch() {
        if (!mobileSearchPanel) {
            return;
        }

        mobileSearchPanel.classList.remove(
            "show"
        );
    }

    if (mobileSearchButton) {
        mobileSearchButton.addEventListener(
            "click",
            openMobileSearch
        );
    }

    if (closeMobileSearchButton) {
        closeMobileSearchButton
            .addEventListener(
                "click",
                closeMobileSearch
            );
    }

    document.addEventListener(
        "keydown",
        function (event) {
            if (
                event.key === "Escape" &&
                mobileSearchPanel &&
                mobileSearchPanel.classList
                    .contains("show")
            ) {
                closeMobileSearch();
            }
        }
    );

    // ========================================================
    // Dashboard Search
    // ========================================================

    const desktopSearchInput =
        document.querySelector(
            ".navbar-search input[type='search']"
        );

    const dashboardSearchInputs = [
        desktopSearchInput,
        mobileSearchInput,
    ].filter(Boolean);

    const searchableLinks = Array.from(
        document.querySelectorAll(
            ".sidebar-navigation a.sidebar-link"
        )
    ).filter(function (link) {
        const href =
            link.getAttribute("href");

        return (
            href &&
            href !== "#" &&
            !href.startsWith("#")
        );
    });

    function createSearchResults(input) {
        const searchContainer =
            input.closest(
                ".navbar-search, " +
                ".mobile-search-inner"
            );

        if (!searchContainer) {
            return null;
        }

        let resultsBox =
            searchContainer.querySelector(
                ".dashboard-search-results"
            );

        if (!resultsBox) {
            resultsBox =
                document.createElement("div");

            resultsBox.className =
                "dashboard-search-results";

            resultsBox.hidden = true;

            searchContainer.appendChild(
                resultsBox
            );
        }

        return resultsBox;
    }

    function closeSearchResults() {
        document
            .querySelectorAll(
                ".dashboard-search-results"
            )
            .forEach(function (resultsBox) {
                resultsBox.hidden = true;
                resultsBox.innerHTML = "";
            });
    }

    function showSearchResults(input) {
        const resultsBox =
            createSearchResults(input);

        if (!resultsBox) {
            return;
        }

        const searchValue =
            input.value
                .trim()
                .toLowerCase();

        resultsBox.innerHTML = "";

        if (!searchValue) {
            resultsBox.hidden = true;
            return;
        }

        const matches =
            searchableLinks.filter(
                function (link) {
                    const label = (
                        link.textContent || ""
                    )
                        .trim()
                        .toLowerCase();

                    const keywords = (
                        link.dataset
                            .searchKeywords || ""
                    ).toLowerCase();

                    return (
                        label.includes(
                            searchValue
                        ) ||
                        keywords.includes(
                            searchValue
                        )
                    );
                }
            );

        if (!matches.length) {
            const emptyMessage =
                document.createElement("div");

            emptyMessage.className =
                "dashboard-search-empty";

            emptyMessage.textContent =
                "Koi matching page nahi mila.";

            resultsBox.appendChild(
                emptyMessage
            );

            resultsBox.hidden = false;
            return;
        }

        matches
            .slice(0, 8)
            .forEach(function (link) {
                const resultLink =
                    document.createElement("a");

                resultLink.className =
                    "dashboard-search-result";

                resultLink.href = link.href;

                const sidebarIcon =
                    link.querySelector("i");

                if (sidebarIcon) {
                    const resultIcon =
                        document.createElement(
                            "i"
                        );

                    resultIcon.className =
                        sidebarIcon.className;

                    resultLink.appendChild(
                        resultIcon
                    );
                }

                const resultText =
                    document.createElement(
                        "span"
                    );

                resultText.textContent = (
                    link.textContent || ""
                ).trim();

                resultLink.appendChild(
                    resultText
                );

                resultsBox.appendChild(
                    resultLink
                );
            });

        resultsBox.hidden = false;
    }

    dashboardSearchInputs.forEach(
        function (input) {
            input.setAttribute(
                "autocomplete",
                "off"
            );

            input.addEventListener(
                "input",
                function () {
                    showSearchResults(input);
                }
            );

            input.addEventListener(
                "focus",
                function () {
                    if (input.value.trim()) {
                        showSearchResults(input);
                    }
                }
            );

            input.addEventListener(
                "keydown",
                function (event) {
                    const resultsBox =
                        createSearchResults(
                            input
                        );

                    if (!resultsBox) {
                        return;
                    }

                    const resultLinks =
                        Array.from(
                            resultsBox
                                .querySelectorAll(
                                    ".dashboard-search-result"
                                )
                        );

                    if (
                        event.key === "Enter" &&
                        resultLinks.length
                    ) {
                        event.preventDefault();

                        window.location.href =
                            resultLinks[0].href;
                    }

                    if (event.key === "Escape") {
                        input.value = "";
                        closeSearchResults();
                        input.blur();
                    }
                }
            );
        }
    );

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
                closeSearchResults();
            }
        }
    );
});