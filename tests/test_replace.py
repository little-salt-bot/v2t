from v2t.config import Rule
from v2t.replace import Replacer


def rule(source: str, target: str, case: bool = False, whole: bool = True) -> Rule:
    return Rule(source=source, target=target, case_sensitive=case, whole_words=whole)


def apply(rules, text):  # noqa: ANN001
    return Replacer.from_rules(rules).apply(text)


def test_spoken_acronym():
    assert apply([rule("see eye ay", "CIA")], "the see eye ay called") == "the CIA called"


def test_word_boundaries_hold():
    assert apply([rule("cat", "dog")], "category cat") == "category dog"


def test_longest_rule_wins():
    assert apply([rule("graph", "G"), rule("knowledge graph", "KG")], "a knowledge graph") == "a KG"


def test_case_insensitive_by_default():
    assert apply([rule("nasa", "NASA")], "Nasa and nasa") == "NASA and NASA"


def test_case_sensitive_leaves_other_case():
    assert apply([rule("github", "GitHub", case=True)], "github and Github") == "GitHub and Github"


def test_no_cascade():
    assert apply([rule("alpha", "beta"), rule("beta", "gamma")], "alpha beta") == "beta gamma"


def test_dollar_is_literal():
    assert apply([rule("price", "$1.00")], "the price") == "the $1.00"


def test_empty_list_is_noop():
    assert apply([], "unchanged") == "unchanged"


def test_partial_words_when_disabled():
    inside = rule("kuber", "kubernetes", whole=False)
    assert apply([inside], "kuber and kuberctl") == "kubernetes and kubernetesctl"
