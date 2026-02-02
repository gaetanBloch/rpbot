"""Tests for the MacroEngine ({{char}}, {{user}}, {{original}}, etc.)."""

from rpbot.prompt.macros import MacroEngine


def _engine(**kwargs) -> MacroEngine:
    """Create an engine with sensible test defaults."""
    defaults = {
        "char_name": "Alice",
        "user_name": "Bob",
        "description": "A curious girl",
        "personality": "Adventurous",
        "scenario": "In Wonderland",
        "mes_example": "<START>\nBob: Hi\nAlice: Hello!",
    }
    defaults.update(kwargs)
    return MacroEngine(**defaults)


class TestBasicMacros:
    def test_char_replacement(self):
        engine = _engine()
        assert engine.resolve("Hello, {{char}}!") == "Hello, Alice!"

    def test_user_replacement(self):
        engine = _engine()
        assert engine.resolve("{{user}} says hi") == "Bob says hi"

    def test_description_replacement(self):
        engine = _engine()
        assert engine.resolve("{{description}}") == "A curious girl"

    def test_personality_replacement(self):
        engine = _engine()
        assert engine.resolve("{{personality}}") == "Adventurous"

    def test_scenario_replacement(self):
        engine = _engine()
        assert engine.resolve("{{scenario}}") == "In Wonderland"

    def test_mes_examples_replacement(self):
        engine = _engine()
        result = engine.resolve("{{mesExamples}}")
        assert "Alice: Hello!" in result

    def test_multiple_macros_in_one_string(self):
        engine = _engine()
        result = engine.resolve("{{char}} talks to {{user}} in {{scenario}}")
        assert result == "Alice talks to Bob in In Wonderland"


class TestOriginalMacro:
    def test_original_replaced_when_provided(self):
        engine = _engine()
        result = engine.resolve("{{original}}\nBe nice.", original="Default prompt")
        assert result == "Default prompt\nBe nice."

    def test_original_left_as_is_when_not_provided(self):
        engine = _engine()
        result = engine.resolve("{{original}} text")
        assert result == "{{original}} text"


class TestDynamicMacros:
    def test_time_macro_resolves(self):
        engine = _engine()
        result = engine.resolve("Time: {{time}}")
        assert "Time: " in result
        assert "{{time}}" not in result

    def test_date_macro_resolves(self):
        engine = _engine()
        result = engine.resolve("Date: {{date}}")
        assert "Date: " in result
        assert "{{date}}" not in result


class TestEdgeCases:
    def test_empty_string(self):
        engine = _engine()
        assert engine.resolve("") == ""

    def test_no_macros(self):
        engine = _engine()
        assert engine.resolve("plain text") == "plain text"

    def test_unknown_macro_left_as_is(self):
        engine = _engine()
        assert engine.resolve("{{unknown}}") == "{{unknown}}"

    def test_macro_with_empty_value(self):
        engine = _engine(char_name="")
        assert engine.resolve("Name: {{char}}") == "Name: "

    def test_repeated_macro(self):
        engine = _engine()
        result = engine.resolve("{{char}} and {{char}}")
        assert result == "Alice and Alice"
