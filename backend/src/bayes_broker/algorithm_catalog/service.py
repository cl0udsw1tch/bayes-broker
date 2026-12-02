from collections.abc import Mapping, Sequence
from dataclasses import dataclass, fields
from typing import Any

from pydantic import TypeAdapter, ValidationError

from bayes_broker.algorithms import ALGORITHMS, Algorithm, AlgorithmParameters
from bayes_broker.json_types import JsonObject, JsonValue

from .errors import InvalidParametersError, UnknownAlgorithmError


@dataclass(frozen=True, slots=True)
class AlgorithmDescriptor:
    key: str
    name: str
    description: str
    parameters_schema: JsonObject


class AlgorithmCatalog:
    """Server-side view of the portable ``algorithms`` registry.

    The algorithms themselves are stdlib-only (they run inside vendor runtimes),
    so discovery and parameter validation with pydantic live here instead.
    """

    def __init__(self) -> None:
        self._adapters: Mapping[str, TypeAdapter[AlgorithmParameters]] = {
            key: TypeAdapter(algorithm.parameters_type) for key, algorithm in ALGORITHMS.items()
        }

    def all(self) -> Sequence[AlgorithmDescriptor]:
        return [
            AlgorithmDescriptor(
                key=algorithm.key,
                name=algorithm.name,
                description=algorithm.description,
                parameters_schema=self._adapters[algorithm.key].json_schema(),
            )
            for algorithm in ALGORITHMS.values()
        ]

    def resolve(self, key: str) -> type[Algorithm[Any]]:
        try:
            return ALGORITHMS[key]
        except KeyError:
            raise UnknownAlgorithmError(f"Unknown algorithm {key!r}") from None

    def parse_parameters(self, key: str, raw: Mapping[str, JsonValue]) -> AlgorithmParameters:
        parameters_type = self.resolve(key).parameters_type
        # Pydantic silently drops unknown keys on stdlib dataclasses; a typo'd
        # parameter would otherwise run the backtest with its default.
        unknown = raw.keys() - {field.name for field in fields(parameters_type)}
        if unknown:
            raise InvalidParametersError(
                f"Unknown parameters for {key}: {', '.join(sorted(unknown))}"
            )
        try:
            return self._adapters[key].validate_python(dict(raw))
        except ValidationError as error:
            raise InvalidParametersError(str(error)) from error
