import pytest

from letter.config import KEY_BEGIN, KEY_END, ConfigError, load_config

# Явно тестовий ключ: однакові символи, жодного реального значення.
TEST_KEY = """-----BEGIN FUTURE KEY-----
AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA
-----END FUTURE KEY-----"""  # gitleaks:allow — тестовий ключ, не секрет


@pytest.fixture
def env(monkeypatch):
    monkeypatch.setenv("FUTURE_KEY", TEST_KEY)
    monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")
    monkeypatch.delenv("APP_ENV", raising=False)
    return monkeypatch


def test_key_from_env(env):
    cfg = load_config(env_file=None)
    assert cfg["FUTURE_KEY"].startswith("-----BEGIN FUTURE KEY-----")
    assert cfg["APP_ENV"] == "development"


def test_missing_variable_names_it_but_hides_values(env):
    env.delenv("FUTURE_KEY")
    with pytest.raises(ConfigError) as e:
        load_config(env_file=None)
    assert "FUTURE_KEY" in str(e.value)
    assert "sqlite" not in str(e.value)


WRONG_FORMAT = ("FUTURE_KEY має неправильний формат: очікується блок "
                "-----BEGIN FUTURE KEY----- … -----END FUTURE KEY-----.")


@pytest.mark.parametrize(
    "key",
    [
        "not-a-key",                              # зовсім не ключ
        KEY_BEGIN + "\nAAAA",                     # обрізаний ключ: є початок, немає кінця (мутант and → or)
        "AAAA\n" + KEY_END,                       # немає початку
    ],
    ids=["не-ключ", "без-кінця", "без-початку"],
)
def test_wrong_key_format(env, key):
    env.setenv("FUTURE_KEY", key)
    with pytest.raises(ConfigError) as e:
        load_config(env_file=None)
    assert str(e.value) == WRONG_FORMAT           # точний текст, а не лише «немає значення ключа»
    assert "AAAA" not in str(e.value) and "not-a-key" not in str(e.value)


def test_all_missing_variables_are_listed_in_one_message(env):
    env.delenv("FUTURE_KEY")
    env.delenv("DATABASE_URL")
    with pytest.raises(ConfigError) as e:
        load_config(env_file=None)
    assert str(e.value) == ("Не задано змінні середовища: FUTURE_KEY, DATABASE_URL. "
                            "Скопіюйте .env.example у .env і заповніть значення.")


def test_default_env_file_is_dotenv_in_working_directory(env, tmp_path):
    env.setenv("APP_ENV", "tmp")
    env.delenv("APP_ENV")          # monkeypatch прибере змінну після тесту
    (tmp_path / ".env").write_text("APP_ENV=from-default-file\n", encoding="utf-8")
    env.chdir(tmp_path)
    assert load_config()["APP_ENV"] == "from-default-file"


def test_dotenv_file_fills_gaps_but_environment_wins(env, tmp_path):
    env.setenv("APP_ENV", "tmp")
    env.delenv("APP_ENV")          # monkeypatch прибере змінну, яку встановить load_dotenv
    dotenv = tmp_path / ".env"
    dotenv.write_text("APP_ENV=staging\nDATABASE_URL=postgresql://from-file/db\n", encoding="utf-8")
    cfg = load_config(env_file=str(dotenv))
    assert cfg["APP_ENV"] == "staging"                      # з файлу береться те, чого немає в середовищі
    assert cfg["DATABASE_URL"] == "sqlite:///:memory:"      # змінна середовища важливіша за .env


def test_default_env_file_name_is_exactly_dotenv(env):
    # На macOS (APFS без урахування регістру) «.ENV» відкриває той самий файл, що й «.env»,
    # тож поведінковий тест вище мутанта «.env» → «.ENV» не бачить. Шпигун перевіряє саме ім'я.
    opened = []
    env.setattr("letter.config.load_dotenv", lambda path, **kwargs: opened.append(path))
    load_config()
    assert opened == [".env"]
