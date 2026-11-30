import React, { useCallback, useEffect, useRef, useState } from "react";
import { Button, Text } from "@gravity-ui/uikit";
import styles from "./App.module.css";

import { InteractiveModel } from "./components/interactive-model/InteractiveModel";
import { PhotoUploader } from "./components/photo-uploader/PhotoUploader";
import { PhotosGallery } from "./components/photos-galery/PhotosGallery";
import { ResultsTable } from "./components/results-table/ResultsTable";

import { analyze, getDemo, getMeta, getStatus } from "./api";
import type { AnalyzeResult, PartSummary, ServerStatus } from "./constants";
import { emptyParts } from "./state";

export interface Photo {
	key: string;
	file: File;
	url: string;
}

export const App: React.FC = () => {
	const [photos, setPhotos] = useState<Photo[]>([]);
	const [result, setResult] = useState<AnalyzeResult | null>(null);
	const [server, setServer] = useState<ServerStatus | null>(null);
	const [baseParts, setBaseParts] = useState<PartSummary[]>([]);
	const [error, setError] = useState<string | null>(null);
	const [loading, setLoading] = useState(false);
	// Номер последнего запроса: ответ на устаревший запрос отбрасывается.
	const requestId = useRef(0);

	useEffect(() => {
		Promise.all([getStatus(), getMeta()])
			.then(([status, meta]) => {
				setServer(status);
				setBaseParts(emptyParts(meta));
			})
			.catch((reason: Error) => setError(reason.message));
	}, []);

	const resetAnalysis = useCallback(() => {
		requestId.current += 1;
		setResult(null);
		setError(null);
		setLoading(false);
	}, []);

	const handleAdd = useCallback(
		(file: File) => {
			resetAnalysis();
			const photo = {
				key: crypto.randomUUID(),
				file,
				url: URL.createObjectURL(file),
			};
			setPhotos(prev => [...prev, photo]);
		},
		[resetAnalysis]
	);

	const handleRemove = useCallback(
		(key: string) => {
			resetAnalysis();
			const removed = photos.find(photo => photo.key === key);
			if (removed) URL.revokeObjectURL(removed.url);
			setPhotos(photos.filter(photo => photo.key !== key));
		},
		[photos, resetAnalysis]
	);

	const handleResetAll = useCallback(() => {
		resetAnalysis();
		photos.forEach(photo => URL.revokeObjectURL(photo.url));
		setPhotos([]);
	}, [photos, resetAnalysis]);

	const run = useCallback(async (load: () => Promise<AnalyzeResult>) => {
		const id = ++requestId.current;
		setLoading(true);
		setError(null);
		setResult(null);
		try {
			const response = await load();
			if (id === requestId.current) setResult(response);
		} catch (reason) {
			if (id === requestId.current) setError((reason as Error).message);
		} finally {
			if (id === requestId.current) setLoading(false);
		}
	}, []);

	const isExample = result?.source === "hand_labeled_example";
	const gallery = isExample
		? result.photos.map(photo => ({
				key: photo.name,
				name: photo.name,
				url: photo.image ?? "",
				findings: photo.findings,
			}))
		: photos.map((photo, index) => ({
				key: photo.key,
				name: photo.file.name,
				url: photo.url,
				findings: result?.photos[index]?.findings ?? [],
			}));
	const parts = result?.parts ?? baseParts;
	const demoMode = server?.mode === "demo";

	return (
		<div className={styles.layout}>
			<header className={styles.header}>
				<div className={styles.titleWrap}>
					<Text variant="header-1" className={styles.title}>
						Проверка битых авто
					</Text>
					<Text variant="body-2" className={styles.subtitle}>
						Загрузите фото повреждений для анализа
					</Text>
				</div>
				<div className={styles.actions}>
					<PhotoUploader onAdd={handleAdd} />
					<Button
						view="action"
						size="l"
						onClick={() => run(() => analyze(photos.map(p => p.file)))}
						disabled={photos.length === 0 || server?.mode !== "model"}
						loading={loading}
					>
						Проанализировать
					</Button>
					<Button
						view="outlined-action"
						size="l"
						onClick={() => run(getDemo)}
						disabled={!server || loading}
					>
						Показать пример
					</Button>
					<Button view="flat" size="l" onClick={resetAnalysis}>
						Сбросить анализ
					</Button>
					<Button view="flat" size="l" onClick={handleResetAll}>
						Сбросить всё
					</Button>
				</div>
			</header>

			<div className={styles.notices}>
				{demoMode && (
					<div className={styles.notice} role="status">
						<strong>Демо-режим.</strong> Весов моделей на сервере нет, поэтому
						анализ своих фотографий отключён. Кнопка «Показать пример» открывает
						рисунки с ручной разметкой.
						<details>
							<summary>Чего не хватает</summary>
							{server.problems.map(problem => (
								<div key={problem}>{problem}</div>
							))}
						</details>
					</div>
				)}
				{isExample && (
					<div className={styles.example} role="status">
						Это синтетический пример: картинки нарисованы, повреждения размечены
						вручную. Это не результат нейросети.
					</div>
				)}
				{error && (
					<div className={styles.error} role="alert">
						{error}
					</div>
				)}
			</div>

			<div className={styles.middle}>
				<InteractiveModel parts={parts} />
				<PhotosGallery
					photos={gallery}
					onRemove={isExample ? undefined : handleRemove}
				/>
			</div>

			<footer className={styles.footer}>
				<ResultsTable data={parts} finalScore={result?.finalScore ?? null} />
			</footer>
		</div>
	);
};
