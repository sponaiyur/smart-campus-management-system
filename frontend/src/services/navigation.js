import { apiRequest } from "./api";

export function getCampusLocations() {
  return apiRequest("/navigation/locations");
}

export function getNavigationRoute(startLocationId, destinationLocationId) {
  return apiRequest("/navigation/route", {
    method: "POST",
    body: {
      start_location_id: Number(startLocationId),
      destination_location_id: Number(destinationLocationId),
    },
  });
}