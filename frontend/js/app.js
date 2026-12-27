const API = "/api";

let token = "";
let confirmationId = "";

const $ = (id) => document.getElementById(id);

async function request(path, options = {}) {
    const response = await fetch(API + path, {
        ...options,
        headers: {
            "Content-Type": "application/json",
            ...(token ? { Authorization: `Bearer ${token}` } : {}),
            ...(options.headers || {})
        }
    });

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
        throw new Error(data.detail
            ? JSON.stringify(data.detail)
            : "Request failed: " + response.status);
    }

    return data;
}

function showStatus(message) {
    $("status").textContent = message;
}

async function startOrdering() {
    try {
        showStatus("Setting up your food preferences...");

        const result = await request("/eval/token", {
            method: "POST",
            body: JSON.stringify({
                diet: $("diet").value,
                allergens: $("allergens").value
                    .split(",")
                    .map(x => x.trim().toLowerCase())
                    .filter(Boolean),
                city: $("city").value.trim(),
                budget: Number($("budget").value)
            })
        });

        token = result.token;

        showStatus("Preferences saved! Finding restaurants...");
        await loadRestaurants();
    } catch (error) {
        showStatus(error.message);
    }
}

async function loadRestaurants() {
    try {
        const city = encodeURIComponent($("city").value.trim());
        const restaurants = await request(
            `/commerce/restaurants?city=${city}`
        );

        const container = $("restaurants");
        container.innerHTML = "";

        if (!restaurants.length) {
            container.textContent = "No restaurants found.";
            return;
        }

        restaurants.forEach(restaurant => {
            const card = document.createElement("div");
            card.className = "restaurant";

            const title = document.createElement("h3");
            title.textContent = restaurant.name;

            const details = document.createElement("p");
            details.textContent =
                `${restaurant.cuisine} · ⭐ ${restaurant.rating} · ${restaurant.is_open ? "Open" : "Closed"}`;

            const button = document.createElement("button");
            button.textContent = "View Menu";
            button.disabled = !restaurant.is_open;
            button.onclick = () => loadMenu(restaurant.id);

            card.append(title, details, button);
            container.appendChild(card);
        });

        showStatus(`${restaurants.length} restaurants found.`);
    } catch (error) {
        showStatus(error.message);
    }
}

async function loadMenu(restaurantId) {
    try {
        const dishes = await request(
            `/commerce/restaurants/${encodeURIComponent(restaurantId)}/menu`
        );

        const container = $("menu");
        container.innerHTML = "";

        dishes.forEach(dish => {
            const card = document.createElement("div");
            card.className = "dish";

            const title = document.createElement("h3");
            title.textContent = dish.name;

            const details = document.createElement("p");
            details.textContent =
                `${dish.veg_type} · ${dish.jain_friendly ? "Jain friendly" : "Not Jain friendly"} · ⭐ ${dish.rating}`;

            const price = document.createElement("p");
            price.className = "price";
            price.textContent = `₹${dish.price}`;

            const button = document.createElement("button");
            button.textContent = "Add to Cart";
            button.onclick = () => addToCart(dish.id);

            card.append(title, details, price, button);
            container.appendChild(card);
        });
    } catch (error) {
        showStatus(error.message);
    }
}

async function addToCart(dishId) {
    try {
        await request("/cart/items", {
            method: "POST",
            body: JSON.stringify({
                dish_id: dishId,
                quantity: 1
            })
        });

        showStatus("Dish added to your cart!");
        await loadCart();
    } catch (error) {
        showStatus(error.message);
    }
}

async function loadCart() {
    try {
        const cart = await request("/cart");
        const container = $("cart");
        container.innerHTML = "";

        if (!cart.items.length) {
            container.textContent = "Your cart is empty.";
        }

        cart.items.forEach(item => {
            const row = document.createElement("div");
            row.className = "cart-item";

            const name = document.createElement("strong");
            name.textContent = item.dish_name;

            const details = document.createElement("p");
            details.textContent =
                `${item.quantity} × ₹${item.unit_price} = ₹${item.total_price}`;

            const remove = document.createElement("button");
            remove.textContent = "Remove";
            remove.onclick = () => removeItem(item.dish_id);

            row.append(name, details, remove);
            container.appendChild(row);
        });

        const total = document.createElement("h3");
        total.textContent = `Subtotal: ₹${cart.subtotal}`;
        container.appendChild(total);
    } catch (error) {
        showStatus(error.message);
    }
}

async function removeItem(dishId) {
    try {
        await request(`/cart/items/${encodeURIComponent(dishId)}`, {
            method: "DELETE"
        });

        await loadCart();
        showStatus("Item removed.");
    } catch (error) {
        showStatus(error.message);
    }
}

async function previewOrder() {
    try {
        const preview = await request("/orders/preview", {
            method: "POST"
        });

        confirmationId =
            preview.confirmation_id ||
            preview.confirmation?.id;

        const container = $("order-preview");
        container.innerHTML = "";

        const details = document.createElement("pre");
        details.textContent = JSON.stringify(preview, null, 2);
        container.appendChild(details);

        if (!confirmationId) {
            showStatus("Preview received. Check the response for its confirmation ID.");
            return;
        }

        const confirm = document.createElement("button");
        confirm.textContent = "Confirm and Place Order";
        confirm.onclick = placeOrder;
        container.appendChild(confirm);

        showStatus("Review your order before confirming.");
    } catch (error) {
        showStatus(error.message);
    }
}

async function placeOrder() {
    if (!confirmationId) {
        showStatus("Please preview your order first.");
        return;
    }

    if (!window.confirm("Are you sure you want to place this order?")) {
        return;
    }

    try {
        const result = await request(
            `/orders/place?confirmation_id=${encodeURIComponent(confirmationId)}`,
            { method: "POST" }
        );

        confirmationId = "";

        $("order-preview").textContent =
            "Order placed successfully!\n" +
            JSON.stringify(result, null, 2);

        showStatus("Your order has been placed!");
        await loadCart();
    } catch (error) {
        showStatus(error.message);
    }
}