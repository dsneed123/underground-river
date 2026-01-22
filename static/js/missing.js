/**
 * Underground River - Missing Persons Handler
 */

/**
 * Initialize tip form for a missing person
 * @param {number} personId - Missing person ID
 */
async function initTipForm(personId) {
    const form = document.getElementById('tip-form');
    if (!form) return;

    // Initialize POW
    const loadedAtInput = document.getElementById('tip-form-loaded');
    if (loadedAtInput) {
        loadedAtInput.value = Date.now() / 1000;
    }

    // Get POW challenge
    try {
        const challenge = await getPOWChallenge();
        const challengeInput = document.getElementById('tip-pow-challenge');
        if (challengeInput) {
            challengeInput.value = challenge.challenge;
        }
        form.dataset.powDifficulty = challenge.difficulty || 4;
    } catch (error) {
        console.error('Error getting POW challenge:', error);
    }

    // Form submission
    form.addEventListener('submit', (e) => handleTipSubmit(e, personId));
}

/**
 * Handle tip form submission
 * @param {Event} e - Submit event
 * @param {number} personId - Missing person ID
 */
async function handleTipSubmit(e, personId) {
    e.preventDefault();

    const form = e.target;
    const submitBtn = document.getElementById('tip-submit');
    const successDiv = document.getElementById('tip-success');
    const errorDiv = document.getElementById('tip-error');

    // Hide previous messages
    successDiv.classList.add('hidden');
    errorDiv.classList.add('hidden');

    // Show loading state
    submitBtn.disabled = true;
    submitBtn.textContent = 'Submitting...';

    try {
        // Solve POW
        const challengeInput = document.getElementById('tip-pow-challenge');
        const nonceInput = document.getElementById('tip-pow-nonce');
        const difficulty = parseInt(form.dataset.powDifficulty) || 4;

        if (challengeInput && nonceInput) {
            const nonce = await solvePOW(challengeInput.value, difficulty);
            nonceInput.value = nonce;
        }

        // Gather form data
        const data = {
            content: document.getElementById('tip-content').value,
            location: document.getElementById('tip-location').value,
            honeypot: document.getElementById('tip-website').value,
            pow_challenge: document.getElementById('tip-pow-challenge').value,
            pow_nonce: document.getElementById('tip-pow-nonce').value,
            form_loaded_at: parseFloat(document.getElementById('tip-form-loaded').value),
        };

        // Submit tip
        await apiRequest(`/missing/${personId}/tip/`, {
            method: 'POST',
            body: JSON.stringify(data),
        });

        // Show success
        form.reset();
        successDiv.classList.remove('hidden');

        // Re-initialize POW for potential additional tips
        await initTipForm(personId);

    } catch (error) {
        console.error('Error submitting tip:', error);
        errorDiv.classList.remove('hidden');
    } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = 'Submit Tip';
    }
}

/**
 * Search missing persons
 * @param {string} query - Search query
 * @returns {Promise<array>} Search results
 */
async function searchMissingPersons(query) {
    try {
        const params = new URLSearchParams({ q: query });
        const response = await apiRequest(`/missing/?${params}`);
        return response.results || response;
    } catch (error) {
        console.error('Error searching missing persons:', error);
        return [];
    }
}

/**
 * Get missing person statistics
 * @returns {Promise<object>} Statistics
 */
async function getMissingStats() {
    try {
        const response = await apiRequest('/missing/stats/');
        return response;
    } catch (error) {
        console.error('Error getting stats:', error);
        return {};
    }
}

// Export for module systems if available
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        initTipForm,
        searchMissingPersons,
        getMissingStats,
    };
}
