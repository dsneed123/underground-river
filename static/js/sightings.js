/**
 * Underground River - Sightings API
 */

/**
 * Load sighting statistics
 */
async function loadStats() {
    try {
        const response = await apiRequest('/sightings/stats/');
        const activeCount = document.getElementById('active-count');
        const recentCount = document.getElementById('recent-count');

        if (activeCount) activeCount.textContent = response.total_active || 0;
        if (recentCount) recentCount.textContent = response.recent_hour || 0;
    } catch (error) {
        console.error('Error loading stats:', error);
    }
}

/**
 * Submit a new sighting
 */
async function submitSighting(data) {
    return await apiRequest('/sightings/', {
        method: 'POST',
        body: JSON.stringify(data),
    });
}

/**
 * Confirm a sighting
 */
async function confirmSighting(sightingId) {
    try {
        await apiRequest(`/sightings/${sightingId}/confirm/`, {
            method: 'POST',
            body: JSON.stringify({ honeypot: '' }),
        });
        showToast('Confirmed!', 'success');
        if (typeof loadCells === 'function') loadCells();
    } catch (error) {
        console.error('Error confirming:', error);
        showToast(error.message || 'Error', 'error');
    }
}
