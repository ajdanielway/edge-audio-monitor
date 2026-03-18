"""Configuration loader for the edge audio monitor."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml


@dataclass
class AudioConfig:
    sample_rate: int = 16000
    channels: int = 1
    block_size: int = 1024
    buffer_seconds: float = 5.0
    device: int | None = None


@dataclass
class ClassificationConfig:
    model_path: str = "models/yamnet.tflite"
    class_map_path: str = "models/yamnet_class_map.csv"
    inference_interval_ms: int = 480
    confidence_threshold: float = 0.3
    ambiguity_range: tuple[float, float] = (0.3, 0.7)


@dataclass
class WakeWordConfig:
    enabled: bool = False
    models: list[str] = field(default_factory=list)
    threshold: float = 0.5


@dataclass
class AlertRuleConfig:
    name: str = ""
    event_type: str = ""
    min_confidence: float = 0.5
    cooldown_seconds: float = 10.0
    enabled: bool = True


@dataclass
class ThresholdRuleConfig:
    name: str = ""
    db_threshold: float = 85.0
    duration_seconds: float = 0.5
    cooldown_seconds: float = 5.0
    enabled: bool = True


@dataclass
class AlertsConfig:
    rules: list[AlertRuleConfig] = field(default_factory=list)
    thresholds: list[ThresholdRuleConfig] = field(default_factory=list)


@dataclass
class CloudConfig:
    enabled: bool = False
    url: str = ""
    api_key: str = ""
    timeout_seconds: float = 5.0
    retry_count: int = 3


@dataclass
class RecordingConfig:
    enabled: bool = True
    duration_seconds: float = 5.0
    storage_path: str = "recordings"
    max_files: int = 500


@dataclass
class DashboardConfig:
    host: str = "0.0.0.0"
    port: int = 8080
    websocket_push_interval_ms: int = 50


@dataclass
class AppConfig:
    audio: AudioConfig = field(default_factory=AudioConfig)
    classification: ClassificationConfig = field(default_factory=ClassificationConfig)
    wake_word: WakeWordConfig = field(default_factory=WakeWordConfig)
    alerts: AlertsConfig = field(default_factory=AlertsConfig)
    cloud: CloudConfig = field(default_factory=CloudConfig)
    recording: RecordingConfig = field(default_factory=RecordingConfig)
    dashboard: DashboardConfig = field(default_factory=DashboardConfig)


def _dict_to_dataclass(cls, data: dict):
    """Recursively convert a dict to a dataclass, ignoring unknown keys."""
    if not isinstance(data, dict):
        return data
    fieldnames = {f.name for f in cls.__dataclass_fields__.values()} if hasattr(cls, '__dataclass_fields__') else set()
    filtered = {k: v for k, v in data.items() if k in fieldnames}
    return cls(**filtered)


def load_config(config_path: str | Path | None = None) -> AppConfig:
    """Load configuration from a YAML file, falling back to defaults."""
    if config_path is None:
        config_path = Path(__file__).parent.parent / "config" / "default.yaml"
    else:
        config_path = Path(config_path)

    if not config_path.exists():
        return AppConfig()

    with open(config_path) as f:
        raw = yaml.safe_load(f) or {}

    audio = _dict_to_dataclass(AudioConfig, raw.get("audio", {}))
    classification_raw = raw.get("classification", {})
    if "ambiguity_range" in classification_raw and isinstance(classification_raw["ambiguity_range"], list):
        classification_raw["ambiguity_range"] = tuple(classification_raw["ambiguity_range"])
    classification = _dict_to_dataclass(ClassificationConfig, classification_raw)

    wake_word = _dict_to_dataclass(WakeWordConfig, raw.get("wake_word", {}))

    alerts_raw = raw.get("alerts", {})
    alert_rules = [_dict_to_dataclass(AlertRuleConfig, r) for r in alerts_raw.get("rules", [])]
    threshold_rules = [_dict_to_dataclass(ThresholdRuleConfig, t) for t in alerts_raw.get("thresholds", [])]
    alerts = AlertsConfig(rules=alert_rules, thresholds=threshold_rules)

    cloud = _dict_to_dataclass(CloudConfig, raw.get("cloud", {}))
    recording = _dict_to_dataclass(RecordingConfig, raw.get("recording", {}))
    dashboard = _dict_to_dataclass(DashboardConfig, raw.get("dashboard", {}))

    return AppConfig(
        audio=audio,
        classification=classification,
        wake_word=wake_word,
        alerts=alerts,
        cloud=cloud,
        recording=recording,
        dashboard=dashboard,
    )
