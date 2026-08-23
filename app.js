/**
 * AI LOCAL BUSINESS ASSISTANT - Frontend Application Logic
 * Modern, Mobile-Responsive Single Page Application (SPA)
 */

// Global State
const state = {
  token: localStorage.getItem('ai_biz_token') || null,
  user: null,
  currency: '₹',
  taxRate: 5.0,
  settings: {},
  products: [],
  categories: [],
  customers: [],
  cart: [],
  paymentMode: 'Cash',
  charts: {
    salesTrends: null,
    categorySales: null,
    expensesCategory: null
  },
  aiHistory: []
};

// API Client with Auth Token Header
async function api(endpoint, options = {}) {
  const headers = {
    'Content-Type': 'application/json',
    ...(state.token ? { 'Authorization': `Bearer ${state.token}` } : {}),
    ...(options.headers || {})
  };

  try {
    const res = await fetch(endpoint, { ...options, headers });
    const data = await res.json().catch(() => ({}));
    
    if (res.status === 401 && !endpoint.startsWith('/api/auth/login') && !endpoint.startsWith('/api/auth/signup')) {
      handleLogout();
      throw new Error("Session expired. Please sign in again.");
    }
    
    if (!res.ok) {
      throw new Error(data.error || `HTTP ${res.status}`);
    }
    return data;
  } catch (err) {
    console.error("API error:", endpoint, err);
    throw err;
  }
}

// ----------------------------------------------------
// AUTHENTICATION LIFECYCLE
// ----------------------------------------------------

function showAuthView(view) {
  const loginCard = document.getElementById('auth-login-card');
  const signupCard = document.getElementById('auth-signup-card');
  const tabLogin = document.getElementById('auth-tab-login');
  const tabSignup = document.getElementById('auth-tab-signup');
  const loginError = document.getElementById('auth-login-error');
  const signupError = document.getElementById('auth-signup-error');

  if (loginError) loginError.classList.add('hidden');
  if (signupError) signupError.classList.add('hidden');

  if (view === 'signup') {
    if (loginCard) loginCard.classList.add('hidden');
    if (signupCard) signupCard.classList.remove('hidden');
    if (tabSignup) {
      tabSignup.className = "flex-1 py-2.5 rounded-xl transition-all duration-200 text-center bg-emerald-600 text-white shadow";
    }
    if (tabLogin) {
      tabLogin.className = "flex-1 py-2.5 rounded-xl transition-all duration-200 text-center text-slate-400 hover:text-white";
    }
  } else {
    if (signupCard) signupCard.classList.add('hidden');
    if (loginCard) loginCard.classList.remove('hidden');
    if (tabLogin) {
      tabLogin.className = "flex-1 py-2.5 rounded-xl transition-all duration-200 text-center bg-emerald-600 text-white shadow";
    }
    if (tabSignup) {
      tabSignup.className = "flex-1 py-2.5 rounded-xl transition-all duration-200 text-center text-slate-400 hover:text-white";
    }
  }
  if (window.lucide) lucide.createIcons();
}

async function checkAuthSession() {
  const authScreen = document.getElementById('auth-screen');
  const mainApp = document.getElementById('main-app-layout');

  if (!state.token) {
    if (authScreen) authScreen.classList.remove('hidden');
    if (mainApp) mainApp.classList.add('hidden');
    showAuthView('login');
    return false;
  }

  try {
    const res = await fetch('/api/auth/me', {
      headers: {
        'Authorization': `Bearer ${state.token}`
      }
    });

    if (res.ok) {
      const data = await res.json();
      if (data.success && data.user) {
        state.user = data.user;
        state.currency = data.user.currency || '₹';
        updateUserUI();
        if (authScreen) authScreen.classList.add('hidden');
        if (mainApp) mainApp.classList.remove('hidden');
        await initializeAuthenticatedApp();
        return true;
      }
    }
  } catch (err) {
    console.error("Auth check failed:", err);
  }

  // Token invalid or unauthenticated
  state.token = null;
  localStorage.removeItem('ai_biz_token');
  localStorage.removeItem('ai_biz_user');
  if (authScreen) authScreen.classList.remove('hidden');
  if (mainApp) mainApp.classList.add('hidden');
  showAuthView('login');
  return false;
}

async function handleLoginSubmit(event) {
  if (event) event.preventDefault();
  
  const emailInput = document.getElementById('login-email');
  const passwordInput = document.getElementById('login-password');
  const errorBox = document.getElementById('auth-login-error');
  const errorText = document.getElementById('auth-login-error-text');
  const btn = document.getElementById('login-submit-btn');
  const btnText = document.getElementById('login-btn-text');

  const email = emailInput ? emailInput.value.trim() : '';
  const password = passwordInput ? passwordInput.value : '';

  if (!email || !password) {
    if (errorText) errorText.textContent = "Please enter your email and password.";
    if (errorBox) errorBox.classList.remove('hidden');
    return;
  }

  if (btn) btn.disabled = true;
  if (btnText) btnText.textContent = "Signing In...";
  if (errorBox) errorBox.classList.add('hidden');

  try {
    const res = await fetch('/api/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password })
    });

    const data = await res.json().catch(() => ({}));
    if (btn) btn.disabled = false;
    if (btnText) btnText.textContent = "Sign In to Store";

    if (data.success && data.token) {
      state.token = data.token;
      state.user = data.user;
      state.currency = data.user.currency || '₹';
      localStorage.setItem('ai_biz_token', data.token);
      localStorage.setItem('ai_biz_user', JSON.stringify(data.user));

      updateUserUI();
      
      const authScreen = document.getElementById('auth-screen');
      const mainApp = document.getElementById('main-app-layout');
      if (authScreen) authScreen.classList.add('hidden');
      if (mainApp) mainApp.classList.remove('hidden');

      showToast(`Welcome back, ${data.user.owner_name || 'Store Owner'}!`, 'success');
      await initializeAuthenticatedApp();
    } else {
      if (errorText) errorText.textContent = data.error || "Invalid email or password.";
      if (errorBox) errorBox.classList.remove('hidden');
    }
  } catch (err) {
    if (btn) btn.disabled = false;
    if (btnText) btnText.textContent = "Sign In to Store";
    if (errorText) errorText.textContent = "Unable to connect to server. Please try again.";
    if (errorBox) errorBox.classList.remove('hidden');
  }
}

async function handleSignupSubmit(event) {
  if (event) event.preventDefault();

  const bizNameInput = document.getElementById('signup-biz-name');
  const ownerNameInput = document.getElementById('signup-owner-name');
  const emailInput = document.getElementById('signup-email');
  const phoneInput = document.getElementById('signup-phone');
  const pwdInput = document.getElementById('signup-password');
  const confirmPwdInput = document.getElementById('signup-confirm-password');
  const errorBox = document.getElementById('auth-signup-error');
  const errorText = document.getElementById('auth-signup-error-text');
  const btn = document.getElementById('signup-submit-btn');
  const btnText = document.getElementById('signup-btn-text');

  const business_name = bizNameInput ? bizNameInput.value.trim() : '';
  const owner_name = ownerNameInput ? ownerNameInput.value.trim() : '';
  const email = emailInput ? emailInput.value.trim() : '';
  const phone = phoneInput ? phoneInput.value.trim() : '';
  const password = pwdInput ? pwdInput.value : '';
  const confirm_password = confirmPwdInput ? confirmPwdInput.value : '';

  // Validations
  if (!business_name || !owner_name || !email || !password) {
    if (errorText) errorText.textContent = "Please fill in all required fields.";
    if (errorBox) errorBox.classList.remove('hidden');
    return;
  }

  if (password.length < 6) {
    if (errorText) errorText.textContent = "Password must be at least 6 characters long.";
    if (errorBox) errorBox.classList.remove('hidden');
    return;
  }

  if (password !== confirm_password) {
    if (errorText) errorText.textContent = "Passwords do not match. Please re-enter.";
    if (errorBox) errorBox.classList.remove('hidden');
    return;
  }

  if (btn) btn.disabled = true;
  if (btnText) btnText.textContent = "Creating Account...";
  if (errorBox) errorBox.classList.add('hidden');

  try {
    const res = await fetch('/api/auth/signup', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        business_name,
        owner_name,
        email,
        phone,
        password,
        currency: '₹'
      })
    });

    const data = await res.json().catch(() => ({}));
    if (btn) btn.disabled = false;
    if (btnText) btnText.textContent = "Create Business Account";

    if (data.success && data.token) {
      state.token = data.token;
      state.user = data.user;
      state.currency = data.user.currency || '₹';
      localStorage.setItem('ai_biz_token', data.token);
      localStorage.setItem('ai_biz_user', JSON.stringify(data.user));

      updateUserUI();

      const authScreen = document.getElementById('auth-screen');
      const mainApp = document.getElementById('main-app-layout');
      if (authScreen) authScreen.classList.add('hidden');
      if (mainApp) mainApp.classList.remove('hidden');

      showToast(`Welcome, ${owner_name}! Your store is ready.`, 'success');
      await initializeAuthenticatedApp();
    } else {
      if (errorText) errorText.textContent = data.error || "Failed to create account.";
      if (errorBox) errorBox.classList.remove('hidden');
    }
  } catch (err) {
    if (btn) btn.disabled = false;
    if (btnText) btnText.textContent = "Create Business Account";
    if (errorText) errorText.textContent = "Unable to connect to server. Please try again.";
    if (errorBox) errorBox.classList.remove('hidden');
  }
}

function handleLogout() {
  state.token = null;
  state.user = null;
  state.cart = [];
  localStorage.removeItem('ai_biz_token');
  localStorage.removeItem('ai_biz_user');

  const authScreen = document.getElementById('auth-screen');
  const mainApp = document.getElementById('main-app-layout');
  if (mainApp) mainApp.classList.add('hidden');
  if (authScreen) authScreen.classList.remove('hidden');

  showAuthView('login');
  showToast("You have been signed out.", "info");
}

function updateUserUI() {
  if (!state.user) return;
  const storeNameEl = document.getElementById('sidebar-store-name');
  const ownerNameEl = document.getElementById('sidebar-owner-name');
  const mobileHeaderStore = document.getElementById('mobile-header-store-sub');
  const adminBadge = document.getElementById('sidebar-admin-badge');
  const navAdminBtn = document.getElementById('nav-admin-btn');

  if (storeNameEl) storeNameEl.textContent = state.user.business_name || 'My Store';
  if (ownerNameEl) ownerNameEl.textContent = state.user.owner_name || 'Store Owner';
  if (mobileHeaderStore) mobileHeaderStore.textContent = state.user.business_name || 'My Store';

  const isAdmin = state.user.role === 'admin';
  if (adminBadge) {
    if (isAdmin) adminBadge.classList.remove('hidden');
    else adminBadge.classList.add('hidden');
  }
  if (navAdminBtn) {
    if (isAdmin) navAdminBtn.classList.remove('hidden');
    else navAdminBtn.classList.add('hidden');
  }
}

// ----------------------------------------------------
// INITIALIZATION & TAB SWITCHING
// ----------------------------------------------------

async function initializeAuthenticatedApp() {
  await loadSettings();
  await Promise.all([
    loadDashboardData(),
    loadProducts(),
    loadCustomers(),
    loadExpenses()
  ]);
  switchTab('dashboard');
}

function switchTab(tabId) {
  // Check admin permission
  if (tabId === 'admin' && (!state.user || state.user.role !== 'admin')) {
    showToast("Access Denied: Admin role required", "error");
    switchTab('dashboard');
    return;
  }

  // 1. Hide all tab views
  document.querySelectorAll('.tab-view').forEach(view => {
    view.classList.add('hidden');
  });

  // 2. Show active tab view
  const targetView = document.getElementById(`view-${tabId}`);
  if (targetView) {
    targetView.classList.remove('hidden');
  }

  // 3. Update sidebar active styles
  document.querySelectorAll('nav .nav-item').forEach(btn => {
    btn.classList.remove('active', 'bg-slate-800', 'text-white');
    if (btn.getAttribute('data-nav') === tabId) {
      btn.classList.add('active', 'bg-slate-800', 'text-white');
    }
  });

  // 4. Update mobile bottom navigation buttons
  document.querySelectorAll('.mobile-nav-btn').forEach(btn => {
    btn.classList.remove('text-emerald-600', 'dark:text-emerald-400', 'font-bold');
    btn.classList.add('text-slate-500', 'dark:text-slate-400');
    if (btn.getAttribute('data-target') === tabId) {
      btn.classList.remove('text-slate-500', 'dark:text-slate-400');
      btn.classList.add('text-emerald-600', 'dark:text-emerald-400', 'font-bold');
    }
  });

  // 5. Update header titles
  const titles = {
    'dashboard': ['Business Dashboard', 'Real-time overview of sales, stock & AI co-pilot insights'],
    'billing': ['Billing & POS Terminal', 'Fast barcode/search checkout, instant receipt & customer ledger'],
    'inventory': ['Inventory & Stock Management', 'Manage product catalogue, cost prices & stock alert levels'],
    'ai-assistant': ['AI Business Co-Pilot', 'Real-time AI assistance grounded in your store data'],
    'customers': ['Customer Management & CRM', 'Track customer purchase history, khata & repeat visits'],
    'analytics': ['Analytics, Margins & Expenses', 'Profit breakdown, slow-moving items & store expense ledger'],
    'settings': ['Store Settings & Gemini AI', 'Business profile, tax rates & AI model setup'],
    'admin': ['Platform Administration Console', 'System metrics, registered business directory & platform volume']
  };

  if (titles[tabId]) {
    const titleEl = document.getElementById('header-page-title');
    const subEl = document.getElementById('header-page-subtitle');
    if (titleEl) titleEl.textContent = titles[tabId][0];
    if (subEl) subEl.textContent = titles[tabId][1];
  }

  // 6. Close mobile sidebar drawer if open
  const sidebar = document.getElementById('sidebar');
  if (sidebar && !sidebar.classList.contains('-translate-x-full')) {
    sidebar.classList.add('-translate-x-full');
  }

  // 7. Refresh specific tab data if needed
  if (tabId === 'dashboard') loadDashboardData();
  if (tabId === 'billing') renderPOSCatalog();
  if (tabId === 'inventory') renderInventoryTable();
  if (tabId === 'customers') renderCustomersTable();
  if (tabId === 'analytics') loadAnalyticsData();
  if (tabId === 'admin') loadAdminData();
}

async function loadAdminData() {
  if (!state.user || state.user.role !== 'admin') return;

  try {
    const res = await api('/api/admin/overview');
    if (!res.success) return;

    const stats = res.stats || {};
    const stores = res.stores || [];

    setText('admin-stat-stores', stats.total_businesses || 0);
    setText('admin-stat-gmv', `${state.currency}${formatNum(stats.platform_gmv)}`);
    setText('admin-stat-profit', `${state.currency}${formatNum(stats.platform_profit)}`);
    setText('admin-stat-bills', stats.total_transactions || 0);

    const tbody = document.getElementById('admin-stores-tbody');
    if (tbody) {
      if (stores.length === 0) {
        tbody.innerHTML = `<tr><td colspan="8" class="text-center py-6 text-slate-400">No stores registered yet</td></tr>`;
      } else {
        tbody.innerHTML = stores.map(s => {
          const isAdminStore = s.role === 'admin';
          const roleBadge = isAdminStore 
            ? `<span class="px-2 py-0.5 rounded-full text-[10px] font-extrabold bg-amber-500/20 text-amber-400 border border-amber-500/30 uppercase">Admin</span>`
            : `<span class="px-2 py-0.5 rounded-full text-[10px] font-bold bg-slate-200 dark:bg-slate-700 text-slate-700 dark:text-slate-300">Merchant</span>`;

          const phoneDisplay = (s.phone && s.phone !== 'Not provided' && !s.phone.includes('@')) ? escapeHtml(s.phone) : 'Not provided';

          return `
            <tr class="hover:bg-slate-50 dark:hover:bg-slate-800/50 transition-colors">
              <td class="p-3.5 sm:p-4">
                <div class="font-bold text-xs sm:text-sm text-slate-900 dark:text-white">${escapeHtml(s.business_name)}</div>
                <div class="text-[10px] text-slate-400 font-mono">${escapeHtml(s.id)}</div>
              </td>
              <td class="p-3.5 sm:p-4 text-xs font-semibold text-slate-700 dark:text-slate-200">${escapeHtml(s.owner_name || '-')}</td>
              <td class="p-3.5 sm:p-4 text-xs font-mono text-slate-600 dark:text-slate-300">${escapeHtml(s.email)}</td>
              <td class="p-3.5 sm:p-4 text-xs text-slate-500">${phoneDisplay}</td>
              <td class="p-3.5 sm:p-4 text-xs font-bold text-slate-800 dark:text-slate-200">${s.product_count || 0} items</td>
              <td class="p-3.5 sm:p-4 text-xs font-black text-emerald-600 dark:text-emerald-400">${s.currency || state.currency}${formatNum(s.total_sales || 0)}</td>
              <td class="p-3.5 sm:p-4">${roleBadge}</td>
              <td class="p-3.5 sm:p-4 text-right text-slate-400 text-[11px]">${formatDate(s.created_at)}</td>
            </tr>
          `;
        }).join('');
      }
    }
  } catch (err) {
    console.error("Admin overview error:", err);
    showToast("Failed to load admin overview: " + err.message, "error");
  }
}

function toggleMobileDrawer() {
  const sidebar = document.getElementById('sidebar');
  if (sidebar) {
    sidebar.classList.toggle('-translate-x-full');
  }
}

function scrollToCartDrawer() {
  const checkoutSec = document.getElementById('pos-checkout-section');
  if (checkoutSec) {
    checkoutSec.scrollIntoView({ behavior: 'smooth' });
  }
}

// ----------------------------------------------------
// SETTINGS MODULE
// ----------------------------------------------------

async function loadSettings() {
  try {
    const res = await api('/api/settings');
    if (res.success && res.settings) {
      state.settings = res.settings;
      state.currency = res.settings.currency || '₹';
      state.taxRate = res.settings.tax_rate !== undefined ? parseFloat(res.settings.tax_rate) : 0.0;

      // Populate form
      const s = res.settings;
      setVal('setting-biz-name', s.business_name || '');
      setVal('setting-owner-name', s.owner_name || '');
      const cleanPhone = (s.phone && !s.phone.includes('@')) ? s.phone : '';
      setVal('setting-phone', cleanPhone);
      setVal('setting-currency', s.currency || '₹');
      setVal('setting-tax-rate', s.tax_rate !== undefined ? s.tax_rate : 0);
      setVal('setting-receipt-msg', s.receipt_message || '');
      setVal('setting-address', s.address || '');
      setVal('setting-gemini-model', s.ai_model || 'gemini-2.5-flash');

      const taxLabel = document.getElementById('pos-tax-rate-label');
      if (taxLabel) taxLabel.textContent = state.taxRate;
    }
  } catch (err) {
    console.error("Failed to load settings:", err);
  }
}

async function saveSettings(e) {
  if (e) e.preventDefault();
  const payload = {
    business_name: getVal('setting-biz-name'),
    owner_name: getVal('setting-owner-name'),
    phone: getVal('setting-phone'),
    currency: getVal('setting-currency'),
    tax_rate: parseFloat(getVal('setting-tax-rate')) || 0,
    receipt_message: getVal('setting-receipt-msg'),
    address: getVal('setting-address'),
    gemini_api_key: getVal('setting-gemini-key'),
    ai_model: getVal('setting-gemini-model')
  };

  try {
    const res = await api('/api/settings', {
      method: 'POST',
      body: JSON.stringify(payload)
    });
    if (res.success) {
      state.currency = payload.currency;
      state.taxRate = payload.tax_rate;
      if (state.user) {
        state.user.business_name = payload.business_name;
        state.user.owner_name = payload.owner_name;
        state.user.currency = payload.currency;
      }
      updateUserUI();
      showToast("Store settings saved successfully!", "success");
      loadDashboardData();
    }
  } catch (err) {
    showToast("Error saving settings: " + err.message, "error");
  }
}

// ----------------------------------------------------
// DASHBOARD MODULE
// ----------------------------------------------------

async function loadDashboardData() {
  try {
    const res = await api('/api/dashboard');
    if (!res.success || !res.data) return;
    const d = res.data;

    // Stat Cards
    setText('stat-today-sales', `${state.currency}${formatNum(d.today_sales)}`);
    setText('stat-today-orders', `${d.today_orders} bills today`);
    setText('stat-today-profit', `${state.currency}${formatNum(d.today_profit)}`);
    setText('stat-total-customers', d.total_customers || 0);
    setText('stat-low-stock-count', d.low_stock_count || 0);
    setText('stat-inventory-val', `Valuation: ${state.currency}${formatNum(d.inventory_valuation)}`);

    // Low stock alert banner
    const alertBanner = document.getElementById('dashboard-low-stock-alert');
    const lowStockPill = document.getElementById('sidebar-low-stock-pill');
    if (d.low_stock_count > 0) {
      if (alertBanner) alertBanner.classList.remove('hidden');
      setText('dashboard-low-stock-text', `⚠️ ${d.low_stock_count} products are below minimum stock. Restock soon to avoid lost sales.`);
      if (lowStockPill) {
        lowStockPill.textContent = d.low_stock_count;
        lowStockPill.classList.remove('hidden');
      }
    } else {
      if (alertBanner) alertBanner.classList.add('hidden');
      if (lowStockPill) lowStockPill.classList.add('hidden');
    }

    // Top Selling Products
    const topProdContainer = document.getElementById('dashboard-top-products-list');
    if (topProdContainer) {
      if (!d.top_selling_products || d.top_selling_products.length === 0) {
        topProdContainer.innerHTML = `<p class="text-xs text-slate-400 py-4 text-center">No sales recorded yet. Start billing items!</p>`;
      } else {
        topProdContainer.innerHTML = d.top_selling_products.map((item, idx) => `
          <div class="flex items-center justify-between p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-100 dark:border-slate-800">
            <div class="flex items-center space-x-3">
              <span class="w-6 h-6 rounded-lg bg-emerald-100 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300 font-extrabold text-xs flex items-center justify-center">${idx + 1}</span>
              <div>
                <h4 class="font-bold text-xs text-slate-900 dark:text-white truncate max-w-[160px] sm:max-w-[200px]">${escapeHtml(item.product_name)}</h4>
                <p class="text-[10px] text-slate-400">${item.total_qty} units sold</p>
              </div>
            </div>
            <span class="font-black text-xs text-slate-900 dark:text-white">${state.currency}${formatNum(item.total_revenue)}</span>
          </div>
        `).join('');
      }
    }

    // Recent Sales
    const recentTxTbody = document.getElementById('dashboard-recent-tx-tbody');
    if (recentTxTbody) {
      if (!d.recent_transactions || d.recent_transactions.length === 0) {
        recentTxTbody.innerHTML = `<tr><td colspan="4" class="text-center py-4 text-slate-400">No transactions recorded yet</td></tr>`;
      } else {
        recentTxTbody.innerHTML = d.recent_transactions.slice(0, 6).map(tx => `
          <tr class="hover:bg-slate-50/50 dark:hover:bg-slate-800/40">
            <td class="py-2.5 pl-2 sm:pl-0 font-medium text-slate-900 dark:text-white">${escapeHtml(tx.customer_name || 'Walk-in')}</td>
            <td class="py-2.5 font-bold text-emerald-600 dark:text-emerald-400">${state.currency}${formatNum(tx.total)}</td>
            <td class="py-2.5"><span class="px-2 py-0.5 rounded text-[10px] font-bold bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300">${escapeHtml(tx.payment_method)}</span></td>
            <td class="py-2.5 pr-2 sm:pr-0 text-right text-[11px] text-slate-400">${formatTime(tx.created_at)}</td>
          </tr>
        `).join('');
      }
    }

    // Sales Chart
    renderSalesTrendsChart(d.sales_chart || []);

  } catch (err) {
    console.error("Dashboard error:", err);
  }
}

function renderSalesTrendsChart(chartData) {
  const canvas = document.getElementById('salesTrendsChart');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');

  let labels = [];
  let revenueData = [];
  let profitData = [];

  if (chartData.length > 0) {
    labels = chartData.map(d => {
      const parts = d.day.split('-');
      return `${parts[2]}/${parts[1]}`;
    });
    revenueData = chartData.map(d => d.revenue);
    profitData = chartData.map(d => d.profit);
  } else {
    labels = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
    revenueData = [0, 0, 0, 0, 0, 0, 0];
    profitData = [0, 0, 0, 0, 0, 0, 0];
  }

  if (state.charts.salesTrends) {
    state.charts.salesTrends.destroy();
  }

  state.charts.salesTrends = new Chart(ctx, {
    type: 'line',
    data: {
      labels,
      datasets: [
        {
          label: 'Revenue',
          data: revenueData,
          borderColor: '#10b981',
          backgroundColor: 'rgba(16, 185, 129, 0.1)',
          fill: true,
          tension: 0.35,
          borderWidth: 2.5
        },
        {
          label: 'Profit',
          data: profitData,
          borderColor: '#0d9488',
          backgroundColor: 'transparent',
          borderDash: [4, 4],
          tension: 0.35,
          borderWidth: 2
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'top',
          labels: { boxWidth: 12, font: { size: 11 } }
        }
      },
      scales: {
        y: {
          beginAtZero: true,
          ticks: {
            font: { size: 10 },
            callback: v => `${state.currency}${v}`
          }
        },
        x: {
          ticks: { font: { size: 10 } }
        }
      }
    }
  });
}

function showLowStockInventory() {
  switchTab('inventory');
  const checkbox = document.getElementById('inventory-low-stock-checkbox');
  if (checkbox) {
    checkbox.checked = true;
    renderInventoryTable();
  }
}

// ----------------------------------------------------
// INVENTORY MODULE
// ----------------------------------------------------

async function loadProducts() {
  try {
    const res = await api('/api/products');
    if (res.success) {
      state.products = res.products || [];
      state.categories = res.categories || [];
      populateCategoryDropdowns();
      renderInventoryTable();
    }
  } catch (err) {
    console.error("Failed to load products:", err);
  }
}

function populateCategoryDropdowns() {
  const filter = document.getElementById('inventory-category-filter');
  if (!filter) return;
  const currentVal = filter.value;
  filter.innerHTML = `<option value="All">All Categories</option>` +
    state.categories.map(c => `<option value="${escapeHtml(c)}">${escapeHtml(c)}</option>`).join('');
  filter.value = currentVal || "All";
}

function renderInventoryTable() {
  const tbody = document.getElementById('inventory-table-tbody');
  const emptyState = document.getElementById('inventory-empty-state');
  if (!tbody) return;

  const search = (document.getElementById('inventory-search-input')?.value || '').toLowerCase();
  const category = document.getElementById('inventory-category-filter')?.value || 'All';
  const lowStockOnly = document.getElementById('inventory-low-stock-checkbox')?.checked || false;

  const filtered = state.products.filter(p => {
    const matchSearch = p.name.toLowerCase().includes(search) || (p.sku && p.sku.toLowerCase().includes(search)) || (p.supplier && p.supplier.toLowerCase().includes(search));
    const matchCat = category === 'All' || p.category === category;
    const matchStock = !lowStockOnly || (p.stock <= p.min_stock);
    return matchSearch && matchCat && matchStock;
  });

  if (filtered.length === 0) {
    tbody.innerHTML = '';
    if (emptyState) emptyState.classList.remove('hidden');
    return;
  }

  if (emptyState) emptyState.classList.add('hidden');
  tbody.innerHTML = filtered.map(p => {
    const isLow = p.stock <= p.min_stock;
    const stockBadge = isLow 
      ? `<span class="px-2 py-0.5 rounded-full text-[10px] font-extrabold bg-rose-500/20 text-rose-500 border border-rose-500/30">Low (${p.stock} ${p.unit})</span>`
      : `<span class="px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-500/20 text-emerald-600 dark:text-emerald-400">${p.stock} ${p.unit}</span>`;

    return `
      <tr class="hover:bg-slate-50 dark:hover:bg-slate-800/50 transition-colors">
        <td class="p-3.5 sm:p-4">
          <div class="font-bold text-xs sm:text-sm text-slate-900 dark:text-white">${escapeHtml(p.name)}</div>
          <div class="text-[10px] text-slate-400 font-mono">${escapeHtml(p.sku || '')}</div>
        </td>
        <td class="p-3.5 sm:p-4 text-slate-600 dark:text-slate-300 font-medium">${escapeHtml(p.category)}</td>
        <td class="p-3.5 sm:p-4 font-black text-slate-900 dark:text-white">${state.currency}${formatNum(p.selling_price)}</td>
        <td class="p-3.5 sm:p-4 text-slate-500 dark:text-slate-400">${state.currency}${formatNum(p.purchase_price)}</td>
        <td class="p-3.5 sm:p-4">${stockBadge}</td>
        <td class="p-3.5 sm:p-4 text-slate-400">${p.min_stock} ${p.unit}</td>
        <td class="p-3.5 sm:p-4 text-slate-500 dark:text-slate-400 text-[11px]">${escapeHtml(p.supplier || '-')}</td>
        <td class="p-3.5 sm:p-4 text-right space-x-1 whitespace-nowrap">
          <button onclick="openStockAdjustModal('${p.id}')" class="px-2 py-1 rounded-lg bg-emerald-50 dark:bg-emerald-950/40 text-emerald-600 dark:text-emerald-400 hover:bg-emerald-100 text-xs font-bold" title="Adjust Stock">
            ± Stock
          </button>
          <button onclick="editProduct('${p.id}')" class="p-1.5 rounded-lg text-slate-400 hover:text-slate-600 dark:hover:text-white" title="Edit Product">
            <i data-lucide="edit" class="w-3.5 h-3.5"></i>
          </button>
          <button onclick="deleteProduct('${p.id}')" class="p-1.5 rounded-lg text-rose-400 hover:text-rose-600" title="Delete Product">
            <i data-lucide="trash-2" class="w-3.5 h-3.5"></i>
          </button>
        </td>
      </tr>
    `;
  }).join('');

  if (window.lucide) lucide.createIcons();
}

// Product Modal Handlers
function openProductModal() {
  setVal('prod-id', '');
  setVal('prod-name', '');
  setVal('prod-category', '');
  setVal('prod-unit', 'pcs');
  setVal('prod-selling-price', '');
  setVal('prod-purchase-price', '');
  setVal('prod-stock', '10');
  setVal('prod-min-stock', '5');
  setVal('prod-supplier', '');
  setVal('prod-sku', '');
  setText('modal-product-title', 'Add New Product');

  const modal = document.getElementById('modal-product');
  if (modal) modal.classList.remove('hidden');
}

function closeProductModal() {
  const modal = document.getElementById('modal-product');
  if (modal) modal.classList.add('hidden');
}

function editProduct(prodId) {
  const p = state.products.find(x => x.id === prodId);
  if (!p) return;
  setVal('prod-id', p.id);
  setVal('prod-name', p.name);
  setVal('prod-category', p.category);
  setVal('prod-unit', p.unit || 'pcs');
  setVal('prod-selling-price', p.selling_price);
  setVal('prod-purchase-price', p.purchase_price);
  setVal('prod-stock', p.stock);
  setVal('prod-min-stock', p.min_stock);
  setVal('prod-supplier', p.supplier || '');
  setVal('prod-sku', p.sku || '');
  setText('modal-product-title', 'Edit Product');

  const modal = document.getElementById('modal-product');
  if (modal) modal.classList.remove('hidden');
}

async function handleProductFormSubmit(e) {
  e.preventDefault();
  const id = getVal('prod-id');
  const payload = {
    name: getVal('prod-name'),
    category: getVal('prod-category'),
    unit: getVal('prod-unit'),
    selling_price: parseFloat(getVal('prod-selling-price')),
    purchase_price: parseFloat(getVal('prod-purchase-price') || 0),
    stock: parseFloat(getVal('prod-stock')),
    min_stock: parseFloat(getVal('prod-min-stock') || 5),
    supplier: getVal('prod-supplier'),
    sku: getVal('prod-sku')
  };

  try {
    if (id) {
      await api(`/api/products/${id}`, { method: 'PUT', body: JSON.stringify(payload) });
      showToast("Product updated successfully!", "success");
    } else {
      await api('/api/products', { method: 'POST', body: JSON.stringify(payload) });
      showToast("Product added to inventory!", "success");
    }
    closeProductModal();
    await loadProducts();
    loadDashboardData();
  } catch (err) {
    showToast("Error: " + err.message, "error");
  }
}

async function deleteProduct(prodId) {
  if (!confirm("Are you sure you want to delete this product?")) return;
  try {
    await api(`/api/products/${prodId}`, { method: 'DELETE' });
    showToast("Product deleted.", "info");
    await loadProducts();
    loadDashboardData();
  } catch (err) {
    showToast("Delete failed: " + err.message, "error");
  }
}

// Stock Adjustment Modal
let adjustingProductId = null;
function openStockAdjustModal(prodId) {
  const p = state.products.find(x => x.id === prodId);
  if (!p) return;
  adjustingProductId = prodId;
  setText('adjust-prod-name', p.name);
  setText('adjust-current-stock', `${p.stock} ${p.unit}`);
  setVal('adjust-delta', '10');

  const modal = document.getElementById('modal-stock-adjust');
  if (modal) modal.classList.remove('hidden');
}

function closeStockAdjustModal() {
  const modal = document.getElementById('modal-stock-adjust');
  if (modal) modal.classList.add('hidden');
  adjustingProductId = null;
}

function setAdjustDelta(d) {
  setVal('adjust-delta', d);
}

async function submitStockAdjustment() {
  if (!adjustingProductId) return;
  const delta = parseFloat(getVal('adjust-delta')) || 0;
  const reason = getVal('adjust-reason');

  try {
    const res = await api('/api/products/adjust-stock', {
      method: 'POST',
      body: JSON.stringify({ product_id: adjustingProductId, delta, reason })
    });
    if (res.success) {
      showToast(res.message || "Stock adjusted!", "success");
      closeStockAdjustModal();
      await loadProducts();
      loadDashboardData();
    }
  } catch (err) {
    showToast("Adjustment error: " + err.message, "error");
  }
}

// ----------------------------------------------------
// BILLING / POS MODULE
// ----------------------------------------------------

function renderPOSCatalog() {
  const grid = document.getElementById('pos-product-grid');
  const chipsContainer = document.getElementById('pos-category-chips');
  if (!grid) return;

  const search = (document.getElementById('pos-search-input')?.value || '').toLowerCase();
  
  // Category Chips
  if (chipsContainer) {
    const activeCat = chipsContainer.getAttribute('data-active-cat') || 'All';
    chipsContainer.innerHTML = `<button onclick="filterPOSCat('All')" class="px-3 py-1.5 rounded-xl text-xs font-bold whitespace-nowrap transition-colors ${activeCat === 'All' ? 'bg-emerald-600 text-white' : 'bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300'}">All</button>` +
      state.categories.map(c => `
        <button onclick="filterPOSCat('${escapeHtml(c)}')" class="px-3 py-1.5 rounded-xl text-xs font-bold whitespace-nowrap transition-colors ${activeCat === c ? 'bg-emerald-600 text-white' : 'bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300'}">${escapeHtml(c)}</button>
      `).join('');
  }

  const activeCat = chipsContainer?.getAttribute('data-active-cat') || 'All';
  const filtered = state.products.filter(p => {
    const matchSearch = p.name.toLowerCase().includes(search) || (p.sku && p.sku.toLowerCase().includes(search));
    const matchCat = activeCat === 'All' || p.category === activeCat;
    return matchSearch && matchCat;
  });

  if (filtered.length === 0) {
    grid.innerHTML = `<div class="col-span-full py-8 text-center text-slate-400 text-xs font-medium">No products match search</div>`;
    return;
  }

  grid.innerHTML = filtered.map(p => {
    const isOut = p.stock <= 0;
    return `
      <div onclick="${isOut ? '' : `addToCart('${p.id}')`}" class="p-3 sm:p-3.5 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-800/70 hover:border-emerald-500 transition-all cursor-pointer flex flex-col justify-between select-none active:scale-95 ${isOut ? 'opacity-50 cursor-not-allowed' : ''}">
        <div>
          <div class="text-[10px] text-emerald-600 dark:text-emerald-400 font-bold uppercase tracking-wider">${escapeHtml(p.category)}</div>
          <h4 class="font-bold text-xs sm:text-sm text-slate-900 dark:text-white line-clamp-2 mt-0.5">${escapeHtml(p.name)}</h4>
        </div>
        <div class="mt-2 flex items-center justify-between">
          <span class="font-black text-xs sm:text-sm text-slate-900 dark:text-white">${state.currency}${formatNum(p.selling_price)}</span>
          <span class="text-[10px] text-slate-400 font-medium">${p.stock} left</span>
        </div>
      </div>
    `;
  }).join('');

  // Populate Customer Dropdown
  const custSelect = document.getElementById('pos-customer-select');
  if (custSelect) {
    const curCust = custSelect.value;
    custSelect.innerHTML = `<option value="">Walk-in Customer</option>` +
      state.customers.map(c => `<option value="${c.id}">${escapeHtml(c.name)} (${c.phone})</option>`).join('');
    custSelect.value = curCust || "";
  }

  renderPOSCart();
}

function filterPOSCat(cat) {
  const chips = document.getElementById('pos-category-chips');
  if (chips) chips.setAttribute('data-active-cat', cat);
  renderPOSCatalog();
}

function addToCart(prodId) {
  const p = state.products.find(x => x.id === prodId);
  if (!p) return;

  const existing = state.cart.find(x => x.product_id === prodId);
  if (existing) {
    if (existing.quantity + 1 > p.stock) {
      showToast(`Only ${p.stock} units available in stock!`, "warning");
      return;
    }
    existing.quantity += 1;
  } else {
    if (p.stock <= 0) {
      showToast("Item is out of stock!", "warning");
      return;
    }
    state.cart.push({
      product_id: p.id,
      name: p.name,
      unit: p.unit || 'pcs',
      unit_price: p.selling_price,
      purchase_price: p.purchase_price,
      quantity: 1,
      stock: p.stock
    });
  }

  renderPOSCart();
}

function updateCartQty(prodId, delta) {
  const item = state.cart.find(x => x.product_id === prodId);
  if (!item) return;

  const newQty = item.quantity + delta;
  if (newQty <= 0) {
    state.cart = state.cart.filter(x => x.product_id !== prodId);
  } else {
    if (newQty > item.stock) {
      showToast(`Cannot exceed current stock (${item.stock})`, "warning");
      return;
    }
    item.quantity = newQty;
  }
  renderPOSCart();
}

function removeFromCart(prodId) {
  state.cart = state.cart.filter(x => x.product_id !== prodId);
  renderPOSCart();
}

function clearPOSCart() {
  state.cart = [];
  renderPOSCart();
}

function renderPOSCart() {
  const container = document.getElementById('pos-cart-items');
  const emptyMsg = document.getElementById('pos-empty-cart-msg');
  const checkoutBtn = document.getElementById('pos-checkout-btn');
  const mobileFloatingBar = document.getElementById('mobile-floating-cart-bar');
  const mobileFloatingText = document.getElementById('mobile-floating-cart-text');
  const mobileFloatingTotal = document.getElementById('mobile-floating-cart-total');

  if (!container) return;

  if (state.cart.length === 0) {
    container.innerHTML = '';
    if (emptyMsg) emptyMsg.classList.remove('hidden');
    if (checkoutBtn) checkoutBtn.disabled = true;
    if (mobileFloatingBar) mobileFloatingBar.classList.add('hidden');
    recalculatePOSCart();
    return;
  }

  if (emptyMsg) emptyMsg.classList.add('hidden');
  if (checkoutBtn) checkoutBtn.disabled = false;

  container.innerHTML = state.cart.map(item => `
    <div class="py-2 flex items-center justify-between">
      <div class="flex-1 pr-2 min-w-0">
        <h5 class="font-bold text-xs text-slate-900 dark:text-white truncate">${escapeHtml(item.name)}</h5>
        <p class="text-[10px] text-slate-400">${state.currency}${formatNum(item.unit_price)} × ${item.quantity} = <strong>${state.currency}${formatNum(item.unit_price * item.quantity)}</strong></p>
      </div>
      <div class="flex items-center space-x-1.5 shrink-0">
        <button onclick="updateCartQty('${item.product_id}', -1)" class="w-6 h-6 rounded-lg bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 font-black text-xs flex items-center justify-center hover:bg-slate-200">-</button>
        <span class="w-6 text-center text-xs font-bold text-slate-900 dark:text-white">${item.quantity}</span>
        <button onclick="updateCartQty('${item.product_id}', 1)" class="w-6 h-6 rounded-lg bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 font-black text-xs flex items-center justify-center hover:bg-slate-200">+</button>
        <button onclick="removeFromCart('${item.product_id}')" class="p-1 text-rose-400 hover:text-rose-600 ml-1">
          <i data-lucide="trash" class="w-3.5 h-3.5"></i>
        </button>
      </div>
    </div>
  `).join('');

  if (window.lucide) lucide.createIcons();
  recalculatePOSCart();

  // Update mobile floating checkout bar
  if (mobileFloatingBar && state.cart.length > 0) {
    mobileFloatingBar.classList.remove('hidden');
    const totalCount = state.cart.reduce((sum, i) => sum + i.quantity, 0);
    const subtotal = state.cart.reduce((sum, i) => sum + (i.unit_price * i.quantity), 0);
    if (mobileFloatingText) mobileFloatingText.textContent = `${totalCount} item${totalCount > 1 ? 's' : ''}`;
    if (mobileFloatingTotal) mobileFloatingTotal.textContent = `${state.currency}${formatNum(subtotal)}`;
  }
}

function recalculatePOSCart() {
  const subtotal = state.cart.reduce((sum, i) => sum + (i.unit_price * i.quantity), 0);
  const discount = parseFloat(document.getElementById('pos-discount-input')?.value || 0);
  const taxRate = state.taxRate || 0;
  
  const taxAmount = (subtotal - discount > 0 && taxRate > 0) 
    ? Math.round((subtotal - discount) * (taxRate / 100) * 100) / 100 
    : 0;

  const grandTotal = Math.max(0, subtotal - discount + taxAmount);

  setText('pos-subtotal', `${state.currency}${formatNum(subtotal)}`);
  setText('pos-tax-amount', `${state.currency}${formatNum(taxAmount)}`);
  setText('pos-grand-total', `${state.currency}${formatNum(grandTotal)}`);
}

function selectPaymentMode(mode) {
  state.paymentMode = mode;
  document.querySelectorAll('.pay-mode-btn').forEach(btn => {
    btn.classList.remove('active', 'bg-emerald-600', 'text-white', 'border-emerald-600');
    btn.classList.add('border-slate-300', 'dark:border-slate-700', 'text-slate-700', 'dark:text-slate-300');
    if (btn.getAttribute('data-mode') === mode) {
      btn.classList.add('active', 'bg-emerald-600', 'text-white', 'border-emerald-600');
      btn.classList.remove('text-slate-700', 'dark:text-slate-300');
    }
  });
}

async function processPOSCheckout() {
  if (state.cart.length === 0) return;

  const custSelect = document.getElementById('pos-customer-select');
  const custId = custSelect ? custSelect.value : null;
  const custName = custId ? custSelect.options[custSelect.selectedIndex].text.split('(')[0].trim() : 'Walk-in Customer';
  const discount = parseFloat(document.getElementById('pos-discount-input')?.value || 0);

  const payload = {
    items: state.cart.map(i => ({ product_id: i.product_id, quantity: i.quantity })),
    customer_id: custId || null,
    customer_name: custName,
    discount: discount,
    tax_rate: state.taxRate,
    payment_method: state.paymentMode,
    notes: ""
  };

  try {
    const res = await api('/api/billing/checkout', {
      method: 'POST',
      body: JSON.stringify(payload)
    });

    if (res.success) {
      showToast("Bill Generated & Paid!", "success");
      openReceiptModal(res);
      clearPOSCart();
      await loadProducts();
      loadDashboardData();
    }
  } catch (err) {
    showToast("Checkout error: " + err.message, "error");
  }
}

// Receipt Modal Handler
function openReceiptModal(txData) {
  setText('receipt-biz-name', state.settings.business_name || 'My Local Store');
  setText('receipt-biz-address', state.settings.address || '');
  setText('receipt-biz-phone', state.settings.phone ? `Phone: ${state.settings.phone}` : '');
  setText('receipt-id', txData.transaction_id || 'TX-1001');
  setText('receipt-customer', txData.customer_name || 'Walk-in');
  setText('receipt-mode', txData.payment_method || 'Cash');
  setText('receipt-date', new Date().toLocaleDateString('en-GB'));
  setText('receipt-footer-msg', state.settings.receipt_message || 'Thank you for shopping with us!');

  const tbody = document.getElementById('receipt-items-tbody');
  if (tbody) {
    tbody.innerHTML = (txData.items || []).map(i => `
      <tr>
        <td class="py-1">${escapeHtml(i.product_name)}</td>
        <td class="py-1 text-center">${i.quantity}</td>
        <td class="py-1 text-right">${state.currency}${formatNum(i.unit_price)}</td>
        <td class="py-1 text-right font-bold">${state.currency}${formatNum(i.total)}</td>
      </tr>
    `).join('');
  }

  setText('receipt-subtotal', `${state.currency}${formatNum(txData.subtotal)}`);
  setText('receipt-discount', `-${state.currency}${formatNum(txData.discount)}`);
  setText('receipt-tax', `${state.currency}${formatNum(txData.tax)}`);
  setText('receipt-grand-total', `${state.currency}${formatNum(txData.total)}`);

  const modal = document.getElementById('modal-receipt');
  if (modal) modal.classList.remove('hidden');
}

function closeReceiptModal() {
  const modal = document.getElementById('modal-receipt');
  if (modal) modal.classList.add('hidden');
}

// ----------------------------------------------------
// CUSTOMERS MODULE
// ----------------------------------------------------

async function loadCustomers() {
  try {
    const res = await api('/api/customers');
    if (res.success) {
      state.customers = res.customers || [];
      renderCustomersTable();
    }
  } catch (err) {
    console.error("Failed to load customers:", err);
  }
}

function renderCustomersTable() {
  const tbody = document.getElementById('customers-table-tbody');
  const emptyState = document.getElementById('customers-empty-state');
  if (!tbody) return;

  const search = (document.getElementById('customers-search-input')?.value || '').toLowerCase();
  const filtered = state.customers.filter(c => {
    return c.name.toLowerCase().includes(search) || c.phone.includes(search) || (c.notes && c.notes.toLowerCase().includes(search));
  });

  if (filtered.length === 0) {
    tbody.innerHTML = '';
    if (emptyState) emptyState.classList.remove('hidden');
    return;
  }

  if (emptyState) emptyState.classList.add('hidden');
  tbody.innerHTML = filtered.map(c => `
    <tr class="hover:bg-slate-50 dark:hover:bg-slate-800/50 transition-colors">
      <td class="p-3.5 sm:p-4">
        <div class="font-bold text-xs sm:text-sm text-slate-900 dark:text-white">${escapeHtml(c.name)}</div>
        <div class="text-[10px] text-slate-400">${escapeHtml(c.email || '')}</div>
      </td>
      <td class="p-3.5 sm:p-4 font-mono font-medium text-slate-700 dark:text-slate-300 text-xs">${escapeHtml(c.phone)}</td>
      <td class="p-3.5 sm:p-4 font-bold text-slate-900 dark:text-white text-xs">${c.total_purchases || 0} bills</td>
      <td class="p-3.5 sm:p-4 font-black text-emerald-600 dark:text-emerald-400 text-xs">${state.currency}${formatNum(c.total_spent)}</td>
      <td class="p-3.5 sm:p-4 text-slate-400 text-[11px]">${c.last_purchase ? formatDate(c.last_purchase) : 'Never'}</td>
      <td class="p-3.5 sm:p-4 text-slate-500 text-xs max-w-[180px] truncate">${escapeHtml(c.notes || '-')}</td>
      <td class="p-3.5 sm:p-4 text-right space-x-1 whitespace-nowrap">
        <button onclick="viewCustomerHistory('${c.id}', '${escapeHtml(c.name)}', ${c.total_spent}, ${c.total_purchases})" class="px-2.5 py-1 rounded-lg bg-indigo-50 dark:bg-indigo-950/40 text-indigo-600 dark:text-indigo-400 text-xs font-bold hover:bg-indigo-100">
          History
        </button>
        <button onclick="editCustomer('${c.id}')" class="p-1.5 rounded-lg text-slate-400 hover:text-slate-600 dark:hover:text-white" title="Edit Customer">
          <i data-lucide="edit" class="w-3.5 h-3.5"></i>
        </button>
        <button onclick="deleteCustomer('${c.id}')" class="p-1.5 rounded-lg text-rose-400 hover:text-rose-600" title="Delete Customer">
          <i data-lucide="trash-2" class="w-3.5 h-3.5"></i>
        </button>
      </td>
    </tr>
  `).join('');

  if (window.lucide) lucide.createIcons();
}

function openCustomerModal() {
  setVal('cust-id', '');
  setVal('cust-name', '');
  setVal('cust-phone', '');
  setVal('cust-email', '');
  setVal('cust-notes', '');
  setText('modal-customer-title', 'Add New Customer');

  const modal = document.getElementById('modal-customer');
  if (modal) modal.classList.remove('hidden');
}

function closeCustomerModal() {
  const modal = document.getElementById('modal-customer');
  if (modal) modal.classList.add('hidden');
}

function editCustomer(custId) {
  const c = state.customers.find(x => x.id === custId);
  if (!c) return;
  setVal('cust-id', c.id);
  setVal('cust-name', c.name);
  setVal('cust-phone', c.phone);
  setVal('cust-email', c.email || '');
  setVal('cust-notes', c.notes || '');
  setText('modal-customer-title', 'Edit Customer');

  const modal = document.getElementById('modal-customer');
  if (modal) modal.classList.remove('hidden');
}

async function handleCustomerFormSubmit(e) {
  e.preventDefault();
  const id = getVal('cust-id');
  const payload = {
    name: getVal('cust-name'),
    phone: getVal('cust-phone'),
    email: getVal('cust-email'),
    notes: getVal('cust-notes')
  };

  try {
    if (id) {
      await api(`/api/customers/${id}`, { method: 'PUT', body: JSON.stringify(payload) });
      showToast("Customer details updated!", "success");
    } else {
      await api('/api/customers', { method: 'POST', body: JSON.stringify(payload) });
      showToast("Customer added to ledger!", "success");
    }
    closeCustomerModal();
    await loadCustomers();
    loadDashboardData();
  } catch (err) {
    showToast("Error: " + err.message, "error");
  }
}

async function deleteCustomer(custId) {
  if (!confirm("Are you sure you want to delete this customer?")) return;
  try {
    await api(`/api/customers/${custId}`, { method: 'DELETE' });
    showToast("Customer removed.", "info");
    await loadCustomers();
    loadDashboardData();
  } catch (err) {
    showToast("Delete failed: " + err.message, "error");
  }
}

async function viewCustomerHistory(custId, custName, totalSpent, totalBills) {
  setText('history-customer-name', custName);
  setText('history-customer-meta', `Lifetime Spent: ${state.currency}${formatNum(totalSpent)} across ${totalBills} bills`);

  const container = document.getElementById('history-transactions-list');
  if (container) {
    container.innerHTML = `<p class="text-xs text-slate-400 py-4 text-center">Loading transaction history...</p>`;
  }

  const modal = document.getElementById('modal-customer-history');
  if (modal) modal.classList.remove('hidden');

  try {
    const res = await api(`/api/customers/${custId}/history`);
    if (container && res.success) {
      if (!res.history || res.history.length === 0) {
        container.innerHTML = `<p class="text-xs text-slate-400 py-6 text-center">No purchases recorded for this customer yet.</p>`;
        return;
      }
      container.innerHTML = res.history.map(tx => `
        <div class="p-3.5 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-800/60 space-y-2">
          <div class="flex items-center justify-between text-xs">
            <div>
              <span class="font-bold text-slate-900 dark:text-white font-mono">${tx.id}</span>
              <span class="text-slate-400 ml-2">${formatDate(tx.created_at)}</span>
            </div>
            <div class="flex items-center space-x-2">
              <span class="px-2 py-0.5 rounded bg-slate-200 dark:bg-slate-700 text-[10px] font-bold">${tx.payment_method}</span>
              <span class="font-black text-sm text-emerald-600 dark:text-emerald-400">${state.currency}${formatNum(tx.total)}</span>
            </div>
          </div>
          ${tx.items && tx.items.length > 0 ? `
            <div class="text-[11px] text-slate-500 dark:text-slate-400 border-t border-slate-200 dark:border-slate-700/50 pt-1.5 space-y-1">
              ${tx.items.map(i => `
                <div class="flex justify-between">
                  <span>${escapeHtml(i.product_name)} × ${i.quantity}</span>
                  <span>${state.currency}${formatNum(i.total)}</span>
                </div>
              `).join('')}
            </div>
          ` : ''}
        </div>
      `).join('');
    }
  } catch (err) {
    if (container) container.innerHTML = `<p class="text-xs text-rose-500 py-4 text-center">Error loading history: ${err.message}</p>`;
  }
}

function closeCustomerHistoryModal() {
  const modal = document.getElementById('modal-customer-history');
  if (modal) modal.classList.add('hidden');
}

// ----------------------------------------------------
// AI ASSISTANT MODULE
// ----------------------------------------------------

async function handleAISubmit(e) {
  e.preventDefault();
  const input = document.getElementById('ai-chat-input');
  const msg = input ? input.value.trim() : '';
  if (!msg) return;

  input.value = '';
  addAIMessage(msg, 'user');

  const sendBtn = document.getElementById('ai-chat-send-btn');
  if (sendBtn) sendBtn.disabled = true;

  // Typing indicator
  const loadingId = addAILoadingBubble();

  try {
    const res = await api('/api/ai/chat', {
      method: 'POST',
      body: JSON.stringify({ message: msg })
    });

    removeAIBubble(loadingId);
    if (sendBtn) sendBtn.disabled = false;

    if (res.success && res.reply) {
      addAIMessage(res.reply, 'ai', res.used_gemini);
    } else {
      addAIMessage("Sorry, I could not process your query at this moment.", 'ai');
    }
  } catch (err) {
    removeAIBubble(loadingId);
    if (sendBtn) sendBtn.disabled = false;
    addAIMessage("Error connecting to AI service: " + err.message, 'ai');
  }
}

function askAIPrompt(promptText) {
  const input = document.getElementById('ai-chat-input');
  if (input) {
    input.value = promptText;
    handleAISubmit(new Event('submit'));
  }
}

function addAIMessage(text, sender, isGemini = false) {
  const container = document.getElementById('ai-chat-messages');
  if (!container) return;

  const msgDiv = document.createElement('div');
  msgDiv.className = `flex items-start space-x-2.5 sm:space-x-3 ${sender === 'user' ? 'justify-end' : ''}`;

  if (sender === 'user') {
    msgDiv.innerHTML = `
      <div class="chat-bubble-user max-w-xl rounded-2xl rounded-tr-none p-3.5 sm:p-4 text-xs font-medium leading-relaxed bg-emerald-600 text-white shadow-sm">
        ${escapeHtml(text)}
      </div>
      <div class="w-8 h-8 rounded-xl bg-slate-800 text-emerald-400 flex items-center justify-center font-bold text-xs shrink-0">
        You
      </div>
    `;
  } else {
    // Parse simple markdown headers and bold
    const formattedHtml = formatAIMarkdown(text);
    msgDiv.innerHTML = `
      <div class="w-8 h-8 rounded-xl bg-emerald-600 text-white flex items-center justify-center shrink-0">
        <i data-lucide="bot" class="w-4 h-4"></i>
      </div>
      <div class="chat-bubble-ai max-w-2xl rounded-2xl rounded-tl-none p-3.5 sm:p-4 text-xs leading-relaxed space-y-2 bg-slate-100 dark:bg-slate-800 text-slate-800 dark:text-slate-200 border border-slate-200 dark:border-slate-700/60 shadow-sm">
        ${isGemini ? `<span class="inline-block px-2 py-0.5 rounded text-[9px] font-extrabold uppercase bg-indigo-500/20 text-indigo-400 border border-indigo-500/30 mb-1">Gemini AI Grounded</span>` : ''}
        <div>${formattedHtml}</div>
      </div>
    `;
  }

  container.appendChild(msgDiv);
  container.scrollTop = container.scrollHeight;
  if (window.lucide) lucide.createIcons();
}

function addAILoadingBubble() {
  const container = document.getElementById('ai-chat-messages');
  if (!container) return null;
  const bubbleId = 'ai-loading-' + Date.now();
  const div = document.createElement('div');
  div.id = bubbleId;
  div.className = "flex items-start space-x-2.5 sm:space-x-3";
  div.innerHTML = `
    <div class="w-8 h-8 rounded-xl bg-emerald-600 text-white flex items-center justify-center shrink-0 animate-pulse">
      <i data-lucide="bot" class="w-4 h-4"></i>
    </div>
    <div class="rounded-2xl rounded-tl-none p-3.5 bg-slate-100 dark:bg-slate-800 text-xs text-slate-400 flex items-center space-x-1.5">
      <span class="w-2 h-2 rounded-full bg-emerald-500 animate-bounce"></span>
      <span class="w-2 h-2 rounded-full bg-emerald-500 animate-bounce [animation-delay:0.2s]"></span>
      <span class="w-2 h-2 rounded-full bg-emerald-500 animate-bounce [animation-delay:0.4s]"></span>
    </div>
  `;
  container.appendChild(div);
  container.scrollTop = container.scrollHeight;
  if (window.lucide) lucide.createIcons();
  return bubbleId;
}

function removeAIBubble(id) {
  if (!id) return;
  const el = document.getElementById(id);
  if (el) el.remove();
}

function clearAIChat() {
  const container = document.getElementById('ai-chat-messages');
  if (container) {
    container.innerHTML = `
      <div class="flex items-start space-x-2.5 sm:space-x-3">
        <div class="w-8 h-8 rounded-xl bg-emerald-600 text-white flex items-center justify-center shrink-0">
          <i data-lucide="bot" class="w-4 h-4"></i>
        </div>
        <div class="chat-bubble-ai max-w-2xl rounded-2xl rounded-tl-none p-3.5 sm:p-4 text-xs leading-relaxed space-y-2 bg-slate-100 dark:bg-slate-800 text-slate-800 dark:text-slate-200">
          <p class="font-bold text-emerald-800 dark:text-emerald-300 text-sm">Hello! I am your AI Business Co-Pilot 🛒</p>
          <p>I have connected directly to your store's live inventory, sales transactions, and expense records. Ask me anything about stock, reordering, sales, or margins!</p>
        </div>
      </div>
    `;
    if (window.lucide) lucide.createIcons();
  }
}

function formatAIMarkdown(text) {
  if (!text) return '';
  return text
    .replace(/### (.*)/g, '<h4 class="font-bold text-sm text-emerald-600 dark:text-emerald-400 mt-2 mb-1">$1</h4>')
    .replace(/## (.*)/g, '<h3 class="font-bold text-base text-slate-900 dark:text-white mt-2 mb-1">$1</h3>')
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.*?)\*/g, '<em>$1</em>')
    .replace(/\n\n/g, '<br><br>')
    .replace(/\n/g, '<br>');
}

// ----------------------------------------------------
// ANALYTICS & EXPENSES MODULE
// ----------------------------------------------------

async function loadAnalyticsData() {
  try {
    const res = await api('/api/analytics');
    if (!res.success || !res.analytics) return;
    const a = res.analytics;

    setText('an-total-rev', `${state.currency}${formatNum(a.total_revenue)}`);
    setText('an-total-exp', `${state.currency}${formatNum(a.total_expenses)}`);
    setText('an-net-profit', `${state.currency}${formatNum(a.net_profit)}`);
    setText('an-profit-margin', `${a.profit_margin}%`);

    renderCategorySalesChart(a.category_sales || []);
    loadExpenses();
  } catch (err) {
    console.error("Analytics error:", err);
  }
}

async function loadExpenses() {
  try {
    const res = await api('/api/expenses');
    if (!res.success) return;
    const expenses = res.expenses || [];
    const breakdown = res.breakdown || [];

    const tbody = document.getElementById('expenses-table-tbody');
    if (tbody) {
      if (expenses.length === 0) {
        tbody.innerHTML = `<tr><td colspan="6" class="text-center py-4 text-slate-400 text-xs">No store expenses recorded</td></tr>`;
      } else {
        tbody.innerHTML = expenses.map(e => `
          <tr class="hover:bg-slate-50 dark:hover:bg-slate-800/50">
            <td class="p-3 font-bold text-slate-900 dark:text-white">${escapeHtml(e.title)}</td>
            <td class="p-3"><span class="px-2 py-0.5 rounded text-[10px] font-bold bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300">${escapeHtml(e.category)}</span></td>
            <td class="p-3 font-black text-rose-600 dark:text-rose-400">${state.currency}${formatNum(e.amount)}</td>
            <td class="p-3 text-slate-400 text-[11px]">${formatDate(e.date)}</td>
            <td class="p-3 text-slate-500 text-[11px] max-w-[150px] truncate">${escapeHtml(e.notes || '-')}</td>
            <td class="p-3 text-right">
              <button onclick="deleteExpense('${e.id}')" class="p-1 text-rose-400 hover:text-rose-600">
                <i data-lucide="trash-2" class="w-3.5 h-3.5"></i>
              </button>
            </td>
          </tr>
        `).join('');
        if (window.lucide) lucide.createIcons();
      }
    }

    renderExpensesChart(breakdown);
  } catch (err) {
    console.error("Expenses load error:", err);
  }
}

function renderCategorySalesChart(catData) {
  const canvas = document.getElementById('categorySalesChart');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');

  let labels = catData.map(d => d.category);
  let values = catData.map(d => d.revenue);

  if (labels.length === 0) {
    labels = ['General'];
    values = [0];
  }

  if (state.charts.categorySales) state.charts.categorySales.destroy();

  state.charts.categorySales = new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels,
      datasets: [{
        data: values,
        backgroundColor: ['#10b981', '#06b6d4', '#6366f1', '#f59e0b', '#ec4899', '#8b5cf6', '#14b8a6']
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: 'right', labels: { boxWidth: 10, font: { size: 10 } } }
      }
    }
  });
}

function renderExpensesChart(breakdown) {
  const canvas = document.getElementById('expensesCategoryChart');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');

  let labels = breakdown.map(d => d.category);
  let values = breakdown.map(d => d.total);

  if (labels.length === 0) {
    labels = ['Utilities', 'Rent', 'Salaries'];
    values = [0, 0, 0];
  }

  if (state.charts.expensesCategory) state.charts.expensesCategory.destroy();

  state.charts.expensesCategory = new Chart(ctx, {
    type: 'pie',
    data: {
      labels,
      datasets: [{
        data: values,
        backgroundColor: ['#f43f5e', '#fb923c', '#eab308', '#a855f7', '#3b82f6', '#64748b']
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: 'right', labels: { boxWidth: 10, font: { size: 10 } } }
      }
    }
  });
}

function openExpenseModal() {
  setVal('exp-title', '');
  setVal('exp-amount', '');
  setVal('exp-date', new Date().toISOString().split('T')[0]);
  setVal('exp-notes', '');

  const modal = document.getElementById('modal-expense');
  if (modal) modal.classList.remove('hidden');
}

function closeExpenseModal() {
  const modal = document.getElementById('modal-expense');
  if (modal) modal.classList.add('hidden');
}

async function handleExpenseFormSubmit(e) {
  e.preventDefault();
  const payload = {
    title: getVal('exp-title'),
    category: getVal('exp-category'),
    amount: parseFloat(getVal('exp-amount')),
    date: getVal('exp-date'),
    notes: getVal('exp-notes')
  };

  try {
    await api('/api/expenses', { method: 'POST', body: JSON.stringify(payload) });
    showToast("Expense logged!", "success");
    closeExpenseModal();
    loadAnalyticsData();
    loadDashboardData();
  } catch (err) {
    showToast("Error: " + err.message, "error");
  }
}

async function deleteExpense(expId) {
  if (!confirm("Delete this expense?")) return;
  try {
    await api(`/api/expenses/${expId}`, { method: 'DELETE' });
    showToast("Expense removed.", "info");
    loadAnalyticsData();
    loadDashboardData();
  } catch (err) {
    showToast("Delete failed: " + err.message, "error");
  }
}

// ----------------------------------------------------
// DEMO RESET
// ----------------------------------------------------

async function resetToDemoData() {
  if (!confirm("Are you sure you want to reset your business records to sample demo products & transactions?")) return;
  try {
    await api('/api/data/reset-demo', { method: 'POST' });
    showToast("Reset complete! Loaded realistic demo data.", "success");
    await initializeAuthenticatedApp();
  } catch (err) {
    showToast("Reset failed: " + err.message, "error");
  }
}

// ----------------------------------------------------
// UTILITY & TOAST HELPERS
// ----------------------------------------------------

function setVal(id, val) {
  const el = document.getElementById(id);
  if (el) el.value = val;
}

function getVal(id) {
  const el = document.getElementById(id);
  return el ? el.value.trim() : '';
}

function setText(id, text) {
  const el = document.getElementById(id);
  if (el) el.textContent = text;
}

function formatNum(num) {
  if (num === undefined || num === null) return "0.00";
  return Number(num).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

function formatDate(isoStr) {
  if (!isoStr) return '-';
  try {
    const d = new Date(isoStr);
    return d.toLocaleDateString('en-GB', { day: 'numeric', month: 'short' });
  } catch (e) {
    return isoStr;
  }
}

function formatTime(isoStr) {
  if (!isoStr) return '-';
  try {
    const d = new Date(isoStr);
    return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  } catch (e) {
    return isoStr;
  }
}

function escapeHtml(str) {
  if (!str) return '';
  return String(str).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

function showToast(message, type = 'info') {
  const container = document.getElementById('toast-container');
  if (!container) return;

  const toast = document.createElement('div');
  const colors = {
    success: 'bg-emerald-600 text-white shadow-emerald-600/30',
    error: 'bg-rose-600 text-white shadow-rose-600/30',
    warning: 'bg-amber-500 text-white shadow-amber-500/30',
    info: 'bg-slate-800 text-white shadow-slate-800/30'
  };

  const icons = {
    success: 'check-circle',
    error: 'alert-circle',
    warning: 'alert-triangle',
    info: 'info'
  };

  toast.className = `p-3 rounded-xl shadow-lg flex items-center space-x-2 text-xs font-bold pointer-events-auto transform transition-all duration-300 translate-y-2 opacity-0 ${colors[type] || colors.info}`;
  toast.innerHTML = `
    <i data-lucide="${icons[type] || 'info'}" class="w-4 h-4 shrink-0"></i>
    <span>${escapeHtml(message)}</span>
  `;

  container.appendChild(toast);
  if (window.lucide) lucide.createIcons();

  requestAnimationFrame(() => {
    toast.classList.remove('translate-y-2', 'opacity-0');
  });

  setTimeout(() => {
    toast.classList.add('opacity-0', 'translate-y-2');
    setTimeout(() => toast.remove(), 300);
  }, 3500);
}

// ----------------------------------------------------
// THEME & DOM LISTENERS
// ----------------------------------------------------

document.addEventListener('DOMContentLoaded', () => {
  if (window.lucide) lucide.createIcons();

  // Check dark mode preference
  if (localStorage.theme === 'dark' || (!('theme' in localStorage) && window.matchMedia('(prefers-color-scheme: dark)').matches)) {
    document.documentElement.classList.add('dark');
  } else {
    document.documentElement.classList.remove('dark');
  }

  // Theme toggle listeners
  const themeBtn = document.getElementById('theme-toggle-btn');
  const mobileThemeBtn = document.getElementById('mobile-theme-toggle');
  const toggleDark = () => {
    if (document.documentElement.classList.contains('dark')) {
      document.documentElement.classList.remove('dark');
      localStorage.theme = 'light';
    } else {
      document.documentElement.classList.add('dark');
      localStorage.theme = 'dark';
    }
  };
  if (themeBtn) themeBtn.addEventListener('click', toggleDark);
  if (mobileThemeBtn) mobileThemeBtn.addEventListener('click', toggleDark);

  // Navigation click listeners
  document.querySelectorAll('nav [data-nav]').forEach(btn => {
    btn.addEventListener('click', () => {
      const target = btn.getAttribute('data-nav');
      if (target) switchTab(target);
    });
  });

  // Mobile menu buttons
  const mobileMenuBtn = document.getElementById('mobile-menu-btn');
  const closeSidebarBtn = document.getElementById('close-sidebar-btn');
  if (mobileMenuBtn) mobileMenuBtn.addEventListener('click', toggleMobileDrawer);
  if (closeSidebarBtn) closeSidebarBtn.addEventListener('click', toggleMobileDrawer);

  // Search input listeners with live filtering
  const invSearch = document.getElementById('inventory-search-input');
  if (invSearch) invSearch.addEventListener('input', renderInventoryTable);
  const invCat = document.getElementById('inventory-category-filter');
  if (invCat) invCat.addEventListener('change', renderInventoryTable);
  const invLow = document.getElementById('inventory-low-stock-checkbox');
  if (invLow) invLow.addEventListener('change', renderInventoryTable);

  const posSearch = document.getElementById('pos-search-input');
  if (posSearch) posSearch.addEventListener('input', renderPOSCatalog);

  const custSearch = document.getElementById('customers-search-input');
  if (custSearch) custSearch.addEventListener('input', renderCustomersTable);

  // Check auth session and start application
  checkAuthSession();
});
