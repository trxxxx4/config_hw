"""Проверка синтаксиса и подстановки констант варианта 14."""

import unittest
from decimal import Decimal

from src.config_parser import ConfigError, parse_config


class ConfigTest(unittest.TestCase):
    """Прямые проверки результатов разбора и диагностики."""

    def test_numbers(self):
        """Числа с целой частью и без неё остаются точными."""
        number = "0012.123456789012345678901"
        self.assertEqual(parse_config(number), Decimal(number))
        self.assertEqual(parse_config(".5"), Decimal("0.5"))
        self.assertEqual(parse_config("0.0"), Decimal("0.0"))

    def test_strings(self):
        """Строка сохраняет кириллицу и маркеры других конструкций."""
        self.assertEqual(parse_config('""'), "")
        self.assertEqual(
            parse_config(r'"Текст || /# #/ $Name$ C:\temp"'),
            r"Текст || /# #/ $Name$ C:\temp",
        )

    def test_comments(self):
        """Комментарии допустимы между элементами и в конце файла."""
        self.assertEqual(
            parse_config('''
                || строка
                global /# тег
                #/ Text = "значение"
                ({ $Text$, /# значение #/ .5 }) || конец
            '''),
            ["значение", Decimal("0.5")],
        )

    def test_nested_collections(self):
        """Массивы и словари вкладываются друг в друга."""
        source = '''
            table([
                first1 = ({
                    table([Name2 = ({ "текст", ({ .5 }) })]),
                    table([])
                }),
                second = ({})
            ])
        '''
        expected = {
            "first1": [{"Name2": ["текст", [Decimal("0.5")]]}, {}],
            "second": [],
        }
        self.assertEqual(parse_config(source), expected)

    def test_constants_of_all_types(self):
        """Ссылки вычисляются в объявлении, массиве и словаре."""
        source = '''
            global N1 = .5
            global Text = "слово"
            global Numbers = ({ $N1$ })
            global Alias = $Numbers$
            global Table = table([key = $Text$, array = $Alias$])
            ({ $Table$, $N1$, $Text$, $Numbers$ })
        '''
        numbers = [Decimal("0.5")]
        expected = [
            {"key": "слово", "array": numbers},
            Decimal("0.5"), "слово", numbers,
        ]
        self.assertEqual(parse_config(source), expected)

    def test_root_reference_and_names(self):
        """Имена чувствительны к регистру и допустимы в позициях имён."""
        source = '''
            global global = .5
            global Global = table([table = $global$, global = .0])
            $Global$
        '''
        expected = {"table": Decimal("0.5"), "global": Decimal("0.0")}
        self.assertEqual(parse_config(source), expected)

    def test_invalid_literals(self):
        """Записи вне числового и строкового синтаксиса отклоняются."""
        sources = ("1", "1.", "-1.0", "+1.0", "1.0e2", "'текст'", '"text\n"')
        for source in sources:
            with self.subTest(source=source):
                with self.assertRaisesRegex(ConfigError, "строка 1, столбец"):
                    parse_config(source)

    def test_invalid_structure(self):
        """Проверяются разделители, имена и границы конструкций."""
        sources = (
            "({ .1 .2 })",
            "({ .1, })",
            "table([ key = .1, ])",
            "table([ key : .1 ])",
            "table([ Bad_key = .1 ])",
            "table([ 1key = .1 ])",
            "globalName = .1 .2",
            "global A = .1 $ A $",
            "global A = .1",
            ".1 .2",
            "",
            "({ .1",
            "table([ key = .1",
            '.1 /# нет закрытия',
            '"нет кавычки',
        )
        for source in sources:
            with self.subTest(source=source):
                with self.assertRaisesRegex(ConfigError, "строка"):
                    parse_config(source)

    def test_syntax_position(self):
        """Позиции указывают на ошибочный символ и конец файла."""
        with self.assertRaisesRegex(ConfigError, "строка 2, столбец 3"):
            parse_config("({\n  ?\n})")
        with self.assertRaisesRegex(ConfigError, "строка 2, столбец 1"):
            parse_config("({ .1\n")

    def test_undeclared_constant(self):
        """Объявление впереди по тексту недоступно при вычислении."""
        source = "global A = $B$\nglobal B = .1\n$A$"
        with self.assertRaisesRegex(ConfigError, "константа 'B' не объявлена"):
            parse_config(source)

    def test_duplicate_constant(self):
        """Константа объявляется только один раз."""
        with self.assertRaisesRegex(ConfigError, "константа 'A' уже объявлена"):
            parse_config("global A = .1\nglobal A = .2\n$A$")

    def test_duplicate_key(self):
        """Повтор ключа обнаруживается в пределах одного словаря."""
        source = "table([x = table([A = .1, A = .2])])"
        with self.assertRaisesRegex(ConfigError, "повторный ключ 'A'"):
            parse_config(source)
