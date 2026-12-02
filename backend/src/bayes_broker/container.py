from dataclasses import dataclass

from bayes_broker.algorithm_catalog.service import AlgorithmCatalog
from bayes_broker.db.database import Database
from bayes_broker.settings import Settings
from bayes_broker.vendors.catalog import VendorCatalog


@dataclass(frozen=True, slots=True)
class Container:
    """Application-lifetime dependencies, built once at startup."""

    settings: Settings
    database: Database
    vendors: VendorCatalog
    algorithms: AlgorithmCatalog
