
import requests

def get_coordinates(address):
    """Convert an address into latitude and longitude."""
    url = "https://nominatim.openstreetmap.org/search"

    headers = {
        "User-Agent": "ResQ-Ambulance-Dispatch/1.0"
    }

    params = {
        "q": address,
        "format": "json",
        "limit": 1
    }

    try:
        response = requests.get(
            url,
            params=params,
            headers=headers,
            timeout=15
        )
        response.raise_for_status()

        results = response.json()

        if not results:
            return None

        return (
            float(results[0]["lat"]),
            float(results[0]["lon"])
        )

    except requests.RequestException as error:
        print("Location error:", error)
        return None


def get_road_distance(start_lat, start_lon, end_lat, end_lon):
    """Calculate road distance using OSRM."""

    url = (
        f"https://router.project-osrm.org/route/v1/driving/"
        f"{start_lon},{start_lat};{end_lon},{end_lat}"
    )

    params = {
        "overview": "false"
    }

    try:
        response = requests.get(url, params=params, timeout=20)
        response.raise_for_status()

        data = response.json()

        if data.get("code") != "Ok" or not data.get("routes"):
            return None

        route = data["routes"][0]

        return {
            "distance_km": round(route["distance"] / 1000, 2),
            "duration_minutes": round(route["duration"] / 60, 1)
        }

    except requests.RequestException as error:
        print("Distance error:", error)
        return None
