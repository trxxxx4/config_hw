"""Проверка запуска конвертера и его потоков вывода."""

import subprocess
import tempfile
import unittest
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "run.sh"


def run_cli(*args, cwd=ROOT):
    """Запустить пользовательский скрипт с захватом вывода."""
    return subprocess.run(
        [RUN, *args], cwd=cwd, capture_output=True, encoding="utf-8",
        check=False,
    )


class CliTest(unittest.TestCase):
    """Проверки запуска, формата вывода и кодов завершения."""

    def test_weather_example(self):
        """Конфигурация метеостанции преобразуется в YAML."""
        result = run_cli("--input", ROOT / "examples" / "weather.conf")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        config = yaml.safe_load(result.stdout)
        self.assertEqual(config["station"], "Восток")
        self.assertNotIn("&id", result.stdout)
        self.assertEqual(config["sensors"], [
            {
                "name": "Температура", "interval": 15.0, "unit": "°C",
                "thresholds": [0.5, 30.0],
            },
            {
                "name": "Влажность", "interval": 15.0, "unit": "%",
                "thresholds": [20.0, 80.0],
            },
        ])

    def test_theatre_example(self):
        """Театральная конфигурация работает с коротким ключом."""
        result = run_cli("-i", "theatre.conf", cwd=ROOT / "examples")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        config = yaml.safe_load(result.stdout)
        self.assertEqual(config["theatre"], "Городской театр")
        self.assertEqual(config["shows"], [
            {
                "title": "Вишнёвый сад", "date": "2026-12-04",
                "booking": {"time": "19:00", "prices": [900.0, 1400.0]},
            },
            {
                "title": "Ревизор", "date": "2026-12-05",
                "booking": {"time": "14:00", "prices": [700.0, 1100.0]},
            },
        ])

    def test_yaml_preserves_decimal_text(self):
        """Вывод сохраняет все цифры дроби."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "точные числа.conf"
            path.write_text(".123456789012345678901", encoding="utf-8")
            result = run_cli("--input", path)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("0.123456789012345678901", result.stdout)

    def test_invalid_config(self):
        """Синтаксическая ошибка идёт в stderr, stdout остаётся пустым."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.conf"
            path.write_text("table([\nx = -1.0\n])", encoding="utf-8")
            result = run_cli("-i", path)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("строка 2, столбец 5", result.stderr)

    def test_missing_file(self):
        """Ошибка чтения сообщает имя файла в stderr."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "missing.conf"
            result = run_cli("-i", path)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn(str(path), result.stderr)

    def test_missing_input_option(self):
        """Без обязательного ключа CLI возвращает ошибку аргументов."""
        result = run_cli()
        expected_code = 2
        self.assertEqual(result.returncode, expected_code)
        self.assertEqual(result.stdout, "")
        self.assertIn("--input", result.stderr)

    def test_help(self):
        """Справка печатается в stdout."""
        result = run_cli("--help")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--input", result.stdout)
        self.assertEqual(result.stderr, "")
