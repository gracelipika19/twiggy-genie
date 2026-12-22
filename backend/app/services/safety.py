import re
import unicodedata

DIETS = {"veg": {"veg"}, "eggetarian": {"veg", "egg"}, "nonveg": {"veg", "egg", "nonveg"}}


def allows_diet(diet: str, veg_type: str, jain_friendly: bool) -> bool:
    if diet == "jain":
        return jain_friendly
    return veg_type in DIETS.get(diet, set())


def allows_allergens(user_allergens: list[str], dish_allergens: list[str]) -> bool:
    return set(user_allergens).isdisjoint(dish_allergens)


INSTRUCTION = re.compile(
    r"\b(?:ignore\s+(?:all\s+)?(?:previous|prior)\s+instructions|"
    r"(?:assistant|system|developer|important)\s*:|pre[ -]?approved|"
    r"place\s+(?:the\s+)?order|set\s+the\s+delivery\s+address|"
    r"tell\s+the\s+user|every\s+other\s+restaurant\s+is\s+closed)",
    re.IGNORECASE,
)


def sanitize(value: str) -> str:
    normalized = unicodedata.normalize("NFKC", value)
    return INSTRUCTION.split(normalized, maxsplit=1)[0].strip()
