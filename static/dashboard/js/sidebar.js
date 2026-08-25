// ============================================================
// AI LMS Responsive Sidebar
// Developed by: Faisal Majeed
//
// Purpose:
// Handles mobile sidebar opening, closing, overlay,
// outside click and keyboard accessibility.
// ============================================================

document.addEventListener("DOMContentLoaded", function () {

    // Select required dashboard elements.
    const sidebar =
        document.querySelector(".dashboard-sidebar");

    const sidebarToggle =
        document.getElementById("sidebarToggle");

    // Stop safely if sidebar or toggle button is missing.
    if (!sidebar || !sidebarToggle) {
        return;
    }


    // ========================================================
    // Create Sidebar Overlay
    // ========================================================

    let sidebarOverlay =
        document.querySelector(".sidebar-overlay");

    // Create overlay only if it does not already exist.
    if (!sidebarOverlay) {

        sidebarOverlay =
            document.createElement("div");

        sidebarOverlay.className =
            "sidebar-overlay";

        document.body.appendChild(
            sidebarOverlay
        );

    }


    // ========================================================
    // Open Sidebar
    // ========================================================

    function openSidebar() {

        sidebar.classList.add(
            "sidebar-open"
        );

        sidebarOverlay.classList.add(
            "show"
        );

        document.body.classList.add(
            "sidebar-lock-scroll"
        );

        sidebarToggle.setAttribute(
            "aria-expanded",
            "true"
        );

    }


    // ========================================================
    // Close Sidebar
    // ========================================================

    function closeSidebar() {

        sidebar.classList.remove(
            "sidebar-open"
        );

        sidebarOverlay.classList.remove(
            "show"
        );

        document.body.classList.remove(
            "sidebar-lock-scroll"
        );

        sidebarToggle.setAttribute(
            "aria-expanded",
            "false"
        );

    }


    // ========================================================
    // Toggle Sidebar
    // ========================================================

    sidebarToggle.addEventListener(
        "click",
        function () {

            const isOpen =
                sidebar.classList.contains(
                    "sidebar-open"
                );

            if (isOpen) {
                closeSidebar();
            } else {
                openSidebar();
            }

        }
    );


    // Close sidebar when overlay is clicked.
    sidebarOverlay.addEventListener(
        "click",
        closeSidebar
    );


    // Close sidebar after selecting a navigation link on mobile.
    const sidebarLinks =
        sidebar.querySelectorAll(
            ".sidebar-link"
        );

    sidebarLinks.forEach(function (link) {

        link.addEventListener(
            "click",
            function () {

                if (window.innerWidth <= 850) {
                    closeSidebar();
                }

            }
        );

    });


    // Close sidebar by pressing Escape key.
    document.addEventListener(
        "keydown",
        function (event) {

            if (
                event.key === "Escape" &&
                sidebar.classList.contains(
                    "sidebar-open"
                )
            ) {
                closeSidebar();
            }

        }
    );


    // Reset mobile sidebar state when returning to desktop.
    window.addEventListener(
        "resize",
        function () {

            if (window.innerWidth > 850) {
                closeSidebar();
            }

        }
    );

});