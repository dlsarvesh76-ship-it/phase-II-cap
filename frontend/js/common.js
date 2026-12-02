/**
 * Policy Info Website for Banking Clients
 * Shared Utilities & UI Helper Module (common.js)
 */

// Global session helper functions
function getToken() {
  return localStorage.getItem('auth_token');
}

function getUser() {
  const userStr = localStorage.getItem('user_info');
  try {
    return userStr ? JSON.parse(userStr) : null;
  } catch (e) {
    return null;
  }
}

function setSession(token, user) {
  if (token) localStorage.setItem('auth_token', token);
  if (user) localStorage.setItem('user_info', JSON.stringify(user));
}

function clearSession() {
  localStorage.removeItem('auth_token');
  localStorage.removeItem('user_info');
}

function isAuthenticated() {
  return Boolean(getToken() && getUser());
}

/**
 * Route protection guard
 * @param {Array<string>} allowedRoles - e.g. ['client'], ['employee'], ['admin']
 */
function requireAuth(allowedRoles = []) {
  if (!isAuthenticated()) {
    let redirect = '/login.html';
    if (window.location.pathname.includes('/employee/')) redirect = '/employee/login.html';
    else if (window.location.pathname.includes('/admin/')) redirect = '/admin/login.html';
    window.location.href = redirect;
    return false;
  }

  const user = getUser();
  if (allowedRoles.length > 0 && !allowedRoles.includes(user.role)) {
    showAlert('Access denied: You do not have permissions for this portal.', 'danger', 'Unauthorized');
    setTimeout(() => {
      if (user.role === 'client') window.location.href = '/client/dashboard.html';
      else if (user.role === 'employee') window.location.href = '/employee/dashboard.html';
      else if (user.role === 'admin') window.location.href = '/admin/dashboard.html';
      else window.location.href = '/index.html';
    }, 1500);
    return false;
  }
  return true;
}

/**
 * Global Logout action
 */
async function logout() {
  const user = getUser();
  try {
    if (window.api && window.api.auth) {
      await window.api.auth.logout();
    }
  } catch (e) {
    console.warn('Logout API error:', e);
  } finally {
    const role = user ? user.role : 'client';
    clearSession();
    if (role === 'employee') window.location.href = '/employee/login.html';
    else if (role === 'admin') window.location.href = '/admin/login.html';
    else window.location.href = '/login.html';
  }
}

/**
 * Show Modern Bootstrap Toast Alert
 * @param {string} message - Message text
 * @param {'success'|'danger'|'warning'|'info'} type - Toast theme type
 * @param {string} [title] - Optional toast title
 */
function showAlert(message, type = 'info', title = null) {
  let container = document.getElementById('toast-container');
  if (!container) {
    container = document.createElement('div');
    container.id = 'toast-container';
    container.className = 'toast-container position-fixed top-0 end-0 p-3';
    container.style.zIndex = '1095';
    document.body.appendChild(container);
  }

  const icons = {
    success: 'bi-check-circle-fill text-success',
    danger: 'bi-exclamation-octagon-fill text-danger',
    warning: 'bi-exclamation-triangle-fill text-warning',
    info: 'bi-info-circle-fill text-primary'
  };

  const defaultTitles = {
    success: 'Success',
    danger: 'Error',
    warning: 'Notice',
    info: 'Information'
  };

  const toastId = 'toast-' + Date.now();
  const toastHtml = `
    <div id="${toastId}" class="toast banking-toast shadow-lg mb-2" role="alert" aria-live="assertive" aria-atomic="true">
      <div class="toast-header">
        <i class="bi ${icons[type] || icons.info} me-2 fs-5"></i>
        <strong class="me-auto text-dark">${title || defaultTitles[type] || 'Notice'}</strong>
        <small class="text-muted">just now</small>
        <button type="button" class="btn-close" data-bs-dismiss="toast" aria-label="Close"></button>
      </div>
      <div class="toast-body fs-6">
        ${sanitizeHtml(message)}
      </div>
    </div>
  `;

  container.insertAdjacentHTML('beforeend', toastHtml);
  const toastElement = document.getElementById(toastId);
  if (window.bootstrap && window.bootstrap.Toast) {
    const bsToast = new window.bootstrap.Toast(toastElement, { delay: 4500 });
    bsToast.show();
    toastElement.addEventListener('hidden.bs.toast', () => toastElement.remove());
  } else {
    setTimeout(() => toastElement.remove(), 4500);
  }
}

/**
 * Format Currency (e.g. ₹ 50,000 or $ 50,000)
 */
function formatCurrency(amount) {
  if (amount === null || amount === undefined || isNaN(amount)) return 'N/A';
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0
  }).format(amount);
}

/**
 * Format Date String
 */
function formatDate(dateString) {
  if (!dateString) return 'N/A';
  try {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-GB', {
      day: 'numeric',
      month: 'short',
      year: 'numeric'
    });
  } catch (e) {
    return dateString;
  }
}

/**
 * Render Star Rating HTML
 */
function renderStarRating(rating, maxStars = 5) {
  const numRating = parseFloat(rating) || 0;
  let html = '<span class="star-rating d-inline-flex align-items-center gap-1">';
  for (let i = 1; i <= maxStars; i++) {
    if (numRating >= i) {
      html += '<i class="bi bi-star-fill text-warning"></i>';
    } else if (numRating >= i - 0.5) {
      html += '<i class="bi bi-star-half text-warning"></i>';
    } else {
      html += '<i class="bi bi-star text-muted opacity-50"></i>';
    }
  }
  html += ` <strong class="ms-1 text-dark fs-6">${numRating.toFixed(1)}</strong></span>`;
  return html;
}

/**
 * HTML Sanitizer
 */
function sanitizeHtml(str) {
  if (str === null || str === undefined) return '';
  const temp = document.createElement('div');
  temp.textContent = String(str);
  return temp.innerHTML;
}

/**
 * Setup Dashboard Header & Sidebar
 */
function setupDashboardLayout(role) {
  const user = getUser();
  if (user) {
    const nameEls = document.querySelectorAll('.display-user-name');
    nameEls.forEach(el => el.textContent = user.full_name || user.email || 'User');
    
    const roleEls = document.querySelectorAll('.display-user-role');
    roleEls.forEach(el => el.textContent = (user.role || role).toUpperCase());

    const avatarEls = document.querySelectorAll('.display-user-avatar');
    avatarEls.forEach(el => {
      const name = user.full_name || 'U';
      el.textContent = name.charAt(0).toUpperCase();
    });

    if (user.bank_name) {
      const bankEls = document.querySelectorAll('.display-bank-name');
      bankEls.forEach(el => el.textContent = user.bank_name);
    }
  }

  // Active Link Highlight
  const currentPath = window.location.pathname.toLowerCase();
  const navLinks = document.querySelectorAll('.sidebar-menu .menu-link, .navbar-nav .nav-link');
  navLinks.forEach(link => {
    const href = link.getAttribute('href');
    if (href && currentPath.endsWith(href.toLowerCase().replace(/^\//, ''))) {
      link.classList.add('active');
    }
  });

  // Mobile Sidebar Toggle
  const toggleBtn = document.getElementById('sidebar-toggle-btn');
  const sidebar = document.querySelector('.dashboard-sidebar');
  let backdrop = document.querySelector('.sidebar-backdrop');

  if (toggleBtn && sidebar) {
    if (!backdrop) {
      backdrop = document.createElement('div');
      backdrop.className = 'sidebar-backdrop';
      document.body.appendChild(backdrop);
    }

    toggleBtn.addEventListener('click', () => {
      sidebar.classList.toggle('show');
      backdrop.classList.toggle('show');
    });

    backdrop.addEventListener('click', () => {
      sidebar.classList.remove('show');
      backdrop.classList.remove('show');
    });
  }
}

// Export to window
window.getToken = getToken;
window.getUser = getUser;
window.setSession = setSession;
window.clearSession = clearSession;
window.isAuthenticated = isAuthenticated;
window.requireAuth = requireAuth;
window.logout = logout;
window.showAlert = showAlert;
window.formatCurrency = formatCurrency;
window.formatDate = formatDate;
window.renderStarRating = renderStarRating;
window.sanitizeHtml = sanitizeHtml;
window.setupDashboardLayout = setupDashboardLayout;
