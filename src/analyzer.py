"""Пакетный анализ заказов интернет-магазина."""

from datetime import datetime
from pathlib import Path

import pandas as pd


class OrderAnalyzer:
    """Читает CSV-файлы заказов, считает метрики по доставленным и пишет отчёт."""

    def __init__(
        self,
        data_dir: Path,
        reports_dir: Path,
        logs_dir: Path,
        output_filename: str,
        error_log_filename: str,
        status_column: str,
        status_value: str,
        amount_column: str,
        required_columns: tuple[str, ...],
    ) -> None:
        self.data_dir = Path(data_dir)
        self.reports_dir = Path(reports_dir)
        self.logs_dir = Path(logs_dir)
        self.output_path = self.reports_dir / output_filename
        self.error_log_path = self.logs_dir / error_log_filename
        self.status_column = status_column
        self.status_value = status_value
        self.amount_column = amount_column
        self.required_columns = required_columns

    def load_file(self, path: Path) -> pd.DataFrame:
        """Загружает один CSV и проверяет, что формат пригоден для расчёта.

        Пустой файл, битый CSV, чужой набор колонок и нечисловая сумма
        считаются ошибкой формата: вызывающий код пропускает файл и пишет лог.
        """
        if path.stat().st_size == 0:
            raise ValueError("Файл пуст")

        try:
            frame = pd.read_csv(path)
        except pd.errors.EmptyDataError as exc:
            raise ValueError("Файл пуст или не содержит данных") from exc
        except pd.errors.ParserError as exc:
            raise ValueError(f"CSV повреждён и не разбирается: {exc}") from exc

        if frame.empty:
            raise ValueError("Файл не содержит строк с заказами")

        missing = [column for column in self.required_columns if column not in frame.columns]
        if missing:
            raise ValueError(
                "Неверный формат: нет колонок " + ", ".join(missing)
            )

        amounts = pd.to_numeric(frame[self.amount_column], errors="coerce")
        non_numeric = amounts.isna() & frame[self.amount_column].notna()
        if non_numeric.any():
            raise ValueError(
                f"Колонка {self.amount_column} содержит нечисловые значения "
                f"({int(non_numeric.sum())} шт.)"
            )

        prepared = frame.copy()
        prepared[self.amount_column] = amounts
        return prepared

    def filter_delivered(self, frame: pd.DataFrame) -> pd.DataFrame:
        """Оставляет только заказы со статусом доставки из настроек."""
        delivered = frame[frame[self.status_column] == self.status_value]
        return delivered.copy()

    def calculate_metrics(self, frame: pd.DataFrame, file_name: str) -> dict:
        """Считает выручку, средний чек и число заказов по уже отфильтрованной таблице."""
        orders_count = int(len(frame))
        if orders_count == 0:
            total_revenue = 0.0
            average_check = 0.0
        else:
            total_revenue = float(frame[self.amount_column].sum())
            average_check = float(frame[self.amount_column].mean())

        return {
            "file_name": file_name,
            "total_revenue": round(total_revenue, 2),
            "average_check": round(average_check, 2),
            "orders_count": orders_count,
        }

    def process_file(self, path: Path) -> dict:
        """Полный цикл по одному файлу: загрузка, фильтр, метрики."""
        frame = self.load_file(path)
        delivered = self.filter_delivered(frame)
        return self.calculate_metrics(delivered, path.name)

    def process_all(self) -> tuple[int, int]:
        """Обрабатывает каждый CSV в data/. Ошибка одного файла не останавливает остальные.

        Возвращает пару (успешно обработано, пропущено из-за ошибок).
        """
        self.reports_dir.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        self.error_log_path.write_text("", encoding="utf-8")

        rows = []
        failed = 0
        for path in sorted(self.data_dir.glob("*.csv")):
            try:
                rows.append(self.process_file(path))
            except (ValueError, OSError, pd.errors.ParserError) as exc:
                failed += 1
                self.log_error(path.name, str(exc))

        self._save_report(rows)
        return len(rows), failed

    def log_error(self, file_name: str, message: str) -> None:
        """Дописывает одну строку в logs/errors.log."""
        moment = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        line = f"{moment} | {file_name} | {message}\n"
        with self.error_log_path.open("a", encoding="utf-8") as log_file:
            log_file.write(line)

    def _save_report(self, rows: list[dict]) -> None:
        report = pd.DataFrame(
            rows,
            columns=["file_name", "total_revenue", "average_check", "orders_count"],
        )
        report.to_csv(self.output_path, index=False, encoding="utf-8")
