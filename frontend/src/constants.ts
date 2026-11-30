export type ZoneId =
	| "hood"
	| "front_bumper"
	| "windshield"
	| "rear_window"
	| "rear_bumper"
	| "left_headlight"
	| "right_headlight"
	| "left_fender_front"
	| "right_fender_front"
	| "left_fender_rear"
	| "right_fender_rear"
	| "roof"
	| "left_door_front"
	| "right_door_front"
	| "left_door_rear"
	| "right_door_rear"
	| "left_mirror"
	| "right_mirror";

export type Status = "Бита" | "Не бита" | "Не видно";

/** Прямоугольник в долях ширины и высоты фотографии. */
export interface BBox {
	x: number;
	y: number;
	width: number;
	height: number;
}

export interface Finding {
	partId: string;
	partLabel: string;
	damageId: string;
	damageLabel: string;
	score: number;
	box: BBox;
}

export interface PartSummary {
	id: string;
	label: string;
	status: Status;
	score: number | null;
	damages: string[];
	zones: ZoneId[];
}

export interface AnalyzeResult {
	source: "model" | "hand_labeled_example";
	photos: { name: string; findings: Finding[]; image: string | null }[];
	parts: PartSummary[];
	finalScore: number | null;
}

export interface ServerStatus {
	mode: "model" | "demo";
	problems: string[];
	maxFiles: number;
	maxFileMb: number;
}

export interface Meta {
	parts: { id: string; label: string; zones: ZoneId[] }[];
}

/** Зоны на схеме вида сверху (viewBox 200x320, передняя часть машины вверху). */
export const ZONES: { id: ZoneId; points: string }[] = [
	{ id: "front_bumper", points: "65,10 140,10 145,35 60,35" },
	{ id: "hood", points: "60,35 146,35 146,92 60,92" },
	{ id: "windshield", points: "60,92 146,92 136,128 70,128" },
	{ id: "roof", points: "70,128 136,128 136,240 70,240" },
	{ id: "rear_window", points: "70,240 136,240 140,290 65,290" },
	{ id: "rear_bumper", points: "65,290 140,290 155,310 50,310" },
	{ id: "left_fender_front", points: "60,35 45,72 60,110" },
	{ id: "right_fender_front", points: "145,35 160,72 145,110" },
	{ id: "left_fender_rear", points: "70,240 55,265 65,290" },
	{ id: "right_fender_rear", points: "136,240 151,265 140,290" },
	{ id: "left_headlight", points: "68,22 84,18 86,28 70,32" },
	{ id: "right_headlight", points: "138,22 122,18 120,28 136,32" },
	{ id: "left_door_front", points: "60,128 60,170 70,170 70,128 60,92" },
	{ id: "right_door_front", points: "136,128 136,170 146,170 146,128 146,92" },
	{ id: "left_door_rear", points: "60,170 60,240 70,240 70,170" },
	{ id: "right_door_rear", points: "136,170 136,240 146,240 146,170" },
	{ id: "left_mirror", points: "60,110 45,122 60,134" },
	{ id: "right_mirror", points: "146,110 161,122 146,134" },
];
