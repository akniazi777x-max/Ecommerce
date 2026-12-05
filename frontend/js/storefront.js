/**
 * Home & Shop page controllers.
 */
document.addEventListener('DOMContentLoaded', () => {
  const isHome = document.getElementById('home-page-root');
  const isShop = document.getElementById('shop-page-root');

  if (isHome) {
    renderSiteChrome('home');
    initHomePage();
  }

  if (isShop) {
    const params = new URLSearchParams(window.location.search);
    const activeNav = params.get('section') === 'offer' ? 'offers' : 'shop';
    renderSiteChrome(activeNav);
    initShopPage();
  }
});

async function initHomePage() {
  try {
    const [catRes, featRes, trendRes, offerRes, newRes] = await Promise.all([
      apiRequest('/categories'),
      apiRequest('/products?section=featured&limit=4'),
      apiRequest('/products?section=trending&limit=4'),
      apiRequest('/products?section=offer&limit=4'),
      apiRequest('/products?section=new_arrival&limit=4'),
    ]);

    const allProducts = [
      ...featRes.products,
      ...trendRes.products,
      ...offerRes.products,
      ...newRes.products,
    ];
    window.NovaCart.cacheProducts(allProducts);

    const catGrid = document.getElementById('home-categories-grid');
    if (catGrid) {
      catGrid.innerHTML = catRes.categories
        .map(
          (c) => `
          <div class="col-6 col-md-4 col-lg">
            <a href="/shop.html?category=${encodeURIComponent(c.slug)}" class="category-card">
              <div class="category-thumb">
                <img src="${resolveImageUrl(c.image_url)}" alt="${escapeHtml(c.name)}" />
              </div>
              <div class="fw-bold mb-1">${escapeHtml(c.name)}</div>
              <div class="small text-muted">${c.product_count} products</div>
            </a>
          </div>
        `
        )
        .join('');
    }

    renderGrid('home-featured-grid', featRes.products);
    renderGrid('home-trending-grid', trendRes.products);
    renderGrid('home-offers-grid', offerRes.products);
    renderGrid('home-new-grid', newRes.products);
  } catch (err) {
    showToast(err.message || 'Failed to load storefront data.', 'error');
  }
}

function renderGrid(elementId, products) {
  const el = document.getElementById(elementId);
  if (!el) return;
  if (!products.length) {
    el.innerHTML = `<div class="col-12 text-center py-4 text-muted">No products available in this section yet.</div>`;
    return;
  }
  el.innerHTML = products.map(buildProductCardHtml).join('');
}

async function initShopPage() {
  const params = new URLSearchParams(window.location.search);
  const searchInput = document.getElementById('shop-search');
  const categorySelect = document.getElementById('shop-category');
  const minPriceInput = document.getElementById('shop-min-price');
  const maxPriceInput = document.getElementById('shop-max-price');
  const sortSelect = document.getElementById('shop-sort');
  const inStockCheck = document.getElementById('shop-in-stock');
  const sectionSelect = document.getElementById('shop-section');
  const clearBtn = document.getElementById('shop-clear-filters');

  if (params.get('search')) searchInput.value = params.get('search');
  if (params.get('section')) sectionSelect.value = params.get('section');
  if (params.get('sort')) sortSelect.value = params.get('sort');

  try {
    const catRes = await apiRequest('/categories');
    categorySelect.innerHTML =
      '<option value="all">All Categories</option>' +
      catRes.categories
        .map((c) => `<option value="${escapeHtml(c.slug)}">${escapeHtml(c.name)} (${c.product_count})</option>`)
        .join('');

    if (params.get('category')) {
      categorySelect.value = params.get('category');
    }
  } catch (err) {
    showToast('Failed to load categories.', 'error');
  }

  let debounceTimer;
  const triggerLoad = () => loadShopProducts();
  const debouncedLoad = () => {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(loadShopProducts, 220);
  };

  searchInput.addEventListener('input', debouncedLoad);
  minPriceInput.addEventListener('input', debouncedLoad);
  maxPriceInput.addEventListener('input', debouncedLoad);
  categorySelect.addEventListener('change', triggerLoad);
  sortSelect.addEventListener('change', triggerLoad);
  inStockCheck.addEventListener('change', triggerLoad);
  sectionSelect.addEventListener('change', triggerLoad);

  document.querySelectorAll('[data-price-preset]').forEach((btn) => {
    btn.addEventListener('click', () => {
      minPriceInput.value = btn.dataset.min || '';
      maxPriceInput.value = btn.dataset.max || '';
      triggerLoad();
    });
  });

  clearBtn.addEventListener('click', () => {
    searchInput.value = '';
    categorySelect.value = 'all';
    minPriceInput.value = '';
    maxPriceInput.value = '';
    sortSelect.value = 'popularity';
    inStockCheck.checked = false;
    sectionSelect.value = '';
    window.history.replaceState({}, '', '/shop.html');
    triggerLoad();
  });

  await loadShopProducts();
}

async function loadShopProducts() {
  const grid = document.getElementById('shop-products-grid');
  const countLabel = document.getElementById('shop-result-count');
  const query = new URLSearchParams();

  const search = document.getElementById('shop-search').value.trim();
  const category = document.getElementById('shop-category').value;
  const minPrice = document.getElementById('shop-min-price').value.trim();
  const maxPrice = document.getElementById('shop-max-price').value.trim();
  const sort = document.getElementById('shop-sort').value;
  const inStock = document.getElementById('shop-in-stock').checked;
  const section = document.getElementById('shop-section').value;

  if (search) query.set('search', search);
  if (category && category !== 'all') query.set('category', category);
  if (minPrice) query.set('min_price', minPrice);
  if (maxPrice) query.set('max_price', maxPrice);
  if (sort) query.set('sort', sort);
  if (inStock) query.set('in_stock', 'true');
  if (section) query.set('section', section);

  grid.innerHTML = `<div class="col-12 text-center py-5"><div class="spinner-border text-primary"></div></div>`;

  try {
    const res = await apiRequest(`/products?${query.toString()}`);
    window.NovaCart.cacheProducts(res.products);
    countLabel.textContent = `${res.total} product${res.total === 1 ? '' : 's'} found`;

    if (!res.products.length) {
      grid.innerHTML = `
        <div class="col-12">
          <div class="surface-panel p-5 text-center">
            <i class="fa-solid fa-magnifying-glass fs-1 text-muted mb-3"></i>
            <h5>No matching products found</h5>
            <p class="text-muted mb-3">Try adjusting your search keywords, category, or price range.</p>
          </div>
        </div>
      `;
      return;
    }

    grid.innerHTML = res.products.map(buildProductCardHtml).join('');
  } catch (err) {
    grid.innerHTML = `<div class="col-12"><div class="alert alert-danger">${escapeHtml(err.message)}</div></div>`;
  }
}
