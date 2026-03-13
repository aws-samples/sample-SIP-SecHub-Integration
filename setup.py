"""SIP-SecurityHub-Mapping packaging setup."""

from setuptools import setup, find_packages

setup(
    name="sip-securityhub-mapping",
    version="1.0.0",
    description="AWS Lambda application that maps SIP question IDs to AWS Security Hub control IDs",
    long_description=open("README.md").read(),
    long_description_content_type="text/markdown",
    author="AWS",
    package_dir={"": "src"},
    packages=find_packages(where="src"),
    python_requires=">=3.8",
    install_requires=[
        "boto3>=1.26.0",
        "botocore>=1.29.0",
    ],
    include_package_data=True,
    zip_safe=True,
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: Apache Software License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Software Development :: Libraries :: Python Modules",
    ],
)
