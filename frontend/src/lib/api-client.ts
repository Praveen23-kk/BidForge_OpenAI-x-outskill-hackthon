const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

// A knowledge base source a generated section was written from
export interface Citation {
  index: number; // the [n] number used in the draft text
  title: string;
  category?: string | null;
  kb_id?: string | null;
  chunk_id?: string | null;
  chunk_index?: number | null;
  distance?: number | null;
  snippet: string;
}

// Helper to get authorization headers
function getHeaders(isMultipart = false) {
  const token = typeof window !== "undefined" ? localStorage.getItem("bidforge_token") : null;
  const headers: Record<string, string> = {};
  
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  
  if (!isMultipart) {
    headers["Content-Type"] = "application/json";
  }
  
  return headers;
}

// Global fetch wrapper with error handling
async function request<T = any>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const url = `${API_BASE_URL}${endpoint}`;
  const response = await fetch(url, options);

  if (!response.ok) {
    const errorBody = await response.json().catch(() => ({ detail: "Unknown error occurred" }));
    throw new Error(errorBody.detail || response.statusText);
  }

  // Handle file download/blob responses
  const contentType = response.headers.get("Content-Type");
  if (contentType && contentType.includes("application/vnd.openxmlformats-officedocument")) {
    return response.blob() as unknown as T;
  }

  if (response.status === 204) {
    return null as unknown as T;
  }

  return response.json();
}

export const api = {
  // Auth Operations
  auth: {
    async register(data: any) {
      return request("/auth/register", {
        method: "POST",
        body: JSON.stringify(data),
        headers: getHeaders(),
      });
    },

    async login(username: string, password: string) {
      const formData = new URLSearchParams();
      formData.append("username", username);
      formData.append("password", password);

      const res = await fetch(`${API_BASE_URL}/auth/login`, {
        method: "POST",
        headers: {
          "Content-Type": "application/x-www-form-urlencoded",
        },
        body: formData.toString(),
      });

      if (!res.ok) {
        const errorBody = await res.json().catch(() => ({ detail: "Login failed" }));
        throw new Error(errorBody.detail || "Login failed");
      }

      const tokenData = await res.json();
      if (typeof window !== "undefined") {
        localStorage.setItem("bidforge_token", tokenData.access_token);
      }
      return tokenData;
    },

    async getMe() {
      return request("/auth/me", {
        method: "GET",
        headers: getHeaders(),
      });
    },

    logout() {
      if (typeof window !== "undefined") {
        localStorage.removeItem("bidforge_token");
      }
    },
  },

  // RFP Operations
  rfps: {
    async upload(file: File) {
      const formData = new FormData();
      formData.append("file", file);
      return request("/rfps/upload", {
        method: "POST",
        body: formData,
        headers: getHeaders(true),
      });
    },

    async list() {
      return request("/rfps/", {
        method: "GET",
        headers: getHeaders(),
      });
    },

    async get(id: string) {
      return request(`/rfps/${id}`, {
        method: "GET",
        headers: getHeaders(),
      });
    },

    async delete(id: string) {
      return request(`/rfps/${id}`, {
        method: "DELETE",
        headers: getHeaders(),
      });
    },

    async seed() {
      return request("/rfps/seed", {
        method: "POST",
        headers: getHeaders(),
      });
    },
  },

  // Knowledge Base Operations
  knowledge: {
    async upload(file: File, category: string) {
      const formData = new FormData();
      formData.append("file", file);
      formData.append("category", category);
      return request("/knowledge/upload", {
        method: "POST",
        body: formData,
        headers: getHeaders(true),
      });
    },

    async list(category?: string) {
      const query = category ? `?category=${category}` : "";
      return request(`/knowledge/${query}`, {
        method: "GET",
        headers: getHeaders(),
      });
    },

    async delete(id: string) {
      return request(`/knowledge/${id}`, {
        method: "DELETE",
        headers: getHeaders(),
      });
    },

    async seed() {
      return request("/knowledge/seed", {
        method: "POST",
        headers: getHeaders(),
      });
    },
  },

  // Proposal Operations
  proposals: {
    async create(rfpId: string, title: string) {
      return request("/proposals/", {
        method: "POST",
        body: JSON.stringify({ rfp_id: rfpId, title }),
        headers: getHeaders(),
      });
    },

    async list(rfpId: string) {
      return request(`/proposals/rfp/${rfpId}`, {
        method: "GET",
        headers: getHeaders(),
      });
    },

    async get(id: string) {
      return request(`/proposals/${id}`, {
        method: "GET",
        headers: getHeaders(),
      });
    },

    async update(id: string, data: any) {
      return request(`/proposals/${id}`, {
        method: "PATCH",
        body: JSON.stringify(data),
        headers: getHeaders(),
      });
    },

    async generateSection(proposalId: string, sectionId: string, sectionTitle: string, requirements?: string, additionalContext?: string) {
      return request(`/proposals/${proposalId}/sections/generate`, {
        method: "POST",
        body: JSON.stringify({
          section_id: sectionId,
          section_title: sectionTitle,
          requirements,
          additional_context: additionalContext,
        }),
        headers: getHeaders(),
      });
    },

    // Streams a section draft over server-sent events: the sources arrive first,
    // then the text in fragments, then the full saved draft.
    async generateSectionStream(
      proposalId: string,
      section: { sectionId: string; sectionTitle: string; requirements?: string; additionalContext?: string },
      handlers: {
        onSources?: (citations: Citation[]) => void;
        onToken?: (text: string) => void;
      } = {}
    ): Promise<string> {
      const response = await fetch(`${API_BASE_URL}/proposals/${proposalId}/sections/generate/stream`, {
        method: "POST",
        body: JSON.stringify({
          section_id: section.sectionId,
          section_title: section.sectionTitle,
          requirements: section.requirements,
          additional_context: section.additionalContext,
        }),
        headers: { ...getHeaders(), Accept: "text/event-stream" },
      });

      if (!response.ok || !response.body) {
        const errorBody = await response.json().catch(() => ({ detail: "Unknown error occurred" }));
        throw new Error(errorBody.detail || response.statusText);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let finalText: string | null = null;

      const handleEvent = (block: string) => {
        let event = "message";
        let data = "";
        for (const line of block.split("\n")) {
          if (line.startsWith("event:")) event = line.slice(6).trim();
          else if (line.startsWith("data:")) data += line.slice(5).trim();
        }
        if (!data) return;
        const payload = JSON.parse(data);
        if (event === "sources") handlers.onSources?.(payload.citations || []);
        else if (event === "token") handlers.onToken?.(payload.text || "");
        else if (event === "done") finalText = payload.content ?? "";
        else if (event === "error") throw new Error(payload.detail || "Generation failed");
      };

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const blocks = buffer.split("\n\n");
        buffer = blocks.pop() || "";
        blocks.forEach(handleEvent);
      }
      if (buffer.trim()) handleEvent(buffer);

      if (finalText === null) {
        throw new Error("The connection closed before the draft was finished.");
      }
      return finalText;
    },

    async downloadExport(proposalId: string, format: string = "docx"): Promise<Blob> {
      return request<Blob>(`/proposal/${proposalId}/export?format=${format}`, {
        method: "POST",
        headers: getHeaders(),
      });
    },
  },

  // Compliance Operations
  compliance: {
    async getItems(rfpId: string) {
      return request(`/compliance/rfp/${rfpId}`, {
        method: "GET",
        headers: getHeaders(),
      });
    },

    async verify(proposalId: string) {
      return request("/compliance/verify", {
        method: "POST",
        body: JSON.stringify({ proposal_id: proposalId }),
        headers: getHeaders(),
      });
    },
  },
};
