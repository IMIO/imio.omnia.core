"""Installer for the imio.omnia.core package."""

from setuptools import setup

long_description = "\n\n".join(
    [
        open("README.rst").read(),
        open("CONTRIBUTORS.rst").read(),
        open("CHANGES.rst").read(),
    ]
)


setup(
    name="imio.omnia.core",
    version="2.1.dev0",
    description="Shared infrastructure for iMio's Omnia AI suite for Plone",
    long_description=long_description,
    # Get more from https://pypi.org/classifiers/
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Environment :: Web Environment",
        "Framework :: Plone",
        "Framework :: Plone :: Addon",
        "Framework :: Plone :: 6.2",
        "Programming Language :: Python",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
        "Programming Language :: Python :: 3.14",
        "Operating System :: OS Independent",
    ],
    keywords="Python Plone CMS",
    author="Antoine Duchêne",
    author_email="antoineduchene@icloud.com",
    url="https://github.com/collective/imio.omnia.core",
    project_urls={
        "PyPI": "https://pypi.org/project/imio.omnia.core/",
        "Source": "https://github.com/collective/imio.omnia.core",
        "Tracker": "https://github.com/collective/imio.omnia.core/issues",
        # 'Documentation': 'https://imio.omnia.core.readthedocs.io/en/latest/',
    },
    license_expression="GPL-2.0-only",
    include_package_data=True,
    zip_safe=False,
    python_requires=">=3.12",
    install_requires=[
        # -*- Extra requirements: -*-
        "z3c.jbot",
        "plone.api>=1.8.4",
        "plone.app.dexterity",
        "collective.z3cform.datagridfield",
        "httpx2",
        "imio.helpers",
        "authlib>=1.7.2,<1.8",
        "plone.app.contentmenu",
        "plone.app.registry",
        "plone.autoform",
        "plone.protect",
        "plone.registry",
        "plone.z3cform",
        "Products.CMFCore",
        "Products.CMFPlone",
        "Products.GenericSetup",
        "Zope",
    ],
    extras_require={
        "fingerpointing": [
            "collective.fingerpointing",
        ],
        "test": [
            "plone.app.testing",
            # Plone KGS does not use this version, because it would break
            # Remove if your package shall be part of coredev.
            # plone_coredev tests as of 2016-04-01.
            "plone.testing>=5.0.0",
            "plone.app.contenttypes",
            "plone.app.robotframework[debug]",
            "plone.browserlayer",
            "plone.restapi",
        ],
    },
    entry_points="""
    [z3c.autoinclude.plugin]
    target = plone
    [console_scripts]
    update_locale = imio.omnia.core.locales.update:update_locale
    """,
)
