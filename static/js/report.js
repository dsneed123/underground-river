/**
 * Underground River - Report Form Handler
 */

let reportMap = null;
let reportMarker = null;

/**
 * Initialize the report form
 */
async function initReportForm() {
    const form = document.getElementById('report-form');
    if (!form) return;

    // Initialize location picker map
    initLocationPicker();

    // Initialize POW
    await initPOWForm(form);

    // Character counter for description
    const description = document.getElementById('description');
    const charCount = document.getElementById('char-count');
    if (description && charCount) {
        description.addEventListener('input', () => {
            charCount.textContent = description.value.length;
        });
    }

    // Use current location button
    const useLocationBtn = document.getElementById('use-location-btn');
    if (useLocationBtn) {
        useLocationBtn.addEventListener('click', useCurrentLocation);
    }

    // Form submission
    form.addEventListener('submit', handleReportSubmit);
}

/**
 * Initialize the location picker map
 */
function initLocationPicker() {
    const mapContainer = document.getElementById('location-map');
    if (!mapContainer) return;

    // Create map
    reportMap = L.map('location-map', {
        center: [39.8283, -98.5795], // US center
        zoom: 4,
    });

    // Add tiles
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '&copy; OpenStreetMap contributors',
        maxZoom: 18,
    }).addTo(reportMap);

    // Click to place marker
    reportMap.on('click', (e) => {
        setReportLocation(e.latlng.lat, e.latlng.lng);
    });

    // Try to get user's location
    if (navigator.geolocation) {
        navigator.geolocation.getCurrentPosition(
            (position) => {
                const { latitude, longitude } = position.coords;
                reportMap.setView([latitude, longitude], 12);
            },
            () => {
                // Geolocation failed, keep default view
            },
            { timeout: 5000 }
        );
    }
}

/**
 * Set the report location
 * @param {number} lat - Latitude
 * @param {number} lng - Longitude
 */
function setReportLocation(lat, lng) {
    // Update hidden inputs
    document.getElementById('lat').value = lat;
    document.getElementById('lng').value = lng;

    // Update display
    const display = document.getElementById('location-display');
    if (display) {
        display.textContent = `${lat.toFixed(4)}, ${lng.toFixed(4)}`;
    }

    // Update or create marker
    if (reportMarker) {
        reportMarker.setLatLng([lat, lng]);
    } else {
        reportMarker = L.marker([lat, lng]).addTo(reportMap);
    }

    // Center map on location
    reportMap.setView([lat, lng], Math.max(reportMap.getZoom(), 12));
}

/**
 * Use current location
 */
function useCurrentLocation() {
    if (!navigator.geolocation) {
        showToast('Geolocation is not supported by your browser', 'error');
        return;
    }

    const btn = document.getElementById('use-location-btn');
    const originalText = btn.textContent;
    btn.textContent = 'Getting location...';
    btn.disabled = true;

    navigator.geolocation.getCurrentPosition(
        (position) => {
            const { latitude, longitude } = position.coords;
            setReportLocation(latitude, longitude);
            btn.textContent = originalText;
            btn.disabled = false;
        },
        (error) => {
            console.error('Geolocation error:', error);
            showToast('Could not get your location', 'error');
            btn.textContent = originalText;
            btn.disabled = false;
        },
        {
            enableHighAccuracy: true,
            timeout: 10000,
            maximumAge: 0,
        }
    );
}

/**
 * Handle report form submission
 * @param {Event} e - Submit event
 */
async function handleReportSubmit(e) {
    e.preventDefault();

    const form = e.target;
    const submitBtn = document.getElementById('submit-btn');
    const submitText = document.getElementById('submit-text');
    const submitSpinner = document.getElementById('submit-spinner');
    const successMessage = document.getElementById('success-message');
    const errorMessage = document.getElementById('error-message');
    const errorDetail = document.getElementById('error-detail');

    // Validate location
    const lat = parseFloat(document.getElementById('lat').value);
    const lng = parseFloat(document.getElementById('lng').value);

    if (!isValidCoordinate(lat, lng)) {
        errorMessage.classList.remove('hidden');
        errorDetail.textContent = 'Please select a location on the map.';
        return;
    }

    // Show loading state
    submitBtn.disabled = true;
    submitText.textContent = 'Submitting...';
    submitSpinner.classList.remove('hidden');
    errorMessage.classList.add('hidden');
    successMessage.classList.add('hidden');

    try {
        // Solve POW
        const powSolved = await solvePOWForForm(form);
        if (!powSolved) {
            throw new Error('Could not complete verification. Please refresh and try again.');
        }

        // Gather form data
        const data = {
            lat: lat,
            lng: lng,
            sighting_type: form.sighting_type.value,
            description: form.description.value,
            honeypot: form.website.value,
            pow_challenge: form.pow_challenge.value,
            pow_nonce: form.pow_nonce.value,
            form_loaded_at: parseFloat(form.form_loaded_at.value),
        };

        // Submit
        await submitSighting(data);

        // Show success
        form.classList.add('hidden');
        successMessage.classList.remove('hidden');

    } catch (error) {
        console.error('Error submitting report:', error);
        errorMessage.classList.remove('hidden');
        errorDetail.textContent = error.message || 'An error occurred. Please try again.';

        // Re-initialize POW for retry
        await initPOWForm(form);

    } finally {
        submitBtn.disabled = false;
        submitText.textContent = 'Submit Report';
        submitSpinner.classList.add('hidden');
    }
}

// Export for module systems if available
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        initReportForm,
        setReportLocation,
        useCurrentLocation,
    };
}
