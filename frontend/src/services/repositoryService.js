import api from "./api";

export async function fetchRepositories(params = {}) {
  const cleaned = Object.fromEntries(
    Object.entries(params).filter(([, v]) => v !== "" && v !== null && v !== undefined)
  );
  const response = await api.get("/api/repositories", { params: cleaned });
  return response.data;
}

export async function searchRepositories(params = {}) {
  const cleaned = Object.fromEntries(
    Object.entries(params).filter(([, v]) => v !== "" && v !== null && v !== undefined)
  );
  const response = await api.get("/api/repositories/search", { params: cleaned });
  return response.data;
}

export async function fetchRepositoryById(id) {
  const response = await api.get(`/api/repositories/${id}`);
  return response.data;
}
