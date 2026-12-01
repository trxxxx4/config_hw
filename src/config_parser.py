"""Разбор конфигурации варианта 14 и подстановка констант."""

from decimal import Decimal
from pathlib import Path

from lark import Lark, Transformer_NonRecursive, UnexpectedInput
from lark import UnexpectedToken, v_args
from lark.exceptions import VisitError


GRAMMAR = Path(__file__).with_name("config.lark")
PARSER = Lark(GRAMMAR.read_text(encoding="utf-8"), parser="lalr")


class ConfigError(ValueError):
    """Ошибка конфигурации с позицией во входном тексте."""

    def __init__(self, line, column, message):
        """Сформировать диагностическое сообщение."""
        super().__init__(f"строка {line}, столбец {column}: {message}")


@v_args(inline=True)
class ConfigTransformer(Transformer_NonRecursive):
    """Преобразовать дерево Lark в значения и вычислить константы."""

    def __init__(self):
        """Создать таблицу констант для одной конфигурации."""
        super().__init__()
        self.constants = {}

    def start(self, *items):
        """Вернуть итоговое значение конфигурации."""
        return items[-1]

    def declaration(self, name, value):
        """Сохранить значение новой константы."""
        if name in self.constants:
            raise ConfigError(
                name.line, name.column,
                f"константа {str(name)!r} уже объявлена",
            )
        self.constants[name] = value

    def reference(self, token):
        """Вернуть значение ранее объявленной константы."""
        name = token[1:-1]
        if name not in self.constants:
            raise ConfigError(
                token.line, token.column, f"константа {name!r} не объявлена"
            )
        return self.constants[name]

    def number(self, token):
        """Преобразовать десятичную запись в точное число."""
        return Decimal(token)

    def string(self, token):
        """Получить содержимое строки между кавычками."""
        return token[1:-1]

    def array(self, *values):
        """Собрать список значений массива."""
        return list(values)

    def entry(self, name, value):
        """Сохранить ключ с его позицией и значением для сборки словаря."""
        return name, value

    def table(self, *entries):
        """Собрать словарь и проверить уникальность его ключей."""
        result = {}
        for name, value in entries:
            if name in result:
                raise ConfigError(
                    name.line, name.column, f"повторный ключ {str(name)!r}"
                )
            result[str(name)] = value
        return result


def syntax_error(source, error):
    """Преобразовать ошибку Lark в диагностику с координатами."""
    if isinstance(error, UnexpectedToken) and error.token.type == "$END":
        line = source.count("\n") + 1
        column = len(source.rsplit("\n", 1)[-1]) + 1
        return ConfigError(line, column, "неожиданный конец файла")
    fragment = error.get_context(source).rstrip()
    return ConfigError(
        error.line, error.column, f"синтаксическая ошибка\n{fragment}"
    )


def parse_config(source):
    """Разобрать текст и вычислить значения констант."""
    try:
        tree = PARSER.parse(source)
        return ConfigTransformer().transform(tree)
    except UnexpectedInput as error:
        raise syntax_error(source, error) from error
    except VisitError as error:
        if isinstance(error.orig_exc, ConfigError):
            raise error.orig_exc from error
        raise
