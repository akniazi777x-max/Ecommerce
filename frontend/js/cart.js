/**
 * Persistent Shopping Cart manager (localStorage + backend pricing integration).
 */
window.NovaCart = (() => {
  const CART_KEY = 'novatech_cart_v1';
  let productCache = {};

  function getItems() {
    try {
      const raw = localStorage.getItem(CART_KEY);
      const parsed = raw ? JSON.parse(raw) : [];
      return Array.isArray(parsed) ? parsed : [];
    } catch {
      return [];
    }
  }

  function saveItems(items) {
    localStorage.setItem(CART_KEY, JSON.stringify(items));
    updateBadge();
  }

  function getTotalQuantity() {
    return getItems().reduce((sum, item) => sum + Number(item.quantity || 0), 0);
  }

  function updateBadge() {
    const badge = document.getElementById('nav-cart-count');
    if (badge) {
      badge.textContent = getTotalQuantity();
    }
  }

  function cacheProducts(products) {
    (products || []).forEach((p) => {
      if (p && p.sku) productCache[p.sku] = p;
    });
  }

  async function resolveProduct(sku) {
    if (productCache[sku]) return productCache[sku];
    const data = await apiRequest(`/products/${encodeURIComponent(sku)}`);
    if (data.product) {
      productCache[data.product.sku] = data.product;
      return data.product;
    }
    throw new Error('Product not found');
  }

  async function addItem(sku, quantity = 1) {
    const qty = Math.max(1, parseInt(quantity, 10) || 1);
    const product = await resolveProduct(sku);

    if (product.stock <= 0) {
      showToast(`${product.name} is currently out of stock.`, 'error');
      return false;
    }

    const items = getItems();
    const existing = items.find((i) => i.product_id === product.sku);
    const desiredTotal = (existing ? existing.quantity : 0) + qty;

    if (desiredTotal > product.stock) {
      showToast(
        `Only ${product.stock} unit(s) of ${product.name} available in stock.`,
        'error'
      );
      return false;
    }

    if (existing) {
      existing.quantity = desiredTotal;
      existing.price = product.price;
      existing.name = product.name;
      existing.image_url = product.image_url;
      existing.stock = product.stock;
      existing.category = product.category;
    } else {
      items.push({
        product_id: product.sku,
        sku: product.sku,
        name: product.name,
        price: product.price,
        image_url: product.image_url,
        category: product.category,
        stock: product.stock,
        quantity: qty,
      });
    }

    saveItems(items);
    showToast(`Added ${qty} x ${product.name} to cart.`, 'success');
    return true;
  }

  async function addFromCard(sku) {
    try {
      await addItem(sku, 1);
    } catch (err) {
      showToast(err.message || 'Could not add item to cart.', 'error');
    }
  }

  function updateQuantity(sku, newQty) {
    const qty = parseInt(newQty, 10);
    const items = getItems();
    const idx = items.findIndex((i) => i.product_id === sku);
    if (idx === -1) return;

    if (isNaN(qty) || qty <= 0) {
      items.splice(idx, 1);
      saveItems(items);
      return;
    }

    const maxStock = items[idx].stock || 999;
    if (qty > maxStock) {
      showToast(`Maximum available stock is ${maxStock}.`, 'error');
      items[idx].quantity = maxStock;
    } else {
      items[idx].quantity = qty;
    }
    saveItems(items);
  }

  function removeItem(sku) {
    const items = getItems().filter((i) => i.product_id !== sku);
    saveItems(items);
    showToast('Item removed from cart.', 'info');
  }

  function clear() {
    saveItems([]);
  }

  async function fetchPreview() {
    const items = getItems();
    if (!items.length) {
      return {
        valid: false,
        subtotal: 0,
        discount: 0,
        discount_rate: 0,
        shipping: 0,
        total: 0,
        amount_to_free_shipping: 500,
      };
    }
    return apiRequest('/cart/preview', {
      method: 'POST',
      body: JSON.stringify({
        items: items.map((i) => ({ product_id: i.product_id, quantity: i.quantity })),
      }),
    });
  }

  return {
    getItems,
    getTotalQuantity,
    updateBadge,
    cacheProducts,
    addItem,
    addFromCard,
    updateQuantity,
    removeItem,
    clear,
    fetchPreview,
  };
})();
