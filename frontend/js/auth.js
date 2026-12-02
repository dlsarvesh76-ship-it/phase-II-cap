/**
 * Policy Info Website for Banking Clients
 * Authentication Controller (auth.js)
 */

document.addEventListener('DOMContentLoaded', () => {
  initRoleTabs();
  initLoginForm();
  initRegisterForm();
  initPasswordToggles();
});

/**
 * Initialize Role Switcher on login.html
 */
function initRoleTabs() {
  const tabs = document.querySelectorAll('.role-tab-btn');
  const roleInput = document.getElementById('selected_role');
  const roleHelp = document.getElementById('role_help_text');

  if (!tabs.length || !roleInput) return;

  const roleHelpTexts = {
    client: 'Client Portal: Explore, compare, and select banking policies.',
    employee: 'Bank Employee: Manage institutional policies and customer interest.',
    admin: 'Platform Admin: Oversee governance, accounts, and system analytics.'
  };

  tabs.forEach(tab => {
    tab.addEventListener('click', () => {
      tabs.forEach(t => t.classList.remove('active'));
      tab.classList.add('active');
      const role = tab.getAttribute('data-role');
      roleInput.value = role;
      if (roleHelp && roleHelpTexts[role]) {
        roleHelp.textContent = roleHelpTexts[role];
      }
    });
  });
}

/**
 * Password Visibility Toggle
 */
function initPasswordToggles() {
  const toggleButtons = document.querySelectorAll('.password-toggle-btn');
  toggleButtons.forEach(btn => {
    btn.addEventListener('click', () => {
      const targetId = btn.getAttribute('data-target');
      const input = document.getElementById(targetId);
      if (!input) return;

      const icon = btn.querySelector('i');
      if (input.type === 'password') {
        input.type = 'text';
        if (icon) {
          icon.classList.remove('bi-eye');
          icon.classList.add('bi-eye-slash');
        }
      } else {
        input.type = 'password';
        if (icon) {
          icon.classList.remove('bi-eye-slash');
          icon.classList.add('bi-eye');
        }
      }
    });
  });
}

/**
 * Login Form Submission Handler
 */
function initLoginForm() {
  const loginForm = document.getElementById('login-form');
  if (!loginForm) return;

  loginForm.addEventListener('submit', async (e) => {
    e.preventDefault();

    const identifier = document.getElementById('identifier').value.trim();
    const password = document.getElementById('password').value;
    const roleInput = document.getElementById('selected_role');
    const role = roleInput ? roleInput.value : (loginForm.getAttribute('data-default-role') || 'client');

    const submitBtn = loginForm.querySelector('button[type="submit"]');
    const originalBtnText = submitBtn.innerHTML;

    if (!identifier || !password) {
      showAlert('Please enter both your identifier/email and password.', 'warning', 'Missing Fields');
      return;
    }

    try {
      submitBtn.disabled = true;
      submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Authenticating...';

      let response;
      if (role === 'employee' && window.location.pathname.includes('/employee/')) {
        response = await window.api.employee.login({ identifier, password });
      } else {
        response = await window.api.auth.login({ identifier, password, role });
      }

      if (response && response.success && response.data) {
        showAlert('Authentication successful! Redirecting...', 'success', 'Welcome');
        window.setSession(response.data.token, response.data.user);

        // Redirect based on role
        setTimeout(() => {
          const userRole = response.data.user.role || role;
          if (userRole === 'admin') {
            window.location.href = '/admin/dashboard.html';
          } else if (userRole === 'employee') {
            window.location.href = '/employee/dashboard.html';
          } else {
            window.location.href = '/client/dashboard.html';
          }
        }, 1000);
      } else {
        showAlert(response ? response.message : 'Invalid credentials. Please try again.', 'danger', 'Login Failed');
      }
    } catch (err) {
      console.error('Login submit error:', err);
      showAlert('An unexpected network or server error occurred.', 'danger');
    } finally {
      submitBtn.disabled = false;
      submitBtn.innerHTML = originalBtnText;
    }
  });
}

/**
 * Registration Form Handler
 */
function initRegisterForm() {
  const regForm = document.getElementById('register-form');
  if (!regForm) return;

  regForm.addEventListener('submit', async (e) => {
    e.preventDefault();

    const fullName = document.getElementById('full_name').value.trim();
    const email = document.getElementById('email').value.trim();
    const phone = document.getElementById('phone') ? document.getElementById('phone').value.trim() : '';
    const password = document.getElementById('password').value;
    const confirmPassword = document.getElementById('confirm_password').value;
    const dob = document.getElementById('date_of_birth') ? document.getElementById('date_of_birth').value : '';
    const occupation = document.getElementById('occupation') ? document.getElementById('occupation').value.trim() : '';
    const annualIncome = document.getElementById('annual_income') ? parseFloat(document.getElementById('annual_income').value) : null;
    const address = document.getElementById('address') ? document.getElementById('address').value.trim() : '';

    if (!fullName || !email || !password || !confirmPassword) {
      showAlert('Please fill in all mandatory fields.', 'warning', 'Missing Details');
      return;
    }

    if (password !== confirmPassword) {
      showAlert('Passwords do not match. Please verify and retype.', 'warning', 'Validation');
      return;
    }

    if (password.length < 8) {
      showAlert('Password must contain at least 8 characters.', 'warning', 'Weak Password');
      return;
    }

    const payload = {
      full_name: fullName,
      email: email,
      phone: phone || '0000000000',
      password: password,
      date_of_birth: dob || null,
      occupation: occupation || 'Salaried',
      annual_income: annualIncome || 0.0,
      address: address || 'India'
    };

    const submitBtn = regForm.querySelector('button[type="submit"]');
    const originalText = submitBtn.innerHTML;

    try {
      submitBtn.disabled = true;
      submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Creating Account...';

      const response = await window.api.auth.register(payload);

      if (response && response.success && response.data) {
        showAlert('Registration completed successfully! Logging you in...', 'success', 'Account Created');
        window.setSession(response.data.token, response.data.user);
        setTimeout(() => {
          window.location.href = '/client/dashboard.html';
        }, 1200);
      } else {
        showAlert(response ? response.message : 'Registration failed.', 'danger', 'Registration Error');
      }
    } catch (err) {
      console.error('Registration error:', err);
      showAlert('Network error while creating account.', 'danger');
    } finally {
      submitBtn.disabled = false;
      submitBtn.innerHTML = originalText;
    }
  });
}
