from setuptools import find_packages, setup


setup(
    name="sidereal",
    version="0.1.0",
    description="Planetary position calculations and interactive astrology charts",
    long_description=open("README.md", encoding="utf-8").read(),
    long_description_content_type="text/markdown",
    package_dir={"": "src"},
    packages=find_packages(where="src"),
    python_requires=">=3.9",
    install_requires=[
        "geopy>=2.4,<3",
        "pandas>=1.5,<3",
        "plotly>=5.18,<6",
        "pyswisseph>=2.10,<3",
        "streamlit>=1.30,<1.41",
        "timezonefinder>=6.5,<7",
    ],
    extras_require={"dev": ["pytest>=7,<9"]},
    entry_points={"console_scripts": ["sidereal=sidereal.cli:main"]},
)

