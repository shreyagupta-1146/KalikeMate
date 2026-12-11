// Backend address. Override with VITE_API_BASE in .env (e.g. for a deployed backend).
export const API_BASE: string = (import.meta.env.VITE_API_BASE as string | undefined) ?? "http://127.0.0.1:8001";
