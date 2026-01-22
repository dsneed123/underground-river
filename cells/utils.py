"""
H3 hexagonal grid utilities.
"""

import h3
from django.contrib.gis.geos import Polygon, Point

# Default H3 resolution (7 = ~5km hexagons)
DEFAULT_RESOLUTION = 7


def lat_lng_to_h3(lat, lng, resolution=DEFAULT_RESOLUTION):
    """
    Convert latitude/longitude to H3 index.

    Args:
        lat: Latitude
        lng: Longitude
        resolution: H3 resolution (0-15, default 7)

    Returns:
        str: H3 index
    """
    return h3.latlng_to_cell(lat, lng, resolution)


def h3_to_center(h3_index):
    """
    Get the center point of an H3 cell.

    Args:
        h3_index: H3 index string

    Returns:
        tuple: (lat, lng)
    """
    return h3.cell_to_latlng(h3_index)


def h3_to_geometry(h3_index):
    """
    Convert H3 index to a Django Polygon geometry.

    Args:
        h3_index: H3 index string

    Returns:
        Polygon: Django GIS Polygon
    """
    boundary = h3.cell_to_boundary(h3_index)
    # h3 returns (lat, lng) tuples, convert to (lng, lat) for GIS
    coords = [(lng, lat) for lat, lng in boundary]
    # Close the polygon
    coords.append(coords[0])
    return Polygon(coords, srid=4326)


def h3_to_geojson(h3_index):
    """
    Convert H3 index to GeoJSON polygon.

    Args:
        h3_index: H3 index string

    Returns:
        dict: GeoJSON polygon
    """
    boundary = h3.cell_to_boundary(h3_index)
    coords = [[lng, lat] for lat, lng in boundary]
    coords.append(coords[0])  # Close the polygon

    return {
        'type': 'Polygon',
        'coordinates': [coords]
    }


def get_cells_in_bbox(min_lat, min_lng, max_lat, max_lng, resolution=DEFAULT_RESOLUTION):
    """
    Get all H3 cells that intersect a bounding box.

    Args:
        min_lat, min_lng: Southwest corner
        max_lat, max_lng: Northeast corner
        resolution: H3 resolution

    Returns:
        set: Set of H3 indices
    """
    # Create polygon from bounding box
    bbox_coords = [
        (min_lng, min_lat),
        (max_lng, min_lat),
        (max_lng, max_lat),
        (min_lng, max_lat),
        (min_lng, min_lat)
    ]

    # Convert to h3 format (lat, lng)
    h3_coords = [(lat, lng) for lng, lat in bbox_coords]

    # Get all cells that cover the polygon
    try:
        cells = h3.polygon_to_cells(
            h3.LatLngPoly(h3_coords),
            resolution
        )
        return set(cells)
    except Exception:
        # Fallback: sample points within bbox
        cells = set()
        lat_step = (max_lat - min_lat) / 10
        lng_step = (max_lng - min_lng) / 10

        for i in range(11):
            for j in range(11):
                lat = min_lat + (i * lat_step)
                lng = min_lng + (j * lng_step)
                cells.add(lat_lng_to_h3(lat, lng, resolution))

        return cells


def get_neighboring_cells(h3_index, ring_size=1):
    """
    Get neighboring cells within a given ring size.

    Args:
        h3_index: Center cell H3 index
        ring_size: Number of rings (1 = immediate neighbors)

    Returns:
        set: Set of H3 indices including center
    """
    return set(h3.grid_disk(h3_index, ring_size))


def cell_to_geojson_feature(h3_index, properties=None):
    """
    Convert H3 cell to GeoJSON Feature.

    Args:
        h3_index: H3 index string
        properties: Optional dict of properties

    Returns:
        dict: GeoJSON Feature
    """
    center = h3_to_center(h3_index)

    feature_props = {
        'h3_index': h3_index,
        'center_lat': center[0],
        'center_lng': center[1]
    }

    if properties:
        feature_props.update(properties)

    return {
        'type': 'Feature',
        'geometry': h3_to_geojson(h3_index),
        'properties': feature_props
    }


def cells_to_geojson_collection(cells_data):
    """
    Convert multiple cells to a GeoJSON FeatureCollection.

    Args:
        cells_data: List of dicts with 'h3_index' and optional properties

    Returns:
        dict: GeoJSON FeatureCollection
    """
    features = []

    for cell in cells_data:
        h3_index = cell.get('h3_index') or cell.get('h3Index')
        properties = {k: v for k, v in cell.items() if k not in ('h3_index', 'h3Index')}
        features.append(cell_to_geojson_feature(h3_index, properties))

    return {
        'type': 'FeatureCollection',
        'features': features
    }
