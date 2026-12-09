"""Validated, portable benchmark settings."""

from pathlib import Path
from secrets import randbits
from typing import Annotated, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

DEFAULT_CONFIG_PATH = Path(__file__).with_name("config.yaml")
Method = Literal["cpu", "gpu", "qiskit_cpu", "qiskit_gpu", "ibm_quantum"]
MAX_PROBLEM_SIZE = 100
QAOA_LIMIT = 18
DepolarizingStrength = Annotated[float, Field(ge=0, le=1)]


class SettingsModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ConfigError(ValueError):
    """A configuration file cannot be read, validated, or written."""


class GeneratorConfig(SettingsModel):
    """Arguments accepted by ``generate_max_cut``."""

    model_config = ConfigDict(strict=True, validate_assignment=True)

    problem_size: int = Field(default=20, ge=1)
    edge_probability: float = Field(default=0.5, ge=0.0, le=1.0)
    seed: int | None = None


class RunConfig(SettingsModel):
    """Generator configuration with defaults for omitted settings."""

    model_config = ConfigDict(strict=True, validate_assignment=True)

    generator: GeneratorConfig = Field(default_factory=GeneratorConfig)


class GeneratorSettings(GeneratorConfig):
    model_config = ConfigDict(strict=False)

    problem_size: int = Field(default=8, ge=1, le=MAX_PROBLEM_SIZE)
    edge_probability: float = Field(default=0.45, ge=0, le=1)
    seed: int | None = Field(default=None, ge=0, le=2**32 - 1)


class ClassicalSettings(SettingsModel):
    algorithm: Literal["auto", "exact", "approximate"] = "auto"
    restarts: int = Field(default=32, ge=1, le=256)
    sweeps: int = Field(default=20, ge=1, le=100)


class QAOAFitSettings(SettingsModel):
    layers: int = Field(default=1, ge=1, le=4)
    shots: int = Field(default=1024, ge=1, le=8192)
    max_iterations: int = Field(default=45, ge=6, le=200)


class QAOASettings(QAOAFitSettings):
    depolarizing_strength: DepolarizingStrength = 0


class IBMSettings(SettingsModel):
    backend: str | None = Field(default=None, min_length=1, max_length=100)
    timeout_seconds: int = Field(default=120, ge=1, le=3600)


class BenchmarkSettings(SettingsModel):
    generator: GeneratorSettings = Field(default_factory=GeneratorSettings)
    methods: Annotated[list[Method], Field(min_length=1, max_length=5)] = Field(
        default_factory=lambda: ["cpu", "qiskit_cpu"]
    )
    classical: ClassicalSettings = Field(default_factory=ClassicalSettings)
    qaoa: QAOASettings = Field(default_factory=QAOASettings)
    ibm: IBMSettings = Field(default_factory=IBMSettings)

    @field_validator("methods")
    @classmethod
    def unique_methods(cls, methods: list[Method]) -> list[Method]:
        if len(methods) != len(set(methods)):
            raise ValueError("each method can only be selected once")
        return methods

    def resolved(self) -> "BenchmarkSettings":
        """Freeze the generated seed so these settings can be replayed."""
        if self.generator.seed is not None:
            return self
        generator = self.generator.model_copy(update={"seed": randbits(32)})
        return self.model_copy(update={"generator": generator})


def load_settings(path: Path) -> BenchmarkSettings:
    """Read a YAML settings file through the shared validation model."""
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return BenchmarkSettings.model_validate({} if data is None else data)


def settings_yaml(settings: BenchmarkSettings) -> str:
    """Serialize configuration without credentials or benchmark results."""
    return yaml.safe_dump(settings.model_dump(mode="json"), sort_keys=False)


def load_config(path: str | Path = DEFAULT_CONFIG_PATH) -> RunConfig:
    """Read a YAML mapping and validate its generator settings.

    Relative paths resolve from the working directory. With no path, load the
    bundled example beside this module. An explicit ``{}`` uses all defaults.
    """
    path = Path(path)
    try:
        with path.open(encoding="utf-8") as stream:
            return RunConfig.model_validate(yaml.safe_load(stream))
    except (OSError, UnicodeError, yaml.YAMLError, ValidationError) as exc:
        raise ConfigError(f"Could not load configuration '{path}': {exc}") from exc


def save_config(config: RunConfig, path: str | Path) -> None:
    """Write generator settings, including defaults, to a YAML file."""
    path = Path(path)
    try:
        data = RunConfig.model_validate(config.model_dump()).model_dump(mode="json")
        path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
    except (OSError, UnicodeError, yaml.YAMLError, ValidationError) as exc:
        raise ConfigError(f"Could not save configuration '{path}': {exc}") from exc
