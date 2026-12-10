import tomllib

from v2t.config import Rule, Settings, load_rules, save_rules


def test_settings_roundtrip(tmp_path):
    path = tmp_path / "config.toml"
    Settings(language="en", transcript_mode="verbatim", hotkey="<f9>").save(path)
    loaded = Settings.load(path, rules_path=tmp_path / "rules.toml")
    assert loaded.language == "en"
    assert loaded.transcript_mode == "verbatim"
    assert loaded.hotkey == "<f9>"


def test_missing_file_gives_defaults(tmp_path):
    loaded = Settings.load(tmp_path / "absent.toml", rules_path=tmp_path / "absent-rules.toml")
    assert loaded.language is None
    assert loaded.sample_rate == 16000
    assert loaded.rules == []


def test_rules_roundtrip(tmp_path):
    path = tmp_path / "replacements.toml"
    rules = [Rule(source="see eye ay", target="CIA"), Rule(source="x", target="y", whole_words=False)]
    save_rules(rules, path)
    assert load_rules(path) == rules
    raw = tomllib.loads(path.read_text())
    assert raw["rule"][0]["from"] == "see eye ay"


def test_bad_rule_rows_are_skipped(tmp_path):
    path = tmp_path / "replacements.toml"
    path.write_text('[[rule]]\nto = "NASA"\n')
    assert load_rules(path) == []
