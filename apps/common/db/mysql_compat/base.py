"""MySQL/MariaDB compatibility backend supporting both MySQL 8.x and XAMPP MariaDB 10.4+."""
from __future__ import annotations

from django.db.backends.mysql.base import DatabaseWrapper as BaseMySQLWrapper
from django.db.backends.mysql.features import DatabaseFeatures as BaseMySQLFeatures
from django.utils.functional import cached_property


class DatabaseFeatures(BaseMySQLFeatures):
    @cached_property
    def minimum_database_version(self):
        if self.connection.mysql_is_mariadb:
            return (10, 4)
        return (8, 0)

    @cached_property
    def can_return_columns_from_insert(self):
        return self.connection.mysql_is_mariadb and self.connection.mysql_version >= (10, 5)

    can_return_rows_from_bulk_insert = property(
        lambda self: self.can_return_columns_from_insert
    )

    @cached_property
    def has_native_uuid_field(self):
        return self.connection.mysql_is_mariadb and self.connection.mysql_version >= (10, 7)

    @cached_property
    def can_rename_index(self):
        if self.connection.mysql_is_mariadb:
            return self.connection.mysql_version >= (10, 5, 2)
        return True


class DatabaseWrapper(BaseMySQLWrapper):
    features_class = DatabaseFeatures
