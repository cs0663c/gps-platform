import math


def calculate_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate distance between two points in meters using Haversine formula."""
    R = 6371000
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(delta_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c


def is_valid_gps(lat: float, lon: float) -> bool:
    """Check if GPS coordinates are within valid range."""
    return -90 <= lat <= 90 and -180 <= lon <= 180


def is_zero_coordinate(lat: float, lon: float) -> bool:
    """Check if coordinate is at (0, 0), which often indicates invalid GPS fix."""
    return abs(lat) < 0.0001 and abs(lon) < 0.0001
