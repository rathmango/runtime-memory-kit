from pathlib import Path

from setuptools import find_packages, setup


README = Path(__file__).with_name("README.md").read_text(encoding="utf-8")
PACKAGE_ROOT = Path("src/runtime_memory_kit")
ASSET_ROOT = PACKAGE_ROOT / "assets"
PACKAGE_DATA = [
    path.relative_to(PACKAGE_ROOT).as_posix()
    for path in sorted(ASSET_ROOT.rglob("*"))
    if path.is_file()
]


setup(
    name="runtime-memory-kit",
    version="0.1.0",
    description="Config-driven runtime memory toolkit for codebases with flow docs.",
    long_description=README,
    long_description_content_type="text/markdown",
    author="MINARICREW",
    license="MIT",
    package_dir={"": "src"},
    packages=find_packages(where="src", include=["runtime_memory_kit", "runtime_memory_kit.*"]),
    include_package_data=True,
    package_data={"runtime_memory_kit": PACKAGE_DATA},
    python_requires=">=3.9",
    entry_points={
        "console_scripts": [
            "rmem=runtime_memory_kit.cli:main",
        ]
    },
)
