// Unified frontend script for Hostel Complaint System
// Handles: submit form, admin login, fetch complaints, update status, export, track, theme toggle, chart

document.addEventListener('DOMContentLoaded', () => {
  // Theme toggle
  const themeToggle = document.getElementById('themeToggle');
  if (themeToggle) {
    themeToggle.addEventListener('click', () => {
      document.body.classList.toggle('dark-mode');
      localStorage.setItem('theme', document.body.classList.contains('dark-mode') ? 'dark' : 'light');
    });
    const saved = localStorage.getItem('theme');
    if (saved === 'dark') document.body.classList.add('dark-mode');
  }

  // Complaint submission (submit.html)
  const complaintForm = document.getElementById('complaintForm');
  if (complaintForm) {
    complaintForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        const formData = new FormData(complaintForm);
        const res = await fetch('/add_complaint', { method: 'POST', body: formData });
        const data = await res.json();
        if (res.ok) {
          alert(data.complaint_id ? `Complaint submitted successfully! Your ID is: ${data.complaint_id}` : 'Complaint submitted successfully!');
          complaintForm.reset();
        } else {
          alert(data.message || 'Submission failed');
        }
      } catch (err) {
        console.error(err);
        alert('Network error');
      }
    });
  }

  // Admin login (admin.html)
  const adminForm = document.getElementById('adminLoginForm');
  if (adminForm) {
    adminForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const username = document.getElementById('username').value;
      const password = document.getElementById('password').value;
      try {
        const res = await fetch('/login', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({username, password}) });
        const data = await res.json();
        if (res.ok && data.role === 'admin') window.location.href = '/dashboard';
        else document.getElementById('loginMsg').textContent = data.message || 'Login failed';
      } catch (err) {
        console.error(err);
        document.getElementById('loginMsg').textContent = 'Network error';
      }
    });
  }

  // Feedback submission (feedback.html)
  const feedbackForm = document.getElementById('feedbackForm');
  if (feedbackForm) {
    feedbackForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const complaint_id = document.getElementById('fb_complaint_id').value;
      const rating = document.getElementById('fb_rating').value;
      const comments = document.getElementById('fb_comments').value;

      try {
        const res = await fetch('/submit_feedback', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ complaint_id, rating, comments })
        });
        const data = await res.json();
        alert(data.message);
        if (res.ok) feedbackForm.reset();
      } catch (err) {
        alert('Error submitting feedback');
      }
    });
  }

  // If dashboard present, load complaints and chart
  if (document.getElementById('complaintTable')) {
    fetchComplaints();
    initChart();
    // wire search/filter buttons if present
    const applyBtn = document.querySelector('.filters button[onclick="fetchComplaints()"]');
    if (applyBtn) applyBtn.addEventListener('click', fetchComplaints);
  }

  // If track page, wire the search button
  const trackBtn = document.querySelector('button[onclick="track()"]');
  if (trackBtn) trackBtn.addEventListener('click', track);
});

// Fetch and populate complaints table (dashboard)
async function fetchComplaints(e) {
  if (e && e.preventDefault) e.preventDefault();
  try {
    const search = document.getElementById('searchInput')?.value || '';
    const status = document.getElementById('statusFilter')?.value || '';
    console.log('Fetching complaints with search:', search, 'and status:', status); // Debugging line
    const params = new URLSearchParams();
    if (search) params.append('search', search);
    if (status) params.append('status', status);

    const res = await fetch(`/get_complaints?${params.toString()}`);
    const list = await res.json();
    const tbody = document.querySelector('#complaintTable tbody');
    if (!tbody) return;
    tbody.innerHTML = '';

    list.forEach(c => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td>${c[0]}</td>
        <td>${escapeHtml(c[2])}</td>
        <td>${escapeHtml(c[3])}</td>
        <td>${escapeHtml(c[4])}</td>
        <td>${escapeHtml(c[5])}</td>
        <td>${c[6] ? `<a href="/${escapeHtml(c[6])}" target="_blank" class="view-link">View File</a>` : 'No File'}</td>
        <td>${escapeHtml(c[7] || '')}</td>
        <td>
          <select class="status-select" onchange="updateStatus(${c[0]}, this.value)">
            <option value="Pending" ${c[7] === 'Pending' ? 'selected' : ''}>Pending</option>
            <option value="Resolved" ${c[7] === 'Resolved' ? 'selected' : ''}>Resolved</option>
            <option value="Rejected" ${c[7] === 'Rejected' ? 'selected' : ''}>Rejected</option>
          </select>
        </td>
      `;
      tbody.appendChild(tr);
    });
  } catch (err) {
    console.error('fetchComplaints error', err);
  }
}

// Update status directly from selection
async function updateStatus(id, newStatus) {
  if (!newStatus) return;
  try {
    const res = await fetch(`/update_status/${id}`, { method: 'PUT', headers: {'Content-Type':'application/json'}, body: JSON.stringify({status: newStatus}) });
    const data = await res.json();
    alert(data.message || 'Updated');
    fetchComplaints();
    if (document.getElementById('statusChart')) initChart(); // Refresh chart data
  } catch (err) {
    console.error('updateStatus error', err);
    alert('Update failed');
  }
}

// Export to Excel
function exportExcel() { window.location.href = '/export_excel'; }

// Logout
function logout() { fetch('/logout').then(() => window.location.href='/').catch(()=>{}); }

// Track page function
async function track(e) {
  if (e && e.preventDefault) e.preventDefault();
  const q = document.getElementById('searchComplaint')?.value || '';
  const results = document.getElementById('results');
  results.innerHTML = 'Searching...';
  try {
    const res = await fetch(`/get_complaints?search=${encodeURIComponent(q)}`);
    const list = await res.json();
    if (!list.length) { results.innerHTML = '<p>No results</p>'; return; }
    const html = list.map(c => `
      <div class="card">
        <h4>Complaint ID: ${c[1] || ''}</h4>
        <p><strong>Name:</strong> ${escapeHtml(c[2]||'')}</p>
        <p><strong>Hostel:</strong> ${escapeHtml(c[3]||'')}</p>
        <p><strong>Room:</strong> ${escapeHtml(c[4]||'')}</p>
        <p><strong>Issue:</strong> ${escapeHtml(c[5]||'')}</p>
        <p><strong>Status:</strong> ${escapeHtml(c[7]||'')}</p>
      </div>
    `).join('');
    results.innerHTML = html;
  } catch (err) {
    console.error('track error', err);
    results.innerHTML = '<p>Error fetching results</p>';
  }
}

// Init Chart.js on dashboard (if available)
async function initChart() {
  const canvas = document.getElementById('statusChart');
  if (!canvas || typeof Chart === 'undefined') return;
  try {
    const res = await fetch('/chart_data');
    const data = await res.json();
    const labels = Object.keys(data);
    const values = labels.map(k => data[k]);
    new Chart(canvas.getContext('2d'), {
      type: 'doughnut',
      data: { labels, datasets: [{ data: values, backgroundColor: ['#f1c40f','#2ecc71','#e74c3c','#3498db'] }] },
      options: { responsive: true }
    });
  } catch (err) {
    console.error('initChart error', err);
  }
}

// Small helper to avoid XSS when injecting values
function escapeHtml(str) {
  if (!str) return '';
  return String(str).replace(/[&<>"']/g, function(s) {
    return ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[s];
  });
}
