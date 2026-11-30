import assert from "node:assert/strict";
import { test } from "node:test";

import type { PartSummary } from "./constants.ts";
import { emptyParts, sortParts, zoneColor, zoneStates } from "./state.ts";

const part = (
	id: string,
	status: PartSummary["status"],
	score: number | null,
	zones: PartSummary["zones"] = []
): PartSummary => ({ id, label: id, status, score, damages: [], zones });

test("до анализа все детали не видны", () => {
	const [first] = emptyParts({
		parts: [{ id: "hood", label: "Капот", zones: ["hood"] }],
	});
	assert.equal(first.status, "Не видно");
	assert.equal(first.score, null);
});

test("повреждённые детали идут первыми, по убыванию балла", () => {
	const sorted = sortParts([
		part("unseen", "Не видно", null),
		part("weak", "Бита", 0.2),
		part("intact", "Не бита", 0),
		part("strong", "Бита", 3),
	]);
	assert.deepEqual(
		sorted.map(p => p.id),
		["strong", "weak", "intact", "unseen"]
	);
});

test("парная деталь подсвечивает обе стороны с пометкой", () => {
	const zones = zoneStates([
		part("headlight", "Бита", 1, ["left_headlight", "right_headlight"]),
		part("hood", "Не бита", 0, ["hood"]),
		part("trunk", "Бита", 1),
	]);
	assert.equal(zones.left_headlight?.sideUnknown, true);
	assert.equal(zones.right_headlight?.status, "Бита");
	assert.equal(zones.hood?.sideUnknown, false);
	assert.equal(Object.keys(zones).length, 3);
});

test("повреждение с малым баллом не окрашивается в зелёный", () => {
	assert.equal(
		zoneColor({ status: "Бита", score: 0 }),
		"rgba(230, 170, 0, 0.7)"
	);
	assert.equal(zoneColor({ status: "Бита", score: 5 }), "rgba(230, 0, 0, 0.7)");
	assert.equal(
		zoneColor({ status: "Не бита", score: 0 }),
		"rgba(0, 160, 60, 0.4)"
	);
	assert.equal(zoneColor({ status: "Не видно", score: null }), "transparent");
	assert.equal(zoneColor(undefined), "transparent");
});
