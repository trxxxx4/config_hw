"""Командная строка конвертера в YAML."""

import argparse
import sys
from decimal import Decimal
from pathlib import Path

import yaml

from config_parser import ConfigError, parse_config


class ConfigDumper(yaml.SafeDumper):
    """Сохранить десятичные числа варианта без округления."""

    def ignore_aliases(self, value):
        """Записывать числа на месте каждой ссылки."""
        return isinstance(value, Decimal) or super().ignore_aliases(value)

    def represent_decimal(self, value):
        """Записать Decimal числовым скаляром YAML."""
        return self.represent_scalar(
            "tag:yaml.org,2002:float", format(value, "f")
        )


ConfigDumper.add_representer(Decimal, ConfigDumper.represent_decimal)


def make_argument_parser():
    """Описать обязательный путь к входному файлу и справку."""
    parser = argparse.ArgumentParser(
        description="Преобразовать конфигурацию варианта 14 в YAML."
    )
    parser.add_argument(
        "-i", "--input", required=True, type=Path, metavar="ФАЙЛ",
        help="путь к файлу конфигурации в UTF-8",
    )
    return parser


def convert_file(path):
    """Прочитать конфигурацию и вернуть готовый YAML-документ."""
    source = path.read_text(encoding="utf-8")
    config = parse_config(source)
    return yaml.dump(
        config, Dumper=ConfigDumper, allow_unicode=True, sort_keys=False,
    )


def main(argv=None):
    """Напечатать YAML либо диагностику и вернуть код завершения."""
    args = make_argument_parser().parse_args(argv)
    try:
        output = convert_file(args.input)
    except (ConfigError, OSError, UnicodeError, RecursionError) as error:
        print(f"{args.input}: {error}", file=sys.stderr)
        return 1

    print(output, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
