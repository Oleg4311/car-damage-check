import type { Meta, PartSummary, ZoneId } from "./constants.ts";

export const MAX_SCORE = 5;

/** Таблица до анализа: все детали «Не видно». */
export function emptyParts(meta: Meta): PartSummary[] {
	return meta.parts.map(part => ({
		...part,
		status: "Не видно",
		score: null,
		damages: [],
	}));
}

const ORDER = { Бита: 0, "Не бита": 1, "Не видно": 2 } as const;

/** Сначала повреждённые (по убыванию балла), затем целые и невидимые. */
export function sortParts(parts: PartSummary[]): PartSummary[] {
	return [...parts].sort(
		(a, b) =>
			ORDER[a.status] - ORDER[b.status] || (b.score ?? 0) - (a.score ?? 0)
	);
}

export interface ZoneState extends PartSummary {
	/** Деталь парная, а модель не различает левую и правую стороны. */
	sideUnknown: boolean;
}

export function zoneStates(
	parts: PartSummary[]
): Partial<Record<ZoneId, ZoneState>> {
	const result: Partial<Record<ZoneId, ZoneState>> = {};
	for (const part of parts) {
		for (const zone of part.zones) {
			result[zone] = { ...part, sideUnknown: part.zones.length > 1 };
		}
	}
	return result;
}

/** Зелёный для целой детали, от жёлтого к красному по мере роста балла. */
export function zoneColor(
	part: Pick<PartSummary, "status" | "score"> | undefined
): string {
	if (!part || part.status === "Не видно") return "transparent";
	if (part.status === "Не бита") return "rgba(0, 160, 60, 0.4)";
	const share = Math.max(0, Math.min((part.score ?? 0) / MAX_SCORE, 1));
	return `rgba(230, ${Math.round(170 * (1 - share))}, 0, 0.7)`;
}
