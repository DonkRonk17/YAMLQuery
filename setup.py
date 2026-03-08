"""
YAMLQuery - Smart YAML Query & Analysis Tool
Setup configuration for pip installation.
"""

from setuptools import setup, find_packages
from pathlib import Path

long_description = Path("README.md").read_text(encoding="utf-8")

setup(
    name="yamlquery",
    version="1.0.0",
    description="Smart YAML Query & Analysis Tool - Zero Dependencies",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="Logan Smith",
    author_email="logan@metaphy.com",
    url="https://github.com/DonkRonk17/YAMLQuery",
    py_modules=["yamlquery"],
    python_requires=">=3.7",
    install_requires=[],
    entry_points={
        "console_scripts": [
            "yamlquery=yamlquery:main",
        ],
    },
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Developers",
        "Intended Audience :: System Administrators",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.7",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Topic :: Utilities",
    ],
    keywords="yaml query filter search cli tool devops kubernetes docker",
    license="MIT",
    project_urls={
        "Bug Reports": "https://github.com/DonkRonk17/YAMLQuery/issues",
        "Source": "https://github.com/DonkRonk17/YAMLQuery",
    },
)
