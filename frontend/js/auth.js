/**
 * Authentication pages controller (login, register, profile).
 */
document.addEventListener('DOMContentLoaded', () => {
  const loginForm = document.getElementById('login-form');
  const registerForm = document.getElementById('register-form');
  const profileForm = document.getElementById('profile-form');

  if (loginForm) {
    renderSiteChrome('');
    const errorBox = document.getElementById('login-error');

    // Demo autofill buttons
    document.querySelectorAll('[data-demo-email]').forEach((btn) => {
      btn.addEventListener('click', () => {
        document.getElementById('login-email').value = btn.dataset.demoEmail;
        document.getElementById('login-password').value = btn.dataset.demoPassword;
      });
    });

    loginForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      errorBox.classList.add('d-none');
      const email = document.getElementById('login-email').value.trim();
      const password = document.getElementById('login-password').value;

      try {
        const res = await apiRequest('/auth/login', {
          method: 'POST',
          body: JSON.stringify({ email, password }),
        });
        setAuthSession(res.token, res.user);
        showToast(`Welcome back, ${res.user.name}!`, 'success');
        const params = new URLSearchParams(window.location.search);
        const nextUrl =
          params.get('next') || (res.user.role === 'admin' ? '/admin/' : '/index.html');
        setTimeout(() => {
          window.location.href = nextUrl;
        }, 450);
      } catch (err) {
        errorBox.textContent = err.message;
        errorBox.classList.remove('d-none');
      }
    });
  }

  if (registerForm) {
    renderSiteChrome('');
    const errorBox = document.getElementById('register-error');

    registerForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      errorBox.classList.add('d-none');
      const name = document.getElementById('reg-name').value.trim();
      const email = document.getElementById('reg-email').value.trim();
      const phone = document.getElementById('reg-phone').value.trim();
      const password = document.getElementById('reg-password').value;
      const confirm = document.getElementById('reg-confirm').value;

      if (password !== confirm) {
        errorBox.textContent = 'Passwords do not match.';
        errorBox.classList.remove('d-none');
        return;
      }

      try {
        const res = await apiRequest('/auth/register', {
          method: 'POST',
          body: JSON.stringify({ name, email, phone, password }),
        });
        setAuthSession(res.token, res.user);
        showToast('Account created successfully!', 'success');
        setTimeout(() => {
          window.location.href = '/index.html';
        }, 500);
      } catch (err) {
        errorBox.textContent = err.message;
        errorBox.classList.remove('d-none');
      }
    });
  }

  if (profileForm) {
    renderSiteChrome('');
    const user = getStoredUser();
    if (!user || !getToken()) {
      window.location.href = '/login.html?next=/profile.html';
      return;
    }

    async function loadProfile() {
      try {
        const res = await apiRequest('/auth/me');
        setAuthSession(getToken(), res.user);
        document.getElementById('profile-name').value = res.user.name;
        document.getElementById('profile-email').value = res.user.email;
        document.getElementById('profile-phone').value = res.user.phone || '';
        document.getElementById('profile-role-badge').textContent = res.user.role.toUpperCase();

        const addrList = document.getElementById('saved-addresses-list');
        if (!res.addresses.length) {
          addrList.innerHTML = '<p class="text-muted small mb-0">No saved addresses yet.</p>';
        } else {
          addrList.innerHTML = res.addresses
            .map(
              (a) => `
              <div class="border rounded-3 p-3 d-flex justify-content-between align-items-start">
                <div>
                  <div class="fw-semibold">${escapeHtml(a.full_name)} ${
                a.is_default ? '<span class="badge bg-primary ms-1">Default</span>' : ''
              }</div>
                  <div class="small text-muted">${escapeHtml(a.street_address)}, ${escapeHtml(a.city)} ${escapeHtml(a.state)} ${escapeHtml(a.postal_code)}</div>
                  <div class="small text-muted">${escapeHtml(a.country)} &middot; ${escapeHtml(a.phone)}</div>
                </div>
                <button class="btn btn-sm btn-outline-danger" onclick="deleteSavedAddress(${a.id})">
                  <i class="fa-regular fa-trash-can"></i>
                </button>
              </div>
            `
            )
            .join('');
        }
      } catch (err) {
        if (err.status === 401) {
          clearAuthSession();
          window.location.href = '/login.html?next=/profile.html';
        }
      }
    }

    window.deleteSavedAddress = async (id) => {
      try {
        await apiRequest(`/auth/addresses/${id}`, { method: 'DELETE' });
        showToast('Address removed.', 'info');
        loadProfile();
      } catch (err) {
        showToast(err.message, 'error');
      }
    };

    profileForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const payload = {
        name: document.getElementById('profile-name').value.trim(),
        phone: document.getElementById('profile-phone').value.trim(),
      };
      const curPw = document.getElementById('profile-current-password').value;
      const newPw = document.getElementById('profile-new-password').value;
      if (newPw) {
        payload.current_password = curPw;
        payload.new_password = newPw;
      }

      try {
        const res = await apiRequest('/auth/me', {
          method: 'PUT',
          body: JSON.stringify(payload),
        });
        setAuthSession(getToken(), res.user);
        renderSiteChrome('');
        document.getElementById('profile-current-password').value = '';
        document.getElementById('profile-new-password').value = '';
        showToast('Profile updated.', 'success');
      } catch (err) {
        showToast(err.message, 'error');
      }
    });

    const addrForm = document.getElementById('add-address-form');
    if (addrForm) {
      addrForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        try {
          await apiRequest('/auth/addresses', {
            method: 'POST',
            body: JSON.stringify({
              full_name: document.getElementById('addr-name').value.trim(),
              phone: document.getElementById('addr-phone').value.trim(),
              street_address: document.getElementById('addr-street').value.trim(),
              city: document.getElementById('addr-city').value.trim(),
              state: document.getElementById('addr-state').value.trim(),
              postal_code: document.getElementById('addr-zip').value.trim(),
              country: document.getElementById('addr-country').value.trim() || 'United States',
              is_default: document.getElementById('addr-default').checked,
            }),
          });
          addrForm.reset();
          showToast('Address saved.', 'success');
          loadProfile();
        } catch (err) {
          showToast(err.message, 'error');
        }
      });
    }

    loadProfile();
  }
});
