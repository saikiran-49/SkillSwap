/* =====================================
   SKILLSWAP - SHARED JAVASCRIPT
===================================== */

document.addEventListener("DOMContentLoaded", () => {

    // Update footer year on every page.
    document.querySelectorAll(".current-year").forEach((element) => {
        element.textContent = new Date().getFullYear();
    });


    // Mobile navigation: close menu after selecting a page.
    const navigationLinks = document.querySelectorAll(".navbar-nav .nav-link");
    const navbarCollapse = document.getElementById("mainNavbar");

    navigationLinks.forEach((link) => {
        link.addEventListener("click", () => {
            if (
                navbarCollapse &&
                navbarCollapse.classList.contains("show") &&
                window.bootstrap
            ) {
                bootstrap.Collapse.getOrCreateInstance(navbarCollapse).hide();
            }
        });
    });


    // Skill search and category filtering.
    const skillSearch = document.getElementById("skillSearch");
    const filterButtons = document.querySelectorAll(".filter-btn");
    const skillItems = document.querySelectorAll(".skill-item");
    const noResults = document.getElementById("noResults");
    const clearFiltersButton = document.getElementById("clearFilters");

    let selectedCategory = "all";

    function filterSkills() {
        if (!skillSearch || skillItems.length === 0) {
            return;
        }

        const searchText = skillSearch.value.trim().toLowerCase();
        let visibleCount = 0;

        skillItems.forEach((item) => {
            const category = item.dataset.category;
            const searchableText = item.textContent.toLowerCase();

            const matchesCategory =
                selectedCategory === "all" ||
                category === selectedCategory;

            const matchesSearch = searchableText.includes(searchText);
            const shouldShow = matchesCategory && matchesSearch;

            item.hidden = !shouldShow;

            if (shouldShow) {
                visibleCount++;
            }
        });

        if (noResults) {
            noResults.hidden = visibleCount !== 0;
        }
    }

    if (skillSearch) {
        skillSearch.addEventListener("input", filterSkills);
    }

    filterButtons.forEach((button) => {
        button.addEventListener("click", () => {
            selectedCategory = button.dataset.category;

            filterButtons.forEach((filterButton) => {
                filterButton.classList.remove("active");
            });

            button.classList.add("active");
            filterSkills();
        });
    });

    if (clearFiltersButton) {
        clearFiltersButton.addEventListener("click", () => {
            skillSearch.value = "";
            selectedCategory = "all";

            filterButtons.forEach((button) => {
                button.classList.toggle(
                    "active",
                    button.dataset.category === "all"
                );
            });

            filterSkills();
        });
    }


    // Skill exchange form.
    const swapForm = document.getElementById("swapForm");
    const formMessage = document.getElementById("formMessage");

    if (swapForm && formMessage) {
        swapForm.addEventListener("submit", (event) => {
            event.preventDefault();

            if (!swapForm.reportValidity()) {
                return;
            }

            const studentName = document.getElementById("studentName").value.trim();
            const teachSkill = document.getElementById("teachSkill").value.trim();
            const learnSkill = document.getElementById("learnSkill").value.trim();

            if (
                studentName.length < 2 ||
                teachSkill.length < 2 ||
                learnSkill.length < 2
            ) {
                formMessage.textContent =
                    "Please enter valid information in all fields.";

                formMessage.className = "form-message error";
                formMessage.hidden = false;
                return;
            }

            formMessage.textContent =
                `Thank you, ${studentName}! Your details have been validated. You can teach ${teachSkill} and want to learn ${learnSkill}. This demonstration does not store or send your information.`;

            formMessage.className = "form-message success";
            formMessage.hidden = false;

            swapForm.reset();
        });
    }


    // FAQ: keep only one question open at a time.
    const faqItems = document.querySelectorAll(".faq-item");

    faqItems.forEach((item) => {
        item.addEventListener("toggle", () => {
            if (item.open) {
                faqItems.forEach((otherItem) => {
                    if (otherItem !== item) {
                        otherItem.open = false;
                    }
                });
            }
        });
    });


    console.log("SkillSwap website initialized successfully.");

});