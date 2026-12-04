
import { apiRequest } from "./api";

export function getTimetableResolution(simulatedDatetime = null) {
  return apiRequest("/timetable/resolve", {
    method: "POST",
    body: simulatedDatetime
      ? { simulated_datetime: simulatedDatetime }
      : {},
  });
}
