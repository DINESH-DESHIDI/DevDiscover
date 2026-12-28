import api from "./api";

export async function fetchProblems(params = {}) {
  const cleaned = Object.fromEntries(
    Object.entries(params).filter(([, v]) => v !== "" && v !== null && v !== undefined)
  );
  const response = await api.get("/api/problems", { params: cleaned });
  return response.data;
}

export async function searchProblems(params = {}) {
  const cleaned = Object.fromEntries(
    Object.entries(params).filter(([, v]) => v !== "" && v !== null && v !== undefined)
  );
  const response = await api.get("/api/problems/search", { params: cleaned });
  return response.data;
}

export async function fetchProblemById(id) {
  const response = await api.get(`/api/problems/${id}`);
  return response.data;
}

export async function fetchSimilarProblems(id, limit = 4) {
  const response = await api.get(`/api/problems/${id}/similar`, { params: { limit } });
  return response.data;
}
