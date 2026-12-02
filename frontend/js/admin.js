/**
 * Policy Info Website for Banking Clients
 * Administrator Portal Controller (admin.js)
 */

document.addEventListener('DOMContentLoaded', () => {
  const isDashboard = document.getElementById('admin-dashboard-page');
  const isClients = document.getElementById('admin-clients-table');
  const isEmployees = document.getElementById('admin-employees-table');
  const isPolicies = document.getElementById('admin-policies-table');
  const isReviews = document.getElementById('admin-reviews-table');
  const isActivity = document.getElementById('admin-activity-table');
  const isAnalytics = document.getElementById('admin-analytics-page');

  if (isAnalytics) {
    if (!requireAuth(['admin'])) return;
    setupDashboardLayout('admin');
    loadAdminAnalytics();
  }

  if (isDashboard) {
    if (!requireAuth(['admin'])) return;
    setupDashboardLayout('admin');
    loadAdminDashboard();
  }

  if (isClients) {
    if (!requireAuth(['admin'])) return;
    setupDashboardLayout('admin');
    loadAdminClients();
  }

  if (isEmployees) {
    if (!requireAuth(['admin'])) return;
    setupDashboardLayout('admin');
    loadAdminEmployees();
  }

  if (isPolicies) {
    if (!requireAuth(['admin'])) return;
    setupDashboardLayout('admin');
    loadAdminPolicies();
  }

  if (isReviews) {
    if (!requireAuth(['admin'])) return;
    setupDashboardLayout('admin');
    loadAdminReviews();
  }

  if (isActivity) {
    if (!requireAuth(['admin'])) return;
    setupDashboardLayout('admin');
    loadAdminActivity();
  }
});

/**
 * Load Administrator Dashboard
 */
async function loadAdminDashboard() {
  try {
    const [dashRes, statsRes] = await Promise.all([
      window.api.admin.getDashboard(),
      window.api.admin.getStatistics()
    ]);

    if (dashRes && dashRes.success && dashRes.data) {
      const data = dashRes.data;
      const metrics = data.metrics || (statsRes && statsRes.data && statsRes.data.counts) || {};
      const stats = (statsRes && statsRes.data && (statsRes.data.counts || statsRes.data.metrics)) ? (statsRes.data.counts || statsRes.data.metrics) : metrics;

      const elClients = document.getElementById('admin-kpi-clients');
      const elStaff = document.getElementById('admin-kpi-employees');
      const elPolicies = document.getElementById('admin-kpi-policies');
      const elReviews = document.getElementById('admin-kpi-reviews');
      const elBanks = document.getElementById('admin-kpi-banks');

      if (elClients) elClients.textContent = stats.total_clients ?? metrics.total_clients ?? data.total_clients ?? 0;
      if (elStaff) elStaff.textContent = stats.total_employees ?? metrics.total_employees ?? data.total_employees ?? 0;
      if (elPolicies) elPolicies.textContent = stats.total_policies ?? metrics.total_policies ?? data.total_policies ?? 0;
      if (elReviews) elReviews.textContent = stats.total_reviews ?? metrics.total_reviews ?? data.total_reviews ?? 0;
      if (elBanks) elBanks.textContent = stats.total_banks ?? metrics.total_banks ?? stats.active_banks ?? 0;

      // Render recent audit logs
      const tbody = document.getElementById('admin-recent-audit-tbody');
      if (tbody) {
        const logs = data.recent_activities || [];
        if (logs.length === 0) {
          tbody.innerHTML = '<tr><td colspan="5" class="text-center text-muted py-4">No recent system activities.</td></tr>';
        } else {
          tbody.innerHTML = logs.map(l => `
            <tr>
              <td><span class="text-muted small">${formatDate(l.timestamp || l.created_at)}</span></td>
              <td><strong>${sanitizeHtml(l.user_identifier || l.user_email || 'System')}</strong></td>
              <td><span class="badge bg-secondary">${sanitizeHtml(l.role || 'system')}</span></td>
              <td><span class="badge bg-primary">${sanitizeHtml(l.action)}</span></td>
              <td class="small text-secondary">${sanitizeHtml(l.details || l.description || '')}</td>
            </tr>
          `).join('');
        }
      }
    }
  } catch (err) {
    console.error('Admin dashboard load error:', err);
  }
}

/**
 * Load Registered Clients Directory (admin/clients.html)
 */
async function loadAdminClients() {
  const tbody = document.getElementById('admin-clients-tbody');
  const countEl = document.getElementById('admin-clients-count');
  if (!tbody) return;

  try {
    const res = await window.api.admin.getClients();
    if (res && res.success && res.data) {
      const clients = Array.isArray(res.data) ? res.data : [];
      if (countEl) countEl.textContent = `${clients.length} Registered`;

      if (clients.length === 0) {
        tbody.innerHTML = '<tr><td colspan="7" class="text-center text-muted py-5">No client accounts found.</td></tr>';
        return;
      }

      tbody.innerHTML = clients.map(c => `
        <tr>
          <td><strong>#${c.client_id}</strong></td>
          <td class="fw-bold">${sanitizeHtml(c.full_name)}</td>
          <td>${sanitizeHtml(c.email)}</td>
          <td>${sanitizeHtml(c.phone || 'N/A')}</td>
          <td>${formatDate(c.created_at)}</td>
          <td>
            <span class="badge-status ${c.status === 'active' ? 'active' : 'suspended'}">
              ${sanitizeHtml(c.status || 'active')}
            </span>
          </td>
          <td>
            <button class="btn btn-sm ${c.status === 'active' ? 'btn-outline-danger' : 'btn-outline-success'} btn-toggle-client-status"
                    data-id="${c.client_id}" data-status="${c.status || 'active'}" data-name="${sanitizeHtml(c.full_name)}">
              ${c.status === 'active' ? '<i class="bi bi-pause-circle me-1"></i>Suspend' : '<i class="bi bi-play-circle me-1"></i>Activate'}
            </button>
          </td>
        </tr>
      `).join('');

      // Status toggle listeners
      document.querySelectorAll('.btn-toggle-client-status').forEach(btn => {
        btn.addEventListener('click', async () => {
          const id = btn.getAttribute('data-id');
          const currentStatus = btn.getAttribute('data-status');
          const newStatus = currentStatus === 'active' ? 'suspended' : 'active';
          const name = btn.getAttribute('data-name');

          if (confirm(`Change status of client "${name}" to ${newStatus.toUpperCase()}?`)) {
            try {
              const updateRes = await window.api.admin.updateClientStatus(id, newStatus);
              if (updateRes && updateRes.success) {
                showAlert(`Client "${name}" status updated to ${newStatus}.`, 'success');
                loadAdminClients();
              } else {
                showAlert(updateRes ? updateRes.message : 'Error updating status.', 'danger');
              }
            } catch (e) {
              showAlert('Error updating status.', 'danger');
            }
          }
        });
      });
    }
  } catch (err) {
    console.error('Admin clients fetch error:', err);
    tbody.innerHTML = '<tr><td colspan="7" class="text-center text-danger py-4">Error loading clients list.</td></tr>';
  }
}

/**
 * Load Bank Employees Directory (admin/employees.html)
 */
async function loadAdminEmployees() {
  const tbody = document.getElementById('admin-employees-tbody');
  const countEl = document.getElementById('admin-employees-count');
  if (!tbody) return;

  // Initialize new employee modal
  initNewEmployeeModal();

  try {
    const res = await window.api.admin.getEmployees();
    if (res && res.success && res.data) {
      const employees = Array.isArray(res.data) ? res.data : [];
      if (countEl) countEl.textContent = `${employees.length} Staff Members`;

      if (employees.length === 0) {
        tbody.innerHTML = '<tr><td colspan="7" class="text-center text-muted py-5">No bank employees provisioned yet.</td></tr>';
        return;
      }

      tbody.innerHTML = employees.map(e => `
        <tr>
          <td><strong>#${e.employee_id}</strong></td>
          <td class="fw-bold">${sanitizeHtml(e.full_name)}</td>
          <td>${sanitizeHtml(e.email)}</td>
          <td><span class="badge bg-light text-dark border">${sanitizeHtml(e.bank_name || 'Bank')}</span></td>
          <td>${sanitizeHtml(e.designation || 'Staff')}</td>
          <td>
            <span class="badge-status ${e.status === 'active' ? 'active' : 'suspended'}">
              ${sanitizeHtml(e.status || 'active')}
            </span>
          </td>
          <td>
            <button class="btn btn-sm ${e.status === 'active' ? 'btn-outline-danger' : 'btn-outline-success'} btn-toggle-emp-status"
                    data-id="${e.employee_id}" data-status="${e.status || 'active'}" data-name="${sanitizeHtml(e.full_name)}">
              ${e.status === 'active' ? 'Suspend' : 'Activate'}
            </button>
          </td>
        </tr>
      `).join('');

      // Status toggles
      document.querySelectorAll('.btn-toggle-emp-status').forEach(btn => {
        btn.addEventListener('click', async () => {
          const id = btn.getAttribute('data-id');
          const currentStatus = btn.getAttribute('data-status');
          const newStatus = currentStatus === 'active' ? 'suspended' : 'active';
          const name = btn.getAttribute('data-name');

          if (confirm(`Change status of employee "${name}" to ${newStatus.toUpperCase()}?`)) {
            try {
              const updateRes = await window.api.admin.updateEmployeeStatus(id, newStatus);
              if (updateRes && updateRes.success) {
                showAlert(`Employee "${name}" status updated to ${newStatus}.`, 'success');
                loadAdminEmployees();
              } else {
                showAlert(updateRes ? updateRes.message : 'Error updating employee status.', 'danger');
              }
            } catch (e) {
              showAlert('Error sending status update request.', 'danger');
            }
          }
        });
      });
    }
  } catch (err) {
    console.error('Employees load error:', err);
    tbody.innerHTML = '<tr><td colspan="7" class="text-center text-danger py-4">Error loading staff list.</td></tr>';
  }
}

/**
 * Handle Add Employee Modal & Form Submission
 */
function initNewEmployeeModal() {
  const form = document.getElementById('admin-new-employee-form');
  const bankSelect = document.getElementById('emp_bank_id');
  if (!form) return;

  // Load Banks for Select dropdown
  if (bankSelect && bankSelect.options.length <= 1) {
    window.api.admin.getBanks().then(res => {
      if (res && res.success && res.data) {
        res.data.forEach(b => {
          const opt = document.createElement('option');
          opt.value = b.bank_id;
          opt.textContent = `${b.bank_name} (${b.bank_code || 'COMM'})`;
          bankSelect.appendChild(opt);
        });
      }
    }).catch(console.warn);
  }

  form.addEventListener('submit', async (e) => {
    e.preventDefault();

    const payload = {
      full_name: document.getElementById('emp_full_name').value.trim(),
      email: document.getElementById('emp_email').value.trim(),
      password: document.getElementById('emp_password').value,
      bank_id: parseInt(document.getElementById('emp_bank_id').value),
      designation: document.getElementById('emp_designation').value.trim()
    };

    if (!payload.full_name || !payload.email || !payload.password || isNaN(payload.bank_id)) {
      showAlert('Please enter all required employee fields and select a bank.', 'warning');
      return;
    }

    const submitBtn = form.querySelector('button[type="submit"]');
    const originalText = submitBtn.innerHTML;

    try {
      submitBtn.disabled = true;
      submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Provisioning...';

      const res = await window.api.admin.createEmployee(payload);
      if (res && res.success) {
        showAlert('New Bank Employee provisioned successfully!', 'success', 'Employee Created');
        form.reset();
        
        // Hide Bootstrap modal
        const modalEl = document.getElementById('newEmployeeModal');
        if (modalEl && window.bootstrap) {
          const bsModal = window.bootstrap.Modal.getInstance(modalEl);
          if (bsModal) bsModal.hide();
        }
        loadAdminEmployees();
      } else {
        showAlert(res ? res.message : 'Error creating employee account.', 'danger');
      }
    } catch (err) {
      showAlert('Network error provisioning employee.', 'danger');
    } finally {
      submitBtn.disabled = false;
      submitBtn.innerHTML = originalText;
    }
  });
}

/**
 * Load System Policies Directory (admin/policies.html)
 */
async function loadAdminPolicies() {
  const tbody = document.getElementById('admin-policies-tbody');
  const countEl = document.getElementById('admin-policies-count');
  if (!tbody) return;

  try {
    const res = await window.api.policies.getAll({ limit: 100 });
    if (res && res.success && res.data) {
      const policies = Array.isArray(res.data) ? res.data : (res.data.policies || []);
      if (countEl) countEl.textContent = `${policies.length} Policies Available`;

      if (policies.length === 0) {
        tbody.innerHTML = '<tr><td colspan="7" class="text-center text-muted py-5">No policies found.</td></tr>';
        return;
      }

      tbody.innerHTML = policies.map(p => `
        <tr>
          <td><strong>#${p.policy_id}</strong></td>
          <td class="fw-bold">${sanitizeHtml(p.policy_name)}</td>
          <td><span class="badge bg-light text-dark border">${sanitizeHtml(p.bank_name || 'Bank')}</span></td>
          <td><span class="badge bg-info text-dark">${sanitizeHtml(p.policy_type || 'Loan')}</span></td>
          <td><span class="badge bg-success fs-6">${p.interest_rate}%</span></td>
          <td>${p.tenure_months || 0} Mo</td>
          <td>
            <a href="/client/policy-details.html?id=${p.policy_id}" class="btn btn-sm btn-outline-primary" target="_blank">
              <i class="bi bi-box-arrow-up-right me-1"></i>Inspect
            </a>
          </td>
        </tr>
      `).join('');
    }
  } catch (err) {
    console.error('Admin policies load error:', err);
    tbody.innerHTML = '<tr><td colspan="7" class="text-center text-danger py-4">Error loading policies.</td></tr>';
  }
}

/**
 * Load Review Moderation Queue (admin/reviews.html)
 */
async function loadAdminReviews() {
  const tbody = document.getElementById('admin-reviews-tbody');
  const countEl = document.getElementById('admin-reviews-count');
  if (!tbody) return;

  try {
    const res = await window.api.reviews.getAdminQueue();
    if (res && res.success && res.data) {
      const reviews = Array.isArray(res.data) ? res.data : [];
      if (countEl) countEl.textContent = `${reviews.length} Reviews in Queue`;

      if (reviews.length === 0) {
        tbody.innerHTML = '<tr><td colspan="7" class="text-center text-muted py-5">No reviews requiring moderation.</td></tr>';
        return;
      }

      tbody.innerHTML = reviews.map(r => `
        <tr>
          <td><strong>#${r.review_id}</strong></td>
          <td><strong>${sanitizeHtml(r.client_name || 'Client')}</strong></td>
          <td>${sanitizeHtml(r.policy_name || 'Policy')}</td>
          <td>${renderStarRating(r.rating || r.score || 5)}</td>
          <td class="small text-secondary" style="max-width: 320px;">${sanitizeHtml(r.review_text || r.comments || '')}</td>
          <td>
            <span class="badge-status ${r.status === 'approved' ? 'active' : (r.status === 'flagged' ? 'inactive' : 'pending')}">
              ${sanitizeHtml(r.status || 'pending')}
            </span>
          </td>
          <td>
            <div class="d-flex gap-2">
              <button class="btn btn-sm btn-success btn-moderate-review" data-id="${r.review_id}" data-action="approved" title="Approve Review">
                <i class="bi bi-check-lg"></i>
              </button>
              <button class="btn btn-sm btn-danger btn-moderate-review" data-id="${r.review_id}" data-action="flagged" title="Flag Review">
                <i class="bi bi-flag-fill"></i>
              </button>
            </div>
          </td>
        </tr>
      `).join('');

      // Moderation listeners
      document.querySelectorAll('.btn-moderate-review').forEach(btn => {
        btn.addEventListener('click', async () => {
          const id = btn.getAttribute('data-id');
          const newStatus = btn.getAttribute('data-action');
          try {
            const modRes = await window.api.reviews.updateStatus(id, newStatus);
            if (modRes && modRes.success) {
              showAlert(`Review #${id} marked as ${newStatus}.`, 'success');
              loadAdminReviews();
            } else {
              showAlert(modRes ? modRes.message : 'Error updating review status.', 'danger');
            }
          } catch (e) {
            showAlert('Error submitting review moderation action.', 'danger');
          }
        });
      });
    }
  } catch (err) {
    console.error('Reviews load error:', err);
    tbody.innerHTML = '<tr><td colspan="7" class="text-center text-danger py-4">Error loading review moderation queue.</td></tr>';
  }
}

/**
 * Load System Audit Log Feed (admin/activity.html)
 */
async function loadAdminActivity() {
  const tbody = document.getElementById('admin-activity-tbody');
  if (!tbody) return;

  try {
    const res = await window.api.activity.getLogs({ limit: 100 });
    if (res && res.success && res.data) {
      const logs = Array.isArray(res.data) ? res.data : [];

      if (logs.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" class="text-center text-muted py-5">No activity log entries recorded.</td></tr>';
        return;
      }

      tbody.innerHTML = logs.map(l => `
        <tr>
          <td><span class="text-muted small">${formatDate(l.timestamp || l.created_at)}</span></td>
          <td class="fw-bold">${sanitizeHtml(l.user_identifier || l.user_email || 'System')}</td>
          <td><span class="badge bg-secondary">${sanitizeHtml(l.role || 'system')}</span></td>
          <td><span class="badge bg-primary">${sanitizeHtml(l.action)}</span></td>
          <td class="small text-secondary">${sanitizeHtml(l.details || l.description || '')}</td>
          <td><small class="text-muted font-monospace">${sanitizeHtml(l.ip_address || '127.0.0.1')}</small></td>
        </tr>
      `).join('');
    }
  } catch (err) {
    console.error('Activity logs load error:', err);
    tbody.innerHTML = '<tr><td colspan="6" class="text-center text-danger py-4">Error loading audit activity logs.</td></tr>';
  }
}

/**
 * Load Policy Performance Analytics (admin/analytics.html)
 */
async function loadAdminAnalytics() {
  const tbody = document.getElementById('admin-analytics-tbody');
  if (!tbody) return;

  try {
    const res = await window.api.admin.getAnalytics();
    if (res && res.success && res.data) {
      const policies = Array.isArray(res.data) ? res.data : [];

      if (policies.length === 0) {
        tbody.innerHTML = '<tr><td colspan="10" class="text-center text-muted py-5">No policy analytics data available.</td></tr>';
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

      // Render Charts
      renderAnalyticsCharts(policies, 'analytics-enrollment-chart', 'analytics-rating-chart');
    }
  } catch (err) {
    console.error('Admin analytics load error:', err);
    tbody.innerHTML = '<tr><td colspan="10" class="text-center text-danger py-4">Error loading analytics data.</td></tr>';
  }
}

/**
 * Render Bar/Doughnut Charts for Policy Analytics
 */
function renderAnalyticsCharts(policies, enrollChartId, ratingChartId) {
  if (typeof Chart === 'undefined') return;

  const labels = policies.slice(0, 10).map(p => p.policy_name.length > 20 ? p.policy_name.substring(0, 20) + '...' : p.policy_name);
  const enrollments = policies.slice(0, 10).map(p => p.total_enrollments || 0);
  const ratings = policies.slice(0, 10).map(p => Number(p.average_rating || 0));

  const colors = [
    '#328CC1', '#2E7D32', '#F9A825', '#7B1FA2', '#C62828',
    '#00838F', '#4E342E', '#1565C0', '#EF6C00', '#37474F'
  ];

  // Enrollment Bar Chart
  const enrollCtx = document.getElementById(enrollChartId);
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
        plugins: {
          legend: { display: false },
          title: { display: false }
        },
        scales: {
          y: { beginAtZero: true, ticks: { stepSize: 1 } },
          x: { ticks: { maxRotation: 45, minRotation: 20, font: { size: 11 } } }
        }
      }
    });
  }

  // Rating Bar Chart
  const ratingCtx = document.getElementById(ratingChartId);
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
        plugins: {
          legend: { display: false },
          title: { display: false }
        },
        scales: {
          y: { beginAtZero: true, max: 5, ticks: { stepSize: 1 } },
          x: { ticks: { maxRotation: 45, minRotation: 20, font: { size: 11 } } }
        }
      }
    });
  }
}
