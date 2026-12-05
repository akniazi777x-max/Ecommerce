/**
 * Customer Order History page controller.
 */
document.addEventListener('DOMContentLoaded', async () => {
  renderSiteChrome('orders');

  if (!getToken() || !getStoredUser()) {
    window.location.href = '/login.html?next=/orders.html';
    return;
  }

  const container = document.getElementById('orders-list-container');
  try {
    const res = await apiRequest('/orders');
    const orders = res.orders || [];

    if (!orders.length) {
      container.innerHTML = `
        <div class="surface-panel p-5 text-center">
          <i class="fa-solid fa-box-open fs-1 text-muted mb-3"></i>
          <h4>No orders placed yet</h4>
          <p class="text-muted mb-4">Your completed and pending orders will appear here.</p>
          <a href="/shop.html" class="btn btn-primary rounded-3 px-4">Start Shopping</a>
        </div>
      `;
      return;
    }

    container.innerHTML = orders
      .map((o) => {
        const addr = o.shipping_address || {};
        const itemsHtml = (o.items || [])
          .map(
            (i) => `
            <div class="d-flex justify-content-between align-items-center py-2 border-bottom small">
              <div class="d-flex align-items-center gap-2">
                <img src="${resolveImageUrl(i.image_url)}" alt="${escapeHtml(i.product_name)}" style="width:42px;height:42px;border-radius:8px;object-fit:cover;background:#f3f4f6;" />
                <div>
                  <div class="fw-semibold">${escapeHtml(i.product_name)}</div>
                  <div class="text-muted">SKU: ${escapeHtml(i.product_id)} &middot; ${formatMoney(i.unit_price)} x ${i.quantity}</div>
                </div>
              </div>
              <div class="fw-bold">${formatMoney(i.line_total)}</div>
            </div>
          `
          )
          .join('');

        return `
          <div class="surface-panel p-4 mb-4">
            <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 pb-3 border-bottom">
              <div>
                <span class="fw-bold fs-5 me-2">${escapeHtml(o.order_code)}</span>
                <span class="small text-muted">${new Date(o.created_at).toLocaleString()}</span>
              </div>
              <div class="d-flex flex-wrap gap-2">
                <span class="status-badge status-${escapeHtml(o.order_status)}">Order: ${escapeHtml(o.order_status)}</span>
                <span class="status-badge status-${escapeHtml(o.payment_status)}">Payment: ${escapeHtml(o.payment_status)}</span>
              </div>
            </div>

            <div class="row g-4 mt-1">
              <div class="col-lg-8">
                ${itemsHtml}
              </div>
              <div class="col-lg-4">
                <div class="bg-light rounded-3 p-3 small">
                  <div class="fw-bold mb-2">Summary & Shipping</div>
                  <div class="d-flex justify-content-between mb-1"><span>Subtotal</span><span>${formatMoney(o.subtotal)}</span></div>
                  <div class="d-flex justify-content-between mb-1 text-success"><span>Discount</span><span>-${formatMoney(o.discount)}</span></div>
                  <div class="d-flex justify-content-between mb-2"><span>Shipping</span><span>${o.shipping === 0 ? 'FREE' : formatMoney(o.shipping)}</span></div>
                  <div class="d-flex justify-content-between fw-bold border-top pt-2 mb-3"><span>Total</span><span class="text-primary">${formatMoney(o.total)}</span></div>
                  ${
                    addr.street_address
                      ? `<div class="text-muted"><i class="fa-solid fa-location-dot me-1"></i>${escapeHtml(addr.street_address)}, ${escapeHtml(addr.city)} ${escapeHtml(addr.state || '')}</div>`
                      : ''
                  }
                  ${
                    o.payment
                      ? `<div class="text-muted mt-1"><i class="fa-regular fa-credit-card me-1"></i>${escapeHtml(o.payment.payment_method.toUpperCase())} (${escapeHtml(o.payment.transaction_ref)})</div>`
                      : ''
                  }
                </div>
              </div>
            </div>
          </div>
        `;
      })
      .join('');
  } catch (err) {
    if (err.status === 401) {
      clearAuthSession();
      window.location.href = '/login.html?next=/orders.html';
      return;
    }
    container.innerHTML = `<div class="alert alert-danger">${escapeHtml(err.message)}</div>`;
  }
});
