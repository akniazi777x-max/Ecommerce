/**
 * Admin Dashboard controller.
 */
let adminCategories = [];
let adminProducts = [];
let adminOrders = [];
let productModalInstance = null;
let orderDetailModalInstance = null;

document.addEventListener('DOMContentLoaded', async () => {
  const token = getToken();
  if (!token) {
    window.location.href = '/login.html?next=/admin/';
    return;
  }

  try {
    const me = await apiRequest('/auth/me');
    if (!me.user || me.user.role !== 'admin') {
      document.getElementById('admin-gate').innerHTML = `
        <div class="surface-panel p-5 max-w-md mx-auto">
          <i class="fa-solid fa-shield-halved fs-1 text-danger mb-3"></i>
          <h3>Access Denied</h3>
          <p class="text-muted">Administrator privileges are required to view this dashboard.</p>
          <a href="/index.html" class="btn btn-primary rounded-3">Return to Storefront</a>
        </div>
      `;
      return;
    }

    setAuthSession(token, me.user);
    document.getElementById('admin-user-email').textContent = me.user.email;
    document.getElementById('admin-gate').classList.add('d-none');
    document.getElementById('admin-shell').classList.remove('d-none');

    productModalInstance = new bootstrap.Modal(document.getElementById('productModal'));
    orderDetailModalInstance = new bootstrap.Modal(document.getElementById('orderDetailModal'));

    bindAdminEvents();
    await refreshAllAdminData();
  } catch (err) {
    clearAuthSession();
    window.location.href = '/login.html?next=/admin/';
  }
});

function bindAdminEvents() {
  document.querySelectorAll('.admin-nav-btn').forEach((btn) => {
    btn.addEventListener('click', () => switchAdminTab(btn.dataset.tab));
  });

  document.getElementById('admin-refresh-btn').addEventListener('click', refreshAllAdminData);

  document.getElementById('admin-logout-btn').addEventListener('click', () => {
    clearAuthSession();
    window.location.href = '/login.html';
  });

  document.getElementById('open-add-product-btn').addEventListener('click', () => {
    document.getElementById('productModalTitle').textContent = 'Add New Product';
    document.getElementById('admin-product-form').reset();
    document.getElementById('prod-edit-id').value = '';
    document.getElementById('prod-sku').disabled = false;
    document.getElementById('prod-image').value = '/images/laptop.jpg';
    populateCategorySelect();
    productModalInstance.show();
  });

  document.getElementById('admin-product-form').addEventListener('submit', saveProductForm);
  document.getElementById('admin-category-form').addEventListener('submit', saveCategoryForm);
  document.getElementById('cat-cancel-edit').addEventListener('click', resetCategoryForm);

  document.getElementById('filter-order-status').addEventListener('change', loadAdminOrders);
  document.getElementById('filter-payment-status').addEventListener('change', loadAdminOrders);
}

window.switchAdminTab = function switchAdminTab(tab) {
  document.querySelectorAll('.admin-nav-btn').forEach((b) => {
    b.classList.toggle('active', b.dataset.tab === tab);
  });
  document.querySelectorAll('.admin-tab').forEach((sec) => {
    sec.classList.toggle('d-none', sec.id !== `tab-${tab}`);
  });
  const titles = {
    overview: 'Dashboard Overview',
    products: 'Products & Inventory',
    categories: 'Manage Categories',
    orders: 'Manage Orders',
    customers: 'Customers',
    reports: 'Sales & Analytics Reports',
  };
  document.getElementById('admin-page-title').textContent = titles[tab] || 'Admin Dashboard';
};

async function refreshAllAdminData() {
  await Promise.all([
    loadDashboardOverview(),
    loadAdminCategories(),
    loadAdminProducts(),
    loadAdminOrders(),
    loadAdminCustomers(),
    loadAdminReports(),
  ]);
}

async function loadDashboardOverview() {
  const res = await apiRequest('/admin/dashboard');
  const o = res.overview;

  document.getElementById('overview-kpi-grid').innerHTML = `
    <div class="col-6 col-xl-3">
      <div class="stat-card">
        <div class="d-flex justify-content-between align-items-center mb-2">
          <span class="small text-muted fw-semibold">Total Sales (Paid)</span>
          <span class="stat-icon bg-success-subtle text-success"><i class="fa-solid fa-dollar-sign"></i></span>
        </div>
        <div class="h3 fw-bold mb-0">${formatMoney(o.total_sales)}</div>
        <div class="small text-muted mt-1">${o.paid_orders} paid order(s)</div>
      </div>
    </div>
    <div class="col-6 col-xl-3">
      <div class="stat-card">
        <div class="d-flex justify-content-between align-items-center mb-2">
          <span class="small text-muted fw-semibold">Total Orders</span>
          <span class="stat-icon bg-primary-subtle text-primary"><i class="fa-solid fa-bag-shopping"></i></span>
        </div>
        <div class="h3 fw-bold mb-0">${o.total_orders}</div>
        <div class="small text-warning fw-semibold mt-1">${o.pending_orders} pending payment</div>
      </div>
    </div>
    <div class="col-6 col-xl-3">
      <div class="stat-card">
        <div class="d-flex justify-content-between align-items-center mb-2">
          <span class="small text-muted fw-semibold">Customers</span>
          <span class="stat-icon bg-info-subtle text-info"><i class="fa-solid fa-users"></i></span>
        </div>
        <div class="h3 fw-bold mb-0">${o.total_customers}</div>
        <div class="small text-muted mt-1">Registered buyers</div>
      </div>
    </div>
    <div class="col-6 col-xl-3">
      <div class="stat-card">
        <div class="d-flex justify-content-between align-items-center mb-2">
          <span class="small text-muted fw-semibold">Active Products</span>
          <span class="stat-icon bg-warning-subtle text-warning"><i class="fa-solid fa-cubes"></i></span>
        </div>
        <div class="h3 fw-bold mb-0">${o.total_products}</div>
        <div class="small text-danger fw-semibold mt-1">${o.low_stock_count} low-stock alert(s)</div>
      </div>
    </div>
  `;

  const recentTbody = document.getElementById('overview-recent-orders');
  recentTbody.innerHTML = res.recent_orders.length
    ? res.recent_orders
        .map(
          (ord) => `
        <tr>
          <td class="fw-bold">${escapeHtml(ord.order_code)}</td>
          <td>${escapeHtml(ord.customer_name)}</td>
          <td class="fw-semibold">${formatMoney(ord.total)}</td>
          <td><span class="status-badge status-${escapeHtml(ord.order_status)}">${escapeHtml(ord.order_status)}</span></td>
          <td><span class="status-badge status-${escapeHtml(ord.payment_status)}">${escapeHtml(ord.payment_status)}</span></td>
        </tr>
      `
        )
        .join('')
    : '<tr><td colspan="5" class="text-center text-muted">No orders yet.</td></tr>';

  const lowWrap = document.getElementById('overview-low-stock-list');
  if (!res.low_stock_items.length) {
    lowWrap.innerHTML = '<div class="alert alert-success small mb-0">All products are well stocked (> 5 units).</div>';
  } else {
    lowWrap.innerHTML = res.low_stock_items
      .map(
        (p) => `
        <div class="d-flex justify-content-between align-items-center py-2 border-bottom">
          <div>
            <div class="fw-semibold small">${escapeHtml(p.name)} <span class="text-muted">(${escapeHtml(p.sku)})</span></div>
            <div class="text-danger small fw-semibold">${p.stock} left in inventory</div>
          </div>
          <button class="btn btn-outline-primary btn-sm rounded-3" onclick="quickRestock(${p.id}, ${p.stock + 10})">
            +10 Restock
          </button>
        </div>
      `
      )
      .join('');
  }
}

window.quickRestock = async function quickRestock(productId, newStock) {
  try {
    await apiRequest(`/admin/products/${productId}/stock`, {
      method: 'PATCH',
      body: JSON.stringify({ stock: newStock }),
    });
    showToast('Stock updated.', 'success');
    refreshAllAdminData();
  } catch (err) {
    showToast(err.message, 'error');
  }
};

async function loadAdminCategories() {
  const res = await apiRequest('/categories');
  adminCategories = res.categories || [];
  populateCategorySelect();

  const tbody = document.getElementById('admin-categories-tbody');
  tbody.innerHTML = adminCategories
    .map(
      (c) => `
      <tr>
        <td class="fw-semibold"><i class="fa-solid ${escapeHtml(c.icon)} me-2 text-primary"></i>${escapeHtml(c.name)}</td>
        <td class="text-muted">${escapeHtml(c.slug)}</td>
        <td><span class="badge bg-light text-dark border">${c.product_count}</span></td>
        <td class="text-end">
          <button class="btn btn-sm btn-outline-secondary me-1" onclick="editCategory(${c.id})"><i class="fa-regular fa-pen-to-square"></i></button>
          <button class="btn btn-sm btn-outline-danger" onclick="deleteCategory(${c.id})"><i class="fa-regular fa-trash-can"></i></button>
        </td>
      </tr>
    `
    )
    .join('');
}

function populateCategorySelect() {
  const sel = document.getElementById('prod-category');
  if (!sel) return;
  sel.innerHTML = adminCategories
    .map((c) => `<option value="${c.id}">${escapeHtml(c.name)}</option>`)
    .join('');
}

window.editCategory = function editCategory(id) {
  const cat = adminCategories.find((c) => c.id === id);
  if (!cat) return;
  document.getElementById('cat-form-title').textContent = 'Edit Category';
  document.getElementById('cat-edit-id').value = cat.id;
  document.getElementById('cat-name').value = cat.name;
  document.getElementById('cat-desc').value = cat.description || '';
  document.getElementById('cat-icon').value = cat.icon || 'fa-tag';
  document.getElementById('cat-cancel-edit').classList.remove('d-none');
};

function resetCategoryForm() {
  document.getElementById('cat-form-title').textContent = 'Add Category';
  document.getElementById('admin-category-form').reset();
  document.getElementById('cat-edit-id').value = '';
  document.getElementById('cat-icon').value = 'fa-box';
  document.getElementById('cat-cancel-edit').classList.add('d-none');
}

async function saveCategoryForm(e) {
  e.preventDefault();
  const id = document.getElementById('cat-edit-id').value;
  const payload = {
    name: document.getElementById('cat-name').value.trim(),
    description: document.getElementById('cat-desc').value.trim(),
    icon: document.getElementById('cat-icon').value.trim() || 'fa-tag',
  };
  try {
    if (id) {
      await apiRequest(`/admin/categories/${id}`, { method: 'PUT', body: JSON.stringify(payload) });
      showToast('Category updated.', 'success');
    } else {
      await apiRequest('/admin/categories', { method: 'POST', body: JSON.stringify(payload) });
      showToast('Category created.', 'success');
    }
    resetCategoryForm();
    refreshAllAdminData();
  } catch (err) {
    showToast(err.message, 'error');
  }
}

window.deleteCategory = async function deleteCategory(id) {
  if (!confirm('Delete this category?')) return;
  try {
    await apiRequest(`/admin/categories/${id}`, { method: 'DELETE' });
    showToast('Category deleted.', 'info');
    refreshAllAdminData();
  } catch (err) {
    showToast(err.message, 'error');
  }
};

async function loadAdminProducts() {
  const res = await apiRequest('/admin/products?include_inactive=true');
  adminProducts = res.products || [];
  const tbody = document.getElementById('admin-products-tbody');

  tbody.innerHTML = adminProducts
    .map(
      (p) => `
      <tr class="${p.is_active ? '' : 'opacity-50'}">
        <td>
          <div class="d-flex align-items-center gap-2">
            <img src="${resolveImageUrl(p.image_url)}" alt="${escapeHtml(p.name)}" style="width:42px;height:42px;border-radius:8px;object-fit:cover;background:#f3f4f6;" />
            <div>
              <div class="fw-bold">${escapeHtml(p.name)}</div>
              <div class="text-muted" style="font-size:0.74rem">${p.is_featured ? 'Featured ' : ''}${p.is_special_offer ? 'Offer' : ''}</div>
            </div>
          </div>
        </td>
        <td><span class="badge bg-light text-dark border">${escapeHtml(p.sku)}</span></td>
        <td>${escapeHtml(p.category)}</td>
        <td class="fw-semibold">${formatMoney(p.price)}</td>
        <td>
          <div class="input-group input-group-sm">
            <input type="number" class="form-control" id="stock-input-${p.id}" value="${p.stock}" min="0" />
            <button class="btn btn-outline-primary" onclick="updateProductStockInline(${p.id})">Save</button>
          </div>
        </td>
        <td>
          ${
            !p.is_active
              ? '<span class="status-badge status-cancelled">Archived</span>'
              : p.stock <= 0
              ? '<span class="status-badge status-rejected">Out of Stock</span>'
              : p.stock <= 5
              ? '<span class="status-badge status-pending">Low Stock</span>'
              : '<span class="status-badge status-paid">In Stock</span>'
          }
        </td>
        <td class="text-end text-nowrap">
          <button class="btn btn-sm btn-outline-secondary me-1" onclick="openEditProduct(${p.id})"><i class="fa-regular fa-pen-to-square"></i></button>
          <button class="btn btn-sm btn-outline-danger" onclick="deleteAdminProduct(${p.id})"><i class="fa-regular fa-trash-can"></i></button>
        </td>
      </tr>
    `
    )
    .join('');
}

window.updateProductStockInline = async function updateProductStockInline(productId) {
  const input = document.getElementById(`stock-input-${productId}`);
  const stock = parseInt(input.value, 10);
  try {
    await apiRequest(`/admin/products/${productId}/stock`, {
      method: 'PATCH',
      body: JSON.stringify({ stock }),
    });
    showToast('Inventory updated.', 'success');
    refreshAllAdminData();
  } catch (err) {
    showToast(err.message, 'error');
  }
};

window.openEditProduct = function openEditProduct(productId) {
  const p = adminProducts.find((item) => item.id === productId);
  if (!p) return;
  populateCategorySelect();
  document.getElementById('productModalTitle').textContent = `Edit ${p.name}`;
  document.getElementById('prod-edit-id').value = p.id;
  document.getElementById('prod-sku').value = p.sku;
  document.getElementById('prod-sku').disabled = true;
  document.getElementById('prod-name').value = p.name;
  document.getElementById('prod-category').value = p.category_id;
  document.getElementById('prod-price').value = p.price;
  document.getElementById('prod-orig-price').value = p.original_price || '';
  document.getElementById('prod-stock').value = p.stock;
  document.getElementById('prod-image').value = p.image_url || '';
  document.getElementById('prod-desc').value = p.description || '';
  document.getElementById('prod-featured').checked = !!p.is_featured;
  document.getElementById('prod-trending').checked = !!p.is_trending;
  document.getElementById('prod-new').checked = !!p.is_new_arrival;
  document.getElementById('prod-offer').checked = !!p.is_special_offer;
  productModalInstance.show();
};

async function saveProductForm(e) {
  e.preventDefault();
  const editId = document.getElementById('prod-edit-id').value;
  const payload = {
    sku: document.getElementById('prod-sku').value.trim(),
    name: document.getElementById('prod-name').value.trim(),
    category_id: parseInt(document.getElementById('prod-category').value, 10),
    price: parseFloat(document.getElementById('prod-price').value),
    original_price: document.getElementById('prod-orig-price').value
      ? parseFloat(document.getElementById('prod-orig-price').value)
      : null,
    stock: parseInt(document.getElementById('prod-stock').value, 10),
    image_url: document.getElementById('prod-image').value.trim() || '/images/laptop.jpg',
    description: document.getElementById('prod-desc').value.trim(),
    is_featured: document.getElementById('prod-featured').checked,
    is_trending: document.getElementById('prod-trending').checked,
    is_new_arrival: document.getElementById('prod-new').checked,
    is_special_offer: document.getElementById('prod-offer').checked,
    is_active: true,
  };

  try {
    if (editId) {
      await apiRequest(`/admin/products/${editId}`, {
        method: 'PUT',
        body: JSON.stringify(payload),
      });
      showToast('Product updated.', 'success');
    } else {
      await apiRequest('/admin/products', {
        method: 'POST',
        body: JSON.stringify(payload),
      });
      showToast('Product created.', 'success');
    }
    productModalInstance.hide();
    refreshAllAdminData();
  } catch (err) {
    showToast(err.message, 'error');
  }
}

window.deleteAdminProduct = async function deleteAdminProduct(productId) {
  if (!confirm('Delete or archive this product?')) return;
  try {
    const res = await apiRequest(`/admin/products/${productId}`, { method: 'DELETE' });
    showToast(res.message || 'Product removed.', 'info');
    refreshAllAdminData();
  } catch (err) {
    showToast(err.message, 'error');
  }
};

async function loadAdminOrders() {
  const oStatus = document.getElementById('filter-order-status').value;
  const pStatus = document.getElementById('filter-payment-status').value;
  const res = await apiRequest(
    `/admin/orders?order_status=${encodeURIComponent(oStatus)}&payment_status=${encodeURIComponent(pStatus)}`
  );
  adminOrders = res.orders || [];
  const tbody = document.getElementById('admin-orders-tbody');

  tbody.innerHTML = adminOrders.length
    ? adminOrders
        .map(
          (o) => `
        <tr>
          <td class="fw-bold">${escapeHtml(o.order_code)}</td>
          <td>
            <div class="fw-semibold">${escapeHtml(o.customer_name)}</div>
            <div class="text-muted" style="font-size:0.75rem">${escapeHtml(o.customer_email)}</div>
          </td>
          <td>${o.item_count} item(s)</td>
          <td class="fw-bold">${formatMoney(o.total)}</td>
          <td>
            <select class="form-select form-select-sm" onchange="updateOrderStatusAdmin(${o.id}, this.value, '')">
              ${['pending', 'processing', 'shipped', 'delivered', 'cancelled']
                .map((st) => `<option value="${st}" ${o.order_status === st ? 'selected' : ''}>${st}</option>`)
                .join('')}
            </select>
          </td>
          <td>
            <select class="form-select form-select-sm" onchange="updateOrderStatusAdmin(${o.id}, '', this.value)">
              ${['pending', 'paid', 'failed', 'refunded']
                .map((pst) => `<option value="${pst}" ${o.payment_status === pst ? 'selected' : ''}>${pst}</option>`)
                .join('')}
            </select>
          </td>
          <td>
            ${o.stock_deducted ? '<span class="badge bg-success-subtle text-success">Deducted</span>' : '<span class="badge bg-secondary-subtle text-secondary">Not Deducted</span>'}
          </td>
          <td class="text-end">
            <button class="btn btn-sm btn-outline-primary" onclick="viewAdminOrderDetail(${o.id})">View</button>
          </td>
        </tr>
      `
        )
        .join('')
    : '<tr><td colspan="8" class="text-center text-muted py-4">No orders match filters.</td></tr>';
}

window.updateOrderStatusAdmin = async function updateOrderStatusAdmin(orderId, orderStatus, paymentStatus) {
  const payload = {};
  if (orderStatus) payload.order_status = orderStatus;
  if (paymentStatus) payload.payment_status = paymentStatus;
  try {
    await apiRequest(`/admin/orders/${orderId}/status`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    });
    showToast('Order updated successfully.', 'success');
    refreshAllAdminData();
  } catch (err) {
    showToast(err.message, 'error');
    loadAdminOrders();
  }
};

window.viewAdminOrderDetail = function viewAdminOrderDetail(orderId) {
  const o = adminOrders.find((ord) => ord.id === orderId);
  if (!o) return;
  const addr = o.shipping_address || {};
  document.getElementById('orderDetailModalTitle').textContent = `Order ${o.order_code}`;
  document.getElementById('orderDetailModalBody').innerHTML = `
    <div class="row g-3 small mb-3">
      <div class="col-md-6">
        <strong>Customer:</strong> ${escapeHtml(o.customer_name)}<br/>
        <strong>Email:</strong> ${escapeHtml(o.customer_email)}<br/>
        <strong>Phone:</strong> ${escapeHtml(o.customer_phone)}
      </div>
      <div class="col-md-6">
        <strong>Address:</strong> ${escapeHtml(addr.street_address || '')}, ${escapeHtml(addr.city || '')} ${escapeHtml(addr.state || '')} ${escapeHtml(addr.postal_code || '')}<br/>
        <strong>Payment Method:</strong> ${o.payment ? escapeHtml(o.payment.payment_method.toUpperCase()) : 'N/A'} (${o.payment ? escapeHtml(o.payment.transaction_ref) : ''})
      </div>
    </div>
    <table class="table table-sm table-bordered small">
      <thead class="table-light">
        <tr><th>SKU</th><th>Product</th><th>Price</th><th>Qty</th><th>Line Total</th></tr>
      </thead>
      <tbody>
        ${o.items
          .map(
            (i) => `
          <tr>
            <td>${escapeHtml(i.product_id)}</td>
            <td>${escapeHtml(i.product_name)}</td>
            <td>${formatMoney(i.unit_price)}</td>
            <td>${i.quantity}</td>
            <td class="fw-bold">${formatMoney(i.line_total)}</td>
          </tr>
        `
          )
          .join('')}
      </tbody>
    </table>
    <div class="text-end small">
      <div>Subtotal: <strong>${formatMoney(o.subtotal)}</strong></div>
      <div class="text-success">Discount: <strong>-${formatMoney(o.discount)}</strong></div>
      <div>Shipping: <strong>${formatMoney(o.shipping)}</strong></div>
      <div class="fs-5 fw-bold text-primary mt-1">Total: ${formatMoney(o.total)}</div>
    </div>
  `;
  orderDetailModalInstance.show();
};

async function loadAdminCustomers() {
  const res = await apiRequest('/admin/customers');
  const tbody = document.getElementById('admin-customers-tbody');
  tbody.innerHTML = (res.customers || [])
    .map(
      (c) => `
      <tr>
        <td class="fw-semibold">${escapeHtml(c.name)}</td>
        <td>${escapeHtml(c.email)}</td>
        <td>${escapeHtml(c.phone || '—')}</td>
        <td>${c.order_count}</td>
        <td>${c.paid_order_count}</td>
        <td class="fw-bold text-success">${formatMoney(c.total_spent)}</td>
      </tr>
    `
    )
    .join('');
}

async function loadAdminReports() {
  const res = await apiRequest('/admin/reports');
  const r = res.report;
  const wrap = document.getElementById('admin-reports-container');

  wrap.innerHTML = `
    <div class="row g-3 mb-4">
      <div class="col-md-4 col-lg-2"><div class="stat-card"><div class="small text-muted">Total Orders</div><div class="h4 fw-bold mb-0">${r.total_orders}</div></div></div>
      <div class="col-md-4 col-lg-2"><div class="stat-card"><div class="small text-muted">Paid Orders</div><div class="h4 fw-bold text-success mb-0">${r.paid_orders_count}</div></div></div>
      <div class="col-md-4 col-lg-2"><div class="stat-card"><div class="small text-muted">Pending Orders</div><div class="h4 fw-bold text-warning mb-0">${r.pending_orders_count}</div></div></div>
      <div class="col-md-4 col-lg-2"><div class="stat-card"><div class="small text-muted">Total Revenue</div><div class="h4 fw-bold text-primary mb-0">${formatMoney(r.total_revenue)}</div></div></div>
      <div class="col-md-4 col-lg-2"><div class="stat-card"><div class="small text-muted">Discounts Given</div><div class="h4 fw-bold mb-0">${formatMoney(r.total_discount)}</div></div></div>
      <div class="col-md-4 col-lg-2"><div class="stat-card"><div class="small text-muted">Shipping Collected</div><div class="h4 fw-bold mb-0">${formatMoney(r.total_shipping)}</div></div></div>
    </div>

    <div class="row g-4 mb-4">
      <div class="col-md-6">
        <div class="surface-panel p-4 h-100">
          <h5 class="fw-bold mb-3">Highlights (Python Report Engine)</h5>
          <ul class="list-group list-group-flush small">
            <li class="list-group-item d-flex justify-content-between px-0"><span>Top Customer</span><strong>${escapeHtml(r.top_customer)}</strong></li>
            <li class="list-group-item d-flex justify-content-between px-0"><span>Top-Selling Product(s)</span><strong>${escapeHtml(r.top_product)}</strong></li>
            <li class="list-group-item d-flex justify-content-between px-0"><span>Rejected Orders</span><strong>${r.rejected_orders_count}</strong></li>
            <li class="list-group-item d-flex justify-content-between px-0"><span>Active Categories</span><strong>${escapeHtml((r.categories || []).join(', '))}</strong></li>
          </ul>
        </div>
      </div>

      <div class="col-md-6">
        <div class="surface-panel p-4 h-100">
          <h5 class="fw-bold mb-3">Low-Stock Products (&le; 5 units)</h5>
          ${
            r.low_stock_details && r.low_stock_details.length
              ? r.low_stock_details
                  .map(
                    (p) => `
                <div class="d-flex justify-content-between py-2 border-bottom small">
                  <span><strong>${escapeHtml(p.name)}</strong> (${escapeHtml(p.sku)})</span>
                  <span class="badge bg-danger-subtle text-danger">${p.stock} remaining</span>
                </div>
              `
                  )
                  .join('')
              : '<p class="text-muted small mb-0">No low-stock products.</p>'
          }
        </div>
      </div>
    </div>

    <div class="row g-4">
      <div class="col-lg-6">
        <div class="surface-panel p-4">
          <h5 class="fw-bold mb-3">Top-Selling Products (Paid Orders)</h5>
          <table class="table table-sm align-middle small mb-0">
            <thead class="table-light"><tr><th>SKU</th><th>Product</th><th>Units Sold</th><th>Est. Gross</th></tr></thead>
            <tbody>
              ${
                r.sorted_products.length
                  ? r.sorted_products
                      .map(
                        (sp) => `
                    <tr>
                      <td>${escapeHtml(sp.product_id)}</td>
                      <td class="fw-semibold">${escapeHtml(sp.name)}</td>
                      <td>${sp.units_sold}</td>
                      <td>${formatMoney(sp.revenue)}</td>
                    </tr>
                  `
                      )
                      .join('')
                  : '<tr><td colspan="4" class="text-muted text-center">No sales yet.</td></tr>'
              }
            </tbody>
          </table>
        </div>
      </div>
      <div class="col-lg-6">
        <div class="surface-panel p-4">
          <h5 class="fw-bold mb-3">Top Customers (Paid Orders)</h5>
          <table class="table table-sm align-middle small mb-0">
            <thead class="table-light"><tr><th>Customer</th><th>Total Spent</th></tr></thead>
            <tbody>
              ${
                r.sorted_customers.length
                  ? r.sorted_customers
                      .map(
                        (sc) => `
                    <tr>
                      <td class="fw-semibold">${escapeHtml(sc.customer)}</td>
                      <td class="fw-bold text-success">${formatMoney(sc.total_spent)}</td>
                    </tr>
                  `
                      )
                      .join('')
                  : '<tr><td colspan="2" class="text-muted text-center">No paid customer sales yet.</td></tr>'
              }
            </tbody>
          </table>
        </div>
      </div>
    </div>
  `;
}
