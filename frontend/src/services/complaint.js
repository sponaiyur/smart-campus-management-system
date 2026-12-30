import { apiRequest } from "./api";

export function getComplaintOptions() {
  return apiRequest("/complaints/options");
}

export function getMyComplaints() {
  return apiRequest("/complaints/my");
}

export function createComplaint(data) {
  return apiRequest("/complaints/", {
    method: "POST",
    body: data,
  });
}

export function getComplaint(complaintId) {
  return apiRequest(`/complaints/${complaintId}`);
}

export function getComplaintActivity(complaintId) {
  return apiRequest(`/complaints/${complaintId}/activity`);
}

// Staff/admin functions

export function getComplaintQueue(filters = {}) {
  const params = new URLSearchParams();

  Object.entries(filters).forEach(([key, value]) => {
    if (value !== "" && value !== null && value !== undefined) {
      params.set(key, value);
    }
  });

  const query = params.toString();
  return apiRequest(`/complaints/queue${query ? `?${query}` : ""}`);
}

export function getStaffOptions() {
  return apiRequest("/complaints/staff-options");
}

export function getAssignmentHistory(complaintId) {
  return apiRequest(`/complaints/${complaintId}/assignments`);
}

export function assignComplaint(complaintId, staffId) {
  return apiRequest(`/complaints/${complaintId}/assign`, {
    method: "POST",
    body: { staff_id: Number(staffId) },
  });
}

export function updateComplaintStatus(complaintId, statusName) {
  return apiRequest(`/complaints/${complaintId}/status`, {
    method: "PATCH",
    body: { status_name: statusName },
  });
}

export function getAIComplaintSummary() {
  return apiRequest("/complaints/ai-summary");
}