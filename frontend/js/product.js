/**
 * Product Details page controller.
 */
document.addEventListener('DOMContentLoaded', async () => {
  renderSiteChrome('shop');
  const params = new URLSearchParams(window.location.search);
  const productRef = params.get('id') || 'P001';
  const container = document.getElementById('product-detail-container');

  try {
    const res = await apiRequest(`/products/${encodeURIComponent(productRef)}`);
    const p = res.product;
    const related = res.related_products || [];
    window.NovaCart.cacheProducts([p, ...related]);

    document.title = `${p.name} — NovaTech Store`;
    const gallery = p.gallery && p.gallery.length ? p.gallery : [p.image_url];
    const mainImgUrl = resolveImageUrl(gallery[0]);

    const stockStatus =
      p.stock <= 0
        ? `<span class="status-badge status-rejected"><i class="fa-solid fa-xmark"></i> Out of Stock</span>`
        : p.stock <= 5
        ? `<span class="status-badge status-pending"><i class="fa-solid fa-triangle-exclamation"></i> Low Stock (${p.stock} left)</span>`
        : `<span class="status-badge status-paid"><i class="fa-solid fa-check"></i> In Stock (${p.stock} available)</span>`;

    const thumbsHtml = gallery
      .map(
        (img, idx) => `
        <button class="gallery-thumb ${idx === 0 ? 'active' : ''}" data-gallery-src="${resolveImageUrl(img)}">
          <img src="${resolveImageUrl(img)}" alt="${escapeHtml(p.name)} view ${idx + 1}" />
        </button>
      `
      )
      .join('');

    container.innerHTML = `
      <nav aria-label="breadcrumb" class="mb-4">
        <ol class="breadcrumb small">
          <li class="breadcrumb-item"><a href="/index.html">Home</a></li>
          <li class="breadcrumb-item"><a href="/shop.html">Shop</a></li>
          <li class="breadcrumb-item"><a href="/shop.html?category=${encodeURIComponent(p.category.toLowerCase())}">${escapeHtml(p.category)}</a></li>
          <li class="breadcrumb-item active">${escapeHtml(p.name)}</li>
        </ol>
      </nav>

      <div class="row g-4 g-lg-5 align-items-start">
        <div class="col-lg-6">
          <div class="gallery-main mb-3">
            <img id="main-gallery-img" src="${mainImgUrl}" alt="${escapeHtml(p.name)}" />
          </div>
          <div class="d-flex gap-2 flex-wrap">
            ${thumbsHtml}
          </div>
        </div>

        <div class="col-lg-6">
          <div class="surface-panel p-4 p-lg-5">
            <div class="d-flex flex-wrap align-items-center gap-2 mb-2">
              <span class="badge bg-primary-subtle text-primary rounded-pill px-3 py-2">${escapeHtml(p.category)}</span>
              <span class="badge bg-light text-dark border rounded-pill px-3 py-2">SKU: ${escapeHtml(p.sku)}</span>
              ${stockStatus}
            </div>

            <h1 class="h2 fw-bold mt-2 mb-2">${escapeHtml(p.name)}</h1>

            <div class="d-flex align-items-center gap-2 mb-3 small text-muted">
              <span class="text-warning fw-semibold"><i class="fa-solid fa-star"></i> ${p.rating}</span>
              <span>(${p.review_count} verified reviews)</span>
            </div>

            <div class="d-flex align-items-baseline gap-2 mb-3">
              <span class="display-6 fw-bold text-dark">${formatMoney(p.price)}</span>
              ${p.original_price ? `<span class="fs-5 text-muted text-decoration-line-through">${formatMoney(p.original_price)}</span>` : ''}
              ${p.discount_percent > 0 ? `<span class="badge bg-danger ms-1">Save ${p.discount_percent}%</span>` : ''}
            </div>

            <p class="text-secondary lh-lg mb-4">${escapeHtml(p.description)}</p>

            <div class="alert alert-info border-0 bg-primary-subtle text-primary-emphasis small rounded-3 mb-4">
              <i class="fa-solid fa-tags me-2"></i>
              <strong>Order Tier Discounts:</strong> 5% off orders $200+, 10% off $500+ (plus Free Shipping), 15% off $1,000+.
            </div>

            <div class="row g-3 align-items-center mb-4">
              <div class="col-auto">
                <label class="form-label small fw-semibold text-muted mb-1">Quantity</label>
                <div class="input-group" style="width: 140px;">
                  <button class="btn btn-outline-secondary" type="button" id="qty-minus" ${p.stock <= 0 ? 'disabled' : ''}>-</button>
                  <input type="number" class="form-control text-center fw-bold" id="detail-qty" value="1" min="1" max="${Math.max(1, p.stock)}" ${p.stock <= 0 ? 'disabled' : ''} />
                  <button class="btn btn-outline-secondary" type="button" id="qty-plus" ${p.stock <= 0 ? 'disabled' : ''}>+</button>
                </div>
              </div>
              <div class="col d-grid gap-2 d-sm-flex pt-sm-4">
                <button class="btn btn-primary btn-lg flex-grow-1 rounded-3 fw-semibold" id="detail-add-cart" ${p.stock <= 0 ? 'disabled' : ''}>
                  <i class="fa-solid fa-cart-plus me-2"></i>Add to Cart
                </button>
                <button class="btn btn-dark btn-lg rounded-3 fw-semibold" id="detail-buy-now" ${p.stock <= 0 ? 'disabled' : ''}>
                  Buy Now
                </button>
              </div>
            </div>

            <div class="border-top pt-3 small text-muted d-flex flex-column gap-2">
              <div><i class="fa-solid fa-truck-fast text-primary me-2"></i>Free shipping on cart subtotals of $500 or more ($20 standard).</div>
              <div><i class="fa-solid fa-money-bill-wave text-success me-2"></i>Supports Cash on Delivery & Simulated Card Checkout.</div>
            </div>
          </div>
        </div>
      </div>
    `;

    // Gallery thumbnail switching
    document.querySelectorAll('.gallery-thumb').forEach((btn) => {
      btn.addEventListener('click', () => {
        document.getElementById('main-gallery-img').src = btn.dataset.gallerySrc;
        document.querySelectorAll('.gallery-thumb').forEach((b) => b.classList.remove('active'));
        btn.classList.add('active');
      });
    });

    // Quantity controls
    const qtyInput = document.getElementById('detail-qty');
    document.getElementById('qty-minus')?.addEventListener('click', () => {
      const val = parseInt(qtyInput.value, 10) || 1;
      qtyInput.value = Math.max(1, val - 1);
    });
    document.getElementById('qty-plus')?.addEventListener('click', () => {
      const val = parseInt(qtyInput.value, 10) || 1;
      qtyInput.value = Math.min(p.stock, val + 1);
    });

    document.getElementById('detail-add-cart')?.addEventListener('click', async () => {
      const qty = parseInt(qtyInput.value, 10) || 1;
      await window.NovaCart.addItem(p.sku, qty);
    });

    document.getElementById('detail-buy-now')?.addEventListener('click', async () => {
      const qty = parseInt(qtyInput.value, 10) || 1;
      const ok = await window.NovaCart.addItem(p.sku, qty);
      if (ok) window.location.href = '/checkout.html';
    });

    // Related products
    const relatedGrid = document.getElementById('related-products-grid');
    if (relatedGrid) {
      relatedGrid.innerHTML = related.map(buildProductCardHtml).join('');
    }
  } catch (err) {
    container.innerHTML = `
      <div class="surface-panel p-5 text-center">
        <h3>Product Not Found</h3>
        <p class="text-muted">${escapeHtml(err.message)}</p>
        <a href="/shop.html" class="btn btn-primary rounded-3">Back to Shop</a>
      </div>
    `;
  }
});
