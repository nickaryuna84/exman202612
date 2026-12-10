"""Точка входа: загружает настройки и запускает пакетный анализ."""

import config
from src.analyzer import OrderAnalyzer


def main() -> None:
    analyzer = OrderAnalyzer(
        data_dir=config.DATA_DIR,
        reports_dir=config.REPORTS_DIR,
        logs_dir=config.LOGS_DIR,
        output_filename=config.OUTPUT_FILENAME,
        error_log_filename=config.ERROR_LOG_FILENAME,
        status_column=config.STATUS_COLUMN,
        status_value=config.STATUS_VALUE,
        amount_column=config.AMOUNT_COLUMN,
        required_columns=config.REQUIRED_COLUMNS,
    )
    processed, failed = analyzer.process_all()
    print(f"Обработано файлов: {processed}")
    print(f"Файлов с ошибками: {failed}")


if __name__ == "__main__":
    main()
