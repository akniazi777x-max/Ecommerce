/**
 * Shopping Cart & Checkout page controllers.
 */
document.addEventListener('DOMContentLoaded', () => {
  if (document.getElementById('cart-page-root')) {
    renderSiteChrome('');
    renderCartPage();
  }
  if (document.getElementById('checkout-page-root')) {
    renderSiteChrome('');
    initCheckoutPage();
  }
});

async function renderCartPage() {
  const itemsWrap = document.getElementById('cart-items-container');
  const summaryWrap = document.getElementById('cart-summary-container');
  const items = window.NovaCart.getItems();

  if (!items.length) {
    itemsWrap.innerHTML = `
      <div class="surface-panel p-5 text-center">
        <i class="fa-solid fa-bag-shopping fs-1 text-muted mb-3"></i>
        <h4>Your shopping cart is empty</h4>
        <p class="text-muted mb-4">Explore our curated laptops, audio gear, and workspace accessories.</p>
        <a href="/shop.html" class="btn btn-primary btn-lg rounded-3 px-4">Browse Products</a>
      </div>
    `;
    summaryWrap.innerHTML = `
      <div class="surface-panel p-4">
        <h5 class="fw-bold mb-3">Order Summary</h5>
        <p class="text-muted small mb-0">Add items to calculate automatic discounts, shipping, and total.</p>
      </div>
    `;
    return;
  }

  itemsWrap.innerHTML = items
    .map(
      (item) => `
      <div class="surface-panel p-3 mb-3 d-flex flex-wrap align-items-center gap-3">
        <a href="/product.html?id=${encodeURIComponent(item.product_id)}">
          <img src="${resolveImageUrl(item.image_url)}" alt="${escapeHtml(item.name)}" style="width:84px;height:84px;object-fit:cover;border-radius:12px;background:#f3f4f6;" />
        </a>
        <div class="flex-grow-1 min-w-0">
          <div class="small text-muted">${escapeHtml(item.category || '')} &middot; SKU: ${escapeHtml(item.product_id)}</div>
          <a href="/product.html?id=${encodeURIComponent(item.product_id)}" class="fw-bold text-dark text-decoration-none fs-6">${escapeHtml(item.name)}</a>
          <div class="text-primary fw-semibold mt-1">${formatMoney(item.price)} each</div>
        </div>
        <div class="d-flex align-items-center gap-2">
          <div class="input-group input-group-sm" style="width:116px;">
            <button class="btn btn-outline-secondary" type="button" onclick="cartQtyStep('${escapeHtml(item.product_id)}', ${item.quantity - 1})">-</button>
            <input type="number" class="form-control text-center fw-bold" value="${item.quantity}" min="1" onchange="cartQtySet('${escapeHtml(item.product_id)}', this.value)" />
            <button class="btn btn-outline-secondary" type="button" onclick="cartQtyStep('${escapeHtml(item.product_id)}', ${item.quantity + 1})">+</button>
          </div>
          <div class="fw-bold text-end" style="min-width:92px;">${formatMoney(item.price * item.quantity)}</div>
          <button class="btn btn-sm btn-outline-danger" title="Remove item" onclick="cartRemove('${escapeHtml(item.product_id)}')">
            <i class="fa-regular fa-trash-can"></i>
          </button>
        </div>
      </div>
    `
    )
    .join('');

  try {
    const summary = await window.NovaCart.fetchPreview();
    const freeShippingHint =
      summary.shipping === 0
        ? `<div class="alert alert-success py-2 px-3 small mb-3"><i class="fa-solid fa-truck-fast me-1"></i> You unlocked <strong>Free Shipping</strong>!</div>`
        : `<div class="alert alert-info py-2 px-3 small mb-3"><i class="fa-solid fa-truck me-1"></i> Add <strong>${formatMoney(summary.amount_to_free_shipping)}</strong> more for Free Shipping ($500+).</div>`;

    summaryWrap.innerHTML = `
      <div class="surface-panel p-4">
        <h5 class="fw-bold mb-3">Order Summary</h5>
        ${freeShippingHint}
        ${!summary.valid ? `<div class="alert alert-warning small py-2">${escapeHtml(summary.message)}</div>` : ''}
        <div class="d-flex justify-content-between mb-2">
          <span class="text-muted">Subtotal</span>
          <span class="fw-semibold">${formatMoney(summary.subtotal)}</span>
        </div>
        <div class="d-flex justify-content-between mb-2 text-success">
          <span>Discount ${summary.discount_rate ? `(${summary.discount_rate}%)` : ''}</span>
          <span class="fw-semibold">-${formatMoney(summary.discount)}</span>
        </div>
        <div class="d-flex justify-content-between mb-3">
          <span class="text-muted">Shipping</span>
          <span class="fw-semibold">${summary.shipping === 0 ? '<span class="text-success">FREE</span>' : formatMoney(summary.shipping)}</span>
        </div>
        <hr />
        <div class="d-flex justify-content-between align-items-baseline mb-4">
          <span class="fw-bold fs-5">Total</span>
          <span class="fw-bold fs-4 text-primary">${formatMoney(summary.total)}</span>
        </div>
        <div class="d-grid gap-2">
          <a href="/checkout.html" class="btn btn-primary btn-lg rounded-3 fw-semibold ${!summary.valid ? 'disabled' : ''}">
            Proceed to Checkout <i class="fa-solid fa-arrow-right ms-1"></i>
          </a>
          <button class="btn btn-outline-secondary rounded-3" onclick="cartClearAll()">Clear Cart</button>
        </div>
      </div>
    `;
  } catch (err) {
    summaryWrap.innerHTML = `<div class="alert alert-danger">${escapeHtml(err.message)}</div>`;
  }
}

window.cartQtyStep = (sku, qty) => {
  window.NovaCart.updateQuantity(sku, qty);
  renderCartPage();
};

window.cartQtySet = (sku, qty) => {
  window.NovaCart.updateQuantity(sku, qty);
  renderCartPage();
};

window.cartRemove = (sku) => {
  window.NovaCart.removeItem(sku);
  renderCartPage();
};

window.cartClearAll = () => {
  window.NovaCart.clear();
  renderCartPage();
};

async function initCheckoutPage() {
  const items = window.NovaCart.getItems();
  const root = document.getElementById('checkout-page-root');

  if (!items.length) {
    root.innerHTML = `
      <div class="surface-panel p-5 text-center my-4">
        <i class="fa-solid fa-cart-shopping fs-1 text-muted mb-3"></i>
        <h4>Your cart is empty</h4>
        <p class="text-muted mb-4">Add products before proceeding to checkout.</p>
        <a href="/shop.html" class="btn btn-primary rounded-3 px-4">Go to Shop</a>
      </div>
    `;
    return;
  }

  // Prefill user profile & default address if logged in
  const user = getStoredUser();
  if (user && getToken()) {
    try {
      const profile = await apiRequest('/auth/me');
      document.getElementById('chk-name').value = profile.user.name || '';
      document.getElementById('chk-email').value = profile.user.email || '';
      document.getElementById('chk-phone').value = profile.user.phone || '';
      if (profile.addresses && profile.addresses.length) {
        const def = profile.addresses[0];
        document.getElementById('chk-street').value = def.street_address || '';
        document.getElementById('chk-city').value = def.city || '';
        document.getElementById('chk-state').value = def.state || '';
        document.getElementById('chk-zip').value = def.postal_code || '';
        document.getElementById('chk-country').value = def.country || 'United States';
        if (!document.getElementById('chk-phone').value) {
          document.getElementById('chk-phone').value = def.phone || '';
        }
      }
    } catch {
      // Non-fatal if token expired
    }
  }

  // Render checkout summary from backend
  const summaryBox = document.getElementById('checkout-summary-box');
  try {
    const summary = await window.NovaCart.fetchPreview();
    const itemRows = items
      .map(
        (i) => `
        <div class="d-flex justify-content-between align-items-center mb-2 small">
          <span>${escapeHtml(i.name)} <span class="text-muted">x ${i.quantity}</span></span>
          <span class="fw-semibold">${formatMoney(i.price * i.quantity)}</span>
        </div>
      `
      )
      .join('');

    summaryBox.innerHTML = `
      <h5 class="fw-bold mb-3">Order Summary</h5>
      <div class="mb-3">${itemRows}</div>
      <hr />
      <div class="d-flex justify-content-between mb-2 small">
        <span class="text-muted">Subtotal</span>
        <span class="fw-semibold">${formatMoney(summary.subtotal)}</span>
      </div>
      <div class="d-flex justify-content-between mb-2 small text-success">
        <span>Discount ${summary.discount_rate ? `(${summary.discount_rate}%)` : ''}</span>
        <span class="fw-semibold">-${formatMoney(summary.discount)}</span>
      </div>
      <div class="d-flex justify-content-between mb-3 small">
        <span class="text-muted">Shipping</span>
        <span class="fw-semibold">${summary.shipping === 0 ? 'FREE' : formatMoney(summary.shipping)}</span>
      </div>
      <hr />
      <div class="d-flex justify-content-between align-items-baseline mb-3">
        <span class="fw-bold fs-5">Final Total</span>
        <span class="fw-bold fs-4 text-primary">${formatMoney(summary.total)}</span>
      </div>
      <div class="small text-muted">
        <i class="fa-solid fa-shield-check text-success me-1"></i>
        Validated server-side via Python order engine.
      </div>
    `;
  } catch (err) {
    summaryBox.innerHTML = `<div class="alert alert-danger">${escapeHtml(err.message)}</div>`;
  }

  // Payment method switcher
  const cardOptions = document.getElementById('test-card-options');
  document.querySelectorAll('input[name="payment_method"]').forEach((radio) => {
    radio.addEventListener('change', () => {
      if (radio.value === 'test_card' && radio.checked) {
        cardOptions.classList.remove('d-none');
      } else {
        cardOptions.classList.add('d-none');
      }
    });
  });

  // Submit order
  const form = document.getElementById('checkout-form');
  const errBanner = document.getElementById('checkout-error');
  const submitBtn = document.getElementById('place-order-btn');

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    errBanner.classList.add('d-none');
    submitBtn.disabled = true;
    submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Processing Order...';

    const paymentMethod = document.querySelector('input[name="payment_method"]:checked')?.value || 'cod';
    const paymentSimulation = document.querySelector('input[name="payment_simulation"]:checked')?.value || 'success';

    const payload = {
      customer_name: document.getElementById('chk-name').value.trim(),
      customer_email: document.getElementById('chk-email').value.trim(),
      customer_phone: document.getElementById('chk-phone').value.trim(),
      payment_method: paymentMethod,
      payment_simulation: paymentSimulation,
      notes: document.getElementById('chk-notes').value.trim(),
      shipping_address: {
        street_address: document.getElementById('chk-street').value.trim(),
        city: document.getElementById('chk-city').value.trim(),
        state: document.getElementById('chk-state').value.trim(),
        postal_code: document.getElementById('chk-zip').value.trim(),
        country: document.getElementById('chk-country').value.trim() || 'United States',
      },
      items: items.map((i) => ({ product_id: i.product_id, quantity: i.quantity })),
    };

    try {
      const res = await apiRequest('/orders', {
        method: 'POST',
        body: JSON.stringify(payload),
      });

      window.NovaCart.clear();
      const o = res.order;
      root.innerHTML = `
        <div class="row justify-content-center my-4">
          <div class="col-lg-7">
            <div class="surface-panel p-5 text-center">
              <div class="mb-3">
                <span class="d-inline-flex align-items-center justify-content-center rounded-circle bg-success-subtle text-success" style="width:74px;height:74px;font-size:2rem;">
                  <i class="fa-solid fa-check"></i>
                </span>
              </div>
              <h2 class="fw-bold mb-2">Order Confirmed!</h2>
              <p class="text-muted mb-4">
                Thank you, <strong>${escapeHtml(o.customer_name)}</strong>. Your order
                <strong>${escapeHtml(o.order_code)}</strong> has been recorded.
              </p>
              <div class="bg-light rounded-4 p-4 text-start mb-4">
                <div class="row g-2 small">
                  <div class="col-6 text-muted">Order ID:</div><div class="col-6 fw-bold text-end">${escapeHtml(o.order_code)}</div>
                  <div class="col-6 text-muted">Order Status:</div><div class="col-6 text-end"><span class="status-badge status-${escapeHtml(o.order_status)}">${escapeHtml(o.order_status)}</span></div>
                  <div class="col-6 text-muted">Payment Status:</div><div class="col-6 text-end"><span class="status-badge status-${escapeHtml(o.payment_status)}">${escapeHtml(o.payment_status)}</span></div>
                  <div class="col-6 text-muted">Stock Deducted:</div><div class="col-6 text-end fw-semibold">${o.stock_deducted ? 'Yes (Paid)' : 'Pending Payment Confirmation'}</div>
                  <div class="col-6 text-muted">Subtotal:</div><div class="col-6 text-end">${formatMoney(o.subtotal)}</div>
                  <div class="col-6 text-muted">Discount:</div><div class="col-6 text-end text-success">-${formatMoney(o.discount)}</div>
                  <div class="col-6 text-muted">Shipping:</div><div class="col-6 text-end">${o.shipping === 0 ? 'FREE' : formatMoney(o.shipping)}</div>
                  <div class="col-6 fw-bold fs-6 pt-2 border-top">Total:</div><div class="col-6 fw-bold fs-6 pt-2 border-top text-end text-primary">${formatMoney(o.total)}</div>
                </div>
              </div>
              <div class="d-flex flex-wrap justify-content-center gap-3">
                ${getToken() ? '<a href="/orders.html" class="btn btn-primary rounded-3 px-4">View Order History</a>' : ''}
                <a href="/shop.html" class="btn btn-outline-primary rounded-3 px-4">Continue Shopping</a>
              </div>
            </div>
          </div>
        </div>
      `;
    } catch (err) {
      errBanner.textContent = err.message;
      errBanner.classList.remove('d-none');
      submitBtn.disabled = false;
      submitBtn.innerHTML = '<i class="fa-solid fa-lock me-2"></i>Place Order';
    }
  });
}
