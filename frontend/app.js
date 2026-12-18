const state = {
  category: "All",
  search: "",
  products: [],
  cart: new Map(), // product_id -> { product, qty }
};

const productGrid = document.getElementById("productGrid");
const cartCountEl = document.getElementById("cartCount");
const cartItemsEl = document.getElementById("cartItems");
const cartTotalEl = document.getElementById("cartTotal");
const cartDrawer = document.getElementById("cartDrawer");
const ordersDrawer = document.getElementById("ordersDrawer");
const ordersListEl = document.getElementById("ordersList");
const orderFeedbackEl = document.getElementById("orderFeedback");

async function fetchProducts() {
  const params = new URLSearchParams();
  if (state.category !== "All") params.set("category", state.category);
  if (state.search.trim()) params.set("q", state.search.trim());

  const res = await fetch(`/api/products?${params.toString()}`);
  state.products = await res.json();
  renderProducts();
}

function renderProducts() {
  if (!state.products.length) {
    productGrid.innerHTML = `<p>No items match your current filter.</p>`;
    return;
  }

  productGrid.innerHTML = state.products
    .map(
      (p) => `
      <article class="product-card">
        <div>
          <div class="product-cat">${escapeHtml(p.category)}</div>
          <h3 class="product-name">${escapeHtml(p.name)}</h3>
          <p class="product-desc">${escapeHtml(p.description)}</p>
        </div>
        <div class="product-footer">
          <div>
            <div class="product-price">₹${Number(p.price).toFixed(2)}</div>
            <div class="product-stock">${p.stock} ${escapeHtml(p.unit)} left</div>
          </div>
          <button
            class="add-btn"
            ${p.stock <= 0 ? "disabled" : ""}
            onclick="addToCart(${p.id})"
          >
            ${p.stock <= 0 ? "Sold Out" : "Add"}
          </button>
        </div>
      </article>
    `
    )
    .join("");
}

window.addToCart = function addToCart(productId) {
  const product = state.products.find((p) => p.id === productId);
  if (!product || product.stock <= 0) return;

  const existing = state.cart.get(productId);
  const nextQty = (existing?.qty || 0) + 1;
  if (nextQty > product.stock) return;

  state.cart.set(productId, { product, qty: nextQty });
  renderCart();
};

window.updateQty = function updateQty(productId, delta) {
  const entry = state.cart.get(productId);
  if (!entry) return;
  const nextQty = entry.qty + delta;
  if (nextQty <= 0) {
    state.cart.delete(productId);
  } else if (nextQty <= entry.product.stock) {
    entry.qty = nextQty;
  }
  renderCart();
};

function renderCart() {
  let totalCount = 0;
  let totalAmount = 0;
  const rows = [];

  for (const { product, qty } of state.cart.values()) {
    totalCount += qty;
    totalAmount += product.price * qty;
    rows.push(`
      <div class="cart-row">
        <div>
          <strong>${escapeHtml(product.name)}</strong>
          <div class="product-stock">₹${product.price.toFixed(2)} each</div>
        </div>
        <div>
          <button class="icon-btn" onclick="updateQty(${product.id}, -1)">−</button>
          <span>${qty}</span>
          <button class="icon-btn" onclick="updateQty(${product.id}, 1)">+</button>
        </div>
      </div>
    `);
  }

  cartCountEl.textContent = String(totalCount);
  cartTotalEl.textContent = `₹${totalAmount.toFixed(2)}`;
  cartItemsEl.innerHTML = rows.length ? rows.join("") : "<p>Your basket is empty.</p>";
}

document.getElementById("categoryFilters").addEventListener("click", (e) => {
  const btn = e.target.closest(".filter-btn");
  if (!btn) return;
  document.querySelectorAll(".filter-btn").forEach((b) => b.classList.remove("active"));
  btn.classList.add("active");
  state.category = btn.dataset.category;
  fetchProducts();
});

let searchTimer;
document.getElementById("searchInput").addEventListener("input", (e) => {
  clearTimeout(searchTimer);
  state.search = e.target.value;
  searchTimer = setTimeout(fetchProducts, 200);
});

document.getElementById("openCartBtn").addEventListener("click", () => {
  orderFeedbackEl.textContent = "";
  cartDrawer.classList.remove("hidden");
});
document.getElementById("closeCartBtn").addEventListener("click", () => cartDrawer.classList.add("hidden"));

document.getElementById("openOrdersBtn").addEventListener("click", async () => {
  ordersDrawer.classList.remove("hidden");
  const res = await fetch("/api/orders");
  const orders = await res.json();
  ordersListEl.innerHTML = orders.length
    ? orders
        .map(
          (o) => `
          <div class="order-card">
            <strong>Order #${o.id} • ${escapeHtml(o.student_name)} (Room ${escapeHtml(o.room_number)})</strong>
            <div class="product-stock">${o.items.map((i) => `${i.quantity}× ${escapeHtml(i.product_name)}`).join(", ")}</div>
            <div><strong>₹${Number(o.total_amount).toFixed(2)}</strong> • ${escapeHtml(o.payment_method)} • ${escapeHtml(o.status)}</div>
          </div>
        `
        )
        .join("")
    : "<p>No orders placed yet.</p>";
});
document.getElementById("closeOrdersBtn").addEventListener("click", () => ordersDrawer.classList.add("hidden"));

document.getElementById("checkoutForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  if (!state.cart.size) {
    orderFeedbackEl.textContent = "Add at least one item before placing an order.";
    return;
  }

  const payload = {
    student_name: document.getElementById("studentName").value.trim(),
    room_number: document.getElementById("roomNumber").value.trim(),
    phone: document.getElementById("phoneNumber").value.trim(),
    payment_method: document.getElementById("paymentMethod").value,
    items: Array.from(state.cart.values()).map(({ product, qty }) => ({
      product_id: product.id,
      quantity: qty,
    })),
  };

  const res = await fetch("/api/orders", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  const data = await res.json();
  if (!res.ok) {
    orderFeedbackEl.textContent = data.detail || "Order could not be placed.";
    return;
  }

  state.cart.clear();
  renderCart();
  e.target.reset();
  orderFeedbackEl.textContent = `Order #${data.id} confirmed! Total: ₹${Number(data.total_amount).toFixed(2)}.`;
  fetchProducts();
});

function escapeHtml(str) {
  return String(str)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

fetchProducts();
renderCart();