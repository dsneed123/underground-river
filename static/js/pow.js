/**
 * Underground River - Proof of Work Implementation
 *
 * Client-side proof of work to deter automated submissions.
 * The client must find a nonce that produces a hash with leading zeros.
 */

/**
 * Solve a proof of work challenge
 * @param {string} challenge - Challenge string from server
 * @param {number} difficulty - Number of leading zeros required
 * @returns {Promise<string>} Nonce that solves the challenge
 */
async function solvePOW(challenge, difficulty = 4) {
    const prefix = '0'.repeat(difficulty);
    let nonce = 0;
    const maxIterations = 10000000; // Safety limit

    // Use Web Crypto API if available
    const encoder = new TextEncoder();

    while (nonce < maxIterations) {
        const combined = `${challenge}:${nonce}`;
        const data = encoder.encode(combined);

        // Calculate SHA-256 hash
        const hashBuffer = await crypto.subtle.digest('SHA-256', data);
        const hashArray = Array.from(new Uint8Array(hashBuffer));
        const hashHex = hashArray.map(b => b.toString(16).padStart(2, '0')).join('');

        if (hashHex.startsWith(prefix)) {
            return nonce.toString();
        }

        nonce++;

        // Yield to the event loop occasionally to prevent blocking
        if (nonce % 10000 === 0) {
            await new Promise(resolve => setTimeout(resolve, 0));
        }
    }

    throw new Error('Could not solve proof of work within iteration limit');
}

/**
 * Get a new POW challenge from the server
 * @returns {Promise<object>} Challenge data
 */
async function getPOWChallenge() {
    const response = await apiRequest('/pow/');
    return response;
}

/**
 * Initialize POW for a form
 * Sets the form_loaded_at timestamp and prepares POW fields
 * @param {HTMLFormElement} form - Form element
 */
async function initPOWForm(form) {
    // Set form loaded timestamp
    const loadedAtInput = form.querySelector('[name="form_loaded_at"]');
    if (loadedAtInput) {
        loadedAtInput.value = Date.now() / 1000; // Unix timestamp in seconds
    }

    // Get POW challenge
    try {
        const challenge = await getPOWChallenge();

        const challengeInput = form.querySelector('[name="pow_challenge"]');
        if (challengeInput) {
            challengeInput.value = challenge.challenge;
        }

        // Store difficulty for later
        form.dataset.powDifficulty = challenge.difficulty || 4;

    } catch (error) {
        console.error('Error getting POW challenge:', error);
    }
}

/**
 * Solve POW before form submission
 * @param {HTMLFormElement} form - Form element
 * @returns {Promise<boolean>} True if POW solved successfully
 */
async function solvePOWForForm(form) {
    const challengeInput = form.querySelector('[name="pow_challenge"]');
    const nonceInput = form.querySelector('[name="pow_nonce"]');

    if (!challengeInput || !nonceInput) {
        console.error('POW form fields not found');
        return false;
    }

    const challenge = challengeInput.value;
    const difficulty = parseInt(form.dataset.powDifficulty) || 4;

    if (!challenge) {
        console.error('No POW challenge available');
        return false;
    }

    try {
        const nonce = await solvePOW(challenge, difficulty);
        nonceInput.value = nonce;
        return true;
    } catch (error) {
        console.error('Error solving POW:', error);
        return false;
    }
}

// Export for module systems if available
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        solvePOW,
        getPOWChallenge,
        initPOWForm,
        solvePOWForForm,
    };
}
