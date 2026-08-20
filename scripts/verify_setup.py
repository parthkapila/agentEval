"""Verify the Phase 1 development environment without making API calls."""

from importlib import import_module
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


REQUIRED_PACKAGES = {
    "langchain": "langchain",
    "langchain-community": "langchain_community",
    "langchain-google-genai": "langchain_google_genai",
    "langchain-chroma": "langchain_chroma",
    "chromadb": "chromadb",
    "pypdf": "pypdf",
    "python-dotenv": "dotenv",
    "pydantic-settings": "pydantic_settings",
    "langfuse": "langfuse",
}


def check_python_version() -> bool:
    if sys.version_info < (3, 11):
        print("Python version must be 3.11 or newer.")
        return False
    print(f"Python version OK ({sys.version_info.major}.{sys.version_info.minor})")
    return True


def check_packages() -> bool:
    missing = []
    for package_name, module_name in REQUIRED_PACKAGES.items():
        try:
            import_module(module_name)
        except ImportError:
            missing.append(package_name)

    if missing:
        print("Missing required packages: " + ", ".join(missing))
        print("Run `pip install -e .` from the repository root.")
        return False

    print("All required packages importable")
    return True


def check_environment() -> bool:
    from src.config import settings

    if not settings.has_gemini_api_key:
        print("GEMINI_API_KEY is missing or empty")
        return False

    print("GEMINI_API_KEY is present (non-empty)")
    return True


def report_langfuse() -> None:
    from src.config import settings

    has_public = bool(settings.langfuse_public_key.strip())
    has_secret = bool(settings.langfuse_secret_key.strip())
    if has_public and has_secret:
        print("Langfuse keys are configured")
    else:
        print("Langfuse keys are optional/missing")


def main() -> int:
    checks_passed = check_python_version()
    packages_passed = check_packages()
    checks_passed = packages_passed and checks_passed
    if packages_passed:
        checks_passed = check_environment() and checks_passed
        report_langfuse()
    return 0 if checks_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
