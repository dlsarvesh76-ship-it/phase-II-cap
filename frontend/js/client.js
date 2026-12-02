/**
 * Policy Info Website for Banking Clients
 * Client Portal Controller (client.js)
 */

document.addEventListener('DOMContentLoaded', () => {
  const isDashboard = document.getElementById('client-dashboard-page');
  const isMyPolicies = document.getElementById('my-policies-table');
  const isProfile = document.getElementById('client-profile-form');

  if (isDashboard) {
    if (!requireAuth(['client'])) return;
    setupDashboardLayout('client');
    loadClientDashboard();
  }

  if (isMyPolicies) {
    if (!requireAuth(['client'])) return;
    setupDashboardLayout('client');
    loadMyPolicies();
  }

  if (isProfile) {
    if (!requireAuth(['client'])) return;
    setupDashboardLayout('client');
    loadClientProfile();
  }
});

/**
 * Load Client Dashboard Metrics & Feeds
 */
async function loadClientDashboard() {
  try {
    const res = await window.api.client.getDashboard();
    if (res && res.success && res.data) {
      const data = res.data;
      const stats = data.stats || data;

      // Update KPI Cards
      const elAvailable = document.getElementById('kpi-available-policies');
      const elSelected = document.getElementById('kpi-my-policies');
      const elReviews = document.getElementById('kpi-my-reviews');
      const elRecs = document.getElementById('kpi-recommendations');

      const totalAvailable = stats.total_available_policies ?? data.total_available_policies ?? 0;
      const totalSelected = stats.total_selected_policies ?? data.selected_policies_count ?? 0;
      const totalReviews = stats.total_reviews_written ?? data.reviews_count ?? 0;
      const recs = data.recommended_preview || data.recommendations || [];

      if (elAvailable) elAvailable.textContent = totalAvailable;
      if (elSelected) elSelected.textContent = totalSelected;
      if (elReviews) elReviews.textContent = totalReviews;
      if (elRecs) elRecs.textContent = recs.length;

      // Render Recent Selections
      renderRecentSelections(data.recent_selections || []);

      // Render Recommendations
      renderRecommendedPolicies(recs);

      // Render Recent Activity
      renderClientActivity(data.recent_activities || []);
    } else {
      showAlert(res ? res.message : 'Error fetching dashboard metrics', 'danger');
    }
  } catch (err) {
    console.error('Client dashboard load error:', err);
  }
}

/**
 * Render Recent Selections Table
 */
function renderRecentSelections(selections) {
  const tbody = document.getElementById('recent-selections-tbody');
  if (!tbody) return;

  if (!selections || selections.length === 0) {
    tbody.innerHTML = `
      <tr>
        <td colspan="5" class="text-center text-muted py-4">
          No policies selected yet. <a href="/client/policies.html">Explore policies</a> to start your portfolio.
        </td>
      </tr>
    `;
    return;
  }

  tbody.innerHTML = selections.map(s => `
    <tr>
      <td class="fw-bold">${sanitizeHtml(s.policy_name)}</td>
      <td>${sanitizeHtml(s.bank_name || 'Bank')}</td>
      <td><span class="badge bg-success">${s.interest_rate}%</span></td>
      <td>${formatDate(s.selection_date || s.created_at)}</td>
      <td>
        <a href="/client/policy-details.html?id=${s.policy_id}" class="btn btn-sm btn-outline-primary">
          View
        </a>
      </td>
    </tr>
  `).join('');
}

/**
 * Render Recommended Policies Grid
 */
function renderRecommendedPolicies(recommendations) {
  const container = document.getElementById('recommendations-grid');
  if (!container) return;

  if (!recommendations || recommendations.length === 0) {
    container.innerHTML = `
      <div class="col-12 text-center text-muted py-3">
        <p>No customized recommendations available right now. Update your profile with income & occupation for tailored matching.</p>
      </div>
    `;
    return;
  }

  container.innerHTML = recommendations.slice(0, 3).map(p => `
    <div class="col-md-4 mb-3">
      <div class="banking-card p-3 h-100 d-flex flex-column">
        <div class="d-flex justify-content-between mb-2">
          <span class="badge bg-warning text-dark">Recommended</span>
          <span class="text-success fw-bold">${p.interest_rate}%</span>
        </div>
        <h6 class="fw-bold mb-1">${sanitizeHtml(p.policy_name)}</h6>
        <p class="text-muted small mb-3">${sanitizeHtml(p.bank_name || 'Bank')}</p>
        <div class="mt-auto">
          <a href="/client/policy-details.html?id=${p.policy_id}" class="btn btn-outline-primary btn-sm w-100">
            Explore Terms
          </a>
        </div>
      </div>
    </div>
  `).join('');
}

/**
 * Render Recent Activity Feed
 */
function renderClientActivity(activities) {
  const container = document.getElementById('client-activity-feed');
  if (!container) return;

  if (!activities || activities.length === 0) {
    container.innerHTML = '<li class="text-muted small py-2">No recent account activities recorded.</li>';
    return;
  }

  container.innerHTML = activities.slice(0, 5).map(act => `
    <li class="activity-item">
      <div class="activity-dot"></div>
      <div class="activity-content">
        <div class="fw-semibold text-dark">${sanitizeHtml(act.action_type || act.action || 'Activity')}</div>
        <div class="small text-secondary">${sanitizeHtml(act.description || act.details || '')}</div>
        <div class="activity-time mt-1">${formatDate(act.created_at || act.timestamp)}</div>
      </div>
    </li>
  `).join('');
}

/**
 * Load Enrolled Policies Page (client/my-policies.html)
 */
async function loadMyPolicies() {
  const tbody = document.getElementById('my-policies-tbody');
  const countEl = document.getElementById('my-policies-count');
  if (!tbody) return;

  try {
    const res = await window.api.selections.getMySelections();
    if (res && res.success && res.data) {
      const selections = Array.isArray(res.data) ? res.data : [];
      if (countEl) countEl.textContent = `${selections.length} Selected`;

      if (selections.length === 0) {
        tbody.innerHTML = `
          <tr>
            <td colspan="7" class="text-center py-5">
              <i class="bi bi-folder2-open text-muted fs-1 mb-2 d-block"></i>
              <h6 class="text-secondary">Your Policy Portfolio is Empty</h6>
              <p class="text-muted small">You have not enrolled in or bookmarked any policies yet.</p>
              <a href="/client/policies.html" class="btn btn-primary btn-sm mt-2">Discover Policies</a>
            </td>
          </tr>
        `;
        return;
      }

      tbody.innerHTML = selections.map(s => `
        <tr>
          <td class="fw-bold">${sanitizeHtml(s.policy_name)}</td>
          <td>${sanitizeHtml(s.bank_name || 'Bank')}</td>
          <td><span class="badge bg-info text-dark">${sanitizeHtml(s.policy_type || 'Policy')}</span></td>
          <td><span class="badge bg-success">${s.interest_rate}%</span></td>
          <td>${formatDate(s.selection_date || s.created_at)}</td>
          <td><span class="badge-status active">${sanitizeHtml(s.status || 'Active')}</span></td>
          <td>
            <div class="d-flex gap-2">
              <a href="/client/policy-details.html?id=${s.policy_id}" class="btn btn-sm btn-outline-primary">
                <i class="bi bi-eye"></i>
              </a>
              <button class="btn btn-sm btn-outline-danger btn-unselect-policy" data-id="${s.selection_id}" data-name="${sanitizeHtml(s.policy_name)}">
                <i class="bi bi-trash"></i>
              </button>
            </div>
          </td>
        </tr>
      `).join('');

      // Attach unselect buttons
      document.querySelectorAll('.btn-unselect-policy').forEach(btn => {
        btn.addEventListener('click', async () => {
          const selId = btn.getAttribute('data-id');
          const name = btn.getAttribute('data-name');
          if (confirm(`Are you sure you want to remove "${name}" from your portfolio?`)) {
            try {
              const delRes = await window.api.selections.unselect(selId);
              if (delRes && delRes.success) {
                showAlert(`Removed "${name}" from your portfolio.`, 'success');
                loadMyPolicies();
              } else {
                showAlert(delRes ? delRes.message : 'Error removing policy.', 'danger');
              }
            } catch (e) {
              showAlert('Error unselecting policy.', 'danger');
            }
          }
        });
      });
    }
  } catch (err) {
    console.error('My policies load error:', err);
    tbody.innerHTML = '<tr><td colspan="7" class="text-center text-danger py-4">Error loading enrolled policies.</td></tr>';
  }
}

/**
 * Load & Update Client Profile (client/profile.html)
 */
async function loadClientProfile() {
  const form = document.getElementById('client-profile-form');
  if (!form) return;

  try {
    const res = await window.api.client.getProfile();
    if (res && res.success && res.data) {
      const u = res.data;
      if (document.getElementById('full_name')) document.getElementById('full_name').value = u.full_name || '';
      if (document.getElementById('email')) document.getElementById('email').value = u.email || '';
      if (document.getElementById('phone')) document.getElementById('phone').value = u.phone || '';
      if (document.getElementById('date_of_birth')) document.getElementById('date_of_birth').value = u.date_of_birth || '';
      if (document.getElementById('occupation')) document.getElementById('occupation').value = u.occupation || '';
      if (document.getElementById('annual_income')) document.getElementById('annual_income').value = u.annual_income || '';
      if (document.getElementById('address')) document.getElementById('address').value = u.address || '';
    }
  } catch (err) {
    console.error('Profile fetch error:', err);
  }

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const payload = {
      full_name: document.getElementById('full_name').value.trim(),
      phone: document.getElementById('phone').value.trim(),
      occupation: document.getElementById('occupation').value.trim(),
      annual_income: parseFloat(document.getElementById('annual_income').value) || 0,
      address: document.getElementById('address').value.trim()
    };

    const submitBtn = form.querySelector('button[type="submit"]');
    const originalText = submitBtn.innerHTML;

    try {
      submitBtn.disabled = true;
      submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Saving Changes...';

      const res = await window.api.client.updateProfile(payload);
      if (res && res.success) {
        showAlert('Profile updated successfully!', 'success', 'Saved');
        const currentUser = getUser();
        if (currentUser) {
          currentUser.full_name = payload.full_name;
          setSession(null, currentUser);
          setupDashboardLayout('client');
        }
      } else {
        showAlert(res ? res.message : 'Error updating profile.', 'danger');
      }
    } catch (err) {
      showAlert('Error saving profile changes.', 'danger');
    } finally {
      submitBtn.disabled = false;
      submitBtn.innerHTML = originalText;
    }
  });
}
