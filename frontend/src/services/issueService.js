import api from "./api";

export async function fetchIssues(params = {}) {
  const cleaned = Object.fromEntries(
    Object.entries(params).filter(([, v]) => v !== "" && v !== null && v !== undefined)
  );
  const response = await api.get("/api/issues", { params: cleaned });
  return response.data;
}

export async function searchIssues(params = {}) {
  const cleaned = Object.fromEntries(
    Object.entries(params).filter(([, v]) => v !== "" && v !== null && v !== undefined)
  );
  const response = await api.get("/api/issues/search", { params: cleaned });
  return response.data;
}

export async function fetchIssueById(id) {
  const response = await api.get(`/api/issues/${id}`);
  return response.data;
}
