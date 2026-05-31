from setuptools import setup, find_packages

setup(
    name="expense-cli",
    version="1.0.0",
    description="A privacy-first terminal expense tracker",
    long_description=open("README.md").read(),
    long_description_content_type="text/markdown",
    author="rionixren",
    url="https://github.com/rionixren/expense-cli",
    packages=find_packages(),
    python_requires=">=3.8",
    install_requires=[
        "click>=8.0",
        "rich>=13.0",
        "python-dateutil>=2.8",
    ],
    entry_points={
        "console_scripts": [
            "expense=expense_cli.main:cli",
        ],
    },
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Environment :: Console",
    ],
)
