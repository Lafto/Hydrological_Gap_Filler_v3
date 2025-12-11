"""
Hydrological Gap Filler - QGIS Plugin
Author: M. G. Gurmu
Email: mggurmu@gmail.com
Description: Comprehensive hydrological data gap filling and analysis tool
"""

def classFactory(iface):
    from .hydrological_gap_filler import HydrologicalGapFillerPlugin
    return HydrologicalGapFillerPlugin(iface)