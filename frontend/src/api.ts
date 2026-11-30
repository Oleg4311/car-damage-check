import type { AnalyzeResult, Meta, ServerStatus } from "./constants.ts";

// Пусто: API на том же адресе (сборка за FastAPI или прокси Vite).
const BASE = (import.meta.env.VITE_API_URL ?? "").replace(/\/$/, "");

async function request<T>(path: string, init?: RequestInit): Promise<T> {
	let response: Response;
	try {
		response = await fetch(BASE + path, init);
	} catch {
		throw new Error("Сервер недоступен. Проверьте, что backend запущен.");
	}
	if (!response.ok) {
		const body = await response.json().catch(() => null);
		throw new Error(
			typeof body?.detail === "string"
				? body.detail
				: `Ошибка сервера (${response.status}).`
		);
	}
	return response.json() as Promise<T>;
}

export const getStatus = () => request<ServerStatus>("/api/status");
export const getMeta = () => request<Meta>("/api/meta");
export const getDemo = () => request<AnalyzeResult>("/api/demo");

export function analyze(files: File[]) {
	const body = new FormData();
	files.forEach(file => body.append("files", file));
	return request<AnalyzeResult>("/api/analyze", { method: "POST", body });
}
