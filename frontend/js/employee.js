/**
 * Policy Info Website for Banking Clients
 * Bank Employee Portal Controller (employee.js)
 */

document.addEventListener('DOMContentLoaded', () => {
  const isDashboard = document.getElementById('employee-dashboard-page');
  const isPoliciesTable = document.getElementById('employee-policies-table');
  const isAddForm = document.getElementById('employee-add-policy-form');
  const isEditForm = document.getElementById('employee-edit-policy-form');
  const isActivity = document.getElementById('employee-activity-page');

  if (isDashboard) {
    if (!requireAuth(['employee'])) return;
    setupDashboardLayout('employee');
    loadEmployeeDashboard();
  }

  const isAnalytics = document.getElementById('employee-analytics-page');
  if (isAnalytics) {
    if (!requireAuth(['employee'])) return;
    setupDashboardLayout('employee');
    loadEmployeeAnalytics();
  }

  if (isPoliciesTable) {
    if (!requireAuth(['employee'])) return;
    setupDashboardLayout('employee');
    loadEmployeePolicies();
  }

  if (isAddForm) {
    if (!requireAuth(['employee'])) return;
    setupDashboardLayout('employee');
    initAddPolicyForm();
  }

  if (isEditForm) {
    if (!requireAuth(['employee'])) return;
    setupDashboardLayout('employee');
    initEditPolicyForm();
  }

  if (isActivity) {
    if (!requireAuth(['employee'])) return;
    setupDashboardLayout('employee');
    loadEmployeeActivity();
  }
});

/**
 * Load Employee Dashboard
 */
async function loadEmployeeDashboard() {
  try {
    const res = await window.api.employee.getDashboard();
    if (res && res.success && res.data) {
      const data = res.data;
      const stats = data.stats || data;
      const emp = data.employee || {};

      // Update counters
      const elBankName = document.getElementById('emp-bank-name');
      const elTotalPolicies = document.getElementById('emp-total-policies');
      const elActivePolicies = document.getElementById('emp-active-policies');
      const elSelections = document.getElementById('emp-selections-count');
      const elRating = document.getElementById('emp-avg-rating');

      if (elBankName) elBankName.textContent = emp.bank_name || data.bank_name || 'Bank Operations';
      if (elTotalPolicies) elTotalPolicies.textContent = stats.total_bank_policies ?? data.total_policies ?? 0;
      if (elActivePolicies) elActivePolicies.textContent = stats.active_bank_policies ?? data.active_policies ?? 0;
      if (elSelections) elSelections.textContent = stats.enrolled_clients_count ?? data.total_selections ?? 0;
      if (elRating) {
        const r = stats.average_policy_rating ?? data.average_rating ?? 5.0;
        elRating.textContent = Number(r).toFixed(1);
      }

      // Render recent activity table
      const tbody = document.getElementById('emp-recent-activity-tbody');
      if (tbody) {
        const activities = data.client_activities || data.recent_activities || [];
        if (activities.length === 0) {
          tbody.innerHTML = '<tr><td colspan="5" class="text-center text-muted py-4">No recent policy engagement recorded.</td></tr>';
        } else {
          tbody.innerHTML = activities.map(a => `
            <tr>
              <td><strong>${sanitizeHtml(a.policy_name || a.description || 'Policy')}</strong></td>
              <td>${sanitizeHtml(a.client_name || 'Client')}</td>
              <td><span class="badge bg-primary">${sanitizeHtml(a.action_type || a.action || 'Selected')}</span></td>
              <td>${formatDate(a.created_at || a.timestamp)}</td>
              <td class="small text-secondary">${sanitizeHtml(a.description || a.details || '')}</td>
            </tr>
          `).join('');
        }
      }
    }
  } catch (err) {
    console.error('Employee dashboard load error:', err);
  }
}

/**
 * Load Employee's Bank Policies Table
 */
async function loadEmployeePolicies() {
  const tbody = document.getElementById('employee-policies-tbody');
  const countEl = document.getElementById('employee-policies-count');
  if (!tbody) return;

  try {
    const res = await window.api.employee.getPolicies();
    if (res && res.success && res.data) {
      const policies = Array.isArray(res.data) ? res.data : [];
      if (countEl) countEl.textContent = `${policies.length} Policies Registered`;

      if (policies.length === 0) {
        tbody.innerHTML = `
          <tr>
            <td colspan="7" class="text-center py-5">
              <i class="bi bi-file-earmark-plus text-muted fs-1 mb-2 d-block"></i>
              <h6 class="text-secondary">No Policies Published Yet</h6>
              <p class="text-muted small">Publish your first banking policy to make it available to clients.</p>
              <a href="/employee/add-policy.html" class="btn btn-primary btn-sm mt-2">
                <i class="bi bi-plus-lg me-1"></i> Add Policy
              </a>
            </td>
          </tr>
        `;
        return;
      }

      tbody.innerHTML = policies.map(p => `
        <tr>
          <td><strong>#${p.policy_id}</strong></td>
          <td class="fw-bold">${sanitizeHtml(p.policy_name)}</td>
          <td><span class="badge bg-info text-dark">${sanitizeHtml(p.policy_type || 'General')}</span></td>
          <td><span class="badge bg-success fs-6">${p.interest_rate}%</span></td>
          <td>${p.tenure_months || 0} Mo</td>
          <td>
            <span class="badge-status ${p.status === 'active' ? 'active' : 'inactive'}">
              ${sanitizeHtml(p.status || 'active')}
            </span>
          </td>
          <td>
            <div class="d-flex gap-2">
              <a href="/employee/edit-policy.html?id=${p.policy_id}" class="btn btn-sm btn-outline-primary" title="Edit Policy">
                <i class="bi bi-pencil-square"></i>
              </a>
              <button class="btn btn-sm btn-outline-danger btn-delete-policy" data-id="${p.policy_id}" data-name="${sanitizeHtml(p.policy_name)}" title="Archive Policy">
                <i class="bi bi-trash"></i>
              </button>
            </div>
          </td>
        </tr>
      `).join('');

      // Attach Delete listeners
      document.querySelectorAll('.btn-delete-policy').forEach(btn => {
        btn.addEventListener('click', async () => {
          const id = btn.getAttribute('data-id');
          const name = btn.getAttribute('data-name');
          if (confirm(`Are you sure you want to delete/archive policy "${name}"?`)) {
            try {
              const delRes = await window.api.employee.deletePolicy(id);
              if (delRes && delRes.success) {
                showAlert(`Policy "${name}" has been archived.`, 'success');
                loadEmployeePolicies();
              } else {
                showAlert(delRes ? delRes.message : 'Error archiving policy.', 'danger');
              }
            } catch (e) {
              showAlert('Error sending delete request.', 'danger');
            }
          }
        });
      });
    }
  } catch (err) {
    console.error('Employee policies fetch error:', err);
    tbody.innerHTML = '<tr><td colspan="7" class="text-center text-danger py-4">Error loading policies.</td></tr>';
  }
}

/**
 * Handle Add Policy Form Submission
 */
function initAddPolicyForm() {
  const form = document.getElementById('employee-add-policy-form');
  if (!form) return;

  form.addEventListener('submit', async (e) => {
    e.preventDefault();

    const payload = {
      policy_name: document.getElementById('policy_name').value.trim(),
      policy_code: document.getElementById('policy_code').value.trim(),
      policy_type: document.getElementById('policy_type').value,
      description: document.getElementById('description').value.trim(),
      interest_rate: parseFloat(document.getElementById('interest_rate').value),
      tenure_months: parseInt(document.getElementById('tenure_months').value),
      min_amount: parseFloat(document.getElementById('min_amount').value) || 0,
      max_amount: parseFloat(document.getElementById('max_amount').value) || 0,
      benefits: document.getElementById('benefits').value.trim(),
      eligibility: document.getElementById('eligibility').value.trim(),
      terms_conditions: document.getElementById('terms_conditions').value.trim()
    };

    if (!payload.policy_name || !payload.policy_code || isNaN(payload.interest_rate) || isNaN(payload.tenure_months)) {
      showAlert('Please enter valid policy title, SKU code, interest rate, and tenure.', 'warning');
      return;
    }

    const submitBtn = form.querySelector('button[type="submit"]');
    const originalText = submitBtn.innerHTML;

    try {
      submitBtn.disabled = true;
      submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Publishing...';

      const res = await window.api.employee.createPolicy(payload);
      if (res && res.success) {
        showAlert('Policy created and published successfully!', 'success', 'Policy Added');
        setTimeout(() => {
          window.location.href = '/employee/policies.html';
        }, 1200);
      } else {
        showAlert(res ? res.message : 'Failed to create policy.', 'danger');
      }
    } catch (err) {
      showAlert('Network error while publishing policy.', 'danger');
    } finally {
      submitBtn.disabled = false;
      submitBtn.innerHTML = originalText;
    }
  });
}

/**
 * Handle Edit Policy Form
 */
async function initEditPolicyForm() {
  const form = document.getElementById('employee-edit-policy-form');
  if (!form) return;

  const urlParams = new URLSearchParams(window.location.search);
  const policyId = urlParams.get('id');

  if (!policyId) {
    showAlert('No policy ID specified for editing.', 'warning');
    setTimeout(() => { window.location.href = '/employee/policies.html'; }, 1500);
    return;
  }

  // Load existing data
  try {
    const res = await window.api.policies.getById(policyId);
    if (res && res.success && res.data) {
      const p = res.data;
      if (document.getElementById('policy_name')) document.getElementById('policy_name').value = p.policy_name || '';
      if (document.getElementById('policy_code')) document.getElementById('policy_code').value = p.policy_code || '';
      if (document.getElementById('policy_type')) document.getElementById('policy_type').value = p.policy_type || 'Home Loan';
      if (document.getElementById('description')) document.getElementById('description').value = p.description || '';
      if (document.getElementById('interest_rate')) document.getElementById('interest_rate').value = p.interest_rate || '';
      if (document.getElementById('tenure_months')) document.getElementById('tenure_months').value = p.tenure_months || '';
      if (document.getElementById('min_amount')) document.getElementById('min_amount').value = p.min_amount || p.min_investment || '';
      if (document.getElementById('max_amount')) document.getElementById('max_amount').value = p.max_amount || p.max_investment || '';
      if (document.getElementById('status')) document.getElementById('status').value = p.status || 'active';
      if (document.getElementById('benefits')) document.getElementById('benefits').value = p.benefits || '';
      if (document.getElementById('eligibility')) document.getElementById('eligibility').value = p.eligibility || '';
      if (document.getElementById('terms_conditions')) document.getElementById('terms_conditions').value = p.terms_conditions || '';
    } else {
      showAlert(res ? res.message : 'Policy not found.', 'danger');
    }
  } catch (e) {
    showAlert('Error fetching policy data.', 'danger');
  }

  // Submit edits
  form.addEventListener('submit', async (e) => {
    e.preventDefault();

    const payload = {
      policy_name: document.getElementById('policy_name').value.trim(),
      policy_code: document.getElementById('policy_code').value.trim(),
      policy_type: document.getElementById('policy_type').value,
      description: document.getElementById('description').value.trim(),
      interest_rate: parseFloat(document.getElementById('interest_rate').value),
      tenure_months: parseInt(document.getElementById('tenure_months').value),
      min_amount: parseFloat(document.getElementById('min_amount').value) || 0,
      max_amount: parseFloat(document.getElementById('max_amount').value) || 0,
      status: document.getElementById('status') ? document.getElementById('status').value : 'active',
      benefits: document.getElementById('benefits').value.trim(),
      eligibility: document.getElementById('eligibility').value.trim(),
      terms_conditions: document.getElementById('terms_conditions').value.trim()
    };

    const submitBtn = form.querySelector('button[type="submit"]');
    const originalText = submitBtn.innerHTML;

    try {
      submitBtn.disabled = true;
      submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Saving Changes...';

      const res = await window.api.employee.updatePolicy(policyId, payload);
      if (res && res.success) {
        showAlert('Policy specifications updated successfully!', 'success', 'Saved');
        setTimeout(() => {
          window.location.href = '/employee/policies.html';
        }, 1200);
      } else {
        showAlert(res ? res.message : 'Error updating policy.', 'danger');
      }
    } catch (err) {
      showAlert('Network error updating policy.', 'danger');
    } finally {
      submitBtn.disabled = false;
      submitBtn.innerHTML = originalText;
    }
  });
}

/**
 * Load Real-Time Bank Client Activity Feed
 */
async function loadEmployeeActivity() {
  const tbody = document.getElementById('employee-activity-tbody');
  if (!tbody) return;

  try {
    const res = await window.api.employee.getActivity();
    if (res && res.success && res.data) {
      const activities = Array.isArray(res.data) ? res.data : [];

      if (activities.length === 0) {
        tbody.innerHTML = '<tr><td colspan="5" class="text-center text-muted py-5">No client activity recorded for your bank yet.</td></tr>';
        return;
      }

      tbody.innerHTML = activities.map(a => `
        <tr>
          <td><span class="text-muted small">${formatDate(a.timestamp || a.created_at)}</span></td>
          <td class="fw-bold">${sanitizeHtml(a.client_name || 'Client')}</td>
          <td><span class="badge bg-primary">${sanitizeHtml(a.action || 'INTERACTION')}</span></td>
          <td>${sanitizeHtml(a.policy_name || 'All Policies')}</td>
          <td class="small text-secondary">${sanitizeHtml(a.details || a.description || '')}</td>
        </tr>
      `).join('');
    }
  } catch (err) {
    console.error('Activity stream error:', err);
    tbody.innerHTML = '<tr><td colspan="5" class="text-center text-danger py-4">Error loading activity stream.</td></tr>';
  }
}

/**
 * Load Bank Policy Analytics (employee/analytics.html)
 */
async function loadEmployeeAnalytics() {
  const tbody = document.getElementById('emp-analytics-tbody');
  if (!tbody) return;

  try {
    const res = await window.api.employee.getAnalytics();
    if (res && res.success && res.data) {
      const policies = Array.isArray(res.data) ? res.data : [];

      if (policies.length === 0) {
        tbody.innerHTML = '<tr><td colspan="10" class="text-center text-muted py-5">No policy analytics data available for your bank.</td></tr>';
        return;
      }

      // Render table rows
      tbody.innerHTML = policies.map((p, i) => `
        <tr>
          <td><strong>#${p.policy_id}</strong></td>
          <td class="fw-bold">${sanitizeHtml(p.policy_name)}</td>
          <td><span class="badge bg-light text-dark border">${sanitizeHtml(p.bank_name || 'Bank')}</span></td>
          <td><span class="badge bg-info text-dark">${sanitizeHtml(p.policy_type || 'Loan')}</span></td>
          <td><span class="badge bg-success fs-6">${p.interest_rate}%</span></td>
          <td>${p.tenure_months || 0} Mo</td>
          <td>
            <span class="badge-status ${p.status === 'active' ? 'active' : (p.status === 'archived' ? 'inactive' : 'pending')}">
              ${sanitizeHtml(p.status || 'active')}
            </span>
          </td>
          <td><span class="badge bg-primary rounded-pill px-3 fs-6">${p.total_enrollments || 0}</span></td>
          <td>
            <span class="text-warning fw-bold">${Number(p.average_rating || 0).toFixed(1)}</span>
            <small class="text-muted"> (${p.total_ratings || 0})</small>
          </td>
          <td><span class="badge bg-secondary rounded-pill">${p.total_reviews || 0}</span></td>
        </tr>
      `).join('');

      // Render Charts (reuse admin function if available, else inline)
      renderEmpAnalyticsCharts(policies);
    }
  } catch (err) {
    console.error('Employee analytics load error:', err);
    tbody.innerHTML = '<tr><td colspan="10" class="text-center text-danger py-4">Error loading analytics data.</td></tr>';
  }
}

/**
 * Render Charts for Employee Policy Analytics
 */
function renderEmpAnalyticsCharts(policies) {
  if (typeof Chart === 'undefined') return;

  const labels = policies.slice(0, 10).map(p => p.policy_name.length > 20 ? p.policy_name.substring(0, 20) + '...' : p.policy_name);
  const enrollments = policies.slice(0, 10).map(p => p.total_enrollments || 0);
  const ratings = policies.slice(0, 10).map(p => Number(p.average_rating || 0));

  const colors = [
    '#D97706', '#2E7D32', '#328CC1', '#7B1FA2', '#C62828',
    '#00838F', '#4E342E', '#1565C0', '#EF6C00', '#37474F'
  ];

  // Enrollment Bar Chart
  const enrollCtx = document.getElementById('emp-analytics-enrollment-chart');
  if (enrollCtx) {
    new Chart(enrollCtx, {
      type: 'bar',
      data: {
        labels: labels,
        datasets: [{
          label: 'Client Enrollments',
          data: enrollments,
          backgroundColor: colors,
          borderRadius: 6,
          borderSkipped: false
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          y: { beginAtZero: true, ticks: { stepSize: 1 } },
          x: { ticks: { maxRotation: 45, minRotation: 20, font: { size: 11 } } }
        }
      }
    });
  }

  // Rating Bar Chart
  const ratingCtx = document.getElementById('emp-analytics-rating-chart');
  if (ratingCtx) {
    new Chart(ratingCtx, {
      type: 'bar',
      data: {
        labels: labels,
        datasets: [{
          label: 'Average Rating',
          data: ratings,
          backgroundColor: '#F9A825',
          borderRadius: 6,
          borderSkipped: false
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          y: { beginAtZero: true, max: 5, ticks: { stepSize: 1 } },
          x: { ticks: { maxRotation: 45, minRotation: 20, font: { size: 11 } } }
        }
      }
    });
  }
}
