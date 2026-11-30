import React, { useMemo, useRef, useState } from "react";
import styles from "./InteractiveModel.module.css";
import { ZONES, type PartSummary, type ZoneId } from "../../constants";
import { zoneColor, zoneStates } from "../../state";

export const InteractiveModel: React.FC<{ parts: PartSummary[] }> = ({
	parts,
}) => {
	const zones = useMemo(() => zoneStates(parts), [parts]);
	const [hovered, setHovered] = useState<ZoneId | null>(null);
	const [tooltipPos, setTooltipPos] = useState({ x: 0, y: 0 });
	const containerRef = useRef<HTMLDivElement>(null);

	const handleMouseMove = (e: React.MouseEvent) => {
		const rect = containerRef.current?.getBoundingClientRect();
		if (!rect) return;
		setTooltipPos({
			x: e.clientX - rect.left + 10,
			y: e.clientY - rect.top + 10,
		});
	};

	const active = hovered ? zones[hovered] : undefined;

	return (
		<div className={styles.container} ref={containerRef}>
			<svg
				viewBox="0 0 200 320"
				className={styles.scheme}
				preserveAspectRatio="xMidYMid meet"
				role="img"
				aria-label="Схема автомобиля, вид сверху"
			>
				{/* Фоновое изображение автомобиля */}
				<image
					href="/images/car-top-realistic.png"
					x="0"
					y="0"
					width="200"
					height="320"
					preserveAspectRatio="xMidYMid meet"
				/>

				{ZONES.map(zone => {
					const part = zones[zone.id];
					const visible = part !== undefined && part.status !== "Не видно";
					return (
						<polygon
							key={zone.id}
							data-zone={zone.id}
							points={zone.points}
							fill={zoneColor(part)}
							stroke={visible ? "#999" : "none"}
							strokeWidth={1}
							onMouseEnter={() => setHovered(zone.id)}
							onMouseLeave={() => setHovered(null)}
							onMouseMove={handleMouseMove}
							className={styles.part}
						/>
					);
				})}
			</svg>
			<p className={styles.legend}>
				Левая и правая стороны не различаются: у парных деталей подсвечиваются
				обе. Колёса, пороги, фонари и другие детали вне схемы смотрите в
				таблице.
			</p>

			{active && (
				<div
					className={styles.tooltip}
					style={{ top: tooltipPos.y, left: tooltipPos.x }}
				>
					<strong>{active.label}</strong>
					<br />
					Статус: {active.status}
					{active.damages.length > 0 && (
						<div>
							{active.damages.join(", ")}: {active.score?.toFixed(2)}
						</div>
					)}
					{active.sideUnknown && <div>Сторона не определяется</div>}
				</div>
			)}
		</div>
	);
};
