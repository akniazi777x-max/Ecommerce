/**
 * Shared API client, UI helpers, and global shell rendering.
 */
const API_BASE = (() => {
  if (window.location.port === '5000' && window.location.origin.startsWith('http')) {
    return `${window.location.origin}/api`;
  }
  if (window.location.protocol === 'file:') {
    return 'http://127.0.0.1:5000/api';
  }
  // If opened from an external static server (e.g. Live Server :5500), target Flask on :5000
  return 'http://127.0.0.1:5000/api';
})();

const ASSET_BASE = API_BASE.replace(/\/api$/, '');

function resolveImageUrl(path) {
  if (!path) return `${ASSET_BASE}/images/laptop.jpg`;
  if (path.startsWith('http://') || path.startsWith('https://')) return path;
  if (path.startsWith('/')) return `${ASSET_BASE}${path}`;
  return `${ASSET_BASE}/${path}`;
}

function getToken() {
  return localStorage.getItem('novatech_token');
}

function getStoredUser() {
  try {
    const raw = localStorage.getItem('novatech_user');
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

function setAuthSession(token, user) {
  if (token) localStorage.setItem('novatech_token', token);
  if (user) localStorage.setItem('novatech_user', JSON.stringify(user));
}

function clearAuthSession() {
  localStorage.removeItem('novatech_token');
  localStorage.removeItem('novatech_user');
}

async function apiRequest(endpoint, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (!(options.body instanceof FormData) && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }
  const token = getToken();
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE}${endpoint}`, {
    ...options,
    headers,
  });

  let data = {};
  try {
    data = await response.json();
  } catch {
    data = {};
  }

  if (!response.ok) {
    const message = data.error || data.message || `Request failed (${response.status})`;
    const err = new Error(message);
    err.status = response.status;
    err.data = data;
    throw err;
  }
  return data;
}

function formatMoney(value) {
  const num = Number(value || 0);
  return `$${num.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

function escapeHtml(str) {
  if (str === null || str === undefined) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function showToast(message, type = 'info') {
  let container = document.getElementById('toast-container-custom');
  if (!container) {
    container = document.createElement('div');
    container.id = 'toast-container-custom';
    container.className = 'toast-container-custom';
    document.body.appendChild(container);
  }
  const pill = document.createElement('div');
  pill.className = `toast-pill ${type}`;
  const icon =
    type === 'success'
      ? 'fa-circle-check text-success'
      : type === 'error'
      ? 'fa-circle-exclamation text-danger'
      : 'fa-circle-info text-primary';
  pill.innerHTML = `<i class="fa-solid ${icon}"></i><span>${escapeHtml(message)}</span>`;
  container.appendChild(pill);
  setTimeout(() => {
    pill.style.opacity = '0';
    pill.style.transition = 'opacity 0.25s ease';
    setTimeout(() => pill.remove(), 260);
  }, 3200);
}

function buildProductCardHtml(p) {
  const imgUrl = resolveImageUrl(p.image_url);
  const outOfStock = p.stock <= 0;
  const lowStock = p.stock > 0 && p.stock <= 5;
  const saleBadge =
    p.discount_percent > 0
      ? `<span class="badge-pill-custom badge-sale">-${p.discount_percent}%</span>`
      : '';
  const newBadge = p.is_new_arrival
    ? `<span class="badge-pill-custom badge-new">New</span>`
    : '';
  const stockBadge = outOfStock
    ? `<span class="badge-pill-custom badge-out">Out of Stock</span>`
    : lowStock
    ? `<span class="badge-pill-custom badge-low">Only ${p.stock} left</span>`
    : '';

  const origPriceHtml = p.original_price
    ? `<span class="product-original-price">${formatMoney(p.original_price)}</span>`
    : '';

  return `
    <div class="col-12 col-sm-6 col-lg-3">
      <div class="product-card">
        <a href="/product.html?id=${encodeURIComponent(p.sku)}" class="product-img-wrap">
          <div class="product-badges">
            ${saleBadge}
            ${newBadge}
            ${stockBadge}
          </div>
          <img src="${imgUrl}" alt="${escapeHtml(p.name)}" loading="lazy" />
        </a>
        <div class="product-body">
          <div class="d-flex justify-content-between align-items-center mb-1">
            <span class="product-category">${escapeHtml(p.category)}</span>
            <span class="small text-warning fw-semibold">
              <i class="fa-solid fa-star"></i> ${Number(p.rating || 4.7).toFixed(1)}
            </span>
          </div>
          <a href="/product.html?id=${encodeURIComponent(p.sku)}" class="product-title">
            ${escapeHtml(p.name)}
          </a>
          <p class="small text-muted mb-3 flex-grow-1" style="display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;">
            ${escapeHtml(p.description)}
          </p>
          <div class="d-flex align-items-baseline mb-3">
            <span class="product-price">${formatMoney(p.price)}</span>
            ${origPriceHtml}
          </div>
          <div class="d-flex gap-2">
            <button
              class="btn btn-primary btn-add-cart flex-grow-1"
              onclick="window.NovaCart && window.NovaCart.addFromCard('${escapeHtml(p.sku)}')"
              ${outOfStock ? 'disabled' : ''}
            >
              <i class="fa-solid fa-cart-plus me-1"></i>
              ${outOfStock ? 'Unavailable' : 'Add to Cart'}
            </button>
            <a href="/product.html?id=${encodeURIComponent(p.sku)}" class="btn btn-outline-secondary btn-add-cart" title="View details">
              <i class="fa-regular fa-eye"></i>
            </a>
          </div>
        </div>
      </div>
    </div>
  `;
}

function renderSiteChrome(activeNav = '') {
  const user = getStoredUser();
  const headerTarget = document.getElementById('site-header');
  const footerTarget = document.getElementById('site-footer');

  if (headerTarget) {
    const accountMenu = user
      ? `
        <div class="dropdown">
          <button class="btn btn-light border rounded-3 dropdown-toggle d-flex align-items-center gap-2 px-3 py-2" type="button" data-bs-toggle="dropdown">
            <i class="fa-regular fa-user-circle text-primary"></i>
            <span class="fw-semibold small d-none d-sm-inline">${escapeHtml(user.name)}</span>
          </button>
          <ul class="dropdown-menu dropdown-menu-end shadow border-0 rounded-3 mt-2">
            <li class="px-3 py-2 border-bottom">
              <div class="fw-bold small">${escapeHtml(user.name)}</div>
              <div class="text-muted" style="font-size:0.75rem">${escapeHtml(user.email)}</div>
            </li>
            <li><a class="dropdown-item py-2" href="/profile.html"><i class="fa-regular fa-id-card me-2 text-muted"></i>My Profile</a></li>
            <li><a class="dropdown-item py-2" href="/orders.html"><i class="fa-solid fa-box-open me-2 text-muted"></i>Order History</a></li>
            ${
              user.role === 'admin'
                ? `<li><hr class="dropdown-divider"></li>
                   <li><a class="dropdown-item py-2 fw-semibold text-primary" href="/admin/"><i class="fa-solid fa-gauge-high me-2"></i>Admin Dashboard</a></li>`
                : ''
            }
            <li><hr class="dropdown-divider"></li>
            <li><button class="dropdown-item py-2 text-danger" id="nav-logout-btn"><i class="fa-solid fa-right-from-bracket me-2"></i>Logout</button></li>
          </ul>
        </div>
      `
      : `
        <div class="d-flex align-items-center gap-2">
          <a href="/login.html" class="nav-icon-btn" title="Sign in">
            <i class="fa-regular fa-user"></i>
          </a>
          <a href="/login.html" class="btn btn-outline-primary btn-sm fw-semibold d-none d-md-inline-flex px-3 py-2 rounded-3">Sign In</a>
        </div>
      `;

    headerTarget.innerHTML = `
      <div class="promo-strip">
        <div class="container d-flex flex-wrap justify-content-between align-items-center gap-2">
          <span><i class="fa-solid fa-bolt text-warning me-1"></i> Tiered Savings: <strong>5% off $200+</strong> &middot; <strong>10% off $500+</strong> &middot; <strong>15% off $1,000+</strong></span>
          <span class="d-none d-md-inline"><i class="fa-solid fa-truck-fast text-info me-1"></i> <strong>Free Shipping</strong> on orders $500+</span>
        </div>
      </div>
      <nav class="navbar navbar-expand-lg navbar-main py-2">
        <div class="container">
          <a class="navbar-brand" href="/index.html">
            <span class="brand-mark"><i class="fa-solid fa-microchip"></i></span>
            <span>NovaTech</span>
          </a>
          <button class="navbar-toggler border-0" type="button" data-bs-toggle="collapse" data-bs-target="#mainNavbar">
            <span class="navbar-toggler-icon"></span>
          </button>
          <div class="collapse navbar-collapse" id="mainNavbar">
            <ul class="navbar-nav me-auto mb-2 mb-lg-0 ms-lg-3 gap-1">
              <li class="nav-item"><a class="nav-link ${activeNav === 'home' ? 'active' : ''}" href="/index.html">Home</a></li>
              <li class="nav-item"><a class="nav-link ${activeNav === 'shop' ? 'active' : ''}" href="/shop.html">Shop</a></li>
              <li class="nav-item"><a class="nav-link ${activeNav === 'offers' ? 'active' : ''}" href="/shop.html?section=offer">Special Offers</a></li>
              <li class="nav-item"><a class="nav-link ${activeNav === 'orders' ? 'active' : ''}" href="/orders.html">Orders</a></li>
              ${
                user && user.role === 'admin'
                  ? `<li class="nav-item"><a class="nav-link ${activeNav === 'admin' ? 'active' : ''}" href="/admin/">Admin</a></li>`
                  : ''
              }
            </ul>
            <form class="nav-search-form me-lg-3" id="global-search-form" role="search">
              <i class="fa-solid fa-magnifying-glass search-icon"></i>
              <input type="search" class="form-control" id="global-search-input" placeholder="Search laptops, audio, gear..." aria-label="Search products" />
            </form>
            <div class="d-flex align-items-center gap-2 mt-2 mt-lg-0">
              <a href="/cart.html" class="nav-icon-btn" title="Shopping Cart">
                <i class="fa-solid fa-bag-shopping"></i>
                <span class="cart-badge" id="nav-cart-count">0</span>
              </a>
              ${accountMenu}
            </div>
          </div>
        </div>
      </nav>
    `;

    const searchForm = document.getElementById('global-search-form');
    if (searchForm) {
      searchForm.addEventListener('submit', (e) => {
        e.preventDefault();
        const q = (document.getElementById('global-search-input')?.value || '').trim();
        window.location.href = q ? `/shop.html?search=${encodeURIComponent(q)}` : '/shop.html';
      });
    }

    const logoutBtn = document.getElementById('nav-logout-btn');
    if (logoutBtn) {
      logoutBtn.addEventListener('click', () => {
        clearAuthSession();
        showToast('Signed out successfully.', 'info');
        setTimeout(() => {
          window.location.href = '/index.html';
        }, 400);
      });
    }
  }

  if (footerTarget) {
    footerTarget.innerHTML = `
      <footer class="site-footer pt-5 pb-4">
        <div class="container">
          <div class="row g-4 pb-4 border-bottom border-secondary border-opacity-25">
            <div class="col-lg-4">
              <div class="d-flex align-items-center gap-2 mb-3">
                <span class="brand-mark"><i class="fa-solid fa-microchip"></i></span>
                <span class="fs-5 fw-bold text-white brand-font">NovaTech Store</span>
              </div>
              <p class="small mb-3">
                Curated hardware, creator displays, and precision peripherals powered by an
                atomic Python order processing and inventory engine.
              </p>
              <div class="d-flex gap-3 fs-5">
                <a href="/shop.html" aria-label="Shop"><i class="fa-solid fa-store"></i></a>
                <a href="/orders.html" aria-label="Orders"><i class="fa-solid fa-box"></i></a>
                <a href="/cart.html" aria-label="Cart"><i class="fa-solid fa-cart-shopping"></i></a>
              </div>
            </div>
            <div class="col-6 col-lg-2">
              <h6>Shop</h6>
              <ul class="list-unstyled small d-flex flex-column gap-2">
                <li><a href="/shop.html">All Products</a></li>
                <li><a href="/shop.html?category=electronics">Electronics</a></li>
                <li><a href="/shop.html?category=accessories">Accessories</a></li>
                <li><a href="/shop.html?category=audio">Audio</a></li>
                <li><a href="/shop.html?section=offer">Special Offers</a></li>
              </ul>
            </div>
            <div class="col-6 col-lg-3">
              <h6>Account & Orders</h6>
              <ul class="list-unstyled small d-flex flex-column gap-2">
                <li><a href="/login.html">Sign In</a></li>
                <li><a href="/register.html">Create Account</a></li>
                <li><a href="/profile.html">My Profile</a></li>
                <li><a href="/orders.html">Order History</a></li>
                <li><a href="/cart.html">Shopping Cart</a></li>
              </ul>
            </div>
            <div class="col-lg-3">
              <h6>Store Policies</h6>
              <ul class="list-unstyled small d-flex flex-column gap-2">
                <li><i class="fa-solid fa-check text-success me-2"></i>Free shipping on orders $500+</li>
                <li><i class="fa-solid fa-check text-success me-2"></i>Up to 15% automatic order discount</li>
                <li><i class="fa-solid fa-check text-success me-2"></i>Cash on Delivery & Test Payment</li>
                <li><i class="fa-solid fa-shield-halved text-info me-2"></i>Real-time stock protection</li>
              </ul>
            </div>
          </div>
          <div class="d-flex flex-wrap justify-content-between align-items-center pt-3 small">
            <span>&copy; ${new Date().getFullYear()} NovaTech Store. Built with Flask, SQLAlchemy & Bootstrap 5.</span>
            <a href="/admin/" class="text-decoration-none"><i class="fa-solid fa-lock me-1"></i>Admin Portal</a>
          </div>
        </div>
      </footer>
    `;
  }

  if (window.NovaCart) {
    window.NovaCart.updateBadge();
  }
}
