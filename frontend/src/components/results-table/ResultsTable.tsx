import React from "react";
import styles from "./ResultsTable.module.css";
import type { PartSummary } from "../../constants";
import { sortParts } from "../../state";

interface Props {
	data: PartSummary[];
	finalScore: number | null;
}

export const ResultsTable: React.FC<Props> = ({ data, finalScore }) => (
	<div className={styles.container}>
		<table className={styles.table}>
			<thead>
				<tr>
					<th>Часть машины</th>
					<th>Бита/не бита</th>
					<th>Повреждения</th>
					<th>Степень</th>
				</tr>
			</thead>
			<tbody>
				{sortParts(data).map(row => (
					<tr
						key={row.id}
						data-status={row.status}
						className={row.status === "Бита" ? styles.damaged : undefined}
					>
						<td>{row.label}</td>
						<td>{row.status}</td>
						<td>{row.damages.join(", ")}</td>
						<td>{row.score?.toFixed(2)}</td>
					</tr>
				))}
			</tbody>
		</table>
		<div className={styles.footer}>
			Средняя степень найденных повреждений: {finalScore?.toFixed(2) ?? "нет"}
		</div>
		<p className={styles.hint}>
			Степень (0-5) считается по площади: пересечение области повреждения с
			деталью, делённое на их объединение, умноженное на 5. Это не экспертная
			оценка и не стоимость ремонта.
		</p>
	</div>
);
