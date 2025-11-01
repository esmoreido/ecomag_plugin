from qgis.PyQt.QtCore import QCoreApplication

def classFactory(iface):
    from .postgres_query import PostgresQueryPlugin
    return PostgresQueryPlugin(iface)