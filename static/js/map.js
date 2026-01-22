/**
 * Underground River - Leaflet Map with H3 Hexagonal Heatmap
 */

let map = null;
let cellsLayer = null;

// Default map center (US)
const DEFAULT_CENTER = [39.8283, -98.5795];
const DEFAULT_ZOOM = 4;

// Circle size scaling based on zoom
// At zoom 4 (country view): larger circles
// At zoom 12+ (city view): smaller circles, then stop scaling
const ZOOM_SCALE = {
    minZoom: 4,
    maxZoom: 12,
    minRadius: 8,    // Minimum circle radius (at high zoom)
    maxRadius: 20,   // Maximum circle radius (at low zoom)
};

// Heatmap color scale (low to high density)
const HEATMAP_COLORS = [
    { threshold: 1, color: '#3b82f6', opacity: 0.4 },   // Blue - low
    { threshold: 2, color: '#22c55e', opacity: 0.5 },   // Green
    { threshold: 3, color: '#eab308', opacity: 0.55 },  // Yellow
    { threshold: 5, color: '#f97316', opacity: 0.6 },   // Orange
    { threshold: 10, color: '#ef4444', opacity: 0.7 },  // Red - high
];

/**
 * Calculate circle radius based on current zoom level
 * Bigger circles when zoomed out, smaller when zoomed in
 */
function getRadiusForZoom(baseRadius) {
    const zoom = map ? map.getZoom() : DEFAULT_ZOOM;

    // Clamp zoom to our scale range
    const clampedZoom = Math.max(ZOOM_SCALE.minZoom, Math.min(ZOOM_SCALE.maxZoom, zoom));

    // Calculate scale factor (inverted - low zoom = high scale)
    const zoomRange = ZOOM_SCALE.maxZoom - ZOOM_SCALE.minZoom;
    const zoomProgress = (clampedZoom - ZOOM_SCALE.minZoom) / zoomRange;

    // Interpolate between max and min radius
    const radiusRange = ZOOM_SCALE.maxRadius - ZOOM_SCALE.minRadius;
    const scaledRadius = ZOOM_SCALE.maxRadius - (zoomProgress * radiusRange);

    // Add the count-based bonus
    return scaledRadius + baseRadius;
}

/**
 * Update all circle sizes when zoom changes
 */
function updateCircleSizes() {
    cellsLayer.eachLayer((layer) => {
        if (layer.cellData) {
            const countBonus = Math.min(layer.cellData.sighting_count * 1.5, 8);
            const newRadius = getRadiusForZoom(countBonus);
            layer.setRadius(newRadius);
        }
    });
}

/**
 * Initialize the Leaflet map
 */
function initMap() {
    map = L.map('map', {
        center: DEFAULT_CENTER,
        zoom: DEFAULT_ZOOM,
        zoomControl: true,
        attributionControl: true,
        tap: true,  // Better mobile touch
    });

    // Position zoom control for mobile
    map.zoomControl.setPosition('bottomright');

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
        maxZoom: 18,
    }).addTo(map);

    cellsLayer = L.layerGroup().addTo(map);
    addLegend();
    addHelpControl();

    if (navigator.geolocation) {
        navigator.geolocation.getCurrentPosition(
            (position) => {
                map.setView([position.coords.latitude, position.coords.longitude], 10);
            },
            () => console.log('Geolocation not available'),
            { timeout: 5000 }
        );
    }

    // Update on move/zoom
    map.on('moveend', debounce(() => loadCells(), 500));
    map.on('zoomend', () => updateCircleSizes());

    return map;
}

/**
 * Get current map bounds
 */
function getMapBounds() {
    const bounds = map.getBounds();
    return {
        min_lat: bounds.getSouth(),
        min_lng: bounds.getWest(),
        max_lat: bounds.getNorth(),
        max_lng: bounds.getEast(),
    };
}

/**
 * Load cells from API and render as hexagonal heatmap
 */
async function loadCells() {
    try {
        const bounds = getMapBounds();
        const params = new URLSearchParams(bounds);
        const response = await apiRequest(`/cells/bbox/?${params}`);
        const cells = response.cells || [];
        renderHeatmap(cells);
        updateLastUpdated();
    } catch (error) {
        console.error('Error loading cells:', error);
    }
}

/**
 * Convert H3 index to polygon coordinates
 */
function h3ToPolygon(h3Index) {
    try {
        // h3-js returns [[lat, lng], ...] for cell boundary
        const boundary = h3.cellToBoundary(h3Index);
        // Convert to [lng, lat] for Leaflet
        return boundary.map(([lat, lng]) => [lat, lng]);
    } catch (e) {
        console.error('Error converting H3 to polygon:', e);
        return null;
    }
}

/**
 * Render cells as circles that scale with zoom
 */
function renderHeatmap(cells) {
    cellsLayer.clearLayers();

    cells.forEach(cell => {
        const color = getHeatmapColor(cell.sighting_count);

        // Count-based bonus (more reports = slightly larger)
        const countBonus = Math.min(cell.sighting_count * 1.5, 8);
        const radius = getRadiusForZoom(countBonus);

        // Circle marker that scales with zoom
        const circle = L.circleMarker([cell.center_lat, cell.center_lng], {
            radius: radius,
            fillColor: color.color,
            color: '#ffffff',
            weight: 2,
            opacity: 0.95,
            fillOpacity: color.opacity,
        });

        circle.bindPopup(createCellPopup(cell), {
            maxWidth: 280,
            className: 'custom-popup'
        });
        circle.cellData = cell;
        cellsLayer.addLayer(circle);
    });
}

/**
 * Get heatmap color based on sighting count
 */
function getHeatmapColor(count) {
    for (let i = HEATMAP_COLORS.length - 1; i >= 0; i--) {
        if (count >= HEATMAP_COLORS[i].threshold) {
            return HEATMAP_COLORS[i];
        }
    }
    return HEATMAP_COLORS[0];
}

/**
 * Create popup content for a cell
 */
function createCellPopup(cell) {
    const types = cell.sighting_types || [];
    const uniqueTypes = [...new Set(types)];
    const typesBadges = uniqueTypes.length > 0
        ? uniqueTypes.map(t => {
            const colors = {
                vehicle: 'background:#fef2f2;color:#dc2626;border:1px solid #fecaca;',
                checkpoint: 'background:#fefce8;color:#ca8a04;border:1px solid #fef08a;',
                activity: 'background:#eff6ff;color:#2563eb;border:1px solid #bfdbfe;',
                other: 'background:#f3f4f6;color:#4b5563;border:1px solid #d1d5db;',
            };
            return `<span style="display:inline-block;padding:2px 8px;border-radius:12px;font-size:11px;margin-right:4px;${colors[t] || colors.other}">${getSightingTypeDisplay(t)}</span>`;
        }).join('')
        : '<span style="color:#9ca3af;font-size:12px;">No type specified</span>';

    const timeAgo = cell.latest_sighting ? formatRelativeTime(cell.latest_sighting) : 'N/A';

    // Determine urgency message
    let urgencyMsg = '';
    if (cell.sighting_count >= 10) {
        urgencyMsg = '<div style="background:#fef2f2;color:#dc2626;padding:6px 8px;border-radius:6px;font-size:11px;margin-bottom:8px;text-align:center;">⚠️ High activity area</div>';
    } else if (cell.sighting_count >= 5) {
        urgencyMsg = '<div style="background:#fff7ed;color:#c2410c;padding:6px 8px;border-radius:6px;font-size:11px;margin-bottom:8px;text-align:center;">Elevated activity</div>';
    }

    return `
        <div style="min-width:200px;max-width:280px;">
            ${urgencyMsg}
            <div style="font-size:18px;font-weight:700;color:#111827;margin-bottom:4px;">
                ${cell.sighting_count} Report${cell.sighting_count !== 1 ? 's' : ''}
            </div>
            <div style="font-size:13px;color:#6b7280;margin-bottom:10px;">
                ${cell.confirmation_count} community confirmation${cell.confirmation_count !== 1 ? 's' : ''}
            </div>
            <div style="margin-bottom:10px;">${typesBadges}</div>
            <div style="display:flex;justify-content:space-between;align-items:center;padding-top:8px;border-top:1px solid #e5e7eb;">
                <span style="font-size:11px;color:#9ca3af;">Updated ${timeAgo}</span>
                <a href="/report/?lat=${cell.center_lat}&lng=${cell.center_lng}"
                   style="display:inline-flex;align-items:center;padding:6px 12px;background:#1e40af;color:white;border-radius:6px;font-size:12px;font-weight:500;text-decoration:none;">
                    + Report
                </a>
            </div>
        </div>
    `;
}

/**
 * Add legend to map
 */
function addLegend() {
    const legend = L.control({ position: 'bottomleft' });

    legend.onAdd = function() {
        const div = L.DomUtil.create('div', 'legend');
        div.style.cssText = 'background:white;padding:8px 10px;border-radius:8px;box-shadow:0 2px 6px rgba(0,0,0,0.15);font-size:11px;max-width:120px;';
        div.innerHTML = `
            <div style="font-weight:600;margin-bottom:6px;color:#374151;">Reports</div>
            <div style="display:flex;align-items:center;margin-bottom:3px;"><span style="display:inline-block;width:12px;height:12px;border-radius:50%;background:#ef4444;margin-right:6px;"></span><span style="color:#6b7280;">10+ high</span></div>
            <div style="display:flex;align-items:center;margin-bottom:3px;"><span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:#f97316;margin-right:6px;"></span><span style="color:#6b7280;">5-9</span></div>
            <div style="display:flex;align-items:center;margin-bottom:3px;"><span style="display:inline-block;width:9px;height:9px;border-radius:50%;background:#eab308;margin-right:6px;"></span><span style="color:#6b7280;">3-4</span></div>
            <div style="display:flex;align-items:center;margin-bottom:3px;"><span style="display:inline-block;width:8px;height:8px;border-radius:50%;background:#22c55e;margin-right:6px;"></span><span style="color:#6b7280;">2</span></div>
            <div style="display:flex;align-items:center;"><span style="display:inline-block;width:7px;height:7px;border-radius:50%;background:#3b82f6;margin-right:6px;"></span><span style="color:#6b7280;">1 low</span></div>
        `;
        return div;
    };

    legend.addTo(map);
}

/**
 * Add help control for mobile
 */
function addHelpControl() {
    const helpControl = L.control({ position: 'topright' });

    helpControl.onAdd = function() {
        const div = L.DomUtil.create('div', 'help-control');
        div.style.cssText = 'background:white;padding:8px 12px;border-radius:8px;box-shadow:0 2px 6px rgba(0,0,0,0.15);font-size:12px;cursor:pointer;';
        div.innerHTML = `
            <div style="display:flex;align-items:center;color:#1e40af;">
                <svg style="width:16px;height:16px;margin-right:4px;" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                <span>Tap circles for info</span>
            </div>
        `;

        // Prevent map interaction when clicking
        L.DomEvent.disableClickPropagation(div);

        div.addEventListener('click', function() {
            const banner = document.getElementById('info-banner');
            const showBtn = document.getElementById('show-info-btn');
            if (banner) {
                banner.classList.remove('hidden');
                if (showBtn) showBtn.classList.add('hidden');
                localStorage.removeItem('infoBannerDismissed');
            }
        });

        return div;
    };

    helpControl.addTo(map);
}

/**
 * Filter cells by sighting type
 */
function filterCells(type) {
    cellsLayer.eachLayer((layer) => {
        const cell = layer.cellData;
        if (!cell) return;

        if (type === 'all') {
            layer.setStyle({ opacity: 0.8, fillOpacity: getHeatmapColor(cell.sighting_count).opacity });
        } else {
            const hasType = (cell.sighting_types || []).includes(type);
            layer.setStyle({
                opacity: hasType ? 0.8 : 0.1,
                fillOpacity: hasType ? getHeatmapColor(cell.sighting_count).opacity : 0.05
            });
        }
    });
}

function clearCells() { cellsLayer.clearLayers(); }

// Aliases for compatibility
function loadSightings() { loadCells(); }
function filterSightings(type) { filterCells(type); }
function clearSightings() { clearCells(); }
