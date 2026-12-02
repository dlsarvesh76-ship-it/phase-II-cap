/**
 * Policy Info Website for Banking Clients
 * Policy Catalog, Details & Comparison Controller (policies.js)
 */

let comparisonList = [];
let currentFilterState = {
  keyword: '',
  bank: '',
  policy_type: '',
  min_rate: '',
  max_rate: '',
  sort_by: 'rating_desc',
  page: 1,
  limit: 9
};

document.addEventListener('DOMContentLoaded', () => {
  const isCatalogPage = document.getElementById('policies-grid');
  const isDetailsPage = document.getElementById('policy-details-container');

  if (isCatalogPage) {
    initPolicyCatalog();
  }

  if (isDetailsPage) {
    initPolicyDetails();
  }
});

/**
 * Initialize Policy Search & Catalog
 */
function initPolicyCatalog() {
  const searchInput = document.getElementById('search-keyword');
  const bankFilter = document.getElementById('filter-bank');
  const typeFilter = document.getElementById('filter-type');
  const sortFilter = document.getElementById('filter-sort');
  const filterForm = document.getElementById('policy-filter-form');
  const resetBtn = document.getElementById('filter-reset-btn');

  // Debounced search
  let debounceTimeout;
  if (searchInput) {
    searchInput.addEventListener('input', (e) => {
      clearTimeout(debounceTimeout);
      debounceTimeout = setTimeout(() => {
        currentFilterState.keyword = e.target.value.trim();
        currentFilterState.page = 1;
        fetchAndRenderPolicies();
      }, 350);
    });
  }

  if (filterForm) {
    filterForm.addEventListener('change', () => {
      if (bankFilter) currentFilterState.bank = bankFilter.value;
      if (typeFilter) currentFilterState.policy_type = typeFilter.value;
      if (sortFilter) currentFilterState.sort_by = sortFilter.value;
      const minRateEl = document.getElementById('filter-min-rate');
      const maxRateEl = document.getElementById('filter-max-rate');
      if (minRateEl) currentFilterState.min_rate = minRateEl.value;
      if (maxRateEl) currentFilterState.max_rate = maxRateEl.value;

      currentFilterState.page = 1;
      fetchAndRenderPolicies();
    });
  }

  if (resetBtn) {
    resetBtn.addEventListener('click', () => {
      if (filterForm) filterForm.reset();
      currentFilterState = {
        keyword: '',
        bank: '',
        policy_type: '',
        min_rate: '',
        max_rate: '',
        sort_by: 'rating_desc',
        page: 1,
        limit: 9
      };
      fetchAndRenderPolicies();
    });
  }

  // Populate Bank and Type dropdowns if banks API is available
  loadFilterOptions();

  // Initial Fetch
  fetchAndRenderPolicies();
}

/**
 * Load unique filter choices
 */
async function loadFilterOptions() {
  try {
    const bankSelect = document.getElementById('filter-bank');
    if (!bankSelect) return;
    const res = await (window.api.policies.getBanks ? window.api.policies.getBanks() : window.api.admin.getBanks());
    if (res && res.success && res.data && Array.isArray(res.data)) {
      const existingVals = Array.from(bankSelect.options).map(o => o.value);
      res.data.forEach(bank => {
        const bName = bank.bank_name || bank.name;
        if (bName && !existingVals.includes(bName)) {
          const opt = document.createElement('option');
          opt.value = bName;
          opt.textContent = bName;
          bankSelect.appendChild(opt);
        }
      });
    }
  } catch (e) {
    // Non-fatal if banks API is unavailable
  }
}

/**
 * Fetch Policies from Backend
 */
async function fetchAndRenderPolicies() {
  const container = document.getElementById('policies-grid');
  const countDisplay = document.getElementById('policy-count-display');
  const paginationContainer = document.getElementById('pagination-container');

  if (!container) return;

  container.innerHTML = `
    <div class="col-12 text-center py-5">
      <div class="spinner-border text-primary" role="status"></div>
      <p class="mt-2 text-muted">Loading banking policies...</p>
    </div>
  `;

  // Clean params
  const params = {};
  for (const [key, val] of Object.entries(currentFilterState)) {
    if (val !== '' && val !== null && val !== undefined) {
      params[key] = val;
    }
  }

  try {
    const response = await window.api.policies.search(params);

    if (response && response.success && response.data) {
      const { policies, pagination } = response.data;

      if (countDisplay) {
        countDisplay.textContent = `${pagination ? pagination.total : policies.length} policies found`;
      }

      if (!policies || policies.length === 0) {
        container.innerHTML = `
          <div class="col-12 text-center py-5">
            <i class="bi bi-search text-muted fs-1 mb-3 d-block"></i>
            <h5 class="text-secondary">No matching policies found</h5>
            <p class="text-muted">Try adjusting your filters or search keywords.</p>
          </div>
        `;
        if (paginationContainer) paginationContainer.innerHTML = '';
        return;
      }

      container.innerHTML = policies.map(policy => renderPolicyCard(policy)).join('');
      attachPolicyCardListeners();

      if (paginationContainer && pagination) {
        renderPagination(pagination);
      }
    } else {
      container.innerHTML = `
        <div class="col-12 alert alert-danger">
          ${response ? response.message : 'Unable to fetch policies from the server.'}
        </div>
      `;
    }
  } catch (err) {
    console.error('Policy fetch error:', err);
    container.innerHTML = `
      <div class="col-12 alert alert-danger">
        A network error occurred while connecting to the backend.
      </div>
    `;
  }
}

/**
 * Render Single Policy Card HTML
 */
function renderPolicyCard(policy) {
  const isCompared = comparisonList.includes(Number(policy.policy_id));
  const tenureYears = policy.tenure_months ? (policy.tenure_months / 12).toFixed(1) : 'N/A';
  const minVal = policy.min_investment ?? policy.min_amount;
  const maxVal = policy.max_investment ?? policy.max_amount;
  const minStr = minVal && Number(minVal) > 0 ? formatCurrency(minVal) : null;
  const maxStr = maxVal && Number(maxVal) > 0 ? formatCurrency(maxVal) : null;
  const rangeDisplay = minStr && maxStr ? `${minStr} - ${maxStr}` : (minStr || maxStr || 'Flexible terms');

  return `
    <div class="col-md-6 col-lg-4 mb-4">
      <div class="banking-card policy-card p-3 d-flex flex-column h-100 shadow-sm border-0">
        <div class="d-flex justify-content-between align-items-center mb-2">
          <span class="badge-type">${sanitizeHtml(policy.policy_type || 'Banking Policy')}</span>
          <span class="interest-badge">${policy.interest_rate !== undefined ? policy.interest_rate + '%' : 'Flexible'}</span>
        </div>
        
        <h5 class="fw-bold mb-1 text-dark" title="${sanitizeHtml(policy.policy_name)}">
          ${sanitizeHtml(policy.policy_name)}
        </h5>
        <div class="text-muted small mb-2 d-flex align-items-center gap-1">
          <i class="bi bi-bank text-primary"></i>
          <span class="fw-semibold">${sanitizeHtml(policy.bank_name || 'Commercial Bank')}</span>
        </div>

        <div class="mb-3">
          ${renderStarRating(policy.average_rating || 0)}
        </div>

        <div class="bg-light p-2.5 rounded mb-3 small">
          <div class="d-flex justify-content-between align-items-center mb-1">
            <span class="text-secondary fw-medium">Tenure:</span>
            <strong class="text-dark">${policy.tenure_months || 0} Months (${tenureYears} yrs)</strong>
          </div>
          <div class="d-flex justify-content-between align-items-center">
            <span class="text-secondary fw-medium">Min/Max:</span>
            <span class="fw-semibold text-truncate ms-2" style="max-width: 170px;" title="${rangeDisplay}">${rangeDisplay}</span>
          </div>
        </div>

        <div class="mt-auto pt-2 border-top">
          <div class="form-check mb-2.5 small">
            <input class="form-check-input compare-checkbox" type="checkbox" 
                   value="${policy.policy_id}" 
                   data-name="${sanitizeHtml(policy.policy_name)}"
                   id="compare-${policy.policy_id}" ${isCompared ? 'checked' : ''}>
            <label class="form-check-label text-muted user-select-none" for="compare-${policy.policy_id}">
              Add to comparison
            </label>
          </div>
          
          <div class="d-flex gap-2">
            <a href="/client/policy-details.html?id=${policy.policy_id}" class="btn btn-outline-primary btn-sm flex-fill fw-semibold">
              <i class="bi bi-info-circle me-1"></i> Details
            </a>
            <button class="btn btn-primary btn-sm flex-fill btn-select-policy fw-semibold" data-id="${policy.policy_id}" data-name="${sanitizeHtml(policy.policy_name)}">
              <i class="bi bi-bookmark-check me-1"></i> Select
            </button>
          </div>
        </div>
      </div>
    </div>
  `;
}

/**
 * Policy Card Event Handlers
 */
function attachPolicyCardListeners() {
  // Compare checkboxes
  document.querySelectorAll('.compare-checkbox').forEach(cb => {
    cb.addEventListener('change', (e) => {
      const id = Number(e.target.value);
      if (e.target.checked) {
        if (comparisonList.length >= 4) {
          showAlert('You can compare a maximum of 4 policies at once.', 'warning');
          e.target.checked = false;
          return;
        }
        if (!comparisonList.includes(id)) comparisonList.push(id);
      } else {
        comparisonList = comparisonList.filter(item => item !== id);
      }
      updateComparisonBar();
    });
  });

  // Select Policy buttons
  document.querySelectorAll('.btn-select-policy').forEach(btn => {
    btn.addEventListener('click', () => {
      const id = btn.getAttribute('data-id');
      const name = btn.getAttribute('data-name');
      promptPolicySelection(id, name);
    });
  });
}

/**
 * Handle Prompt for Policy Selection
 */
async function promptPolicySelection(policyId, policyName) {
  if (!isAuthenticated()) {
    showAlert('Please login with your client account to select and enroll in policies.', 'warning');
    setTimeout(() => { window.location.href = '/login.html'; }, 1500);
    return;
  }

  const notes = prompt(`Enroll in "${policyName}":\nEnter any optional notes or requirements:`, '');
  if (notes === null) return; // cancelled

  try {
    const res = await window.api.policies.select(policyId, notes);
    if (res && res.success) {
      showAlert(`Successfully enrolled in "${policyName}". Added to your portfolio!`, 'success', 'Enrollment Confirmed');
    } else {
      showAlert(res ? res.message : 'Unable to complete selection.', 'danger');
    }
  } catch (e) {
    showAlert('Error submitting enrollment request.', 'danger');
  }
}

/**
 * Comparison Drawer Bar & Modal
 */
function updateComparisonBar() {
  let bar = document.getElementById('comparison-floating-bar');
  if (!bar) {
    bar = document.createElement('div');
    bar.id = 'comparison-floating-bar';
    bar.className = 'comparison-bar';
    document.body.appendChild(bar);
  }

  if (comparisonList.length === 0) {
    bar.classList.remove('show');
    return;
  }

  bar.innerHTML = `
    <div class="container d-flex align-items-center justify-content-between">
      <div>
        <i class="bi bi-layers-half text-warning me-2 fs-5"></i>
        <strong>${comparisonList.length}</strong> ${comparisonList.length === 1 ? 'policy' : 'policies'} selected for comparison
        <span class="text-muted small ms-2 d-none d-md-inline">(Select up to 4 policies)</span>
      </div>
      <div class="d-flex gap-2">
        <button class="btn btn-outline-light btn-sm" id="btn-clear-comparison">Clear All</button>
        <button class="btn btn-accent btn-sm" id="btn-trigger-compare" ${comparisonList.length < 2 ? 'disabled' : ''}>
          <i class="bi bi-arrow-left-right me-1"></i> Compare Now
        </button>
      </div>
    </div>
  `;

  bar.classList.add('show');

  document.getElementById('btn-clear-comparison').addEventListener('click', () => {
    comparisonList = [];
    document.querySelectorAll('.compare-checkbox').forEach(cb => cb.checked = false);
    updateComparisonBar();
  });

  const triggerBtn = document.getElementById('btn-trigger-compare');
  if (triggerBtn) {
    triggerBtn.addEventListener('click', showComparisonModal);
  }
}

/**
 * Display Comparison Matrix in a Modal
 */
async function showComparisonModal() {
  if (comparisonList.length < 2) {
    showAlert('Please select at least 2 policies to compare.', 'warning');
    return;
  }

  let modalEl = document.getElementById('comparisonModal');
  if (!modalEl) {
    modalEl = document.createElement('div');
    modalEl.id = 'comparisonModal';
    modalEl.className = 'modal fade';
    modalEl.tabIndex = -1;
    document.body.appendChild(modalEl);
  }

  modalEl.innerHTML = `
    <div class="modal-dialog modal-xl modal-dialog-centered modal-dialog-scrollable">
      <div class="modal-content">
        <div class="modal-header bg-navy text-white" style="background: var(--primary-navy);">
          <h5 class="modal-title text-white"><i class="bi bi-arrow-left-right text-warning me-2"></i>Side-by-Side Policy Comparison</h5>
          <button type="button" class="btn-close btn-close-white" data-bs-dismiss="modal"></button>
        </div>
        <div class="modal-body p-4" id="comparison-modal-body">
          <div class="text-center py-5">
            <div class="spinner-border text-primary"></div>
            <p class="mt-2 text-muted">Analyzing policies...</p>
          </div>
        </div>
      </div>
    </div>
  `;

  const bsModal = new window.bootstrap.Modal(modalEl);
  bsModal.show();

  try {
    const res = await window.api.selections.compare(comparisonList);
    const bodyEl = document.getElementById('comparison-modal-body');

    if (res && res.success && res.data) {
      const items = Array.isArray(res.data) ? res.data : (res.data.policies || []);
      if (items.length === 0) {
        bodyEl.innerHTML = '<div class="alert alert-info">No policy comparison data returned.</div>';
        return;
      }

      let matrixHtml = `
        <div class="table-responsive">
          <table class="table table-bordered table-striped text-center align-middle">
            <thead class="table-dark">
              <tr>
                <th style="width: 20%;" class="text-start">Feature</th>
                ${items.map(p => `<th style="width: ${80 / items.length}%;">${sanitizeHtml(p.policy_name)}<br><small class="text-warning">${sanitizeHtml(p.bank_name || '')}</small></th>`).join('')}
              </tr>
            </thead>
            <tbody>
              <tr>
                <td class="fw-bold text-start">Interest Rate</td>
                ${items.map(p => `<td><span class="badge bg-success fs-6">${p.interest_rate}%</span></td>`).join('')}
              </tr>
              <tr>
                <td class="fw-bold text-start">Policy Category</td>
                ${items.map(p => `<td><span class="badge bg-info text-dark">${sanitizeHtml(p.policy_type || 'Standard')}</span></td>`).join('')}
              </tr>
              <tr>
                <td class="fw-bold text-start">Tenure</td>
                ${items.map(p => `<td>${p.tenure_months || 0} Months</td>`).join('')}
              </tr>
              <tr>
                <td class="fw-bold text-start">Customer Rating</td>
                ${items.map(p => `<td>${renderStarRating(p.average_rating || 0)}</td>`).join('')}
              </tr>
              <tr>
                <td class="fw-bold text-start">Key Benefits</td>
                ${items.map(p => `<td class="text-start small">${sanitizeHtml(p.benefits || 'Standard banking policy benefits.')}</td>`).join('')}
              </tr>
              <tr>
                <td class="fw-bold text-start">Eligibility Criteria</td>
                ${items.map(p => `<td class="text-start small">${sanitizeHtml(p.eligibility || 'Standard regulatory criteria.')}</td>`).join('')}
              </tr>
              <tr>
                <td class="fw-bold text-start">Action</td>
                ${items.map(p => `
                  <td>
                    <button class="btn btn-primary btn-sm w-100 btn-select-policy" data-id="${p.policy_id}" data-name="${sanitizeHtml(p.policy_name)}">
                      Select
                    </button>
                  </td>
                `).join('')}
              </tr>
            </tbody>
          </table>
        </div>
      `;
      bodyEl.innerHTML = matrixHtml;
      attachPolicyCardListeners();
    } else {
      bodyEl.innerHTML = `<div class="alert alert-danger">${res ? res.message : 'Unable to compare selected policies.'}</div>`;
    }
  } catch (err) {
    console.error('Compare error:', err);
    document.getElementById('comparison-modal-body').innerHTML = '<div class="alert alert-danger">Error retrieving comparison matrix.</div>';
  }
}

/**
 * Render Pagination Controls
 */
function renderPagination(pagination) {
  const container = document.getElementById('pagination-container');
  if (!container || !pagination) return;

  const { page, total_pages } = pagination;
  if (total_pages <= 1) {
    container.innerHTML = '';
    return;
  }

  let html = '<ul class="pagination justify-content-center">';
  
  html += `
    <li class="page-item ${page <= 1 ? 'disabled' : ''}">
      <button class="page-link" data-page="${page - 1}">Previous</button>
    </li>
  `;

  for (let p = 1; p <= total_pages; p++) {
    html += `
      <li class="page-item ${p === page ? 'active' : ''}">
        <button class="page-link" data-page="${p}">${p}</button>
      </li>
    `;
  }

  html += `
    <li class="page-item ${page >= total_pages ? 'disabled' : ''}">
      <button class="page-link" data-page="${page + 1}">Next</button>
    </li>
  `;
  html += '</ul>';

  container.innerHTML = html;

  container.querySelectorAll('.page-link').forEach(btn => {
    btn.addEventListener('click', () => {
      const newPage = parseInt(btn.getAttribute('data-page'));
      if (newPage && newPage !== currentFilterState.page) {
        currentFilterState.page = newPage;
        fetchAndRenderPolicies();
        window.scrollTo({ top: 300, behavior: 'smooth' });
      }
    });
  });
}

/**
 * Initialize Policy Details Page (client/policy-details.html)
 */
async function initPolicyDetails() {
  const container = document.getElementById('policy-details-container');
  if (!container) return;

  const urlParams = new URLSearchParams(window.location.search);
  const policyId = urlParams.get('id');

  if (!policyId) {
    container.innerHTML = `
      <div class="alert alert-warning">
        <h5>No Policy Specified</h5>
        <p>Please select a valid policy from the catalog.</p>
        <a href="/client/policies.html" class="btn btn-primary btn-sm">Return to Catalog</a>
      </div>
    `;
    return;
  }

  try {
    const res = await window.api.policies.getById(policyId);
    if (res && res.success && res.data) {
      const p = res.data;
      renderFullPolicyDetails(p);
      loadPolicyReviews(policyId);
    } else {
      container.innerHTML = `<div class="alert alert-danger">${res ? res.message : 'Policy not found.'}</div>`;
    }
  } catch (e) {
    container.innerHTML = '<div class="alert alert-danger">Error retrieving policy details.</div>';
  }
}

/**
 * Render Complete Details into container
 */
function renderFullPolicyDetails(policy) {
  const container = document.getElementById('policy-details-container');
  if (!container) return;

  const tenureYears = policy.tenure_months ? (policy.tenure_months / 12).toFixed(1) : 'N/A';

  container.innerHTML = `
    <div class="banking-card p-4 mb-4">
      <div class="d-flex flex-wrap justify-content-between align-items-center mb-3 pb-3 border-bottom">
        <div>
          <span class="badge-type mb-2 d-inline-block">${sanitizeHtml(policy.policy_type || 'Loan')}</span>
          <h2 class="fw-bold text-dark mb-1">${sanitizeHtml(policy.policy_name)}</h2>
          <h5 class="text-secondary mb-0"><i class="bi bi-bank me-1"></i>${sanitizeHtml(policy.bank_name || 'Commercial Bank')}</h5>
        </div>
        <div class="text-end">
          <div class="interest-badge fs-4 mb-2">${policy.interest_rate}% p.a.</div>
          <div>${renderStarRating(policy.average_rating || 0)}</div>
        </div>
      </div>

      <div class="row g-4 mb-4">
        <div class="col-md-4">
          <div class="bg-light p-3 rounded">
            <span class="text-muted small d-block">Tenure Period</span>
            <strong class="fs-5">${policy.tenure_months || 0} Months (${tenureYears} Years)</strong>
          </div>
        </div>
        <div class="col-md-4">
          <div class="bg-light p-3 rounded">
            <span class="text-muted small d-block">Minimum Amount</span>
            <strong class="fs-5">${policy.min_amount ? formatCurrency(policy.min_amount) : 'Not specified'}</strong>
          </div>
        </div>
        <div class="col-md-4">
          <div class="bg-light p-3 rounded">
            <span class="text-muted small d-block">Maximum Amount</span>
            <strong class="fs-5">${policy.max_amount ? formatCurrency(policy.max_amount) : 'Flexible'}</strong>
          </div>
        </div>
      </div>

      <div class="mb-4">
        <h5 class="fw-bold text-primary"><i class="bi bi-gift me-2 text-warning"></i>Key Benefits & Features</h5>
        <div class="p-3 bg-light rounded text-dark">
          ${sanitizeHtml(policy.benefits || 'No specific benefits provided.')}
        </div>
      </div>

      <div class="mb-4">
        <h5 class="fw-bold text-primary"><i class="bi bi-person-check me-2 text-success"></i>Eligibility Criteria</h5>
        <div class="p-3 bg-light rounded text-dark">
          ${sanitizeHtml(policy.eligibility || 'Standard banking regulations apply.')}
        </div>
      </div>

      <div class="mb-4">
        <h5 class="fw-bold text-primary"><i class="bi bi-file-earmark-text me-2 text-info"></i>Terms & Conditions</h5>
        <div class="p-3 bg-light rounded small text-secondary">
          ${sanitizeHtml(policy.terms_conditions || 'Standard terms applicable.')}
        </div>
      </div>

      <div class="disclaimer-banner mb-4">
        <i class="bi bi-shield-exclamation fs-4"></i>
        <div>
          <strong>Regulatory Notice:</strong> Terms, interest rates, and loan structures are governed by standard Reserve Bank policies and subject to institutional verification upon final document submission.
        </div>
      </div>

      <div class="d-flex flex-wrap gap-3">
        <button class="btn btn-primary px-4" id="btn-details-select" data-id="${policy.policy_id}" data-name="${sanitizeHtml(policy.policy_name)}">
          <i class="bi bi-bookmark-check me-2"></i>Select This Policy
        </button>
        <button class="btn btn-accent px-4" id="btn-details-ask-ai" data-id="${policy.policy_id}">
          <i class="bi bi-robot me-2"></i>Ask AI About This Policy
        </button>
        <a href="/client/policies.html" class="btn btn-outline-secondary">
          <i class="bi bi-arrow-left me-1"></i>Back to Catalog
        </a>
      </div>
    </div>
  `;

  document.getElementById('btn-details-select').addEventListener('click', (e) => {
    const id = e.currentTarget.getAttribute('data-id');
    const name = e.currentTarget.getAttribute('data-name');
    promptPolicySelection(id, name);
  });

  document.getElementById('btn-details-ask-ai').addEventListener('click', (e) => {
    const id = e.currentTarget.getAttribute('data-id');
    if (window.openChatbotWithContext) {
      window.openChatbotWithContext(id, policy.policy_name);
    } else {
      window.location.href = `/client/chatbot.html?policy_id=${id}`;
    }
  });
}

/**
 * Load Reviews for this Policy
 */
async function loadPolicyReviews(policyId) {
  const reviewsContainer = document.getElementById('policy-reviews-list');
  if (!reviewsContainer) return;

  try {
    const res = await window.api.reviews.getByPolicy(policyId);
    if (res && res.success && res.data) {
      const reviews = Array.isArray(res.data) ? res.data : [];
      if (reviews.length === 0) {
        reviewsContainer.innerHTML = '<p class="text-muted">No client reviews submitted yet for this policy. Be the first to review!</p>';
        return;
      }
      reviewsContainer.innerHTML = reviews.map(r => `
        <div class="border-bottom py-3">
          <div class="d-flex justify-content-between align-items-center mb-1">
            <strong>${sanitizeHtml(r.client_name || 'Verified Client')}</strong>
            <span class="text-muted small">${formatDate(r.created_at)}</span>
          </div>
          <div class="mb-2">${renderStarRating(r.rating || r.score || 5)}</div>
          <p class="text-secondary mb-0">${sanitizeHtml(r.review_text || r.comments || '')}</p>
        </div>
      `).join('');
    }
  } catch (e) {
    reviewsContainer.innerHTML = '<p class="text-danger small">Error loading reviews.</p>';
  }
}
