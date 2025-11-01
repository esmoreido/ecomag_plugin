def classFactory(iface):
    from .postgres_query import PostgresQueryPlugin
    return PostgresQueryPlugin(iface)