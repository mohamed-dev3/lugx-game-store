// Page interactions for chat, shop search, and cart controls.
document.addEventListener("DOMContentLoaded", () => {
    initializeChatWidget();
    initializeShopSearch();
    initializeCart();
    initializeCarousels();

    function initializeChatWidget() {
        const form = document.querySelector(".chat-form");
        const history = document.querySelector(".chat-history");
        const input = document.querySelector("#chat-message");
        const sendButton = form?.querySelector("button");

        if (!form || !history || !input || !sendButton) return;

        function appendMessage(message, role) {
            const bubble = document.createElement("p");
            bubble.classList.add("chat-message", `chat-message-${role}`);
            bubble.textContent = message;
            history.append(bubble);
            history.scrollTop = history.scrollHeight;
        }

        async function sendMessage(event) {
            event.preventDefault();

            const message = input.value.trim();
            if (!message || sendButton.disabled) return;

            appendMessage(message, "user");
            input.value = "";
            input.disabled = true;
            sendButton.disabled = true;

            try {
                const response = await fetch("/api/chat", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ message }),
                });

                if (!response.ok) {
                    throw new Error(`Chat request failed with status ${response.status}`);
                }

                const data = await response.json();
                const reply = typeof data.reply === "string" && data.reply.trim()
                    ? data.reply
                    : "I couldn't prepare a reply just now.";
                appendMessage(reply, "assistant");
            } catch {
                appendMessage("Sorry, the chat service is unavailable right now.", "assistant");
            } finally {
                input.disabled = false;
                sendButton.disabled = false;
                input.focus();
            }
        }

        form.addEventListener("submit", sendMessage);
        sendButton.addEventListener("click", sendMessage);
    }

    function initializeShopSearch() {
        const form = document.querySelector(".hero-content-shop .hero-search");
        const searchInput = form?.querySelector("input");
        const cards = Array.from(document.querySelectorAll(".container-shop .shop-card"));

        if (!form || !searchInput || cards.length === 0) return;

        const queryFromUrl = new URLSearchParams(window.location.search).get("q") || "";
        searchInput.value = queryFromUrl;

        function filterCards() {
            const query = searchInput.value.trim().toLocaleLowerCase();

            cards.forEach((card) => {
                const searchableText = card.textContent.toLocaleLowerCase();
                card.hidden = !searchableText.includes(query);
            });
        }

        searchInput.addEventListener("input", filterCards);
        form.addEventListener("submit", filterCards);
        filterCards();
    }

    function initializeCarousels() {
        document.querySelectorAll(".carousel-arrow").forEach((button) => {
            button.addEventListener("click", () => {
                const target = document.getElementById(button.dataset.carouselTarget);
                if (!target) return;

                const direction = Number(button.dataset.direction) || 1;
                const firstCard = target.querySelector(":scope > .trending-card, :scope > .most-played-card");
                const styles = window.getComputedStyle(target);
                const gap = Number.parseFloat(styles.columnGap || styles.gap) || 0;
                const distance = firstCard
                    ? firstCard.getBoundingClientRect().width + gap
                    : Math.max(target.clientWidth * 0.8, 240);
                target.scrollBy({ left: direction * distance, behavior: "smooth" });
            });
        });
    }

    function initializeCart() {
        const cartLayout = document.querySelector(".cart-layout");
        if (!cartLayout) return;

        const tableScroll = cartLayout.querySelector(".cart-table-scroll");
        const tableBody = cartLayout.querySelector(".cart-table tbody");
        const itemsPanel = cartLayout.querySelector(".cart-items-panel");
        const continueLink = cartLayout.querySelector(".continue-shopping");
        const subtotalOutput = cartLayout.querySelector(".summary-line strong");
        const totalOutput = cartLayout.querySelector(".summary-total strong");

        if (!tableBody || !itemsPanel || !subtotalOutput || !totalOutput) return;

        const money = new Intl.NumberFormat("en-US", {
            style: "currency",
            currency: "USD",
        });

        const emptyMessage = document.createElement("p");
        emptyMessage.className = "cart-empty-message";
        emptyMessage.textContent = "Your cart is empty. Browse the shop to find your next game.";
        emptyMessage.setAttribute("role", "status");
        if (continueLink) itemsPanel.insertBefore(emptyMessage, continueLink);

        function normalizeQuantity(input) {
            const min = Number(input.min) || 1;
            const max = Number(input.max) || Number.POSITIVE_INFINITY;
            const parsed = Number.parseInt(input.value, 10);
            const quantity = Number.isFinite(parsed) ? parsed : min;
            input.value = String(Math.min(max, Math.max(min, quantity)));
            return Number(input.value);
        }

        function updateCart(normalizeInputs = true) {
            const rows = Array.from(tableBody.querySelectorAll(".cart-item"));
            let subtotal = 0;

            rows.forEach((row) => {
                const priceCell = row.querySelector('[data-label="Price"]');
                const itemTotal = row.querySelector('[data-label="Total"]');
                const quantityInput = row.querySelector('.quantity-control input[type="number"]');
                if (!priceCell || !itemTotal || !quantityInput) return;

                const unitPrice = Number.parseFloat(priceCell.textContent.replace(/[^\d.]/g, "")) || 0;
                const enteredQuantity = Number.parseInt(quantityInput.value, 10);
                const minimum = Number(quantityInput.min) || 1;
                const quantity = normalizeInputs
                    ? normalizeQuantity(quantityInput)
                    : Math.max(minimum, Number.isFinite(enteredQuantity) ? enteredQuantity : minimum);
                const lineTotal = unitPrice * quantity;
                itemTotal.textContent = money.format(lineTotal);
                subtotal += lineTotal;
            });

            subtotalOutput.textContent = money.format(subtotal);
            totalOutput.textContent = money.format(subtotal);

            const isEmpty = rows.length === 0;
            if (tableScroll) tableScroll.hidden = isEmpty;
            emptyMessage.hidden = !isEmpty;
        }

        tableBody.querySelectorAll(".cart-item").forEach((row) => {
            const quantityInput = row.querySelector('.quantity-control input[type="number"]');
            const buttons = row.querySelectorAll(".quantity-control button");
            const removeButton = row.querySelector(".remove-item");

            buttons.forEach((button) => {
                button.addEventListener("click", () => {
                    if (!quantityInput) return;
                    const change = button.getAttribute("aria-label")?.startsWith("Increase") ? 1 : -1;
                    quantityInput.value = String(normalizeQuantity(quantityInput) + change);
                    normalizeQuantity(quantityInput);
                    updateCart();
                });
            });

            quantityInput?.addEventListener("input", () => updateCart(false));
            quantityInput?.addEventListener("change", () => updateCart());
            removeButton?.addEventListener("click", () => {
                row.remove();
                updateCart();
            });
        });

        updateCart();
    }
});
