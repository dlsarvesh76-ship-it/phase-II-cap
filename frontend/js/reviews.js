/**
 * Policy Info Website for Banking Clients
 * Reviews & Ratings Controller (reviews.js)
 */

document.addEventListener('DOMContentLoaded', () => {
  initInteractiveStarRating();
  initReviewSubmissionForm();

  const isMyReviewsPage = document.getElementById('client-my-reviews-container');
  if (isMyReviewsPage) {
    if (!requireAuth(['client'])) return;
    setupDashboardLayout('client');
    loadMyReviews();
  }
});

let selectedStarRating = 5;

/**
 * Initialize Interactive Star Selection Widget
 */
function initInteractiveStarRating() {
  const container = document.getElementById('interactive-star-container');
  const ratingInput = document.getElementById('review_rating_input');
  if (!container) return;

  const stars = container.querySelectorAll('.star-picker-icon');
  
  function updateStars(score) {
    stars.forEach(star => {
      const val = parseInt(star.getAttribute('data-value'));
      if (val <= score) {
        star.classList.remove('bi-star', 'text-muted');
        star.classList.add('bi-star-fill', 'text-warning');
      } else {
        star.classList.remove('bi-star-fill', 'text-warning');
        star.classList.add('bi-star', 'text-muted');
      }
    });
    if (ratingInput) ratingInput.value = score;
    selectedStarRating = score;
  }

  stars.forEach(star => {
    star.addEventListener('mouseover', () => {
      const val = parseInt(star.getAttribute('data-value'));
      updateStars(val);
    });

    star.addEventListener('click', () => {
      const val = parseInt(star.getAttribute('data-value'));
      selectedStarRating = val;
      updateStars(val);
    });
  });

  container.addEventListener('mouseleave', () => {
    updateStars(selectedStarRating);
  });

  // Default to 5 stars
  updateStars(5);
}

/**
 * Submit Review Form Handler (on Policy Details Page)
 */
function initReviewSubmissionForm() {
  const form = document.getElementById('submit-review-form');
  if (!form) return;

  form.addEventListener('submit', async (e) => {
    e.preventDefault();

    if (!isAuthenticated()) {
      showAlert('You must be logged in as a client to submit reviews.', 'warning');
      setTimeout(() => { window.location.href = '/login.html'; }, 1500);
      return;
    }

    const urlParams = new URLSearchParams(window.location.search);
    const policyId = urlParams.get('id');

    if (!policyId) {
      showAlert('Invalid policy target for review.', 'danger');
      return;
    }

    const reviewText = document.getElementById('review_text').value.trim();
    if (!reviewText) {
      showAlert('Please enter your review feedback.', 'warning');
      return;
    }

    const titleInput = document.getElementById('review_title');
    const reviewTitle = (titleInput && titleInput.value.trim()) 
      ? titleInput.value.trim() 
      : (reviewText.length > 35 ? reviewText.substring(0, 35) + '...' : reviewText);

    const submitBtn = form.querySelector('button[type="submit"]');
    const originalText = submitBtn.innerHTML;

    try {
      submitBtn.disabled = true;
      submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Posting Review...';

      // Submit review and rating concurrently
      const [reviewRes, ratingRes] = await Promise.all([
        window.api.reviews.submit({
          policy_id: parseInt(policyId),
          review_title: reviewTitle,
          review_text: reviewText,
          score: selectedStarRating,
          rating_score: selectedStarRating
        }),
        window.api.ratings.submit(parseInt(policyId), selectedStarRating)
      ]);

      if (reviewRes && reviewRes.success) {
        showAlert('Your review has been submitted for verification!', 'success', 'Review Submitted');
        form.reset();
        selectedStarRating = 5;
        // Refresh reviews list on page
        if (window.loadPolicyReviews) {
          window.loadPolicyReviews(policyId);
        }
      } else {
        showAlert(reviewRes ? reviewRes.message : 'Error submitting review.', 'danger');
      }
    } catch (err) {
      showAlert('Network error posting review.', 'danger');
    } finally {
      submitBtn.disabled = false;
      submitBtn.innerHTML = originalText;
    }
  });
}

/**
 * Load Client's Own Submitted Reviews (client/reviews.html)
 */
async function loadMyReviews() {
  const container = document.getElementById('client-my-reviews-container');
  const countEl = document.getElementById('client-my-reviews-count');
  if (!container) return;

  try {
    const res = await window.api.reviews.getMyReviews();
    if (res && res.success && res.data) {
      const reviews = Array.isArray(res.data) ? res.data : [];
      if (countEl) countEl.textContent = `${reviews.length} Reviews`;

      if (reviews.length === 0) {
        container.innerHTML = `
          <div class="col-12 text-center py-5">
            <i class="bi bi-chat-heart text-muted fs-1 mb-2 d-block"></i>
            <h6 class="text-secondary">No Reviews Written Yet</h6>
            <p class="text-muted small">Share your experiences and rate policies to help other banking clients.</p>
            <a href="/client/policies.html" class="btn btn-primary btn-sm mt-2">Browse Policies</a>
          </div>
        `;
        return;
      }

      container.innerHTML = reviews.map(r => `
        <div class="col-md-6 mb-4">
          <div class="banking-card p-4 h-100 d-flex flex-column">
            <div class="d-flex justify-content-between align-items-start mb-2">
              <h5 class="fw-bold mb-1">${sanitizeHtml(r.policy_name || 'Banking Policy')}</h5>
              <span class="badge-status ${r.status === 'approved' ? 'active' : (r.status === 'flagged' ? 'inactive' : 'pending')}">
                ${sanitizeHtml(r.status || 'pending')}
              </span>
            </div>
            <div class="mb-2">
              ${renderStarRating(r.rating || r.rating_score || 5)}
              <span class="text-muted small ms-2">${formatDate(r.created_at)}</span>
            </div>
            <p class="text-secondary small mb-3 flex-grow-1 bg-light p-3 rounded">
              "${sanitizeHtml(r.review_text || r.comments || '')}"
            </p>
            <div class="mt-auto pt-2 border-top d-flex justify-content-between align-items-center">
              <span class="text-muted small"><i class="bi bi-bank me-1"></i>${sanitizeHtml(r.bank_name || 'Commercial Bank')}</span>
              <a href="/client/policy-details.html?id=${r.policy_id}" class="btn btn-outline-primary btn-sm">
                View Policy
              </a>
            </div>
          </div>
        </div>
      `).join('');
    }
  } catch (err) {
    console.error('My reviews load error:', err);
    container.innerHTML = '<div class="col-12 alert alert-danger">Error loading your reviews.</div>';
  }
}
