from imio.omnia.core.settings import apply_env_to_registry
from plone import api
from Products.CMFPlone.interfaces import INonInstallable
from zope.interface import implementer


@implementer(INonInstallable)
class HiddenProfiles:

    def getNonInstallableProfiles(self):
        """Hide uninstall profile from site-creation and quickinstaller."""
        return [
            "imio.omnia.core:uninstall",
        ]

    def getNonInstallableProducts(self):
        """Hide the upgrades package from site-creation and quickinstaller."""
        return ["imio.omnia.core.upgrades"]


def post_install(context):
    """Fill the settings from the environment variables, as on startup."""
    apply_env_to_registry(api.portal.get_tool("portal_registry"))


def uninstall(context):
    """Uninstall script"""
    # Do something at the end of the uninstallation of this package.
