"use strict";

document.addEventListener("DOMContentLoaded", function () {
    const searchInput =
        document.getElementById("dashboardSearchInput");

    const searchResults =
        document.getElementById("dashboardSearchResults");

    const searchClear =
        document.getElementById("dashboardSearchClear");

    if (!searchInput || !searchResults) {
        console.error(
            "Dashboard search elements nahi mile."
        );
        return;
    }

    const searchLinks = Array.from(
        searchResults.querySelectorAll(
            "[data-dashboard-search-item]"
        )
    );

    let visibleLinks = [];

    function normalizeText(value) {
        return String(value || "")
            .toLowerCase()
            .replace(/\s+/g, " ")
            .trim();
    }

    function closeSearch() {
        searchResults.hidden = true;
        searchResults.classList.remove("show");
        visibleLinks = [];
    }

    function openSearch() {
        searchResults.hidden = false;
        searchResults.classList.add("show");
    }

    function updateSearch() {
        const query = normalizeText(
            searchInput.value
        );

        visibleLinks = [];

        if (!query) {
            searchLinks.forEach(function (link) {
                link.hidden = false;
            });

            closeSearch();

            if (searchClear) {
                searchClear.hidden = true;
            }

            return;
        }

        if (searchClear) {
            searchClear.hidden = false;
        }

        searchLinks.forEach(function (link) {
            const title = normalizeText(
                link.dataset.searchTitle
            );

            const keywords = normalizeText(
                link.dataset.searchKeywords
            );

            const matches =
                title.includes(query) ||
                keywords.includes(query);

            link.hidden = !matches;

            if (matches) {
                visibleLinks.push(link);
            }
        });

        const emptyMessage =
            searchResults.querySelector(
                ".dashboard-search-empty"
            );

        if (emptyMessage) {
            emptyMessage.hidden =
                visibleLinks.length !== 0;
        }

        openSearch();
    }

    searchInput.addEventListener(
        "input",
        updateSearch
    );

    searchInput.addEventListener(
        "focus",
        function () {
            if (searchInput.value.trim()) {
                updateSearch();
            }
        }
    );

    searchInput.addEventListener(
        "keydown",
        function (event) {
            if (event.key === "Escape") {
                searchInput.value = "";
                closeSearch();

                if (searchClear) {
                    searchClear.hidden = true;
                }

                return;
            }

            if (
                event.key === "Enter" &&
                visibleLinks.length
            ) {
                event.preventDefault();

                window.location.href =
                    visibleLinks[0].href;
            }
        }
    );

    searchClear?.addEventListener(
        "click",
        function () {
            searchInput.value = "";
            searchInput.focus();
            closeSearch();
            searchClear.hidden = true;
        }
    );

    document.addEventListener(
        "click",
        function (event) {
            const searchContainer =
                event.target.closest(
                    ".dashboard-global-search"
                );

            if (!searchContainer) {
                closeSearch();
            }
        }
    );

    console.log(
        "AI LMS dashboard search loaded:",
        searchLinks.length,
        "items"
    );
});