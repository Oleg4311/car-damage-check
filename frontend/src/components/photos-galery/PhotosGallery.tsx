import React from "react";
import { Card } from "@gravity-ui/uikit";
import styles from "./PhotosGallery.module.css";
import type { Finding } from "../../constants";

export interface GalleryPhoto {
	key: string;
	name: string;
	url: string;
	findings: Finding[];
}

interface Props {
	photos: GalleryPhoto[];
	/** Не задан, если фотографии нельзя удалить (пример с сервера). */
	onRemove?: (key: string) => void;
}

const percent = (value: number) => `${value * 100}%`;

export const PhotosGallery: React.FC<Props> = ({ photos, onRemove }) => (
	<div className={styles.gallery}>
		{photos.length === 0 && (
			<div className={styles.empty}>Фотографии не выбраны</div>
		)}
		{photos.map(photo => (
			<Card key={photo.key} className={styles.card}>
				<div className={styles.frame}>
					<img src={photo.url} alt={photo.name} className={styles.img} />
					{photo.findings.map((finding, index) => (
						<div
							key={index}
							className={styles.box}
							style={{
								left: percent(finding.box.x),
								top: percent(finding.box.y),
								width: percent(finding.box.width),
								height: percent(finding.box.height),
							}}
							title={`${finding.partLabel}: ${finding.damageLabel}`}
						>
							<span className={styles.number}>{index + 1}</span>
						</div>
					))}
				</div>
				<div className={styles.caption}>{photo.name}</div>
				{photo.findings.length > 0 && (
					<ol className={styles.findings}>
						{photo.findings.map((finding, index) => (
							<li key={index}>
								{index + 1}. {finding.partLabel}:{" "}
								{finding.damageLabel.toLowerCase()} ({finding.score.toFixed(2)})
							</li>
						))}
					</ol>
				)}
				{onRemove && (
					<button
						type="button"
						className={styles.removeBtn}
						onClick={() => onRemove(photo.key)}
						aria-label="Удалить фото"
					>
						&times;
					</button>
				)}
			</Card>
		))}
	</div>
);
